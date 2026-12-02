param(
    [string]$App = "C:\OpenBlend\blender.exe",
    [string]$LogDir = (Join-Path $env:TEMP "openblend_verify")
)

$ErrorActionPreference = "Continue"
$stdout = Join-Path $LogDir "openblend_modes_out.log"
$stderr = Join-Path $LogDir "openblend_modes_err.log"
$test = (Join-Path $PSScriptRoot "test_modes.py")

Get-Process -Name blender -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

Write-Output "=== SHADING / ENGINE SUPPORT ==="
$envInfo = & $App --background --python-expr "import bpy; print('SHADING_ENUM', list(bpy.types.View3DShading.bl_rna.properties['type'].enum_items.keys())); print('ENGINES', list(bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()))" 2>&1
$envInfo | Select-String -Pattern 'SHADING_ENUM|ENGINES' | ForEach-Object { $_.Line }

Write-Output "=== LAUNCH GUI + MODE SWEEP ==="
$p = Start-Process -FilePath $App -ArgumentList "--python", $test -WorkingDirectory "C:\OpenBlend" -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
Start-Sleep -Seconds 7

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class OBWin {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
Add-Type -AssemblyName System.Drawing, System.Windows.Forms

function Save-Region([int]$x, [int]$y, [int]$w, [int]$h, [string]$path) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($x, $y, 0, 0, $bmp.Size)
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}

$proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
if (-not $proc) { Write-Output "CRASHED_BEFORE_WINDOW"; exit 1 }

[OBWin]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null
[OBWin]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1

$rect = New-Object OBWin+RECT
[OBWin]::GetWindowRect($proc.MainWindowHandle, [ref]$rect) | Out-Null
$winW = $rect.Right - $rect.Left
$winH = $rect.Bottom - $rect.Top
Save-Region $rect.Left $rect.Top $winW $winH (Join-Path $LogDir "verified_splash.png")
Write-Output "SPLASH_CAPTURED ${winW}x${winH}"

[System.Windows.Forms.SendKeys]::SendWait("{ESC}")
Start-Sleep -Seconds 2

# Capture the viewport while the test sits in Material Preview / Rendered.
$proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
if ($proc) {
    Start-Sleep -Seconds 4
    $rect = New-Object OBWin+RECT
    [OBWin]::GetWindowRect($proc.MainWindowHandle, [ref]$rect) | Out-Null
    Save-Region $rect.Left $rect.Top ($rect.Right - $rect.Left) ($rect.Bottom - $rect.Top) (Join-Path $LogDir "verified_material.png")
    Write-Output "MATERIAL_SCREENSHOT_SAVED"
    Start-Sleep -Seconds 6
    if (Get-Process -Id $p.Id -ErrorAction SilentlyContinue) {
        $rect = New-Object OBWin+RECT
        [OBWin]::GetWindowRect($proc.MainWindowHandle, [ref]$rect) | Out-Null
        Save-Region $rect.Left $rect.Top ($rect.Right - $rect.Left) ($rect.Bottom - $rect.Top) (Join-Path $LogDir "verified_rendered.png")
        Write-Output "RENDERED_SCREENSHOT_SAVED"
    }
}

$deadline = (Get-Date).AddSeconds(180)
$done = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $stdout) {
        $content = Get-Content $stdout -Raw -ErrorAction SilentlyContinue
        if ($content -match "ALL_MODES_OK") { $done = $true; break }
    }
    if (-not (Get-Process -Id $p.Id -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
}

$proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
if ($proc) {
    Write-Output "ALIVE responding=$($proc.Responding) memoryMB=$([math]::Round($proc.WorkingSet64 / 1MB)) title=$($proc.MainWindowTitle)"
    [OBWin]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null
    Start-Sleep -Seconds 1
    $rect = New-Object OBWin+RECT
    [OBWin]::GetWindowRect($proc.MainWindowHandle, [ref]$rect) | Out-Null
    Save-Region $rect.Left $rect.Top ($rect.Right - $rect.Left) ($rect.Bottom - $rect.Top) (Join-Path $LogDir "verified_app.png")
    $screen = [System.Windows.Forms.SystemInformation]::VirtualScreen
    Save-Region $screen.X $screen.Y $screen.Width $screen.Height (Join-Path $LogDir "verified_screen.png")
    Write-Output "APP_SCREENSHOTS_SAVED"
}
else {
    Write-Output "CRASHED_DURING_MODES"
}

Write-Output "ALL_MODES_OK_SEEN=$done"
Write-Output "=== LOG TAIL ==="
if (Test-Path $stdout) { Get-Content $stdout -Tail 30 }
Write-Output "=== STDERR TAIL ==="
if (Test-Path $stderr) { Get-Content $stderr -Tail 15 }

