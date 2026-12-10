$ErrorActionPreference = "Stop"

# "Upscaled Art.dll", one per game: the Upscaled Art picture style (see native/ftfp_fish_upscaled_art and
# native/ftfp_plant_upscaled_art; the shared drawing and showing is native/common/upscaled_art.h).
# Started by Sharp Picture.dll (not a loader tail of its own). Shipped beside Sharp Picture.dll from assets\fish_tycoon_sharp_picture and assets\plant_tycoon_sharp_picture (it starts them) (the art
# itself: assets\<game>_tycoon_upscaled_art, copied to "<Game> Fix Patcher DLLs\Upscaled Art\").
# The shaders (native/common/upscaled_art.hlsl) are compiled first with the Windows SDK's fxc into headers the DLLs
# include (shader model 3, optimised).
# Same toolchain and flags as the other companions: MSVC x86, static CRT, /Brepro for a byte-identical rebuild.

$projectRoot = Split-Path -Parent $PSScriptRoot
$commonRoot = Join-Path $projectRoot "native\common"
$buildRoot = Join-Path $projectRoot "build\ftfp_upscaled_art"
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
$msvcRoot = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC"
$vsTools = Get-ChildItem -Directory $msvcRoot | Sort-Object Name -Descending |
    Where-Object { Test-Path (Join-Path $_.FullName "bin\Hostx64\x86\cl.exe") } | Select-Object -First 1
if ($null -eq $vsTools) {
    throw "No MSVC with cl.exe under $msvcRoot."
}
$vsTools = $vsTools.FullName
$fxc = Join-Path $sdkRoot "bin\$sdkVersion\x86\fxc.exe"

New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null

# (entry, profile, header, file): the edge-directed 2x steps are the AI 4K style's own (sharp_picture.hlsl)
foreach ($entry in @(@("vs_quad", "vs_3_0", "vs", "upscaled_art"), @("fit_rows", "ps_3_0", "rows", "upscaled_art"),
                     @("fit_columns", "ps_3_0", "columns", "upscaled_art"),
                     @("vs_draw", "vs_3_0", "vs_draw", "upscaled_art"),
                     @("draw_blend", "ps_3_0", "draw_blend", "upscaled_art"),
                     @("draw_copy", "ps_3_0", "draw_copy", "upscaled_art"),
                     @("center", "ps_3_0", "center", "upscaled_art"), @("decide", "ps_3_0", "decide", "upscaled_art"),
                     @("apply", "ps_3_0", "apply", "upscaled_art"), @("ed_step1", "ps_3_0", "ed_step1", "sharp_picture"),
                     @("ed_step2", "ps_3_0", "ed_step2", "sharp_picture"))) {
    & $fxc /nologo /T $entry[1] /E $entry[0] /O3 `
        /Vn ("g_ua_" + $entry[0]) /Fh (Join-Path $buildRoot ("upscaled_art_" + $entry[2] + ".h")) `
        (Join-Path $commonRoot ($entry[3] + ".hlsl")) | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw ("Shader compilation failed (" + $entry[0] + ").")
    }
}

foreach ($game in @("fish", "plant")) {
    $project = "ftfp_" + $game + "_upscaled_art"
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
        ("/OUT:" + (Join-Path $outputRoot "Upscaled Art.dll")) `
        /RELEASE `
        /SAFESEH:NO `
        kernel32.lib user32.lib
    if ($LASTEXITCODE -ne 0) {
        throw "Upscaled Art.dll ($game) compilation failed."
    }
    Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Upscaled Art.dll") | Format-List
}
