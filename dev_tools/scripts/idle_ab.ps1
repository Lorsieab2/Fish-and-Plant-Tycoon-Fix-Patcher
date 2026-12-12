# Waits until the owner's PC has had no keyboard/mouse input for 5 minutes and no LDW game runs (the owner,
# 2026-12-11), then runs the AI 4K Filter A/B: old vs new Sharp Picture.dll, twice each, one at a time.
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Idle {
  [StructLayout(LayoutKind.Sequential)] struct LII { public uint cbSize; public uint dwTime; }
  [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LII p);
  public static uint Seconds() { var l = new LII(); l.cbSize = 8; GetLastInputInfo(ref l); return ((uint)Environment.TickCount - l.dwTime) / 1000; }
}
"@
function GameBusy { @(Get-Process | Where-Object { $_.Path -and ($_.ProcessName -match "Tycoon|Villag|Famil|HD Speed Test" -or $_.Path -like "C:\Claude Worktrees\VF\*.exe" -or $_.Path -like "C:\Claude Worktrees\VV\*.exe") }).Count }
function WaitIdle { while ([Idle]::Seconds() -lt 300 -or (GameBusy) -gt 0) { Start-Sleep 15 } }
$b = "C:\Users\Owner\AppData\Local\Temp\claude\fe9350e8578b39ff\d5de0fd9-c788-4eab-8620-985e531be09b\scratchpad\busy_run_ab.ps1"
$i = 20
foreach ($l in 'old','new','old','new') {
    WaitIdle
    $i++
    "start ring-$l-$i at $(Get-Date -Format HH:mm:ss) (idle $([Idle]::Seconds()) s)"
    & $b -Game "C:\Claude Worktrees\FP\perf\ring-$l\Plant Tycoon - Modded Upgrades" -Label "ring-$l-$i" -Test "C:\Claude Worktrees\FP\live\ab$i"
    "idle after run: $([Idle]::Seconds()) s"
}
