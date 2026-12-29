# Runs one Python script inside Unreal without rendering anything: no window, no graphics card, half of the cores.
# Usage: ue_tool.ps1 export_stag.py -Marker 'SIOFRA stag exported' [-Minutes 9]
param([Parameter(Mandatory)][string]$Script, [Parameter(Mandatory)][string]$Marker, [int]$Minutes = 9, [string]$Engine = 'D:\UE_5.6')

$me = [Diagnostics.Process]::GetCurrentProcess()   # the editor inherits both of these
$me.ProcessorAffinity = [IntPtr]0x00FF
$me.PriorityClass = 'BelowNormal'
$root = Split-Path $PSScriptRoot -Parent
$name = [IO.Path]::GetFileNameWithoutExtension($Script)
$log = Join-Path $root "Saved\Logs\$name.log"
if (Test-Path $log) { Remove-Item $log -Confirm:$false }
$path = (Join-Path $PSScriptRoot $Script) -replace '\\', '/'
$started = Get-Date
$p = Start-Process (Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe') -PassThru -WindowStyle Hidden -ArgumentList (
    "`"$root\Siofra.uproject`" -run=pythonscript -script=`"$path`" -EnablePlugins=GeometryScripting -nullrhi -unattended -nosplash -nop4 -nosound -log=$name.log")
if (-not $p.WaitForExit($Minutes * 60000)) {
    & taskkill.exe /PID $p.Id /T /F | Out-Null   # only the editor started above and its workers
    Write-Output "$name timed out after $Minutes min"
}
Write-Output ('{0}: {1:n0} s' -f $name, ((Get-Date) - $started).TotalSeconds)
if (-not (Test-Path $log)) { Write-Output "$name produced no log"; exit 1 }
Select-String $log -CaseSensitive -Pattern 'SIOFRA', 'LogPython: Error', 'LogPython: Warning', 'Unhandled Exception', 'Fatal error' |
    ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Select-Object -Unique | Select-Object -First 80
if (-not (Select-String $log -Pattern $Marker -SimpleMatch -Quiet)) { Write-Output "$name FAILED"; exit 1 }
