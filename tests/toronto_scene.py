from pathlib import Path
from PIL import Image
from io import BytesIO
import os,sys,re
from datetime import datetime
from playwright.sync_api import sync_playwright
from achievements_assets import is_achievement_asset,serve_assets
R=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=True,parents=True)
fonts=Path(sys.argv[2]).resolve();source=(R/'index.html').read_text();base=Path(sys.argv[3]).read_text()
def sheet(s):return re.sub(r'<link href="https://fonts.googleapis.com/css2\?[^"]+" rel="stylesheet">','<link href="/fonts/stylesheet.css" rel="stylesheet">',re.sub(r'<link rel="(?:manifest|preconnect)"[^>]+>','',s))
def route(r):
 u=r.request.url
 if is_achievement_asset(u,'http://127.0.0.1:4040'):return serve_assets(r,R)
 if u in ['http://127.0.0.1:4040/original','http://127.0.0.1:4040/new']:return r.fulfill(content_type='text/html; charset=utf-8',body=sheet(base if u.endswith('original') else source))
 if u.startswith('http://127.0.0.1:4040/fonts/'):
  p=fonts/u.split('/')[-1];return r.fulfill(path=str(p),content_type='text/css' if p.suffix=='.css' else 'font/woff2')
 return r.abort()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (1366,390,360):
  ctx=b.new_context(viewport={'width':width,'height':900},locale='zh-HK',timezone_id='America/Toronto',service_workers='block');ctx.route('**/*',route)
  ctx.add_init_script("localStorage.setItem('runlog.fb',JSON.stringify({auto:false}));let ft=0,idx=0,fs=new Map;window.requestAnimationFrame=fn=>(fs.set(++idx,fn),idx);window.cancelAnimationFrame=n=>fs.delete(n);window.advance=ms=>{while(ms>0){let step=Math.min(ms,16);ft+=step;ms-=step;const f=[...fs.values()];fs.clear();for(const fn of f)fn(ft)}};")
  for variant in ('original','new'):
   if variant=='original' and width!=1366:continue
   page=ctx.new_page();errs=[];page.on('pageerror',lambda e:errs.append(str(e)));page.goto('http://127.0.0.1:4040/'+variant);page.evaluate('document.fonts.ready');page.wait_for_timeout(160)
   page.evaluate('advance(1)');last=0
   for t,step,caption in [(5,'approach','出發取餐'),(10.6,'pickup','餐點已取'),(18,'ride','正在配送'),(26.4,'handoff','已送達'),(29.5,'depart','下一程')]+([(38,'return','下一程'),(44.05,'seam','出發取餐')] if variant=='new' else []):
    page.evaluate('ms=>advance(ms)',round((t-last)*1000));last=t;assert caption in page.locator('#journey-status').text_content(),(width,step,variant)
    g=page.locator('.city-strip');metrics=page.evaluate("""()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),v=r('.city-strip'),d=r('#journey-rider'),p=r('#journey-bag');return {lo:v.left,hi:v.right,cycle:(d.left+d.right)/2,packet:(p.left+p.right)/2}}""")
    if variant=='new' and step in ('ride','handoff','pickup'):
     assert metrics['lo']<metrics['cycle']<metrics['hi'],(step,metrics)
    if variant=='new' and step=='handoff':
     assert metrics['lo']<metrics['packet']<metrics['hi'] and page.locator('#journey-thanks').count()==0
    if (step=='handoff' and width==1366) or (variant=='new' and step in ('ride','handoff') and width==390):
     g.screenshot(path=str(out/('Delivery-King-'+variant+'-'+str(width)+'-'+step+'.png')))
   if variant=='new':
    page.emulate_media(reduced_motion='reduce');page.wait_for_timeout(70)
    pos=page.locator('#journey-rider').get_attribute('transform');page.evaluate('advance(2000)');assert pos==page.locator('#journey-rider').get_attribute('transform')
    assert '已送達' in page.locator('#journey-status').text_content()
    if width==1366:
     page.locator('.shift-card').screenshot(path=str(out/'Delivery-King-v3-timer.png'))
     page.locator('[data-dk-day=liveWorkDate]').click();page.locator('#dkDayPicker').screenshot(path=str(out/'Delivery-King-v3-picker.png'))
   assert not errs,errs;page.close()
  ctx.close()
 b.close()
print('PASS: original style, film frames, responsive handoff and static reduced motion.')

