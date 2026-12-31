# Writes the graphics card's temperature, power, load and memory to a file every two seconds for as long as another process lives.
# Every line goes to the disk at once: if the computer restarts, the last one shows how things stood.
# Usage: gpu_watch.ps1 -Of <process id> [-To Saved\Logs\gpu.csv]
param([Parameter(Mandatory)][int]$Of, [string]$To = '')
if (-not $To) { $To = Join-Path (Split-Path $PSScriptRoot -Parent) 'Saved\Logs\gpu.csv' }  # not as a default above: started with -File, Windows PowerShell does not know $PSScriptRoot there yet

$file = New-Object System.IO.FileStream($To, 'Create', 'Write', 'ReadWrite', 4096, 'WriteThrough')
$out = New-Object System.IO.StreamWriter($file)
$out.WriteLine('time, C, W, load %, card MB, free memory MB')
while (Get-Process -Id $Of -ErrorAction SilentlyContinue) {
    $card = & nvidia-smi --query-gpu=temperature.gpu,power.draw,utilization.gpu,memory.used --format=csv,noheader,nounits
    $free = [int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024)
    $out.WriteLine(('{0:HH:mm:ss}, {1}, {2}' -f (Get-Date), $card, $free))
    $out.Flush()
    $file.Flush($true)
    Start-Sleep 2
}
$out.Close()
