$ErrorActionPreference = "Stop"

# "Maximizable Window.dll": Fish Tycoon's window can be maximized and resized
# in windowed mode (see native/ftfp_fish_window/ftfp_fish_window.c).
# Shipped from assets\fish_tycoon_window; pin it with scripts/pin_fish_window.py.
# Same toolchain and flags as the other companions (and tests/store_emulator.py):
# MSVC x86, static CRT, /Brepro for a byte-identical rebuild. gdi32 comes from
# the source's #pragma comment(lib).

$projectRoot = Split-Path -Parent $PSScriptRoot
$nativeRoot = Join-Path $projectRoot "native\ftfp_fish_window"
$outputRoot = Join-Path $projectRoot "assets\fish_tycoon_window"
$buildRoot = Join-Path $projectRoot "build\ftfp_fish_window"
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
$vsTools = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.52.37025"

New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null

& (Join-Path $vsTools "bin\Hostx64\x86\cl.exe") `
    /nologo `
    /LD `
    /O2 `
    /MT `
    /W4 `
    /WX `
    /GS- `
    /Brepro `
    ("/Fo" + $buildRoot + "\\") `
    /I (Join-Path $vsTools "include") `
    /I (Join-Path $sdkRoot "Include\$sdkVersion\um") `
    /I (Join-Path $sdkRoot "Include\$sdkVersion\shared") `
    /I (Join-Path $sdkRoot "Include\$sdkVersion\ucrt") `
    (Join-Path $nativeRoot "ftfp_fish_window.c") `
    /link `
    /Brepro `
    ("/DEF:" + (Join-Path $nativeRoot "ftfp_fish_window.def")) `
    ("/LIBPATH:" + (Join-Path $vsTools "lib\x86")) `
    ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\um\x86")) `
    ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\ucrt\x86")) `
    ("/IMPLIB:" + (Join-Path $buildRoot "ftfp_fish_window.lib")) `
    ("/OUT:" + (Join-Path $outputRoot "Maximizable Window.dll")) `
    /RELEASE `
    /SAFESEH:NO `
    kernel32.lib `
    user32.lib
if ($LASTEXITCODE -ne 0) {
    throw "Maximizable Window.dll compilation failed."
}
Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Maximizable Window.dll") | Format-List
