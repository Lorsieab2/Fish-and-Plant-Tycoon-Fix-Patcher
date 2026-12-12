# Developer tools (branch `dev-tools`; never merged into main, never in a release)

The owner, 2026-12-11: "put the tools on github so it can download from there". These are the tools the FP session on laptop 1 uses that aren't in the patcher's own code, so the session on the other laptop can use the same ones. Keep everything you download inside your own work folder (`C:\FP Laptop 2 Work\`).

```powershell
git -C "C:\FP Laptop 2 Work\repo" fetch origin dev-tools
git -C "C:\FP Laptop 2 Work\repo" worktree add "C:\FP Laptop 2 Work\worktrees\dev-tools" origin/dev-tools
```

## models/waifu2x_swin_unet_art/

These are the waifu2x swin_unet "art" ONNX models that VV's HD art pipeline uses (`src/hd_art_pipeline`, on FP branch `feat/hd-art-swin`).
- They come from nagadomi's nunif (waifu2x) project, MIT license: https://github.com/nagadomi/nunif
- They are developer-only: nothing here ships with the patcher.
- To use them, set `$env:HD_ART_MODELS` to this folder.

| file | sha256 (first 16) |
|---|---|
| scale2x.onnx | F5DE9EDFBC4EF273 |
| scale4x.onnx | 897E13E46C263735 |
| noise0.onnx | DEFC1C74ACDED61C |
| noise0_scale4x.onnx | 939D6C4CB5CF59DE |

**Python:** use a venv with `numpy scipy pillow onnxruntime`.
- On the GPU (DirectML), use a SEPARATE venv with `onnxruntime-directml onnx numpy scipy pillow`, and pass `--gpu <adapter>`.
- See `docs/wip/hd-art-pipeline.md` on the VV repo, Lorsieab2/Virtual-Villagers-Fun-Patcher, branch `feat/hd-art-pipeline-vv1`.

## scripts/

These are copied as laptop 1 uses them. The paths inside them are laptop 1's (`C:\Claude Worktrees\...`): change them to your own folder first.

| script | what it does |
|---|---|
| `run_locked.py` | Runs one heavy job under the shared lock file (atomic create, stale-PID cleanup): `python run_locked.py <job name> -- <command...>`. The lock is per machine. |
| `hd_queue.ps1` | Laptop 1's HD art queue. For each game and scale, under the lock, it runs the pipeline, then copies the art into `assets/hd_art/<game>/<k>x/` and commits and pushes it. |
| `game_driver.py` | Live-test driver. It copies a patched game folder to a test folder, renames the exe (so the copy gets its own save folder), and starts it. It then runs commands from a text file, one per line: `click X Y` and `key VK` (posted window messages, never real input), `max`, `shot NAME` (the game window only, through PrintWindow), `measure SECONDS` (CPU and peak RAM) and `quit`. It always ends the game by killing it, without saving. |
| `busy_run_ab.ps1` | Starts `game_driver.py` on one game copy, waits for the window, then sends a fixed busy-greenhouse command list (for an A/B speed test). |
| `idle_ab.ps1`, `idle_probe2.ps1` | The owner's live-test rule: they wait until the PC has had no keyboard or mouse input for 5+ minutes and no LDW game is running, then run the A/B, or one launch with a thread stack dump. |
| `wow64_stacks.py` | Prints the module list and the 32-bit thread stacks of a running 32-bit game (`python wow64_stacks.py <pid>`). Used to find a hang, e.g. inside the Intel D3D9 driver. |
| `window_shot.py`, `live_shot.py` | Window-only screenshots of a game. |
| `perf_run.py` | CPU and RAM sampling of a running game. |
| `release_check.py` | Checks a built release zip's file list. |

The rules for live tests: only on test copies, one game at a time, only after the owner has been away 5+ minutes, window-only capture, and end by kill. Never touch the owner's real saves (Documents\LDW) or the real game installs.
