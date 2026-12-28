# Delivery King (RUNLOG) — AI Agent Instructions

Any AI agent modifying or adding code in this repository **must read these files first before making changes**:

1. **[`DESIGN-GUIDE.md`](DESIGN-GUIDE.md)（修改任何畫面／樣式必讀）**
   - 開始修改或新增任何 UI 之前，必須先完整閱讀 `DESIGN-GUIDE.md`。
   - 沿用網站現有的 class 和 CSS 變數，數值照抄，不要另起一套設計。
   - 每個畫面都要檢查**深色與淺色**兩款主題，以及**手機（375px / 390px）與電腦（1280px）**寬度，改完後要截圖與總覽頁、收入分析頁對照。
   - 如覺得某條規則需要修改，先詢問主人，不要擅自改動。
2. **[`WORK-DAYS.md`](WORK-DAYS.md)** — 所屬班日、等單修正匯入、接駁上一班、雲端狀態與資料不可變規則。
3. **[`ACHIEVEMENT-MAP.md`](ACHIEVEMENT-MAP.md)** — 成就系統與證據來源規範。

## Verification Before Finishing

- Node unit tests:
  ```bash
  node --test tests/achievements-catalog.test.js tests/achievements-facts.test.cjs tests/achievements-weekly.test.js
  ```
- Playwright browser acceptance tests (isolated, synthetic fixtures only, no live Firebase):
  ```bash
  CHROMIUM=/path/to/chromium python3 tests/wait_fix_browser.py
  CHROMIUM=/path/to/chromium python3 tests/linked_timeline_browser.py
  CHROMIUM=/path/to/chromium python3 tests/workday_browser.py
  CHROMIUM=/path/to/chromium python3 tests/calendar_mobile.py
  ```
