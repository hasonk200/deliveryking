"""Isolated calendar acceptance for a late order after clock-out. No remote requests or live accounts."""
from copy import deepcopy
from datetime import datetime
import csv, json, os, shutil
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from playwright.sync_api import expect, sync_playwright
from achievements_assets import ASSETS, serve_assets
ROOT=Path(__file__).resolve().parents[1]
ORIGIN='http://127.0.0.1:4071'
KEY='achievement-preview.runlog.v1'
TZ=ZoneInfo('America/Toronto')
D='2026-12-27'
P='2026-12-26'

def seg(s,e):
    a,b=[datetime.fromisoformat(t).replace(tzinfo=TZ) for t in [s,e]]
    return dict(s=s[11:16],e=e[11:16],startDate=s[:10],endDate=e[:10],startTs=int(a.timestamp()*1000),endTs=int(b.timestamp()*1000))

def row(id,date,work,s,e,mins):
    return dict(id=id,date=date,workDate=work,segs=[seg(s,e)],closedAt=seg(s,e)['endTs'],
                onlineMin=mins,breakMin=0,waitMin=0,breakSegs=[],waitSegs=[],km=1,note=id)

def seed():
    a=row('prev',P,P,P+'T22:00',D+'T06:30',510)
    b=row('now',D,D,D+'T06:42:07',D+'T06:55:07',13)
    a['waitSegs']=[seg(P+'T23:10',P+'T23:20')];a['waitMin']=10
    b['breakSegs']=[seg(D+'T06:49',D+'T06:51')];b['breakMin']=2
    def order(id,day,shift,pay,tip,**kw):
        return dict(id=id,date=D,workDate=day,platform='dd',shiftId=shift,pay=pay,tip=tip,time='06:47',**kw)
    return dict(shifts=[a,b],deliveries=[order('first',P,'prev',10,1),order('last',D,'now',20,2),
        order('manual',D,'now',3,0,workDayManual=True),order('independent',D,None,4,0)],
        payouts=[dict(id='bank',date=D,platform='dd',amount=40)],custom={'preserve':True})

