# Lets the visitor walk the whole way without anybody at the keys, unseen in the background: writes frames a second and pictures into Saved\Journey.
# Usage: walk_alone.ps1 [-Minutes 12] [-From 0|1|2|3] [-Point 16] [-Blind] [-Twice] [-Outside] [-Width 2560 -Height 1440] [-Cores 0x00FF] [-Try 'r.ScreenPercentage 66,...']
# -From: 0 the bank, 1 the paved road, 2 the cave, 3 the marsh with the stag, without the film;-Point: which point of the way there to begin at; -Blind: no pictures, for every one makes it stumble; -Twice: once more after the end;
# -Outside: ends when the antlers have been touched; -Tour 40 [-TourFrom m -TourTo m] [-Tower]: does not walk, but stands every 40 m of the way through the realm for a picture,
# of what lies ahead or of the hanging tower; -Things: tries every lamp, shard and door, nobody wakes; -Tough: blows hardly harm the visitor, so that it gets to the end
# -Stabs: does not walk either; one kind after the other is stabbed in the back, stabs back and finishes the visitor who has been thrown down; -Pad: the keys it presses are those of a gamepad;
# -Dark: nothing is drawn at all, only the log counts, and the graphics card stays free
# -Packed: the game that package.ps1 has packed, not the engine; its pictures go to Game\Windows\Siofra\Saved\Journey
param([switch]$Packed, [int]$Minutes = 12, [int]$From = 0, [int]$Point = -1, [switch]$Blind, [switch]$Twice, [switch]$Outside, [int]$Tour = 0, [int]$TourFrom = 0, [int]$TourTo = 2000, [switch]$Tower, [switch]$Things, [int]$Thing = 0,[switch]$Tough, [switch]$Frail, [switch]$Moments, [switch]$Stabs, [switch]$Practise,[switch]$Pad, [switch]$Dark, [int]$Width = 2560, [int]$Height = 1440, [int]$Cores = 0x00FF, [string]$Try = '', [string]$Engine = 'D:\UE_5.6')

$me = [Diagnostics.Process]::GetCurrentProcess()   # the engine inherits this
$me.ProcessorAffinity = [IntPtr]$Cores
$root = Split-Path $PSScriptRoot -Parent
$log = Join-Path $root 'Saved\Logs\walk_alone.log'
$pictures = Join-Path $root $(if ($Packed) { 'Game\Windows\Siofra\Saved\Journey' } else { 'Saved\Journey' })
$program = if ($Packed) { Join-Path $root 'Game\Windows\Siofra.exe' } else { Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor.exe' }
$what = if ($Packed) { '' } else { "`"$root\Siofra.uproject`" /Game/Maps/L_SiofraJourney -game" }
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\gpu_watch.ps1`" -Of $PID"
for ($i = 0; $i -lt 10 -and (Test-Path $log); $i++) {   # a run that has just been ended holds it for a moment
    try { Remove-Item $log -Confirm:$false -ErrorAction Stop } catch { Start-Sleep 1 }
}
if (Test-Path $pictures) { Get-ChildItem $pictures -Filter '*.png' | Remove-Item -Confirm:$false }
$more = if ($Try) { "-ExecCmds=`"$Try`"" } else { '' }
if ($Point -ge 0) { $more += " -SiofraPoint=$Point" }
if ($Blind) { $more += ' -SiofraBlind' }
if ($Twice) { $more += ' -SiofraTwice' }
if ($Outside) { $more += ' -SiofraOutside' }
if ($Tour) { $more += " -SiofraTour=$Tour -SiofraTourFrom=$TourFrom -SiofraTourTo=$TourTo" }
if ($Tower) { $more += ' -SiofraTower' }
if ($Things) { $more += " -SiofraThings -SiofraThing=$Thing" }   # -Thing: which of them to begin with; 28 is the second weapon
if ($Tough) { $more += ' -SiofraTough' }
if ($Frail) { $more += ' -SiofraFrail' }   # the great ones have little life, to look at how they die
if ($Moments) { $more += ' -SiofraMoments -UseFixedTimeStep -FPS=60' }   # pictures only of blows, last blows and of who still sleeps; ends after forty. In even steps, or a picture would swallow what comes next
if ($Stabs) { $more += ' -SiofraStabs' }
if ($Practise) { $more += ' -SiofraPractise' }   # jumps, heavy strokes and the guard, one after the other
if ($Pad) { $more += ' -SiofraPad' }
$draws = if ($Dark) { '-nullrhi' } else { '-RenderOffscreen' }
$started = Get-Date
$p = Start-Process $program -PassThru -ArgumentList (
    "$what -SiofraWalk -SiofraFrom=$From $draws -windowed -ForceRes -ResX=$Width -ResY=$Height -unattended -nosplash -nop4 -nosound $more -abslog=`"$log`"")
if (-not $p.WaitForExit($Minutes * 60000)) {
    & taskkill.exe /PID $p.Id /T /F | Out-Null   # only the engine started above
    Write-Output "timed out after $Minutes min"
}
'{0:n0} s, {1} pictures' -f ((Get-Date) - $started).TotalSeconds, @(Get-ChildItem $pictures -Filter '*.png' -ErrorAction SilentlyContinue).Count
Select-String $log -CaseSensitive -Pattern 'SIOFRA', 'Unhandled Exception', 'Fatal error', 'Assertion failed', 'Failed to compile Material', 'Out of video memory' |
    ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Select-Object -Unique | Select-Object -First 80
