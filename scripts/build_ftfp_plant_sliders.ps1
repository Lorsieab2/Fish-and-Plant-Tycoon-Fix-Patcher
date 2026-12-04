$ErrorActionPreference = "Stop"

# "Difficulty Sliders.dll" for Plant Tycoon: the Difficulty Sliders
# (see native/ftfp_plant_sliders/ftfp_plant_sliders.c). A loader tail.
# Shipped from assets\plant_tycoon_sliders; pin it with scripts/pin_sliders.py.
# Same toolchain and flags as the other companions (and tests/store_emulator.py):
# MSVC x86, static CRT, /Brepro for a byte-identical rebuild.

$projectRoot = Split-Path -Parent $PSScriptRoot
$nativeRoot = Join-Path $projectRoot "native\ftfp_plant_sliders"
$outputRoot = Join-Path $projectRoot "assets\plant_tycoon_sliders"
$buildRoot = Join-Path $projectRoot "build\ftfp_plant_sliders"
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
$vsTools = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.51.36231"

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
    ("/Fo" + $buildRoot + "\") `
    /I (Join-Path $vsTools "include") `
    /I (Join-Path $sdkRoot "Include\$sdkVersion\um") `
    /I (Join-Path $sdkRoot "Include\$sdkVersion\shared") `
    /I (Join-Path $sdkRoot "Include\$sdkVersion\ucrt") `
    (Join-Path $nativeRoot "ftfp_plant_sliders.c") `
    /link `
    /Brepro `
    ("/DEF:" + (Join-Path $nativeRoot "ftfp_plant_sliders.def")) `
    ("/LIBPATH:" + (Join-Path $vsTools "lib\x86")) `
    ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\um\x86")) `
    ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\ucrt\x86")) `
    ("/IMPLIB:" + (Join-Path $buildRoot "ftfp_plant_sliders.lib")) `
    ("/OUT:" + (Join-Path $outputRoot "Difficulty Sliders.dll")) `
    /RELEASE `
    /SAFESEH:NO `
    kernel32.lib `
    user32.lib
if ($LASTEXITCODE -ne 0) {
    throw "Difficulty Sliders.dll compilation failed."
}
Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Difficulty Sliders.dll") | Format-List
