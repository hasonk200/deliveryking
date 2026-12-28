"""Linked-shift whole-timeline editing and wait-fix import acceptance.
Synthetic fixtures only. All requests are served locally or aborted; no Firebase.
Run: CHROMIUM=/path/to/chromium python3 tests/linked_timeline_browser.py
"""
from copy import deepcopy
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright
from achievements_assets import ASSETS, serve_assets

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:4089'
KEY = 'achievement-preview.runlog.v1'
TZ = ZoneInfo('America/Toronto')
P = '2026-12-26'
D = '2026-12-27'


def seg(s, e):
    a, b = [datetime.fromisoformat(t).replace(tzinfo=TZ) for t in (s, e)]
    return dict(
        s=s[11:16],
        e=e[11:16],
        startDate=s[:10],
        endDate=e[:10],
        startTs=int(a.timestamp() * 1000),
        endTs=int(b.timestamp() * 1000),
    )


def pair(s, e):
    return {'s': s, 'e': e}


def make_seed(with_extra_shift=False):
    leg1 = dict(
        id='leg1',
        date=P,
        workDate=P,
        segs=[seg(P + 'T20:00:08', D + 'T06:39:10')],
        closedAt=seg(P + 'T20:00:08', D + 'T06:39:10')['endTs'],
        onlineMin=639,
        breakMin=64,
        waitMin=112,
        breakSegs=[seg(D + 'T00:01:15', D + 'T01:05:22')],
        waitSegs=[
            seg(P + 'T20:00:08', P + 'T20:09:12'),
            seg(P + 'T23:37:05', D + 'T00:01:15'),
            seg(D + 'T01:16:11', D + 'T02:18:19'),
            seg(D + 'T03:55:00', D + 'T03:56:00'),
            seg(D + 'T06:37:04', D + 'T06:39:10'),
            seg(P + 'T21:44:00', P + 'T21:44:00'),
        ],
        km=48.2,
        note='leg1-note',
        extra='keep-leg1',
        q={'on': 0, 'br': 0, 'wt': 0, 'km': 48.2, 'note': 'leg1-note'},
    )
    leg2 = dict(
        id='leg2',
        date=D,
        workDate=P,
        workDayManual=True,
        continuationOf='leg1',
        segs=[seg(D + 'T06:42:30', D + 'T06:55:30')],
        closedAt=seg(D + 'T06:42:30', D + 'T06:55:30')['endTs'],
        onlineMin=13,
        breakMin=0,
        waitMin=2,
        breakSegs=[],
        waitSegs=[seg(D + 'T06:50:10', D + 'T06:52:10')],
        km=3.4,
        note='leg2-note',
        extra='keep-leg2',
        q={'on': 0, 'br': 0, 'wt': 0, 'km': 3.4, 'note': 'leg2-note'},
    )
    shifts = [leg1, leg2]
    if with_extra_shift:
        shifts.append(dict(
            id='other',
            date=P,
            workDate=P,
            segs=[seg(P + 'T11:00:00', P + 'T12:00:00')],
            onlineMin=60,
            breakMin=0,
            waitMin=0,
            breakSegs=[],
            waitSegs=[],
            km=5,
            note='morning',
        ))
    deliveries = [
        dict(id='d1', date=P, workDate=P, platform='ue', shiftId='leg1', pay=25, tip=5),
        dict(id='d2', date=D, workDate=P, platform='dd', shiftId='leg2', pay=10, tip=2),
    ]
    fix = dict(
        type='runlog-wait-fix',
        version=1,
        workDate=P,
        shift=pair('20:00', '06:55'),
        original=dict(
            waits=[
                pair('20:00', '20:09'),
                pair('23:37', '00:01'),
                pair('01:16', '02:18'),
                pair('03:55', '03:56'),
                pair('06:37', '06:39'),
                pair('06:50', '06:52'),
            ],
            breaks=[pair('00:01', '01:05')],
            gaps=[pair('06:39', '06:42')],
        ),
        waits=[
            pair('20:00', '20:09'),
            pair('01:16', '01:19'),
            pair('03:55', '03:56'),
            pair('06:37', '06:39'),
            pair('06:44', '06:48'),
        ],
        changes=[],
        source='synthetic.md',
    )
    return dict(shifts=shifts, deliveries=deliveries, payouts=[]), fix


