"""Delivery King UI regression checks; synthetic data only. Run: python3 tests/workday_browser.py."""
from pathlib import Path
import os,json
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright
from achievements_assets import ASSETS,serve_assets
ROOT=Path(__file__).resolve().parent.parent
OLD="2026-12-18"
NEXT="2026-12-19"
def exercise(pw, mobile=False):
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None,args=["--no-sandbox"])
    ctx=browser.new_context(viewport={"width":390 if mobile else 1366,"height":900}, timezone_id="America/Toronto",service_workers="block",accept_downloads=True)
    ctx.route("http://**/*",lambda r:r.abort())
    ctx.route("https://**/*",lambda r:r.abort())
    local_url="http://127.0.0.1:4040/index.html"
    for asset in ASSETS:
        ctx.route("http://127.0.0.1:4040/"+asset,lambda r:serve_assets(r,ROOT))
    ctx.route(local_url,lambda r:r.fulfill(path=str(ROOT/"index.html"),content_type="text/html; charset=utf-8"))
    ctx.add_init_script("localStorage.setItem('runlog.fb',JSON.stringify({auto:false,docKey:''}));")
    page=ctx.new_page();page.set_default_timeout(4000);errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.clock.install(time=datetime.fromisoformat("2026-12-18T20:59:00-05:00"))
    page.goto(local_url);ev=page.evaluate
    def click(id): page.locator(id).click()
    def setv(id,v):
        if id[1:] in ('liveWorkDate','smDate','fWorkDate','dDate'):
            active=page.locator('[data-dk-day="'+id[1:]+'"]');active.click()
            assert page.locator('#dkDayPicker').is_visible()
            option=page.locator('#dkDayGrid [data-day="'+v+'"]')
            # Dates in these scenarios are within a single neighbouring year.
            for _ in range(24):
                if option.count():break
                current=page.locator('#dkDayGrid [data-day]').first.get_attribute('data-day')[:7]
                click('#dkPrev' if v[:7]<current else '#dkNext')
            option.click();assert active.evaluate('e=>e===document.activeElement')
        else:
            page.locator(id).fill(v);page.locator(id).dispatch_event("change")
    def nav(v): ev("(v)=>switchView(v)",v)
    def model():return ev("JSON.parse(localStorage.getItem('runlog.v1'))")
    def eq(a,b,msg):
        assert a==b,(msg,a,b)
    assert not page.locator('#dkDayTag').is_visible()
    setv('#liveWorkDate',OLD);assert not page.locator('#dkDayTag').is_visible()
    live=page.locator('[data-dk-day=liveWorkDate]');live.click();page.keyboard.press('ArrowLeft');page.keyboard.press('Escape');assert live.evaluate('e=>e===document.activeElement')
    page.clock.set_system_time(datetime.fromisoformat("2026-12-18T21:00:00-05:00"));click("#btnStart")
    setv("#liveWorkDate",'2026-12-17');eq(page.locator('#dkDayTag').inner_text(),'算 12/17 班','active override tag');setv("#liveWorkDate",OLD);assert not page.locator('#dkDayTag').is_visible()
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T02:15:00-05:00"));click("#btnQuickAdd")
    eq(page.locator("#fDate").input_value(),NEXT,"actual date");eq(page.locator("#fWorkDate").input_value(),OLD,"live work day");eq(page.locator("#fTime").input_value(),"02:15","actual time")
    setv("#fPay","20");setv("#fTip","5");click("#fSave")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T03:00:00-05:00"));click("#btnBreak")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T03:30:00-05:00"));click("#btnBreak")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T07:00:00-05:00"));click("#btnEnd")
    m=model();s=m["shifts"][0];d=m["deliveries"][0]
    eq((s["onlineMin"],s["breakMin"]),(600,30),"overnight duration");eq((s["segs"][0]["startDate"],s["segs"][0]["endDate"]),(OLD,NEXT),"real local endpoints")
    eq(s["breakSegs"][0]["startDate"],NEXT,"after-midnight pause")
    eq((d["date"],d["time"],d["workDate"],d["shiftId"]),(NEXT,"02:15",OLD,s["id"]),"distinct fields")
    nav("dels");page.select_option('#delRange','today');eq(page.locator('#delBody tr').count(),0,'default list follows assigned day, not midnight');page.select_option('#delRange','all')
    nav("shifts");click("[data-sedit]");assert page.locator("#shiftModal").is_visible(), (errors,page.locator("[data-sedit]").first.get_attribute("data-sedit"));setv("#smDate","2026-12-17");click("#smSave")
    m=model();s1=m["shifts"][0];d1=m["deliveries"][0];eq((d1["workDate"],d1["date"],d1["time"]),("2026-12-17",NEXT,"02:15"),"relabel linked");eq(s1["segs"],s["segs"],"raw events unchanged")
    # Manual order override persists and no longer follows shift edits.
    nav("dels");click("[data-act=edit]");setv("#fWorkDate",NEXT);click("#fSave")
    nav("shifts");click("[data-sedit]");setv("#smDate",OLD);click("#smSave");eq(model()["deliveries"][0]["workDate"],NEXT,"manual override")
    # Same report day, different source date (including a short shift across year boundary).
    setv("#sDate","2027-01-01");setv("#sStart","23:30");setv("#sEnd","00:30");setv("#sBreak","0");click("#sAdd")
    ev("openShiftModal(db.shifts[1].id)");setv("#smDate",OLD);click("#smSave")
    eq(ev("combinedShift('2026-12-18').onlineMin"),660,"same label doesn't overwrite");eq(model()["shifts"][1]["segs"][0]["endDate"],"2027-01-02","rollover")
    nav("cal");click('#calGrid [data-k="2026-12-18"]');eq(page.locator("[data-ceditshift]").count(),2,"can edit separate shifts");eq(page.locator("#calDayStats").inner_text().find("11h")>=0,True,"calendar totals")
    # A forced pointer click can occur off-screen during the calendar scroll animation.
    page.locator("[data-ctimeline]").nth(1).press("Enter");eq(page.locator("#tlOnRows .tl-a").input_value(),"2027-01-01","timeline actual date not label");click("#tlSave")
    # Payout dates stay put. Weekly boundary, month/year and Toronto DST use local times.
    eq(ev("localRange('2026-11-01','00:30','02:30').endTs-localRange('2026-11-01','00:30','02:30').startTs"),10800000,"fall DST")
    eq(ev("localRange('2026-03-08','01:30','03:30').endTs-localRange('2026-03-08','01:30','03:30').startTs"),3600000,"spring DST")
    eq(ev("localRange('2026-03-08','02:30','04:30')"),None,"nonexistent wall clock")
    p={"id":"p","date":NEXT,"amount":123,"platform":"dd"};ev("(p)=>{db.payouts.push(p);save()}",p)
    nav("set")
    with page.expect_download() as dl:click("#btnCsv")
    csv=Path(dl.value.path()).read_text(encoding="utf-8-sig");assert "work_date" in csv and "actual_time" in csv and "02:15" in csv
    with page.expect_download() as dl:click("#btnJson")
    backup=Path(dl.value.path()).read_bytes();m=model()
    nav("dash");page.reload();eq(model(),m,"persistent");nav("set")
    # Real stopped shifts persist the cockpit's reporting date; no other report changes.
    nav("dash")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T04:59:48-05:00"));ev("tick()")
    assert "12/18" in page.locator("[data-dk-day=liveWorkDate]").inner_text()
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T05:00:00-05:00"))
    click("#btnStart");eq(model()["live"]["workDate"],NEXT,"at 05:00, recalculate even from stale default pill")
    before=page.locator("#dkDayTag").is_visible();eq(before,False,"normal day, no tag")
    setv("#liveWorkDate",OLD);assert page.locator("#dkDayTag").is_visible()
    page.locator("[data-dk-day=liveWorkDate]").click();click("#dkDefault")
    eq(model()["live"]["workDate"],NEXT,"reset correctly follows actual 05:00 time")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-19T05:01:00-05:00"));click("#btnEnd")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-20T01:49:00-05:00"));ev("tick()")
    assert "12/19" in page.locator("[data-dk-day=liveWorkDate]").inner_text()
    click("#btnStart");eq(model()["live"]["workDate"],NEXT,"01:49 new start counts previous calendar day")
    click("#btnQuickAdd")
    eq(page.locator("#fDate").input_value(),"2026-12-20","actual date not rewritten")
    eq(page.locator("#fTime").input_value(),"01:49","actual time not rewritten")
    click("#fCancel")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-20T06:00:00-05:00"));click("#btnEnd")
    page.clock.run_for(850)
    eq(page.locator("#tIncomeTitle").inner_text(),"12/19 班收入","retention label outside calendar day")
    eq(page.locator("#tIncome").inner_text(),"$25.00","income retained")
    eq(page.locator("#tOrders").inner_text(),"1","order count retained")
    assert page.locator("#chipOnline").inner_text()!="0m"
    page.reload();page.clock.run_for(850)
    eq(page.locator("#tIncome").inner_text(),"$25.00","reload keeps grace")
    stop=ev("lastClosedWithin().closedAt")
    page.clock.set_system_time(datetime.fromtimestamp((stop+12*60*60*1000-1000)/1000,timezone.utc));ev("tick()")
    eq(page.locator("#tIncomeTitle").inner_text(),"12/19 班收入","grace till 11:59:59")
    page.clock.set_system_time(datetime.fromtimestamp((stop+12*60*60*1000+5)/1000,timezone.utc));ev("tick()")
    eq(page.locator("#tIncomeTitle").inner_text(),"今日收入","exactly 12h expires")
    eq(page.locator("#tIncome").inner_text(),"$0.00","actual day returns after grace")
    eq(ev("ts=>lastClosedWithin(ts)",stop+12*60*60*1000),None,"strict exact 12h")
    page.clock.set_system_time(datetime.fromisoformat("2026-12-20T06:15:00-05:00"))
    click("#btnStart");eq(ev("cockpitDay()"),"2026-12-20","new running shift wins")
    ev("db.live=null;save();renderAll()")
    eq(ev("defaultWorkDay(new Date('2027-01-01T01:10:00').getTime())"),"2026-12-31","civil previous date crosses year")
    eq(ev("defaultWorkDay(new Date('2026-03-08T04:59:00').getTime())"),"2026-03-07","local cutoff across DST")
    nav("set")
    def imp(raw):
        page.evaluate("""() => {
          window.importToast = new Promise(resolve => {
            const observer = new MutationObserver(records => {
              for (const r of records) for (const n of r.addedNodes) {
                if (n.textContent?.startsWith('匯入完成')) { observer.disconnect(); resolve(true); }
              }
            });
            observer.observe(document.querySelector('#toastWrap'), {childList:true});
            setTimeout(() => { observer.disconnect(); resolve(false); }, 4000);
          });
        }""")
        page.locator("#importFile").set_input_files({"name":"test.json","mimeType":"application/json","buffer":raw})
        assert page.evaluate("window.importToast"), "import did not finish"
    imp(backup)
    eq(model()["shifts"],m["shifts"],"backup shift round-trip");eq(model()["deliveries"],m["deliveries"],"backup order round-trip");eq(model()["payouts"],[p],"bank date immutable")
    legacy=json.loads(backup)
    for group in ["shifts","deliveries"]:
        for r in legacy[group]:
            for k in ["workDate","workDayManual","shiftId"]:r.pop(k,None)
    imp(json.dumps(legacy).encode())
    eq(model()["shifts"][1]["workDate"],OLD,"legacy same id retains attribution");eq(len(model()["deliveries"]),1,"no duplication")
    # Import an independent legacy quick entry (3 orders, one row) and explicitly link on relabel.
    legacy={"deliveries":[{"id":"q1","date":NEXT,"pay":21,"tip":0,"platform":"dd","orders":3,"summary":True}],"shifts":[{"id":"s1","date":NEXT,"onlineMin":120,"breakMin":10,"waitMin":0,"segs":[{"s":"快記","e":""}]}],"payouts":[p],"platforms":m["platforms"]}
    imp(json.dumps(legacy).encode());nav("shifts");click("[data-sedit=s1]");setv("#smDate",OLD)
    page.locator("#smCandidates input").check(force=True);click("#smSave")
    eq(ev("ordersOn('2026-12-18')"),3,"explicitly included imported summary");eq(model()["deliveries"][0]["date"],NEXT,"legacy source date intact");eq(model()["shifts"][0]["segs"],legacy["shifts"][0]["segs"],"no fabricated clock")
    nav("dash");click("#btnDayEntry");setv("#dDate",OLD);eq(page.locator(".dr-orders").input_value(),"3","quick entry follows label");click("#dSave");eq(model()["deliveries"][0]["id"],"q1","quick edit stable id")
    def map_fixture():
        return ev('''() => {
          const date='2026-11-03',day='2026-11-02',segs=[{s:'01:49',e:'06:15'}],ref='claude-check';
          const src={shift_id:ref,[MAP_WORK]:day,[MAP_START]:date,[MAP_END]:date,start:'01:25',end:'06:28'};
          const ids=['ready','protected','ambiguous','weak','stale','unmatched'];
          const shifts=ids.map(id=>({id,date,segs:id==='stale'?[{s:'02:00',e:'07:00'}]:segs,onlineMin:266,breakMin:5,waitMin:12,note:'sample'}));
          Object.assign(shifts[1],{workDate:date,workDayManual:true});
          const entries=ids.map(id=>({app_shift_id:id,app_date:date,app_start:date+' 01:49',app_end:date+' 06:15',
            app_segs:segs,matched_claude_shift_id:id==='unmatched'?null:ref,[MAP_WORK]:day,overlap_min:id==='weak'?31:211}));
          entries.push({...entries[2]});
          const data={shifts:[src],app_shift_map:entries,stats_official_daily:[{pay:9000}],cash_tips:[{pay:27}]};
          const local={shifts,deliveries:[{id:'d1',date,shiftId:'ready',pay:16,tip:3},{id:'d2',date,shiftId:'ready',pay:7,tip:1,workDayManual:true}],platforms:[],payouts:[]};
          const plan=buildWorkMapPlan(data,local),result=applyWorkMapTo(plan,local);
          return {day,expect:plan.ct,changed:plan.changes.length,
            neverOverwroteActual:result.shifts[0].segs===local.shifts[0].segs&&result.shifts[0].date===date&&result.shifts[0].onlineMin===266,
            noFinancialImport:result.deliveries.length===2&&result.deliveries[0].pay===16&&result.deliveries[0].tip===3&&result.payouts.length===0,
            linkProtected:result.deliveries[0].workDate===day&&result.deliveries[1].workDate===undefined,
            idempotent:buildWorkMapPlan(data,result).changes.length===0};
        }''')
    mf=map_fixture();eq(mf["changed"],1,"explicit identity with matching original segments only")
    eq([mf["expect"][x] for x in ['conflicts','protected','weak','unmatched','linked']],[3,1,1,1,1],"skip ambiguous, stale, weak and manual")
    assert all(mf[x] for x in ['neverOverwroteActual','noFinancialImport','linkProtected','idempotent']),mf
    nav("ana");page.locator('.an-btn[data-r=all]').click(force=True);assert not errors,errors
    browser.close()
if __name__=="__main__":
    with sync_playwright() as pw:
        for mobile in [False,True]:exercise(pw,mobile)
    print("PASS: desktop and mobile work-day flows, Toronto DST, backups and exports")

