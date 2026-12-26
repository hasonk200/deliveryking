"""Browser-only, synthetic acceptance and mobile captures for RUNLOG's awards.

Run: python3 tests/achievements-browser.py [--screenshots /outside/repo]
Set CHROMIUM for a system Chrome. Optional --fonts points to an offline mirror
containing stylesheet.css and its relative woff2 files. No requests leave Playwright.
The Firebase adapter below is an isolated, in-memory double, not an emulator
attached to a project. Screenshots never read files supplied by the user.
"""
from argparse import ArgumentParser
from copy import deepcopy
from datetime import datetime
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:4058'
TODAY = '2030-09-11'
PLATFORMS = [
    {'id': 'ue', 'name': 'Uber Eats', 'color': '#17d17c'},
    {'id': 'dd', 'name': 'DoorDash', 'color': '#ff5a3c'},
    {'id': 'pd', 'name': 'Panda Delivery', 'color': '#ffa130'},
]
SEED = 'achievement-check'
def synthetic():
    def shift(sid, day, start, end, duration, *, work=None, km=0, extra=None):
        d = dict(id=sid, date=day, workDate=work or day, km=km, onlineMin=duration,
                 breakMin=15, waitMin=25, segs=[{'s':start, 'e':end}], note='')
        d.update(extra or {})
        return d
    shifts = [
        shift('a','2030-09-02','22:30','03:30',300,km=16.2),
        shift('b','2030-09-03','20:00','01:00',300,km=24),
        shift('c','2030-09-06','14:00','19:00',300,km=21.3),
        # Sunday work-day, Monday real start; time-of-day is not the work-day.
        shift('d','2030-09-09','02:00','03:00',60,work='2030-09-08',km=4.7),
        # Same work-day but two real shifts. Neither is a dual-platform run.
        shift('e1','2030-09-09','05:00','10:00',300,km=18),
        shift('e2','2030-09-09','22:00','03:00',300,km=17),
        shift('f','2030-09-10','快記','',270,km=9.8),
        shift('g','2030-09-11','11:00','16:00',300,km=27),
    ]
    def row(id_, sid, platform, pay, tip, orders=None, summary=False, **extra):
        s=next(s for s in shifts if s['id']==sid)
        d=dict(id=id_,shiftId=sid,platform=platform, date=s['date'], workDate=s['workDate'],
               pay=pay, tip=tip, store='每日快記' if summary else '練習商店', note='')
        if orders is not None: d['orders']=orders
        if summary: d['summary']=True
        return {**d, **extra}
    rows=[
        row('a-u','a','ue',230,70,27,True), row('a-d','a','dd',15,15),
        row('a-r','a','dd',20,0,store='DoorDash reimbursement',note='reimbursement only; no deliveries'),
        row('b-d','b','dd',225,25,25,True),
        row('b-s','b','ue',5,15.01),
        row('c-u','c','ue',179.99,0,8,True),
        row('d-d','d','dd',0,0),
        row('e1-u','e1','ue',110,0,10,True), row('e2-d','e2','dd',190,0,20,True),
        row('f-d','f','dd',200,0,20,True),
        row('g-u','g','ue',145.75,0,8,True),row('g-d','g','dd',154.25,0,8,True),
    ]
    return dict(profile={'name':'練習帳戶','goal':427,'cpm':0.42},platforms=deepcopy(PLATFORMS),
                deliveries=rows, shifts=shifts, live=None,
                achievements={'tipGod':1433188800000, 'hr35':1433275200000,'ord100':1433361600000},
                payouts=[dict(id='bank-example',date='2030-09-05',platform='pd',amount=33.4,note='測試')])

def eq(a,b,msg):
    if a != b: raise AssertionError(f'{msg}: expected {b!r}; got {a!r}')

