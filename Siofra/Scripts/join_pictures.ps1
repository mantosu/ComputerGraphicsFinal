# Joins the pictures of the last walk (Saved\Journey\NN_n.png) into sheets: join_pictures.ps1 -Name show\one [-First 0 -Count 8 -Across 2 -Wide 1000]
param([Parameter(Mandatory)][string]$Name, [int]$First = 0, [int]$Count = 8, [int]$Across = 2, [int]$Wide = 1000)
$home_ = Join-Path (Split-Path $PSScriptRoot -Parent) 'Saved\Journey'
$files = Get-ChildItem $home_ -Filter '*.png' -File | Sort-Object { [int]($_.BaseName -split '_')[0] } | Select-Object -Skip $First -First $Count
$list = Join-Path $home_ 'show\list.txt'
$lines = $files | ForEach-Object { "file '$($_.FullName -replace '\\', '/')'`nduration 1" }
[IO.File]::WriteAllText($list, ($lines -join "`n") + "`n")
$down = [math]::Ceiling($files.Count / $Across)
& ffmpeg -v error -y -f concat -safe 0 -i $list -vf "fps=1,scale=${Wide}:-1,tile=${Across}x$down" -frames:v 1 -q:v 3 (Join-Path $home_ "$Name.jpg")
$files.Name -join ' '
