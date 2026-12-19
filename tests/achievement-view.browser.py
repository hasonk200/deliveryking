"""Isolated view checks (synthetic only). No account, network, app storage or private records."""
from pathlib import Path
import os,re,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def run(p):
    base=(ROOT/'index.html').read_text()
    style=re.search(r'<style>(.*?)</style>',base,re.S).group(1)
    view=re.search(r'<section class="view" id="view-achv">.*?</section>',base,re.S).group().replace('class="view"','class="view active"')
    html='<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head><body><main>'+view+'</main></body></html>'
    browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium") or None, args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':360,'height':800},reduced_motion='reduce',service_workers='block')
    page=ctx.new_page();page.set_default_timeout(2500);page.route('**/*',lambda r:r.abort())
    page.set_content(html);page.add_style_tag(content=style);page.add_style_tag(path=str(ROOT/'achievements.css'));page.add_script_tag(path=str(ROOT/'achievements-view.js'))
    def badge(i,st,target,value,unit,**opts):
        return dict(id=i,category='測試分類',name=i,icon='📦',tier='青銅',description='合成測試資料',unit=unit,target=target,value=value,status=st,evidence=[dict(day='2025-01-06',label='保留 <text> 文字',id='test-id')],**opts)
    badges=[badge('已達', 'unlocked',100,100,'單',earnedDate='2025-01-06'),badge('差一仙','locked',200,200,'cents',strict=True),badge('待證','pending',100,30,'cents',pendingReason='缺少逐單資料')]
    m=dict(badges=badges,pbs=[dict(key='weekly',label='最佳',display='$234.50',dates=['2025-01-06','2025-01-07'],note='測試範圍',evidence=[dict(day='2025-01-07',label='週期憑據')])],newIds=[],weeks=[
        dict(start='2025-01-06',end='2025-01-12',cents=130000),dict(start='2025-01-13',end='2025-01-19',cents=150000)],
        week=dict(start='2025-01-20',end='2025-01-26',cents=20000,rows=[dict(targetCents=t,count=2,streak=2,longest=2,range=['2025-01-06','2025-01-19']) for t in [80000,100000,120000]]),
        legacy=[dict(id='archived',name='存檔',stamp=1720000000000,status='archived')])
    page.evaluate('(m)=>{window.fixture=m;DKView.render(document.querySelector("#achvBody"),m,{onEvidenceFile:f=>window.fileResult=f.name})}',m)
    widget=page.locator('#achvBody')
    total=page.locator('[data-achv-tools]')
    tools=page.locator('#achvToolsModal')
    detail=page.locator('#achvBadgeModal')
    def tab(name):
        tools.locator(f'[data-av-tab="{name}"]').click()
    assert page.locator('#achvCount').inner_text().strip()=='1 / 3'
    assert page.locator('#achvPct').inner_text()=='33%'
    assert widget.locator('.achv-cat').count()==1
    assert widget.locator('.achv-grid > .achv-card').count()==3
    assert not tools.is_visible() and not detail.is_visible()
    assert not widget.locator('[data-av-week],[data-av-next],[data-av-pb]').count()
    h=widget.locator('[data-av-badge="待證"]')
    h.focus();page.keyboard.press('Space')
    assert detail.is_visible()
    assert '缺少逐單資料' in detail.inner_text()
    assert '<text>' in detail.inner_text()
    assert not detail.locator('text').count(), 'private source strings stay as text'
    page.keyboard.press('Escape')
    assert not detail.is_visible() and h.evaluate("e=>document.activeElement===e")
    total.focus();page.keyboard.press('Space')
    assert tools.is_visible() and tools.evaluate('e=>e.contains(document.activeElement)')
    tab('records')
    pb=tools.locator('[data-av-pb]').first
    assert '$234.50' in pb.inner_text()
    expand=pb.locator('summary')
    if expand.count():expand.click()
    assert re.search(r'2025[/-]0?1[/-]0?7',pb.inner_text())
    tab('next')
    assert '待證' not in tools.locator('[data-av-next]').inner_text()
    assert '尚差 $0.01' in tools.locator('[data-av-next]').inner_text()
    tab('filter')
    pending=tools.locator('[data-av-filter=pending]');pending.click()
    assert pending.get_attribute('aria-pressed')=='true'
    cat=tools.locator('[data-av-category="測試分類"]')
    if not cat.evaluate('e=>e.open'):cat.locator(':scope > summary').click()
    tools.get_by_text('待證',exact=True).first.wait_for(state='visible')
    assert not tools.get_by_text('差一仙',exact=True).count()
    tab('weekly')
    tools.locator('[data-av-week] button[aria-label="上一個有紀錄的星期"]').click()
    assert '鑽石' in tools.locator('.av-week-value').inner_text()
    assert '刷新紀錄' in tools.locator('.av-week-value').inner_text()
    assert '$300.00' in tools.locator('.av-week-message').inner_text()
    tools.locator('[aria-label="返回本週"]').click()
    assert '進行中' in tools.locator('.av-week-value').inner_text() and '$600.00' in tools.locator('.av-week-message').inner_text()
    tab('sources')
    assert '舊版挑戰存檔' in tools.inner_text()
    tools.locator('[data-av-evidence-file]').set_input_files(dict(name='synthetic.json',mimeType='application/json',buffer=b'{}'))
    assert page.evaluate("fileResult")=='synthetic.json'
    assert not tools.is_visible(),'evidence handoff closes tools before app confirmation'
    total.click()
    for width in (360,390,768,1280):
        page.set_viewport_size(dict(width=width,height=850))
        for theme in ('dark','light'):
            page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),(width,theme)
    page.keyboard.press('Escape')
    assert not tools.is_visible() and total.evaluate("e=>document.activeElement===e")
    page.evaluate('DKView.render(document.querySelector("#achvBody"),fixture)')
    assert widget.locator('.achv-card').count()==3 and not tools.is_visible()
    # Real best progress, not a reset current streak. Keep falsy and pending labels
    # and prove both optional badges still exist and count (one already earned).
    new = [badge('historical','locked',12,0,'週',bestValue=8),
           badge('no-progress','locked',9,0,'單',bestValue=0),
           badge('unknown','pending',12,6,'單',bestValue=6),
           badge('large-value','locked',5000000,3999999,'cents',bestValue=3999999),
           badge('streak14','unlocked',14,14,'日',earnedDate='2025-01-06'),
           badge('streak30','locked',30,4,'日',bestValue=14)]
    page.set_viewport_size(dict(width=360,height=850))
    page.evaluate('(m)=>DKView.render(document.querySelector("#achvBody"),m)',dict(m,badges=new))
    assert page.locator('#achvCount').inner_text()=='1 / 6'
    assert widget.locator('.achv-card').count()==4
    assert widget.locator('[data-av-badge=historical] .meta span:last-child').inner_text()=='🔒 8/12 週'
    assert widget.locator('[data-av-badge=no-progress] .meta span:last-child').inner_text()=='🔒 未解鎖'
    assert widget.locator('[data-av-badge=unknown] .meta span:last-child').inner_text()=='待驗證'
    assert widget.locator('[data-av-badge=large-value] .meta').evaluate('e=>e.scrollWidth <= e.clientWidth')
    assert not widget.locator('[data-av-badge=streak14],[data-av-badge=streak30]').count()
    total.click();tab('filter');tools.locator('[data-av-filter=all]').click()
    extras=tools.locator('[data-av-category="額外挑戰"]')
    assert not extras.evaluate('e=>e.open')
    extras.locator('summary').click()
    first=extras.locator('[data-av-badge=streak14]')
    first.wait_for(state='visible');extras.locator('[data-av-badge=streak30]').wait_for(state='visible')
    assert '2025/01/06' in first.inner_text()
    first.locator('summary').click()
    first.locator('[data-av-evidence-list]').wait_for(state='visible')
    assert '保留 <text> 文字' in first.inner_text()
    browser.close()
if __name__=='__main__':
    with sync_playwright() as p:run(p)
    print('PASS: unchanged classic grid, focus restoration, secondary tools, exact-cent gap, safe evidence, ties, filters and archive')
