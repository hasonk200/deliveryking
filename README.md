# Delivery King (RUNLOG)

多平台外送日誌（單檔 PWA，支援多倫多本地班日、時間軸編輯、已接駁班次、等單修正匯入、成就系統與 Firebase 同步）。

> **🤖 給 AI 的必讀指示**
> 任何 AI 在修改或新增 Delivery King 的畫面、樣式或功能之前，請先完整閱讀：
> - **[`DESIGN-GUIDE.md`](DESIGN-GUIDE.md)** — Delivery King 視覺風格指南（字體、色票、間距、卡片、按鈕、街景、深淺色與手機規範，改 UI 前必讀）
> - **[`AGENTS.md`](AGENTS.md)** — AI 協作與驗收規則入口
> - **[`WORK-DAYS.md`](WORK-DAYS.md)** — 所屬班日、等單修正匯入、接駁上一班及雲端同步規則
> - **[`ACHIEVEMENT-MAP.md`](ACHIEVEMENT-MAP.md)** — 成就系統規格

## 專案文件

- [`DESIGN-GUIDE.md`](DESIGN-GUIDE.md) — 風格指南（圖版連結亦在內）
- [`AGENTS.md`](AGENTS.md) — AI 開發與測試守則
- [`WORK-DAYS.md`](WORK-DAYS.md) — 班日、時間軸、接駁與同步說明
- [`ACHIEVEMENT-MAP.md`](ACHIEVEMENT-MAP.md) — 成就對照表

## 測試（合成資料，不連線 Firebase）

```bash
node --test tests/achievements-catalog.test.js tests/achievements-facts.test.cjs tests/achievements-weekly.test.js
CHROMIUM=/path/to/chromium python3 tests/wait_fix_browser.py
CHROMIUM=/path/to/chromium python3 tests/linked_timeline_browser.py
CHROMIUM=/path/to/chromium python3 tests/workday_browser.py
CHROMIUM=/path/to/chromium python3 tests/calendar_mobile.py
```
