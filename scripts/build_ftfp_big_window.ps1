$ErrorActionPreference = "Stop"

# "Big Window.dll", one per game: Big Window (1024x768) (see native/ftfp_fish_big_window and
# native/ftfp_plant_big_window; the sizing is native/common/big_window.h). Loader tails.
# Shipped from assets\fish_tycoon_big_window and assets\plant_tycoon_big_window.
# Same toolchain and flags as the other companions: MSVC x86, static CRT, /Brepro for a byte-identical rebuild.

$projectRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $projectRoot "build\ftfp_big_window"
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
$vsTools = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.51.36231"

New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null

foreach ($game in @("fish", "plant")) {
    $project = "ftfp_" + $game + "_big_window"
    $nativeRoot = Join-Path $projectRoot ("native\" + $project)
    $outputRoot = Join-Path $projectRoot ("assets\" + $game + "_tycoon_big_window")
    $objRoot = Join-Path $buildRoot $game
    New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
    New-Item -ItemType Directory -Path $objRoot -Force | Out-Null
    & (Join-Path $vsTools "bin\Hostx64\x86\cl.exe") `
        /nologo `
        /LD `
        /O2 `
        /MT `
        /W4 `
        /WX `
        /GS- `
        /Brepro `
        ("/Fo" + $objRoot + "\") `
        /I (Join-Path $vsTools "include") `
        /I (Join-Path $sdkRoot "Include\$sdkVersion\um") `
        /I (Join-Path $sdkRoot "Include\$sdkVersion\shared") `
        /I (Join-Path $sdkRoot "Include\$sdkVersion\ucrt") `
        (Join-Path $nativeRoot ($project + ".c")) `
        /link `
        /Brepro `
        ("/DEF:" + (Join-Path $nativeRoot ($project + ".def"))) `
        ("/LIBPATH:" + (Join-Path $vsTools "lib\x86")) `
        ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\um\x86")) `
        ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\ucrt\x86")) `
        ("/IMPLIB:" + (Join-Path $objRoot ($project + ".lib"))) `
        ("/OUT:" + (Join-Path $outputRoot "Big Window.dll")) `
        /RELEASE `
        /SAFESEH:NO `
        kernel32.lib user32.lib
    if ($LASTEXITCODE -ne 0) {
        throw "Big Window.dll ($game) compilation failed."
    }
    Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Big Window.dll") | Format-List
}
