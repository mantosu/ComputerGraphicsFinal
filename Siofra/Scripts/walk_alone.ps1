# Lets the visitor walk the whole way without anybody at the keys, unseen in the background: writes frames a second and pictures into Saved\Journey.
# Usage: walk_alone.ps1 [-Minutes 12] [-From 0|1|2] [-Point 16] [-Blind] [-Twice] [-Outside] [-Width 2560 -Height 1440] [-Cores 0x00FF] [-Try 'r.ScreenPercentage 66,...']
# -From: 0 the bank, 1 the paved road, 2 the cave; -Point: which point of the way there to begin at; -Blind: no pictures, for every one makes it stumble; -Twice: once more after the end;
# -Outside: ends when the antlers have been touched
param([int]$Minutes = 12, [int]$From = 0, [int]$Point = -1, [switch]$Blind, [switch]$Twice, [switch]$Outside, [int]$Width = 2560, [int]$Height = 1440, [int]$Cores = 0x00FF, [string]$Try = '', [string]$Engine = 'D:\UE_5.6')

$me = [Diagnostics.Process]::GetCurrentProcess()   # the engine inherits this
$me.ProcessorAffinity = [IntPtr]$Cores
$root = Split-Path $PSScriptRoot -Parent
$log = Join-Path $root 'Saved\Logs\walk_alone.log'
$pictures = Join-Path $root 'Saved\Journey'
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\gpu_watch.ps1`" -Of $PID"
if (Test-Path $log) { Remove-Item $log -Confirm:$false }
if (Test-Path $pictures) { Get-ChildItem $pictures -Filter '*.png' | Remove-Item -Confirm:$false }
$more = if ($Try) { "-ExecCmds=`"$Try`"" } else { '' }
if ($Point -ge 0) { $more += " -SiofraPoint=$Point" }
if ($Blind) { $more += ' -SiofraBlind' }
if ($Twice) { $more += ' -SiofraTwice' }
if ($Outside) { $more += ' -SiofraOutside' }
$started = Get-Date
$p = Start-Process (Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor.exe') -PassThru -ArgumentList (
    "`"$root\Siofra.uproject`" /Game/Maps/L_SiofraJourney -game -SiofraWalk -SiofraFrom=$From -RenderOffscreen -windowed -ForceRes -ResX=$Width -ResY=$Height -unattended -nosplash -nop4 -nosound $more -log=walk_alone.log")
if (-not $p.WaitForExit($Minutes * 60000)) {
    & taskkill.exe /PID $p.Id /T /F | Out-Null   # only the engine started above
    Write-Output "timed out after $Minutes min"
}
'{0:n0} s, {1} pictures' -f ((Get-Date) - $started).TotalSeconds, @(Get-ChildItem $pictures -Filter '*.png' -ErrorAction SilentlyContinue).Count
Select-String $log -CaseSensitive -Pattern 'SIOFRA', 'Unhandled Exception', 'Fatal error', 'Assertion failed', 'Failed to compile Material', 'Out of video memory' |
    ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Select-Object -Unique | Select-Object -First 80
