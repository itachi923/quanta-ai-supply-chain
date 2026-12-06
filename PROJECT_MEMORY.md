# 台灣電腦及週邊設備類股與廣達 AI 產業鏈中樞 —— 專案全景交接記憶檔 (Project Memory & Handover)

> **產生時間**：2026-11-26  
> **最後更新**：2026-12-06（產業鏈圖立體化＋3D 浮島；年報行情比較；排程實證結論與 MorningIndex 停用，見 0-0）  
> **專案狀態**：七頁全部完成並部署上線。資料由兩套排程更新（本機工作排程器 ＋ GitHub Actions）。  
> **實證四天後的結論：真正撐住更新的是 Actions，本機排程會被關機打斷，不要依賴它**，見 0-0  
> **適用對象**：接手的 AI 助手（如 Claude）、開發者或專案維護人員

---

## 0. 給接手的 AI：先讀這 5 分鐘

### 0-0) 交接當下（2026-12-06）：先讀這一節

#### 現在的狀態

**程式碼**：working tree 乾淨、與 `origin/main` 同步。最後一次功能變更是 12-02。

**資料**：全部停在 **2026-12-04**（上一個交易日，12/05～12/06 是週末），這是對的。

| 檢查點 | 現況 |
|---|---|
| `realtime.json` | marketDate 2026-12-04 |
| `index_compare.json` | 最後一列 2026-12-04，**`usDate` 仍是 12-03** |
| `institutional.json` / `signals.json` | 12-04 |
| `earnings_week.json` | 手動分析，不隨每日更新 |

> `usDate` 落後一天**不是錯誤**：美股 12/04 的收盤要等 12/05 早上才有，
> 而台股 12/04 那一列是 12/04 傍晚寫的。
> 下一次 Actions 或本機主排程跑到 `build_index_compare.py` 時會自動補上。
> （原本有一支 07:00 的 `MorningIndex` 專門補這個，已於 12-06 停用，見下。）

#### 🚩 最該先知道的一件事：本機排程不可靠，Actions 才是主力

12-01 當時的寫法是「本機是快速路徑、Actions 是保底」。**跑了四天之後，這個描述要修正。**

| 日期 | 本機排程 | GitHub Actions |
|---|---|---|
| 12-03 | ✅ CloseQuotes 13:35、DailyUpdate 17:33 都正常提交 | ✅ 11:27 跑過一次 |
| 12-04 | ❌ **17:30 跑到一半被中止**，沒提交 | ✅ 14:48、17:57 兩次，資料完整 |
| 12-05 ~ 12-06 | 週末，無 | 週末，無（cron 設 `1-5`） |

12-04 的 `LastTaskResult = 3221225786`（`0xC000013A` = `STATUS_CONTROL_C_EXIT`），
log 停在「--- 三大法人買賣超 ---」就斷了 —— **機器在排程跑到一半時關機**。

**那天是 Actions 把資料補完的。** 如果 12-01 沒有把 Actions 的 schedule 重新啟用，
12/04 的資料就會停在半套。

> **給接手的 AI：不要再把本機排程當成主力。** 它會因為關機、睡眠而靜默失敗，
> 而且失敗方式是「跑到一半」，不是「完全沒跑」—— 後者還比較好發現。

**`MorningIndex` 自 2026-11-30 之後一次都沒跑成，已於 2026-12-06 停用。**
`WakeToRun` 曾改成 `True`、電源方案的喚醒計時器 AC/DC 也都開了（12-01 做的），
但那些只能從**睡眠**叫醒，**關機叫不醒**。這支排程在目前的使用習慣下形同虛設，
而它的工作（把最新一列的美股欄位補成當天收盤）任一次主排程都會做到，
所以 12-06 把工作排程器裡的 `QuantaSectorSite-MorningIndex` 設為 **Disabled**。

> 腳本 `scripts/refresh_index.ps1` **保留**，需要立刻補美股收盤時手動跑：
> `powershell -ExecutionPolicy Bypass -File scripts\refresh_index.ps1`
> 現在的本機排程只剩兩支：`CloseQuotes`（13:35）與 `DailyUpdate`（17:30）。

#### ⚠️ 12-06 收拾過一次「跑到一半」的工作目錄（做法記下來）

接手當下本機是：落後 `origin/main` 三個 commit，且有 5 個未提交的資料檔。
那 5 個檔是 12/04 那次被中止的排程留下的**半套快照**：

* `realtime` / `quanta_latest` / `sector_stocks` / `financials_history` / `index_compare` → 已更新到 12-04
* `institutional` / `news` / `signals` / `leaders_history` → 還停在 12-03（那幾步沒跑到）

而 `origin/main` 上 Actions 跑的是**完整**的 12-04。所以本機那份嚴格劣於線上。

處理方式（下次遇到照做）：

1. **先比對再決定**，不要直接 commit —— 交接檔早就警告過「提交前先確認資料不是排程執行中途的快照」，這次就是那個情況。
2. 把那幾個檔**備份到暫存目錄**再丟棄，讓動作可逆。
   這次備份在 `…\scratchpad\halfrun_backup_20261206\`（暫存區，會被清掉，只是當下的保險）。
3. `git checkout -- data/` → `git pull --ff-only`。

> **判斷「半套」的方法**：看各資料檔的最後日期**彼此對不對得上**。
> 報價與日線到了今天、法人與訊號還在昨天 —— 那就是跑到一半。
> 單看任何一個檔案都看不出來。

#### 待辦（使用者尚未決定）

1. ~~要不要乾脆把 `MorningIndex` 停用~~ **12-06 已停用**（見上）。
   腳本保留當手動工具，本機排程剩 `CloseQuotes` 與 `DailyUpdate` 兩支。
2. ~~要不要讓本機主排程改成「開機後補跑」~~ **12-06 已加上**（見下）。
   保留 17:30 的觸發，另外在**使用者啟動資料夾**放一個捷徑，登入後 3 分鐘跑同一支腳本。

> **「開機後補跑」是怎麼做的（12-06）**
>
> 原本只靠工作排程器的 `StartWhenAvailable`，但 12-01 實測它並不可靠
> （MorningIndex 錯過 07:00 後，機器醒來也沒補，`NextRunTime` 直接跳隔天）。
>
> **想用工作排程器的登入觸發器，但做不到**：這台機器上
> `Register-ScheduledTask`（新建任務）與 `Set-ScheduledTask -Trigger`（加登入觸發器）
> 都會 **Access denied**，需要管理員權限。
> 但改既有任務的「時間」或「啟用狀態」可以（12-01 改 17:30、12-06 停用 MorningIndex 都成功）。
>
> 所以改用**使用者啟動資料夾**（不需要權限）：
> `…\Start Menu\Programs\Startup\QuantaSectorSite 開機補跑.lnk`
> → `wscript.exe "…\scripts\catchup_on_logon.vbs"`
> VBS 先等 3 分鐘（剛登入時網路還沒好，太早跑會整批 DNS 失敗、留下假的失敗紀錄），
> 再以隱藏視窗跑 `daily_update.ps1`。
>
> **「現在該不該跑」全部由 `daily_update.ps1` 自己判斷**（因為同一支任務的多個觸發器
> 無法各自帶參數，而且啟動資料夾也傳不了情境），兩道守衛：
>
> | 守衛 | 規則 | 為什麼 |
> |---|---|---|
> | 一 | **13:30 ~ 17:30 之間不跑** | 這段時間 `realtime.json` 已是今天，但 FinMind 日線要 15:22、類股指數要 17:01 才出得來。此時跑 `build_index_compare.py` 會因「交易日曆落後 `marketDate`」而以結束碼 2 收尾 —— 那是誤報。13:30 之前跑則完全安全（各檔日期一致，剛好補昨天） |
> | 二 | **今天 17:30 之後已成功跑過就不跑** | 一天開機好幾次不必重跑。戳記 `logs/last_full_run.txt` 記的是**完整時間**不是日期，所以早上的補跑不會擋掉當天 17:30 那一次 |
>
> 兩道都只在沒帶 `-Force` 時生效。要強制跑（例如想在盤中重抓）：
> `powershell -ExecutionPolicy Bypass -File scripts\daily_update.ps1 -Force`
>
> ⚠️ **寫這段時踩到一個無聲失敗，記下來**：守衛二原本寫
> `$Last = $null; [datetime]::TryParse($s, [ref]$Last)`，
> 但 PowerShell 會丟「Cannot find an overload for "TryParse" and the argument count: "2"」，
> 而 `$ErrorActionPreference = 'Continue'` 讓它**悄悄跳過整個 if** ——
> 守衛看起來存在、實際上從來沒生效（實測時整條流程照跑才發現）。
> 必須宣告成 `[datetime]$Last = [datetime]::MinValue`。
3. ~~`report-source-timing` 那支 Claude 排程可以考慮關掉~~ **12-06 已連同另一支一起刪除。**

> **Claude 排程（這個 app 自己的排程，和 Windows 工作排程器無關）：現在一支都沒有。**
>
> 12/01 曾建過兩支一次性任務（`fireAt`，不是 cron）：
> `check-index-schedules`（早上檢查指數排程有沒有跑）與
> `report-source-timing`（傍晚回報資料源出現時間）。
> 兩支都跑完就自動停用、本來就不會再觸發，12-06 把它們從清單刪掉，
> 各封存了 1 個執行 session。
>
> **量測結果在刪除前已經抄進歷史清單 #13，沒有損失。**
> 它們的 `SKILL.md`（也就是當時給的提示詞）還留在
> `C:\Users\User\.claude\scheduled-tasks\<taskId>\SKILL.md`，需要時可以回頭看。

### 這是什麼

台股「電腦及週邊設備類股（TWSE 04）」的產業鏈與投資分析網站。
**純前端**（HTML + 原生 JS + Chart.js + Three.js + SVG），**零後端**，部署在 GitHub Pages。
資料以靜態 JSON 存在 repo 裡，由排程腳本每日更新後提交。

| 頁面 | 檔案 | 內容 |
|---|---|---|
| 類股中樞 | `index.html` | 16 檔產業鏈樹狀圖、財務比對矩陣、個股彈窗（含投資價值總評與催化劑） |
| 投資策略與訊號 | `strategy.html` | 規則評分、進出場價位、事件警示、回測、問答機器人 |
| 投資方案規劃 | `plan.html` | 風險預算法部位計算、情境試算、三道防護閘門 |
| 龍頭個股專頁 | `stock.html?id=股號` | 5 檔龍頭：沿革、3D 產品、量價、財報、憑什麼是龍頭、產業鏈、獲利分配、籌碼、投資總評、訊號 |
| 新聞與市場情報 | `news.html` | 盤面速覽、三大法人、新聞牆、**年報行情比較（公布前後五段，見 15-3）** |
| 廣達 2382 專頁 | `quanta.html` | 旗艦專頁，另含 BOM 成本、「低毛利為何仍是龍頭」分析、**類股 3D 六角浮島總覽（見 15-2）** |
| 資料來源與引用 | `sources.html` | 全站資料來源、更新機制、引用文獻、計算定義、免責 |

線上網址：`https://itachi923.github.io/quanta-ai-supply-chain/` + 檔名

**頁首切換列共 6 個分頁，但 7 個 HTML 檔各存一份，改動必須同步。**
`quanta.html` 不另設分頁（廣達是六檔龍頭之一，從「🏆 龍頭個股專頁」進入），
該頁沿用龍頭分頁的 `active`，否則停在那一頁時整列都沒有選取狀態。
`news.html` 的頁尾 `.footer-links` 還有第八份跨頁連結列（`sources.html` 的頁尾也有一份）。

### 最常用的一行

```powershell
powershell -ExecutionPolicy Bypass -File scripts\daily_update.ps1
```

依相依順序跑完 9 支腳本、只在有變動時提交推送，紀錄寫在 `logs/`（已 gitignore）。

### 資料檔與產生它的腳本

| 資料檔 | 產生腳本 | 連網 | 說明 |
|---|---|---|---|
| `realtime.json` | `fetch_realtime_quotes.py` | ✅ | 證交所 MIS 13:30 收盤快照 |
| `quanta_latest.json` | `update_stock.py` | ✅ | 廣達 700+ 日線，兼作交易日曆 |
| `sector_stocks.json` | `build_sector_data.py` | ✅ | 16 檔主檔（簡介、產業鏈、60 日線、財報） |
| `financials_history.json` | `build_financials_history.py` | ✅ | **季度財報，並回寫主檔的 financials** |
| `index_compare.json` | `build_index_compare.py` | ✅ | 類股指數 vs 大盤 |
| `institutional.json` | `build_institutional_data.py` | ✅ | 80 日三大法人與外資持股 |
| `news.json` | `build_news.py` | ✅ | 近 10 天新聞，兩層去重 |
| `signals.json` | `build_signals.py` | ❌ | 規則評分與進出場（純運算） |
| `leaders_history.json` | `build_leader_history.py` | ❌ | 6 檔龍頭 300 日線（增量累積） |
| `company_profiles.json` | **人工維護** | — | 16 檔的投資催化劑與風險（`thesis`）＋ 6 檔龍頭的沿革與龍頭論據（`leaderCase`），**排程不會覆寫** |
| `backtest.json` | `backtest_signals.py` | ❌ | 回測統計，**手動執行、不在排程** |
| `earnings_week.json` | `build_earnings_week.py` | ❌ | 年報行情比較（公布前後五段），**手動執行、不在排程**；讀 `history_long.json` |
| `history_long.json` | `fetch_long_history.py` | ✅ | 回測用長期資料，**已 gitignore** |
| `backtest_trades.json` | `backtest_signals.py` | ❌ | 完整交易明細，**已 gitignore** |

### 排程裡的順序相依（改順序會壞掉）

1. `update_stock.py` 要在 `build_index_compare.py` **之前** —— 後者拿前者的日線當交易日曆。
   `update_stock.py` 失敗時交易日曆就少了今天，指數那一步會印「需抓取 0 天」正常結束。
   2026-11-30 就這樣踩過（見 3-6）：主排程只標一個步驟失敗，實際上壞了兩個。
   ✅ **12-01 已補上檢查**：`build_index_compare.py` 會拿 `realtime.json` 的
   `marketDate`（來自證交所 MIS，獨立於 FinMind）跟日曆最後一天比對，
   日曆落後就印明確錯誤並以結束碼 2 結束（見 3-7）。
   **但「結束碼 0」仍然不等於資料是對的，驗收一樣要看資料檔最後一列的日期。**
2. `build_financials_history.py` 要緊接在 `build_sector_data.py` **之後** ——
   後者每次都用 `STOCKS_CONFIG` 的硬寫值覆寫 `financials`，前者再換成真實財報。
   順序顛倒就會變回錯的估計值。
3. `build_signals.py` 要排在所有抓資料的腳本**之後** —— 它不連網，只是把它們換算成訊號。
4. `build_leader_history.py` 排最後，同樣不連網。

### 最重要的坑（全部實際踩過，細節見對應章節）

| # | 坑 | 後果 | 章節 |
|---|---|---|---|
| 1 | **FinMind 沒有即時報價** —— `TaiwanStockPrice` 只有日線收盤 | 曾長期顯示前一日收盤卻標成「即時」 | 3 |
| 2 | **原始股價未還原**，前端同步還會用原始資料覆蓋已還原的 history | K 線出現 -66% 假跳空 | 3-1, 3-2 |
| 3 | **整份覆寫 JSON 會洗掉事後注入的欄位**（`treeChain` 不在 `STOCKS_CONFIG` 裡） | 16 檔樹狀圖**無聲消失** | 4-6 |
| 4 | **抓取失敗被記成「已抓過」** | 被限流的新聞**永久遺失**且無徵兆 | 3-4 |
| 5 | **PowerShell 5.1 需要 UTF-8 BOM** | 中文錯亂導致 .ps1 語法錯誤 | 3-6 |
| 6 | **訊號頁是「投資建議」性質的輸出** | 數字錯誤會讓人真的賠錢，比視覺 bug 嚴重 | 7 |
| 7 | **回測的前視偏誤** | 補上「成交當根不准停利」後平均報酬從 0.51% 掉到 0.35% | 7-6 |
| 8 | **JS 相鄰字串字面值不會自動串接**（Python 會） | 機器人回答被 ASI 默默截掉一半，不報錯 | 7-6 |
| 9 | **plan.html 會輸出具體張數金額** | 錯的算式比錯的數字更糟，使用者會以為自己算錯 | 8 |
| 10 | **CSS Grid 的 `1fr` 不會縮到小於內容的 min-content** | 放 nowrap 內容必溢出。**同一根因踩過三次** | 10-4, 12 |
| 11 | **財務數字曾是人工填的估計值** | 廣達毛利寫 8.7%、實際 4.75%；川湖寫 68.2%、實際 88.2% | 11-1 |
| 12 | **`EquityAttributableToOwnersOfParent` 在兩個資料集意義不同** | 損益表是「淨利」、資產負債表才是「權益」；誤用讓 ROE 跑出 756% | 11-3 |
| 13 | **Three.js 的 metalness 接近 1 且無環境貼圖 → 全黑** | 第一版滑軌完全看不出形狀 | 10-3 |
| 14 | **兩套排程同時寫同一批 JSON，而本機腳本從不 `git pull`** | 遠端一旦領先，本機 push 永遠被拒，網站安靜停更 | 3-8 |
| 15 | **GitHub Actions 的 schedule 落後 cron 9~13 小時** | 曾跑在美股交易時段，把美股**盤中價**當收盤價寫進指數資料。12-01 已從腳本端修掉（`fetch_us` 丟掉未收盤的 K 棒），延遲本身仍在，只是變得無所謂 | 3-8 |
| 16 | **本機排程會「跑到一半」被關機中止** | 資料檔變成半套：報價到今天、法人還在昨天。單看一個檔看不出來，**要比對各檔日期彼此對不對得上** | 0-0 |
| 17 | **r128 的 `CSS2DRenderer` 每幀依物件自己的 `visible` 改寫 `display`，且不看父層** | 篩選時島藏了、名牌還浮在空中；直接改 `element.style` 下一幀就被蓋回去 | 15-2 |
| 18 | **事件研究只有 4 個觀測年時，平均值會被單一年份決定** | 2025-04 關稅急殺落在視窗裡，若只看平均會得出「年報後一週大跌、再兩週大漲」這種有數字、有圖表但完全錯誤的結論 | 15-3 |

**共通教訓：這個專案最危險的錯誤都是「無聲」的** —— 不會報錯，只會顯示錯的東西。
改完任何資料管線，一定要實際開瀏覽器看畫面，不要只看檔案。

### 絕對不要做的事

**資料正確性**
- 不要宣稱任何資料是「即時」。全站都是每日收盤，頁面必須標出資料日期（見 3-5）。
- 不要直接 `json.dump` 覆寫 `data/*.json`，先合併既有欄位（見 4-6）。
- 不要把會變動的財務數字寫死在文案句子裡。改用真實財報後，
  「毛利率 68.2%」「獲利三率三升」這類句子全都變成錯的（見 11-4）。
- 不要讓多來源後備用固定優先序，要比較資料本身的時間戳（見 3）。

**圖表與版面**
- 不要用雙數值軸。尺度差很多的序列要指數化到同一基準（見 3-3、4）。
- 不要在 `display:none` 的容器裡建立 Chart.js 或 Three.js 畫布（寬度為 0，見 4-5）。
- 不要用行內樣式寫 grid 欄數（會蓋掉手機版 media query）。
- grid 裡放 `white-space: nowrap` 的內容，一律用 `minmax(0, 1fr)` 並視情況補 `min-width: 0`。
- Chart.js 設 `maintainAspectRatio: false` 時，容器一定要有固定高度，否則畫布會無限長。

**投資內容的分際（最重要）**
- 不要把 `strategy.html` 的措辭改成斷言式建議（「必漲」「保證」「建議買進」）。
  一律用「規則判定」「條件成立」「參考價位」，免責聲明必須留在頁面最上方（見 7-0）。
- 不要拿掉 `plan.html` 的三道閘門（非閒置資金／借貸資金／金額過小），
  也不要讓它新增沒有算式的數字（見 8-1）。
- 不要把回測的規則另外寫一份，一律用 `scripts/signal_rules.py`（見 7-6）。
- 不要在任何前端檔案放 API 金鑰。這是公開靜態頁，金鑰等同公開（見 7-3）。
- `company_profiles.json` 裡查不到可靠來源的事項（例如部分公司的創辦人身分）
  **刻意留白，不要為了版面完整而補上**（見 12-1）。

### 驗證清單（改完資料或圖表後照著跑）

1. **開瀏覽器實際看畫面**，不要只看 JSON。截圖會因縮放失真，量測比截圖可靠，兩者都做。
2. 個股彈窗的 `modalHistory` 最大單日跳動不得超過 ±10%（台股漲跌停），超過代表還原沒生效。
3. `document.documentElement.scrollWidth > clientWidth` 為真 = 有水平溢出。
   **用真實視窗尺寸測，不要用 `body.style.width`** —— 後者測不到 media query。
4. 逐元素檢查 `scrollWidth > clientWidth` 找文字截斷，**要檢查每一欄／每一檔**，
   不要只看自己剛改的那個（曾因此漏掉 ROE 欄被遮住、川湖四位數股價被切）。
5. `treeChain` 必須維持 16/16。
6. 所有 canvas 的高度應在 40~700px 之間，0 或數千都代表容器高度有問題。
7. Console 不應有錯誤（FinMind 限流的 CORS 除外；`ERR_BLOCKED_BY_CLIENT` 是瀏覽器擴充功能擋的，與網站無關）。
8. 改過 `signal_rules.py` 後，線上訊號與回測**都要重跑**，並確認回測數字有跟著變
   （沒變代表有一邊沒用到共用模組）。
9. 改過 `build_signals.py` 後，檢查 `stopPct` 都在 -12% 以內、`rr` 落在 0.7~2.5、
   `holdDaysMin/Max` **每檔都不一樣**（全部相同代表壓力區判斷失效，見 7-2）。
10. 改過 `build_financials_history.py` 後，檢查 ROE 在 0~80%、毛利率 0~100%、殖利率 0~20%。
    超出範圍幾乎都是取錯欄位。
