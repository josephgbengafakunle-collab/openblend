param(
    [string]$Source = "C:\obuild\build_windows_Full_x64_vc17_Release",
    [string]$Target = "C:\OpenBlend",
    [string]$Theme = (Join-Path $PSScriptRoot "openblend_theme.py"),
    [string]$Icon = (Join-Path $PSScriptRoot "..\openblend.ico")
)

$ErrorActionPreference = "Stop"
$cmake = "C:\obuild\tools\cmake-3.31.5-windows-x86_64\bin\cmake.exe"

if (-not (Test-Path $Theme)) { throw "Theme script not found: $Theme" }
if (-not (Test-Path $Icon)) { throw "Icon not found: $Icon" }

if (-not (Test-Path (Join-Path $Source "bin\blender.exe"))) {
    throw "Built blender.exe not found in $Source\bin"
}

Get-Process -Name blender, openblend -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

Push-Location $Source
try {
    & $cmake "-DCMAKE_INSTALL_PREFIX=$Target" -P cmake_install.cmake
    if ($LASTEXITCODE -ne 0) { throw "cmake install failed: $LASTEXITCODE" }
}
finally {
    Pop-Location
}

# Portable folder keeps all user data beside the app and away from installed Blender.
New-Item -ItemType Directory -Force -Path (Join-Path $Target "portable") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Target "portable\config") | Out-Null
Copy-Item $theme (Join-Path $Target "5.1\scripts\startup\openblend_theme.py") -Force
Copy-Item $icon (Join-Path $Target "openblend.ico") -Force

# Install the Blender-side MCP bridge as an add-on. The user still sets its
# "OpenBlend root" preference to the folder that contains mcp_server/ and providers/.
$extensionSource = Join-Path $PSScriptRoot "..\blender_extension"
$addonTarget = Join-Path $Target "portable\scripts\addons\openblend"
if (Test-Path $extensionSource) {
    New-Item -ItemType Directory -Force -Path $addonTarget | Out-Null
    Copy-Item -Path (Join-Path $extensionSource "*") -Destination $addonTarget -Recurse -Force
}

# Blender's Windows build marks blender.exe as a console-subsystem binary, so
# Windows opens a PowerShell/terminal window on every launch. Switch the PE
# subsystem to GUI (2) so OpenBlend starts as a normal GUI app. Keep a backup.
$appExe = Join-Path $Target "blender.exe"
if (Test-Path $appExe) {
    $bytes = [IO.File]::ReadAllBytes($appExe)
    $peOffset = [BitConverter]::ToInt32($bytes, 0x3C)
    if ($bytes[$peOffset] -eq 0x50 -and $bytes[$peOffset + 1] -eq 0x45) {
        $subsystemOffset = $peOffset + 24 + 68
        if ([BitConverter]::ToUInt16($bytes, $subsystemOffset) -ne 2) {
            Copy-Item $appExe "$appExe.bak-console" -Force
            [BitConverter]::GetBytes([UInt16]2).CopyTo($bytes, $subsystemOffset)
            [IO.File]::WriteAllBytes($appExe, $bytes)
            Write-Output "PATCHED blender.exe subsystem to GUI (no console window)"
        }
    }
}

$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "OpenBlend.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = Join-Path $Target "blender.exe"
$shortcut.WorkingDirectory = $Target
$shortcut.Description = "OpenBlend - lightweight 3D creation"
$shortcut.IconLocation = (Join-Path $Target "openblend.ico") + ",0"
$shortcut.Save()

# Start Menu shortcut so OpenBlend is searchable and launchable there too.
$startDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
New-Item -ItemType Directory -Force -Path $startDir | Out-Null
$startShortcut = $shell.CreateShortcut((Join-Path $startDir "OpenBlend.lnk"))
$startShortcut.TargetPath = $shortcut.TargetPath
$startShortcut.WorkingDirectory = $shortcut.WorkingDirectory
$startShortcut.Description = $shortcut.Description
$startShortcut.IconLocation = $shortcut.IconLocation
$startShortcut.Save()

# Register .blend for the current user so the file icon and double-click use OpenBlend.
$exe = Join-Path $Target "blender.exe"
$ico = Join-Path $Target "openblend.ico"
$classes = "HKCU:\Software\Classes"

New-Item -Path "$classes\.blend" -Force | Out-Null
Set-Item -Path "$classes\.blend" -Value "OpenBlend.blend"
New-Item -Path "$classes\OpenBlend.blend" -Force | Out-Null
Set-Item -Path "$classes\OpenBlend.blend" -Value "OpenBlend 3D File"
New-Item -Path "$classes\OpenBlend.blend\DefaultIcon" -Force | Out-Null
Set-Item -Path "$classes\OpenBlend.blend\DefaultIcon" -Value "`"$ico`",0"
New-Item -Path "$classes\OpenBlend.blend\shell\open\command" -Force | Out-Null
Set-Item -Path "$classes\OpenBlend.blend\shell\open\command" -Value "`"$exe`" `"%1`""

# Friendly "Open with" entry.
New-Item -Path "$classes\Applications\blender.exe" -Force | Out-Null
Set-Item -Path "$classes\Applications\blender.exe" -Value "OpenBlend"
New-Item -Path "$classes\Applications\blender.exe\DefaultIcon" -Force | Out-Null
Set-Item -Path "$classes\Applications\blender.exe\DefaultIcon" -Value "`"$ico`",0"
New-Item -Path "$classes\Applications\blender.exe\shell\open\command" -Force | Out-Null
Set-Item -Path "$classes\Applications\blender.exe\shell\open\command" -Value "`"$exe`" `"%1`""
New-Item -Path "$classes\Applications\blender.exe\SupportedTypes" -Force | Out-Null
New-ItemProperty -Path "$classes\Applications\blender.exe\SupportedTypes" -Name ".blend" -Value "" -PropertyType String -Force | Out-Null

& ie4uinit.exe -ClearIconCache
& ie4uinit.exe -show
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class OpenBlendShell {
  [DllImport("shell32.dll")] public static extern void SHChangeNotify(int e, uint f, IntPtr i1, IntPtr i2);
}
"@
[OpenBlendShell]::SHChangeNotify(0x08000000, 0, [IntPtr]::Zero, [IntPtr]::Zero)

Write-Output "INSTALLED $Target"
Write-Output "SHORTCUT $shortcutPath"
