$ErrorActionPreference = "Stop"

# "Time Controls.dll" for both games: more speeds and a pause, from a button in the game's Options
# (see native/ftfp_fish_time_controls/ftfp_fish_time_controls.c and
# native/ftfp_plant_time_controls/ftfp_plant_time_controls.c). Loader tails. Shipped from
# assets\fish_tycoon_time_controls and assets\plant_tycoon_time_controls; then run
# scripts/pin_time_controls.py.
# Same flags as the other companions: MSVC x86, static CRT, kernel32 and user32 (the dialog),
# /Brepro for a byte-identical rebuild.

$projectRoot = Split-Path -Parent $PSScriptRoot
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10"
$sdkVersion = "10.0.26100.0"
$vsTools = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.52.37025"

foreach ($game in @("fish", "plant")) {
    $project = "ftfp_" + $game + "_time_controls"
    $nativeRoot = Join-Path $projectRoot ("native\" + $project)
    $outputRoot = Join-Path $projectRoot ("assets\" + $game + "_tycoon_time_controls")
    $buildRoot = Join-Path $projectRoot ("build\" + $project)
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
        (Join-Path $nativeRoot ($project + ".c")) `
        /link `
        /Brepro `
        ("/DEF:" + (Join-Path $nativeRoot ($project + ".def"))) `
        ("/LIBPATH:" + (Join-Path $vsTools "lib\x86")) `
        ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\um\x86")) `
        ("/LIBPATH:" + (Join-Path $sdkRoot "Lib\$sdkVersion\ucrt\x86")) `
        ("/IMPLIB:" + (Join-Path $buildRoot ($project + ".lib"))) `
        ("/OUT:" + (Join-Path $outputRoot "Time Controls.dll")) `
        /RELEASE `
        /SAFESEH:NO `
        kernel32.lib `
        user32.lib
    if ($LASTEXITCODE -ne 0) {
        throw "Time Controls.dll ($game) compilation failed."
    }
    Get-FileHash -Algorithm SHA256 (Join-Path $outputRoot "Time Controls.dll") | Format-List
}
