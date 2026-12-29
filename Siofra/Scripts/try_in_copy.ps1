# Usage: try_in_copy.ps1 -Copy <empty or earlier copy folder> [run.ps1 options, default: -Target slice]
# Builds and shoots in a copy of the project, so an editor that has the real one open is left alone.
param([Parameter(Mandatory)][string]$Copy, [string]$Target = 'slice', [switch]$SkipBuild)
$root = Split-Path $PSScriptRoot -Parent
New-Item -ItemType Directory -Force $Copy | Out-Null
if (-not (Test-Path (Join-Path $Copy 'Content'))) {   # later runs keep the copy's own Content
    & robocopy.exe (Join-Path $root 'Content') (Join-Path $Copy 'Content') /E /MT:16 /NFL /NDL /NJH /NJS /NP | Out-Null
}
foreach ($dir in 'Config', 'Scripts', 'SourceAssets') {
    & robocopy.exe (Join-Path $root $dir) (Join-Path $Copy $dir) /E /MT:16 /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
}
Copy-Item (Join-Path $root 'Siofra.uproject') $Copy -Force
& (Join-Path $Copy 'Scripts\run.ps1') -Target $Target -SkipBuild:$SkipBuild
