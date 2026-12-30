# Compiles fire_sim.cpp and computes the two fires: SourceAssets\generated\fire\T_FlameA/B.tga and T_SpiritA/B.tga. -Scale .5 for a quick look, into Saved\Fire.
param([string[]]$Kinds = @('flame', 'spirit'), [double]$Scale = 1., [switch]$Try)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$work = Join-Path $root 'Intermediate\Fire'
$to = if ($Try) { Join-Path $root 'Saved\Fire' } else { Join-Path $root 'SourceAssets\generated\fire' }
New-Item -ItemType Directory -Force $work, $to | Out-Null
$exe = Join-Path $work 'fire_sim.exe'
$src = Join-Path $PSScriptRoot 'fire_sim.cpp'
if (-not (Test-Path $exe) -or (Get-Item $exe).LastWriteTime -lt (Get-Item $src).LastWriteTime) {
    # The build tools that compile.ps1 needs too; they come without vcvars64.bat, so the folders are named here
    $kit = 'C:\Program Files (x86)\Windows Kits\10'
    $vc = Get-ChildItem 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC', 'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC' -ErrorAction SilentlyContinue |
        Where-Object { Test-Path "$($_.FullName)\bin\Hostx64\x64\cl.exe" } | Select-Object -Last 1
    $sdk = Get-ChildItem "$kit\Include" -ErrorAction SilentlyContinue | Select-Object -Last 1
    if (-not $vc -or -not $sdk) { throw 'Visual Studio 2022 C++ tools or the Windows SDK not found' }
    $env:INCLUDE = "$($vc.FullName)\include;" + (('ucrt', 'um', 'shared' | ForEach-Object { "$($sdk.FullName)\$_" }) -join ';')
    $env:LIB = "$($vc.FullName)\lib\x64;$kit\Lib\$($sdk.Name)\ucrt\x64;$kit\Lib\$($sdk.Name)\um\x64"
    & "$($vc.FullName)\bin\Hostx64\x64\cl.exe" /nologo /std:c++17 /O2 /arch:AVX2 /fp:fast /openmp /EHsc /W3 "/Fo$work\" "/Fe$exe" $src
    if ($LASTEXITCODE) { throw 'fire_sim.cpp did not compile' }
}
$all = foreach ($k in $Kinds) {
    $p = Start-Process $exe -ArgumentList $k, "`"$to`"", $Scale.ToString([Globalization.CultureInfo]::InvariantCulture) -NoNewWindow -PassThru
    $null = $p.Handle  # else its exit code is not kept
    $p.PriorityClass = 'BelowNormal'
    $p
}
foreach ($p in $all) {
    $p.WaitForExit()
    if ($p.ExitCode) { throw 'fire_sim failed' }
}
if ($Try) {  # how much light, and the bright threads, to look at
    foreach ($n in $Kinds | ForEach-Object { (Get-Culture).TextInfo.ToTitleCase($_) + 'A' }) {
        ffmpeg -v error -y -i "$to\T_$n.tga" -filter_complex '[0]crop=iw:ih/2:0:0,format=gbrp,extractplanes=r,scale=1536:-1[a];[0]crop=iw:ih/2:0:0,format=rgba,extractplanes=a,scale=1536:-1[b];[a][b]vstack' "$to\$n.png"
    }
}
