"""Matched-content visual regression against the authentic pre-upgrade RUNLOG view.

  python3 tests/classic_achievement_parity.py --fonts /path/to/local/font/mirror
Optional --screenshots=/outside/source records the matched original and classic views.
The baseline's actual renderer supplies its own strings, groups, unlocks and dates;
only that controlled synthetic UI model is shared so new catalogue content cannot
be mistaken for a styling change. Every browser request is intercepted locally.
"""
from argparse import ArgumentParser
from datetime import datetime
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

from achievements_assets import is_achievement_asset, serve_assets

ROOT = Path(__file__).resolve().parents[1]
BASE = '891bcf1b314b67e5dfef93665c361459d914eb13'
ORIGIN = 'http://127.0.0.1:4081'
NOW = datetime.fromisoformat('2031-09-21T10:15:00-04:00')
OLD_STAMPS = {
    key: int(datetime.fromisoformat(f'2031-09-{4+idx:02d}T11:00:00-04:00').timestamp() * 1000)
    for idx, key in enumerate(['streak3','ord1','ord10','ord50','day100','day200','tot1k','tip100','night10','km100'])
}
SEED = {'profile':{'name':'風格比對'},'shifts':[],'deliveries':[],'payouts':[],
        'achievements':OLD_STAMPS,'live':None,'platforms':[
            {'id':'ue','name':'Uber Eats','color':'#17d17c'},
            {'id':'dd','name':'DoorDash','color':'#ff5a3c'},
            {'id':'pd','name':'Panda Delivery','color':'#ffa130'},
        ]}

def route_isolated(ctx, old, new, fonts):
    def serve(r):
        url = r.request.url
        u = urlsplit(url)
        name = u.path.rsplit('/',1)[-1]
        if url in (ORIGIN + '/original',ORIGIN + '/classic'):
            return r.fulfill(content_type='text/html; charset=utf-8',body=old if url.endswith('/original') else new)
        if is_achievement_asset(url,ORIGIN):
            return serve_assets(r,ROOT)
        if u.hostname=='fonts.googleapis.com' and fonts:
            if name=='css2':
                return r.fulfill(path=str(fonts/'stylesheet.css'),content_type='text/css')
            if re.fullmatch(r'asset-[a-f0-9]+\.woff2',name) and (fonts/name).is_file():
                return r.fulfill(path=str(fonts/name),content_type='font/woff2')
        return r.abort()
    ctx.route('**/*',serve)

# Compare every card and category, not just the first. Exact style and layout
# assertions remain strict even if Chromium's raster compositor varies slightly.
METRICS = """() => {
  const root=document.querySelector('#view-achv'),base=root.getBoundingClientRect();
  const select='.page-head,.page-head h1,.page-head .sub,.card,.card h3,.achv-head,#achvCount,.bar,#achvBar,#achvPct,.achv-cat,.achv-cat span,.achv-grid,.achv-card,.achv-card div,.achv-card span';
  const fields='boxSizing display position fontFamily fontSize fontWeight lineHeight letterSpacing color backgroundImage backgroundColor borderTopColor borderTopWidth borderRadius marginTop marginBottom paddingTop paddingLeft paddingBottom paddingRight opacity filter boxShadow gridTemplateColumns gap alignItems justifyContent transform'.split(' ');
  return [...root.querySelectorAll(select)].map(e=>{
    const box=e.getBoundingClientRect(),css=getComputedStyle(e);
    const isText=e.children.length===0||e.classList.contains('achv-cat');
    return {tag:e.tagName,className:e.className,text:isText?e.textContent.trim():null,
      geometry:[box.left-base.left,box.top-base.top,box.width,box.height],
      style:fields.map(k=>css[k]),
      before:getComputedStyle(e,'::before').content,after:getComputedStyle(e,'::after').content};
  });
}"""
OLD_MODEL = """() => ({
  badges: ACHIEVEMENTS.map(a => {
    const ts=db.achievements[a.id], d=ts?new Date(ts):null;
    const earnedDate=d?[
        String(d.getFullYear()).padStart(4,'0'),String(d.getMonth()+1).padStart(2,'0'),
        String(d.getDate()).padStart(2,'0')
      ].join('-'):null;
    return {id:a.id,category:a.cat,icon:a.icon,name:a.name,description:a.desc,tier:a.tier,
      earnedDate,target:10,value:d?10:0,unit:'單',status:d?'unlocked':'locked',evidence:[]};
  }),pbs:[],weeks:[],week:{start:'2031-09-15',end:'2031-09-21',cents:0,rows:[]},
  calculatedDay:'2031-09-21',newIds:[],evidenceInfo:{}
})"""

def diff(a,b):
    assert a.size==b.size,(a.size,b.size)
    ch=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
    bands=ch.split()
    merged=ImageChops.lighter(ImageChops.lighter(bands[0],bands[1]),bands[2])
    hist=merged.histogram()
    return {'pixels':sum(hist[1:]),'maxDelta':max(i for i,v in enumerate(hist) if v),
            'bbox':merged.getbbox()}