def report_fixture(sample):
    shift=next(s for s in sample['shifts'] if s['id']=='a')
    d, end = shift['date'], '2030-09-03'
    report={'shift_id':'synthetic-source-A','所屬班日_shift_date':d,
            '實際日期_actual_start_date':d,'收工日期_actual_end_date':end,'start':'22:30','end':'03:30',
            'time_min':{'online_excl_meal':270},'uber_km':16.2,
            'revenue':{'uber':300,'doordash':30,'reimbursement':20,'total':350},
            'orders':{'uber':27,'doordash':1,'total':28},
            'order_rows':[
                {'plat':'ue','seq':1,'orders':1,'tip':24.57,'fare':8},
                {'plat':'ue','seq':2,'orders':3,'tip':31.8,'fare':30},
            ]}
    mapping={'app_shift_id':'a','matched_claude_shift_id':'synthetic-source-A',
        'app_date':d,'app_segs':deepcopy(shift['segs']),'app_start':d+' 22:30',
        'app_end':end+' 03:30','overlap_min':300,'所屬班日_shift_date':d}
    return {'shifts':[report],'app_shift_map':[mapping]}

def compare_boundaries(page,sample):
    def calc(src, day=TODAY):
        return page.evaluate("({src,day})=>DKAchievements.compute(src,{today:day})",{'src':src,'day':day})
    def B(m,id_):return next(b for b in m['badges'] if b['id']==id_)
    def tiny():
        return {'profile':{'goal':13},'platforms':deepcopy(PLATFORMS),'achievements':{},
                'shifts':[],'deliveries':[],'payouts':[]}
    from datetime import timedelta,date
    ledger=tiny(); days=[]
    for wk in range(4):
        monday=date(2030,8,12)+timedelta(weeks=wk)
        for offset, pay in ((0,356.36),(2,223.13),(4,220.51)):
            day=(monday+timedelta(days=offset)).isoformat();days.append(day)
            ledger['deliveries'].append({'id':'x-'+day,'date':day,'workDate':day,'platform':'ue','orders':1,'pay':pay,'tip':0})
    done=calc(ledger);eq(B(done,'attWeeks4')['earnedDate'],'2030-09-06','third actual delivery day completes fourth week')
    eq(B(done,'chain800x3')['earnedDate'],'2030-08-30','weekly chain dates third threshold crossing')
    silver=done['week']['rows'][0];eq((silver['count'],silver['streak'],silver['longest']),(4,4,4),'unfinished empty current week does not break chain')
    skipped=deepcopy(ledger); del skipped['deliveries'][3:6]
    missing=calc(skipped)
    eq((missing['week']['rows'][0]['count'],missing['week']['rows'][0]['longest']),(3,2),'missing finished week interrupts series')
    assert B(missing,'attWeeks4')['status']!='unlocked'
    # Exactly at threshold, single cents, three qualifying tiers, and arbitrary weekly goal.
    edge=tiny()
    edge['deliveries']=[{'id':'e','date':'2030-09-09','platform':'ue','orders':1,'pay':799.99,'tip':0}]
    assert B(calc(edge),'week800')['status']!='unlocked'
    edge['deliveries'][0]['tip']=0.01
    eq(B(calc(edge),'week800')['earnedDate'],'2030-09-09','799.99 + 0.01 qualifies without rounding errors')
    edge['profile']['goal']=8701
    eq(B(calc(edge),'week800')['earnedDate'],'2030-09-09','profile goal independent')
    edge['deliveries'][0]['pay']=1200
    result=calc(edge);eq(result['week']['cents'],120001,'keep overage')
    eq([r['count'] for r in result['week']['rows']],[1,1,1],'tier qualification includes every lower level')
    # Overnight crossing at the local year boundary belongs to Sunday, not Monday.
    old=tiny();old['deliveries']=[{'id':'x','date':'2030-01-07','workDate':'2030-01-06','workDayManual':True,
        'orders':2,'platform':'pd','pay':71,'tip':0},{'id':'y','date':'2030-01-08','workDate':'2030-02-31','platform':'pd','pay':70,'tip':0}]
    oldr=calc(old,'2030-01-08')
    eq(B(oldr,'ord1')['earnedDate'],'2030-01-06','user-selected work date controls historical awards')
    eq(oldr['week']['cents'],7000,'invalid date falls back to actual, different week stays separate')
    # The tip boundary is strict: +0.01 is sufficient, equal is not; day summaries do not qualify.
    for x, qualify in ((30,False),(30.01,True)):
        tip=tiny();tip['deliveries']=[{'id':'tt','date':TODAY,'orders':1,'platform':'dd','pay':10,'tip':x,'store':'Test café'}]
        eq(B(calc(tip),'tipGod')['status']=='unlocked',qualify,'customer tip strict boundary')
    summary=tiny();summary['deliveries']=[{'id':'tt','date':TODAY,'platform':'dd','pay':72,'tip':93,'orders':10,'summary':True}]
    m=calc(summary)
    eq(B(m,'tipBig')['status'],'pending','daily summary not customer evidence, unknown ≠ zero')
    zero=tiny();zero['deliveries']=[{'id':'reim','date':TODAY,'platform':'dd','pay':12,'tip':0,
        'note':'DoorDash reimbursement only, no deliveries'}]
    assert B(calc(zero),'ord1')['status']!='unlocked'
    zero['deliveries'].append({'id':'proper-old','date':TODAY,'platform':'pd','pay':4,'tip':0})
    eq(B(calc(zero),'ord1')['earnedDate'],TODAY,'legitimate old no-orders row still counts as one')
    # Make sure weekend bonuses, platform thresholds, same-day distinct shifts, missing time
    # and duplicate weather notes survive imports without accidental inference.
    fs=page.evaluate("d=>DKFacts.facts(d)",sample)
    src=fs['shifts'];eq(len(src),len(sample['shifts']),'no automatic workDay-only merging')
    p=next(s for s in src if 'f' in s['appIds']);eq(p['startMinute'],None,'untimed quick note has no start hour')
    eq(p['eligibleMinutes'],None,'unqualified meal field excluded')
    score=calc(sample)
    eq(B(score,'mixed1')['value'],3,'only real dual-platform shifts include completed deliveries')
    eq(B(score,'wknd50')['value'],1,'Sunday shift manually assigned for Monday actual record')
    more=deepcopy(sample);more['platforms'].append({'id':'later','name':'Future platform','color':'#789abc'})
    eq(B(score,'allPlat')['earnedDate'],B(calc(more),'allPlat')['earnedDate'],'adding a platform cannot undo two-platform totals')
    # Exercise the Toronto timezone independently of the machine, at DST and an actual UTC day boundary.
    toronto=page.evaluate("""()=>['2030-03-10T04:59:00Z','2030-03-10T05:00:00Z',
      '2030-11-03T05:30:00Z','2030-11-03T06:30:00Z'].map(x=>DKFacts.torontoDay(Date.parse(x)))""")
    eq(toronto,['2030-03-09','2030-03-10','2030-11-03','2030-11-03'],'Toronto DST civil dates')
    # Evidence-dedup test: app + report agree on mileage, time and fare; do not add them again.
    report=report_fixture(sample);private=deepcopy(sample)
    prep=page.evaluate("({r,d})=>DKFacts.prepareEvidence(r,d)",{'r':report,'d':private})
    private['achievementEvidence']=prep
    verified=calc(private);V=lambda id_:B(verified,id_)
    eq(V('tipBig')['value'],2457,'stacked $31.80 trip is not one customer')
    assert V('tipGod')['status']!='unlocked'
    eq(B(score,'km100')['value'],V('km100')['value'],'same-source km never double counted')
    eq(score['week']['cents'],verified['week']['cents'],'attachment cannot import duplicate income')
    # Arbitrary recipient corrections, exact earned/pending tests use test-generated dates only.
    mismatch=deepcopy(report);mismatch['app_shift_map'][0]['app_date']='2030-09-01'
    bad=page.evaluate("({r,d})=>DKFacts.prepareEvidence(r,d)",{'r':mismatch,'d':private})
    assert not bad.get('links'),'unmatched source not attached'


