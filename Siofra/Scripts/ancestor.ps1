# Builds the marsh of the Ancestor Spirit without the graphics card, then renders it. Usage: ancestor.ps1 [-SkipBuild]
param([switch]$SkipBuild)
if (-not $SkipBuild) {
    & "$PSScriptRoot\ue_tool.ps1" build_ancestor.py -Marker 'SIOFRA ancestor saved' -Minutes 9
    if ($LASTEXITCODE) { exit 1 }
}
& "$PSScriptRoot\shoot_stag.ps1" -Film Ancestor -Minutes 8