def capture(browser,old,new,fonts,width,theme,out):
    ctx=browser.new_context(viewport={'width':width,'height':844},device_scale_factor=1,
        locale='zh-HK',timezone_id='America/Toronto',service_workers='block',reduced_motion='reduce')
    route_isolated(ctx,old,new,fonts)
    source=json.dumps(json.dumps(SEED,ensure_ascii=False))
    ctx.add_init_script("if(!localStorage.getItem('runlog.v1'))localStorage.setItem('runlog.v1',"+source+");"+
        "localStorage.setItem('runlog.fb',JSON.stringify({auto:false,docKey:''}));"+
        "localStorage.setItem('runlog.theme',"+json.dumps(theme)+");")
    pair={};contexts=[]
    model=None
    for variant in ('original','classic'):
        page=ctx.new_page();page.set_default_timeout(6000);errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.clock.install(time=NOW)
        page.goto(ORIGIN+'/'+variant,wait_until='load')
        page.evaluate("() => switchView('achv')")
        if variant=='original':
            model=page.evaluate(OLD_MODEL)
            assert any(x['status']=='unlocked' for x in model['badges'])
            assert any(x['status']=='locked' for x in model['badges'])
            # Match the requested display-only hide in the old comparison DOM;
            # do not change original totals or any element that remains visible.
            page.evaluate("""() => {
              const defs=ACHIEVEMENTS, cards=[...document.querySelectorAll('#achvBody .achv-card')];
              for (const id of ['streak14','streak30']) cards[defs.findIndex(a=>a.id===id)].remove();
            }""")
        else:
            page.evaluate("(model)=>DKView.render(document.querySelector('#achvBody'),model)",model)
            assert not page.locator('#achvToolsModal').is_visible()
            assert not page.locator('#achvBadgeModal').is_visible()
        page.evaluate('document.fonts.ready')
        if fonts:
            loaded=page.evaluate("""()=>[...new Set([...document.fonts].filter(x=>x.status==='loaded').map(x=>x.family.replace(/['"]/g,'')))]""")
            assert 'Noto Sans TC' in loaded and 'Barlow' in loaded,loaded
        page.mouse.move(0,0)
        body=page.locator('#view-achv')
        body.evaluate('el=>el.scrollIntoView({block:"start",behavior:"instant"})')
        raw=body.screenshot(animations='disabled',caret='hide')
        if out:
            (out/f'RUNLOG-{variant}-{theme}-{width}.png').write_bytes(raw)
        pair[variant]=(page.evaluate(METRICS),Image.open(BytesIO(raw)))
        assert body.locator('.achv-card').count()==sum(b['id'] not in ('streak14','streak30') for b in model['badges'])
        assert not errors,errors
        # Leave both pages open until all measurements: identical CSS font cache and viewport.
        contexts.append(page)
    a,b=pair['original'][0],pair['classic'][0]
    if a!=b:
        for idx,(left,right) in enumerate(zip(a,b)):
            if left!=right:
                raise AssertionError(f'{width}px {theme} first differences at visual node {idx}: {left!r} / {right!r}')
        raise AssertionError(f'{width}px {theme} visual node count changed: {len(a)} vs {len(b)}')
    comparison=diff(pair['original'][1],pair['classic'][1])
    # Any change greater than four levels in an 8-bit color channel is a real
    # visible change, not the occasional glyph antialiasing/tile variance.
    assert comparison['maxDelta']<=4 and comparison['pixels']<=200,(width,theme,comparison)
    ctx.close()
    return {'width':width,'theme':theme,'same_visual_nodes':len(a),**comparison}

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--fonts',type=Path,help='local copy of deployed font stylesheet and subsets')
    p.add_argument('--screenshots',type=Path,help='directory outside the repository for fixture screenshots')
    p.add_argument('--width',type=int,nargs='+',default=[360,390,1180])
    p.add_argument('--baseline-ref',default=BASE)
    p.add_argument('--baseline-html',type=Path,help='optional exact original index.html instead of git lookup')
    a=p.parse_args()
    if a.screenshots:
        if a.screenshots.resolve().is_relative_to(ROOT):
            p.error('Screenshot output must be outside the repository.')
        a.screenshots.mkdir(parents=True,exist_ok=True)
    old=a.baseline_html.read_text() if a.baseline_html else subprocess.check_output(
        ['git','show',a.baseline_ref+':index.html'],cwd=ROOT,text=True,encoding='utf-8')
    new=(ROOT/'index.html').read_text()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or None,
                            args=['--no-sandbox','--disable-background-networking'])
        cases=[capture(b,old,new,a.fonts,w,theme,a.screenshots)
               for w in a.width for theme in ('dark','light')]
        b.close()
    report={'baseline':a.baseline_ref,'identical_pixels':sum(c['pixels']==0 for c in cases),'cases':cases}
    if a.screenshots:
        (a.screenshots/'classic-parity.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)
