# Compiles Source\Siofra for the editor, which also runs the game (Play.cmd). Needs the Visual Studio 2022 build tools, MSVC 14.38 and Windows SDK 22621.
# Usage: compile.ps1
param([string]$Engine = 'D:\UE_5.6')

$root = Split-Path $PSScriptRoot -Parent
$started = Get-Date
# The build tool asks git which files have changed and falls over names that git puts in quotes, as it does with Chinese ones
$env:GIT_CONFIG_COUNT, $env:GIT_CONFIG_KEY_0, $env:GIT_CONFIG_VALUE_0 = '1', 'core.quotepath', 'false'
$lines = & "$Engine\Engine\Build\BatchFiles\Build.bat" SiofraEditor Win64 Development "-Project=$root\Siofra.uproject" -WaitMutex -NoHotReloadFromIDE
$code = $LASTEXITCODE
$lines | Set-Content (Join-Path $root 'Saved\Logs\compile.log') -Encoding utf8
$lines | Select-String -Pattern 'error', 'warning C', 'Using Visual Studio', 'Result:', 'toolchain' | ForEach-Object { $_.Line } | Select-Object -Unique | Select-Object -First 60
'{0:n0} s, exit code {1}' -f ((Get-Date) - $started).TotalSeconds, $code
exit $code
