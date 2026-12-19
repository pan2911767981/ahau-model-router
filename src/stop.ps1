$ErrorActionPreference = 'SilentlyContinue'
$kit = Split-Path -Parent $PSScriptRoot
$procs = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'node.exe' -and $_.CommandLine -like "*$kit*" }
if ($procs) {
  foreach ($p in @($procs)) { Stop-Process -Id $p.ProcessId -Force }
  Write-Output ("stopped " + @($procs).Count + " process(es)")
} else {
  Write-Output "model-router is not running"
}
exit 0
