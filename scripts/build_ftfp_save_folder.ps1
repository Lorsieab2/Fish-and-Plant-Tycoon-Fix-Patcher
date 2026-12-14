$ErrorActionPreference = "Stop"

# "FTFP Save Folder.dll": the player's chosen save folder stands in for Documents
# (native/vvfp_save_folder/vvfp_save_folder.c, the Virtual Villagers Fun Patcher's
# source copied byte for byte; only the DLL's file name is FP's). The DLL finds its
# choice file and log beside itself, named after itself:
# "FTFP Save Folder.txt" and "FTFP Save Folder Log.txt".
# Same toolchain and flags as the other companions: MSVC x86, static CRT,
# kernel32 only, /Brepro for a byte-identical rebuild.

$projectRoot = Split-Path -Parent $PSScriptRoot
$nativeRoot = Join-Path $projectRoot "native\vvfp_save_folder"
$outputRoot = Join-Path $projectRoot "assets\save_folder"
$buildRoot = Join-Path $projectRoot "build\ftfp_save_folder"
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
    (Join-Path $nativeRoot "vvfp_save_folder.c") `
    /link `
    /Brepro `
    ("/DEF:" + (Join-Path $nativeRoot "vvfp_save_folder.def")) `
    ("/LIBPATH:" + (Join-Path $vsTools "lib\x86")) `
    ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\um\x86")) `
    ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\ucrt\x86")) `
    ("/IMPLIB:" + (Join-Path $buildRoot "ftfp_save_folder.lib")) `
    ("/OUT:" + (Join-Path $outputRoot "FTFP Save Folder.dll")) `
    /RELEASE `
    /SAFESEH:NO `
    kernel32.lib
if ($LASTEXITCODE -ne 0) {
    throw "FTFP Save Folder.dll compilation failed."
}
Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "FTFP Save Folder.dll") | Format-List
