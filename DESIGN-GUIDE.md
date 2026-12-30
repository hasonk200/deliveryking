# Delivery King 風格指南

有圖有動畫嘅版本：[Delivery King 風格指南（圖版）](https://claude.ai/artifact/3oreaTQ32jGMLSFfjz6gmN)

專案：`[[🛵 外送工作]]`

## 給 AI 的指示

- 你要修改或新增 Delivery King 的畫面。
- 先讀完這份指南，再動手。
- 沿用網站現有的 class 和 CSS 變數，不要另起一套設計。
- 數值照抄，不要「差不多就好」。
- 每個畫面都要做深色和淺色兩款。
- 改完要影畫面，和總覽頁、收入分析頁並排對照。
- 覺得某條規則要改，先問主人，不要自己改。

> 依據：網站主版本程式碼 `5a427fd`（2026-12-27 08:39，多倫多時間）。
> 標題有「建議」或「現有問題」的部分，才是額外意見。其餘都是網站現在真正的做法。

---

## 1. 這個網站為什麼像它自己

- **夜晚儀表板**：藍黑底、暗格線、右上角一點暖黃光。
- **錢是黃色**：最重要的一個數字用太陽黃，一屏通常只有一兩個。
- **數字很大**：標籤細細、數字粗大，一眼就看到。
- **中文配英文**：中文標題旁邊有細小英文，像車上的儀表。
- **有條街**：每一頁頂部都有多倫多街景和單車手在送餐。
- **說話像同路人**：例如「每一程，都算數。」「哪個平台最值得跑？用數字說話。」

---

## 2. 字體

四款字體，各有各的工作。全部來自 Google Fonts。

| 字體 | 用在哪裡 | 字重 |
| --- | --- | --- |
| Big Shoulders Display | 大標題、單數、時數、平台時薪、英文小標 | 600、700、800 |
| Barlow | 英文內文、按鈕、標籤 | 400、500、600、700 |
| JetBrains Mono | 金額、時鐘、日期、導覽英文 | 500、700 |
| Noto Sans TC | 所有中文 | 400、500、700、900 |

載入網址：

```text
https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@600;700;800&family=Barlow:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&family=Noto+Sans+TC:wght@400;500;700;900&display=swap
```

### 字級

| 位置 | 大小與字重 | 字距 |
| --- | --- | --- |
| 頁面大標題 | 34px / 800 Display | .5px |
| 計時器 | 56px / 700 Mono，手機 46px | 1px |
| 平台時薪 | 44px / 800 Display | -1px |
| 小卡數字 | 37px / 800 Display | -.5px |
| 小卡金額 | 31px / 700 Mono | -1px |
| 橫列數字 | 30px / 800 Display | -.5px |
| 橫列金額 | 24px / 700 Mono | -.6px |
| 彈窗標題 | 24px / 800 Display | .5px |
| 內文 | 15px / 400，行高 1.5 | 0 |
| 列表 | 13.5px | 0 |
| 副標題 | 13.5px，次要灰 | 0 |
| 卡片標題 | 12px / 700，次要灰 | 2.5px |
| 欄位標籤 | 11.5px / 600，次要灰 | 1px |
| 小卡標籤 | 11px / 700，淡灰 | 2px |

### 數字怎樣寫

- **金額**：Mono 字體，`$1,234.56`，有千位逗號和兩位小數。
- **圖表和週總計**：可以只寫整數，例如 `$144`。
- **時長**：`8h 53m`。不足一小時寫 `43m`。
- **沒有資料**：寫 `—`，不要寫 `$0.00` 或 `N/A`。
- **日期**：`12/28 週一`。
- 所有數字加 `font-variant-numeric: tabular-nums lining-nums`，跳動時不會左右晃。
- 金額用 Mono。單數、時數、時薪用 Display。不要對調。

### 中英標籤怎樣配

- **卡片標題**：中文先，英文後。例：`平台占比 MIX`。
- **小卡標籤**：英文先，中文後。例：`TODAY 今日收入`。
- **導覽**：中文在上，英文在下。例：`總覽` 下面是 `COCKPIT`。
- 英文全大寫、一至三個字、比中文淡。
- 英文只是裝飾。只看中文也要完全明白。

---

## 3. 顏色

### 底色和文字

| 變數與用途 | 深色 | 淺色 |
| --- | --- | --- |
| `--bg` 頁面底 | `#0f1418` | `#f3f5f8` |
| `--panel` 卡片下半 | `#151c23` | `#ffffff` |
| `--panel2` 卡片上半 | `#1a232c` | `#fafbfd` |
| `--ink` 輸入框、日曆格 | `#10161c` | `#ffffff` |
| `--line` 邊框 | `#26323d` | `#e1e5eb` |
| `--line2` 強調邊框 | `#37485599` | `#c9d0db` |
| `--text` 主文字 | `#e8eef4` | `#1a2030` |
| `--dim` 次要文字 | `#92a3b1` | `#5a6472` |
| `--faint` 裝飾文字 | `#5f7180` | `#8891a0` |

> 淺色的輸入框和日曆格，實際底色是 `#f7f9fc`。

### 有意思的顏色

| 變數與意思 | 深色 | 淺色 |
| --- | --- | --- |
| `--sun` 錢、主按鈕、已選 | `#ffd24a` | `#e9a320` |
| `--sun2` 黃色漸層尾 | `#f0b429` | `#d18910` |
| `--teal` 等單、一般長條、鍵盤焦點 | `#4cc9ec` | `#2196b5` |
| `--ue` 活躍、入帳、成功 | `#17d17c` | `#0da565` |
| `--red` 刪除、錯誤、負數 | `#ff5d6c` | `#dc3545` |

> 黃色底上面的字，永遠是深啡 `#221a03`。不用白字。

### 平台顏色

| 平台 | 顏色 |
| --- | --- |
| Uber Eats | `#17d17c` |
| DoorDash | `#ff5a3c` |
| Panda Delivery | `#ffa130` |

- 平台顏色深淺色一樣，由資料提供。
- 用 `style="--c:#17d17c"` 傳入元件，元件自己調出淡底和邊框。
- 新平台由主人選色，不要寫死在 CSS。

### 背景光

- 格線：`46px` 一格。深色用 `rgba(255,255,255,.028)`，淺色用 `rgba(20,30,60,.055)`。
- 右上角有黃光，左下角有藍光。深色約 `.09` 和 `.07`，淺色約 `.22` 和 `.18`。
- 頁底有兩條虛線路線：藍色和黃色，26 秒慢慢流動。

---

## 4. 間距和圓角

| 地方 | 數值 |
| --- | --- |
| 內容最闊 | `1180px` |
| 頁邊 | 桌面 `26px`，手機 `16px` |
| 卡片之間 | `16px` |
| 卡片內距 | `18px` 上下，`20px` 左右 |
| 彈窗內距 | `22px` 上下，`24px` 左右 |
| 標籤之間 | `8` 至 `9px` |
| 側欄闊度 | `236px` |

### 圓角

| 圓角 | 用在哪裡 |
| --- | --- |
| `18px` | 街景 |
| `16px` | 彈窗 |
| `14px` | 卡片 |
| `10px` | 按鈕、導覽、日曆格 |
| `9px` | 小按鈕、輸入框 |
| `5px` | 時段小標籤、長條頂 |
| `99px` | 標籤、篩選、進度條 |

> 規律：東西越大，圓角越大。會按的小標籤用全圓。

---

## 5. 卡片

每張卡都用同一個底：
- 上淺下深的直向漸層，由 `--panel2` 到 `--panel`。
- `1px` 實線邊框，`14px` 圓角。
- 深色陰影 `0 12px 30px rgba(0,0,0,.22)`。
- 淺色陰影 `0 4px 20px rgba(30,45,80,.08)`。
- 滑鼠移過時，有一點藍光跟着滑鼠，邊框變亮。

五種用法：

| 種類 | class | 特點 |
| --- | --- | --- |
| 小數字卡 | `.card.tile` | 一個標籤加一個大數字，主角加 `.accent` 變黃 |
| 橫列卡 | `.card.week-band` | 幾個數字並排，中間用直虛線分開 |
| 平台卡 | `.card.pcard` | 頂部 3px 平台色、大時薪、四格小數據、底部 6px 量條 |
| 列表卡 | `.recent-item` | 平台標籤、店名、時間地點、金額靠右 |
| 成就卡 | `.achv-card` | 解鎖用黃邊和綠剔，未解鎖變灰和 45% 透明 |

分隔線也有規律：
- **直虛線**：分開並排的數字。
- **橫虛線**：分開側欄的區塊。
- **點線**：分開「名稱加數值」的小列。
- **很淡的實線**：分開列表和表格的行。

---

## 6. 按鈕、標籤和輸入框

### 按鈕

| 按鈕 | 用途 | 樣子 |
| --- | --- | --- |
| `.btn-primary` | 儲存、開始、記一單 | 145 度黃色漸層，深啡字 |
| `.btn-ghost` | 取消、次要動作 | 透明底，`--line2` 邊框 |
| `.btn-danger` | 刪除、收工 | 透明底，紅字紅邊，不用實心紅 |

- 標準按鈕：字 `15px / 700`，內距 `10px 18px`，圓角 `10px`，高約 `44px`。
- 小按鈕 `.btn-sm`：字 `13px`，內距 `7px 13px`，圓角 `9px`，高約 `33` 至 `35px`。
- 停用：透明度 `.35`。
- 一張卡、一個彈窗，只放一個黃色主按鈕。

### 標籤（三種，不要混用）

- `.chip`：只給人看的小資訊。標籤字灰色，數字用 Mono 粗體。
- `.fchip`：可以按的篩選。選中時黃邊，不是整個變黃。
- `.pbadge`：平台名。左邊有 `8px` 小方塊，13% 平台色底，35% 平台色邊。

### 輸入框

- 底色 `--ink`，`1px` 邊框，圓角 `9px`，字 `14px`。
- 標籤放在上面，不用浮動標籤。
- 選中時黃邊，外面有 `3px` 淡黃光。
- 按鈕的鍵盤焦點用 `2px` 藍框，相隔 `3px`。

---

## 7. 彈窗和提示

- 彈窗最闊 `520px`，圓角 `16px`，邊框用 `--line2`。
- 深色遮罩 `#070a0dcc`，淺色遮罩 `#1a203066`，都有 `3px` 模糊。
- 按鈕靠右：取消在左，主按鈕在右。
- 有刪除時，刪除放最左，和其他按鈕分開。
- 刪除前一定再問一次。確認按鈕用紅邊，不用黃色。
- 提示在右下角，左邊 `4px` 色條：黃是一般，綠是成功，紅是錯誤。
- 提示 `2.8` 秒後開始淡出，再過 `.4` 秒消失。

---

## 8. 街景和單車手

這是網站的靈魂。直接重用原本的 SVG 和程式，不要重畫。

位置：`index.html` 裡 `<div class="city-strip"` 那一整段，加上檔案最後一個 `<script>`。

### 畫風

- 平面剪影，柔和低飽和，沒有照片感，也沒有粗黑線。
- 畫布是 `1200 × 240`，路面在 `y=197`，單車地面線約在 `y=216`。
- 高 `250px`，手機 `205px`，圓角 `18px`。
- 深色天空是 135 度漸層：`#172e40`、`#35505a`、`#94725f`，像黃昏。
- 淺色天空是 135 度漸層：`#c7e3ef`、`#deeee9`、`#fae0bd`，像早晨。

### 由遠到近

- 太陽或月亮，三粒星，兩朵雲。
- 灰藍大廈，窗是淡黃短線，透明度 64%。
- CN Tower 剪影。
- 四間餐廳：彩色招牌、窗內有燈和食物、門口有 OPEN。
- 樹、路面反光、路中間黃色虛線。
- 客人的家門和等餐的客人。
- 單車手，永遠在最前面。

### 主要顏色

| 部分 | 顏色 |
| --- | --- |
| 外套 | `#edb358` |
| 送餐袋 | `#e9b353`、`#c99048` |
| 單車架 | `#75c5c5` |
| 頭盔 | `#dce7da` |
| 客人上衣 | `#8db6a6` |
| 遠景大廈 | `#223c4b` |
| 路面 | `#20323e` 到 `#12232e` |
| 路中虛線 | `#d3b579` |
| 狀態標籤 | 底 `#132e3d`，字 `#e8eadb` |

### 一轉 44 秒的故事

| 時間 | 發生什麼 | 標籤 |
| --- | --- | --- |
| 0 至 8 秒 | 由左邊騎到餐廳 | 出發取餐 |
| 8 至 12 秒 | 停車，從店員手上拿餐 | 店舖取餐、餐點已取 ✓ |
| 12 至 23 秒 | 騎去客人家 | 正在配送 |
| 23 至 28 秒 | 停車，把紙袋交給客人 | 交給客人、已送達 ✓ |
| 28 至 44 秒 | 離開，再由右邊騎回去 | 下一程，出發 |

- 腳踏跟着行車距離轉，不會空轉。
- 手和紙袋真的接得上，不能各動各的。
- 街景窄過 `700px` 時會放大，鏡頭跟着單車手走。
- 畫面看不到街景、或切去別的分頁時，動畫會停。
- 街景只是裝飾，所以有 `aria-hidden="true"`，不可以放重要資料。

---

## 9. 動效

| 動作 | 時間 |
| --- | --- |
| 卡片入場 | `.55` 秒，向上 `12px`，每張遲 `45ms` |
| 換頁 | `.42` 秒，向上 `7px` |
| 開彈窗 | `.35` 秒，向上 `14px` |
| 提示出現 | `.35` 秒，向上 `10px` |
| 按鈕 | `.2` 秒，滑過升 `2px`，按下縮到 `97%` |
| 進度條、長條圖 | `.8` 秒 |
| 在線小圓點 | 每 `1.6` 秒一下 |

- 入場曲線：`cubic-bezier(.22,1,.36,1)`。
- 長條曲線：`cubic-bezier(.2,.8,.2,1)`。
- 不用彈跳、旋轉或閃爍來搶注意。
- 使用者開了「減少動態效果」，就停晒動畫。街景停在交餐那一格。

---

## 10. 手機

- `980px` 或以下：側欄收起，兩欄卡片變一欄，頁邊變 `16px`。
- `820px` 或以下：計時器 `46px`。
- `700px` 或以下：街景 `205px`，右上角 `TORONTO` 標籤收起。
- `520px` 或以下：小數字卡一行一張，日曆格間距 `3px`。
- 日曆永遠是七欄。寧可字換行，也不要剪走星期日。
- 表格可以在卡內左右滑，整頁不可以左右滑。

---

## 11. 要做和不要做

### 要做

- 先找現有元件，再考慮做新的。
- 一張卡只有一個主角數字。
- 用真實長度的資料試：長店名、`$1,234.56`、`10h 06m`。
- 空白狀態要有一句人話和一個下一步按鈕。
- emoji 只放在標籤或按鈕前面，一個就夠。

### 不要做

- 不要紫色漸層、玻璃卡、霓虹字、實心大色塊卡。
- 不要把整張卡或整段字變黃。
- 不要換成 Inter、Roboto 或系統字體。
- 不要全部置中。內容靠左，金額靠右。
- 不要用純黑 `#000000` 或純灰。所有灰都帶一點藍。
- 不要因為「簡潔」而拿走英文小標、虛線或街景。

---

## 12. 建議：新畫面交貨前檢查

> 這部分是意見，不是網站現有規則。

- `375px` 手機、`768px` 平板、`1280px` 電腦都看過。
- 深色和淺色都看過。
- 沒有字被剪走，按鈕字沒有逐個字換行。
- 手機上要按的東西，最少 `44px` 高。
- 重要文字用 `--text` 或 `--dim`，不用 `--faint`。
- 同一行的數字和中文，粗幼要相近。
- 主角數字最少比旁邊的字大一倍。
- 和總覽頁並排，看起來是同一個網站。
- 新街景招牌用虛構店名會較穩妥，因為現有四間是真實品牌。

---

## 13. 現有問題，不要照抄

> 這些是現在網站自己不一致的地方。新畫面不要跟，修理前先問主人。

- **821 至 980px 開不到選單**：漢堡掣有出現，但按了側欄不會滑出來。打開的規則只寫在 `820px` 以下。
- **手機頂欄太高**：`390px` 闊時會換成三行，高 `141px`，漢堡掣也被壓窄。
- **手機按鈕字變直**：日曆「當日詳情」三個按鈕會逐兩三個字換行。
- **平台標籤會斷行**：手機上 `Uber Eats` 會變兩行。
- **淺色黃字太淡**：`#e9a320` 在白底只有 `2.2` 比 `1`，平常文字應有 `4.5` 比 `1`。
- **淡灰字偏淡**：`--faint` 深色約 `3.4` 比 `1`，淺色約 `3.2` 比 `1`，但有些地方用在 `10px` 小字。
- **淺色時段標籤寫死顏色**：休息和等單用了深色的黃和藍，白底只有約 `1.9` 比 `1`。
- **電腦上看不完交餐那一幕**：街景闊過 `700px` 就不跟着單車手走。`1280px` 的視窗會切走客人一半。
- **沒有設定 `color-scheme`**：瀏覽器自己的日期、下拉等小圖示，未必跟深色。
- **CSS 疊了幾層**：街景高度在檔案裡寫過幾次。以最後生效的 `250px` 和 `205px` 為準。
- **字重比載入的多**：Mono 有些地方寫 `400` 或 `800`，但只載入 `500` 和 `700`。以 `500` 和 `700` 為準。

---

## 14. 未上線：接駁上一班卡片

第三版還沒有上線，2026-12-27 正在重新設計。
不要參考第三版的畫面，等主人選好新樣子再補回這裡。藍轉黃的 `3px` 線不是現有卡片的規則，現有網站只在頂欄底部用它，顯示頁面捲到哪裡。

---

## 15. 可以直接用的 CSS

已經合併成最後生效的數值。
在 Delivery King 裡面工作，用網站本身的 CSS，不用貼這段。
在新網頁想要同一個樣子，才貼這段。

```css
:root{
  --bg:#0f1418;--panel:#151c23;--panel2:#1a232c;--ink:#10161c;
  --line:#26323d;--line2:#37485599;--text:#e8eef4;--dim:#92a3b1;--faint:#5f7180;
  --sun:#ffd24a;--sun2:#f0b429;--teal:#4cc9ec;--ue:#17d17c;--red:#ff5d6c;
  --mono:'JetBrains Mono',monospace;
  --disp:'Big Shoulders Display','Noto Sans TC',sans-serif;
  --body:'Barlow','Noto Sans TC',sans-serif;
  --grid:rgba(255,255,255,.028);--track:#0b1015;--soft:#ffffff08;--hair:#ffffff09;
  --shadow:0 12px 30px rgba(0,0,0,.22);--ease:cubic-bezier(.22,1,.36,1);
}
:root[data-theme="light"]{
  --bg:#f3f5f8;--panel:#ffffff;--panel2:#fafbfd;--ink:#f7f9fc;
  --line:#e1e5eb;--line2:#c9d0db;--text:#1a2030;--dim:#5a6472;--faint:#8891a0;
  --sun:#e9a320;--sun2:#d18910;--teal:#2196b5;--ue:#0da565;--red:#dc3545;
  --grid:rgba(20,30,60,.055);--track:#eef1f5;--soft:#00000005;--hair:#00000008;
  --shadow:0 4px 20px rgba(30,45,80,.08);
}
*{box-sizing:border-box;margin:0;padding:0}
body{font:400 15px/1.5 var(--body);color:var(--text);
  background:linear-gradient(var(--grid) 1px,transparent 1px) 0 0/46px 46px,
  linear-gradient(90deg,var(--grid) 1px,transparent 1px) 0 0/46px 46px,var(--bg)}
.money,.mono,.val,.hourly{font-variant-numeric:tabular-nums lining-nums}
.mono{font-family:var(--mono)}
.money{font-family:var(--mono);font-weight:700;letter-spacing:-.3px}
h1{font:800 34px/1.1 var(--disp);letter-spacing:.5px}
.sub{font-size:13.5px;color:var(--dim);margin-top:4px}
.card{position:relative;overflow:hidden;padding:18px 20px;border:1px solid var(--line);border-radius:14px;
  background:linear-gradient(180deg,var(--panel2),var(--panel));box-shadow:var(--shadow)}
.card h3{display:flex;align-items:center;gap:8px;margin-bottom:14px;
  font-size:12px;font-weight:700;letter-spacing:2.5px;color:var(--dim)}
.card h3 .en{font-family:var(--disp);letter-spacing:2px;color:var(--faint)}
.tile{display:flex;flex-direction:column;justify-content:center;gap:4px}
.tile .lab{font-size:11px;font-weight:700;letter-spacing:2px;color:var(--faint)}
.tile .lab em{margin-right:6px;font:700 12px/1.5 var(--disp);letter-spacing:1.5px}
.tile .val{font:800 37px/1.05 var(--disp);letter-spacing:-.5px}
.tile .val.money{font:700 31px/1.05 var(--mono);letter-spacing:-1px}
.tile.accent .val{color:var(--sun)}
.pcard::before{content:'';position:absolute;inset:0 0 auto;height:3px;background:var(--c)}
.pcard .hourly{font:800 44px/1 var(--disp);letter-spacing:-1px;color:var(--c)}
.pcard .hourly small{font:600 15px/1 var(--body);color:var(--dim)}
.meter{height:6px;margin-top:14px;overflow:hidden;border-radius:99px;background:var(--track)}
.meter i{display:block;height:100%;border-radius:99px;background:var(--c)}
.btn{display:inline-flex;align-items:center;gap:7px;padding:10px 18px;border:0;border-radius:10px;cursor:pointer;
  font:700 15px/1.5 var(--body);transition:background .2s,color .2s,transform .2s var(--ease),box-shadow .2s}
.btn-sm{padding:7px 13px;border-radius:9px;font-size:13px}
.btn-primary{color:#221a03;background:linear-gradient(145deg,var(--sun),var(--sun2));box-shadow:0 5px 16px rgba(255,210,74,.2)}
.btn-ghost{color:var(--text);background:transparent;border:1px solid var(--line2)}
.btn-danger{color:var(--red);background:transparent;border:1px solid #ff5d6c55}
.btn:disabled{opacity:.35;cursor:not-allowed;box-shadow:none}
.btn:active:not(:disabled){transform:scale(.97)}
.btn:focus-visible,.fchip:focus-visible{outline:2px solid var(--teal);outline-offset:3px}
@media(hover:hover){.btn:hover:not(:disabled){transform:translateY(-2px);box-shadow:0 5px 14px #0002}}
.chip{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border:1px solid var(--line);
  border-radius:99px;font-size:12px;color:var(--dim);background:var(--soft)}
.fchip{display:inline-flex;align-items:center;gap:7px;padding:6px 13px;border:1px solid var(--line);
  border-radius:99px;font:600 12.5px/1.5 var(--body);color:var(--dim);background:transparent;cursor:pointer}
.fchip.on{color:var(--text);border-color:var(--sun);background:#ffffff10}
:root[data-theme="light"] .fchip.on{background:#ffd24a1a}
.pbadge{display:inline-flex;align-items:center;gap:7px;padding:4px 11px;border-radius:99px;
  font-size:12.5px;font-weight:700;color:var(--c);background:color-mix(in srgb,var(--c) 13%,transparent);
  border:1px solid color-mix(in srgb,var(--c) 35%,transparent)}
.pbadge::before{content:'';width:8px;height:8px;border-radius:2px;background:var(--c)}
.recent-item{display:flex;align-items:center;gap:13px;padding:11px 4px;border-bottom:1px solid var(--hair);font-size:13.5px}
.recent-item:last-child{border-bottom:0}
.recent-item .money{margin-left:auto}
label{display:block;margin-bottom:5px;font-size:11.5px;font-weight:600;letter-spacing:1px;color:var(--dim)}
input,select,textarea{width:100%;padding:9px 11px;border:1px solid var(--line);border-radius:9px;
  font:400 14px/1.5 var(--body);color:var(--text);background:var(--ink)}
input:focus,select:focus,textarea:focus{outline:none;border-color:var(--sun);box-shadow:0 0 0 3px rgba(255,210,74,.14)}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
```

---

## 16. 可以直接用的 HTML

```html
<div class="card tile accent">
  <span class="lab"><em>TODAY</em>今日收入</span>
  <span class="val money">$144.28</span>
</div>

<div class="card pcard" style="--c:#17d17c">
  <span class="pbadge">Uber Eats</span>
  <div class="hourly">$25.53<small>/小時</small></div>
  <div class="meter"><i style="width:100%"></i></div>
</div>

<div class="card">
  <h3>最近跑單 <span class="en">RECENT</span></h3>
  <div class="recent-item">
    <span class="pbadge" style="--c:#ff5a3c">DoorDash</span>
    <b>Sushi Bar</b>
    <span class="mono">12/28 週一</span>
    <span class="money">$9.36</span>
  </div>
</div>

<button class="btn btn-primary">＋ 記一單</button>
<button class="btn btn-ghost">取消</button>
<button class="btn btn-danger">刪除</button>
<span class="chip">📦 累計 <b class="mono">156</b> 單</span>
<button class="fchip on">本週</button>
<label>小費（$）</label><input placeholder="3.00">
```
