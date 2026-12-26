param()
# Reads tests from env MATRIX_TESTS: "spec|WaitSec|Out|RunSec|ExtraShots|Interval@@..."
$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$tests = ($env:MATRIX_TESTS -split '@@')
foreach ($t in $tests) {
  if (-not $t.Trim()) { continue }
  $p = $t -split '\|'
  $spec = $p[0]; $wait = [int]$p[1]; $out = $p[2]; $run = [int]$p[3]; $extra = [int]$p[4]; $interval = [int]$p[5]
  Write-Output "=== RUN $out spec=$spec ==="
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $base "screenshot_test.ps1") -Spec $spec -WaitSec $wait -Out $out -RunSec $run -ExtraShots $extra -Interval $interval | Out-Null
  $log = Join-Path $env:TEMP ("port\cap_" + $out + ".log")
  $lines = @()
  if (Test-Path $log) { $lines = Get-Content $log | ForEach-Object { $_ -replace "`e\[[0-9;]*m","" } }
  $autoplay = ($lines | Where-Object { $_ -match "hscriptClass|HXScript|HScript|AUTOPLAY|started song|Script threw|Null Object|Invalid|not found|Exception" } | Select-Object -Last 8) -join "`n"
  Write-Output "elapsed=$([int]$sw.Elapsed.TotalSeconds)s loglines=$($lines.Count)"
  if ($autoplay) { Write-Output $autoplay }
}
Write-Output "MATRIX DONE"
