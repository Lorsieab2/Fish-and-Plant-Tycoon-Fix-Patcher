# Upscaled Art per-frame audit (helper, 2026-12-11) -- progress note

Not committed. Baseline copy of native/common (before edits) is in the helper's scratchpad only.

## Done
- upscaled_art.h, ua_frame: a tile is made again (replay, smooth, check, fit) only when its screen pixels changed,
  or once, the first frame a newly arrived art is drawn (ua_entry.arrived/fresh, ua_draw.fresh). Before, any tile
  with blocks made from the screen (text, pictures with no art) under any draw/fill was remade EVERY frame, and pixels
  the game rewrote identically each frame (redo marks) remade their tiles every frame.
- upscaled_art.h, ua_present (split from ua_show): a frame that made nothing again is not fitted/presented again.
- sharp_picture.h, sp_show: a game frame identical to the last shown is not uploaded/filtered/presented again
  (sp_last, compared row by row; re-shown after a 250 ms gap, minimize, new device, occluded present).
- upscaled_art_harness.c: new "static day|night <frames>" scenario (still screen, then a popup).

## Numbers (harness, 2560x1494 window, per frame)
Still screen:  before 4.6M 4x px remade every frame, dll 2.3 ms, shown+GPU 9.2 ms
               after  0 px, 0 of 20 frames, dll 0.39 ms, shown+GPU 0.7 ms
Night tint:    before dll 3.1 ms, 9.7 ms ; after dll 0.79 ms, 1.6 ms
Popup appears: before 5.0M px x every frame; after 0.72M px in 2 frames (appearance + art arrival), then 0
Blocks off: 0 before and after.

## Left
- busy/fade/change scenario numbers, rebuild DLLs (scripts/build_ftfp_upscaled_art.ps1, build_ftfp_sharp_picture.ps1),
  pytest tests/test_upscaled_art_dll.py then tests/test_sharp_picture*.py (-n 2, one at a time),
  regenerate src/picture_kit/SHA256SUMS (python -m picture_kit from src), report.
