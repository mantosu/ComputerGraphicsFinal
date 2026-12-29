# Renders a film of the stag to Saved\Movie\<Film>, on the graphics card but with half of the cores and in the background.
# Usage: shoot_stag.ps1 [-Film Stag|Ancestor|AncestorRoad|AncestorGate] [-Preset Draft] [-Minutes 8]
# Stag is made by build_stag.py, Ancestor by build_ancestor.py, the other two by build_ancestor_road.py
# -Preset: other settings for the same film: Draft is small and quick, 4K_1 to 4K_3 come from build_4k.py; pictures go to Saved\Movie\<Film><Preset>
param([ValidateSet('Stag', 'Ancestor', 'AncestorRoad', 'AncestorGate')][string]$Film = 'Stag', [string]$Preset = '', [int]$Minutes = 8, [string]$Engine = 'D:\UE_5.6')

$me = [Diagnostics.Process]::GetCurrentProcess()   # the editor inherits both of these
$me.ProcessorAffinity = [IntPtr]0x00FF
$me.PriorityClass = 'BelowNormal'
$root = Split-Path $PSScriptRoot -Parent
$log = Join-Path $root 'Saved\Logs\stag_movie.log'
$frames = Join-Path $root "Saved\Movie\$Film$Preset"
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\gpu_watch.ps1`" -Of $PID"
if (Test-Path $log) { Remove-Item $log -Confirm:$false }
if (Test-Path $frames) { Get-ChildItem $frames -Filter 'f.*' | Where-Object { $_.Extension -in '.jpeg', '.png' } | Remove-Item -Confirm:$false }
$started = Get-Date
$p = Start-Process (Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe') -PassThru -WindowStyle Hidden -ArgumentList (
    "`"$root\Siofra.uproject`" /Game/Maps/L_Siofra$Film -game -LevelSequence=/Game/Stag/LS_$Film.LS_$Film -MoviePipelineConfig=/Game/Stag/MRQ_$Film$Preset.MRQ_$Film$Preset " +
    "-RenderOffscreen -windowed -ResX=1280 -ResY=720 -notexturestreaming -unattended -nosplash -nop4 -nosound " +
    "-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=6 -log=stag_movie.log")
if (-not $p.WaitForExit($Minutes * 60000)) {
    & taskkill.exe /PID $p.Id /T /F | Out-Null   # only the editor started above and its workers
    Write-Output "timed out after $Minutes min"
}
Write-Output ('{0:n0} s, {1} frames' -f ((Get-Date) - $started).TotalSeconds, @(Get-ChildItem $frames -Filter 'f.*' -ErrorAction SilentlyContinue).Count)
Select-String $log -CaseSensitive -Pattern 'Unhandled Exception', 'Fatal error', 'Failed to compile Material', 'LogMaterial: Error', 'LogMovieRenderPipeline: (Error|Warning)', 'Movie Pipeline completed' |
    ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Select-Object -Unique | Select-Object -First 30
