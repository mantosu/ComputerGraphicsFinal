# Packs the game so that it runs on a computer without Unreal: Game\Windows\Siofra.exe, which Play.cmd starts. What goes in stands in Config\DefaultGame.ini.
# Usage: package.ps1 [-Minutes 150] [-Zip]      -Zip: also Saved\Siofra-Windows.zip, to be unpacked beside Play.cmd
param([int]$Minutes = 150, [switch]$Zip, [string]$Engine = 'D:\UE_5.6')

$me = [Diagnostics.Process]::GetCurrentProcess()   # the engine inherits both of these
$me.ProcessorAffinity = [IntPtr]0x00FF
$me.PriorityClass = 'BelowNormal'
$root = Split-Path $PSScriptRoot -Parent
$log = Join-Path $root 'Saved\Logs\package.log'
$game = Join-Path $root 'Game'
# See compile.ps1: git puts Chinese names in quotes
$env:GIT_CONFIG_COUNT, $env:GIT_CONFIG_KEY_0, $env:GIT_CONFIG_VALUE_0 = '1', 'core.quotepath', 'false'
$started = Get-Date
$p = Start-Process cmd.exe -PassThru -WindowStyle Hidden -ArgumentList (
    "/c `"`"$Engine\Engine\Build\BatchFiles\RunUAT.bat`" BuildCookRun -project=`"$root\Siofra.uproject`" -platform=Win64 -clientconfig=Development " +
    "-build -cook -stage -pak -iostore -compressed -prereqs -nodebuginfo -archive -archivedirectory=`"$game`" -nop4 -unattended -utf8output > `"$log`" 2>&1`"")
$null = $p.Handle   # or the exit code is lost
if (-not $p.WaitForExit($Minutes * 60000)) {
    & taskkill.exe /PID $p.Id /T /F | Out-Null   # only what was started above
    Write-Output "timed out after $Minutes min"
}
'{0:n0} min, exit code {1}' -f ((Get-Date) - $started).TotalMinutes, $p.ExitCode
Select-String $log -Pattern 'error', 'BUILD SUCCESSFUL', 'BUILD FAILED', 'Failed to compile', 'AutomationTool exiting' |
    ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Select-Object -Unique | Select-Object -First 60
if ($p.ExitCode -ne 0) { exit 1 }
$size = (Get-ChildItem $game -Recurse -File | Measure-Object Length -Sum).Sum
'{0}: {1:n2} GB' -f $game, ($size / 1GB)
if ($Zip) {
    $to = Join-Path $root 'Saved\Siofra-Windows.zip'
    if (Test-Path $to) { Remove-Item $to -Confirm:$false }
    & tar.exe -a -c -f $to --exclude 'Game/Windows/Siofra/Saved' --exclude 'Game/Windows/Engine/Saved' -C $root Game   # the saved games and logs of whoever has played it here stay here
    '{0}: {1:n2} GB' -f $to, ((Get-Item $to).Length / 1GB)
}
