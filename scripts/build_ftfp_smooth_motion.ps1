$ErrorActionPreference = "Stop"

# "Smooth Motion.dll", one per game: Smooth Motion (60 fps), an in-between frame with every moving picture drawn
# halfway (see native/ftfp_fish_smooth_motion and native/ftfp_plant_smooth_motion; the shared part is
# native/common/smooth_motion.h). A loader tail (after Sharp Picture.dll, so after Upscaled Art.dll too), shipped
# from assets\fish_tycoon_smooth_motion and assets\plant_tycoon_smooth_motion.
# Same toolchain and flags as the other companions: MSVC x86, static CRT, /Brepro for a byte-identical rebuild.

$projectRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $projectRoot "build\ftfp_smooth_motion"
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
$msvcRoot = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC"
$vsTools = Get-ChildItem -Directory $msvcRoot | Sort-Object Name -Descending |
    Where-Object { Test-Path (Join-Path $_.FullName "bin\Hostx64\x86\cl.exe") } | Select-Object -First 1
if ($null -eq $vsTools) {
    throw "No MSVC with cl.exe under $msvcRoot."
}
$vsTools = $vsTools.FullName

foreach ($game in @("fish", "plant")) {
    $project = "ftfp_" + $game + "_smooth_motion"
    $nativeRoot = Join-Path $projectRoot ("native\" + $project)
    $outputRoot = Join-Path $projectRoot ("assets\" + $game + "_tycoon_smooth_motion")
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
        ("/Fo" + $objRoot + "\\") `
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
        ("/OUT:" + (Join-Path $outputRoot "Smooth Motion.dll")) `
        /RELEASE `
        /SAFESEH:NO `
        kernel32.lib
    if ($LASTEXITCODE -ne 0) {
        throw "Smooth Motion.dll ($game) compilation failed."
    }
    Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Smooth Motion.dll") | Format-List
}