def run(browser,width,cloud):
    ctx=browser.new_context(viewport={'width':width,'height':844},timezone_id='America/Toronto',service_workers='block')
    def dispatch(r):
        u=urlsplit(r.request.url)
        if u.scheme+'://'+u.netloc==ORIGIN:
            if u.path in ('/','/index.html'):return r.fulfill(path=str(ROOT/'index.html'),content_type='text/html; charset=utf-8')
            if u.path[1:] in ASSETS:return serve_assets(r,ROOT)
        return r.abort()
    ctx.route('**/*',dispatch)
    ctx.add_init_script("if(!localStorage.getItem("+json.dumps(KEY)+"))localStorage.setItem("+json.dumps(KEY)+","+json.dumps(json.dumps(seed()))+");")
    p=ctx.new_page();errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.clock.set_fixed_time(datetime.fromisoformat(D+'T09:00').replace(tzinfo=TZ))
    p.goto(ORIGIN+'/index.html?achievement-preview=1')
    if width<820:p.locator('#hamb').click()
    p.locator('.nav-btn[data-view=cal]').click()
    p.locator('[data-k="'+D+'"]').click()
    p.locator('#calTl').click()
    def store():return p.evaluate('Object.fromEntries(Object.entries(localStorage))')
    def content():return json.loads(store()[KEY])
    base=content();initial=store()
    p.locator('#tlJoin').click()
    details=p.locator('#tlJoinDetails')
    for term in [D+' 06:42',P+' 22:00','1 班 · 2 段','上線 ONLINE8h 43m','休息 BREAK2m','等單 WAIT10m','2 單','$33.00','12m中間離線']:
        expect(details).to_contain_text(term)
    # 12m07s gap rounds to 12 minutes; periods themselves keep their exact timestamps.
    assert store()==initial
    p.locator('#tlJoinCancel').click();assert store()==initial
    p.locator('#tlAddWt').click();p.locator('#tlJoin').click()
    expect(p.locator('#tlJoinStatus')).to_contain_text('未儲存')
    p.locator('#tlPauseRows .tlrow').last.locator('.tl-del').click()
    p.locator('#tlJoin').click()
    # Another tab's update after preview must survive. Restore the test key after checking.
    other=ctx.new_page();other.goto(ORIGIN+'/index.html?achievement-preview=1')
    other.evaluate("([k])=>{let d=JSON.parse(localStorage[k]);d.external=1;localStorage[k]=JSON.stringify(d)}",[KEY])
    p.locator('#tlJoinConfirm').click()
    expect(p.locator('#tlJoinStatus')).to_contain_text('更新')
    assert content()['external']==1 and not content()['shifts'][1].get('continuationOf')
    other.evaluate('([k,v])=>localStorage.setItem(k,v)',[KEY,initial[KEY]])
    other.close()
    p.evaluate('fbPushing=true');p.locator('#tlJoin').click()
    expect(p.locator('#tlJoinStatus')).to_contain_text('雲端正在同步')
    p.evaluate('fbPushing=false')
    if cloud:
        p.evaluate("""() => {
          window.cloudFixture={raw:JSON.stringify(db),calls:0,sets:0,mode:'conflict'};
          fbState.connected=true;fbState.ref={firestore:{}};
          fbState.fs={async runTransaction(_db,action){
            const c=cloudFixture;c.calls++;
            if(c.mode==='offline')throw Object.assign(new Error('offline'),{code:'unavailable'});
            for(let attempt=0;attempt<2;attempt++){
              const val=c.mode==='conflict'?JSON.stringify({...JSON.parse(c.raw),anotherDevice:1}):c.raw;
              let update=null;await action({get:async()=>({exists:()=>true,data:()=>({json:val})}),
                set:(ref,d,options)=>{if(!options.merge||ref!==fbState.ref)throw Error('wrong target');update=d;}});
              // First simulated attempt loses the write precondition. Commit only the next attempt.
              if(attempt===1&&update){c.raw=update.json;c.sets++;}
            }
          }};
        }""")
        for mode,reason in [('conflict','雲端資料與預覽不同'),('offline','unavailable')]:
            p.evaluate('(m)=>cloudFixture.mode=m',mode);p.locator('#tlJoin').click()
            assert content()==base
            p.locator('#tlJoinConfirm').click();expect(p.locator('#tlJoinStatus')).to_contain_text(reason)
            assert content()==base and p.evaluate('cloudFixture.sets')==0
        p.evaluate('cloudFixture.mode="normal"')
    p.locator('#tlJoin').click()
    p.locator('#tlJoinConfirm').click()
    expect(p.locator('#tlModal')).not_to_be_visible()
    expect(p.locator('#calDayTitle')).to_contain_text('/'.join([P[:4],str(int(P[5:7])),str(int(P[8:10]))]))
    expect(p.locator('#calDayShift')).to_contain_text('1 班 · 2 段')
    expect(p.locator('#calDayStats')).to_contain_text('$33.00')
    after=content();want=deepcopy(base)
    if cloud:
        assert p.evaluate('cloudFixture.sets')==1
        assert p.evaluate('JSON.parse(cloudFixture.raw)')==after
    want['shifts'][1].update(workDate=P,continuationOf='prev',workDayManual=True)
    want['deliveries'][1]['workDate']=P
    assert {k:v for k,v in want.items() if k!='achievementLedger'}=={k:v for k,v in after.items() if k!='achievementLedger'}
    p.locator('[data-ctimeline=now]').click();expect(p.locator('#tlJoin')).to_be_disabled()
    expect(p.locator('#tlJoin')).to_be_hidden();expect(p.locator('#tlUnjoin')).to_be_visible()
    # Planner rejects ambiguous records, including ones that might be the most recent,
    # while a same-day continuation and a third segment joining a chain both remain valid.
    cases=p.evaluate("""(raw)=>{
      function test(edit,id='now'){let x=structuredClone(raw);edit(x);try{let p=joinPlan(x,id);return [p.day,p.parts]}catch(e){return e.message}}
      const earlier=structuredClone(raw.shifts[0]),later=structuredClone(raw.shifts[1]);
      return [
        test(d=>d.live={startTs:1}),test(d=>d.shifts[0].id='now'),
        test(d=>d.shifts.push({...earlier,id:'dupe-end'})),
        test(d=>d.shifts[0].segs[0].endTs=later.segs[0].startTs+1000),
        test(d=>d.shifts[1].segs[0].endTs=d.shifts[1].segs[0].startTs),
        test(d=>d.shifts.push({id:'legacy',date:raw.shifts[0].date,segs:[{s:'22:00',e:'01:00'}]})),
        test(d=>d.shifts=d.shifts.slice(1)),test(d=>d.shifts[1].workDate=earlier.workDate),
        test(d=>{d.shifts[1].workDate=earlier.workDate;d.shifts[1].continuationOf='prev';
          let g={...later.segs[0],startTs:later.segs[0].endTs+60000,endTs:later.segs[0].endTs+300000};d.shifts.push({...later,id:'third',segs:[g]})},'third'),
        test(d=>d.shifts[1].continuationOf='prev')
      ];
    }""",seed())
    assert all(word in text for word,text in zip(['收工','重複','重疊','重疊','起訖','定位','12 小時'],cases[:7])),cases
    assert cases[7:9]==[[P,2],[P,3]] and '重複' in cases[9],cases
    # Both export entry points agree. Exports are synthetic and downloaded locally.
    p.locator('#tlCancel').click();p.evaluate("switchView('set')")
    with p.expect_download() as dl:p.locator('#btnCsv').click()
    with open(dl.value.path(),encoding='utf-8-sig') as f: exported=list(csv.DictReader(f))
    assert sorted((x['date'],x['work_date'],x['total']) for x in exported)==sorted([
        (D,P,'11.00'),(D,P,'22.00'),(D,D,'3.00'),(D,D,'4.00')])
    with p.expect_download() as dl:p.locator('#btnJson').click()
    backup=json.loads(Path(dl.value.path()).read_text(encoding='utf-8-sig'))
    assert backup['shifts']==after['shifts'] and backup['deliveries']==after['deliveries']
    p.evaluate("switchView('cal')")
    p.locator('[data-ceditshift=now]').click()
    p.evaluate("(d)=>{const f=document.querySelector('#smDate');f.value=d;f.dispatchEvent(new Event('change'))}",D)
    p.locator('#smSave').click();expect(p.locator('#cMsg')).to_contain_text('接駁會解除')
    p.locator('#cCancel').click();assert content()==after
    p.locator('#smSave').click();p.locator('#cOk').click()
    assert content()['shifts'][1]['workDate']==D and 'continuationOf' not in content()['shifts'][1]
    # 解除接駁 is the same edit in one step: join again, cancel once, then unlink.
    if not cloud:
        p.locator('[data-k="'+D+'"]').first.click();p.locator('#calTl').click()
        p.locator('#tlJoin').click();p.locator('#tlJoinConfirm').click();expect(p.locator('#tlModal')).not_to_be_visible()
        joined=content();p.locator('[data-ctimeline=now]').click();p.locator('#tlUnjoin').click()
        expect(details).to_contain_text('解除後班日 '+D);p.locator('#tlJoinCancel').click();assert content()==joined
        p.locator('#tlUnjoin').click();p.locator('#tlJoinConfirm').click()
        p.locator('.join-undo button').click();assert {k:v for k,v in content().items() if k!='achievementLedger'}=={k:v for k,v in joined.items() if k!='achievementLedger'}
        p.locator('[data-ctimeline=now]').click();p.locator('#tlUnjoin').click();p.locator('#tlJoinConfirm').click()
        got=content();assert got['shifts'][1]['workDate']==D and 'continuationOf' not in got['shifts'][1]
        assert [d['workDate'] for d in got['deliveries']]==[d['workDate'] for d in base['deliveries']]
        # The linked card unlinks one named segment directly; cancelling returns to the calendar.
        p.locator('[data-k="'+D+'"]').first.click();p.locator('#calTl').click();p.locator('#tlJoin').click();p.locator('#tlJoinConfirm').click()
        expect(p.locator('#tlModal')).not_to_be_visible();joined=content();cut=p.locator('[data-cunlink]');expect(cut).to_have_count(1)
        cut.click();expect(details).to_contain_text('解除後班日 '+D);p.locator('#tlJoinCancel').click()
        expect(p.locator('#tlModal')).not_to_be_visible();expect(cut).to_be_focused();assert content()==joined
        cut.click();p.locator('#tlJoinConfirm').click();assert 'continuationOf' not in content()['shifts'][1]
        # 收工 offers the link only when joinPlan accepts it, and never writes by itself.
        p.locator('.nav-btn[data-view=dash]').click();expect(p.locator('#joinNudge')).to_be_hidden()
        before=content();p.evaluate("joinNudge='now';renderAll()");expect(p.locator('#joinNudge')).to_be_visible();assert content()==before
        p.locator('#joinNudgeGo').click();expect(p.locator('#tlJoinPreview')).to_be_visible();p.locator('#tlJoinCancel').click();assert content()==before
        p.locator('#joinNudgeNo').click();expect(p.locator('#joinNudge')).to_be_hidden()
        p.evaluate("joinNudge='prev';renderAll()");expect(p.locator('#joinNudge')).to_be_hidden()
    assert not errors,errors
    print(f'PASS {width}px cloud={cloud}: real calendar / preview / cancel / dirty draft / stale tab / sync guard / {P} → {D} / totals / immutable rows / duplicate / 10 planner guards.')
    ctx.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or None,args=['--no-sandbox'])
        for width in (390,1280):
            for cloud in (False,True):run(browser,width,cloud)
        D,P='2027-01-01','2026-12-31'
        run(browser,390,False)
        browser.close()
