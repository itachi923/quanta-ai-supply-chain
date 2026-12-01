# =====================================================================
# 收盤報價即時更新（本機排程用）
# =====================================================================
# 只跑 fetch_realtime_quotes.py 一支，把當日收盤價寫進 data/realtime.json 後提交推送。
#
# 為什麼需要這支獨立的腳本：
#   網站上顯示的價格其實不是讀日線，而是讀 data/realtime.json ——
#   index.html / quanta.html / news.html 載入時都會跑 syncAllLivePrices()，
#   用證交所 MIS 的快照覆蓋畫面上的價格。
#   而 MIS 在 13:30 收盤後馬上就有收盤價，不必等 FinMind 的盤後日線。
#   所以收盤價可以在 13:35 就上站，不用等 17:15 的主排程。
#
# 它不會更新的東西（這些的來源要等證交所出盤後檔，13:35 還拿不到）：
#   K 線最後一根、60 日線、財報、類股與美股指數、三大法人、訊號。
#   因此 13:35 ~ 17:15 之間，頂部報價是當天的、K 線最後一根還是前一日 ——
#   這是已知且刻意接受的取捨。
#
# 盤中防呆：
#   fetch_realtime_quotes.py 內建檢查，當天快照時間早於 13:30 就不寫檔，
#   避免把盤中價標成「收盤價」。因此這支腳本被提早觸發也不會寫壞資料。
#
# 電腦不需要整天開著：
#   工作排程器勾選「錯過排定時間後盡快啟動」，關機期間錯過的執行會在下次開機後補跑。
#
# 手動執行：
#   powershell -ExecutionPolicy Bypass -File scripts\refresh_quotes.ps1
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

$ErrorActionPreference = 'Continue'

# PowerShell 預設用主控台的 ANSI 編碼(cp950)讀取子程序輸出，
# 但 Python 以 UTF-8 輸出中文，不設這兩行日誌裡的中文會全部變亂碼。
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$Repo = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Repo 'logs'
$LogFile = Join-Path $LogDir ("refresh_quotes_{0}.log" -f (Get-Date -Format 'yyyy-MM'))

if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }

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
Write-Log "===== 開始收盤報價更新（$Repo）====="

$Python = Resolve-Python
if ($null -eq $Python) {
    Write-Log "找不到 python，中止。請確認 Python 已安裝並在 PATH 中。"
    exit 1
}
Write-Log "使用 Python：$Python"

$env:PYTHONIOENCODING = 'utf-8'

Write-Log "--- 收盤報價（證交所 MIS）---"
& $Python 'scripts\fetch_realtime_quotes.py' 2>&1 | ForEach-Object { Write-Log "    $_" }
$StepCode = $LASTEXITCODE
if ($StepCode -ne 0) {
    Write-Log "[警告] fetch_realtime_quotes.py 結束碼 $StepCode"
}

# ---------------------------------------------------------------- 提交推送
$PushFailed = $false
$SyncFailed = $false
# 只碰這一個檔案。主排程（17:15）負責其餘資料，兩者不互相覆蓋。
$DataFile = 'data/realtime.json'

git diff --quiet -- $DataFile
if ($LASTEXITCODE -eq 0) {
    Write-Log "報價無變動（可能非交易日、尚未收盤或已是最新），略過提交"
} else {
    Write-Log "--- 提交 ---"
    git add $DataFile
    $msg = "chore: 收盤報價更新 ({0})" -f (Get-Date -Format 'yyyy-MM-dd')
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
# 與 daily_update.ps1 同一套結束碼，理由見該檔開頭。
# exit 放在提交推送之後：失敗也要先把能推的推上去，結束碼只負責留紀錄。
$Code = 0
if ($StepCode -ne 0) { $Code = $Code + 2 }
if ($PushFailed)     { $Code = $Code + 4 }
if ($SyncFailed)     { $Code = $Code + 8 }

if ($Code -eq 0) {
    Write-Log "===== 結束（結束碼 0）====="
} else {
    Write-Log "===== 結束（結束碼 $Code，工作排程器會標記為失敗）====="
}
exit $Code
