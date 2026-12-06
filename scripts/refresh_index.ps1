# =====================================================================
# 清晨指數補正（原為本機排程，2026-12-06 起改為手動工具）
#
# ⚠️ 對應的工作排程器任務 QuantaSectorSite-MorningIndex 已於 2026-12-06 停用。
#    原因：它只能從睡眠喚醒電腦，關機叫不醒；自 2026-11-30 之後一次都沒跑成。
#    它要做的事（把最新一列的美股欄位補成當天收盤）任一次主排程都會做到，
#    所以不需要獨立排程。這支腳本保留下來，需要立刻補的時候手動跑。
# =====================================================================
# 只跑 build_index_compare.py 一支，把美股指數補到最新收盤後提交推送。
#
# 為什麼需要這支獨立的腳本：
#   主排程 daily_update.ps1 在台北 17:30 跑，那時美股當天還沒收盤
#   （美東 04:15；當天收盤要到台北隔天 04:00~05:00），
#   所以每天 17:30 跑完時，最新那一列的美股值是前一個美股交易日的收盤。
#   美股不做增量、每次整段重抓重對齊，所以只要在美股收盤後再跑一次，
#   前一個台股交易日那一列就會補成同日的美股收盤。
#
#   排在台北 07:00：美東夏令時間收盤 = 台北 04:00、冬令 = 台北 05:00，
#   兩種情況都已經收完盤，不必隨日光節約時間調整。
#
# 它不會動到台股資料：
#   台股部分是增量的，當天台股還沒開盤，交易日曆不會多出新日期，
#   所以這支腳本實際上只會更新美股欄位與 usDate。
#
# 電腦不需要整天開著：
#   工作排程器勾選「錯過排定時間後盡快啟動」，關機期間錯過的執行會在下次開機後補跑。
#
# 手動執行：
#   powershell -ExecutionPolicy Bypass -File scripts\refresh_index.ps1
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
$LogFile = Join-Path $LogDir ("refresh_index_{0}.log" -f (Get-Date -Format 'yyyy-MM'))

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
Write-Log "===== 開始清晨指數補正（$Repo）====="

$Python = Resolve-Python
if ($null -eq $Python) {
    Write-Log "找不到 python，中止。請確認 Python 已安裝並在 PATH 中。"
    exit 1
}
Write-Log "使用 Python：$Python"

$env:PYTHONIOENCODING = 'utf-8'

Write-Log "--- 指數對照（補美股收盤）---"
& $Python 'scripts\build_index_compare.py' 2>&1 | ForEach-Object { Write-Log "    $_" }
$StepCode = $LASTEXITCODE
if ($StepCode -ne 0) {
    Write-Log "[警告] build_index_compare.py 結束碼 $StepCode"
}

# ---------------------------------------------------------------- 提交推送
$PushFailed = $false
$SyncFailed = $false
# 只碰這一個檔案。主排程（17:30）負責其餘資料，兩者不互相覆蓋。
$DataFile = 'data/index_compare.json'

git diff --quiet -- $DataFile
if ($LASTEXITCODE -eq 0) {
    Write-Log "指數資料無變動（可能美股休市或已是最新），略過提交"
} else {
    Write-Log "--- 提交 ---"
    git add $DataFile
    $msg = "chore: 指數補正美股收盤 ({0})" -f (Get-Date -Format 'yyyy-MM-dd')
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
