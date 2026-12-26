param(
  [Parameter(Mandatory = $true)][string]$Spec,
  [int]$WaitSec = 75,
  [string]$Tag = "run"
)
# Local debug launcher for the port. Uses the temporary FNF_AUTOSONG hook in InitState.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$bin = Join-Path $root "export\debug\windows\bin"
$log = Join-Path $env:TEMP "port\$Tag.log"
$err = Join-Path $env:TEMP "port\$Tag.err"
if (Test-Path $log) { Remove-Item $log -Force }
$env:FNF_AUTOSONG = $Spec
$p = Start-Process -FilePath (Join-Path $bin "Funkin.exe") -WorkingDirectory $bin -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -NoNewWindow
if (-not $p.WaitForExit($WaitSec * 1000)) {
  Write-Output "TIMEOUT after $WaitSec sec - killing"
  try { $p.Kill() } catch {}
} else {
  Write-Output "exited with code $($p.ExitCode)"
}
if (Test-Path $log) {
  $lines = Get-Content $log | ForEach-Object { $_ -replace "`e\[[0-9;]*m", "" }
  $pat = "AUTOPLAY|ERROR|Exception|WARN|Script threw|Could not construct|hscriptClass|Invalid |Failed|not found|not exist|missing|Scripted class|Successfully created scripted|Parsing \d+|Loading|Loaded|Stage|Character|Song|playlist|botplay|BotPlay|Assert|Null Object|crash|Uncaught"
  $filtered = $lines | Where-Object {
    $_ -match $pat -and $_ -notmatch "has already been imported|missing an icon|^\s*\* |PRELOADER|warning C|^\s*\d+ \|" -and $_.Trim() -ne ""
  }
  Write-Output "=== filtered (last 60) ==="
  $filtered | Select-Object -Last 60
  Write-Output "=== tail (last 12) ==="
  $lines | Where-Object { $_.Trim() -ne "" -and $_ -notmatch "^\s*\d+ \|" -and $_ -notmatch "warning C" } | Select-Object -Last 12
}
