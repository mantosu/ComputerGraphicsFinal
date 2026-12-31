# Decode the Poly Haven displacement maps to raw 1024x1024 8-bit files that slice_mesh.py can read.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$src = Join-Path (Split-Path $PSScriptRoot -Parent) 'SourceAssets'
$out = Join-Path $src 'heights'
New-Item -ItemType Directory -Force $out | Out-Null
$n = 1024
foreach ($name in 'ganges_river_pebbles', 'river_small_rocks', 'brown_mud', 'mossy_rock') {
    $jpg = [Drawing.Image]::FromFile((Join-Path $src "textures\$name\${name}_Displacement.jpg"))
    $bmp = New-Object Drawing.Bitmap $n, $n, ([Drawing.Imaging.PixelFormat]::Format32bppRgb)
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'HighQuality'
    $g.DrawImage($jpg, 0, 0, $n, $n)
    $rect = New-Object Drawing.Rectangle 0, 0, $n, $n
    $data = $bmp.LockBits($rect, 'ReadOnly', $bmp.PixelFormat)
    $px = New-Object int[] ($n * $n)
    [Runtime.InteropServices.Marshal]::Copy($data.Scan0, $px, 0, $px.Length)
    $bmp.UnlockBits($data)
    $raw = New-Object byte[] ($n * $n)
    for ($i = 0; $i -lt $px.Length; $i++) { $raw[$i] = $px[$i] -band 255 }
    [IO.File]::WriteAllBytes((Join-Path $out "$name.raw"), $raw)
    $g.Dispose(); $bmp.Dispose(); $jpg.Dispose()
    "$name min=$(($raw | Measure-Object -Minimum).Minimum) max=$(($raw | Measure-Object -Maximum).Maximum)"
}
