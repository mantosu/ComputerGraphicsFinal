# Download the CC0 Poly Haven assets for the 30 m slice and verify MD5. Verified files are skipped.
# Usage: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Siofra\Scripts\fetch_polyhaven.ps1
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'

$ua = 'asset-catalog-check/1.0'
$root = Join-Path (Split-Path $PSScriptRoot -Parent) 'SourceAssets'
$models = 'coastal_cliff_02', 'mountainside', 'boulder_01', 'rock_moss_set_01', 'rock_moss_set_02', 'fern_02', 'moss_01', 'grass_bermuda_01'
$textures = 'river_small_rocks', 'ganges_river_pebbles', 'brown_mud', 'mossy_rock', 'marble_rock_01'
$maps = 'Diffuse', 'nor_dx', 'Rough', 'AO', 'Displacement'
$script:bytes = 0

function Save-Verified($file, $target) {
    $full = [IO.Path]::GetFullPath($target)
    if (-not $full.StartsWith([IO.Path]::GetFullPath($root) + '\')) { throw "Path escapes SourceAssets: $target" }
    if (([Uri]$file.url).Host -notlike '*.polyhaven.org' -and ([Uri]$file.url).Host -notlike '*.polyhaven.com') { throw "Unexpected host: $($file.url)" }
    New-Item -ItemType Directory -Force (Split-Path $full) | Out-Null
    $ok = { (Test-Path -LiteralPath $full) -and ((Get-FileHash -LiteralPath $full -Algorithm MD5).Hash -eq $file.md5) }
    if (-not (& $ok)) {
        Invoke-WebRequest $file.url -OutFile $full -UserAgent $ua -TimeoutSec 120 -UseBasicParsing
        if (-not (& $ok)) { throw "MD5 mismatch: $full" }
    }
    $script:bytes += (Get-Item -LiteralPath $full).Length
}

foreach ($name in $models) {
    $info = (Invoke-RestMethod "https://api.polyhaven.com/files/$name" -UserAgent $ua -TimeoutSec 15).gltf.'4k'.gltf
    $dir = Join-Path $root "models\$name"
    Save-Verified $info (Join-Path $dir "$name.gltf")
    foreach ($p in $info.include.PSObject.Properties) { Save-Verified $p.Value (Join-Path $dir $p.Name) }
    if ($name -in 'fern_02', 'moss_01', 'grass_bermuda_01') {   # the glTF package leaves the leaf mask out
        $mask = (Invoke-RestMethod "https://api.polyhaven.com/files/$name" -UserAgent $ua -TimeoutSec 15).Alpha.'2k'.jpg
        Save-Verified $mask (Join-Path $dir "textures\${name}_alpha_2k.jpg")
    }
    "OK model   $name"
}
foreach ($name in $textures) {
    $info = Invoke-RestMethod "https://api.polyhaven.com/files/$name" -UserAgent $ua -TimeoutSec 15
    foreach ($m in $maps) { Save-Verified $info.$m.'2k'.jpg (Join-Path $root "textures\$name\${name}_$m.jpg") }
    "OK texture $name"
}
'DONE {0:N0} MB' -f ($script:bytes / 1MB)
