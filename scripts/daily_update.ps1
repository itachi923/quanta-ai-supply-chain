# =====================================================================
# 每日資料更新（本機排程用）
# =====================================================================
# 由 Windows 工作排程器每天執行一次，把全部資料更新到最新交易日並推送。
#
# 為什麼需要這支腳本：
#   本 repo 的 GitHub Actions 排程從未被觸發過（schedule 事件總數為 0，
#   執行紀錄全部來自手動 workflow_dispatch）。檔案格式、workflow 註冊狀態、
#   repo 設定、GitHub 服務狀態都已排除，判斷是 GitHub 端的問題。
#   因此改由本機排程負責，GitHub Actions 退居備援。
#
# 電腦不需要整天開著（2026-12-06 改版）：
#   這支工作排程器任務現在有兩個觸發器，共用同一個動作（不帶參數）：
#     1. 每日 17:30
#     2. 登入後 3 分鐘（開機補跑）
#   原本只靠「錯過排定時間後盡快啟動」(StartWhenAvailable)，但 12-01 實測它並不可靠：
#   MorningIndex 錯過 07:00 之後，機器 09:35 醒來也沒補，NextRunTime 直接跳到隔天。
#
#   因為同一個任務的多個觸發器無法各自帶參數（而新建任務要管理員權限），
#   所以不靠參數分辨來源，改成「腳本自己判斷現在該不該跑」。兩道守衛：
#
#     a. 13:30 ~ 17:30 之間不跑。
#        這段時間 CloseQuotes 已經把 realtime.json 寫成今天，
#        但 FinMind 日線要 15:22、類股指數要 17:01 才出得來（見交接檔歷史清單 #13）。
#        此時跑 build_index_compare.py 會因為「交易日曆落後 marketDate」而以結束碼 2 收尾
#        —— 那是誤報，不是真的壞掉。17:30 的正常執行不在這個區間內，不受影響。
#        13:30 之前跑則完全安全：那時 realtime 還是昨天，各檔日期一致，剛好補昨天的資料。
#
#     b. 今天 17:30 之後已經成功跑過一次就不再跑。
#        戳記記的是「上次成功完成的時間」，所以早上的補跑不會擋掉當天 17:30 那次。
#
#   手動要強制跑（例如想在盤中重抓）：加 -Force 跳過這兩道守衛。
#
# 手動執行：
#   powershell -ExecutionPolicy Bypass -File scripts\daily_update.ps1
#
# 結束碼（2026-12-01 新增）：
#   0 = 全部完成
#   1 = 致命錯誤（找不到 python），一步都沒跑
#   2 = 有步驟失敗
#   4 = 推送失敗
#   8 = 與遠端同步失敗（rebase 衝突，需人工處理）
#   以上 2/4/8 可相加，例如 6 = 步驟失敗且推送失敗
#
# ⚠️ 結束碼 0 只代表「腳本跑完了」，不代表「資料是今天的」。
#    來源回空值、或某一步判定沒有新交易日要抓，都會正常結束。
#    驗收一律看資料檔最後一列的日期，不要看結束碼，也不要看 updated_at。
# =====================================================================

param(
    # 跳過下方兩道「現在該不該跑」的守衛，直接執行。只影響要不要跑，不影響跑起來做什麼。
    [switch]$Force
)

$ErrorActionPreference = 'Continue'

# PowerShell 預設用主控台的 ANSI 編碼(cp950)讀取子程序輸出，
# 但 Python 以 UTF-8 輸出中文，不設這兩行日誌裡的中文會全部變亂碼。
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$Repo = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Repo 'logs'
$LogFile = Join-Path $LogDir ("daily_update_{0}.log" -f (Get-Date -Format 'yyyy-MM'))

if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }

# 記錄「上次成功完成的時間」。放在 logs/ 底下，logs/ 已 gitignore，不會進版控。
# 存完整時間而不是只存日期：早上的補跑不該擋掉當天 17:30 那一次。
$StampFile = Join-Path $LogDir 'last_full_run.txt'

function Write-Log {
    param([string]$Message)
    $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message
    Write-Output $line
    Add-Content -Path $LogFile -Value $line -Encoding utf8
}

# Python 可能不在工作排程器的 PATH 裡，逐一嘗試常見位置
function Resolve-Python {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $cmd) { return $cmd.Source }
    foreach ($p in @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:ProgramFiles\Python312\python.exe",
        "$env:ProgramFiles\Python311\python.exe"
    )) {
        if (Test-Path $p) { return $p }
    }
    return $null
}