11. 改過顏色之後，要量 **WCAG 對比**，不能只用眼睛看。
    直接踩在頁面背景上的文字只有 `--text-muted` 一種（7 頁都量過），它是唯一的瓶頸。
    做法：抓元素的 computed color 與「往上合成到第一個不透明祖先」的背景色，算對比，
    小字要 ≥ 4.5、大字（≥24px 或 ≥18.66px 且 ≥700）要 ≥ 3.0。
12. **改完產業鏈圖或 3D 區塊後**：節點／連線的三層數量要對（卡層、厚度背板、受光漸層各一；
    連線的厚度層、原線、流動層各一），漸層 `defs` 要掛上，`viewBox` 四周要留白給厚度與陰影。
13. **動到 3D 浮島後**：桌機與手機都要真的建出 canvas（延遲初始化靠 IntersectionObserver，
    容器寬度為 0 時不會建），名牌數要等於島數，島群篩選時名牌／橋／弧線要一起藏。
14. **做任何「事件研究」類的統計前**，先問「樣本有幾個」。四個觀測值就要附
    leave-one-out（逐一拿掉某一年重算），否則結論會被單一年份的大行情決定。
15. 等 GitHub Pages 部署時，**用這次改動才有的唯一字串當標記**。
    曾用 `position: sticky` 當標記，但頁首本來就有，導致誤判成已上線。

### 這個專案的工作慣例

- **每次改動都要先問「這會不會和別處的數字打架」。** 本專案最常見的 bug 不是壞掉，
  而是兩個地方顯示不同的數字。
- **發現比當前任務更重要的問題時，先說，不要默默繞過。**
  人工填的財務數字就是這樣被發現的。
- **使用者的需求若涉及投資建議的分際，照做但要說明界線**，
  不要拒絕，也不要假裝沒有界線。
- 提交訊息寫清楚「為什麼」與「踩到什麼」，不要只寫「修正 bug」。

**和本機排程共存（實際踩過）**
- 排程（每日 17:30，錯過會在開機後補跑）會**自己 `git add` / `commit` / `push`**，
  而且會把你尚未推送的 commit 一起帶上去。
- 因此：**提交前先確認資料不是排程執行中途的快照。**
  曾在排程跑到一半時提交，抓到 `build_sector_data.py` 已覆寫、
  `build_financials_history.py` 還沒跑完的狀態，財報是錯的。
  判斷方法：`tasklist | grep python`，或看 `logs/` 最新一行是否停在某步驟。
- **改寫本機歷史（reset / rebase / amend）之前一定要先 `git fetch`。**
  曾以為兩個 commit 還沒推送而重整，結果排程早就推上去了，造成分歧。
  所幸內容相同，對齊遠端即可收尾；但若內容已不同，
  就會變成要在已發布的歷史上做取捨。

---

## 1. 專案核心基本資訊

