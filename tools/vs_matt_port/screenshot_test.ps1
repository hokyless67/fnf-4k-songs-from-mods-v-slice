param(
  [Parameter(Mandatory = $true)][string]$Spec,
  [int]$WaitSec = 40,
  [string]$Out = "shot.png",
  [int]$RunSec = 60,
  [int]$ExtraShots = 0,
  [int]$Interval = 5,
  [switch]$Focus
)
# Launches the debug build with FNF_AUTOSONG and captures *only* the Funkin window
# (via PrintWindow / PW_RENDERFULLCONTENT) so other windows on the desktop don't interfere.
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32Cap {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdcBlt, uint nFlags);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$bin = Join-Path $root "export\debug\windows\bin"
$log = Join-Path $env:TEMP "port\cap_$Out.log"
$env:FNF_AUTOSONG = $Spec
$p = Start-Process -FilePath (Join-Path $bin "Funkin.exe") -WorkingDirectory $bin -RedirectStandardOutput $log -RedirectStandardError "$log.err" -PassThru -NoNewWindow
Start-Sleep -Seconds $WaitSec

function Save-WindowShot([string]$path) {
  $p.Refresh()
  if ($p.HasExited) { Write-Output "process exited"; return $false }
  $hwnd = $p.MainWindowHandle
  if ($hwnd -eq [IntPtr]::Zero) { Write-Output "no main window handle"; return $false }
  $rect = New-Object Win32Cap+RECT
  [Win32Cap]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
  $w = $rect.Right - $rect.Left
  $h = $rect.Bottom - $rect.Top
  if ($w -le 0 -or $h -le 0) { Write-Output "bad window rect"; return $false }
  if ($Focus) {
    [Win32Cap]::SetForegroundWindow($hwnd) | Out-Null
    Start-Sleep -Milliseconds 400
  }
  # Try PrintWindow first (works even when the window is covered by Roblox/browser).
  $bmp = New-Object System.Drawing.Bitmap($w, $h)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  $ok = [Win32Cap]::PrintWindow($hwnd, $hdc, 2)
  $g.ReleaseHdc($hdc)
  $g.Dispose()
  # Detect an all-black capture (some GL surfaces fail PrintWindow).
  $sample = $bmp.GetPixel([int]($w / 2), [int]($h / 2))
  $allBlack = ($ok -eq $false)
  if (-not $allBlack) {
    $nonBlack = 0
    for ($yy = 10; $yy -lt $h; $yy += [Math]::Max(1, [int]($h / 12))) {
      for ($xx = 10; $xx -lt $w; $xx += [Math]::Max(1, [int]($w / 16))) {
        $c = $bmp.GetPixel($xx, $yy)
        if ($c.R -gt 2 -or $c.G -gt 2 -or $c.B -gt 2) { $nonBlack++ }
      }
    }
    if ($nonBlack -eq 0) { $allBlack = $true }
  }
  if ($allBlack -and $Focus) {
    # Fallback: desktop copy of just this window's rect (requires window to be on top).
    $bmp2 = New-Object System.Drawing.Bitmap($w, $h)
    $g2 = [System.Drawing.Graphics]::FromImage($bmp2)
    $g2.CopyFromScreen($rect.Left, $rect.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $g2.Dispose()
    $bmp.Dispose()
    $bmp = $bmp2
    Write-Output "PrintWindow was black; used desktop copy"
  } elseif ($allBlack) {
    Write-Output "WARN: PrintWindow capture looks black (ok=$ok)"
  }
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()
  Write-Output "saved $path (${w}x${h}, PrintWindow=$ok)"
  return $true
}

$outPath = Join-Path (Join-Path $env:TEMP "port") $Out
Save-WindowShot $outPath | Out-Null
for ($i = 1; $i -le $ExtraShots; $i++) {
  Start-Sleep -Seconds $Interval
  if ($p.HasExited) { Write-Output "process exited during extra shot $i"; break }
  $extraPath = [System.IO.Path]::Combine([System.IO.Path]::GetDirectoryName($outPath), [System.IO.Path]::GetFileNameWithoutExtension($Out) + "_$i.png")
  Save-WindowShot $extraPath | Out-Null
}
$remaining = $RunSec - $WaitSec - ($ExtraShots * $Interval)
if ($remaining -gt 0) { Start-Sleep -Seconds $remaining }
if (-not $p.HasExited) { try { $p.Kill() } catch {} }
