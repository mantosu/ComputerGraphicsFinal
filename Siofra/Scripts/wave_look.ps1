# Compiles, paints, lets the visitor fight a great one that has little life left, and puts the pictures of its wave on one sheet: Saved\Temp\wave.jpg.
# Usage: wave_look.ps1 [-Point 222|113] [-Paint]
param([int]$Point = 222, [switch]$Paint)
Set-Location (Split-Path $PSScriptRoot -Parent)
if (Get-Process | Where-Object { $_.ProcessName -match '^League of Legends$|UnrealEditor|TslGame|^Siofra' }) { 'busy'; return }
$result = & .\Scripts\compile.ps1 | Select-String 'error C|error LNK|Result' | Select-Object -First 15
$result
if ("$result" -notmatch 'Succeeded') { return }
if ($Paint) {
    $env:SIOFRA_ONLY = 'paint'
    .\Scripts\ue_tool.ps1 build_fight.py -Marker 'SIOFRA fight built' -Minutes 8 | Select-Object -Last 1
    $env:SIOFRA_ONLY = ''
}
.\Scripts\walk_alone.ps1 -Point $Point -Frail -Tough -Moments -Minutes 4 -Width 1600 -Height 900 | Select-String 'pictures|Failed|error|Fatal|music'
$all = @(Get-ChildItem Saved\Journey\*wave*.png | Select-Object -First 9)
$all.Name -join ' '
if (-not $all) { return }
$in = @('-hide_banner', '-loglevel', 'error', '-y'); $pads = ''; $lay = @()
for ($i = 0; $i -lt $all.Count; $i++) {
    $in += '-i', $all[$i].FullName
    $pads += "[$i]"
    $lay += ('{0}_{1}' -f (1600 * ($i % 3)), (900 * [math]::Floor($i / 3)))
}
$wide = 800 * [math]::Min(3, $all.Count)
$graph = if ($all.Count -gt 1) { "${pads}xstack=inputs=$($all.Count):layout=$($lay -join '|'):fill=black,scale=${wide}:-2" } else { 'scale=1600:-2' }
ffmpeg @in -filter_complex $graph Saved\Temp\wave.jpg