def route_isolated(ctx,fonts,counts):
    # No browsing, HTTP server, Firebase emulator, network fallback, or auth.
    def dispatch(r):
        u=urlsplit(r.request.url)
        path=u.path.rsplit('/',1)[-1]
        if u.scheme in ('http','https') and u.netloc=='127.0.0.1:4058':
            allowed=(path in {'index.html','app-icon.svg','manifest.json','sw.js'} or
                     re.fullmatch(r'achievements?[-\w]*\.(js|css)',path))
            if allowed and (ROOT/path).is_file():
                mime=mimetypes.guess_type(path)[0] or 'application/octet-stream'
                return r.fulfill(path=str(ROOT/path),content_type=mime + ('; charset=utf-8' if not mime.startswith('image/') else ''))
        if fonts is not None and u.hostname=='fonts.googleapis.com':
            if path=='css2':
                return r.fulfill(path=str(fonts/'stylesheet.css'),content_type='text/css')
            if re.fullmatch(r'asset-[a-f0-9]+\.woff2',path) and (fonts/path).is_file():
                return r.fulfill(path=str(fonts/path),content_type='font/woff2')
        if u.hostname and any(x in u.hostname for x in ('firebase','firestore','googleapis')) and u.hostname != 'fonts.googleapis.com':
            counts['unexpected_cloud'].append(u.hostname)
        return r.abort()
    ctx.route('**/*',dispatch)

