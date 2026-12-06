' =====================================================================
' 開機／登入後補跑每日更新（2026-12-06 新增）
' =====================================================================
' 為什麼用「啟動資料夾」而不是工作排程器的登入觸發器：
'   這台機器上 Register-ScheduledTask 與 Set-ScheduledTask 只要牽涉到
'   新增任務或加登入觸發器，都會 Access denied（需要管理員權限）。
'   使用者自己的啟動資料夾不需要權限，效果一樣是「登入後執行一次」。
'   （改既有任務的「時間」或「啟用狀態」倒是可以，所以 17:30 那個觸發器仍在工作排程器裡。）
'
' 為什麼先等 3 分鐘：
'   剛登入時網路通常還沒連上。太早跑會整批 DNS 失敗，
'   而 fetch_realtime_quotes.py 現在會因此以結束碼 2 收尾（2026-12-01 加的），
'   等於製造一次假的失敗紀錄。
'
' 「現在到底該不該跑」不在這裡判斷，全部交給 daily_update.ps1 的兩道守衛：
'   a. 13:30~17:30 的空窗期不跑（日線 15:22、類股指數 17:01 才出得來）
'   b. 今天 17:30 之後已經成功跑過就不重複跑
'   要強制跑：powershell -ExecutionPolicy Bypass -File scripts\daily_update.ps1 -Force
'
' 視窗參數 0 = 完全隱藏，不會閃出主控台視窗。
' =====================================================================

Option Explicit

Dim fso, shell, scriptDir, target, cmd

WScript.Sleep 180000   ' 3 分鐘

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
target = fso.BuildPath(scriptDir, "daily_update.ps1")

If Not fso.FileExists(target) Then
    ' 找不到就安靜結束，不要跳對話框卡在登入畫面
    WScript.Quit 1
End If

cmd = "powershell.exe -ExecutionPolicy Bypass -NoProfile -File """ & target & """"
shell.Run cmd, 0, False
