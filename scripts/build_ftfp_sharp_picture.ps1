$ErrorActionPreference = "Stop"

# "Sharp Picture.dll", one per game: the Sharp Full Screen Picture (AI 4K Filter) (see
# native/ftfp_fish_sharp_picture and native/ftfp_plant_sharp_picture; the filter is native/common/sharp_picture.h).
# Loader tails. Shipped from assets\fish_tycoon_sharp_picture and assets\plant_tycoon_sharp_picture.
# The shaders (native/common/sharp_picture.hlsl, the Virtual Villagers Fun Patcher's, byte for byte) are compiled
# first with the Windows SDK's fxc into headers the DLLs include (shader model 3, optimised).
# Same toolchain and flags as the other companions: MSVC x86, static CRT, /Brepro for a byte-identical rebuild.
# Re-pin after a rebuild: python -X utf8 scripts/pin_sharp_picture.py

$projectRoot = Split-Path -Parent $PSScriptRoot
$commonRoot = Join-Path $projectRoot "native\common"
$buildRoot = Join-Path $projectRoot "build\ftfp_sharp_picture"
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
# MSVC 14.52.37025, the one installed (14.51 is not)
$vsTools = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.52.37025"
$fxc = Join-Path $sdkRoot "bin\$sdkVersion\x86\fxc.exe"

New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null

foreach ($entry in @(@("vs_quad", "vs_3_0"), @("ed_step1", "ps_3_0"), @("ed_step2", "ps_3_0"),
                     @("fit_rows", "ps_3_0"), @("fit_columns", "ps_3_0"), @("pixel_sharp", "ps_3_0"))) {
    & $fxc /nologo /T $entry[1] /E $entry[0] /O3 `
        /Vn ("g_sp_" + $entry[0]) /Fh (Join-Path $buildRoot ("sharp_picture_" + $entry[0] + ".h")) `
        (Join-Path $commonRoot "sharp_picture.hlsl") | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw ("Shader compilation failed (" + $entry[0] + ").")
    }
}

# The HD renderer's own shaders (native\common\hd\hd_shaders.hlsl, the Virtual Villagers Fun Patcher's, byte for
# byte): hd_<entry>.h, g_hd_<entry>.
foreach ($entry in @(@("vs_draw", "vs_3_0"), @("ps_tex", "ps_3_0"), @("ps_color", "ps_3_0"), @("ps_box", "ps_3_0"),
                     @("ps_tint", "ps_3_0"), @("ps_sdl", "ps_3_0"), @("ps_ex", "ps_3_0"))) {
    & $fxc /nologo /T $entry[1] /E $entry[0] /O3 /Vn ("g_hd_" + $entry[0]) /Fh (Join-Path $buildRoot ("hd_" + $entry[0] + ".h")) `
        (Join-Path $commonRoot "hd\hd_shaders.hlsl") | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw ("Shader compilation failed (hd " + $entry[0] + ").")
    }
}

# This patcher's own (native\common\hd\hd_fp_shaders.hlsl): the game's 1x pictures enlarged.
foreach ($entry in @("ps_soft_tex", "ps_soft_sdl", "ps_soft_ex", "ps_soft_tint")) {
    & $fxc /nologo /T ps_3_0 /E $entry /O3 /Vn ("g_hd_" + $entry) /Fh (Join-Path $buildRoot ("hd_" + $entry + ".h")) `
        (Join-Path $commonRoot "hd\hd_fp_shaders.hlsl") | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw ("Shader compilation failed (hd " + $entry + ").")
    }
}

foreach ($game in @("fish", "plant")) {
    $project = "ftfp_" + $game + "_sharp_picture"
    $nativeRoot = Join-Path $projectRoot ("native\" + $project)
    $outputRoot = Join-Path $projectRoot ("assets\" + $game + "_tycoon_sharp_picture")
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
        /I $buildRoot `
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
        ("/OUT:" + (Join-Path $outputRoot "Sharp Picture.dll")) `
        /RELEASE `
        /SAFESEH:NO `
        kernel32.lib user32.lib
    if ($LASTEXITCODE -ne 0) {
        throw "Sharp Picture.dll ($game) compilation failed."
    }
    Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Sharp Picture.dll") | Format-List
}
