# What fights, without building the land again: compiles, brings materials, rigs and sounds into the engine and lets the visitor fight for a while.
#   make_fight.ps1 [-Paint 'paint,rigs'] [-Journey] [-Point 45] [-Minutes 4]
param([string]$Paint = '', [switch]$Journey, [int]$Point = -1, [int]$Minutes = 4)
$here = $PSScriptRoot
$busy = Get-Process | Where-Object { $_.ProcessName -match '^League of Legends$|UnrealEditor|TslGame' }
if ($busy) { "BUSY: $($busy.ProcessName -join ', ')"; exit 1 }
$told = & "$here\compile.ps1" 2>&1 | Out-String
if ($told -notmatch 'Result: Succeeded') { ($told -split "`n") -match 'error|Result'; exit 1 }
'compiled'
if ($Paint) {
    $env:SIOFRA_ONLY = $Paint
    & "$here\ue_tool.ps1" build_fight.py -Marker 'SIOFRA fight built' -Minutes 25 | Select-Object -Last 14
    $env:SIOFRA_ONLY = ''
    if ($LASTEXITCODE) { exit 1 }
}
if ($Journey) {
    & "$here\ue_tool.ps1" build_journey.py -Marker 'SIOFRA journey built' -Minutes 20 | Select-Object -Last 4
    if ($LASTEXITCODE) { exit 1 }
}
if ($Point -ge 0) { & "$here\walk_alone.ps1" -Minutes $Minutes -Point $Point -Tough -Moments }
