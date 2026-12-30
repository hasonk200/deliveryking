"""Linked timeline regression cases. Synthetic records only, network blocked.
From the repository root, pass only the cases affected by your change, e.g.
CHROMIUM=/path/to/chromium python3 tests/timeline_edges.py precision untouched
"""
from linked_timeline_browser import (make_seed, sync_playwright, TZ, datetime, json,
    ASSETS, serve_assets, ROOT, urlsplit, ORIGIN, KEY, P, D, os, shutil, seg)
import sys
CASES = ('gap_wait', 'gap_rest', 'gap_inside', 'shorten', 'late', 'quick', 'untouched', 'no_op', 'same_leg', 'precision', 'boundary', 'zero', 'stale')

def case(browser,name,width,theme):
    seed,fix=make_seed()
    first,second=seed['shifts']
    if name in ('quick','untouched','no_op','same_leg'):
        first['q'].update(on=16,wt=7,br=3,legacy='preserve')
        first['onlineMin']+=16
        first['waitMin']+=7
        first['breakMin']+=3
        first['segs'].append({'s':'快記','e':''})
    if name=='gap_inside':
        second['segs']=[seg(D+'T06:42:30',D+'T06:45'),seg(D+'T06:47',D+'T06:55:30')]
        second['onlineMin']=11
    ctx=browser.new_context(timezone_id='America/Toronto',viewport={'width':width,'height':900},
        reduced_motion='reduce',service_workers='block',has_touch=width<800)
    def route(r):
        u=urlsplit(r.request.url)
        if u.scheme+'://'+u.netloc==ORIGIN:
            if u.path=='/index.html':return r.fulfill(path=str(ROOT/'index.html'),content_type='text/html; charset=utf-8')
            if u.path[1:] in ASSETS:return serve_assets(r,ROOT)
        return r.abort()
    ctx.route('**/*',route)
    page=ctx.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(3500)
    page.add_init_script(f"localStorage.setItem('{KEY}',{json.dumps(json.dumps(seed))});localStorage.setItem('achievement-preview.runlog.theme','{theme}')")
    page.clock.set_fixed_time(datetime(2026,12,27,15,tzinfo=TZ))
    page.goto(ORIGIN+'/index.html?achievement-preview=1')
    loc=page.locator
    if width<820:loc('#hamb').click()
    loc('.nav-btn[data-view=cal]').click()
    loc(f'[data-k="{P}"]').click()
    get=lambda:page.evaluate('(k)=>localStorage.getItem(k)',KEY)
    loc('#calTl').click()
    before=get()
    if name=='quick':
        loc('#tlImportFile').set_input_files({'name':'fix.json','mimeType':'application/json','buffer':json.dumps(fix).encode()})
        page.wait_for_function("document.querySelector('#tlImportStatus').textContent.includes('已預覽')")
    elif name in ('untouched','precision'):
        loc('[data-leg-id=leg2] .tl-leg-on .tl-e').fill('06:58')
    elif name=='same_leg':
        loc('[data-leg-id=leg1] .tl-leg-pause .tl-type').first.select_option('wt')
    elif name=='shorten':
        loc('[data-leg-id=leg2] .tl-leg-on .tl-e').fill('06:49')
    elif name=='stale':
        page.evaluate("k=>{let data=JSON.parse(localStorage[k]);data.shifts[0].note='another tab';localStorage[k]=JSON.stringify(data)}",KEY)
        before=get()
        loc('[data-leg-id=leg2] .tl-leg-on .tl-e').fill('06:58')
    elif name!='no_op':
        kind,a,b={'gap_wait':('wt','06:40','06:41'),'gap_rest':('br','06:40','06:41'),
            'gap_inside':('wt','06:44','06:48'),'boundary':('wt','06:42','06:45'),
            'zero':('br','06:53','06:53'),'late':('br','06:54','06:56')}[name]
        loc('[data-leg-id=leg2] [data-leg-add='+kind+']').click()
        row=loc('[data-leg-id=leg2] .tl-leg-pause .tlrow').last
        row.locator('.tl-s').fill(a)
        row.locator('.tl-e').fill(b)
    loc('#tlSave').click()
    saved=get()
    data=json.loads(saved)
    orig=json.loads(before)
    a,b=data['shifts']
    closed=not loc('#tlModal').is_visible()
    intact=data['deliveries']==orig['deliveries'] and data['payouts']==orig['payouts']
    ok=not closed and before==saved
    info='blocked' if ok else 'saved'
    if name=='quick':
        info=f"waitMin={a['waitMin']}"
        ok=closed and a['waitMin']==22 and b['waitMin']==4 and a['q']==first['q'] and a['segs']==first['segs']
    elif name=='no_op':
        ok=closed and before==saved
        info=f"unchanged={before==saved}"
    elif name=='untouched':
        ok=closed and a==orig['shifts'][0] and b['segs'][0]['e']=='06:58'
        info=f"untouched={a==orig['shifts'][0]}"
    elif name=='same_leg':
        ok=closed and a['q']==first['q'] and a['segs']==first['segs'] and a['breakMin']==3 and a['waitMin']==7+round(sum((s['endTs']-s['startTs'])/60000 for s in a['waitSegs']))
        info=f"quick={a['q']['wt']}"
    elif name=='precision':
        ok=closed and b['segs'][0]['startTs']==second['segs'][0]['startTs'] and b['segs'][0]['e']=='06:58'
        info=f"start_delta={(b['segs'][0]['startTs']-second['segs'][0]['startTs'])//1000}s"
    elif name=='boundary':
        ok=closed and b['waitSegs'][-1]['startTs']==second['segs'][0]['startTs']
        info=f"delta={(b['waitSegs'][-1]['startTs']-second['segs'][0]['startTs'])//1000}s"
    ctx.close()
    return dict(name=name,width=width,theme=theme,passed=ok and intact and not errors,detail=info,errors=errors)

if __name__=='__main__':
    selected=list(dict.fromkeys(sys.argv[1:]))
    if not selected or set(selected).difference(CASES):
        sys.exit('Specify affected cases from: ' + ', '.join(CASES))
    result=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'))
        for i,name in enumerate(selected):
            item=case(browser,name,[390,375,1280][i%3],['dark','light'][i%2])
            print(json.dumps(item),flush=True)
            result.append(item)
        browser.close()
    sys.exit(not all(it['passed'] for it in result))
