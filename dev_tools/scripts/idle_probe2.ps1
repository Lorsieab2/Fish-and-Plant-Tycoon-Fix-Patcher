# Waits for 5 idle minutes and no LDW game (the owner, 2026-12-11), then launches the new-filter Plant test copy once
# and reports what it does in its first 20 s (then kills it, no save).
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Idle3 { [StructLayout(LayoutKind.Sequential)] struct LII { public uint cbSize; public uint dwTime; }
[DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LII p);
public static uint Seconds() { var l = new LII(); l.cbSize = 8; GetLastInputInfo(ref l); return ((uint)Environment.TickCount - l.dwTime) / 1000; } }
"@
function GameBusy { @(Get-Process | Where-Object { $_.Path -and ($_.ProcessName -match "Tycoon|Villag|Famil|HD Speed Test" -or $_.Path -like "C:\Claude Worktrees\VF\*.exe" -or $_.Path -like "C:\Claude Worktrees\VV\*.exe") }).Count }
while ([Idle3]::Seconds() -lt 300 -or (GameBusy) -gt 0) { Start-Sleep 15 }
"start $(Get-Date -Format HH:mm:ss), idle $([Idle3]::Seconds()) s"
$g = "C:\Claude Worktrees\FP\live\ab22"
$t0 = Get-Date
$p = Start-Process "$g\Plant Tycoon - FP Test.exe" -WorkingDirectory $g -PassThru
foreach ($s in 2, 5, 10, 20) {
    $wait = $s - [int]((Get-Date) - $t0).TotalSeconds
    if ($wait -gt 0) { Start-Sleep -Seconds $wait }
    $p.Refresh()
    "t=$s alive=$(-not $p.HasExited) ram=$([int]($p.WorkingSet64/1MB))MB title='$($p.MainWindowTitle)'"
    if ($p.HasExited) { "exit code $($p.ExitCode)"; break }
}
if (-not $p.HasExited) { "--- stacks"; python "C:\Users\Owner\AppData\Local\Temp\claude\fe9350e8578b39ff\d5de0fd9-c788-4eab-8620-985e531be09b\scratchpad\wow64_stacks.py" $p.Id 2>&1 | Select-String -Pattern "thread|igd|igc|nv|Sharp|Upscaled|Big Window|Tycoon" | Select-Object -First 40; Stop-Process -Id $p.Id -Force }
"--- Sharp Picture.log"; Get-Content "$g\Plant Tycoon Fix Patcher DLLs\Sharp Picture.log" -ErrorAction SilentlyContinue
"--- newest logs"; Get-ChildItem "$g\Plant Tycoon Fix Patcher DLLs" -Filter *.log | Sort-Object LastWriteTime | Select-Object -Last 3 | ForEach-Object { "$($_.Name): " + ((Get-Content $_.FullName) -join ' | ') }
"--- driver log of the last A/B run"; Get-Content "C:\Claude Worktrees\FP\live\driver-ring-new-22.log" -ErrorAction SilentlyContinue
"--- recent application errors"; Get-WinEvent -FilterHashtable @{LogName='Application'; Level=2; StartTime=$t0.AddMinutes(-1)} -MaxEvents 5 -ErrorAction SilentlyContinue | ForEach-Object { $_.TimeCreated.ToString('HH:mm:ss') + ' ' + ($_.Message -split "`n")[0..3] -join ' ' }
