# From the shapes to a walk through them: makes the meshes, brings them into the engine, builds the levels of the realm, settles what stops a foot, and takes pictures on the way.
#   make_realm.ps1 [-Mesh 'Rock Massif'] [-Parts Hollow,Reeds] [-Slice] [-Journey] [-Tour 40] [-From 0 -To 2000]
# -Mesh: which meshes realm_mesh.py is to make anew ('all' for everything). -Slice: the river bank too, with its water, sky and light. -Journey: only needed when what stops a foot has changed.
# -Paint: which steps of build_fight.py come first (paint, rigs, things).
param([string]$Mesh = '', [string]$Props = '', [string]$Parts = '', [string]$Paint = '', [switch]$Slice, [switch]$Journey, [int]$Tour = 0, [int]$From = 0, [int]$To = 2000)
$here = $PSScriptRoot
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$busy = Get-Process | Where-Object { $_.ProcessName -match '^League of Legends$|UnrealEditor|TslGame' }
if ($busy) { "BUSY: $($busy.ProcessName -join ', ')"; exit 1 }

if ($Mesh) {
    $words = if ($Mesh -eq 'all') { @() } else { $Mesh -split ' ' }
    & $py -E -X utf8 "$here\realm_mesh.py" @words | Select-Object -Last 1
    if ($LASTEXITCODE) { 'the meshes failed'; exit 1 }
}
if ($Props) {
    $words = if ($Props -eq 'all') { @() } else { $Props -split ' ' }
    & $py -E -X utf8 "$here\realm_props.py" @words | Select-Object -Last 3
    if ($LASTEXITCODE) { 'the props failed'; exit 1 }
}
& $py -E -X utf8 "$here\realm_place.py"
if ($LASTEXITCODE) { 'the places failed'; exit 1 }
if ($Paint) {
    $env:SIOFRA_ONLY = $Paint
    & "$here\ue_tool.ps1" build_fight.py -Marker 'SIOFRA fight built' -Minutes 25
    $env:SIOFRA_ONLY = ''
    if ($LASTEXITCODE) { exit 1 }
}
if ($Slice) {
    & "$here\ue_tool.ps1" build_slice.py -Marker 'SIOFRA slice saved' -Minutes 40
    if ($LASTEXITCODE) { exit 1 }
}
$env:SIOFRA_PARTS = $Parts
& "$here\ue_tool.ps1" build_realm.py -Marker 'SIOFRA realm saved' -Minutes 40
if ($LASTEXITCODE) { exit 1 }
$env:SIOFRA_PARTS = ''
if ($Journey) {
    & "$here\ue_tool.ps1" build_journey.py -Marker 'SIOFRA journey built' -Minutes 20
    if ($LASTEXITCODE) { exit 1 }
}
if ($Tour) { & "$here\walk_alone.ps1" -Minutes 20 -Tour $Tour -TourFrom $From -TourTo $To }