def run_suite(browser, width):
    seed, fix = make_seed(with_extra_shift=False)
    ctx = browser.new_context(
        viewport={'width': width, 'height': 844},
        service_workers='block',
        timezone_id='America/Toronto',
        reduced_motion='reduce',
    )

    def dispatch(route):
        url = urlsplit(route.request.url)
        if url.scheme + '://' + url.netloc == ORIGIN:
            if url.path in ('/', '/index.html'):
                return route.fulfill(path=str(ROOT / 'index.html'), content_type='text/html; charset=utf-8')
            if url.path[1:] in ASSETS:
                return serve_assets(route, ROOT)
        return route.abort()

    ctx.route('**/*', dispatch)
    ctx.add_init_script(
        'if(!sessionStorage.seeded){localStorage.setItem('
        + json.dumps(KEY) + ',' + json.dumps(json.dumps(seed)) + ');sessionStorage.seeded=1;}'
    )
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.clock.set_fixed_time(datetime(2026, 12, 27, 15, tzinfo=TZ))
    page.goto(ORIGIN + '/index.html?achievement-preview=1')

    def goto_cal():
        if width < 820:
            page.locator('#hamb').click()
        page.locator('.nav-btn[data-view=cal]').click()
        page.locator('[data-k="' + P + '"]').click()

    def store():
        return page.evaluate('()=>Object.fromEntries(Object.entries(localStorage))')

    def doc():
        return json.loads(store()[KEY])

    def upload(payload, expect_text=None):
        with page.expect_file_chooser() as ch:
            page.locator('#tlImport').click()
        ch.value.set_files({
            'name': 'wait-fix.json',
            'mimeType': 'application/json',
            'buffer': json.dumps(payload).encode(),
        })
        if expect_text:
            expect(page.locator('#tlImportStatus')).to_contain_text(expect_text)

    goto_cal()
    initial = store()
    before = doc()

    # 1. Single-segment click still works and gives helpful hint on whole-shift JSON
    page.locator('[data-ctimeline="leg1"]').click()
    expect(page.locator('#tlModal')).to_be_visible()
    expect(page.locator('#tlSingleWrap')).to_be_visible()
    expect(page.locator('#tlFamilyWrap')).to_be_hidden()
    upload(fix, '此班已接駁')
    page.locator('#tlCancel').click()
    assert store() == initial

    # 2. Clicking top #calTl directly opens whole linked-shift modal with BOTH segments
    page.locator('#calTl').click()
    expect(page.locator('#tlModal')).to_be_visible()
    expect(page.locator('#tlFamilyWrap')).to_be_visible()
    expect(page.locator('#tlSingleWrap')).to_be_hidden()
    expect(page.locator('#tlDate')).to_contain_text('已接駁 2 段')
    assert page.locator('#tlFamilyLegs .tl-leg').count() == 2
    expect(page.locator('#tlFamilyLegs .tl-leg-gap')).to_contain_text('06:39 → 06:42')
    # No horizontal overflow in modal
    overflow = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    assert overflow <= 1, f'horizontal overflow: {overflow}'

    # 3. Wait-fix rejection cases on linked shift
    upload(dict(fix, waits=[pair('06:38', '06:43')]), '離線空檔')
    upload(dict(fix, waits=[pair('06:39', '06:42')]), '離線空檔')
    upload(dict(fix, waits=[pair('00:30', '00:40')]), '重疊')
    upload(dict(fix, original=dict(fix['original'], breaks=[])), '休息時段')
    assert store() == initial

    # 4. Wait-fix preview distributes waits into Leg 1 (4 waits) and Leg 2 (1 wait), cancel does not write
    upload(fix, '已預覽 5 段等單')
    leg1_waits = page.locator('[data-leg-id="leg1"] .tl-leg-pause .tlrow select').evaluate_all(
        'els=>els.filter(e=>e.value==="wt").length'
    )
    leg2_waits = page.locator('[data-leg-id="leg2"] .tl-leg-pause .tlrow select').evaluate_all(
        'els=>els.filter(e=>e.value==="wt").length'
    )
    assert leg1_waits == 4 and leg2_waits == 1, (leg1_waits, leg2_waits)
    assert store() == initial
    page.locator('#tlCancel').click()
    assert store() == initial

    # 5. Wait-fix save writes ONLY waitSegs & waitMin on both legs, preserving seconds & metadata
    page.locator('#calTl').click()
    upload(fix, '已預覽 5 段等單')
    page.locator('#tlSave').click()
    expect(page.locator('#tlModal')).to_be_hidden()
    after_wf = doc()
    s1, s2 = after_wf['shifts'][0], after_wf['shifts'][1]
    assert len(s1['waitSegs']) == 4 and s1['waitMin'] == 15
    assert len(s2['waitSegs']) == 1 and s2['waitMin'] == 4
    assert s2['waitSegs'][0]['startDate'] == D and s2['waitSegs'][0]['s'] == '06:44'
    assert s1['waitSegs'][0]['startTs'] == before['shifts'][0]['waitSegs'][0]['startTs']
    assert s1['waitSegs'][1]['startTs'] == before['shifts'][0]['waitSegs'][2]['startTs']
    assert s2['continuationOf'] == 'leg1' and s2['extra'] == 'keep-leg2' and s1['extra'] == 'keep-leg1'
    # Verify nothing else changed
    a, b = deepcopy(before), deepcopy(after_wf)
    for d in (a, b):
        for sh in d['shifts']:
            del sh['waitSegs']
            del sh['waitMin']
        d.pop('achievementLedger', None)
    assert a == b

    # 6. Reload and re-import same JSON is idempotent no-op
    page.reload()
    goto_cal()
    after_reload_store = store()
    page.locator('#calTl').click()
    upload(fix, '已經是修正後')
    page.locator('#tlSave').click()
    expect(page.locator('#tlModal')).to_be_hidden()
    assert store() == after_reload_store

    # 7. Manual editing across BOTH legs at once:
    #    - overlap check blocks save
    #    - deleting a leg's only online row blocks save
    #    - switching Leg 1 break to wait + adding a break in Leg 2 + extending Leg 2 end time saves cleanly
    page.locator('[data-cfamilytl]').click()
    expect(page.locator('#tlModal')).to_be_visible()
    # Test overlap guard: set leg 1 end to 06:45 (overlaps leg 2 start 06:42)
    leg1_on_end = page.locator('[data-leg-id="leg1"] .tl-leg-on .tl-e').first
    leg1_on_end.fill('06:45')
    expect(page.locator('#tlFamilyLegs .tl-leg-gap')).to_contain_text('重疊')
    page.locator('#tlSave').click()
    expect(page.locator('#tlModal')).to_be_visible()
    leg1_on_end.fill('06:39')
    expect(page.locator('#tlFamilyLegs .tl-leg-gap')).to_contain_text('06:39 → 06:42')

    # Switch Leg 1 break (00:01-01:05) from br -> wt
    page.locator('[data-leg-id="leg1"] .tl-leg-pause .tl-type').first.select_option('wt')
    # Add a 2-minute break in Leg 2 (06:52-06:54) and extend Leg 2 end to 06:58
    page.locator('[data-leg-id="leg2"] .tl-leg-on .tl-e').first.fill('06:58')
    page.locator('[data-leg-id="leg2"] [data-leg-add="br"]').click()
    new_row = page.locator('[data-leg-id="leg2"] .tl-leg-pause .tlrow').last
    new_row.locator('.tl-s').fill('06:52')
    new_row.locator('.tl-e').fill('06:54')
    page.locator('#tlSave').click()
    expect(page.locator('#tlModal')).to_be_hidden()

    after_manual = doc()
    m1, m2 = after_manual['shifts'][0], after_manual['shifts'][1]
    assert len(m1['breakSegs']) == 0 and m1['breakMin'] == 0
    assert len(m1['waitSegs']) == 5 and m1['waitMin'] == 79
    assert m2['segs'][0]['e'] == '06:58' and m2['onlineMin'] == 16
    assert len(m2['breakSegs']) == 1 and m2['breakSegs'][0]['startDate'] == D and m2['breakMin'] == 2
    assert m2['continuationOf'] == 'leg1' and after_manual['deliveries'] == before['deliveries']

    # 8. Empty-leg guard
    page.locator('#calTl').click()
    page.locator('[data-leg-id="leg2"] .tl-leg-on .tl-del').first.click()
    page.locator('#tlSave').click()
    expect(page.locator('#tlModal')).to_be_visible()
    page.locator('#tlCancel').click()
    assert doc() == after_manual

    assert not errors, errors
    ctx.close()
    print(f'PASS {width}px linked-timeline + wait-fix suite')


