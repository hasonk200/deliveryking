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
    assert page.locator('#achvCount').inner_text().strip()=='1 / 3'
    assert page.locator('#achvPct').inner_text()=='33%'
    assert '待證' not in widget.locator('[data-av-next]').inner_text()
    assert '尚差 $0.01' in widget.locator('[data-av-next]').inner_text()
    page.locator('[data-av-pb] summary').click();assert '2025/01/07' in page.locator('[data-av-pb]').inner_text()
    pending=page.locator('[data-av-filter=pending]');pending.click();assert pending.get_attribute('aria-pressed')=='true'
    cat=page.locator('[data-av-category="測試分類"]');cat.locator(':scope > summary').focus();page.keyboard.press('Enter')
    pend=cat.locator('[data-av-badge="待證"]');pend.locator('summary').click();pend.locator('[data-av-evidence-list]').wait_for();assert '缺少逐單資料' in pend.inner_text() and '<text>' in pend.inner_text()
    assert pend.locator('text').count()==0
    page.locator('[data-av-week] button[aria-label="上一個有紀錄的星期"]').click()
    assert '鑽石' in page.locator('.av-week-value').inner_text() and '↑ 刷新紀錄' in page.locator('.av-week-value').inner_text()
    assert '$300.00' in page.locator('.av-week-message').inner_text()
    page.locator('[aria-label="返回本週"]').click()
    assert '進行中' in page.locator('.av-week-value').inner_text() and '$600.00' in page.locator('.av-week-message').inner_text()
    page.locator('.av-sources:not(.av-archive) summary').click()
    page.locator('[data-av-evidence-file]').set_input_files(dict(name='synthetic.json',mimeType='application/json',buffer=b'{}'));assert page.evaluate("fileResult")=='synthetic.json'
    for width in (360,390,768,1280):
      page.set_viewport_size(dict(width=width,height=850))
      for theme in ('dark','light'):
        page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),(width,theme)
        assert page.evaluate('getComputedStyle(document.querySelector(".dkav .av-bar i")).transitionDuration')=='0s'
    page.evaluate('DKView.render(document.querySelector("#achvBody"),fixture)')
    assert page.locator('[data-av-filter=pending]').get_attribute('aria-pressed')=='true'
    assert page.locator('.av-archive').inner_text().startswith('舊版挑戰存檔')
    browser.close()
if __name__=='__main__':
    with sync_playwright() as p:run(p)
    print('PASS • displayed count, exact-cent gap, evidence & ties, filters, archive, weekly navigation, keyboard, evidence JSON, 4 widths × 2 themes, reduced motion')
