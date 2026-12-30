"""Single-leg calendar edits. Pass only affected case names. Synthetic data, no network."""
import argparse
import json
import os
import shutil
from datetime import datetime
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from linked_timeline_browser import make_seed, TZ, P, D, ORIGIN, KEY, ROOT
from achievements_assets import ASSETS, serve_assets

CASES = ('midnight', 'precision', 'first_overlap', 'second_overlap', 'gap',
         'stale', 'keep_quick', 'split', 'same_minute', 'empty_link', 'no_change', 'convert_quick', 'new_year')


def exercise(browser, case):
    data, _ = make_seed()
    first, second = data['shifts']
    target = 'leg1' if case in ('midnight', 'first_overlap','split') else 'leg2'
    if case in ('keep_quick', 'no_change'):
        second['q'].update(wt=4, br=1, on=8, details='keep')
        second['segs'].append({'s':'快記', 'e':''})
        second.update(waitMin=6, breakMin=1, onlineMin=21)
    if case=='convert_quick':
        data['shifts']=[dict(id='quick',date=P,workDate=P,segs=[{'s':'快記','e':''}],
            onlineMin=120,waitMin=10,breakMin=7,q=dict(on=120,wt=10,br=7,note='stay'),note='stay')]
        data['deliveries']=[]
    if case=='new_year':
        data['shifts']=[]
        data['deliveries']=[]
    ctx=browser.new_context(timezone_id='America/Toronto', service_workers='block',
        viewport={'width':390,'height':844}, has_touch=True, reduced_motion='reduce')
    def dispatch(route):
        url=urlsplit(route.request.url)
        if url.scheme+'://'+url.netloc==ORIGIN:
            if url.path=='/index.html':
                return route.fulfill(path=str(ROOT/'index.html'),content_type='text/html; charset=utf-8')
            if url.path[1:] in ASSETS:
                return serve_assets(route,ROOT)
        return route.abort()
    ctx.route('**/*', dispatch)
    page=ctx.new_page()
    errors=[]
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.set_default_timeout(4500)
    page.add_init_script(f'localStorage.setItem("{KEY}", {json.dumps(json.dumps(data))})')
    page.clock.set_fixed_time(datetime(2026,12,27,15,tzinfo=TZ))
    page.goto(ORIGIN+'/index.html?achievement-preview=1')
    loc=page.locator
    loc('#hamb').click()
    loc('.nav-btn[data-view=cal]').click()
    work_day='2026-12-31' if case=='new_year' else P
    loc(f'[data-k="{work_day}"]').click()
    standalone=case in ('convert_quick','new_year')
    loc('#calTl' if standalone else f'[data-ctimeline="{target}"]').click()
    assert loc('#tlSingleWrap').is_visible()
    def get():
        return page.evaluate('(k)=>localStorage.getItem(k)',KEY)
    before=get()
    if standalone:
        loc('#tlOnRows .tl-s').fill('22:00')
        loc('#tlOnRows .tl-e').fill('01:00')
        if case=='new_year':
            loc('#tlAddBr').click()
            loc('#tlPauseRows .tl-s').fill('00:03')
            loc('#tlPauseRows .tl-e').fill('00:13')
        else:
            page.once('dialog',lambda dialog:dialog.dismiss())
            loc('#tlSave').click()
            assert get()==before and loc('#tlModal').is_visible()
            page.once('dialog',lambda dialog:dialog.accept())
    elif case in ('midnight','gap','same_minute','keep_quick','split'):
        start,end={'midnight':('03:10','03:15'),'gap':('06:40','06:41'),
                   'same_minute':('06:46','06:46'),'keep_quick':('06:43','06:46'),
                   'split':('06:36','06:38')}[case]
        if case=='split':
            loc('#tlOnRows .tl-e').first.fill('06:35')
            loc('#tlAddOn').click()
            loc('#tlOnRows .tl-s').last.fill('06:37')
            loc('#tlOnRows .tl-e').last.fill('06:39')
        loc('#tlAddWt').click()
        row=loc('#tlPauseRows .tlrow').last
        row.locator('.tl-s').fill(start)
        row.locator('.tl-e').fill(end)
    elif case=='second_overlap':
        loc('#tlOnRows .tl-s').fill('06:38')
    elif case=='first_overlap':
        loc('#tlOnRows .tl-e').fill('06:44')
    elif case=='empty_link':
        loc('#tlOnRows .tl-del').click()
    elif case in ('precision','stale'):
        if case=='stale':
            page.evaluate("k=>{let d=JSON.parse(localStorage[k]);d.shifts[0].note='new';localStorage[k]=JSON.stringify(d)}",KEY)
            before=get()
        loc('#tlOnRows .tl-e').fill('06:58')
    loc('#tlSave').click()
    saved=get()
    doc=json.loads(saved)
    if standalone:
        row,=doc['shifts']
        check=not loc('#tlModal').is_visible() and row['onlineMin']==180 and not errors
        if case=='new_year':
            check=check and row['workDate']==work_day and row['breakSegs'][0]['startDate']=='2027-01-01' and row['breakMin']==10
        else:
            check=check and row['q']['on']==0 and row['q']['wt']==10 and row['breakMin']==7 and row['note']=='stay' and len(row['segs'])==1
        ctx.close()
        return dict(name=case,passed=check,detail=row['onlineMin'],errors=errors)
    a,b=doc['shifts']
    closed=not loc('#tlModal').is_visible()
    same=before==saved
    check=not closed and same and loc('.toast.err').count()>0
    detail='blocked' if check else 'not blocked'
    if case=='precision':
        detail=b['segs'][0]['startTs']-second['segs'][0]['startTs']
        check=closed and detail==0 and b['segs'][0]['e']=='06:58'
    elif case=='midnight':
        detail=a['waitSegs'][-1].get('startDate')
        check=closed and detail==D and a['waitSegs'][-1]['s']=='03:10'
    elif case=='keep_quick':
        detail=b['waitMin']
        check=closed and b['q']==second['q'] and detail==9 and b['segs']==second['segs'] and b['onlineMin']==21
    elif case=='no_change':
        check=closed and same
        detail='intact' if same else 'rewritten'
    untouched=(a==first if target=='leg2' else b==second) if case!='stale' else same
    check=check and untouched and doc['deliveries']==data['deliveries'] and not errors
    ctx.close()
    return dict(name=case, passed=check, detail=detail, errors=errors)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',choices=CASES,nargs='+')
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'))
        results=[]
        for case in dict.fromkeys(args.cases):
            row=exercise(browser,case)
            print(json.dumps(row),flush=True)
            results.append(row['passed'])
        browser.close()
    raise SystemExit(not all(results))