Set-Location $Repo
# ---------------------------------------------------------------------
# 「現在該不該跑」的兩道守衛（理由見檔頭；-Force 可跳過）
# ---------------------------------------------------------------------
if (-not $Force) {
    $Now = Get-Date
    $Blind = [datetime]::Today.AddHours(13).AddMinutes(30)   # 盤後但資料還沒齊的區間起點
    $Ready = [datetime]::Today.AddHours(17).AddMinutes(30)   # 資料齊了

    if ($Now -ge $Blind -and $Now -lt $Ready) {
        Write-Log ("===== 現在 {0} 落在 13:30~17:30 的空窗期（日線 15:22、指數 17:01 才出得來），" -f $Now.ToString('HH:mm'))
        Write-Log "      此時跑只會拿到半套並誤報結束碼 2，直接結束。要強制跑請加 -Force。====="
        exit 0
    }

    if (Test-Path $StampFile) {
        # 必須宣告成 [datetime]：用 $null 初始化的話 TryParse 會丟
        # 「Cannot find an overload for "TryParse" and the argument count: "2"」，
        # 而 $ErrorActionPreference = 'Continue' 會讓它悄悄跳過整個判斷 ——
        # 守衛看起來存在、實際上從來沒生效。2026-12-06 實測踩到。
        [datetime]$Last = [datetime]::MinValue
        if ([datetime]::TryParse((Get-Content $StampFile -Raw).Trim(), [ref]$Last)) {
            if ($Last -ge $Ready) {
                Write-Log ("===== 今天 {0} 已經成功跑過一次，不重複執行，直接結束。要強制跑請加 -Force。=====" -f $Last.ToString('HH:mm'))
                exit 0
            }
        }
    }
}

Write-Log "===== 開始每日更新（$Repo）====="

$Python = Resolve-Python
if ($null -eq $Python) {
    Write-Log "找不到 python，中止。請確認 Python 已安裝並在 PATH 中。"
    exit 1
}
Write-Log "使用 Python：$Python"

# 讓 Python 的中文輸出不會因為主控台編碼而壞掉
$env:PYTHONIOENCODING = 'utf-8'

# 執行順序有相依性：
#   build_index_compare.py 以 quanta_latest.json 的日線日期當交易日曆，
#   必須排在 update_stock.py 之後，否則會判定「沒有新交易日要抓」而永遠停在舊日期。
$Steps = @(
    @{ Name = '收盤報價（證交所 MIS）'; Script = 'scripts\fetch_realtime_quotes.py' },
    @{ Name = '廣達日線（提供交易日曆）'; Script = 'scripts\update_stock.py' },
    @{ Name = '16 檔類股資料';           Script = 'scripts\build_sector_data.py' },
    # 必須緊接在 build_sector_data.py 之後：後者會用 STOCKS_CONFIG 的硬寫值
    # 覆寫 financials，本步驟再把它換成真實財報算出來的數字。
    @{ Name = '歷年財報（真實三率）';     Script = 'scripts\build_financials_history.py' },
    @{ Name = '類股指數對照';             Script = 'scripts\build_index_compare.py' },
    @{ Name = '三大法人買賣超';           Script = 'scripts\build_institutional_data.py' },
    @{ Name = '類股新聞';                 Script = 'scripts\build_news.py' },
    # 訊號必須排最後：build_signals.py 不連網，它是把上面五份 JSON 換算成
    # 評分與進出場價位，任何一份沒更新到，算出來的訊號就是舊的。
    @{ Name = '投資策略訊號';             Script = 'scripts\build_signals.py' },
    # 龍頭個股專頁的長期日線：同樣不連網，從既有 JSON 增量累積
    @{ Name = '龍頭個股日線';             Script = 'scripts\build_leader_history.py' },
    # 股利與填權息（新聞頁）：獨立一份，不影響訊號；股利清單 7 天才重抓一次，
    # 平常只替「還沒填回」的個股抓日線
    @{ Name = '股利與填權息';             Script = 'scripts\build_dividends.py' }
)

$Failed = @()
foreach ($step in $Steps) {
    Write-Log "--- $($step.Name) ---"
    & $Python $step.Script 2>&1 | ForEach-Object { Write-Log "    $_" }
    if ($LASTEXITCODE -ne 0) {
        Write-Log "    [警告] $($step.Name) 結束碼 $LASTEXITCODE，繼續執行後續步驟"
        $Failed += $step.Name
    }
}

# ---------------------------------------------------------------- 提交推送
$PushFailed = $false
$SyncFailed = $false
$DataFiles = @(
    'data/realtime.json',
    'data/quanta_latest.json',
    'data/sector_stocks.json',
    'data/financials_history.json',
    'data/index_compare.json',
    'data/institutional.json',
    'data/news.json',
    'data/signals.json',
    'data/leaders_history.json',
    'data/dividends.json'
)

