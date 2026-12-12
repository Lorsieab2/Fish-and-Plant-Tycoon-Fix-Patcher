$ErrorActionPreference = "Continue"
$repo = "C:\Claude Worktrees\FP\hd-art-swin"
$out = "C:\Claude Worktrees\FP\hd-art"
$scratch = "C:\Users\Owner\AppData\Local\Temp\claude\fe9350e8578b39ff\d5de0fd9-c788-4eab-8620-985e531be09b\scratchpad"
$py = "C:\Claude Worktrees\tools\hd-venv-dml\Scripts\python.exe"
$env:HD_ART_MODELS = "C:\Claude Worktrees\tools\waifu2x-swin4x"

function Publish($g, $k, $title) {
    $src = "$out\$g\$k"
    $dst = "$repo\assets\hd_art\$g\$k"
    $big = ls $src -File | ? { $_.Length -ge 95MB }
    if ($big) { "TOO BIG: $($big.Name)"; return }
    New-Item -ItemType Directory -Force $dst | Out-Null
    Copy-Item "$src\*" $dst -Force
    $files = ls $dst -File
    $mb = [math]::Round(($files | measure Length -Sum).Sum / 1MB, 1)
    $msg = "$scratch\commit_$g$k.txt"
    [IO.File]::WriteAllText($msg, "HD art: $title $k ($($files.Count - 1) pictures + listing.json, $mb MB)`n`nMade by src/hd_art_pipeline (VV's hd_art_build.py, swin_unet art scale$k) with the $g config,`nfrom a copy of the vanilla game. Each picture's SHA-256 is in listing.json.`n`nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`n")
    cd $repo
    git add .gitattributes "assets/hd_art/$g/$k"
    git commit -q -F $msg
    git push -q 2>&1 | % { "$_" }
    "PUBLISHED $g $k files $($files.Count) MB $mb commit $(git log --oneline -1)"
}

cd "$repo\src"
foreach ($k in 2, 4) {
    & $py -u "$scratch\run_locked.py" "HD art pt ${k}x" $py -u -m hd_art_pipeline.hd_art_build --game pt --source "C:\Claude Worktrees\FP\hd-game-copies\Plant Tycoon" --out $out --scales $k --gpu 1 --batch 2 2>&1 | % { "$_" } | ? { $_ -notmatch "GPU failed|onnxruntime|R e m o v|^\s*$" }
    if ($LASTEXITCODE -eq 0) { Publish "pt" "${k}x" "Plant Tycoon" } else { "FAILED pt ${k}x" }
}
"QUEUE DONE"