- **本地工作目錄**：`c:\Users\User\Desktop\0923\quanta-ai-supply-chain`
- **GitHub 儲存庫**：`https://github.com/itachi923/quanta-ai-supply-chain.git`
- **主要分支**：`main`
- **GitHub Pages 線上展示網址**：
  - 💻 **首頁（電腦及週邊設備類股中樞）**：[https://itachi923.github.io/quanta-ai-supply-chain/](https://itachi923.github.io/quanta-ai-supply-chain/)
  - 📰 **新聞與市場情報中心**：[https://itachi923.github.io/quanta-ai-supply-chain/news.html](https://itachi923.github.io/quanta-ai-supply-chain/news.html)
  - 🤖 **廣達旗艦專頁（廣達 2382 全景深度研究）**：[https://itachi923.github.io/quanta-ai-supply-chain/quanta.html](https://itachi923.github.io/quanta-ai-supply-chain/quanta.html)
- **自動更新**：兩套並行 —— 本機 Windows 工作排程器 `QuantaSectorSite-DailyUpdate`（每日 17:30，快速路徑）＋ GitHub Actions `每日情報資料更新`（保底，電腦沒開機時照跑）。詳見 0-0 與 3-8

---

## 2. 專案背景與架構全景

本專案旨在打造台灣加權指數 **「電腦及週邊設備類股（TWSE 04）」** 的權威級產業鏈地圖與投資分析中樞，以純前端（HTML5 / 原生 CSS / 原生 JavaScript / SVG / Chart.js）打造，零後端依賴，完全託管於 GitHub Pages。

### 六頁體系（5 個分頁 + 廣達旗艦專頁）：

```mermaid
flowchart TD
    A["電腦及週邊設備類股中樞 (index.html)"] -->|頁首切換列| S["投資策略與訊號中心 (strategy.html)"]
    A -->|頁首切換列| N["新聞與市場情報中心 (news.html)"]
    S --> S1["類股階段研判 擴張/整理/收縮"]
    S --> S2["規則式四面向評分 16 檔"]
    S --> S3["參考進出場價位與出場紀律"]
    S --> S4["當日事件警示"]
    S --> S5["本地規則問答機器人"]
    A -->|頁首切換列/彩蛋通道| B["廣達 2382 專屬全景旗艦專頁 (quanta.html)"]
    N --> N1["盤面速覽 16 檔收盤行情"]
    N --> N2["三大法人買賣超動向 (可切當日/5日/20日)"]
    N --> N3["類股新聞牆 (可依個股篩選)"]
    A --> C["全族群 16 檔精選個股"]
    C --> D["5 大子族群分門別類展示"]
    C --> E["族群龍頭焦點卡片 (Leader Spotlight)"]
    C --> F["互動式財務矩陣比較大表 (Comparative Matrix)"]
    C --> G["個股深度抽屜 (Modal)"]
    G --> H["專屬雙向樹狀支鏈產業鏈圖 (SVG)"]
    G --> I["近 60 天量價走勢圖 (Chart.js)"]
    G --> J["最新季報獲利三率與基本面資料"]
    G --> K["FinMind 即時股價 API 同步"]
```

1. **`index.html`（電腦及週邊設備類股中樞）**：
   - **全球戰略地位看板**：四大全球制霸數據（AI伺服器代工 >90%、筆電製造 >80%、導軌專利 >80%、水冷模組全球首位）與台灣代工演進史。
   - **5 大子族群分門別類**：
     1. `odm`：AI 伺服器整機與系統代工（廣達、鴻海、緯創、緯穎、英業達、和碩）
     2. `components`：伺服器關鍵零組件與散熱（奇鋐、雙鴻、川湖、勤誠）
     3. `ipc_iot`：工業電腦與邊緣物聯網（研華、樺漢）
     4. `brand_pc`：電腦品牌與電競旗艦（華碩、微星）
     5. `peripherals`：週邊設備與智慧顯示（佳世達、致伸）
   - **族群領軍龍頭（Bellwether）焦點卡片**：廣達（2382，代工龍頭）、川湖（2059，導軌霸主）、奇鋐（3017，散熱總冠軍）、研華（2395，工控龍頭）、華碩（2357，品牌旗艦）。
   - **多維度財務矩陣比較大表**：支援依股號、族群、股價、漲跌幅、近四季 EPS、單季營收、毛利率、營業利益率、ROE 即時點擊排序與子族群篩選。
   - **個股深度彈窗（Modal）**：點選 16 檔任一檔股票，即展開**該股專屬的雙向樹狀支鏈產業鏈圖**、近 60 天歷史量價線圖、財務指標，並即時連線更新。
   - **類股指數 vs 大盤強弱對照（深度導航 2）**：電腦及週邊設備類指數與大盤加權指數的
     資金輪動對照，含 4 張摘要卡、自動解讀、指數化走勢圖、相對強度 RS 圖與數據表格，
     支援近 1／3／6 個月與全區間切換。
   - **量價圖 K 線切換**：每檔個股彈窗的 60 日量價圖支援「收盤線圖 ⇄ K 線圖」切換，
     K 線模式疊加 MA20 月均線，價格面板與成交量面板上下分離（不使用雙軸），成交量柱色與 K 棒同步。
   - **籌碼面區塊（Institutional Chips）**：每檔個股彈窗下方附三大法人買賣超與外資持股分析 —— 6 張摘要數字卡、三大法人每日買賣超堆疊柱狀圖、外資持股比例走勢圖、可切換的數據表格，並支援近 20／40／60 日區間切換。

2. **`quanta.html`（廣達 2382 旗艦專頁）**：
   - **頂部動態 Ticker**：即時股價、漲跌點數、漲跌幅、本益比、成交量、成交金額、總市值。
   - **章節 1：基本資料與產品營收拆解**：林百里/梁次震創辦、華亞園區總部、QCT 雲達白牌直供模式；AI伺服器(55%)、筆電(32%)、車用電子(9%)、智慧醫療(4%)。
   - **章節 2：700+ 個交易日歷史日線與均線**：支援「收盤線圖 ⇄ K 線圖」切換，近1個月、3個月、6個月、1年、全週期過濾，自動計算 MA20 月線與 MA60 季線。
     價格面板與成交量面板上下分離（已於 2026-11-26 由雙軸改為雙面板），兩面板 Y 軸等寬以對齊日期軸。
   - **章節 3：最新財報基本面與獲利三率**：單季突破 1.1 兆元、累計四季度 EPS 突破 25.76 元、歷年營收/EPS長條圖、獲利三率（毛利率 8.72%、營益率 5.25%、淨利率 4.40%）三率三升折線圖。
   - **章節 4：全景樹狀支鏈產業鏈拓撲圖**：五層橫向雙向拓撲（上游葉子 11 家 -> 上游模組 6 大類 -> 中游 6 大代工廠 -> 下游 2 大應用 -> 下游 CSP 與終端巨頭 6 家），支援縮放平移、節點高亮關聯路徑、側欄 Inspector 詳解。
   - **章節 5：AI 伺服器機櫃 BOM 表成本結構**：運算模組(GPU/CPU 68%)、水冷散熱(12%)、高階電源(7%)、高多層PCB/CCL(5%)、專利導軌機箱(4%)、高速纜線(4%)。
   - **章節 6：籌碼面 —— 三大法人動向與外資持股結構**：6 張摘要數字卡、依實際數據自動生成的籌碼結構解讀（可辨識「外資提款、投信承接」等對作格局）、三大法人每日買賣超堆疊柱狀圖、外資持股比例走勢圖、數據表格，支援近 20／40／60／全區間（80 日）切換。
   - **章節 7：投資價值總評與催化劑**：四大上行催化劑與風險防範指引（原章節 6）。

3. **`strategy.html`（投資策略與訊號中心）**：見第 7 章完整說明。頁面由上而下是一條
   「先環境、再事件、最後個股」的決策動線：置頂免責聲明 → 資料日期列 →
   類股階段研判（擴張／整理／收縮）→ 當日事件警示 → 依風險屬性的條件成立名單 →
   全 16 檔評分總表 → 其餘個股訊號卡 → 方法論與已知限制；右下角常駐問答機器人。

---

## 3. 專案檔案結構

```
c:\Users\User\Desktop\0923\quanta-ai-supply-chain\
├── index.html                      # 主頁：電腦及週邊設備類股中樞
├── strategy.html                   # 投資策略與訊號中心（評分、進出場、事件警示、問答機器人，約 92 KB）
├── plan.html                       # 投資方案規劃器（風險預算法、情境試算、三道閘門，約 66 KB）
├── stock.html                      # 龍頭個股專頁樣板（?id=股號 驅動 5 檔，約 104 KB）
├── news.html                       # 新聞與市場情報中心（盤面速覽 + 三大法人 + 新聞牆）
├── quanta.html                     # 旗艦專頁：廣達 (2382) 深度基本面與拓撲圖 (約 162 KB)
├── sources.html                    # 資料來源與引用文獻（引用清單即時讀 company_profiles.json，約 35 KB）
├── README.md                       # 專案說明文件
├── PROJECT_MEMORY.md               # 本交接記憶檔
├── .gitignore                      # 忽略 desktop.ini / __pycache__ / .claude / logs / 大型回測資料
├── assets/
│   └── product-3d.js               # 6 檔龍頭代表產品的 Three.js 模型（stock.html 與 quanta.html 共用）
├── logs/                           # 本機排程執行紀錄（gitignore，不進版控）
├── .github/
│   └── workflows/
│       └── daily-data-update.yml   # 平日 14:10 與 17:10 更新全部資料（唯一的排程）
├── data/
│   ├── quanta_latest.json          # 廣達 700+ 筆歷史量價快取 (2024~最新)
│   ├── sector_stocks.json          # 16 檔精選股票完整資料庫（基本面、產業鏈樹狀節點、60天日線）
│   ├── institutional.json          # 16 檔近 80 個交易日三大法人買賣超 + 外資持股比例 (約 151 KB)
│   ├── realtime.json               # 16 檔每日收盤報價（證交所 MIS 13:30 收盤快照）
│   ├── index_compare.json          # 類股指數與大盤指數每日收盤（約 12 KB / 217 個交易日）
│   ├── news.json                   # 類股新聞滾動封存（最近 10 天，已跨個股與跨媒體去重）
│   ├── signals.json                # 策略訊號：評分、進出場價位、事件警示、名詞詞典（約 136 KB）
│   ├── backtest.json               # 回測統計結果（約 28 KB；完整明細與長期日線已 gitignore）
│   ├── leaders_history.json        # 6 檔龍頭各 300 根還原日線（約 166 KB，供個股專頁繪圖）
│   ├── financials_history.json     # 16 檔季度財報與股利（約 59 KB；回寫主檔 financials）
│   └── company_profiles.json       # 5 檔龍頭的公司沿革與出處（人工維護，排程不覆寫）
└── scripts/
    ├── build_sector_data.py        # 建構/更新 16 檔類股資料庫腳本 (串接證券 API，已改為保留 treeChain)
    ├── build_institutional_data.py # 建構/更新 16 檔籌碼面資料庫（三大法人 + 外資持股）
    ├── fetch_realtime_quotes.py    # 抓證交所 MIS 收盤報價，產出 realtime.json
    ├── build_index_compare.py      # 抓類股指數與大盤指數（增量更新，產出 index_compare.json）
    ├── build_news.py               # 抓 16 檔相關新聞（滾動封存 + 兩層去重，產出 news.json）
    ├── signal_rules.py             # 【共用】評分與進出場規則核心（純函式，不讀檔不連網）
    ├── build_signals.py            # 把上列 JSON 換算成策略訊號（不連網，必須排最後）
    ├── fetch_long_history.py       # 【回測】抓 2023 年起長期日線與籌碼 -> history_long.json
    ├── backtest_signals.py         # 【回測】回放歷史訊號 -> backtest.json（手動執行，不在排程）
    ├── build_leader_history.py     # 龍頭 300 根日線（不連網、增量累積，排在訊號之後）
    ├── build_financials_history.py # 季度財報與股利，回寫 financials（必須緊接 build_sector_data 之後）
    ├── adjust_prices.py            # 還原股價：除權息（精確）+ 股票分割（啟發式後備）
    ├── enrich_tree_chains.py       # 為 16 檔個股注入精緻專屬產業鏈拓撲資料
    ├── update_sector_subgroups.py  # 更新 5 大子族群分組與龍頭標記
    ├── update_stock.py             # 更新廣達最新日線資料（同時提供交易日曆給指數腳本）
    ├── probe_source_timing.py      # 診斷工具：量各資料源當天幾點才出現（不在每日排程）
    ├── build_earnings_week.py      # 年報行情比較：公布前後五段的事件研究（手動執行，見 15-3）
    ├── catchup_on_logon.vbs        # 登入後 3 分鐘補跑 daily_update.ps1（啟動資料夾捷徑指向它）
    ├── daily_update.ps1            # 本機排程主腳本：依序跑完全部更新並提交推送（每日 17:30）
    ├── refresh_quotes.ps1          # 收盤排程：只跑報價腳本更新收盤價並提交（每日 13:35）
    └── refresh_index.ps1           # 只跑指數腳本補美股收盤並提交
                                    #（原每日 07:00，2026-12-06 停用排程，保留為手動工具）
```

---

## 4. 關鍵技術架構與避坑防護 (Crucial Technical Notes)

接手開發時，請**務必遵守**以下已驗證的重要工程規範：

### 1) 數字與幣別絕不換行（No-Wrap & Non-Breaking Space）
- **痛點**：之前在卡片或表格中，`NT$` 與數字（如 `44.35`）會因為容器壓縮被自動斷行成上下兩行。
- **解法規範**：
  - CSS 中所有涉及價格與金額的元素皆設定 `white-space: nowrap !important; word-break: keep-all; flex-shrink: 0;`。
  - JS 模板字串中一律使用 `NT$&nbsp;${price}` 與 `${symbol}${spread}&nbsp;(${pct}%)`，不可使用一般空格。

### 2) SVG 樹狀支鏈圖文字寬度自適應（Anti-Overflow Engine）
- **痛點**：節點文字過長（如「高階PCB與材料」或公司代號）容易超出矩形框框。
- **解法規範**：
  - 在繪製 SVG text 前，呼叫 `getFittedFontSize(text, maxWidth, defaultSize)` 動態測算文字寬度並調整字號（下限 9px），確保文字永不超出節點外框。
  - 連接線一律使用平滑三次方貝茲曲線（Cubic Bézier Curve: `M x1 y1 C ... x2 y2`），靜態高亮無重繪抖動。

### 3) 報價架構：每日收盤制（重要，演進過兩次，都踩過坑）

> ⚠️ **先釐清一個曾經寫錯的觀念**：FinMind 的 `TaiwanStockPrice` **只有日線收盤資料，不是即時報價**。
> 盤中以當日日期查詢會回傳 **空陣列**。
> 2026-11-26 之前的版本到處寫「即時股價」，實際顯示的一直是 **前一交易日收盤價**。
> 當日 11:50 實測：網站顯示廣達 261.0（11/25 收盤），真實盤中價為 281.0。

- **真正的即時來源**：證交所 MIS `https://mis.twse.com.tw/stock/api/getStockInfo.jsp`
  - 支援一次批次查詢多檔：`ex_ch=tse_2382.tw|tse_3231.tw|...`
  - **3324 雙鴻為櫃買股，必須用 `otc_` 前綴**，用 `tse_` 會回傳空白紀錄。
  - **價格取值順序**：盤中逐筆撮合下頂層 `z` 多半是 `"-"`，必須依序退回
    `z` → `trade.z`（最近一筆成交價）→ `b` 委買首檔 → `o` 開盤價。
  - 其他欄位：`y` 昨收、`v` 累積成交張數、`u`/`w` 漲跌停價。MIS **不提供成交金額**，只能估算。
- **致命限制：MIS 不送 CORS 標頭**，瀏覽器從 GitHub Pages 直接呼叫一定被擋。
  Yahoo Finance 的 `query1.finance.yahoo.com` 同樣沒有 CORS 標頭；
  FinMind 的即時快照端點 `taiwan_stock_tick_snapshot` 需付費等級。
  **結論：沒有任何免費又支援 CORS 的台股即時 API 可供靜態網站直連。**
- **現行作法（2026-11-27 起）：每日收盤後更新一次，讀同源靜態檔**
  1. 排程（`.github/workflows/daily-data-update.yml`）在收盤後執行
     `scripts/fetch_realtime_quotes.py`，抓 MIS 的 13:30 收盤快照寫成 `data/realtime.json`。
  2. 連同其他資料一起提交回 `main`，前端直接讀 **同源** 的 `data/realtime.json`，
     完全不需要 CORS 繞道。
- **為什麼放棄盤中 5 分鐘更新**（曾經實作過，已移除）：
  1. 高頻 cron 最容易被 GitHub 降級或直接丟棄 —— 實測本 repo 的排程 **從未觸發過一次**
     （`schedule` 事件總數為 0，兩個 workflow 的執行紀錄全來自手動 `workflow_dispatch`）。
  2. 本站其餘資料（三大法人、指數、新聞、財報）本來就都是每日的，
     只有報價宣稱盤中，反而製造不一致的預期。
  3. 一天 80+ 次強制推送，為了 5 分鐘延遲的報價並不划算。
- **曾經的 `data-live` 分支作法已廢止**：原本用孤兒分支強制覆蓋推送快照，
  前端經 `raw.githubusercontent.com` 讀取（該網域確實有 `Access-Control-Allow-Origin: *`）。
  > ⚠️ **這個設計踩過一個無聲的坑**：前端無條件 **優先** 讀 `data-live`，
  > 一旦排程沒跑或推送失敗，停在舊日期的 `data-live` 會 **蓋掉 `main` 上較新的資料**。
  > 實測發生過：`data-live` 停在 11-26 13:30、`main` 已是 11-27 13:30，
  > 但三個頁面顯示的全是前一天的報價，且沒有任何錯誤提示。
  > 教訓：**多來源後備不能用固定優先序，要比較資料本身的時間戳**（或像現在這樣只留單一來源）。
- **誠實標示**：畫面顯示快照自帶的 `marketDate` / `marketTime`，
  文案寫「收盤價 2026-11-27 13:30:00（證交所 MIS）」，不寫「即時」。
- **首屏秒開仍然保留**：先用 `data/sector_stocks.json` 與 `data/quanta_latest.json`
  渲染日線與圖表，再以收盤快照覆寫價格欄位。

### 3-1) 還原股價（除權息 + 股票分割回溯調整）

- **痛點**：FinMind 與 TWSE 的原始價格皆為 **未還原**。個股一旦除權息或分割，
  K 線會出現假斷崖，均線、報酬率與漲跌幅全部失真。
- **實作**：`scripts/adjust_prices.py`（取代早期只處理分割的 `adjust_splits.py`）。
  **兩層機制，順序不可顛倒**：
  1. **除權息還原（精確）** —— 來源 FinMind `TaiwanStockDividend`（免 token）。
     有實際配息配股金額，可算出精確因子：
     ```
     配股率 r     = 股票股利 / 10          （台股面額 10 元）
     除權息參考價 = (前一交易日收盤 − 現金股利) / (1 + r)
     還原因子 f   = 參考價 / 前一交易日收盤
     ```
     事件日 **之前** 的 OHLC 乘上 f、成交量乘上 (1 + r)。
  2. **分割偵測（啟發式，後備）** —— 只在 **套用除權息還原之後** 仍有單日 ±25%
     以上跳空時才啟動，因為面額變更／股票分割不會出現在股利資料集裡。
- **所有因子必須先用「原始序列」一次算完再套用**，否則較早的事件會用到
  已被後面事件縮放過的價格，造成連鎖誤差。

> ⚠️ **一個曾經判斷錯誤的案例，留作教訓**
> 緯穎 (6669) 2026-09-02 由 7,800 跳到 2,610，早期版本的啟發式判定為
> 「1:3 股票分割、係數 **3.0**」。接上股利資料後才發現，那其實是
> **股票股利 19.8279 元的除權**，配股率 1.98279，精確係數為 **2.98279**。
> 啟發式猜的 3.0 有 **0.57% 誤差**，而且事件類型也標錯了。
> 教訓：有權威資料來源時就不要用數字去猜事件類型。

- **對照組**：**川湖 (2059)** 同期 14,340 → 6,505 **無單日斷點**，屬真實連續下跌，
  兩層機制都不會動它（只會套用它自己 2026-08-27 的現金股利 51 元，因子 0.996485）。
- **可追溯**：調整後寫入 `"priceAdjustments": [{"date","kind","factor","cash","stock"}]`
  （取代舊的 `splits` 欄位）。
- **先 dry-run 再套用**：`python scripts/adjust_prices.py` 只報告，加 `--apply` 才寫檔。
  日常則由 `build_sector_data.py` 與 `update_stock.py` 自動套用，重跑不會失效。

### 3-2) 前端必須重新套用還原因子（容易漏掉）

- **痛點**：本地 JSON 裡的 `history` 已經還原過，但 **即時同步會用 FinMind 的
  原始未還原日線覆寫它**，假斷崖就會整個跑回來。
  實測：緯穎彈窗 K 線最大單日跳動一度顯示 66.54%，而資料檔裡其實是 9.94%。
- **兩個覆寫點**：
  - `index.html` 的 `syncSingleStockLive()` → `stock.history = raw.map(...)`
  - `quanta.html` 的 `fetchLiveStockData()` → `rawDailyPrices = json.data`
- **解法**：兩頁都加入 `applyPriceAdjustments(rows, adjustments)`，
  對 API 取回的原始列重新套用一次因子（與 Python 端同一套邏輯）。
  因子來源是本地 JSON 的 `priceAdjustments` 欄位，所以 **本地快取要先載入成功**。
- **驗證方式**：開啟個股彈窗後檢查 `modalHistory` 的最大單日跳動，
  台股有漲跌停限制，**任何超過 ±10% 的單日跳動都代表還原沒生效**。

### 3-3) 多指數強弱對照（台股 7 + 美股 4）

> 2026-11-30 從「類股 vs 大盤」兩條線擴充為 11 條（台股 7、美股 4），可自由勾選疊圖。

**目前追蹤的指數**

| 市場 | key | 指數 |
|---|---|---|
| 台股 | `sector` | 電腦及週邊設備類指數（本類股） |
| 台股 | `market` | 發行量加權股價指數（大盤） |
| 台股 | `semi` / `elec` / `compo` | 半導體類 / 電子工業類 / 電子零組件類 |
| 台股 | `tw50` / `exelec` | 臺灣 50 / 未含電子 |
| 美股 | `spx` / `ixic` / `dji` / `sox` | 標普 500 / 那斯達克綜合 / 道瓊工業 / 費城半導體 |

⚠️ **`market` 與 `sector` 兩個 key 不可改名** —— `build_signals.py` 與
`backtest_signals.py` 都直接讀這兩個欄位算相對強度。

- **台股資料來源**：證交所 MI_INDEX（每日收盤行情 - 類股指數）
  `https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=YYYYMMDD&type=IND&response=json`
  - **單次請求就含所有台股指數**（實測一次回 50+ 個），所以多追蹤幾個台股指數
    **不會多打任何一次 API**，只是多讀幾個欄位。
  - 回應是新版的 `tables` 結構（不是舊的 `fields`/`data`），要走 `payload["tables"][*]["data"]`。
  - 非交易日回傳 `stat != "OK"`，直接略過即可。
- **為什麼不用 FinMind**：FinMind 只有大盤（`TaiwanStockPrice` 用 `data_id=TAIEX` 可取得，
  實測可行），**沒有任何類股指數**。`IX0026` 這個代碼在 FinMind 查不到資料。
- **美股資料來源**：Yahoo Finance chart API
  `https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=2y&interval=1d`
  - 一個指數一次請求就拿到整段歷史，所以**美股不做增量，每次重抓覆蓋**。
  - **Stooq 的 CSV 端點已經不能用**（`https://stooq.com/q/d/l/?s=^spx&i=d`
    回的是 JavaScript 驗證頁，不是 CSV）。試過了，不要再試。
  - 時間戳換算日期時要先減 5 小時再取 UTC 日期，否則夏令／冬令時間會各錯一天。

- **時間軸以台股交易日為主**（兩個必須講清楚的處理）：
  1. 美股在某個台股交易日沒開盤（美股假日）時，**沿用前一個美股交易日的收盤** ——
     圖上會看到一小段水平線，那是正確的，不是資料壞掉。
  2. **時差**：美股某日的收盤發生在台股同日收盤**之後**。同列並排只是方便比較走勢，
     不代表台股收盤時就知道那個數字。**頁面上已寫明這件事，不要拿掉。**
  3. **排程時間造成的一日落差**（原由清晨排程補掉，該排程 2026-12-06 已停用，見下方 ⚠️）：
     主排程是台北 **17:30** 跑，那時美股當天還沒收盤（美東 04:15，當天收盤在台北隔天 04:00~05:00），
     所以 17:30 跑完時，**最新那一列的美股值是前一個美股交易日的收盤**。
     因此另外加了 `scripts/refresh_index.ps1`（工作排程器 `QuantaSectorSite-MorningIndex`，
     每日台北 **07:00**），在美股收完盤後只跑這支指數腳本並提交。
     > ⚠️ **這支排程已於 2026-12-06 停用**（喚醒計時器叫不醒關機的電腦，實測從未成功執行）。
     > 美股收盤改由下一次跑到 `build_index_compare.py` 的排程補上，腳本保留為手動工具。
     美股不做增量、整段重抓重對齊，所以清晨那次就會把前一個台股交易日那一列補成同日收盤。
     **「今天」那一列仍然會落後**（美股當天本來就還沒收盤），這是物理限制，不是 bug。
     選 07:00 的理由：美東夏令收盤 = 台北 04:00、冬令 = 台北 05:00，兩種都已收完，不必隨日光節約調整。
  4. 因為上面這件事，JSON 的每一列都存了 `usDate`（該列實際採用的美股日期），
     meta 另有 `usLatestDate`。前端的資料說明與 tooltip 都會把它標出來 ——
     **不要拿掉**，否則畫面會讓人以為那是台股同日的美股收盤。
     實測 218 列中有 5 列 `usDate != date`（MLK、陣亡將士、7/3、勞動節、感恩節）。

- **TWSE 與 Yahoo 都不送 CORS 標頭**，所以一律後端抓好寫成 JSON，前端讀同源靜態檔，
  與盤中報價快照同一套作法。
- **增量更新與自動回補**：`scripts/build_index_compare.py` 會先讀既有 JSON，只補抓缺少的交易日；
  **只要某一天缺少任何一個目前要的台股指數欄位，就會重抓那一天** ——
  日後在 `TW_INDICES` 加新指數時會自動回補歷史，不必手動刪檔
  （2026-11-30 新增 5 個台股指數時，218 天全部重抓，約 2 分鐘）。
  交易日曆直接取自 `quanta_latest.json` 的日線日期，不會把週末與休市日也打一遍。
  首次建立 217 個交易日約需 3 分鐘，之後每天只多抓一天。
- **自動更新**：本機排程（Windows 工作排程器 `QuantaSectorSite-DailyUpdate`，
  每日台北 17:30）會跑 `scripts\daily_update.ps1`，其中第 5 步就是本腳本，
  `data/index_compare.json` 也在提交清單裡 —— **這份資料本來就每日更新**。
  （`.github/workflows/daily-data-update.yml` 仍在，但 GitHub 的排程不可靠，見 3-6。）

- **圖表設計準則（這個功能的核心判斷）**：
  1. **絕不雙軸**。類股指數約 345 點、大盤約 38,000 點，尺度差了百倍。
     兩個 Y 軸的對齊位置是任意決定的，會做出資料裡根本不存在的相關性。
     一律 **指數化到「區間起點 = 100」** 後畫在同一個軸上，斜率高者即為資金流入方向。
  2. **相對強度 RS 另外成圖**。RS =（類股 ÷ 大盤）再指數化到 100，
     它回答的是「相對」問題，與絕對走勢不同，塞在同一張圖會混淆。
  3. 兩張圖都把 **100 那條基準線加深**（`grid.color` 用函式判斷 `tick.value === 100`），
     與籌碼面圖表的零軸處理一致。
  4. 類別色固定順序：類股 = 藍（slot 1）、大盤 = 橘（slot 2）；RS 單一序列用紫色。
     多指數的配色寫在 `index.html` 的 `IDX_COLORS`，**一個 key 一個固定顏色，不循環**。
  5. **美股一律虛線 + 方形圖例點**，台股實線 + 圓點 —— 不靠顏色也分得出市場別。
  6. 勾選鈕的狀態不只用顏色：外框加粗、底色變深、前面補一個 ✓。
  7. **至少保留一條序列**：全部取消勾選會讓圖空掉，`toggleIdxSeries()` 擋住最後一條。
  8. 除了疊圖，另有「區間漲跌排行」列出**所有**指數（含未勾選的），
     避免使用者只看到自己勾的那幾條就下結論。

- **這次踩到的兩個版面問題（都是序列變多才出現的）**：
  1. 圖表右上角的 `.chips-chart-badge` 是 `white-space: nowrap`，
     11 條序列時寬度 1376px、整頁溢出 177px。
     修法兩段：超過 3 條就只標「領先 / 落後」各一條（長度固定），
     並在窄螢幕的 media query 放行換行（與 `.chips-data-note` 同一個老毛病）。
  2. 排行卡的指數名稱原本用 `text-overflow: ellipsis`，
     「電腦及週邊設備類指數（本類股）」被切掉 —— **截斷等於資訊遺失**，改成可換行。

> ⚠️ **窄螢幕水平溢出的常見來源**：`.chips-data-note` 設了 `white-space: nowrap`，
> 一旦說明文字變長（例如帶上來源網址）就會在手機撐出水平捲軸。
> 已在 media query 中放行換行，並縮短說明文字。
> **驗證方式**：`document.documentElement.scrollWidth > clientWidth` 為真就是有溢出；
> 要定位元凶，逐一比對各元素的 `getBoundingClientRect().right` 是否超出視窗寬度。

### 3-4) 新聞情報資料管線

- **資料來源**：FinMind `TaiwanStockNews`（免 token），欄位有 `date`（含時分秒）、
  `stock_id`、`title`、`link`、`source`。
- **兩個與直覺相反的 API 行為（實測得出，務必記住）**：
  1. **只會回傳 `start_date` 當天的新聞**，不是「該日之後的全部」。
  2. **加上 `end_date` 反而回傳 0 筆**。
  => 因此必須「逐檔 × 逐日」查詢，無法一次抓一段區間。
     16 檔 × 10 天 = 160 次請求，首次建立約需 2～3 分鐘。
- **滾動式封存**：`scripts/build_news.py` 只保留最近 `KEEP_DAYS`（目前 10）天，
  已抓過的 (個股, 日期) 不重抓，但 **當天一律重抓**（當日新聞會持續增加）。
  平時每日排程只需約 32 次請求。
- **兩層去重（缺一不可）**：
  1. **跨個股合併**：一篇同時提到廣達與緯創的報導會掛在兩檔底下，
     合併成一筆並記錄所有相關個股，前端顯示「相關個股」標籤。
  2. **跨媒體合併**：同一則報導常被多家媒體轉載，FinMind 的標題結尾會帶來源名
     （「神達董座：…… - 聚財網」「神達董座：…… - 自由時報」）。
     若不處理，新聞牆會連續出現好幾則只差結尾的重複標題（實測確實發生）。
     解法是 `normalize_title()` 去掉來源後綴後當鍵合併，並保留所有來源，
     前端顯示成「聚財網 等 3 家」。
     > 後備規則只在最後一段「 - xxx」長度 ≤ 12 字時才裁切，
     > 避免把標題本身含有破折號的內容誤砍。

### 3-5) 「即時」一詞的使用準則

各項資料的實際更新頻率不同，頁面上必須誠實標示，不可一律寫「即時」：

| 資料 | 實際頻率 | 頁面標示方式 |
|---|---|---|
| 個股報價 | **每日收盤後一次** | 寫「收盤價 YYYY-MM-DD 13:30:00（證交所 MIS）」 |
| 三大法人 | **收盤後才公布**（約 15:00-16:00） | 明寫「由證交所收盤後公布」並標資料日期 |
| 類股指數 | 每日收盤後 | 標示區間起訖日 |
| 新聞 | 每日排程（可手動補跑） | 標示更新時間與保留天數 |

**全站沒有任何盤中即時資料。** 盤中時段畫面顯示的是前一交易日收盤價，
這是刻意的取捨（見章節 3），但必須標示清楚，絕不可寫成「即時」。

### 3-6) 自動更新改用本機排程（當時 Actions 排程不可用 —— 前提已於 11-27 失效，見 3-8）

> 🔺 **2026-12-01 追記：這一章的前提已經失效，但本章其餘內容仍然有效。**
> GitHub Actions 的排程從 2026-11-27 起**確實開始觸發**（公開 API 查證，
> 三次執行全部是 `event=schedule`），只是落後 cron 9~13 小時。
> 也就是說「Actions 排程不可用、所以改用本機排程」這個**理由**已經不成立 ——
> 但**結論仍然成立**，因為 Actions 的觸發落後 9~13 小時、會寫進美股盤中價。
> 2026-12-01 已把 workflow 的 `schedule:` 停用，現在只有本機排程會更新資料。
> **先讀 3-8 再動這一章的任何東西。**

- **問題（2026-11-26 當時的觀察）**：本 repo 的 GitHub Actions **排程從未觸發過一次**。
  `schedule` 事件總數為 0，兩個 workflow 的執行紀錄全部來自手動 `workflow_dispatch`。
- **已逐項排除**：workflow 檔案格式（純 LF、無 BOM、`on: schedule` 正確）、
  workflow 註冊狀態（`state=active`）、repo 設定（公開、非 fork、未封存、預設分支 main、
  Actions permissions 為 Allow all）、GitHub 服務狀態（Actions operational、無進行中事件）、
  卡住的排隊任務（queued / in_progress / waiting 皆為 0）。
  研判為 GitHub 端問題，可能與帳號較新（建立於 2026-09-30）有關，無法從外部驗證。
- **解法**：改由 Windows 工作排程器執行 `scripts/daily_update.ps1`。
  - 工作名稱：`QuantaSectorSite-DailyUpdate`，每日 17:30
  - 勾選 **StartWhenAvailable**：關機期間錯過的執行會在下次開機後自動補跑，
    所以電腦不需要整天開著（收盤價是固定的，晚幾小時抓結果一樣）
  - 以 **Interactive** 身分執行：git 憑證管理員需要使用者工作階段才能推送
  - GitHub Actions 的 `daily-data-update.yml` 保留為備援（手動觸發確定可用）

- **11-30 連鎖失敗的後續（2026-11-30 23:50 補記）**：
  當晚補跑主流程時**漏了 `build_index_compare.py`**，日線補回 11-30、指數卻停在 11-27。
  更糟的是 `index_compare.json` 的 `updated_at` 已被當天 07:00 的 MorningIndex 寫成 11-30，
  **檔案看起來是新的、內容卻是舊的**。
  → **補跑之後要逐檔確認「資料最後一列的日期」，不是看 `updated_at`。**
  MorningIndex 只補美股欄位，它跑成功不代表台股那一列存在。

- **第二支排程：`QuantaSectorSite-CloseQuotes`（每日 13:35，2026-11-30 新增）**
  - 只跑 `scripts/refresh_quotes.ps1` → `fetch_realtime_quotes.py`，只提交 `data/realtime.json`。
  - 存在理由：**網站上顯示的價格不是讀日線，而是讀 `realtime.json`** ——
    `index.html` / `quanta.html` / `news.html` 載入時都會跑 `syncAllLivePrices()`，
    用證交所 MIS 的快照覆蓋畫面上的價格（取不到才退回 FinMind 日線）。
    而 MIS 在 13:30 收盤後馬上就有收盤價，不必等 FinMind 的盤後日線。
  - **它只更新報價**。K 線最後一根、60 日線、財報、類股與美股指數、籌碼、訊號
    都要等證交所出盤後檔，13:35 還拿不到。
    所以 13:35~17:30 之間頁面是混合的：報價是當天、K 線最後一根是前一日。
    **這是刻意接受的取捨，頁面上也寫明了**，不要當成 bug 去「修」。

- **第三支排程：`QuantaSectorSite-MorningIndex`（每日 07:00，2026-11-30 新增，
  ⚠️ 2026-12-06 已停用，見 0-0）**
  - 只跑 `scripts/refresh_index.ps1` → `build_index_compare.py`，只提交 `data/index_compare.json`。
  - 存在理由：主排程 17:30 跑時美股當天還沒收盤，最新一列的美股值會落後一天（見 3-3）。
  - 兩支排程時間錯開九小時以上，而且只有這支會碰 `index_compare.json`，不會互相覆蓋。
  - 推送失敗時一樣把提交留在本地，當天 17:30 那支會一併推上去。

> ⚠️ **兩個 Windows 特有的坑，都實際踩過**
> 1. **PowerShell 5.1 需要 UTF-8 BOM**。沒有 BOM 時它以 ANSI(cp950) 讀取 .ps1，
>    中文註解會錯亂到連字串結尾都被打斷，腳本直接語法錯誤、連日誌都產生不出來。
>    存檔必須用 `utf-8-sig`。
> 2. **子程序輸出編碼**。要在腳本開頭設 `[Console]::OutputEncoding = [Text.Encoding]::UTF8`，
>    否則 Python 以 UTF-8 輸出的中文在日誌裡全是亂碼。
>
> 3. **一次 DNS 失敗造成的連鎖災情**（2026-11-30，一個事件兩個災情，都很有代表性）。
>    那天 17:15 的排程碰到 `getaddrinfo failed`：
>    - `update_stock.py` 掛掉 → 交易日曆沒有 11/30 →
>      `build_index_compare.py` 判定「需抓取 0 天」**正常結束**，指數也沒更新。
>      主排程只標了「1 個步驟失敗」，實際上是兩份資料沒進來。
>    - 同一時間 `fetch_realtime_quotes.py` 也抓不到，卻照樣寫出空快照（見下一條）。
>    結果：報價與籌碼是 11/30，日線、K 線、指數、財報停在 11/27，訊號則是混的。
>    **網站上同時存在兩個交易日的資料，而且沒有任何錯誤訊息。**
>    當晚手動補跑 `daily_update.ps1` 修好（指數因 TWSE 夜間維護補不到，
>    由隔天 07:00 的指數排程自動回補 —— 增量設計在這裡救了一命）。
>    **教訓：排程「完成」不等於資料正確。驗收要看每個資料檔的日期，不是看結束碼。**
> 4. **抓取失敗卻照樣寫檔，用空資料蓋掉好資料**（2026-11-30 實際踩到）。
>    那天 17:15 的排程遇到 DNS 失敗（`getaddrinfo failed`），MIS 16 檔全部沒抓到，
>    但 `fetch_realtime_quotes.py` 照樣把 `quotes={}`、`marketTime=None` 寫進
>    `realtime.json` 並提交推送 —— 不報錯，網站就突然沒有報價可用，
>    前端只能退回 FinMind 日線。這正是第 0 章說的「最危險的錯誤都是無聲的」。
>    已加兩道防護：**一檔都沒抓到就不寫檔**、**只取得部分會印警告**。
>    **日後任何「抓取後覆寫整份 JSON」的腳本，都要先問「抓到 0 筆時會發生什麼事」。**
> 5. **排程每天都提交只有時間戳不同的檔案**，是這次清晨排程才暴露出來的。
>    `build_index_compare.py` 原本無條件覆寫，`updated_at` 每次都變，
>    於是美股休市日也會天天產生一個沒有內容差異的提交。
>    已改成**先比對「排除 updated_at 之後的內容」，相同就不寫檔**，
>    `fetch_realtime_quotes.py` 也套用了同一招（13:35 那支在週末與休市日才不會空轉）。
>    日後新增「跑很頻繁、但資料常常沒變」的排程時，記得先檢查該腳本會不會空轉提交。

> 執行紀錄寫在 `logs/` 下的 `daily_update_`、`refresh_quotes_`、`refresh_index_`
> 三組月檔（已 gitignore）。
> 手動執行：
> `powershell -ExecutionPolicy Bypass -File scripts\daily_update.ps1`
> `powershell -ExecutionPolicy Bypass -File scripts\refresh_index.ps1`

### 3-7) 三支包裝腳本的結束碼（2026-12-01 新增）

11-30 的連鎖失敗有一半的殺傷力來自這件事：
**步驟失敗時 `daily_update.ps1` 只寫一行警告就繼續，腳本最後仍以 0 結束**，
所以工作排程器的 `LastTaskResult` 隔天還是 0 —— 從排程器完全看不出昨晚壞過。
三支包裝腳本犯的是同一個錯，一起改成同一套結束碼：

| 結束碼 | 意思 |
|---|---|
| 0 | 全部完成 |
| 1 | 致命錯誤（找不到 python），一步都沒跑 |
| 2 | 有步驟失敗 |
| 4 | 推送失敗 |
| 8 | 與遠端同步失敗（rebase 衝突，需人工處理，見 3-8） |

2 / 4 / 8 可相加，例如 6 = 步驟失敗且推送失敗。

用位元值而不是 1/2/3，是因為 1 已經被「找不到 python」佔用，
位元值不會有兩種情況撞到同一個號碼。

**`exit` 一律放在提交推送「之後」，這是刻意的。**
部分步驟失敗時，已經成功的那幾份資料仍然要推上去（維持原本行為）；
結束碼只負責在工作排程器留下紀錄，不是拿來中止這次更新。
如果把 exit 往前搬，就會變成「一步失敗，其他九步的成果全部丟掉」。

**三支腳本是 UTF-8 BOM + CRLF**（PowerShell 5.1 的硬性要求），
用腳本改寫它們時必須原樣寫回，否則中文會變亂碼並造成語法錯誤。
改完用這個檢查，不要只靠眼睛看：

```powershell
$errs = $null
[System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$null, [ref]$errs)
```

**但包裝腳本只能傳遞「python 腳本有回報的失敗」，而腳本自己可能不回報。**
12-01 13:51 的 CloseQuotes 就是這樣：16 檔全部 `getaddrinfo failed`，
連 `git fetch` 都解析不到 github.com，整支等於什麼都沒做，
`fetch_realtime_quotes.py` 卻 `return 0` —— 於是包裝腳本 0、`LastTaskResult` 也 0。
不覆寫既有快照是對的（那是 11-30 加的保護），但不能連報都不報。

已修（12-01）：`fetch_batch()` 多回傳一個 `reached`，
意思是「至少有一次真的連上 MIS 並拿到可解析的回應」，用它分開兩件完全不同的事：

| 情況 | 結束碼 | 理由 |
|---|---|---|
| 正常取得報價 | 0 | — |
| 當天快照早於 13:30（盤中） | 0 | 設計如此，本來就不寫檔 |
| 連得上 MIS 但一檔報價都沒有 | 0 | **非交易日就是長這樣**，每個週末都報錯會變成狼來了 |
| 一次都沒連上 MIS | 2 | 這才是故障 |

`build()` 的回傳值從「檔數」改成「結束碼」，`__main__` 改成 `sys.exit(build())`
—— 原本回 `len(quotes)`，若直接拿去當結束碼會變成 16。
三種情境都實際跑過（正常、把 MIS_URL 換成解析不到的主機、用不存在的代號）。

> **其餘 13 支 python 腳本目前都沒有明確傳回結束碼**，
> 只有在「未捕捉的例外」時才會以 1 結束。
> 凡是自己 try/except 吞掉錯誤後繼續的路徑，都還是無聲的。
> `build_index_compare.py` 的「需抓取 0 天」就是已知的一個（見上面的順序相依）。

**`build_index_compare.py` 也比照修了（12-01）。** 它是「安靜地不做事」的代表作：
交易日曆來自 `quanta_latest.json`，上游 `update_stock.py` 一失敗，日曆就少了今天，
它印「需抓取 0 天」然後正常結束。難處在於**休市日長得一模一樣**，
不能用「沒有新交易日」當失敗條件，否則每個週末都誤報。

解法是找一份**獨立於 FinMind 的「最後收盤日」**來對照 —— `realtime.json` 的
`marketDate`，它來自證交所 MIS：

| 情況 | 結束碼 |
|---|---|
| 日曆最後一天 == `marketDate` | 0（週末、休市日、或本來就最新） |
| 日曆最後一天 < `marketDate` | **2**（日曆落後，上游沒跑成功，會指名 `update_stock.py`） |
| 有要抓但一天都沒抓到 | **2**（MI_INDEX 異常，指數沒前進） |
| 完全沒有任何資料 | **2** |

`build()` 的回傳值同樣從「筆數」改成「結束碼」（原本回 `len(series)` = 219）。
四種情境都用假的 `data/` 目錄實跑過，包含重現 11-30 當晚的狀態。

> **`exit` 一樣放在寫檔之後**：日曆落後時，美股那段仍然照常更新寫入，
> 結束碼只負責留紀錄，不是拿來中止。

> ⚠️ **結束碼 0 仍然不代表資料是對的。**
> 來源回空值、或某一步判定「沒有新交易日要抓」，都會正常結束。
> 這次修的只是「失敗時排程器看得到」，不是「成功時資料一定正確」。
> 驗收永遠是看資料檔最後一列的日期。

### 3-8) 兩套排程同時在寫同一批資料（2026-12-01 已結案）

#### 證據

用公開 API 查（repo 是公開的，不必登入）：

```bash
curl -s -H "User-Agent: schedule-audit-script" \
  "https://api.github.com/repos/itachi923/quanta-ai-supply-chain/actions/runs?per_page=50"
```

「每日情報資料更新」這個 workflow 至今執行 3 次，**全部是 `event=schedule`**：

| 執行 | 實際開始（UTC） | 最接近的 cron | 落後 |
|---|---|---|---|
| #1 | 2026-11-27 18:53 | 09:10 | 9 小時 43 分 |
| #2 | 2026-11-30 19:01 | 09:10 | 9 小時 51 分 |
| #3 | 2026-11-30 22:25 | 09:10 | 13 小時 15 分 |

cron 自始至終都是 `'10 6 * * 1-5'` 與 `'10 9 * * 1-5'`（查過全部歷史版本，沒改過），
所以這是 GitHub 端的排程延遲，不是設定問題。
**3-6 說「排程從未觸發過一次」在 2026-11-26 寫的當下是對的，11-27 起就不對了。**

#### 為什麼這很嚴重

**① 落後 9~13 小時，等於會在美股交易時段跑，寫進盤中價。**
已經實際發生：

| 推送 | 時間 | 美東 | 寫進去的 S&P 500 |
|---|---|---|---|
| `7d6ba11` | 11-30 19:05 UTC | 14:05（交易中） | 7,350.36 ❌ |
| `8b451d7` | 11-30 22:29 UTC | 17:29（已收盤） | 7,344.73 ✅ |

那天剛好後面又跑了一次才蓋成正確值。**只跑一次的日子就會錯一整天。**

**② 三支本機包裝腳本從來不 `git pull`。**

```
grep -c "git pull\|git fetch" scripts/*.ps1   →  全部是 0
```

它們的流程是 `git add` → `commit` → `push`。
只要遠端被 Actions 推過一筆，本機的 push 就會被拒（non-fast-forward），
腳本只寫一行「推送失敗，下次執行會一併推送」——
**但下次執行同樣不會 pull，所以同樣會被拒，永遠不會自己好。**
本機會一直累積 commit，網站則停在 Actions 最後一次推的狀態。

加了結束碼之後（3-7），這種情況至少會讓工作排程器顯示 `4`，
但**偵測不等於修復**，還是得有人處理。

#### ✅ 已修的那一半：推送前先同步（2026-12-01）

三支包裝腳本的 push 之前加了一段同步，三個設計重點：

1. **不論本次有沒有新提交都要跑。**
   卡住的狀態正是「本機有未推送的 commit、但資料沒再變動」；
   只在有新提交時才同步的話就永遠救不回來。
   現在流程是：（有變動才 commit）→ `git fetch` →
   落後就 `git pull --rebase -X theirs` → 領先就 push。
2. **衝突時取本機版。**
   用 `-X theirs` —— **rebase 期間 `theirs` 指的是「正在重放的本機 commit」，語意是反的。**
   這些排程只提交機器產生的 `data/*.json`，而本機那份是幾分鐘前才算出來的，所以本機版才對。
3. **rebase 失敗一定 `--abort`。**
   無人值守的腳本絕不能留下 rebase 進行中的狀態，否則下次執行會從壞掉的工作目錄開始。
   失敗時結束碼 +8，且這次不推送。

**三條路徑都用隔離的測試 repo 實測過**（`git clone --bare` 當假遠端，
一個 clone 扮 Actions、一個扮本機排程）：

| 情境 | 結果 |
|---|---|
| 本機與遠端同步 | 結束碼 0，「沒有待推送的提交」 |
| 兩邊都改了 `realtime.json`（可自動解） | 本機版勝出、**Actions 那筆仍保留在歷史裡**、推送成功、結束碼 0 |
| 遠端刪檔／本機改同檔（無法自動解） | 自動 `rebase --abort`、**無殘留 rebase 狀態**、不推送、結束碼 8 |

第二項同時驗證了「卡住自我復原」：那一輪沒有新資料、沒有新 commit，
但先前卡住的提交仍然被同步並推了出去。

#### 另一半：Actions 的 schedule —— 12-01 早上停用、同日晚上重新啟用

**先停用的理由**：同步機制解決的是「兩個寫入者互相卡死」，
**但沒有解決「Actions 會把美股盤中價寫進 `index_compare.json`」** ——
那是資料正確性問題，不是 git 問題，兩者必須分開處理。
當時的做法是把 `schedule:` 整段註解掉、只留 `workflow_dispatch:`。

**當晚又啟用的理由**：使用者指出「我的電腦不會一直開機」。
這一句話推翻了「只靠本機排程」的前提 ——
**喚醒計時器只能從睡眠叫醒，關機叫不醒**（那要主機板 BIOS 的 RTC Alarm），
而且 12-01 實測 `StartWhenAvailable` 的補跑並不可靠：
MorningIndex 07:00 沒跑，機器 09:35 醒來後也沒補，`NextRunTime` 直接跳到隔天。
所以純本機排程做不到「每天都更新」，只能做到「開機那天會更新」。

**啟用的前提是先把根因修掉，而且修的不是 Actions 是腳本：**
`build_index_compare.py` 的 `fetch_us()` 現在會讀 Yahoo 的
`meta.currentTradingPeriod.regular`（這一盤的 `start` / `end`，epoch 秒），
**現在還沒到 `end` 就丟掉日期等於 `start` 那天的 K 棒** —— 那根是還沒結束的盤中值。

```
currentTradingPeriod.regular.start = 2026-12-01 14:30 UTC   (09:30 ET 開盤)
currentTradingPeriod.regular.end   = 2026-12-01 21:00 UTC   (16:00 ET 收盤)
```

三種情境都用假的 Yahoo 回應實測過（盤中 → 丟掉、已收盤 → 保留、
`meta` 缺 `currentTradingPeriod` → 印警告並維持原狀）。
盤中那一例丟掉的正是 7350.36，保留的是真收盤 7344.73。

**這同時廢掉了一條靠人記住的規矩**（原本是「台北 22:30~05:00 不要手動跑這支」）。
那種規矩本來就是遲早要還的債：排程不會記得，Actions 延遲 9~13 小時更不會。

**覆蓋範圍確認過**：workflow 跑的是同一批 9 支腳本
（`fetch_realtime_quotes` → `update_stock` → `build_sector_data` →
`build_financials_history` → `build_index_compare` → `build_institutional_data` →
`build_news` → `build_signals` → `build_leader_history`），
與 `scripts/daily_update.ps1` 完全相同，順序也一樣。

**兩套怎麼共存**：本機是快速路徑（開著機時更早拿到資料），Actions 是保底。
所有腳本都只在資料真的有變動時才提交，所以本機先跑過的話，
Actions 會發現沒變、不提交，不會產生重複的 commit。
本機推送前會先 `fetch` + `pull --rebase -X theirs`，遠端領先也不會被永久拒絕。

> ⚠️ **Actions 的延遲沒有被修好，是被「變得無所謂」。**
> 它仍然落後 cron 9~13 小時且不固定。現在可以接受，是因為腳本只會寫
> 已經收盤的資料 —— 晚跑只代表晚一點拿到，不會因此寫錯。
> 如果日後有人加了「依賴準時」的步驟，這個前提就不成立了。

#### 順帶記下一件事

- **判斷「線上資料對不對」不能看本地工作目錄。**
  我在 12-01 早上看本地 `index_compare.json` 是盤中價，就下結論說線上錯了一早上，
  實際上只是我沒 `git fetch` —— 線上在台北 06:29 就已經被 Actions 修正。
  要看 `git show origin/main:data/xxx.json`，或直接 curl 線上的 JSON。

### 4) 籌碼面資料管線與圖表設計準則

- **資料來源**（FinMind，皆免 token、開放 CORS）：
  - `TaiwanStockInstitutionalInvestorsBuySell`：三大法人每日買賣張數
  - `TaiwanStockShareholding`：外資持股比例（`ForeignInvestmentSharesRatio`）
- **法人分類對應**（FinMind `name` 欄位 → 台股慣用三大法人）：
  - 外資 = `Foreign_Investor` + `Foreign_Dealer_Self`
  - 投信 = `Investment_Trust`
  - 自營商 = `Dealer_self` + `Dealer_Hedging`
  - 單位一律 **(buy − sell) ÷ 1000 = 張**，正數買超、負數賣超。
- **API 額度注意**：FinMind 免費額度有限，連續呼叫會回 `HTTP 402 Payment Required`（實為限流）。
  **注意**：被限流時的錯誤回應 **不帶 `Access-Control-Allow-Origin` 標頭**，因此瀏覽器 Console 會顯示成
  「blocked by CORS policy」而非 402 —— 這是限流的表徵，不是程式缺陷，頁面會自動回退本地快取照常顯示。
  `build_institutional_data.py` 已內建退避重試（最多 3 次，間隔遞增）與每次呼叫 1.2 秒間隔，
  前端則只在開啟彈窗時補抓「近 12 天」補尾，失敗一律 **靜默回退本地快取**，不影響其他區塊。
- **圖表設計準則（新增圖表時務必遵守）**：
  1. **絕不使用雙數值軸**。買賣超（張）與持股比例（%）各自獨立成圖——兩個尺度疊在同一張圖會製造出資料中不存在的假相關。
  2. **類別色固定順序、永不循環**：外資 `#2a78d6`（藍）、投信 `#eb6834`（橘）、自營商 `#1baf7a`（碧綠）。此三色已通過色盲安全性驗證。
  3. **顏色只承載「身分」**；多空方向由零軸上下位置與 ▲▼ 文字承載，絕不以顏色單獨表意。
  4. 髮絲實線格線（`#f1f5f9`，零軸 `#94a3b8` 略深），不使用虛線；堆疊段之間以表面色（白）描邊製造留白。
  5. 每張圖都有圖例或標題指名，並提供可切換的 **數據表格視圖**（不靠顏色與游標即可讀取每個數值）。
  6. 摘要數字卡使用 **比例數字**（`--font-main`），表格才用等寬數字（`tabular-nums`）。
  7. 區間濾鏡列統一置於所有圖表 **上方**，一次切換連動數字卡、兩張圖與表格。

### 5) K 線圖實作與 Chart.js 三個必踩的坑

- **K 棒不需要任何額外函式庫**：以 Chart.js 原生 **浮動長條** 繪製即可 ——
  影線 = `[最低, 最高]`、實體 = `[開盤, 收盤]`，兩個 dataset 皆設 `grouped: false` 使其疊在同一根 x 上。
  台股慣例：紅 K = 收盤 ≥ 開盤、綠 K = 收盤 < 開盤。
- **坑 1：bar 型態的 Y 軸預設含 0**。價格軸若不明確指定 `min` / `max`，
  Chart.js 會把 0 納入軸範圍，K 棒會被壓縮在圖表上方一小塊、完全看不出型態。
  解法：依資料的最高／最低價加約 6% 留白後，再依價位高低取整到合適級距
  （>500 用 50、>100 用 10、>20 用 5、>5 用 1、其餘 0.5），讓刻度是整齊數字。
- **坑 2：在 `display:none` 的容器中建立圖表，寬度為 0**。
  `openStockModal()` 必須 **先** 把彈窗設為 `display:flex`，**再** 呼叫繪圖函式，
  否則 K 棒會縮在畫布左上角一小塊。（樹狀圖的文字寬度測算同理需要元素可見。）
- **坑 3：靠 canvas 的 `height` 屬性維持長寬比，在手機寬度下會把面板壓扁**。
  成交量面板在 375px 寬時只剩約 40px，扣掉軸標籤後柱子幾乎消失。
  解法：容器固定高度 + `maintainAspectRatio: false`，並以 media query 調整
  （桌機 300/118、手機 230/100；彈窗為 260/96 與 220/92）。
- **十字線處理**：開盤 = 收盤時浮動長條高度為 0 會消失，需給予極小 epsilon 高度保留一條橫線。
- **對齊**：價格面板與成交量面板以 `afterFit` 固定相同的 Y 軸寬度，日期軸才會逐日對齊；
  日期刻度只在下方成交量面板顯示，價格面板設 `ticks.display: false`。

### 6) 資料腳本的破壞性寫入防護（重要）

- **痛點**：`build_sector_data.py` 原本是把內嵌的 `STOCKS_CONFIG` 整份 `json.dump` 覆寫 `sector_stocks.json`，
  但 `treeChain`（16 檔個股專屬樹狀產業鏈圖資料）是由 `enrich_tree_chains.py` **事後注入 json** 的，
  不存在於 `STOCKS_CONFIG` 裡。因此每跑一次更新報價，就會**無聲洗掉全部 16 檔的樹狀圖**。
- **解法規範**（已於 2026-11-26 修正）：
  1. 寫入前先讀回既有 `sector_stocks.json`，把設定檔沒有的欄位（`treeChain` 等）合併回來。
  2. 寫入前自我檢查，若任一檔缺少 `treeChain` 則**中止寫入**並提示先跑 `enrich_tree_chains.py`。
  3. 抓取失敗時沿用既有報價，絕不寫入空值。
- **接手守則**：任何「整份重寫 data/*.json」的腳本，都必須先合併既有欄位再寫入。

### 6-1) 頁面底色與對比（2026-11-30 加深）

七頁共用同一組底色變數，**改動必須七個檔案一起改**：

| 變數 | 舊值 | 新值 |
|---|---|---|
| `--bg-gradient` | `#eaf3fb → #dbeefe → #eff6ff` | `#d5e6f6 → #c2daf2 → #e1eefb` |
| `--bg-gradient`（quanta 色調略不同） | `#eaf3fb → #d8ecf8 → #eef6fd` | `#d5e6f6 → #bfd8ef → #e0edf9` |
| `--bg-main` | `#f0f6fc` | `#dceaf8` |
| `--text-muted` | `#5e768d` | `#47596c` |

**為什麼 `--text-muted` 必須跟著一起改**：
實測七頁後確認，真正踩在頁面背景上的文字<strong>只有 `--text-muted` 這一種</strong>
（其餘都在白卡或深色漸層面板裡）。而它在<strong>加深前</strong>的對比就只有
**3.97:1**，本來就低於 WCAG AA 的 4.5 —— 只加深背景會讓既有問題更嚴重。
一起加深之後變成 **5.01:1**，反而比原本好。
`#47596c` 在白卡上是 7.21:1（原本 4.72），比原本更清楚，而且仍比
`--text-body #2d4156` 淺，階層沒有跑掉。

**驗證方法（量過才算數）**：用 before/after 兩次掃描比對「低對比元素」的集合，
加深後從 **76 項降到 57 項**，沒有任何一項變差。
剩下的 57 項全部是白卡內的既有配色（下跌綠 `#16a34a` 3.3:1、
`#0284c7` 4.1:1、琥珀 `#f59e0b` 2.1:1），與底色無關，**這次沒有動它們** ——
那會牽動全站的紅漲綠跌語意，要改應該另外當一件事做。

> ⚠️ 量對比時有兩個容易寫錯的地方，都實際踩過：
> 1. **背景要從元素自己開始往上合成**，不是從 parent 開始。
>    從 parent 開始會把「自己帶深色底、白字」的按鈕（`.btn-primary`、`th`、
>    `.chips-range-btn.active`）誤判成對比 1.01。
> 2. **iframe 量測要加 cache busting**，否則讀到的是改動前的舊檔，
>    會得到「改了卻沒變」的錯誤結論。

### 7) Git 與 GitHub Pages 發布工作流
- 遠端遠址：`https://github.com/itachi923/quanta-ai-supply-chain.git`
- 只要推送至 `main` 分支，GitHub Actions 會在約 30~60 秒內自動建置並部署至 GitHub Pages。

---

## 5. 歷史需求與疊代歷程清單 (User Requests History)

1. **最初需求**：做一個以廣達為核心的網站，呈現廣達產業上下游供應鏈。
2. **形式調整**：要求改為「樹狀支鏈圖」，點擊任一廠商可清晰查看整個產業鏈上下游。
3. **體驗優化**：
   - 解決滑鼠懸停節點時畫面劇烈抖動的問題（改為純 CSS transition 靜態高亮）。
   - 修正「高階PCB與材料」文字超出外框的問題（導入字體動態適配縮放）。
   - 在中游將與廣達同性質的代工同業（鴻海、緯創、緯穎、英業達、技嘉）一併完整列出。
4. **廣達深度旗艦化**：加入廣達公司簡介、創辦人、核心產品結構（AI機櫃佔55%）、股價、歷史量價線圖、最新財報獲利三率三升分析。
5. **數據真實與每日更新**：串接台灣證券資料庫真實數據（收錄 700+ 個交易日完整日線），支援每日自動更新最新收盤價與均線。
6. **升級為類股中樞門戶**：將網站擴大為「電腦及週邊設備類股」，首頁展示 16 檔核心個股列表、簡介、即時股價、專屬上下游與財報，並在頂部設置一鍵直達廣達旗艦專頁的按鈕。
7. **全個股產業鏈一致化**：要求 16 檔股票點進去的彈窗，上下游產業鏈圖必須做得跟廣達一樣精緻（皆為雙向樹狀拓撲圖）。
8. **文字超出外框全面修正**：對全部 16 檔個股彈窗產業鏈圖進行節點寬度與字體自適應調整，徹底解決溢出問題。
9. **深度族群導航與比較矩陣**：
   - 最上方加入類股詳細介紹與全球戰略地位四大數據。
   - 將 16 檔股票細分為 5 大子族群分門別類展示。
   - 新增族群領軍龍頭（Bellwether）焦點卡片（標記廣達、川湖、奇鋐、研華、華碩為何是龍頭）。
   - 新增互動式財務指標綜合比較大表（支援排序、篩選、毛利高低顏色高亮）。
18. **投資策略與訊號頁**（2026-11-27）：
    - 使用者要「告訴投資人買哪幾檔、何時進出、未來走勢預測、當日急訊，並能即時提問」。
    - 做成**規則透明的訊號系統**而非老師報明牌，並附不可折疊的免責聲明（見 7-0）。
    - 問答機器人選用本地規則引擎：靜態站放 API 金鑰等同公開（使用者在三個方案中選定）。

19. **規則歷史回測**（2026-11-29）：
    - 抽出 `signal_rules.py` 共用模組，確保回測驗證的是線上同一套規則。
    - 結果：優勢是真的但很薄（獲利因子 1.22），且擴張期遠優於收縮期。
    - 回測推翻了頁面原本的 R:R 警語，已據此修改文案（見 7-6）。

20. **投資方案規劃器**（2026-11-29）：
    - 使用者要「依投資型態與資金量身訂製方案」。做成計算機與教材，不是投顧。
    - 三道硬性閘門：非閒置資金／借貸資金／金額過小（見 8-1）。

21. **5 檔龍頭個股專頁**（2026-11-29）：
    - 做成單一樣板 `stock.html?id=`，不複製 5 份 HTML（見 9-1）。
    - 廣達專頁同時補上「低毛利為何仍是龍頭」分析。

22. **代表產品 3D 模型**（2026-11-29）：
    - 使用者指定安裝 `arjun988/blender-skills`。已安裝（95 個純 Markdown 指令包），
      但它需要本機 Blender + 第三方 MCP 外掛才能執行，本機沒有。
    - 改用 Three.js 程式生成，零二進位資產、可互動（見第 10 章）。

23. **導覽精簡**（2026-11-29）：
    - 分三次移除重複入口：頁首與橫幅的廣達按鈕、彩蛋提示框、頁尾連結、
      2382 浮水印、返回鍵，最後移除廣達分頁本身。
    - 期間修了兩次「文字被切到」：比對矩陣的操作欄、個股專頁 ticker 的區間數值。
      **第一次用 sticky 修，卻遮住了鄰欄 ROE —— 用一個 bug 換另一個 bug，已改正。**

24. **5 檔專頁補齊至廣達等級 + 全站改用真實財報**（2026-11-29，最新）：
    - 使用者反映 5 檔介紹不如廣達詳盡，要求補上沿革、創辦人、營收分配、財報線圖、
      產業特點、龍頭之道。
    - 準備畫財報圖時**發現站上的獲利三率是人工填的估計值**，與實際財報明顯落差。
      使用者選擇全面改用真實財報，連帶修正首頁矩陣、廣達分析章節與多處文案（見第 11 章）。

17. **報價改為每日收盤制 + 本機排程接手**：
    - 使用者考量「不需要即時、只要每天更新到收盤價」且電腦無法整天開著，
      決定移除盤中 */5 排程與整套 data-live 分支機制。
    - 過程中發現前端無條件優先讀 data-live，一旦它停更就會蓋掉主分支較新的資料
      （實測三頁都顯示前一天報價卻無任何錯誤），已改為單一同源來源。
    - 查出 GitHub Actions 排程在本 repo 從未觸發過，逐項排除後研判為 GitHub 端問題，
      改以 Windows 工作排程器（StartWhenAvailable 補跑模式）負責每日更新。
    - 全站文案改為誠實標示「收盤價 YYYY-MM-DD 13:30:00」，不再出現「即時」。

16. **新聞與市場情報頁**：
    - 新增 `news.html`，彙整 16 檔的盤面速覽、三大法人買賣超與相關新聞。
    - 三頁（中樞／情報／廣達）頁首加入共用切換列。
    - 新聞來源 FinMind `TaiwanStockNews`，含跨個股與跨媒體兩層去重。
    - 每日排程擴充為同時更新指數、法人與新聞。

15. **類股指數 vs 大盤強弱對照**：
    - 接上證交所 MI_INDEX，單次請求同時取得大盤與類股指數，已累積 217 個交易日。
    - 首頁新增「深度導航 2」區塊：指數化走勢對照 + 相對強度 RS 圖 + 自動解讀。
    - 加入每日排程，平日收盤後自動補當天資料。

14. **除權息還原**：
    - 接上 FinMind `TaiwanStockDividend`，以實際配息配股金額計算精確還原因子。
    - 過程中發現緯穎那筆並非股票分割，而是股票股利 19.8279 元的除權，
      精確係數 2.98279（原啟發式猜的 3.0 有 0.57% 誤差）。
    - 另修正前端 bug：即時同步會用原始日線覆寫已還原的 history，
      需在前端重新套用因子。

13. **盤中即時報價與還原股價**：
    - 使用者回報股價與自行查詢不符 —— 查證後確認 FinMind 只有日線收盤，
      網站一直顯示前一交易日收盤價，「即時」是錯誤標示。
    - 改以證交所 MIS 為真實來源，透過 GitHub Actions + `data-live` 分支繞開 CORS。
    - 廣達專頁頂部 Ticker 與首頁 16 檔卡片／比較矩陣全部改為盤中報價。
    - 導入 `adjust_splits.py` 還原股價，修正緯穎 1:3 分割造成的假斷崖。

12. **K 線圖切換**：
    - `quanta.html` 章節 2 與 `index.html` 個股彈窗皆支援「收盤線圖 ⇄ K 線圖」切換。
    - 以 Chart.js 原生浮動長條繪製 K 棒，不引入任何新函式庫。
    - 量價圖由原本的雙軸改為「價格面板 + 成交量面板」上下分離，避免雙軸造成的假相關。

11. **籌碼面三大法人分析**：
    - 建立 `build_institutional_data.py` 抓取 16 檔個股近 80 個交易日的三大法人買賣超與外資持股比例。
    - `index.html` 每檔個股彈窗新增籌碼面區塊；`quanta.html` 新增章節 6 籌碼面專章（含自動數據解讀）。
    - 導入圖表設計準則：拆成兩張單軸圖（絕不雙軸）、類別色固定順序、附數據表格視圖。

10. **數字跑版與全即時連線**：
    - 徹底修正截圖中 `NT$` 與價格斷成兩行的跑版 bug。
    - 實現每一檔股票點進去線圖與股價均為最新，並配置即時自動更新與 60 秒定時輪詢功能。

### 2026-12-01 ~ 12-02 這兩天（依時間順序）

12. **排程可靠性整頓**（12-01）：
    - 三支包裝腳本推送前先 `git fetch` + `pull --rebase -X theirs`，卡住的狀態能自己復原（3-8）。
    - 步驟失敗要傳給工作排程器，`LastTaskResult` 不再永遠是 0（3-7）。
    - `fetch_realtime_quotes.py`：連不上 MIS 時以結束碼 2 收尾；但「連得上卻沒報價」
      （非交易日）仍回 0，才不會每個週末都誤報。
    - `build_index_compare.py`：交易日曆落後（拿 `realtime.json` 的 `marketDate` 比對）
      或整批抓不到時以結束碼 2 收尾，不再「安靜地不做事」。
13. **主排程時間實測後往後挪**（12-01）：寫了 `probe_source_timing.py`，
    從 13:51 起每 5 分鐘輪詢五個資料源，量各自當天幾點才真的出得來。
    **結論與原本的猜測相反** —— 本來以為資料都很早出來、可以把主排程往前挪，
    量完才發現原本的 17:15 只剩 14 分鐘餘裕，所以改成 **17:30**。

    | 資料源 | 當天首次出現 | 備註 |
    |---|---|---|
    | 證交所 MIS 收盤價 | 13:56 | 13:51 那輪遇到 DNS 失敗，實際可能更早，這是上限 |
    | FinMind 日線 | 15:22 | |
    | FinMind 三大法人 | 16:26 | |
    | **證交所 MI_INDEX 類股指數** | **17:01** | **最晚的一個**；16:11~16:56 之間被拒 28 次（307 轉址、連線被強制關閉） |
    | FinMind 外資持股 | 當天沒出 | 本來就晚一個交易日 |

    > 這張表是排程時間的唯一依據，所以抄進文件裡。
    > 原始紀錄在 `logs/source_timing_2026-12-01.log`，但 `logs/` 已 gitignore，
    > 換機器就沒了。**要重量一次就手動跑 `python scripts/probe_source_timing.py`**
    > （它會輪詢到找齊或 18:00 收工）。
    >
    > ⚠️ 那次量測的 JSON 其實沒產生出來：17:39 之後機器進入睡眠，任務被中止
    > （`LastTaskResult = 3221225786` = `STATUS_CONTROL_C_EXIT`），撐不到 18:00 的收工點，
    > 所以數字只存在 `.log` 裡 —— 也就是上面這張表的來源。
14. **美股盤中價從根本修掉，Actions 排程重新啟用**（12-01）：
    `fetch_us()` 改讀 Yahoo 的 `meta.currentTradingPeriod.regular`，
    這一盤還沒收就丟掉那根 K 棒。幾點跑都安全，於是 Actions 的延遲變得無所謂，
    schedule 重新啟用當保底（起因：使用者指出「我的電腦不會一直開機」）。
15. **把最後幾處寫死的財務數字改成即時計算**（12-01）：
    首頁矩陣下方的洞察段落、廣達頁頂部四張指標卡、產業鏈面板的毛利率，
    全部改成從同一份資料算，消除同頁數字打架（11-1 的遺留）。
16. **產業鏈圖等角立體化 ＋ 類股 3D 六角浮島總覽**（12-02）：見第 15 章。
17. **新聞頁「年報行情比較」**（12-02）：見 15-3。
    使用者先要「公布年報當週」，看完結果後再要求擴成「前後各兩週，五段切開看」。
18. **課堂報告講稿**（12-01 ~ 12-02，**不在 repo 裡**）：
    產生在桌面的 `0923/電腦及週邊設備類股網站_課堂報告講稿.docx`，
    由暫存區的 `make_script_docx.py` 以 python-docx 生成（暫存目錄會被清掉）。
    內容含「為什麼選這個類股」五個理由、逐頁操作、學術文獻完整說明、報告前檢查清單。
    **改動網站之後要記得回頭更新它**，否則講稿會描述一個已經不存在的版本。

---

## 6. 後續可考慮之擴充建議 (Roadmap Ideas)

若使用者後續提出新需求，接手助手可參考以下方向：
1. ~~**籌碼面分析**：外資、投信三大法人買賣超數據與持股比例圖表。~~ ✅ **已於 2026-11-26 完成**
2. ~~**K 線型態切換**：在 Chart.js 或引進 Lightweight Charts 支援「蠟燭 K 線圖 + 成交量」。~~ ✅ **已於 2026-11-26 完成**（以 Chart.js 原生浮動長條實作，未引入新函式庫）
3. ~~**還原股價（除權息／股票分割調整）**~~ ✅ **已於 2026-11-26 完成**（`scripts/adjust_prices.py`）
   - 除權息與股票分割皆已處理，因子取自 FinMind `TaiwanStockDividend` 實際配息配股金額。
   - 尚未處理 **現金增資認股**（`CashIncreaseSubscriptionRate` / `CashIncreaseSubscriptionpRrice`
     兩個欄位目前未使用）。這類事件較罕見，但嚴格來說也會造成價格缺口。
4. **匯出功能**：將個股產業鏈拓撲圖匯出為 PNG / SVG 圖片供報告使用。**（仍未動）**
5. ~~**類股指數大盤對照**~~ ✅ **已於 2026-11-26 完成**（`scripts/build_index_compare.py`）
   - 資料來自證交所 MI_INDEX 的「電腦及週邊設備類指數」。
   - 可再延伸：與其他科技類股指數（半導體、電子零組件）做多族群輪動比較。
6. ~~**投資策略與訊號頁 + 問答機器人**~~ ✅ **已於 2026-11-27 完成**（第 7 章）
7. ~~**訊號規則的歷史回測**~~ ✅ **已於 2026-11-29 完成**（見 7-6）
   原始構想保留於下，實際做法與結論見第 7-6 節：
   現在這套規則**從未驗證過勝率**，頁面上也誠實標明了這點。
   可用既有的 60 根日線（或改抓更長區間）跑一個簡單的事件回測：
   在訊號成立日進場、依停損停利出場，統計勝率、平均損益、最大回撤、
   以及「預估持有天數」是否接近實際天數。有了這組數字，
   頁面才能從「規則運算結果」升級成「有統計依據的規則」。
   注意：60 根日線的樣本量只夠做方向性參考，不足以得出統計顯著的結論。
8. **補齊 company_profiles.json 的留白處**：華碩四位創辦人姓名、
   奇鋐與致伸的創辦人身分。目前查不到可靠公開來源所以刻意留白，
   若取得年報或公開說明書即可補上（見 12-1）。
9. **把 3D 模型換成 Blender 匯出的 .glb**：`~/.claude/skills` 已安裝 95 個
   blender-skills（純 Markdown 指令包），但需要使用者自行備齊 Blender +
   BlenderMCP 外掛 + MCP 伺服器才能用。目前的 Three.js 程式生成版本
   互動性其實更好，換不換取決於是否需要更精細的外觀（見第 10 章）。
10. **問答機器人升級為真 LLM**（需要後端，見 7-3）：
   架一個 Cloudflare Worker 當代理把金鑰留在伺服器端，前端改打 Worker。
   `strategy.html` 的 `answer()` 已是獨立函式，要換成 async 呼叫不會動到其他部分。
   代價是每次問答都有 API 費用，且公開頁面有被濫用刷量的風險，
   建議同時加上 Worker 端的速率限制。

---

## 7. 投資策略與訊號頁 (`strategy.html`)

> 2026-11-27 新增。這是全站**唯一一個會影響使用者真實買賣決策**的頁面，
> 所以它的錯誤成本和其他頁完全不同級別。改動前請先讀完本章。

### 7-0) 這一頁的定位（最重要，不要改掉）

使用者原始需求是「告訴投資人該買哪幾檔、何時進場、何時賣出、未來走勢預測」。
這份需求被**刻意實作成「規則透明的訊號系統」而不是「老師報明牌」**，原因有三個：

1. 本專案沒有任何能力做出可靠的個人化投資建議 —— 沒有使用者的資產狀況、
   風險承受度、既有部位，也沒有做過歷史回測，不知道這套規則的勝率。
2. 斷言式的建議（「建議買進」「目標價 X 元」）一旦錯誤，使用者的損失是真金白銀。
   規則式呈現（「這 7 條規則成立、這 5 條不成立，所以分數是 62.8」）則讓使用者
   能自己判斷要不要採信，責任歸屬清楚。
3. 規則可以被檢驗與反駁，明牌不行。

**因此以下三件事是這一頁的紅線**：
- 免責聲明必須留在**頁面最上方且不可折疊**（`.disclaimer-top`）。
- 措辭一律是「規則判定」「條件成立」「參考進場區」，
  **不可以**出現「必漲」「保證」「建議買進」「目標價」等斷言。
- 每一個數字旁邊都要能追溯到規則與資料日期。

### 7-1) 資料流

```
data/sector_stocks.json   (16 檔 60 根還原日線)  ─┐
data/institutional.json   (80 日三大法人/外資持股) ─┤
data/index_compare.json   (218 日類股/大盤指數)   ─┼→ scripts/build_signals.py → data/signals.json → strategy.html
data/news.json            (近 10 天新聞)          ─┤      （純運算，不連網）
data/realtime.json        (收盤快照)              ─┘
```

**`build_signals.py` 不打任何 API**，它只是把既有 JSON 換算成訊號。
所以：
- 它**必須排在 daily_update.ps1 的最後一步**。前面任何一份沒更新到，訊號就是舊的。
- 它可以隨時單獨重跑，結果可重現：`python scripts\build_signals.py`
- 它產生的是**全新檔案**，不像 `build_sector_data.py` 有覆寫既有欄位的風險（見 4-6）。

### 7-2) 評分與進出場規則（改動前務必理解）

**總分 = 趨勢面 35% + 動能面 25% + 籌碼面 25% + 相對強度 15%**，
各面向先各自換算成 0~100 再加權。每一條規則的加分與配分都寫在
`signals.json` 的 `stocks[].reasons`，前端直接攤開給使用者看 ——
**新增規則時一定要同步寫進 reasons**，否則分數會變成無法解釋的黑箱。

分級：≥72 強勢偏多／≥60 中性偏多／≥48 中性整理／≥36 中性偏弱／<36 弱勢。

**三種風險屬性（穩健／平衡／積極）只調整門檻與倍數，不改變評分規則本身**，
所以同一檔在三種屬性下分數一致，差別只在入選與否、停損停利的寬度。

進出場的三個設計決定，都是實作過程中修正過的，不要改回去：

| 項目 | 做法 | 為什麼（踩過的坑） |
|---|---|---|
| 進場 | 給**區間**不給單一價位；收盤在 MA20 之下者一律標 `needsConfirm`，文案改為「需先站回月線」 | 台股跳動大，單一價位常掛不到；對跌破月線的股票直接給買點等於建議接刀 |
| 停損 | 進場區下緣減 N 倍 ATR，**上限以「進場中值」為基準截在 -12%** | 原本以「下緣」為基準算上限，高波動股（緯穎 ATR 7.6%）實際 `stopPct` 衝到 **-14.7%**，超出設計值 |
| 第一目標 | 取「60 日高點」與「MA60 季線」中**距進場 1 個 ATR 以上、又還沒超過 ATR 推算值**的最近一個；都沒有才用純 ATR 倍數 | 兩個版本都錯過：①只用 ATR 倍數 → 距離恆等於倍數，`holdDays` **每檔都一樣**，失去資訊；②把「MA20×1.03」也當壓力 → 跌破月線的股票進場區就在月線上，目標只差 2.7%，**R:R 掉到 0.23** |

另外 `rrWarning`（R:R < 1.5）與 `volatile`（ATR% ≥ 5）兩個旗標會在卡片與機器人回答裡
主動標出來。**不要為了讓名單好看而拿掉這些警告**：目前即使是最高分的標的，
R:R 也可能只有 1.1~1.4，使用者有權知道。

### 7-3) 問答機器人：為什麼是本地規則引擎

使用者要求「投資人可以馬上提問、有專門機器人回覆」。評估後選擇**本地規則引擎**：

- 本站是 GitHub Pages **純靜態託管**，任何 LLM API 金鑰寫進前端原始碼就等於公開，
  會被第三方盜刷。要接真 LLM **必須另外架後端代理**（例如 Cloudflare Worker）把金鑰留在伺服器端。
- 本地引擎的實際優點：零成本、零金鑰、斷網可用、
  且**回答一定與頁面上的數字一致**（讀的是同一份 `signals.json`）。
- 代價：只能回答預先設計的題型，超出範圍會引導使用者改問法（`ansFallback`）。

實作在 `strategy.html` 的第三個 `<script>` 區塊：

1. `norm()` 正規化（全形轉半形、去空白、轉小寫）
2. `findStocks()` 解析股號／股名／俗稱（`ALIASES`），支援「它呢」這類代名詞追問（`LAST_STOCK`）
3. 意圖路由 `answer()`，**順序即優先權**，由具體到一般

**路由順序裡有兩個不可以調換的位置**：

- **風險類問題排第一**（保證獲利 / 借錢融資 / all-in 全押）。
  不論問句裡有沒有提到個股，一律先回 `ansRisk()`。
  這是刻意的：這三類問題的正確回應是直說風險，不是順著問題給訊號。
- **日期詞不可單獨觸發事件查詢**。`今天`／`今日` 必須搭配股市相關詞才算數，
  否則「今天天氣如何」會被判成事件查詢（實測踩過）。
  `發生什麼`／`警示`／`要注意` 這類本身夠明確的詞才可以單獨觸發。

要擴充題型 → 在 `answer()` 裡依優先權插入判斷並寫對應的 `ansXxx()`。
要擴充名詞解釋 → 改 `build_signals.py` 的 `GLOSSARY`（資料與頁面同源，不要寫死在 HTML）。

### 7-4) 前端實作注意事項

- **刻意完全不使用 Chart.js**。分數條與廣度條都是純 CSS（`.facet-fill` / `.breadth-fill`）。
  策略卡大量使用 `<details>` 折疊，而本專案踩過
  「在 `display:none` 容器裡建立 Chart.js 圖表寬度為 0」的坑（見 4-5），用 CSS 條完全迴避。
- 所有價格一律 `nt()` 輸出 `NT$&nbsp;...`，遵守 4-1 的不換行通則。
- 總表 `table.rank` 設 `min-width: 880px` 並包在 `.table-wrap`（`overflow-x: auto`）裡，
  手機版由表格自己橫向捲動，**不會造成整頁水平溢出**（已實測 375px 下 `scrollWidth === clientWidth`）。
- 空名單是正常狀態不是錯誤：穩健型在收縮期很可能 0 檔，
  `.empty-note` 會解釋「空手也是一種部位」。**不要為了讓頁面不空而放寬門檻。**

### 7-5) 已知限制（必須誠實告知使用者，頁面上也有寫）

- 樣本只有 16 檔 × 60 根日線，不含基本面估值、產業循環與總體經濟變數。
- **這套規則從未做過歷史回測**，不知道勝率與最大回撤。
- 不產生任何做空訊號（台股個股放空成本與風險都高）。
- 籌碼資料固定比股價晚一個交易日（證交所出表時程），頁面上兩個日期分開標示。
- 新聞只做標題關鍵字分類，未判斷內容真偽或影響程度。

### 7-6) 規則回測（2026-11-29 新增）

> Roadmap 原本列為「最有價值的下一步」，已完成。

#### 架構：回測必須執行線上同一套規則

```
scripts/signal_rules.py      ← 規則核心（純函式，不讀檔不連網）
      ├── build_signals.py      產生當日訊號 → data/signals.json
      └── backtest_signals.py   回放歷史訊號 → data/backtest.json
```

`signal_rules.py` 是 2026-11-29 從 `build_signals.py` 抽出來的，抽完有逐欄位
比對確認 `signals.json` **與重構前完全一致**（只有時間戳不同）。

**改 `signal_rules.py` 會同時改變線上訊號與回測結果。** 改完兩邊都要重跑；
如果規則改了但回測數字沒動，代表有一邊沒真的用到這個模組。

籌碼摘要直接 `from build_institutional_data import build_summary`，
同樣是為了避免回測與線上的計算語意漂移。

#### 資料與執行

```powershell
python scripts\fetch_long_history.py   # 約 2 分鐘，產生 data/history_long.json
python scripts\backtest_signals.py     # 約 2 分鐘，產生 data/backtest.json
```

- `data/history_long.json`（2.4 MB）與 `data/backtest_trades.json`（1.1 MB）
  **都已 gitignore**：前端只讀 28 KB 的 `data/backtest.json`（統計結果 + 最近 12 筆範例）。
- 回測**不在每日排程裡**。它是研究用的產物，只有在規則改動或累積足夠新資料時才需要重跑；
  每天跑要多打 64 次 FinMind，不划算。頁面上有標回測資料的產生時間。

#### 五道防前視偏誤的防線（改回測時務必維持）

| # | 防線 | 不做會怎樣 |
|---|---|---|
| 1 | 指標每根重算 `rows[:t+1]` | 用整段資料算完再回頭切，等於每天都知道未來 |
| 2 | 籌碼只看到 t-1 | 三大法人收盤後才公布，當天盤中不可能知道 |
| 3 | 最早 t+1 成交，且當根最低價要真的觸及掛單價 | 用訊號當根的收盤價進場是最常見的作弊 |
| 4 | 同一根同時觸及停損與停利 → 算停損 | 日線看不出盤中先後，假設有利會系統性高估 |
| 5 | 成交當根只允許停損、不允許停利 | 與第 4 點對稱。**實測影響很大**：補上這條之後平均報酬從 0.51% 掉到 0.35% |

另外成本一定要扣：買 0.1425% + 賣 0.1425% + 證交稅 0.3%，來回約 0.585%。

#### 實作中修掉的三個錯誤（都是無聲的）

1. **最大回撤算成 85~95%**。原本用「逐筆序列複利」：788 筆交易一筆接一筆、
   每次押上全部資金，終值 10 倍、回撤 85%，兩個都是模型假象 —— 實際上這些交易
   在時間上大量重疊。改成**資金固定切 16 份、每日把未平倉部位按市值計價**的
   權益曲線後，回撤變成合理的 10~14%。
2. **`withinPredictedPct` 恆等於 100%**。原本寫 `holdDays <= holdMax`，
   但模擬本來就截在 `holdDaysMax`，那只是在驗證自己的迴圈邊界。
   改成「有碰到目標的交易，是否落在預估的 min~max 區間內」（實測 64.2%）。
3. **JS 相鄰字串字面值沒加 `+`**。Python 會自動串接，**JavaScript 不會** ——
   ASI 會把後續字串切成無效果的獨立敘述，機器人的回答被默默截掉一半，不報錯。
   改 `strategy.html` 的字串時要特別注意這點。

#### 結果（2023-01-03 ~ 2026-11-27，16 檔，942 個交易日，平衡型／分段出場）

| 指標 | 數值 |
|---|---|
| 交易筆數 | 613 |
| 勝率 | 55.6%（95% CI 51.7~59.5%） |
| 每筆平均報酬 | +0.59% |
| 平均獲利 / 平均虧損 | +5.83% / −5.98% |
| 獲利因子 | 1.22 |
| 對照同期買進持有 | −0.23% |
| 超額報酬 | +0.81%（70% 的交易贏過買進持有） |
| 投組最大回撤 | −12.8% |

**三個該記住的結論：**

1. **優勢是真的，但很薄。** 獲利因子 1.22，而且平均獲利與平均虧損幾乎一樣大 ——
   這套規則**靠勝率撐著、不是靠賠賺比**。紀律一鬆（該停損不停損）優勢立刻消失。
   超額報酬 +0.81% 代表它不是靠大盤漲上來的（同期買進持有是 −0.23%）。
2. **類股階段過濾確實有效**，這是整份回測最有行動價值的一條：
   擴張期每筆平均 +0.87%（391 筆）／整理期 +0.10%（181 筆）／收縮期 +0.06%（41 筆）。
   頁面最上方的階段判定不是裝飾。
3. **「風險報酬比高比較好」在這套規則下是錯的。** 只挑規劃 R:R ≥ 1.5 的訊號，
   表現反而更差（積極型 82 筆、勝率 35.4%、平均 −1.85%）。
   原因：高 R:R 來自「上方沒有近期壓力」，目標只好用 ATR 往外推，價格要跑更遠才會到。
   **因此 2026-11-29 已修改頁面與機器人的 `rrWarning` 文案** ——
   從「賠賺比例不佳、不容易長期獲利」改成「宜縮小部位，但這不是跳過這檔的理由」。
   不要改回去。

另外，分段出場（頁面寫給使用者的紀律：第一目標出一半 + MA20 移動停利）
確實優於單純停利（平均 +0.59% vs +0.35%），所以頁面的建議與回測是一致的。

#### 回測做完後必須同步修掉的說法

回測完成前，頁面、機器人、`methodology.limits`、README 都寫著「未經歷史回測驗證」。
這些在 2026-11-29 已全部改掉。**日後若再新增類似的自我描述，要確認它還是真的。**

#### 已知限制（頁面上的 limitations 欄位也有寫）

- 單一市場、單一類股、16 檔、約 3.9 年，且這段期間以 AI 伺服器題材為主軸。
- 類股相對強度用「16 檔等權代理指數」（`index_compare.json` 只有 218 日，蓋不住回測區間）。
  代理指數與真實類股指數在重疊的 218 日，20 日報酬相關係數 **96.44%**，寫在 `proxyCheck`。
- 樣本內回測：參數是先寫死的、不是從這段資料最佳化而來，但也沒有獨立的樣本外期間。
- 回測取「所有通過門檻的訊號」，不套用線上 `maxPicks` 的 Top-N 排名 ——
  測的是規則品質，不是投組建構。
- 未計滑價、漲跌停鎖死、流動性不足。

---

## 8. 投資方案規劃器 (`plan.html`)

> 2026-11-29 新增。第五頁。**全站風險最高的一頁** —— 它會吃使用者的個人條件
> （資金、風險偏好）並輸出具體的張數與金額，比 strategy.html 更容易被誤認成
> 個人化投資建議。動這一頁之前請務必讀完 8-1。

### 8-1) 定位：這是一台計算機，不是投資顧問

使用者的需求是「依投資型態與資金，量身訂製一個投資方案」。
這份需求被實作成**可操作的計算器與教材**，而不是顧問，差別在三件事：

1. **每個數字都附算式。** 每檔部位下方都有 `calc-trace` 黑底區塊，
   把「單筆風險金額 → 停損距離 → 風險反推部位 → 集中度上限 → 實際股數」
   整串列出來。沒有算式的數字就是黑箱，**不要新增**。
2. **不替使用者決定投入金額。** 頁面只問「你打算投入多少」，
   絕不依年齡、收入去推薦一個金額 —— 我們沒有那些資料，那也是持照專業人士的工作。
   置頂聲明與結尾都明說：工具不知道這筆錢佔使用者總資產的 1% 還是 90%。
3. **措辭一律是「依你設定的條件，這套規則算出來的方案是…」**，
   不可以改成「建議買進」「應該配置」。

#### 三道硬性閘門（不可拿掉）

| 閘門 | 觸發 | 行為 |
|---|---|---|
| 非閒置資金 | 使用者沒勾「這是閒置資金」 | **拒絕產生方案**，說明風險預算法的前提是「有能力等」 |
| 借貸資金 | 使用者沒勾「這筆錢不是借來的」 | **拒絕產生方案**，說明融資維持率會讓人在最低點被迫出場 |
| 金額過小 | < 30,000 元 | 產生方案但強制顯示紅色警告：最低手續費 20 元會吃掉回測全部的優勢 |

（< 150,000 元則顯示橘色警告：這個類股高價股多，分散會很吃力。）

### 8-2) 核心方法：風險預算法

```
單筆風險金額 = 總投入資金 × 單筆風險%
停損距離%   = (進場中值 − 停損價) ÷ 進場中值
風險反推部位 = 單筆風險金額 ÷ 停損距離%
集中度上限   = 可動用資金 ÷ 檔數
實際部位     = min(風險反推, 集中度上限)，再無條件捨去到整股
```

重點在於它讓**每一筆的「賠法」一致**，而不是讓每一筆的「買法」一致 ——
波動大的股票自動買得少。這也是整頁的教學主軸（教學段第 2 課）。

**可動用資金會依類股階段打折**，比例取自回測各階段的每筆平均報酬：

| 階段 | 曝險上限 | 依據（回測每筆平均報酬） |
|---|---|---|
| 擴張期 | 100% | +0.87% |
| 整理期 | 60% | +0.10% |
| 收縮期 | 30% | +0.06% |
| 未知 | 50% | — |

這組數字寫在 `PHASE_EXPOSURE`。**改動時要同步更新頁面上引用的回測數字**，
否則頁面會拿一組數字去證成另一組比例。

### 8-3) 台股的真實限制（這些很容易漏掉）

- **一張 = 1000 股**，但這個類股高價股多：緯穎每股逾 1,600 元、奇鋐逾 2,800 元，
  **一張就要 167 萬 / 280 萬**。一般散戶在這個類股幾乎只能買零股，
  所以 `shareText()` 會把股數拆成「X 張 + Y 股」或「N 股（零股）」。
- **手續費 0.1425%，但有最低 20 元門檻**（`FEE_MIN`）。小額交易的實際成本率會暴增，
  這正是 < 30,000 元要擋下來的原因。
- **賣出另加證交稅 0.3%**。情境試算的獲利一律扣掉賣出成本，否則會高估。
- 股數算出來是 0 時要明確顯示「買不起」並排除，不要靜靜跳過。

### 8-4) 實作中修掉的問題

- **KPI 標示寫出一條不成立的等式**：原本顯示「3.54% = 3 筆 × 1.5%」，
  但 3 × 1.5 = 4.5%。實際值較低是因為部位被集中度上限壓住。
  已改成「總資金的 3.54%（風險預算上限 3 筆 × 1.5% = 4.50%）」。
  **在這種頁面上，一條錯的算式比一個錯的數字更糟** —— 它會讓使用者以為自己算錯。

### 8-4-1) 三種投資型態的新手說明（2026-11-30 新增）

使用者反映新手看不懂穩健／平衡／積極要怎麼選。原本每個選項底下只有
signals.json 的一行 `desc`（例如「只取高分且不追高，停損寬、目標近」）——
對已經懂的人是摘要，對新手是天書。

補在 `#profile-guide`，由 `profileGuideHtml()` 產生，**全部即時讀 JSON，不寫死數字**：

1. **先破除最常見的誤解**：三種型態<strong>不是風險由低到高</strong>。
   決定「會賠多少錢」的是「單筆最多能賠多少」那個滑桿；
   型態決定的是<strong>選什麼股、什麼時候出場</strong>。
   這句話很重要，不要刪 —— 不講的話新手會把型態當成風險旋鈕。
2. **三個能對應到實際參數的自我判斷問題**（不是性格測驗）：
   受不受得了沒標的（`minScore`／`maxPicks`）、追不追高（`maxBias`）、
   會不會被洗出場（`stopAtr`）。
3. **參數對照表**：讀 `SIG.profiles` 的 minScore / maxPicks / maxBias /
   stopAtr / t1Atr / t2Atr，加上今天各型態符合的檔數。
4. **回測對照**（摺疊在 `<details>` 裡）：讀 `BT.results.staged` 列出三種型態的
   勝率、每筆平均報酬、獲利因子，並**自動**算出誰最好誰最差。

> ⚠️ **第 4 點的結論反直覺，但不能因為反直覺就不寫**：
> 回測裡每筆平均報酬最高的是**穩健型**（+0.68%），最低的是**積極型**（+0.50%）。
> 「積極」不等於「賺比較多」—— 門檻放寬會有更多標的可選，但平均品質下降。
> 頁面上同時註明三者獲利因子都接近 1、差距很薄，不要當成「選這個就會賺」。

**實作細節**：切換型態時只用 `syncGuideHighlight()` 改 `data-pk` 的高亮，
**不重畫整塊** —— 重畫會把使用者展開的回測區塊收回去。

### 8-4-2) 又踩到同一個 RWD 根因（第六次）

加完對照表後，375px 下整頁溢出 **286px**。根因還是那一條：
**CSS Grid 的 `1fr` 不會縮到小於內容的 min-content**。
`.form-grid` 用 `1fr 1fr`，新表格把欄位撐到 626px，整頁跟著爆。

三處一起修才會好：
- `.form-grid` → `minmax(0, 1fr) minmax(0, 1fr)`
- `.field` → 補 `min-width: 0`（grid 子項預設 `min-width: auto`）
- `.pg-q` → `repeat(auto-fit, minmax(min(230px, 100%), 1fr))`
  （`min(230px, 100%)` 讓容器比 230px 窄時也能縮，否則 auto-fit 會硬撐出兩欄）

**`minmax(min(Npx, 100%), 1fr)` 這個寫法以後直接用**，比單純 `minmax(0,1fr)`
更適合「想要自動分欄、但容器可能很窄」的情況。

### 8-6) 第二套方案：學術文獻提出的配置方法（2026-11-30 新增）

使用者要求在同一頁再加一區，用頂級期刊論文提出的投資方法做方案規劃。
**既有那一套完整保留**，兩套刻意並存，因為它們回答不同問題：

| | 既有（本站自訂） | 新增（學術文獻） |
|---|---|---|
| 選股 | 規則訊號評分 | 不選股，或用論文的排序規則 |
| 部位 | 風險預算法（停損距離反推） | 論文的權重公式 |
| 進場時機 | 會判斷、分數不夠叫你別買 | **完全不判斷** |
| 停損 | 每筆都有 | **沒有** |

**只實作「用本站現有資料真的做得出來」的方法**，不掛論文名字充場面：

| 方法 | 論文 | 本站實作 |
|---|---|---|
| 1/N 等權 | DeMiguel, Garlappi &amp; Uppal (2009, RFS) | 16 檔各 1/16 |
| 反波動度加權 | Maillard, Roncalli &amp; Teiletche (2010, JPM) | w ∝ 1/σ，σ 取 60 日報酬標準差年化 |
| 橫斷面動能 | Jegadeesh &amp; Titman (1993, JF) | 55 日報酬（跳過最近 5 日）排序取前 N 等權 |
| 波動度目標（可選） | Moreira &amp; Muir (2017, JF) | 曝險 = 目標波動 ÷ 組合近 20 日已實現波動 |

**每個方法都必須寫出「論文怎麼做／本站怎麼做／差在哪」**（`ACA_METHODS[*].paper`）。
`diff` 欄位不可以省略 —— 那是這一區能不能算誠實的關鍵。目前寫明的重要差異：

- 反波動度加權**不是完整的 ERC**，是論文在「相關係數都相同」假設下的封閉解。
  完整 ERC 要估共變異數矩陣，60 筆觀測估 16×16 誤差太大，刻意不做。
- 動能**只做多、形成期只有約 2.6 個月、投資範圍只有同一類股 16 檔**，
  三項都和論文不同；論文是多空、3~12 個月、跨市場橫斷面。
- 波動度目標**上限鎖 100%、只減不加**，論文允許曝險大於 1（等於槓桿），
  但這一頁的閘門之一就是不用借來的錢。
  > 使用者看不懂「目標 15%／20%／30%」是什麼（2026-11-30 補）。
  > 它是**年化波動度**的目標，不是報酬目標，也不是「最多賠多少」——
  > 新手很容易誤會成報酬。說明已改寫：點出年化波動 20% 大約代表
  > 一年報酬有三分之二機率落在 +20%~−20%，並寫出
  > `曝險 = 目標波動 ÷ 實際波動` 這條算式。
  > 另外加了 `syncVtPreview()` 的即時試算，用當下資料把三個目標換算成具體的投入比例
  > （切換方法或改檔數都會重算），**否則那三個數字對使用者沒有感覺**。
  > 目前類股波動 60~70%，三個目標都會大幅減碼，試算區會直接點出這件事。
- 三個方法原本都設計成**定期再平衡**，本站只給此刻的一次配置，沒有實作再平衡。

**三道閘門共用**（`checkGates`），沒有另開後門 —— 這一區一樣要勾閒置資金與非借貸。

**輸入欄位是同一份狀態的兩個介面（2026-11-30 補）**：
使用者反映只想用學術方法的人還要捲回頁面上方填金額、勾選，很不友善。
所以學術區自己也有金額欄位與兩道勾選，但**不是兩份獨立設定** ——
`linkPair()` 讓上下兩組雙向同步，填哪一邊都可以，改一邊另一邊立刻跟著變。

- 真正的狀態來源仍是上面那組，`readInput()` 與 `checkGates()` 完全不必改。
- 下面改動時會呼叫 `syncHints()`，讓上方的「單筆最多賠多少」提示跟著重算。
- **刻意不做成兩份獨立預算**：那會出現「上面 50 萬、下面 100 萬」兩個數字打架，
  正是本專案最常見也最難發現的那類錯誤。欄位說明也直接寫明「與上方同一筆金額」。

> ⚠️ **動能法在全類股下跌時會誤導人**，所以加了自動警示：
> 形成期全部為負報酬時，明講「它挑的是跌得比較少的，不是在漲的」，
> 並說明論文靠放空輸家中和市場方向、本站只做多，這個差異在空頭特別重要。
> 實測 2026-11-30 當天 16 檔形成期報酬全為負，警示正確觸發。

資料面：這一區另外讀 `data/sector_stocks.json`（60 根日線）。
`signals.json` 的 `atrPct` / `ret60` 是現成指標，但口徑和論文不同
（ATR 是區間估計、不是報酬標準差），所以寧可自己從日線算。

文獻在 `sources.html` 章節 6 本來就有，這次加上「已實作」標籤與互連 ——
該節開頭原本寫「本站的方法不是從這些論文實作出來的」，現在補上
「唯一的例外是標了已實作的四篇」，否則那句話會變成不實陳述。

### 8-5) 驗證清單（改過計算邏輯後照著跑）

1. 三道閘門都要實際觸發一次（取消勾選、金額填 0）
2. 極端值：1 萬 / 10 萬 / 50 萬 / 500 萬 / 5000 萬，各檢查
   - 最壞情況（全部停損）**恆為負**，且絕對值**不超過實際投入金額**
   - 股數為 0 的個股有被標示「買不起」而不是靜靜消失
3. 手動驗算至少一檔：停損距離、風險反推、集中度上限、股數、風險金額
4. 手機版 375px 無水平溢出（`.calc-trace` 與表格要靠自身的 overflow-x 捲動）
5. 類股處於收縮期時，保留現金應約 70%

---

### 8-7) 波動度目標：一個箭頭造成的誤讀（2026-11-30）

第一版的即時試算寫成：

    目標 15% → 21% · 目標 20% → 28% · 目標 30% → 43%

使用者看完直接問：「所以年化波動 15%，我的報酬大概會在 21% 左右嗎？」

**箭頭兩邊是完全不同的東西**（左邊是波動度目標，右邊是投入比例），
但箭頭這個符號本身暗示「變成」，所以被讀成「15% 會變成 21% 的報酬」。
這不是使用者看不懂，是介面寫錯了 —— 一個符號省掉的字，使用者用誤解補上。

改法（三件事一起做，缺一個都還是會被誤讀）：

1. **右邊一律補上名詞**：「投入 21%，留 79% 現金」，不留下可以自己腦補的空白。
2. **直接換算成金額**：用使用者填的本金算出「投入 NT$ 106,507，現金 NT$ 393,493」。
   百分比可以被誤讀成報酬，**金額配上「投入」兩個字就不行**。
   因此 `acaCapital` 與 `capital` 的 input 事件都要觸發 `syncVtPreview()`。
3. **加一行明講**：「上面每一個百分比都是『這筆錢要投入多少』，不是報酬。」

同時使用者指出第二個問題：**只丟結論不講過程**。
原本只寫「年化波動是 70.4%」，而 70.4% 遠大於畫面上三個目標（15/20/30%），
看起來像算錯，但沒有任何線索可以自己檢查。
現在把三步驟攤開（每日漲跌幅 → 標準差 → 乘 √252 年化），
每一個中間值都從 `acaVolDetail()` 即時取，不寫死。

**攤開算式時有個容易踩的坑：顯示的位數要能對得起來。**
第一版顯示「4.44% × 15.9 ≈ 70.4%」，但 4.44 × 15.9 = 70.6 ——
讀者自己乘一遍會得到不同答案，反而更像算錯。
多留一位改成 4.436% × 15.87 = 70.40 才對得上。
**凡是把算式寫給人看，就要確保照著算會得到同一個數字。**

## 9. 龍頭個股專頁 (`stock.html`) 與廣達毛利率分析

> 2026-11-29 新增。第六頁。

### 9-1) 為什麼是「一個樣板」而不是 5 個複製檔

使用者要求「5 檔龍頭都要有跟廣達一樣的專門頁面」。實作成
**單一 `stock.html`，以 `?id=股號` 驅動**，而不是複製 5 份 HTML：

- `quanta.html` 有 115 KB 的手寫內容。複製 5 份之後，任何版面或邏輯修正都要改 5 遍，
  必然漂移 —— 本專案光是頁首切換列就已經有 6 份副本要同步，不該再增加同類負擔。
- 每一檔仍有自己的網址（`stock.html?id=2059`）、自己的標題與完整內容，
  從使用者角度就是「自己的專頁」。

涵蓋 5 檔：華碩 2357、川湖 2059、奇鋐 3017、研華 2395、致伸 4915。
廣達 2382 維持 `quanta.html`（內容更深、含 BOM 成本與創辦史），
`stock.html?id=2382` 會自動導向過去，頁內切換器也把廣達標成「旗艦專頁」。

### 9-2) 七章節如何比照廣達專頁

| 章節 | 廣達專頁 | 個股專頁 | 資料來源 |
|---|---|---|---|
| 1 | 公司簡介與產品 | 同 | `description` / `mainProducts` / `leaderWhy` |
| 2 | 歷史日線與均線 | 同（300 根、收盤線⇄K 線、5 種期間） | `leaders_history.json` |
| 3 | 財報獲利三率 | 同，另加「三率關係自動解讀」 | `financials` |
| 3.5 | 低毛利率為何仍是龍頭 | **它憑什麼是龍頭**（2026-11-29 補，見 13-7） | `financials_history.json` + `leaderCase` |
| 4 | 樹狀產業鏈拓撲 | 同（五欄雙向、點擊高亮） | `treeChain` |
| 5 | **AI 機櫃 BOM 成本** | **改為上下游供應鏈清單** | `treeChain` 的 branches/leaves |
| 6 | **上下游獲利分配**（2026-11-29 補，與右欄同源） | **上下游獲利分配**（2026-11-29 補，見 13-1） | `financials_history.json` |
| 7 | 籌碼面 | 同（2026-11-29 補齊，見 13-3） | `institutional.json` |
| 8 | 投資價值總評與催化劑 | 同（2026-11-29 補，見 13-2） | `company_profiles.json` 的 `thesis` |
| 9 | 規則訊號（quanta 章節 8） | 投資定位與規則訊號 | `signals.json` |

> 下方「第 5 章是刻意不同的」仍然成立：BOM 不替其他公司推估。
> 2026-11-29 新增的章節 6 是用真實損益表回答同一個問題，不是補 BOM。
> 廣達**兩節都有**：章節 5 的 BOM（整櫃產值怎麼分，估算）
> 與章節 6 的損益表分配（公司的錢實際怎麼分，真實財報），刻意並陳互相印證。

**第 5 章是刻意不同的**：AI 機櫃 BOM 成本結構是廣達特有的研究內容，
無法替其他公司憑空套用。硬要套就會變成編造，所以改列同樣真實的上下游名單。
**日後若有人要「補齊」各公司的 BOM，請先確認資料來源，不要用推估填空。**

### 9-3) 資料管線

`scripts/build_leader_history.py` → `data/leaders_history.json`（6 檔 × 300 根）

- **不連網**。首次從 `history_long.json`（回測用、已 gitignore）取種，
  之後每天只從 `sector_stocks.json` 的 60 根滾動視窗補最新一根。
- 以「日期 → 單根日線」的字典合併，天然去重、冪等（連跑兩次結果相同）。
- 排在 `daily_update.ps1` 的最後（訊號之後），GitHub Actions 同步加入。
- 換一台沒有 `history_long.json` 的機器也能運作，只是前期歷史較短、會自己長回來。

### 9-4) 實作中修掉的問題

**CSS Grid 的 `1fr` 不會縮到小於內容的 min-content。**
ticker 的 `.tk-v` 有 `white-space: nowrap`，在 375px 下兩欄的卡片撐到 392px，
漲跌幅數字被切掉 —— 和使用者先前兩次回報的「字被切到」是同一類毛病。
修法：`grid-template-columns: repeat(N, minmax(0, 1fr))` 搭配 `.tk { min-width: 0; }`，
並在 420px 以下改單欄。**日後在任何 grid 裡放 nowrap 內容，都要用 `minmax(0, 1fr)`。**

另一個教訓：用 `document.body.style.width` 模擬窄螢幕**測不到 media query**
（它看的是視窗寬度）。驗證 RWD 一定要真的改視窗尺寸。

### 9-5) 廣達「低毛利率為何仍是龍頭」（quanta.html 章節 3.5）

`#margin-paradox` 區塊，錨點已加入頁內章節導覽。論據全部取自站上既有資料：

| 公司 | 毛利率 | 營益率 | ROE | 單季營收 |
|---|---|---|---|---|
| 川湖 2059 | 68.2% | 57.1% | 29.8% | 28.5 億 |
| **廣達 2382** | **8.7%** | **5.2%** | **27.6%** | **11,100 億** |
| 奇鋐 3017 | 24.2% | 13.8% | 26.5% | 191 億 |
| 研華 2395 | 40.5% | 16.8% | 20.2% | 150 億 |
| 華碩 2357 | 17.2% | 7.8% | 16.8% | 1,665 億 |
| 致伸 4915 | 16.8% | 4.6% | 14.2% | 160 億 |

**核心論點**：廣達毛利率在六檔中最低，ROE 卻排第二 —— 這兩件事同時成立，
就證明毛利率不等於賺錢能力。五個段落依序是：
① 六檔對照數字 ② 規模把薄毛利放大（營收是川湖的 389 倍）
③ 低毛利是會計結構造成的（BOM 裡 GPU/CPU 佔 68%，料件金額全額計入營收但價差不屬於組裝廠）
④ 真正的護城河（資本門檻、L6→L12 一條龍、直通四大 CSP、台灣一小時供應鏈）
⑤ 風險（營益率 5.2% 緩衝薄、客戶集中於少數 CSP 的資本支出循環）

**不要把這一節改成「廣達很棒」的宣傳**。它的價值在於用同業對照數字解釋財務結構，
第 ⑤ 段的風險論述是必要的平衡，不可刪除。

---

## 10. 代表產品 3D 模型 (`assets/product-3d.js`)

> 2026-11-29 新增。6 檔族群龍頭的代表產品，以 Three.js 在瀏覽器端即時渲染。

### 10-1) 為什麼不是 Blender 匯出的模型

使用者要求安裝 `github.com/arjun988/blender-skills` 並用它製作 3D。
該 repo 已安裝到 `~/.claude/skills`（95 個 skill，**全部是 Markdown 指令包，無任何可執行程式碼**，
已逐一確認沒有 .py/.sh/.ps1/.exe/.bat）。

**但這些 skill 無法在本機產出模型**，因為它們全都標註 "via MCP"，需要：
1. 本機安裝 Blender 3.0+（**這台機器沒有**，PATH 與 Program Files 都查過）
2. 第三方 BlenderMCP 外掛（`github.com/ahujasid/blender-mcp`），
   其 `execute_blender_code` 工具會**在使用者的 Blender 裡執行任意 Python**
3. 透過 `uvx blender-mcp` 啟動的 MCP 伺服器，且要在 Blender 的 N 面板手動按「Connect to Claude」

第 2、3 點涉及安裝會執行任意程式碼的第三方外掛、以及 `irm ... | iex` 安裝 uv，
**未經使用者明確同意不應自行執行**。skill 已裝好，日後若使用者自行備齊 Blender 環境即可使用。

因此 3D 改用 **Three.js 程式生成**：零二進位資產、可拖曳旋轉、改模型就是改一支 JS，
完全符合本站純靜態零後端的架構。

### 10-2) 各公司的代表產品（依營收占比，非憑印象挑選）

| 股號 | 公司 | 代表產品 | 依據 |
|---|---|---|---|
| 2382 | 廣達 | AI 伺服器整機櫃 | mainProducts 55% |
| 2357 | 華碩 | 電競筆電 | 電腦系統 60% |
| 2059 | 川湖 | 伺服器重型滾珠滑軌（三節伸縮） | 75% |
| 3017 | 奇鋐 | 水冷板與 CDU 分歧管 | 50% |
| 2395 | 研華 | 無風扇工業電腦 IPC | 工業物聯網 46% |
| 4915 | 致伸 | 資訊週邊設備（鍵盤） | 40% |

模型定位是**「一眼認得出是什麼產品」的示意模型**，頁面上也明寫不是官方產品圖或工程圖。
**不要把它們描述成實際規格或產品外觀。**

### 10-3) 踩到的坑：metalness 接近 1 會變全黑

Three.js 的 `MeshStandardMaterial` 在**沒有環境貼圖**時，`metalness` 越接近 1，
金屬表面反射不到任何東西，結果是近乎全黑 —— 第一版滑軌就是這樣，完全看不出形狀。

修法：把所有 `metalness` 壓到 **0.5 以下**，改用較低 roughness + 較強打光
（Hemisphere 1.25 + Key 1.85 + Fill 0.95 + Rim 1.0 + Front 0.75 + Under 0.4）
來表現金屬感。**日後新增模型時不要再把 metalness 設到 0.8 以上**，除非同時加上 envMap。

另外：Three.js 的 canvas 與 Chart.js 一樣，在**寬度為 0 的容器**裡建立會畫不出東西。
`mount()` 裡的 `resize()` 會在尺寸為 0 時回傳 false 並在動畫迴圈中重試。

### 10-4) 順手修掉的既有 RWD 缺陷（非本次新增）

驗證時發現 `quanta.html` 在 375px 下水平溢出 **118px**，與本次新增的區塊無關：

| 元素 | 原因 | 修法 |
|---|---|---|
| `.metric-cards-row` | `repeat(4, 1fr)` / `repeat(2, 1fr)` | 改 `minmax(0, 1fr)`，560px 以下單欄 |
| `.chart-box` | grid 子項預設 `min-width:auto`，內部 canvas 撐寬 | 補 `min-width: 0` |
| `.chips-data-note` | 整句說明文字設 `white-space: nowrap` | 改 `normal`（數字本身已用 `&nbsp;` 保護） |
| `.chips-tile-grid` | `repeat(6, 1fr)` | 改 `minmax(0, 1fr)` |

修完溢出為 **0px**。

**這已經是第三次遇到同一個根因**（ticker、比對矩陣、這次）：
**CSS Grid 的 `1fr` 不會縮到小於內容的 min-content。**
在任何 grid 裡放 `white-space: nowrap` 的內容，一律用 `minmax(0, 1fr)` 並視情況補 `min-width: 0`。

### 10-5) 廣達專頁與龍頭個股專頁的一致性（2026-11-29）

`quanta.html` 原本缺了兩樣 `stock.html` 有的東西，已補齊：

1. **龍頭切換列**（容器最上方的 `#leader-switch`）——
   原本停在廣達頁就無法切到其他五檔。現在兩頁都有同一套切換列，
   視覺與行為一致，廣達自己標為 active。
2. **投資定位與規則訊號**（`#rule-signal`，章節 8）——
   與 `stock.html` 的章節 7 同源，都讀 `data/signals.json`。
   原本廣達頁只有手寫的「投資價值總評與催化劑」，沒有規則訊號。

兩者由 quanta.html 末尾一段**自足的 IIFE** 渲染，不動該頁既有的任何邏輯；
任一份 JSON 抓不到只會讓對應區塊顯示訊息，不影響其他內容。

同時移除頁首 `nav-links` 的「⬅️ 電腦週邊類股全景中樞」返回鍵 ——
上方切換列已有「📊 類股中樞」，屬重複入口。

**日後若替 `stock.html` 的章節增減內容，要一併檢查 `quanta.html` 是否同步。**
這兩頁是刻意保持對齊的，不是各自獨立演化。

---

## 11. 真實財報資料（2026-11-29，取代人工估計值）

### 11-1) 發現的問題

`sector_stocks.json` 的 `financials`（毛利率、營益率、ROE、EPS、殖利率）
原本全部是人工填在 `build_sector_data.py` 的 `STOCKS_CONFIG` 裡的**估計值**，
與實際財報有明顯落差：

| 公司 | 站上原本 | 實際財報 26Q3 |
|---|---|---|
| 廣達 | 毛利 8.7% | **4.75%** |
| 川湖 | 毛利 68.2% | **88.2%** |
| 奇鋐 | 毛利 24.2% | **33.86%** |

營收反而是對的（廣達 Q3 實際 1.1155 兆，站上寫 1.11 兆），
所以不是基準誤判，是那幾個比率本身沒有根據。
外部報導也佐證實際值：川湖 2026Q2 毛利率 87.42%。

### 11-2) 解法：`scripts/build_financials_history.py`

抓 FinMind 的季度財報與股利，產出 `data/financials_history.json`，
並**回寫 `sector_stocks.json` 的 financials**，首頁比對矩陣、個股卡片、
各頁圖表因此全部一致。

⚠️ **執行順序**：必須緊接在 `build_sector_data.py` 之後。
後者每次都會用 `STOCKS_CONFIG` 的硬寫值覆寫 financials，本腳本再換成真實值。
順序顛倒就會變回估計值。已寫進 `daily_update.ps1` 與 GitHub Actions。

### 11-3) 兩個踩過的資料陷阱

1. **單季 vs 累計**：台股財報有累計申報的慣例，必須先確認。
   本專案用「廣達 26Q3 營收 1.1155 兆 對照站上單季 1.11 兆」驗證為**單季值**。
   比率一律同季分子除以同季分母，不跨季混用。
2. **`EquityAttributableToOwnersOfParent` 在兩個資料集意義不同**：
   在 `TaiwanStockFinancialStatements`（損益表）裡是「**淨利**歸屬母公司業主」，
   在 `TaiwanStockBalanceSheet`（資產負債表）裡才是「**權益**合計」。
   第一版誤用損益表的欄位，ROE 算成 TTM 淨利 ÷ 單季淨利，
   跑出 299%、487%、756% 這種不可能的值。**ROE 的權益一定要取資產負債表。**

### 11-4) 連帶要同步的敘述（容易漏）

改用真實財報後，幾處硬寫在文案裡的數字變成錯的，都已處理：

- `quanta.html` 章節 3 標題寫「獲利三率**三升**」，但真實資料是逐季下滑
  （8% → 4.75%），與下方圖表直接矛盾 → 已改為中性敘述並點出「營收爆發與
  利潤率走低同時發生」，正好銜接下一章的低毛利分析。
- `quanta.html` 的「低毛利為何仍是龍頭」整段改為**從 financials_history.json
  即時計算**（對照表、規模倍數、標題結論都不再寫死）。
  結論反而更強：廣達毛利 4.75% 是六檔最低、只有川湖的 1/19，
  但 ROE 29.4% 排第 3，且贏過研華、華碩、致伸三家毛利率更高的公司。
- `leaderWhy` 內嵌的毛利率數字（川湖 68.2%、研華 40%）已改為不綁數字的說法，
  源頭 `STOCKS_CONFIG` 也一併修正，避免下次重建又跑回來。

**日後新增任何文案，不要把會變動的財務數字寫死在句子裡。**

---

## 12. 龍頭個股專頁的深度內容（2026-11-29）

使用者反映 5 檔龍頭的介紹不如廣達詳盡。已補齊，章節 1 現在與廣達同級：
公司沿革時間軸、創辦人與總部、營收佔比長條、產業特點、龍頭之道、出處連結；
章節 3 新增歷年營收/EPS 與近 12 季獲利三率兩張圖（真實財報）。

### 12-1) `data/company_profiles.json`

沿革文字放在獨立的 JSON，**人工維護、不被每日排程覆寫**，每家附 `sources`。

**查不到可靠來源的事項一律留白，不要編造。** 目前刻意未寫的有三項：
- 華碩四位創辦人的姓名（官方只記載「幾位工程師」）
- 奇鋐沈慶行是否為創辦人（公開資料只載明董事長兼總經理）
- 致伸梁立省是否為創辦人（現行法人是 2006 年鴻傳科技改名而來）

研華頁面也明寫「全球最大工業電腦品牌」是公司自我定位與媒體說法，
不是獨立市調數據 —— 這種限定不要拿掉。

---

## 13. 五檔龍頭補齊廣達才有的三件事（2026-11-29）

使用者反映：廣達專頁有「投資價值總評與催化劑」「上下游廠商的獲利分配」
「外資持股比例走勢（%）」，而且籌碼有更新到每日最新，其他 5 檔都沒有。已全部補齊。

**資料面沒有缺口** —— `institutional.json` 本來就是 16 檔都有 80 日 daily 與
shareholding，三件事缺的全是前端。動手前先確認過這件事，不要急著改腳本。

### 13-1) 章節 6：上下游獲利分配（新增）

廣達那一章是「一台一億元 GB200 NVL72 機櫃的產值分配」，那份 BOM 比重是廣達
特有的研究內容。**沒有替其他 5 檔補 BOM**（9-2 的原則不變），改用兩件同樣真實的事：

1. **每 100 元營收流向哪裡** —— 直接從該檔最新一季損益表拆：
   付給上游與生產的營業成本（100 − 毛利率）、自己的營業費用（毛利率 − 營益率）、
   業外與稅負（營益率 − 淨利率）、最終淨利（淨利率）。
   * 業外那一段**可能是負的**（業外收益大於稅負，淨利率高於營益率），
     程式會改標成「業外收益淨貢獻（加項）」，不要讓它畫成負寬度的長條。
   * 頁面明寫「**這不是 BOM 成本表**」：營業成本裡混有自家人工與折舊，
     不能直接當成「付給上游廠商的錢」。這句話不要刪。
2. **整條鏈的利潤分布** —— 把 16 檔依 `subGroupName` 分成五段
   （上游關鍵零組件／上游週邊與感測／中游系統組裝／下游終端品牌／終端工業應用），
   比較各段實際的毛利率**中位數**、該段毛利率最高者與單季營收合計。
   * 用中位數不用平均數：關鍵零組件段有川湖 88.2%，平均會被一檔拉走。
   * **表格第一列一定要放本檔自己的實際數字**。第一版只放中位數，
     川湖頁會同時出現「本段中位數 29.8%」與章節 3 的「毛利率 88.2%」，
     看起來像兩個地方打架 —— 這正是本專案最常見的那類 bug。
   廣達專頁（`quanta.html` 章節 6）同一天也補上同一套，見 13-6。
3. **直接往來的鏈上公司**：從 `treeChain` 葉子名稱裡的四位數股號比對本站 16 檔，
   **兩個方向都要掃**（本檔的樹狀圖，以及別人的樹狀圖把本檔列為上／下游）。
   2059 因此對到 2382／6669，3017 對到 2376／2382／6669。
   2357、2395、4915 的上下游（NVIDIA、Intel、Logitech、西門子…）都不在 16 檔內，
   這三檔會顯示「刻意留白，不以推估填空」的說明 —— 這是預期行為，不是缺漏。

### 13-2) 章節 8：投資價值總評與催化劑（新增）

**兩種資料嚴格分開**，這是這一章能成立的前提：

* **上半部的數字一律即時算**：規則總分（signals）、本益比（收盤 ÷ ttmEPS）、
  ROE、單季營收年增（最新季對照四季前同季）、毛利率年變化（pp）、
  外資持股比例與 20 日變化。一個都不寫死在文案裡（11-4 的教訓）。
* **下半部的催化劑與風險是人工維護**，放在 `company_profiles.json` 的 `thesis`：
  `position` / `catalysts[]` / `risks[]`，每條有 `title`、`body`、`asOf`、`srcIndex`。
  `srcIndex` 指向該公司 `sources` 陣列的索引，前端渲染成「出處 N ↗」。
  **`asOf` 是必要的**：這些是法說會或報導「當時的口徑」（例如華碩 Q4 伺服器營收
  季增 150%、奇鋐 2027 水冷產能擴五成），不是今天的即時數字，頁面必須標出來。
  沒有 `srcIndex` 的條目會顯示「依本頁既有資料整理，非法人預估」。

**規則分數和催化劑經常不同調**（川湖 41 分「減碼或暫避」配 3 條正面催化劑）。
章節 8 裡有一段固定說明講清楚「規則看短中期價格籌碼、催化劑看中長期基本面」，
**不要刪掉這段**，也不要為了讓兩邊一致而去動任何一邊的數字。

催化劑內容全部來自 2026 年的法說會與媒體報導，出處已寫進各公司的 `sources`。
日後若要新增，照同一個規矩：查得到出處才寫，查不到就留白（12-1）。

### 13-3) 章節 7：籌碼面升級成和廣達同一套

原本只有一張 40 日買賣超圖，現在與 `quanta.html` 的章節 6 完全對齊：
統計區間濾鏡（20／40／60／全區間）→ 6 張數字卡 → 自動解讀 →
三大法人每日買賣超堆疊圖 → **外資持股比例走勢（%）獨立成圖** → 數據表格。

* 兩張圖**刻意分開**，不用雙數值軸（專案通則，避免假相關）。
* 濾鏡與表格切換**不走 `render()`**。`render()` 會重建整個 `page-body`，
  連 3D 也會重掛。改成和廣達一樣：章節輸出靜態容器，由 `renderChipsAll()`
  只填容器內容；兩張圖的實例放在 `chipsBarChart` / `chipsHoldChart`，
  不放進 `charts{}`（那個物件會被 `drawCharts()` 整批 destroy）。
* **每日補抓**（使用者問的第 2 件事）：`syncChipsLive()` 在首次渲染後向 FinMind
  抓近 12 天的 `TaiwanStockInstitutionalInvestorsBuySell`，以日期為鍵合併進 daily、
  重算外資連續買賣超天數，再重畫。`chipsSynced` 旗標確保整頁重繪時不會重複打 API。
  抓不到（限流／CORS）就 `console.warn` 後沿用排程快取，不影響其他章節。
  驗證方法：在 console 砍掉 `chipsRec.daily` 最後幾天、把 `chipsSynced` 設回 false
  再呼叫 `syncChipsLive()`，筆數要補回來且數值與排程快取一致。
* 外資持股比例是申報值，更新頻率可能低於買賣超，這個 API 也補不到它 ——
  頁面上已註明，不要把持股比例的日期說成和買賣超同一天。

### 13-4) 驗證結果（1265px 與 375px 都量過）

5 檔逐一開過：水平溢出 0px、無任何 `scrollWidth > clientWidth` 的文字截斷、
7 個 canvas 高度落在 130~338px、console 無錯誤。
新 grid（`.chips-tile-grid`、`.psplit-grid`、`.vd-grid`）全部用 `minmax(0, 1fr)`。
順手把 `quanta.html` 兩條 media query 裡殘留的 `repeat(N, 1fr)` 也改成 `minmax(0, 1fr)`
（同一個根因的第四次，見 10-4）。

### 13-6) 廣達專頁的獲利分配（同日補上）

使用者接著要求廣達也要有。做法是在 `bom-area` 之後插入 `#profit-split`，
**章節編號整體往後移一位**（籌碼 6→7、投資價值評估 7→8、規則訊號 8→9），
與 `stock.html` 對齊；頁尾 `.footer-links` 也加了「上下游獲利分配」。

- 程式掛在該頁末尾**既有的那個自足 IIFE** 裡（原本就會載入 sector_stocks、
  signals、financials_history 三份），只多一個 `renderProfitSplit(res[0], res[2])`，
  不動本頁其他邏輯。
- 版面直接沿用上一節 BOM 的 `.bom-item / .bom-progress / .bom-fill`，
  兩節視覺一致，看得出是同一件事的兩個角度。
- **這一節對廣達特別有價值**：BOM 說核心晶片吃掉整櫃成本的大半，
  損益表就顯示每 100 元營收裡有 95.25 元是營業成本 —— 同一件事的兩種呈現，
  正好接上章節 3.5 的低毛利悖論。右欄的說明文字就是在講這個對照，不要拿掉。
- 往來公司表對到 4 檔上游（川湖、奇鋐、雙鴻、勤誠），
  數字落差極大（川湖 88.2% vs 廣達 4.8%），是這一節最有說服力的地方。
- 順手把 `.bom-grid` 的 `1fr 1fr` 改成 `minmax(0, 1fr)`（專案通則）。
- 驗證：1280px 與 375px 都量過，水平溢出 0px、新章節內無文字截斷、console 無錯誤。

### 13-7) 章節 3.5「它憑什麼是龍頭」（五檔專頁新增）

使用者反映廣達有「低毛利率為何仍是龍頭」，其他五檔沒有講到各自的厲害之處。
補在 `stock.html` 的章節 3.5，位置與廣達的 3.5 對齊。

**關鍵設計：論點是算出來的，不是寫死的。** 每一檔的答案本來就不一樣，
所以程式先算出六檔龍頭在五個指標（毛利率、營益率、ROE、單季營收、近四季 EPS）
上的名次，再據此產生結論：

- 名次 ≤ 2 的列為強項、≥ 倒數第二的列為弱項，自動組成
  「它的 X 第 1 名、Y 第 2 名 …… 同時 Z 第 6 名 —— 這不是缺點，是取捨」。
- **沒有任何一項進前兩名時走另一條分支**（目前只有致伸）：
  直接說明「這一頁對它用『龍頭』兩個字必須限定為子族群內部的領先」。
  這不是客氣話，是 12-1 留白原則的延伸 —— 不要為了版面對稱而硬誇。
- 每頁都放一段「換個對照組」連到廣達的 3.5，兩頁互相參照。

質性論據（③ 為什麼對手追不上、④ 代價）放在 `company_profiles.json` 的
新欄位 `leaderCase`（`headline` / `points[]` / `tradeoff`），人工維護、附 `srcIndex`。
**`tradeoff` 是必填**，比照廣達 3.5 的第 ⑤ 段：每一個優勢都要講出它的代價，
不可為了好看而省略。

兩個實作細節：
- `近四季 EPS` 跨公司比高低其實意義有限（受股本大小影響），
  表格下方的註解有寫清楚。放著是為了看每股獲利的量級，不要拿它當排名依據。
- 標籤結尾是英數字時要補一個空白，否則會出現「近四季 EPS第 1 名」黏在一起。

### 13-8) 修掉廣達 3.5 殘留的兩個寫死數字（無聲矛盾）

寫 13-7 時讀廣達 3.5 才發現：11-4 說這一節已改為即時計算，但有兩處漏掉，
而且**就印在它自己算出來的表格正上方**：

| 位置 | 原本寫死 | 實際 |
|---|---|---|
| 章節 3.5 的 `<h2>` 標題 | 毛利率只有 **8.7%** | 4.75% |
| ② 段內文 | 川湖「把價差拉到 **68.2%**」 | 88.2% |

都是改用真實財報之前的人工估計值。已改成 `<span id="mp-title-gm">` /
`<span id="mp-top-gm">`，由 `renderMarginParadox()` 填入即時值。

同時發現樹狀圖節點彈窗的 `companyDetails[*].margin` 也全是寫死的估計值
（廣達寫 "8.5% ~ 8.7% (創歷史新高)"）。改成在 `renderMarginParadox()` 末尾
掃一遍 `companyDetails`，凡是 `name` 裡的四位數股號屬於本站 16 檔且有真實財報的，
一律用財報毛利率覆蓋。不在 16 檔的（鴻海、NVIDIA 等）維持原樣，沒有資料可覆蓋。

**教訓：把寫死的數字改成即時計算時，要搜尋整頁的數字字面值，不要只改渲染函式。**
標題、段落內文、彈窗資料這些地方最容易漏，而且漏掉的結果是同一頁自己打架。

### 13-9) 其餘 10 檔的投資價值總評（放在首頁彈窗）

使用者要求「剩下的 11 檔也加上投資價值總評與催化劑」。
非龍頭的 10 檔（緯穎、緯創、英業達、技嘉、微星、雙鴻、勤誠、樺漢、神達、佳世達）
**只出現在 `index.html` 的個股彈窗裡**，所以總評放在彈窗，不是專頁。
使用者在兩個選項（彈窗／開放個股專頁）之間明確選了彈窗。

> 順帶一提：`stock.html?id=6669` 這類網址**其實已經可以正常渲染非龍頭**
> （量價、財報、產業鏈、籌碼、章節 3.5 都有，只缺沿革與 3D，因為那兩樣只做了 6 檔），
> 只是站上沒有任何地方連到它。日後若要開放，主要工作是補沿革與加入口，不是改渲染邏輯。

- 彈窗區塊 `#thesisSection` 接在籌碼面之後，由 `renderThesisSection(stockId)` 渲染，
  在 `openStockModal()` 裡呼叫。結構與 `stock.html` 章節 8 同源：
  上半部 6 張即時計算的數字卡 → 自動解讀 → 投資邏輯核心 → 催化劑 → 風險 → 出處 → 免責。
- `index.html` 原本只載入 sector_stocks / index_compare / institutional 三份，
  這次在 `loadSectorData()` 裡多叫一個 `loadThesisData()`，
  補抓 company_profiles / financials_history / signals，任何一份抓不到只讓對應欄位顯示「—」。
- **16 檔全部都有 thesis 了**（含廣達，見下）。`company_profiles.json` 的 stocks
  從 5 檔擴到 16 檔；新增的 11 檔只有 `name` / `sources` / `thesis`，
  **沒有補沿革** —— 沿革要逐家查證，沒查就不寫（12-1）。
- 廣達原本沒有 thesis（它的總評是手寫在 `quanta.html` 章節 8 的）。
  為了讓彈窗 16 檔一致，另外替它寫了一份有出處、有 asOf 的 thesis。
  **兩份內容不同、用途不同，改其中一份時要知道另一份存在**：
  彈窗讀 JSON，廣達專頁章節 8 仍是手寫的 HTML。

**資料的時間落差要顯示出來，不要抹平。** 雙鴻與神達目前能查到的完整法說展望
仍是 2025-11 的版本，比其他家舊一年。這件事直接寫進卡片的 `asOf`，
並在它們的風險欄位裡明講「請以本頁章節 3 的實際財報為準」。
不要為了看起來整齊而把日期改成「近期」。

### 13-10) 自動解讀踩到的分支漏洞（毛利率持平被誤判成承壓）

章節 8／彈窗那段「這些數字合起來說什麼」用營收年增與毛利率年變化的組合挑句子。
第一版漏了「毛利率幾乎持平」這一支，條件長這樣：

```
revYoY > 0 && gmChg < -0.05  → 走低
revYoY > 0 && gmChg >  0.05  → 同步改善
revYoY < 0 && gmChg >  0.05  → 轉型期
else                          → 「營收與利潤率同時承壓」
```

緯穎 26Q3 營收年增 62.9%、毛利率持平（gmChg 落在 ±0.05 之間），
結果掉進最後那個 else，顯示成「營收與利潤率同時承壓」—— **完全相反**。
修法是把 `flat = Math.abs(gmChg) < 0.05` 獨立成一支，並把其餘條件的 0.05 門檻拿掉。
`index.html` 與 `stock.html` 兩邊都要改（同一段邏輯有兩份副本）。

**教訓：用數值區間挑文案時，`else` 不能當成「剩下的情況」**，
要把每一種組合都列出來想一遍，否則中間地帶會被歸到語意最強的那一句。

### 13-11) 這次又遇到的 RWD 老問題（第五次）

`.vd-tile-grid` 用了 `repeat(6, minmax(0, 1fr))`。`minmax(0,1fr)` 確實擋住了**溢出**，
但 375px 下每欄只剩 36.8px，11 個元素的 `scrollWidth > clientWidth` —— **文字被切掉**。

**`minmax(0, 1fr)` 解決的是溢出，不是可讀性。** 欄數本身也要隨寬度減少：
已補 1100px 以下 3 欄、900px 以下 2 欄。
日後新增多欄數字卡時，兩件事要一起做：用 `minmax(0,1fr)`，而且加減欄的 media query。

### 13-5) 還沒處理的既有問題

`stock.html` 的 `drawFinCharts()`（章節 3 的歷年營收/EPS 圖）用了 **雙數值軸**
（`y` 放營收、`y1` 放 EPS），與第 4 章「不要用雙數值軸」的通則相抵觸。
這是本次之前就存在的，沒有動它以免擴大改動範圍。
日後要修，做法是把兩個序列各自指數化到同一基準，或拆成上下兩張圖。

---

## 14. 資料來源與引用文獻頁 (`sources.html`)

> 2026-11-30 新增。第七個 HTML 檔、頁首切換列的第 6 個分頁。

### 14-1) 這一頁要回答的問題

「頁面上這個數字是哪來的？」本站的內容只會是三類之一，這一頁把分野講清楚：

| 類別 | 內容 | 態度 |
|---|---|---|
| 自動抓取 | 股價、財報、法人、指數、新聞 | 原始資料，只做格式轉換與還原 |
| 本站計算 | 三率、ROE、本益比、指數化、RS、規則評分、部位試算、回測 | **本站自訂口徑，不是任何機構的官方指標** |
| 人工整理 | 沿革、龍頭論據、催化劑與風險 | 逐條附 `asOf` 與出處，是**當時的口徑** |

八個章節：三種資料的分野 → 自動抓取的來源表 → 更新機制與時效 →
引用文獻清單 → 計算方法定義 → **學術背景與反證文獻** → 前端函式庫 → 免責。

### 14-2) 引用清單是即時讀 JSON，不是抄第二份

章節 4 的 50 筆引用**直接 fetch `data/company_profiles.json` 產生**，
連編號都和各頁卡片上的「出處 N ↗」對得起來（同一個陣列索引）。

**刻意不把網址再抄一份寫死在這一頁。** 抄第二份的後果是兩邊遲早不一致，
而「同一件事有兩個版本」正是本專案最常見也最難發現的那類錯誤
（第 0 章的共通教訓：最危險的錯誤都是無聲的）。
頁首的統計數字（50 筆／16 家／16 個網域）也是即時算的，不寫死。

日後在 `company_profiles.json` 新增公司或出處，**這一頁會自動跟上，不必改它**。

### 14-3) 改動切換列時要同步幾份

新增這一頁之後：

- **頁首切換列有 7 份副本**（index / strategy / plan / stock / news / quanta / sources）。
- **頁尾跨頁連結列有 2 份**（news.html 與 sources.html）。
- `quanta.html` 的切換列仍把 `stock.html` 標為 active（廣達是龍頭之一，見 10-5），
  這是刻意的，不要改成沒有任何分頁被選取。

### 14-5) 章節 6「方法的學術背景與反證文獻」（2026-11-30 追加）

使用者問「投資方案規劃有沒有根據哪些文獻」。**誠實的答案是：都不是。**
plan.html 用的固定比例風險法是交易實務的通則，不是任何一篇論文的實作。
這一節就是圍繞這個答案寫的，**不要把它改成「本站根據 XX 理論設計」的語氣** ——
那是倒果為因，而且經不起查。

16 篇文獻分七組（A 動能／B 技術規則／C 回測過度配適／D 部位規模／
E 停損與行為偏誤／F 台股實證／G 財報比率），每一筆都標出「對應到本站的哪個部分」，
以及**本站的做法和論文差在哪裡**。

**其中 4 篇刻意標為「反證」**（Sullivan-Timmermann-White 1999、Bailey et al. 2014、
Harvey-Liu-Zhu 2016、McLean-Pontiff 2016），它們的結論是
「技術規則的績效扣掉資料窺探偏誤後大幅縮水」「回測很容易被過度配適」
「可預測性在公開後衰減」。
**只列支持自己的文獻是一種誤導，這四篇不可以拿掉。**

最值得一提的是 F 組的 Barber, Lee, Liu &amp; Odean (2009, RFS)：
它用的就是台灣證交所 1995–1999 的全體交易資料，發現個別投資人年化績效減損約
3.8 個百分點，且手續費約佔損失的 32%、證交稅約 34% ——
**超過六成的損失是交易成本，不是看錯方向。**
這是本站不提供盤中訊號、不鼓勵頻繁進出最直接的實證依據。

**兩個實作上的注意事項：**

1. **只有查證過的才附連結。** 每一筆的卷期頁碼都用搜尋查過；
   DOI 或公開連結沒查到的（Markowitz 1952、Maillard et al. 2010）**就不附連結**，
   只留完整引用。寧可少一個連結，不要給一個可能錯的 DOI。
2. **篇數由 DOM 即時數，不寫死。** 第一版在頁首統計與結語都寫「14 篇」，
   但實際放了 16 篇，當場就對不上 —— 又是同一類「兩個地方數字打架」的錯誤。
   現在 `.aca-item` 與 `.tag.counter` 的數量都是 `querySelectorAll().length` 算出來的，
   日後增減文獻不必改數字。

### 14-4) 內容要跟著改的時機

這一頁有一部分是手寫的，下列改動要回來同步：

- 新增或移除資料來源、API 端點、FinMind 資料集 → 章節 2 的表格
- 改排程時間或新增排程 → 章節 3
- 改計算口徑（ROE 的權益來源、指數化基準、規則權重、風險預算法比例、回測區間） → 章節 5
- 換前端函式庫 → 章節 7
- 新增或移除學術文獻 → 章節 6（**篇數不用改，是即時算的**）

**章節 4 不用改**（它自己讀 JSON）。

---

## 15. 2026-12-02 新增的三塊（產業鏈視覺化與年報研究）

### 15-1) 產業鏈圖的等角立體化（三頁共用同一套做法）

首頁個股彈窗（16 檔）、龍頭個股專頁、廣達旗艦頁的樹狀圖都改成等角立體風。
**沒有動任何版面座標與資料結構，只換畫法。**

一張卡 = 往右下偏移的同形狀背板（露出來的 L 形就是厚度）
　　　＋ 正面卡 ＋ 由上而下的受光漸層 ＋ 落地陰影，懸停時整張卡浮起。
一條連線 = 深色厚度層（下移 2.5px）＋ 原本的線 ＋ 流動虛線（顯示上游→下游）。

**三個要記住的點：**

1. **外層 `<g>` 的 `transform` 屬性是節點座標，CSS `transform` 會直接蓋掉它。**
   所以 `index.html` 與 `quanta.html` 另外包一層 `.mnode-card` / `.node-card`，
   懸停只動內層。`stock.html` 的座標寫在 `rect` 的 `x`/`y` 上、`<g>` 沒有 transform，
   才可以直接對 `.tnode` 用 CSS transform。
2. **立體感要靠「深」不是靠「大」。** 第一版偏移 6px、側面透明度 0.3，
   但圖在畫面上是 0.648 倍縮放，等於只有 3.9px 的淡影子。
   量過上游葉子的垂直間距只有 **10.8px**，偏移不能再加大 ——
   改成把側面加深到 0.72 並補上落地陰影才看得出來。
3. **虛線流動只能有一層。** 原本的 `.tree-link.highlighted` 自己也在跑虛線動畫，
   和新的流動層疊起來會變成藍橘相間的雜訊（實際畫面上才看到）。
   現在高亮時原層只變粗變色，虛線交給 flow 層獨佔。

`viewBox` 四周要留白，否則最右與最下那排的厚度與陰影會被切掉。
流動動畫在 `prefers-reduced-motion` 下全部關閉。

### 15-2) 廣達頁的「類股 3D 六角浮島總覽」

16 檔各一座六角浮島，由左而右五個島群，可旋轉縮放、四時段光影、島群篩選、點島看資料。

**資料全部來自既有檔案，沒有新增人工維護的內容：**

* 島群分類直接用同一頁的 `CHAIN_STAGES`（第 6 節「整條鏈的利潤分布」用的同一份），
  所以兩處永遠不會各講一套上下游。
* 流向弧線是從各檔 `treeChain` 的 leaves 解析四碼股號、只留 16 檔彼此之間的關係，
  共 **12 條**，都是資料裡真實存在的供應關係。

**這一節是用一個 open source skill（`hex-island-3d-map`）做的**，
裝在 `C:\Users\User\.claude\skills\hex-island-3d-map\`（使用者層級，不在本 repo）。
**對 skill 刻意偏離三處，理由寫在 `quanta.html` 的註解裡：**

1. 用頁面既有的 **Three.js r128 全域版本**，不照 skill 載 r160 ES Modules
   —— 同頁兩份 Three.js 要多扛 600KB+，這一節用到的功能 r128 都有。
2. 沒有 Blender／GLB，走 skill 自己寫明的 fallback：用基本幾何程序化生成。
3. **完全不做 Lyria 3 配樂與 Gemini TTS 語音導覽** —— 那兩項要 Python 後端與
   OpenRouter 金鑰，本站是 GitHub Pages 純靜態，金鑰放上去等於公開。

**踩到的三個坑：**

* **鏡頭不能寫死距離。** 第一版寫死 `(0,26,34)`，結果是一片空白中間一小團島。
  改成依島群實際包圍盒算距離，取水平與垂直視角中較嚴格的一邊；
  餘裕 1.12 時最近那座島會被下緣切掉（透視傾角會讓近端再往外延），實測調到 **1.3**。
* **r128 的 `CSS2DRenderer` 每一幀都依「`CSS2DObject` 自己的 `visible`」改寫
  `element.style.display`，而且不看父層的 `visible`。**
  所以設 `island.visible = false` 名牌不會跟著消失，直接改 `element.style` 也沒用
  （下一幀被蓋回去）。要改 `pin.visible`。
* **手機上 `touch-action` 不能用 `none`。** 這塊在手機有 420px 高，
  整個手勢都給 OrbitControls 的話，使用者從這裡往下滑會變成轉場景、頁面捲不動。
  改成 `pan-y`：垂直滑動留給瀏覽器捲頁，水平拖曳才旋轉。

延遲初始化（`IntersectionObserver`）：捲到看得見才建場景，
避免容器寬度為 0 時建出空畫布（本專案的老坑），也不拖慢首次載入；
看不見或分頁切走時不送 render。

### 15-3) 新聞頁的「年報行情比較 · 公布前後各兩週」

`scripts/build_earnings_week.py`（**手動執行、不在排程**，與 `backtest_signals.py` 同理）
讀 `history_long.json` 的 16 檔還原日線，寫出 `data/earnings_week.json`。

以 3/31（年報法定申報期限）之前最近的交易日為基準，往前往後各切兩段、每段 5 個交易日：
**前兩週 / 前一週 / 年報週 / 後一週 / 後兩週**。

#### 結果（2023-01-03 ~ 2026-11-27，16 檔 × 4 年 × 5 段）

| 段別 | 平均報酬 | 中位數 | 上漲率 | 波動倍數 | 拿掉任一年後的範圍 |
|---|---|---|---|---|---|
| 前兩週 | +0.53% | 0.00% | 48.4% | 0.62 | −1.15% ~ +1.50% ⚠️ 會變號 |
| 前一週 | +2.22% | +0.87% | 51.6% | 0.78 | +0.42% ~ +3.93% |
| **年報週** | **−2.46%** | **−2.33%** | **31.2%** | 0.71 | **−4.06% ~ −0.51%** |
| 後一週 | −2.22% | +1.69% | 57.8% | 1.05 | −5.48% ~ +4.52% ⚠️ 會變號 |
| 後兩週 | +4.70% | +1.84% | 64.1% | 0.92 | −0.55% ~ +8.39% ⚠️ 會變號 |

**結論**：五段裡只有兩段方向禁得起檢查（前一週穩定偏多、年報週穩定偏空）；
年報週是唯一穩定偏空、上漲率最低（31.2%）的一段。
其餘三段的方向主要由單一年份的大行情決定。

#### 這一節最重要的教訓

**2025 年的「後一週」是 2025-04-01 ~ 04-09 的關稅急殺**：16 檔全跌，
平均 −22.44%、0/16 收漲（華碩 −27.6%、川湖 −27.0%、致伸 −26.7%）；
接著「後兩週」反彈 +20.44%、16/16 收漲。**那跟年報完全無關，只是落在視窗裡。**

> 只有四個觀測年時，一次大事件就足以決定平均值。
> 所以本腳本加了 **leave-one-out**（逐一拿掉某一年重算）並把範圍攤在表上。
> **以後做任何事件研究都要附這個檢查**，否則會得出「有數字、有圖表、
> 聽起來很有說服力但完全錯誤」的結論。

#### 四個限制（頁面上也寫了）

1. **錨點是法定申報期限，不是實際公布日。** FinMind 的財報資料集只有會計期間結束日
   （26Q3 = 2026-09-30），沒有公布日欄位；公開資訊觀測站有，但要爬 POST 表單，
   對每日排程的靜態站太脆弱。只能精確到「哪一週」。
2. **前兩週與前一週不是乾淨的對照組** —— 公司是在期限前陸續公布的，
   很多家就落在那兩段裡。比較接近「事件後」的是後一週與後兩週。
3. **樣本只有 4 個年度**，算不出統計顯著性，是描述性事實不是檢定結果。
4. **波動倍數的分母偏大**：分母是扣掉五段之後的所有交易日，含 AI 行情與急跌等高波動期。

#### 改這一節時要注意

* **頁面上的判讀句子是從數字即時組出來的，不是寫死的** —— 重跑腳本後會自動改口。
  第一版曾寫成「年報週是唯一禁得起檢查的一段」，但前一週其實也方向穩定，
  是把 stable 當成只有一個；已改成由陣列自己數，並分開講「穩定偏多／偏空」。
* 跌幅用 `#15803d` 而不是全站的 `--stock-green` (`#16a34a`)：
  後者在白底 13.8px 量到對比只有 **3.3**，低於小字需要的 4.5。
* `history_long.json` 已 gitignore、不會部署，所以這支腳本只能在本機跑；
  `earnings_week.json` 是它的產物，要提交進 repo 前端才讀得到。