git diff --quiet -- $DataFiles
if ($LASTEXITCODE -eq 0) {
    Write-Log "資料無變動（可能非交易日或尚未收盤），略過提交"
} else {
    Write-Log "--- 提交 ---"
    git add $DataFiles
    $msg = "chore: 每日資料更新 ({0})" -f (Get-Date -Format 'yyyy-MM-dd')
    git commit -q -m $msg
}

# ---- 推送前先與遠端同步（2026-12-01 新增，見 PROJECT_MEMORY.md 3-8）----
# GitHub Actions 的排程也在更新同一批 JSON 並推送。
# 這幾支腳本原本只有 add/commit/push、從不 pull，
# 所以遠端一旦領先，push 會被拒；而下次執行同樣不 pull、同樣被拒 ——
# 永遠不會自己復原，網站就安靜地停在舊資料。
#
# 這一段「不論本次有沒有新提交都要跑」：
# 卡住的狀態正是「本機有未推送的 commit、但資料沒再變動」，
# 只在有新提交時才同步的話，就永遠救不回來。
git fetch origin 2>&1 | ForEach-Object { Write-Log "    $_" }
if ($LASTEXITCODE -ne 0) {
    Write-Log "[警告] git fetch 失敗，略過同步，直接嘗試推送"
} else {
    $BehindOut = git rev-list --count HEAD..origin/main
    $Behind = 0
    if ($LASTEXITCODE -eq 0 -and $BehindOut) { $Behind = [int]$BehindOut }

    if ($Behind -gt 0) {
        Write-Log "--- 遠端領先 $Behind 筆，先同步再推 ---"
        # -X theirs：rebase 期間 theirs 指「正在重放的本機 commit」（語意是反的）。
        # 這些排程只提交機器產生的 data/*.json，而本機這份是幾分鐘前才算出來的，
        # 所以衝突時取本機版才對。
        # core.editor=true 是避免無人值守時跳出編輯器卡住。
        git -c core.editor=true pull --rebase -X theirs origin main 2>&1 | ForEach-Object { Write-Log "    $_" }
        if ($LASTEXITCODE -ne 0) {
            # 無人值守的腳本絕不能留下 rebase 進行中的狀態，
            # 否則下次執行會從一個壞掉的工作目錄開始。
            Write-Log "[警告] 同步失敗，已中止 rebase 並保持原狀，需人工處理"
            git rebase --abort 2>&1 | ForEach-Object { Write-Log "    $_" }
            $SyncFailed = $true
        } else {
            Write-Log "同步完成"
        }
    }
}

if ($SyncFailed) {
    Write-Log "因同步失敗，這次不推送"
} else {
    $AheadOut = git rev-list --count origin/main..HEAD
    $Ahead = 0
    if ($LASTEXITCODE -eq 0 -and $AheadOut) { $Ahead = [int]$AheadOut }

    if ($Ahead -eq 0) {
        Write-Log "沒有待推送的提交"
    } else {
        Write-Log "--- 推送 $Ahead 筆 ---"
        git push origin main 2>&1 | ForEach-Object { Write-Log "    $_" }
        if ($LASTEXITCODE -eq 0) {
            Write-Log "推送成功"
        } else {
            $PushFailed = $true
            Write-Log "[警告] 推送失敗（結束碼 $LASTEXITCODE）。提交保留在本地，下次執行會先同步再推。"
        }
    }
}

# ----------------------------------------- 把失敗狀態交給工作排程器
# 2026-11-30 踩過：步驟失敗只寫一行警告、腳本仍以 0 結束，
# 工作排程器的 LastTaskResult 永遠是 0，隔天完全看不出昨晚壞過。
#
# exit 放在提交推送「之後」是刻意的：
#   部分步驟失敗時，已經成功的那幾份資料仍然要推上去（維持原本行為）。
#   結束碼的用途是留紀錄，不是中止這次更新。
$Code = 0
if ($Failed.Count -gt 0) {
    Write-Log "本次有 $($Failed.Count) 個步驟失敗：$($Failed -join '、')"
    $Code = $Code + 2
} else {
    Write-Log "全部步驟完成"
}
if ($PushFailed) { $Code = $Code + 4 }
if ($SyncFailed) { $Code = $Code + 8 }

if ($Code -eq 0) {
    # 記下這次成功完成的時間，供後續「今天跑過了沒」的判斷。
    # 只有結束碼 0 才寫：步驟失敗或推送失敗都不算跑完，下次開機仍然應該補跑。
    Set-Content -Path $StampFile -Value (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') -Encoding ascii
    Write-Log "===== 結束（結束碼 0）====="
} else {
    Write-Log "===== 結束（結束碼 $Code，工作排程器會標記為失敗）====="
}
exit $Code