def run_mixed_day(browser):
    """When a day has a linked shift AND another independent shift, #calTl asks to pick,
    while the linked card's 整班時間軸 button still opens the linked shift directly."""
    seed, _ = make_seed(with_extra_shift=True)
    ctx = browser.new_context(
        viewport={'width': 1280, 'height': 844},
        service_workers='block',
        timezone_id='America/Toronto',
        reduced_motion='reduce',
    )

    def dispatch(route):
        url = urlsplit(route.request.url)
        if url.scheme + '://' + url.netloc == ORIGIN:
            if url.path in ('/', '/index.html'):
                return route.fulfill(path=str(ROOT / 'index.html'), content_type='text/html; charset=utf-8')
            if url.path[1:] in ASSETS:
                return serve_assets(route, ROOT)
        return route.abort()

    ctx.route('**/*', dispatch)
    ctx.add_init_script(
        'if(!sessionStorage.seeded){localStorage.setItem('
        + json.dumps(KEY) + ',' + json.dumps(json.dumps(seed)) + ');sessionStorage.seeded=1;}'
    )
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.clock.set_fixed_time(datetime(2026, 12, 27, 15, tzinfo=TZ))
    page.goto(ORIGIN + '/index.html?achievement-preview=1')
    page.locator('.nav-btn[data-view=cal]').click()
    page.locator('[data-k="' + P + '"]').click()
    page.locator('#calTl').click()
    expect(page.locator('#tlModal')).to_be_hidden()
    page.locator('[data-cfamilytl]').click()
    expect(page.locator('#tlModal')).to_be_visible()
    assert page.locator('#tlFamilyLegs .tl-leg').count() == 2
    assert not errors, errors
    ctx.close()
    print('PASS 1280px mixed-day linked-card button')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or None,
            args=['--no-sandbox', '--disable-background-networking'],
        )
        for w in (390, 1280):
            run_suite(browser, w)
        run_mixed_day(browser)
        browser.close()
    print('PASS: all linked-shift timeline & wait-fix checks passed')
