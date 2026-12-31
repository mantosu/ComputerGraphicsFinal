# Usage: run.ps1 [-Target blockout|slice|colossus|boss][-Boss Walker|Bearer|Weaver] [-Import] [-SkipBuild] [-SkipShots]
# Generates the level, then renders its Shot_* cameras to Saved\Screenshots.
# -Import first brings SourceAssets (see fetch_polyhaven.ps1) into /Game/PolyHaven; the slice needs that once.
# -Target colossus puts the stone boss into a copy of the finished slice, so build the slice first.
# -Target boss builds the three boss stages; -Boss limits it to one of them.
# -Target dragon builds the round lake behind the cleft, where Aldreth wakes; needs the slice's materials.
# -Target cine builds the waking of Aldreth (twin_rig.py first) and renders it with -Movie Draft (640x360) or Final (1080p)
#   to Saved\Movie; -Range 34-42 renders only those seconds. make_movie.py then turns the frames into a video.
#   The range is written down by the build: with -SkipBuild the one of the last build holds, whatever is given here.
param([ValidateSet('blockout', 'slice', 'colossus', 'dragon', 'cine', 'boss')][string]$Target = 'blockout', [switch]$Import,
      [ValidateSet('', 'Walker', 'Bearer', 'Weaver')][string]$Boss = '',
      [ValidateSet('Draft', 'Final')][string]$Movie = 'Draft', [string]$Range = '',
      [switch]$SkipBuild, [switch]$SkipShots, [string]$Engine = 'D:\UE_5.6')

$root = Split-Path $PSScriptRoot -Parent
$project = Join-Path $root 'Siofra.uproject'
$scripts = $PSScriptRoot -replace '\\', '/'
$exe = Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$common = "`"$project`" -unattended -nosplash -nop4 -nosound " +
          "-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=6"
$env:SIOFRA_BOSS = $Boss
$env:SIOFRA_RANGE = $Range
$maps = switch ($Target) {
    'slice' { '/Game/Maps/L_SiofraSlice' }
    'colossus' { '/Game/Maps/L_SiofraBoss' }
    'dragon' { '/Game/Maps/L_SiofraLake' }
    'boss' { @('Walker', 'Bearer', 'Weaver') | Where-Object { -not $Boss -or $_ -eq $Boss } | ForEach-Object { "/Game/Maps/L_Boss_$_" } }
    default { '/Game/Maps/L_SiofraBlockout' }
}

function Invoke-Editor([string]$Name, [string]$Arguments, [int]$Minutes, [string]$Marker) {
    $log = Join-Path $root "Saved\Logs\$Name.log"
    if (Test-Path $log) { Remove-Item $log -Confirm:$false }
    $started = Get-Date
    $p = Start-Process $exe -ArgumentList "$common $Arguments -log=$Name.log" -PassThru -WindowStyle Hidden
    if (-not $p.WaitForExit($Minutes * 60000)) {
        & taskkill.exe /PID $p.Id /T /F | Out-Null   # only the editor started above and its workers
        Write-Output "$Name timed out after $Minutes min"
    }
    Write-Output ("{0}: {1:n0} s" -f $Name, ((Get-Date) - $started).TotalSeconds)
    if (-not (Test-Path $log)) { Write-Output "$Name produced no log"; exit 1 }
    Select-String $log -CaseSensitive -Pattern 'SIOFRA', 'LogPython: Error', 'LogPython: Warning', 'Unhandled Exception', 'Failed to compile Material', 'LogMaterial: Error', '\(Node Custom\)' |
        ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Select-Object -Unique | Select-Object -First 120
    if (-not (Select-String $log -Pattern $Marker -SimpleMatch -Quiet)) { Write-Output "$Name FAILED"; exit 1 }
}

if ($Import) {
    Invoke-Editor 'import' "-RenderOffscreen -ExecutePythonScript=`"$scripts/import_polyhaven.py`"" 9 'SIOFRA import finished'
}
if (-not $SkipBuild) {
    Invoke-Editor 'build' "-RenderOffscreen -ExecutePythonScript=`"$scripts/build_$Target.py`"" 9 "SIOFRA $Target saved"
}
if ($Target -eq 'cine') {
    if (-not $SkipShots) {
        $size = if ($Movie -eq 'Final') { '-ResX=1920 -ResY=1080' } else { '-ResX=640 -ResY=360' }
        Invoke-Editor 'movie' ("/Game/Maps/L_AldrethWakes -game -LevelSequence=/Game/Cine/LS_AldrethWakes.LS_AldrethWakes " +
            "-MoviePipelineConfig=/Game/Cine/MRQ_$Movie.MRQ_$Movie -RenderOffscreen -windowed $size -notexturestreaming") 90 'Movie Pipeline completed'
        $made = @(Get-ChildItem (Join-Path $root "Saved\Movie\$Movie") -Filter 'f.*')
        Write-Output "$($made.Count) frames in Saved\Movie\$Movie"
    }
    exit 0
}
if (-not $SkipShots) {
    $env:SIOFRA_MAP = $maps -join ','
    Invoke-Editor 'shoot' "-RenderOffscreen -ExecCmds=`"py $scripts/shoot.py`"" 9 'SIOFRA all shots done'
    Get-ChildItem (Join-Path $root 'Saved\Screenshots') -Recurse -Filter '*.png' |
        ForEach-Object { '{0}  {1:n0} KB  {2}' -f $_.FullName, ($_.Length / 1KB), $_.LastWriteTime }
}
