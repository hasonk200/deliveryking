"""Wait-fix import acceptance, via calendar buttons and a real file chooser.
Synthetic fixtures only. All requests are served locally or aborted; no Firebase.
Run: CHROMIUM=/path/to/chromium python tests/wait_fix_browser.py
"""
from copy import deepcopy
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import shutil
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright
from achievements_assets import ASSETS, serve_assets

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:4087'
K = '2026-12-24'
KEY = 'achievement-preview.runlog.v1'
TZ = ZoneInfo('America/Toronto')


def pair(s, e):
    return {'s': s, 'e': e}


def fixture(exact, split):
    actual = '2026-12-25' if split else K  # work date is not necessarily the physical date
    def row(s, e, second=0, **fields):
        result = dict(s=s, e=e, **fields)
        if exact:
            for clock, key in [(s, 'start'), (e, 'end')]:
                t = datetime.fromisoformat(actual+'T'+clock).replace(tzinfo=TZ, second=second)
                if clock < '18:44':
                    t += timedelta(days=1)
                result[key+'Date'] = t.date().isoformat()
                result[key+'Ts'] = int(t.timestamp() * 1000)
        return result
    on = ([row('18:44','22:30',4), row('23:05','03:14',7)] if split
          else [row('18:44','03:14',4, sourceKind='fixture')])
    breaks = [row('18:51','19:34',31,memo='keep this break')]
    waits = [row('21:05','21:27',9), row('23:14','00:06',18),
             row('00:50','01:33',42, memo='unchanged', opaque={'n':7},t='original metadata'), row('22:00','22:00')]
    target = {'id':'target','date':actual,'workDate':K,'km':19.5,'note':'synthetic',
              'segs':on, 'waitSegs':waits,'breakSegs':breaks,'onlineMin':475 if split else 510,
              'breakMin':43,'waitMin':122 if split else 117, 'extra':'untouched',
              'q':{'on':0,'br':0,'wt':5 if split else 0,'km':1.25,'note':'keep','extra':'keep'}}
    other = dict(id='distinct',date=K if split else '2026-12-20',segs=[pair('08:00','09:00')],km=42,
                 onlineMin=60,breakMin=0,waitMin=0, waitSegs=[], breakSegs=[])
    seed = dict(shifts=[target,other],deliveries=[dict(id='order',date=K,pay=19.75,tip=2.08,orders=3,
                 platform='dd',shiftId='target')],payouts=[dict(id='p',date=K,amount=21.83,platform='dd')])
    file = dict(type='runlog-wait-fix',version=1,workDate=K,shift=pair('18:44','03:14'),
                original={'waits':[pair(g['s'],g['e']) for g in reversed(waits) if g['s']!=g['e']],
                          'breaks':[pair('18:51','19:34')],'gaps':[]},
                waits=[pair('23:14','23:19'),pair('00:01','00:06'),pair('00:50','01:33')],
                changes=[{'action':'replace','why':'synthetic commentary'}], source='synthetic.md')
    return seed, file