def exercise(pw,width,shots=None,fonts=None):
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or None,
                               args=['--no-sandbox','--disable-background-networking'])
    ctx=browser.new_context(viewport={'width':width,'height':844},service_workers='block',
                            timezone_id='America/Toronto',locale='zh-HK',reduced_motion='reduce',accept_downloads=True)
    counts={'unexpected_cloud':[]}
    route_isolated(ctx,fonts,counts)
    ctx.add_init_script("""if(!localStorage.getItem('runlog.fb')) localStorage.setItem('runlog.fb',JSON.stringify({auto:false,docKey:'awards-fixture'}));""")
    page=ctx.new_page(); page.set_default_timeout(5500); errors=[]
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.clock.install(time=datetime.fromisoformat(TODAY+'T16:45:00-04:00'))
    page.goto(ORIGIN+'/index.html',wait_until='load')
    ready=page.locator('#view-dash.active'); assert ready.count()==1
    def go(where):
        if width<820 and not page.locator('.sidebar').evaluate("e=>e.classList.contains('open')"):
            page.locator('#hamb').click()
        page.locator('.nav-btn[data-view="'+where+'"]').click()
        assert page.locator('#view-'+where).is_visible()
    def raw():
        return page.evaluate("JSON.parse(localStorage.getItem('runlog.v1')||'null')")
    def check_raw(actual,expected,label):
        for k in ('shifts','deliveries','platforms','payouts','achievements','profile'):
            eq(actual[k],expected[k],label+' '+k)
    def import_file(data):
        go('set')
        page.evaluate("""()=>{window.__awardMessages=[];window.__oldObserver?.disconnect();
          const root=document.querySelector('#toastWrap');window.__oldObserver=new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(n=>{if(n.nodeType===1)__awardMessages.push(n.textContent)})));
          __oldObserver.observe(root,{childList:true});}""")
        buff=json.dumps(data,ensure_ascii=False).encode('utf8')
        page.locator('#importFile').set_input_files({'name':SEED+'.json','mimeType':'application/json','buffer':buff})
        page.wait_for_function("""()=>window.__awardMessages.some(t=>/匯入|驗證完成|核對完成|相同備份已核對/.test(t))""")
        errs=page.evaluate("window.__awardMessages.filter(t=>/失敗|不正確/.test(t))");eq(errs,[],'valid fixture imports')
    def awards():
        return page.evaluate("(date)=>DKAchievements.compute(db,{today:date})",TODAY)
    def badge(state,id_):
        bs=[b for b in state['badges'] if b['id']==id_]
        if len(bs)!=1: raise AssertionError(f'Missing/duplicate award {id_}: {len(bs)}')
        return bs[0]
    def isolated_ledger(data):
        return page.evaluate("({data,date})=>DKAchievements.compute(data,{today:date})",
                             {'data':data, 'date':TODAY})
    def count_summary_notifications():
        page.clock.run_for(3500)
        notes=page.evaluate("window.__awardMessages")
        assert sum('解鎖' in n or '成就' in n or '紀錄突破' in n for n in notes)<=1,notes
    sample=synthetic()
    import_file(sample);count_summary_notifications()
    check_raw(raw(),sample,'source is read-only')
    go('achv'); page.wait_for_selector('#achvBody .achv-card[data-av-badge]')
    total_card=page.locator('#view-achv [data-achv-tools]')
    tools_modal=page.locator('#achvToolsModal')
    badge_modal=page.locator('#achvBadgeModal')
    def open_tools(tab=None):
        if not tools_modal.is_visible():
            total_card.click()
        assert tools_modal.is_visible(), 'original total progress card opens secondary tools'
        if tab:tools_modal.locator('[data-av-tab="'+tab+'"]').click()
        return tools_modal
    def close_overlay(modal):
        page.keyboard.press('Escape')
        assert not modal.is_visible(), 'Escape should close the secondary panel'

    model=awards(); snapshot=raw()['achievementLedger']
    if width==390: compare_boundaries(page,sample)
    eq(badge(model,'ord1')['earnedDate'],'2030-09-02','first completion earned on historical work day')
    eq(badge(model,'ord100')['earnedDate'],'2030-09-10','cumulative historical first earned date')
    eq(badge(model,'tipBig')['earnedDate'],'2030-09-03','strict >15 excludes exactly 15 and day summaries')
    assert badge(model,'tipGod')['status']!='unlocked','legacy timestamp or $70 daily sum unlocked a customer tip'
    eq(model['week']['cents'],80000,'cents and selected week')
    rows={r['targetCents']:r for r in model['week']['rows']}
    eq([rows[v]['count'] for v in [80000,100000,120000]],[2,0,0],'fixed weekly levels')
    eq(rows[80000]['firstDay'],'2030-09-06','weekly exact cents boundary')
    eq(rows[80000]['longest'],2,'consecutive weeks')
    n_verified=sum(b['status']=='unlocked' for b in model['badges'])
    hdr=re.findall(r'\d+',page.locator('#achvCount').inner_text())
    eq([int(x) for x in hdr],[n_verified,len(model['badges'])],'verified total and denominator')
    assert int(re.search(r'\d+',page.locator('#achvPct').inner_text()).group())==int(n_verified/len(model['badges'])*100+0.5)
    widget=page.locator('#achvBody')
    eq(widget.locator('.achv-grid > .achv-card').count(),len(model['badges'])-2,'all except the two optional long daily challenges use the original card grid')
    eq(page.locator('#view-achv .page-head .sub').inner_text(),'你的外送生涯勳章。每一次突破都值得紀念。','original page intro')
    assert not tools_modal.is_visible() and not badge_modal.is_visible()
    assert not widget.locator('[data-av-week],[data-av-filter],[data-av-pb]').count(),'new tools never replace classic badge grid'
    if shots and width==390:
        shots.mkdir(parents=True,exist_ok=True)
        for theme in ('dark','light'):
            if page.locator('html').get_attribute('data-theme')!=theme:page.locator('#themeBtn').click()
            page.evaluate('window.scrollTo(0,0)');page.clock.run_for(750)
            page.evaluate('document.fonts.ready')
            page.screenshot(path=str(shots/f'RUNLOG-awards-{theme}-390.png'),animations='disabled')
            week=open_tools('weekly').locator('[data-av-week]').first
            assert week.is_visible()
            week.screenshot(path=str(shots/f'RUNLOG-week-{theme}-390.png'),animations='disabled')
            close_overlay(tools_modal)
        page.evaluate('window.scrollTo(0,0)')
    overflow=page.evaluate("()=>({width:innerWidth,content:document.documentElement.scrollWidth})")
    assert overflow['content']<=overflow['width']+1,overflow
    total_card.focus();page.keyboard.press('Enter')
    assert tools_modal.is_visible(),'keyboard opens the secondary tools'
    assert page.evaluate("document.querySelector('#achvToolsModal').contains(document.activeElement)"),'keyboard focus enters the opened tools'
    open_tools('filter')
    for v in ('unlocked','locked','pending','all'):
        btn=tools_modal.locator(f'[data-av-filter="{v}"]');btn.click()
        assert btn.evaluate("e=>e.getAttribute('aria-pressed')==='true'||e.getAttribute('aria-selected')==='true'")
    close_overlay(tools_modal)
    assert total_card.evaluate('e=>e===document.activeElement'),'tools returns focus to original card'
    b=widget.locator('[data-av-badge="ord1"]')
    eq(b.locator('.name').inner_text(),'菜鳥上路','old award name remains unchanged')
    eq(b.locator('.meta .date').inner_text(),'2030/9/2','earned date uses original date typography')
    b.focus();page.keyboard.press('Enter')
    assert badge_modal.is_visible(),'keyboard opens badge evidence'
    assert '2030' in badge_modal.inner_text(),badge_modal.inner_text()
    close_overlay(badge_modal)
    assert b.evaluate('e=>e===document.activeElement'),'badge modal restores focus'
    # Generic in-app backup/restore and JSON import are part of the user's real path.
    go('set');page.locator('#historyName').fill('示範還原點');page.locator('#historySave').click()
    snap_id=page.locator('#historyList [data-history-restore]').first.get_attribute('data-history-restore')
    with page.expect_download() as dl:page.locator('#btnJson').click()
    exported=json.loads(Path(dl.value.path()).read_bytes()); check_raw(exported,sample,'export unchanged')
    eq(exported['achievementLedger'],snapshot,'derived evidence survives backup')
    history_count=page.locator('#historyList [data-history-restore]').count()
    import_file(exported);count_summary_notifications()
    eq(page.locator('#historyList [data-history-restore]').count(),history_count,'identical import never creates another restore point')
    eq(raw()['achievementLedger'],snapshot,'round trip ledger does not drift')
    page.reload(wait_until='load');go('achv')
    eq(raw()['achievementLedger'],snapshot,'reload leaves award dates and evidence unchanged')
    eq(awards()['badges'],model['badges'],'same data recomputes the same badge records')
    # Add separate trip/time evidence using the on-screen selector and confirmation.
    source=report_fixture(sample)
    def evidence_upload(value):
        proof=open_tools('sources')
        inp=proof.locator('[data-av-evidence-file]')
        det=proof.locator('details').filter(has=inp).last
        if det.count() and not det.evaluate('e=>e.open'):det.locator(':scope > summary').click()
        inp.set_input_files({'name':'synthetic-trips.json','mimeType':'application/json',
                            'buffer':json.dumps(value,ensure_ascii=False).encode()})
    bad=deepcopy(source);bad['app_shift_map'][0]['app_date']='2030-09-01'
    evidence_upload(bad);page.wait_for_function("document.querySelector('#toastWrap').innerText.includes('沒有對到本機班次')")
    assert not page.locator('#cModal').is_visible() and 'achievementEvidence' not in raw()
    evidence_upload(source);page.locator('#cOk').click()
    page.wait_for_function("Boolean(JSON.parse(localStorage.getItem('runlog.v1')).achievementEvidence)")
    check_raw(raw(),sample,'evidence does not touch ledger sources')
    evidence_model=awards()
    eq(badge(evidence_model,'tipBig')['value'],2457,'browser attached single-customer evidence')
    assert badge(evidence_model,'tipGod')['status']!='unlocked'
    eq(next(p for p in evidence_model['pbs'] if p['key']=='tripTip')['value'],3180,'stacked trip shown separately')
    evsnapshot=raw();evidence_upload(source)
    page.wait_for_function("document.querySelector('#toastWrap').innerText.includes('相同證據')")
    eq(raw(),evsnapshot,'idempotent repeated evidence attachment')
    if tools_modal.is_visible():close_overlay(tools_modal)
    # Restore the exact pre-evidence ledger in this sandbox, no cloud account involved.
    go('set');page.locator('[data-history-restore="'+snap_id+'"]').click();page.locator('#cOk').click()
    page.wait_for_function("!JSON.parse(localStorage.getItem('runlog.v1')).achievementEvidence")
    eq(raw()['achievementLedger'],snapshot,'restore removes later evidence and recomputes valid thresholds')
    # Weather stays in optional achievements tools, not the unchanged shift editor.
    go('shifts');page.locator('[data-sedit="a"]').click()
    assert not page.locator('#shiftModal [data-ach-weather]').count(),'shift editor still uses the original layout'
    page.locator('#smCancel').click();go('achv')
    weatherTools=open_tools('sources')
    weatherTools.locator('summary').filter(has_text='成就天氣標籤').click()
    weatherTools.locator('[data-av-weather-shift]').select_option('a')
    weather=weatherTools.locator('[data-av-weather-tag="rain"]')
    weather.click();eq(weather.get_attribute('aria-pressed'),'true','accessible weather toggle')
    weatherTools.locator('[data-av-weather-save]').click();updated=raw()
    slocal=next(s for s in updated['shifts'] if s['id']=='a')
    eq(slocal.get('weatherTags'),['rain'],'weather persisted in selected shift')
    eq({k:v for k,v in slocal.items() if k!='weatherTags'},sample['shifts'][0],'weather does not alter original shift data')
    # Correct the only >15 individual customer tip; its old verified state must retract.
    go('dels');page.select_option('#delRange','all')
    page.locator('[data-act="edit"][data-id="b-s"]').click()
    page.locator('#fTip').fill('15.00');page.locator('#fSave').click();go('achv')
    assert badge(awards(),'tipBig')['status']!='unlocked','in-app correction revalidates the ledger'
    # Recompute on source correction; do not delete legacy badges or alter unrelated records.
    reduced=deepcopy(sample)
    reduced['deliveries']=[d for d in reduced['deliveries'] if d['id'] in ('a-d','a-r')]
    import_file(reduced);count_summary_notifications();go('achv')
    assert badge(awards(),'ord100')['status']!='unlocked'
    eq(raw()['achievements'],sample['achievements'],'legacy-only stamps preserved')
    go('set');page.locator('[data-history-restore="'+snap_id+'"]').click();page.locator('#cOk').click()
    page.wait_for_function("JSON.parse(localStorage.getItem('runlog.v1')).deliveries.length>2")
    go('achv');check_raw(raw(),sample,'history restore')
    eq(raw()['achievementLedger'],snapshot,'history restoration deterministically revalidates')
    go('set')
    # In-memory stub: challenge the exact same remote-apply entry point used by UI.
    remote=deepcopy(reduced);remote['achievementLedger']=exported['achievementLedger']
    page.evaluate("""remote=>{window.fixtureCloud={value:JSON.stringify(remote),reads:0,writes:0,listener:null};
      const fs={getFirestore(){return{}},doc(_db,...path){
        if(path.join('/')!=='users/fixture-user/apps/deliveryking-awards-fixture')throw Error('unexpected fixture path');
        return {fixture:true}},getDoc(){fixtureCloud.reads++;
        return Promise.resolve({exists:()=>true,data:()=>({json:fixtureCloud.value,device:'other',ts:1})})},
        onSnapshot(ref,callback){fixtureCloud.listener=callback;return ()=>fixtureCloud.listener=null},
        setDoc(ref,data){fixtureCloud.writes++;fixtureCloud.value=data.json;return Promise.resolve()}};
      const auth={getAuth:()=>({}),setPersistence:async()=>{},getRedirectResult:async()=>null,
        onAuthStateChanged(_auth,cb){cb({uid:'fixture-user'});return ()=>{}}};
      fbLib={app:{getApps:()=>[],initializeApp:()=>({name:'isolated-fixture'})},fs,auth};
    }""",remote)
    page.evaluate('window.__awardMessages=[]');page.locator('#fbPull').click();page.locator('#cOk').click()
    page.wait_for_function('window.fixtureCloud.reads>0 && fbState.connected');go('achv');count_summary_notifications()
    assert badge(awards(),'ord100')['status']!='unlocked','stale remote ledger must be revalidated'
    check_raw(raw(),remote,'mock remote apply preserves source')
    eq(page.evaluate('fixtureCloud.writes'),0,'remote pull never echoed stale/derived data')
    page.evaluate("""d=>{fixtureCloud.value=JSON.stringify(d);fixtureCloud.listener({data:()=>({json:fixtureCloud.value,device:'other-test-device',ts:2})})}""",exported)
    eq(raw()['achievementLedger'],snapshot,'mock Firebase subscription restores dates/evidence')
    go('set');page.locator('#fbDisconnect').click()
    assert not errors,errors
    eq(counts['unexpected_cloud'],[],'no real Firebase or data API request')
    if width==390:
        alternate=browser.new_context(viewport={'width':390,'height':844},service_workers='block',
                                      timezone_id='Asia/Tokyo',locale='zh-HK',reduced_motion='reduce')
        route_isolated(alternate,fonts,counts)
        alternate.add_init_script("localStorage.setItem('runlog.fb',JSON.stringify({auto:false}));")
        p=alternate.new_page();p.clock.install(time=datetime.fromisoformat('2030-09-09T03:59:00+00:00'))
        p.goto(ORIGIN+'/index.html')
        destination=p.evaluate("()=>[new Date().getDay(),achievementToday(),getAchievementModel().week.start]")
        eq(destination,[1,'2030-09-08','2030-09-02'],'Toronto Sunday selected when device is already Monday')
        # Start from an old local database without platforms/workDate. Preserve its exact original
        # form in the downloadable restore point, while giving the active legacy data usable defaults.
        oldlocal={'profile':{'name':'舊練習帳號'},
                  'shifts':[{'id':'legacy-k','date':'2030-09-04','segs':[{'s':'08:00','e':'12:10'}]}],
                  'deliveries':[{'id':'legacy-o','date':'2030-09-04','platform':'dd','pay':18,'tip':4}],
                  'payouts':[],'achievements':{'hr50':1277000000}}
        alternate.add_init_script(
            "if(!sessionStorage.testSeeded){localStorage.setItem('runlog.v1',"+
            json.dumps(json.dumps(oldlocal,ensure_ascii=False))+
            ");sessionStorage.testSeeded='yes';}")
        m=alternate.new_page();m.clock.install(time=datetime.fromisoformat('2030-09-09T03:59:00+00:00'))
        m.goto(ORIGIN+'/index.html')
        m.wait_for_function("Boolean(JSON.parse(localStorage.getItem('runlog.v1')).achievementLedger)")
        m.locator('#hamb').click();m.locator('.nav-btn[data-view=set]').click()
        found=m.locator('#historyList .vrow').filter(has_text='成就升級前原始版本')
        eq(found.count(),1,'cold legacy startup keeps a single original restore point')
        oldid=found.locator('[data-history-restore]').get_attribute('data-history-restore')
        with m.expect_download() as original_download:found.locator('[data-history-download]').click()
        original_json=json.loads(Path(original_download.value.path()).read_bytes())
        eq(original_json,oldlocal,'original legacy backup downloadable without injected defaults')
        m.reload();m.locator('#hamb').click();m.locator('.nav-btn[data-view=set]').click()
        eq(m.locator('#historyList .vrow').filter(has_text='成就升級前原始版本').count(),1,'no duplicate cold-start migration')
        # Restore through the actual button. A double migration should neither erase nor duplicate data.
        m.locator('[data-history-restore="'+oldid+'"]').click();m.locator('#cOk').click()
        recovered=m.evaluate("JSON.parse(localStorage.getItem('runlog.v1'))")
        for k in ('shifts','payouts','deliveries','achievements'):eq(recovered[k],oldlocal[k],'raw legacy restored '+k)
        eq(recovered['achievementLedger']['earned']['ord1']['earnedDate'],'2030-09-04','legacy rollback reverified')
        assert any(p['id']=='dd' for p in recovered['platforms'])
        alternate.close()
    ctx.close();browser.close()
    return {'width':width,'synthetic_badges':len(model['badges']),'synthetic_unlocked':n_verified}

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots',type=Path,help='external directory to save synthetic 390px screenshots')
    parser.add_argument('--fonts',type=Path,help='optional offline production-font mirror')
    parser.add_argument('--width',nargs='*',type=int,default=[390,1180])
    args=parser.parse_args()
    if args.screenshots and args.screenshots.resolve().is_relative_to(ROOT):
        parser.error('Save screenshots outside of the checkout.')
    with sync_playwright() as p:
        for w in args.width: print('PASS',exercise(p,w,args.screenshots,args.fonts),flush=True)
