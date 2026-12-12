# Work for the Claude session on the owner's OTHER laptop (Fish & Plant Tycoon Fix Patcher)

Written 2026-12-11 by the FP Claude session on the first laptop, for the owner, Lorsieab2. Repo:
https://github.com/Lorsieab2/Fish-and-Plant-Tycoon-Fix-Patcher

## 1. MOST IMPORTANT: keep ALL your work in ONE clearly labeled folder

**Put everything you make in `C:\FP Laptop 2 Work\`, and nowhere else.** The owner deletes that one folder to clean up.
- The git clone: `C:\FP Laptop 2 Work\repo\`
- Any extra worktrees: `C:\FP Laptop 2 Work\worktrees\<branch>\`
- Python: a venv at `C:\FP Laptop 2 Work\venv\`, not the system Python. Install numpy, Pillow and pytest there.
- Scratch files, logs, test output: `C:\FP Laptop 2 Work\scratch\`. Before running anything, set `$env:TEMP` and `$env:TMP` to this folder, so temp files land there too.
- If a game copy is ever needed, it goes in `C:\FP Laptop 2 Work\game-copies\`. The real game installs and the owner's saves (Documents\LDW) are read only. Never write to them.
- Don't write to Downloads, Desktop, Documents, or any other C:\ folder. Never delete anything outside `C:\FP Laptop 2 Work\`.

## 2. How the two laptops share work

- Laptop 1 keeps the heavy jobs: making the HD art (it has the game copies, the models and the cache), game live tests, and talking to the Virtual Villagers (VV) and Virtual Families (VF) Claude chats.
- You do the patcher code below. You can't message the other chats, so everything goes through GitHub:
  - Work on your own branches, named `laptop2/...` and made from `feat/hd-patcher`.
  - Push after every commit.
  - Write what you did, what's left and any questions in `docs/handoff/laptop-2-status.md` on your branch. Laptop 1 reads it.
- Never push to `feat/hd-art-swin`: laptop 1 is committing the art there. Never push to `main`. Never merge a pull request or publish a release: the owner approves every release.
- End every commit message with: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- Never put an email address anywhere.

## 3. Background (the owner's final HD plan, 2026-12-11)

The VV chat leads the HD work for all games.
- **Art:** every game picture is redrawn at 2x and 4x by waifu2x swin_unet (VV's `src/hd_art_pipeline`, copied byte for byte). The finished art is committed to the repo at `assets/hd_art/<ft|pt>/<2x|4x>/` with a `listing.json`. Format: `docs/wip/hd-art-pipeline.md` on the VV repo (Lorsieab2/Virtual-Villagers-Fun-Patcher, branch `feat/hd-art-pipeline-vv1`).
- **In game:** VV builds a new renderer that draws the HD art at the original size. FP adopts it later. **Do not write any renderer or DLL code.**
- **Settings:** on the patcher's "Upscaling" tab (it used to be called "Picture"), a new "HD art: Disabled / 2x / 4x" control.
  - Default Patches: Disabled.
  - Owner's Defaults: 4x, plus the AI 4K Filter at Strength 50. The filter is what's used when HD is off, or as the fallback.
- **The patcher's own windows:** when HD art is on, previews, Picture Studio and pickers show the HD art at the same size.

## 4. Your tasks, in order

Before starting, read VV's `docs/wip/hd-patcher-contract.md` on branch `feat/hd-shadow-renderer-vv1` of the VV repo (`gh api` or a clone inside your folder). It sets the folder names, the `HDScale=` ini key and the tab text. If it isn't there yet, use the names below and note in your status file that they're unchecked.

1. **Check kit 7.3** (commit 9e116e5 on `feat/hd-patcher`):
   - `src/picture_kit/hd_art.py` and `tests/test_hd_art_kit.py` were never run. Run `python -m pytest -q tests/test_hd_art_kit.py tests/test_picture_kit.py tests/test_filter_preview.py` and fix any failure.
   - The kit rule: after any change to `src/picture_kit/` or `native/common/sharp_picture.*`, run `python -m picture_kit` from `src` to rewrite SHA256SUMS. Raise `KIT_VERSION` only if you change kit files.
2. **HD art setting:**
   - Add "HD art: Disabled / 2x / 4x" to the Upscaling tab in `src/tycoon_fix_patcher_gui.py`, per game, next to the style and Strength.
   - Default Disabled. Owner's Defaults 4x (look for `OWNERS_DEFAULTS_PICTURE_STYLE` / `OWNERS_DEFAULTS_PICTURE_STRENGTH`).
   - Write it to the game's "Sharp Picture.ini" as `HDScale=0|2|4`, through `fish_patcher.sharp_picture_ini` and `picture_kit/styles.py`'s ini text.
   - Short help text: the HD art is the game's pictures redrawn 2x / 4x and drawn at their normal size. It needs a graphics card with Shader Model 3, and falls back to the AI 4K Filter.
   - Every new visible string must be translatable, like the tab's other strings.
3. **Install the HD art:**
   - With HD on, copy `assets/hd_art/<game>/<scale>x/` into the game copy's "<game> Fix Patcher DLLs" folder, under the name the contract gives (else "HD Art").
   - Check each PNG against `png_sha256`, the same way `fish_patcher.install_upscaled_art` checks its files.
   - Skip a picture whose game file doesn't match `source_sha256` (a mod changed it), so it keeps its original.
   - The game folder is only read; everything is written to the patched copy.
4. **Patcher windows use HD art:** where `src/picture_preview.py`, `src/picture_studio.py` and the pickers draw a game picture, use `picture_kit.hd_art.open_hd_art(...)` when HD is on. Scale the HD image down to the same on-screen size. If there's no HD art for a picture, use the original.
5. **Tests:** add tests for 2-4, and run the suites one at a time with `-n 2`. The Plant Tycoon art may not be in the repo yet; then test with Fish (`assets/hd_art/ft/`) and a small made-up listing.
6. **Changelog:** add an "Unreleased" section to CHANGELOG.md in the style of the existing entries. Don't change the version.

## 5. Rules

- Keep it simple: the smallest change that works, short status notes. No debug code in shipped files.
- Don't launch the games (no live tests on this laptop).
- If something is unclear, write the question in your status file and work on the next task meanwhile.
- When you finish, say so in your status file. Tell the owner which branch to look at, and remind them that `C:\FP Laptop 2 Work\` can be deleted once it's pushed.