def exercise(browser, width, exact, split):
    seed, fix = fixture(exact, split)
    ctx = browser.new_context(viewport={'width':width,'height':844}, service_workers='block',
                              timezone_id='America/Toronto',reduced_motion='reduce')
    def dispatch(route):
        url = urlsplit(route.request.url)
        if url.scheme+'://'+url.netloc == ORIGIN:
            if url.path == '/index.html':
                return route.fulfill(path=str(ROOT/'index.html'),content_type='text/html; charset=utf-8')
            if url.path[1:] in ASSETS:
                return serve_assets(route,ROOT)
        return route.abort()
    ctx.route('**/*', dispatch)
    ctx.add_init_script('if (!sessionStorage.seeded) {localStorage.setItem('+json.dumps(KEY)+','+
                        json.dumps(json.dumps(seed))+');sessionStorage.seeded=1}')
    page = ctx.new_page()
    errors=[]
    page.on('pageerror', lambda e:errors.append(str(e)))
    page.clock.set_fixed_time(datetime(2026,12,26,15,tzinfo=TZ))
    page.goto(ORIGIN+'/index.html?achievement-preview=1')
    if width<820:
        page.locator('#hamb').click()
    page.locator('.nav-btn[data-view=cal]').click()
    page.locator('[data-k="'+K+'"]').click()
    entry = page.locator('[data-ctimeline="target"]' if split else '#calTl')
    def open_editor():
        entry.click()
        expect(page.locator('#tlModal')).to_be_visible()
    open_editor()
    status=page.locator('#tlImportStatus')
    def store():
        return page.evaluate('()=>Object.fromEntries(Object.entries(localStorage))')
    def document():
        return json.loads(store()[KEY])
    def draft():
        return page.locator('#tlOnRows .tlrow,#tlPauseRows .tlrow').evaluate_all(
            """ds=>ds.map(d=>[...d.querySelectorAll('input,select')].map(i=>i.value).concat([d.original]))""")
    def upload(value, expected=None, raw=False):
        data=value if raw else json.dumps(value).encode()
        with page.expect_file_chooser() as choice:
            page.locator('#tlImport').click()
        choice.value.set_files({'name':'synthetic.json','mimeType':'application/json','buffer':data})
        if expected:
            expect(status).to_contain_text(expected)
    reports=[]
    def case(name):
        reports.append(name)
    initial=store(); orig=draft(); before=document()
    bounds=page.locator('#tlAddWt,#tlImport').evaluate_all(
        "els=>els.map(e=>{let r=e.getBoundingClientRect();return [r.top,r.bottom,r.left,r.right]})")
    assert bounds[1][0]>=bounds[0][1] and bounds[1][2]>=0 and bounds[1][3]<=width
    case('separate 390px-safe import button')
    # Every failure must leave ALL draft controls (including originals) and all storage keys unchanged.
    def reject(name, f, message, raw=False):
        current=draft(); storage=store(); upload(f,message,raw)
        assert draft()==current and store()==storage,name
        case(name)
    reject('reject full backup',seed,'不是 v1')
    reject('reject invalid JSON',b'{invalid UTF8\xff','無法讀取 JSON',True)
    reject('reject oversized file',b' '*262145,'檔案太大',True)
    reject('reject wrong version',dict(fix,version='1'),'不是 v1')
    reject('reject other work day',dict(fix,workDate='2026-12-25'),'不是目前班日')
    reject('reject impossible date',dict(fix,workDate='2026-02-30'),'無效')
    reject('reject changed first on',dict(fix,shift=pair('18:45','03:14')),'上線或收工')
    reject('reject changed last off',dict(fix,shift=pair('18:44','03:13')),'上線或收工')
    reject('reject break drift',dict(fix,original=dict(fix['original'],breaks=[])),'休息時段')
    reject('reject stale original waits',dict(fix,original=dict(fix['original'],waits=[])),'等單時段')
    reject('reject non-HH:MM',dict(fix,waits=[pair('9:00','10:00')]),'無效')
    reject('reject oversized list',dict(fix,waits=[pair('20:10','20:12')]*201),'無效')
    reject('reject zero corrected wait',dict(fix,waits=[pair('00:04','00:04')]),'無效')
    reject('reject overlapping waits',dict(fix,waits=[pair('23:58','00:04'),pair('00:03','00:06')]),'重疊')
    reject('reject wait overlaps break',dict(fix,waits=[pair('19:04','19:36')]),'重疊')
    reject('reject outside shift',dict(fix,waits=[pair('02:59','03:16')]),'不在同一段')
    if split:
        reject('reject crossing split-shift gap',dict(fix,waits=[pair('22:25','23:08')]),'離線空檔')
        reject('reject entirely inside split-shift gap',dict(fix,waits=[pair('22:33','22:59')]),'離線空檔')
    # A healthy preview can be fully empty; this is not deletion of a shift.
    upload(dict(fix,waits=[]),'已預覽 0')
    assert page.locator('#tlPauseRows .tlrow').count()==1 and store()==initial
    page.locator('#tlCancel').click();open_editor();assert draft()==orig
    case('valid empty replacement, cancel restores untouched state')
    # Same-minute adjacent edges may contain seconds which must not be rounded inward.
    upload(dict(fix,waits=[pair('18:44','18:51'),pair('19:34','19:40')]),'已預覽 2')
    edited=[x[-1] for x in draft() if x[-1].get('s')=='19:34'][0]
    if exact:assert edited['startTs']==seed['shifts'][0]['breakSegs'][0]['endTs']
    assert store()==initial
    page.locator('#tlCancel').click();open_editor()
    case('reuse exact edges when adjacent to a break or online boundary')
    # Some OS pickers return the selection after the modal has been reopened.
    with page.expect_file_chooser() as late:
        page.locator('#tlImport').click()
    page.locator('#tlCancel').click();open_editor()
    late.value.set_files({'name':'late.json','mimeType':'application/json','buffer':json.dumps(fix).encode()})
    assert draft()==orig and store()==initial
    expect(status).to_be_empty();case('stale native picker cannot target the reopened editor')
    # A slow File.text return after closing/reopening the same shift must never land in the new draft.
    page.evaluate("""()=>{const text=File.prototype.text;File.prototype.text=function(){
      File.prototype.text=text;const file=this;return new Promise(resolve=>window.completeWaitRead=()=>resolve(text.call(file)))}}""")
    upload(fix)
    page.wait_for_function("typeof window.completeWaitRead==='function'")
    page.locator('#tlCancel').click();open_editor();page.evaluate('completeWaitRead()')
    assert draft()==orig and store()==initial
    expect(status).to_be_empty();case('closed or reopened editor drops stale async file')
    # Unknown import fields are never spread into stored records.
    decorated=deepcopy(fix);decorated['waits'][0].update(pay=99999,startTs=2,note='not imported')
    upload(decorated,'已預覽 3')
    assert store()==initial and all('not imported' not in str(x) for x in draft())
    if not split:
        summary=page.locator('#tlSummary').inner_text()
        assert all(text in summary for text in ('8h 30m','43m','53m','6h 54m')),summary
    case('audit preview, correct total and zero storage writes')
    prev=draft();upload(fix,'已經是修正後')
    assert draft()==prev and store()==initial
    case('idempotent reimport of unsaved preview')
    reject('bad second file leaves good preview intact',dict(fix,shift=pair('01:01','02:02')),'上線或收工')
    page.locator('#tlCancel').click();open_editor()
    assert store()==initial and draft()==orig
    case('cancel undoes the preview')
    upload(fix,'已預覽 3');page.locator('#tlSave').click();expect(page.locator('#tlModal')).to_be_hidden()
    after=document();saved=after['shifts'][0]
    assert saved['waitMin']==(58 if split else 53) and len(saved['waitSegs'])==3
    assert saved['waitSegs'][2]==before['shifts'][0]['waitSegs'][2]  # also check metadata / old minute-only shape
    assert saved['waitSegs'][0]['startDate']==seed['shifts'][0]['date']
    assert saved['waitSegs'][1]['startDate']==(datetime.fromisoformat(seed['shifts'][0]['date'])+timedelta(days=1)).date().isoformat()
    if exact:
        assert saved['waitSegs'][0]['startTs']==seed['shifts'][0]['waitSegs'][1]['startTs']
        assert saved['waitSegs'][1]['endTs']==seed['shifts'][0]['waitSegs'][1]['endTs']
    a=deepcopy(before);b=deepcopy(after)
    for d in (a,b):
        for key in ('waitMin','waitSegs'): del d['shifts'][0][key]
        d.pop('achievementLedger',None)  # this derived cache is maintained by the existing save()
    assert a==b,'other rows, income, counts, km, on, break, quick metadata, notes or unknown fields changed'
    case('save: only target waits and wait total change, real dates and original seconds retain')
    page.reload()
    if width<820:page.locator('#hamb').click()
    page.locator('[data-view=cal]').click();page.locator('[data-k="'+K+'"]').click();open_editor()
    after_store=store()
    upload(dict(fix,waits=list(reversed(fix['waits']))),'已經是修正後');page.locator('#tlSave').click()
    assert store()==after_store
    case('reload and save same corrected file is a no-op')
    open_editor()
    reverse=dict(fix,original=dict(fix['original'],waits=fix['waits']),waits=[pair('19:34','19:40')])
    upload(reverse,'已預覽 1')
    # Simulate data arriving between the open and the explicit save; even a seconds change is stale.
    if exact:
        page.evaluate("db.shifts.find(s=>s.id==='target').waitSegs[0].startTs+=1")
    else:
        page.evaluate("db.shifts.find(s=>s.id==='target').waitMin+=1")
    page.locator('#tlSave').click();expect(status).to_contain_text('班次已改變')
    assert store()==after_store and page.locator('#tlModal').is_visible()
    case('stale save cannot overwrite newer source')
    assert not errors,errors
    ctx.close()
    print(f'PASS {width}px '+('exact' if exact else 'legacy')+('/split' if split else '/single')+f': {len(reports)} checks',flush=True)
    return len(reports)


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or None,
                                   args=['--no-sandbox','--disable-background-networking'])
        total=sum(exercise(browser,w,exact,split) for w in (390,1280) for exact,split in
                  ((True,False),(False,False),(True,True),(False,True)))
        browser.close()
    print('PASS: '+str(total)+' browser scenario checks; all network isolated')
