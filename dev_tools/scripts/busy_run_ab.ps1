# Busy-scene speed run of one Plant Tycoon copy on the test save: unpause (Options > Game Speed: Fast), play,
# maximize, measure 40 s, picture, quit (no save).  Usage: busy_run.ps1 <game folder> <label>
param([string]$Game, [string]$Label, [string]$Test)
$d = "C:\Users\Owner\AppData\Local\Temp\claude\fe9350e8578b39ff\d5de0fd9-c788-4eab-8620-985e531be09b\scratchpad\previews"
$cmds = "C:\Claude Worktrees\FP\live\cmds.txt"
$out = "C:\Claude Worktrees\FP\live\driver-$Label.log"
$shots = "C:\Claude Worktrees\FP\live\shots\drv-$Label"
$p = Start-Process python -ArgumentList "`"$d\game_driver.py`"", "`"$Game`"", "`"$Test`"",
    "`"Plant Tycoon - FP Test.exe`"", "`"$cmds`"", "`"$shots`"" -RedirectStandardOutput $out -NoNewWindow -PassThru
$w0 = Get-Date; while (((Get-Date) - $w0).TotalSeconds -lt 120 -and -not ((Get-Content $out -ErrorAction SilentlyContinue) -match '^window')) { Start-Sleep 1 }; Start-Sleep 3
Add-Content $cmds "measure 25`nclick 290 568`nmeasure 4`nclick 570 66`nmeasure 4`nclick 639 428`nmeasure 3`nshot opts`nclick 398 509`nmeasure 4`nclick 490 357`nmeasure 8`nmax`nmeasure 5`nmeasure 40`nshot busy`nquit"
$p.WaitForExit(300000) | Out-Null
Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like "C:\Claude Worktrees\FP\live\*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
"$Label :: " + ((Get-Content $out | Where-Object { $_ -like "measure:*" }) -join " | ")

