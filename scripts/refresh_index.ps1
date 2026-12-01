# =====================================================================
# 清晨指數補正（本機排程用）
# =====================================================================
# 只跑 build_index_compare.py 一支，把美股指數補到最新收盤後提交推送。
#
# 為什麼需要這支獨立的腳本：
#   主排程 daily_update.ps1 在台北 17:15 跑，那時美股當天還沒收盤
#   （美東 04:15；當天收盤要到台北隔天 04:00~05:00），
#   所以每天 17:15 跑完時，最新那一列的美股值是前一個美股交易日的收盤。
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
#   6 = 兩者都有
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
# 只碰這一個檔案。主排程（17:15）負責其餘資料，兩者不互相覆蓋。
$DataFile = 'data/index_compare.json'

git diff --quiet -- $DataFile
if ($LASTEXITCODE -eq 0) {
    Write-Log "指數資料無變動（可能美股休市或已是最新），略過提交"
} else {
    Write-Log "--- 提交並推送 ---"
    git add $DataFile
    $msg = "chore: 指數補正美股收盤 ({0})" -f (Get-Date -Format 'yyyy-MM-dd')
    git commit -q -m $msg
    git push origin main 2>&1 | ForEach-Object { Write-Log "    $_" }
    if ($LASTEXITCODE -eq 0) {
        Write-Log "推送成功"
    } else {
        $PushFailed = $true
        # 與主排程一致：提交留在本地，下一次執行（含 17:15 那支）會一併推上去
        Write-Log "[警告] 推送失敗（結束碼 $LASTEXITCODE）。提交已保留在本地，下次執行會一併推送。"
    }
}

# ----------------------------------------- 把失敗狀態交給工作排程器
# 與 daily_update.ps1 同一套結束碼，理由見該檔開頭。
# exit 放在提交推送之後：失敗也要先把能推的推上去，結束碼只負責留紀錄。
$Code = 0
if ($StepCode -ne 0) { $Code = $Code + 2 }
if ($PushFailed)     { $Code = $Code + 4 }

if ($Code -eq 0) {
    Write-Log "===== 結束（結束碼 0）====="
} else {
    Write-Log "===== 結束（結束碼 $Code，工作排程器會標記為失敗）====="
}
exit $Code
