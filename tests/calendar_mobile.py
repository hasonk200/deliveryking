"""Exercise the actual calendar navigation with synthetic December income/work data.
CHROMIUM=/path/to/chromium python tests/calendar_mobile.py [--shots /tmp/qa]
"""
import argparse
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from playwright.sync_api import expect, sync_playwright
from achievements_assets import ASSETS, serve_assets

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:4087'
WIDTHS = (320, 360, 390, 414, 768, 1280)


def exercise(browser, width, shots):
    # The device and site are isolated: no network, service workers or real records.
    ctx = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce',
                              timezone_id='America/Toronto', service_workers='block', has_touch=width < 800)
    def dispatch(route):
        u = urlsplit(route.request.url)
        if u.scheme + '://' + u.netloc == ORIGIN:
            if u.path == '/':
                return route.fulfill(path=str(ROOT/'index.html'), content_type='text/html; charset=utf-8')
            if u.path[1:] in ASSETS:
                return serve_assets(route, ROOT)
        return route.abort()
    ctx.route('**/*', dispatch)
    fixture = {'deliveries': [], 'shifts': [], 'payouts': []}
    for day in range(1, 32):
        k = f'2026-12-{day:02d}'
        fixture['shifts'].append(dict(id=k,date=k,workDate=k,segs=[dict(s='08:00', e='18:45')],
                                      breakMin=0,waitMin=0,onlineMin=645))
        fixture['deliveries'].append(dict(id=k,date=k,workDate=k,pay=198,tip=10,orders=8,platform='ue'))
        if day % 3 == 0:
            fixture['payouts'].append(dict(id=k,date=k,amount=21,platform='dd'))
    ctx.add_init_script("localStorage.setItem('achievement-preview.runlog.v1',"
                        + json.dumps(json.dumps(fixture)) + ");")
    p = ctx.new_page()
    p.clock.set_fixed_time(datetime(2026,12,27,12,tzinfo=ZoneInfo('America/Toronto')))
    p.goto(ORIGIN+'/?achievement-preview=1')
    if p.locator('#hamb').is_visible():
        p.locator('#hamb').click()
    p.locator('.nav-btn[data-view=cal]').click()
    grid = p.locator('#calGrid')
    expect(grid.locator('button')).to_have_count(42)
    expect(p.locator('.cal-dow')).to_have_text(list('一二三四五六日'))
    expect(grid.locator('[data-k="2026-12-06"] .ci')).to_have_text('$208')
    expect(grid.locator('[data-k="2026-12-06"] .cs')).to_contain_text('10h 45m')
    if shots and width in (320, 390, 1280):
        shots.mkdir(exist_ok=True, parents=True)
        grid.locator('..').screenshot(path=str(shots/f'calendar-{width}.png'),animations='disabled')
    metrics = grid.evaluate("""g => {
      const rect = e => e.getBoundingClientRect(), dows = [...g.previousElementSibling.children],
        cells = [...g.children], card = rect(g.parentElement);
      let edge=0, content=0, align=0, minH=Infinity, minW=Infinity;
      cells.forEach((c,i) => {
        const r=rect(c), h=rect(dows[i%7]);
        edge=Math.max(edge, r.right-card.right, r.right-innerWidth, card.left-r.left, -r.left);
        align=Math.max(align, Math.abs(h.left-r.left), Math.abs(h.right-r.right));
        minH=Math.min(minH,r.height);minW=Math.min(minW,r.width);
        for (const el of c.querySelectorAll('.cd,.ci,.cs,.cdots i')) {
          const box=rect(el);
          content=Math.max(content,box.right-r.right,r.left-box.left,box.bottom-r.bottom);
          if(el.firstChild?.nodeType===3) {
            const range=document.createRange();range.selectNodeContents(el);
            for(const t of range.getClientRects()) content=Math.max(content,t.right-r.right,r.left-t.left);
          }
        }
      });return {edge,align,content,minH,minW};
    }""")
    print(width,metrics,flush=True)
    assert max(metrics[k] for k in ('edge','align','content')) < 1, metrics
    assert metrics['minH'] >= 44 and metrics['minW'] >= 24, metrics
    for d in (6,13,20,27):
        grid.locator(f'[data-k="2026-12-{d:02d}"]').click()
        expect(p.locator('#calDayTitle')).to_have_text(f'2026/12/{d} 週日')
    p.locator('#calNext').click()
    expect(p.locator('#calLabel')).to_contain_text('2027 年 1 月')
    p.locator('#calPrev').click()
    expect(grid.locator('[data-k="2026-12-06"] .ci')).to_have_text('$208')
    ctx.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--shots', type=Path)
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or None,
                                   args=['--no-sandbox','--disable-dev-shm-usage'])
        for width in WIDTHS:
            exercise(browser,width,args.shots)
        browser.close()

