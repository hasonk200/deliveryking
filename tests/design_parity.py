from pathlib import Path
import json,os,sys
from datetime import datetime
from PIL import Image,ImageChops,ImageDraw
from playwright.sync_api import sync_playwright
from achievements_assets import is_achievement_asset,serve_assets
R=Path(__file__).resolve().parents[1];OUT=Path(sys.argv[1]).resolve();FONTS=Path(sys.argv[2]).resolve();BASE=Path(sys.argv[3]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
old=BASE.read_text();new=(R/'index.html').read_text()
import re
pat=r'<link href="https://fonts.googleapis.com/css2\?[^"]+" rel="stylesheet">'
assert re.search(pat,old).group()==re.search(pat,new).group()
def local(s):return re.sub(pat,'<link href="/fonts/stylesheet.css" rel="stylesheet">',re.sub(r'<link rel="(?:preconnect|manifest)"[^>]+>','',s))
fixture={'deliveries':[{'id':'u01','date':'2026-12-19','platform':'ue','pay':12,'tip':3,'store':'Test A','miles':1.5,'minutes':12},{'id':'d01','date':'2026-12-18','platform':'dd','pay':8,'tip':0,'store':'Test B','orders':2,'summary':True}],'shifts':[{'id':'s01','date':'2026-12-19','onlineMin':95,'breakMin':10,'waitMin':0,'segs':[{'s':'08:00','e':'09:35'}],'breakSegs':[{'s':'09:00','e':'09:10'}],'waitSegs':[],'km':1}],'profile':{'name':'測試'},'payouts':[]}
# --steady compares equivalent post-migration synthetic states. Cold-start notifications
# and the lossless legacy restore point are checked separately by achievements-browser.py.
# It compares every pixel (including the unchanged scene), after transient notices settle.
steady='--steady' in sys.argv[4:]
if steady:
    import subprocess
    fixture.update(platforms=[{'id':'dd','name':'DoorDash','color':'#ff5a3c'},{'id':'ue','name':'Uber Eats','color':'#17d17c'},{'id':'pd','name':'Panda Delivery','color':'#ffa130'}],
                   achievements={'ord1':123456789},live=None)
    js="const e=require('./achievements-engine.js');console.log(JSON.stringify(e.compute(JSON.parse(require('fs').readFileSync(0,'utf8')),{today:'2026-12-19'}).ledger))"
    fixture['achievementLedger']=json.loads(subprocess.check_output(['node','-e',js],input=json.dumps(fixture).encode(),cwd=R))
sources={'old':local(old),'new':local(new)}
def route(req):
    url=req.request.url
    if is_achievement_asset(url,'http://127.0.0.1:4040'):return serve_assets(req,R)
    if url in ('http://127.0.0.1:4040/old','http://127.0.0.1:4040/new'):return req.fulfill(status=200,content_type='text/html; charset=utf-8',body=sources[url.split('/')[-1]])
    if '/fonts/' in url and url.startswith('http://127.0.0.1:4040/'):
        f=FONTS/url.split('/fonts/')[-1]
        if f.is_file():return req.fulfill(path=str(f),content_type='text/css; charset=utf-8' if f.suffix=='.css' else 'font/woff2')
    return req.abort()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox','--disable-background-networking'])
    results=[]
    for device,w,h in [('desktop',1366,900),('mobile',390,844)]:
      for theme in ['dark','light']:
        states={}
        for label in ['old','new']:
          ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,locale='zh-HK',timezone_id='America/Toronto',service_workers='block',reduced_motion='reduce')
          ctx.route('**/*',route);ctx.add_init_script("try{localStorage.setItem('runlog.v1',"+json.dumps(json.dumps(fixture,ensure_ascii=False))+");localStorage.setItem('runlog.fb',JSON.stringify({auto:false}));localStorage.setItem('runlog.theme',"+json.dumps(theme)+")}catch{}")
          page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
          page.clock.install(time=datetime.fromisoformat('2026-12-19T10:00:00-05:00'));page.goto('http://127.0.0.1:4040/'+label,wait_until='load');page.add_style_tag(content='*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}')
          page.clock.run_for(1000);page.evaluate('document.fonts.ready');assert page.evaluate('document.fonts.size')>100
          if steady:page.clock.run_for(4500)
          cuts={}
          for view in ('dash','dels','shifts','cal','ana','achv','set'):
            page.evaluate("v=>{switchView(v);window.scrollTo(0,0)}",view);page.clock.run_for(850);page.evaluate("document.fonts.ready")
            assert not errors,errors
            file=OUT/(device+'-'+theme+'-'+view+'-'+label+'.png');page.screenshot(path=str(file),full_page=True,animations='disabled')
            objects=page.evaluate("""()=>{const r=s=>{const n=document.querySelector(s);if(!n||!n.getClientRects().length)return null;const b=n.getBoundingClientRect();return [Math.floor(b.x),Math.floor(b.y+scrollY),Math.ceil(b.right),Math.ceil(b.bottom+scrollY)]};return {hero:r('.city-strip'),pill:r('[data-dk-day=liveWorkDate]'),card:r('.shift-card'),button:r('#btnStart'),nav:r('.topbar'),title:r('#view-dash h3'),status:r('#shiftBadge'),main:r('main')}}""");cuts[view]=(file,objects)
          ctx.close();states[label]=cuts
        for view in ('dash','dels','shifts','cal','ana','achv','set'):
          path1,g1=states['old'][view];path2,g2=states['new'][view];a=Image.open(path1).convert('RGB');b=Image.open(path2).convert('RGB')
          A=Image.new('RGB',(max(a.width,b.width),max(a.height,b.height)));B=A.copy();A.paste(a);B.paste(b);diff=ImageChops.difference(A,B);hide=ImageDraw.Draw(diff)
          for box in ([] if steady else [g1['hero'],g2['hero'],g2['pill']]):
            if box:hide.rectangle((box[0]-1,box[1]-1,box[2]+1,box[3]+1),fill=0)
          bands=diff.split();mono=ImageChops.lighter(ImageChops.lighter(bands[0],bands[1]),bands[2]);n=sum(mono.histogram()[1:])
          entry=dict(device=device,theme=theme,view=view,unmaskedPixels=n,sizes=[a.size,b.size],bbox=mono.getbbox(),geometry={k:(g1[k],g2[k]) for k in ('hero','card','button','nav','title','status','main') if g1[k]!=g2[k]})
          print(json.dumps(entry),flush=True);results.append(entry)
          if n:diff.save(OUT/(device+'-'+theme+'-'+view+'-diff.png'))
    browser.close();(OUT/'comparison.json').write_text(json.dumps(results,indent=2));print('Zero-pixel cases',sum(x['unmaskedPixels']==0 for x in results),'/',len(results))

