# Stretch to Screen for Fish Tycoon: investigation and plan

Status: plan only, no code. Laptop 2, 2026-12-12. The Upscaling tab (draft PR #128, branch `feat/upscaling-fit`)
offers **Picture size: Off / Stretch to Screen**. Plant Tycoon can stretch. Fish Tycoon can't yet, so the tab greys
its Stretch to Screen out (`UPSCALING_STRETCH_GAMES = {"plant"}`). This plan is what Fish needs.

Sources read: `native/` at origin/main 930d8ce. The native tree is the same on `feat/upscaling-fit` eceb2f0, so the C
line numbers below hold on both. The Python line numbers are from `feat/upscaling-fit`. The vanilla `Fish Tycoon.exe`
(tests/ldw_paths.py `VANILLA_GAMES`, read-only) was read statically with pefile and capstone. No game was run and no
DLL was built: the 14.51 toolchain is not on this laptop. Labels: **proved** means seen in the source or the
disassembly and re-checked; **likely**; **unknown**.

## Short version

- The mouse mapping is already per axis. `to_picture` maps x with the rectangle's x and width, and y with its y and
  height, on its own. So a stretched rectangle `(0, 0, cw, ch)` maps exactly, with no new mouse code. **proved**
  (ftfp_fish_window.c:137-142, 245-249, 301-310)
- Only the rectangle has to change, in three DLLs that each work it out for themselves: Maximizable Window's
  `fit_picture`, Sharp Picture's `sp_stretch` (forced to 0) and Upscaled Art's `ua_fit(..., 0, 0, ...)`. All three
  read one key: `Stretch=` in the `Sharp Picture.ini` the patcher already writes, with the same "`== 1`" rule.
  Then they can never disagree.
- The shared filter (`sharp_picture.h`) needs no change. `sp_fit` with `sp_stretch = 1` already returns
  `(0, 0, cw, ch)`, and both shaders scale each axis separately. Plant uses that path today. **proved**
  (sharp_picture.h:92-98; sharp_picture.hlsl `pixel_sharp_at` uses a `float2` scale)
- No exe bytes change, and Big Window.dll and DS Exclusive Fish.dll don't change. **proved** (see "DLLs to rebuild")

## 1. What the vanilla game does with the mouse (static)

Imports of `Fish Tycoon.exe`, read with pefile: **proved**
- From SDL.dll it takes `SDL_GetMouseState` (slot 0x44015C, thunk 0x42A5B8) and `SDL_PollEvent` (0x440194,
  thunk 0x42A60C). It does **not** import `SDL_WarpMouse`.
- From USER32 it takes only `GetDesktopWindow`, `GetWindowRect`, `ShowWindow`, `IsIconic`, `SetForegroundWindow`,
  `GetActiveWindow`, `MessageBoxA` and `wsprintfA`. It does **not** import `GetCursorPos`, `ScreenToClient` or
  `ClientToScreen`.

Every call of those thunks and slots (a linear scan for `E8 rel32` to the thunk and `FF 15 [slot]`): **proved**
- `SDL_GetMouseState`: 0x402084 (the button bit only, `and eax, 1`), 0x407BA6, 0x408670 (where the game draws its
  own cursor; it clamps to the picture's width and height at `[esi+8]` / `[esi+0xC]`).
- `SDL_PollEvent`: 0x403DDB, 0x403EFC.
- `SDL_SetVideoMode`: 0x403D27, 0x403D4B, 0x407CC7, 0x40877C. `SDL_Flip`: 0x408736. These match the comments in
  Maximizable Window.
- 0x407C78 / 0x407C7F: `GetWindowRect(GetDesktopWindow())`, saved at `[esi+0x10]` / `[esi+0x14]` once at start,
  before the first video mode. It is not a mouse read. What the game uses it for is **unknown**, but it can't see
  how the window is fitted.

So the game sees the mouse only through SDL: through the window messages SDL turns into events, and through SDL's own
`GetCursorPos` + `ScreenToClient` in its event pump. Maximizable Window already maps both (the window procedure,
and SDL.dll's ScreenToClient import slot). The game never moves the pointer itself, so nothing ever maps back from
picture to window. **proved**

## 2. The mouse mapping for a non-uniform scale

Maximizable Window's mapping (ftfp_fish_window.c:137-142):

```
to_picture(v, origin, size, picture) = v < origin ? 0 : min(floor((v - origin) * picture / size), picture - 1)
```

`picture_point` (245-249) and `hook_screen_to_client` (301-310) call it once for x with `(f.x, f.w, 800)` and once
for y with `(f.y, f.h, 600)`. No term mixes the axes. With the stretched rectangle `f = (0, 0, cw, ch)`:

```
x_picture = min(floor(x_client * 800 / cw), 799)     (x_client < 0 -> 0)
y_picture = min(floor(y_client * 600 / ch), 599)     (y_client < 0 -> 0)
```

- Each axis has its own scale, sx = cw / 800 and sy = ch / 600. Picture pixel px covers window columns
  `[px * sx, (px + 1) * sx)`, and the floor picks exactly that pixel. This is the same rule as today's bars, with
  the origin at 0. **proved** (the formula)
- The corners map to the corners: (0, 0) maps to (0, 0), and (cw - 1, ch - 1) maps to (799, 599) whenever
  cw >= 800 and ch >= 600. Below 800 on an axis (Maximizable Window lets each axis shrink to half, 400 or 300, at
  ftfp_fish_window.c:262-263), some picture pixels can't be reached on that axis. That is also true today. **proved**
- A captured drag outside the window clamps per axis to 0 or 799 / 599, as the test
  `test_captured_mouse_outside_the_window_clamps` already shows for bars. **proved**
- The cursor the player sees is the game's own, drawn at SDL_GetMouseState (0x408670). That value comes through the
  ScreenToClient hook, so it is the same picture point the click gets, on both axes. **proved** for bars by
  `test_sdls_pointer_and_clicks_agree_at_every_size`, which runs the real SDL.dll code. The same code runs with the
  new rectangle, so this is **likely** for stretch until that test runs with it (section 5).
- Drawing and mapping agree because all three drawers use the same rectangle (section 3) and draw pixel px inside
  that span. Pixel-Sharp uses per-axis blocks (`float2 scale = fitRect.zw / fitMap.xy`). The AI 4K Filter's
  Catmull-Rom fit runs one pass per axis, each with its own ratio (sharp_picture.h:245-256). GDI's StretchDIBits
  takes the destination width and height separately. **proved** (source); the picture quality is checked by the
  harness (section 5).

## 3. The DLL changes, by file, function and line

### 3a. `native/ftfp_fish_window/ftfp_fish_window.c` (Maximizable Window.dll): the rectangle and the GDI drawing

1. **Header comment, lines 27-33 and 52-53.** Say that with Stretch to Screen the picture fills the client area (and
   the monitor, for the screensaver), and the mouse is mapped per axis.
2. **Includes, line 60-62.** Add `#include <wchar.h>` and `extern IMAGE_DOS_HEADER __ImageBase;` so the DLL can find
   its own folder, as `ftfp_fish_sharp_picture.c:32` does.
3. **Statics, after line 114.** Add `static int stretch; /* Stretch=1 in "Sharp Picture.ini" beside this DLL */`.
4. **`fit_picture`, lines 122-134.** Add a fifth parameter, `int stretch_to_fill`. When it is set, return
   `{0, 0, client_w, client_h}` before the aspect-ratio branch. The flag has to be a **parameter, not a global
   read**: tests/test_sharp_picture.py:217-224 (`_fish_fit_header`) copies `fit_picture` out of this file by regex
   into the harness, and a global read would not compile there. **proved**
5. **`scaled`, line 161.** Call `fit_picture(client->right, client->bottom, screen->w, screen->h, stretch)`. This is
   the only caller. `paint_scaled`, `window_proc` and `hook_screen_to_client` all get the rectangle from `scaled`,
   so nothing else changes. **proved** (grep: `fit_picture` is called only at line 161)
6. **`paint_scaled`, lines 230-233.** No change. With f = (0, 0, cw, ch), each `fill_black` gets an empty rectangle
   and returns at line 167, and `StretchDIBits` (236) draws over the whole client area. **proved**
7. **`window_proc` WM_GETMINMAXINFO, lines 256-266.** No change. The minimum is half the picture on each axis, which
   is fine for stretch.
8. **`FtfpStartup`, line 543.** Before `install()`, read the key from the folder this DLL is in:
   `GetModuleFileNameW((HMODULE)&__ImageBase, ...)`, swap the file name for `Sharp Picture.ini`, then
   `stretch = GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1;`. This is the exact expression
   ftfp_plant_sharp_picture.c:247 uses. A missing ini, a missing key or any value other than 1 means bars: today's
   behaviour, byte for byte in what it draws. Wrap it in the existing `__try` style.
   - Why `Sharp Picture.ini` and not a new `Maximizable Window.ini`: the patcher already writes `Stretch=` there,
     and the Upscaling tab ships Sharp Picture.dll whenever Stretch to Screen is chosen
     (`upscaling_companion_needed`, gui :267-270). With one key, Maximizable Window, Sharp Picture and Upscaled Art
     can't disagree. Both files are in `Fish Tycoon Fix Patcher DLLs\` (manifest destinations). **proved**
   - DS Exclusive Fish.dll loads this DLL by its path in the same folder (`test_ds_fish_dll_loads_the_window_dll`),
     so `__ImageBase` finds the same folder either way. **likely**
   - This adds two kernel32 imports (`GetModuleFileNameW`, `GetPrivateProfileIntW`). The Unicorn fixture in
     tests/test_fish_window.py must hook both (section 5).

### 3b. `native/ftfp_fish_sharp_picture/ftfp_fish_sharp_picture.c` (Sharp Picture.dll): stop forcing bars

1. **Header comment, lines 13-18.** Replace "The picture always keeps its shape here (no stretch)..." with: black bars
   or stretched, whichever `Stretch=` says. This is the rectangle Maximizable Window maps, because both read the
   same key.
2. **`FtfpStartup`, line 217.** Change `sp_stretch = 0;` to a default of 0. Then, inside the existing ini block
   (lines 221-226, right after `wcscat_s(ini, 1024, L"Sharp Picture.ini")`), add
   `sp_stretch = GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1;`.
3. **Line 218, `sp_round = 0;`.** Keep it. It only affects bars, and under stretch `sp_fit` returns before rounding
   (sharp_picture.h:93-98). **proved**
4. Nothing else. `scaled()` (75-90) already leaves out full screen, the 800x600 size and minimised windows. `draw()`
   and `window_proc` pass the client size to `sp_show`, which calls `sp_fit` (sharp_picture.h:323). **proved**
5. No `FtfpSharpPictureRect` export is needed for Fish. Plant needs one because its Big Window maps the mouse itself.
   In Fish, Maximizable Window maps the mouse and works out the same rectangle itself. **proved**
   (ftfp_plant_sharp_picture.c:259-265; ftfp_fish_big_window.c does no mouse work)

### 3c. `native/ftfp_fish_upscaled_art/ftfp_fish_upscaled_art.c` (Upscaled Art.dll): same rectangle

Upscaled Art is hidden in this release (`UPSCALED_ART_HIDDEN = True`, fish_patcher.py:578), so it never runs. It is
still shipped in the same companion, and it hard-codes bars at two places. Change it in the same pass so the
mismatch can't turn up when it is un-hidden:
1. **Header comment, lines 25-27.** Say bars or stretched, the same as 3b.
2. **New static plus `FtfpStartup`, line 393-401.** Add `static int ua_stretch;` and read it from the same ini with
   the same expression. `ua_beside((HMODULE)&__ImageBase, ini, L"Sharp Picture.ini")` from
   `../common/upscaled_art.h` builds the path, as `ua_chosen` does (upscaled_art.h:1681-1688).
3. **`present`, line 268, and `window_proc`, line 287.** Change `ua_fit(cw, ch, 0, 0, ...)` to
   `ua_fit(cw, ch, ua_stretch, 0, ...)`. `ua_fit` already handles stretch (upscaled_art.h:1510-1516). **proved**

If the owner wants the smallest change, 3c can wait. Then this DLL is not rebuilt, and it must stay hidden until it
is. The recommended plan is to include it.

### 3d. Not changed

- `native/common/sharp_picture.h`, `sharp_picture.hlsl`, `upscaled_art.h`: **proved** (above).
- `native/ftfp_fish_big_window/ftfp_fish_big_window.c` and `native/common/big_window.h`: section 4.
- `native/common/sharp_picture_harness.c`: test only, never shipped. It does change: `run_fit` at lines 25-50 is
  covered in section 5.

### 3e. Patcher side (on top of `feat/upscaling-fit`; Python, not DLLs)

- `src/fish_patcher.py:976-977`: the Fish build passes the literal `"bars"`. Pass
  `getattr(args, "sharp_picture_fit", None)` as plant_patcher does, and drop the "always keeps its shape" comment.
- `src/tycoon_fix_patcher_gui.py:176-179`: set `UPSCALING_STRETCH_GAMES = {"fish", "plant"}`, and remove
  `UPSCALING_FISH_STRETCH_NOTE` and its use at 1213-1217.
- **Maximizable Window off** (owner decided 2026-12-12, open question 1). Fish's `sharp_picture` setting requires `maximizable_window`
  (manifest `requires_settings`). The GUI adds `sharp_picture` for a stretch without the filter (gui :1478-1483),
  and then `check_setting_requirements` (fish_patcher.py:289-305) raises "needs Maximizable window" when that
  setting is off. **proved** The same thing happens already with HD art and the filter off, and Maximizable Window
  off.
  - **Decided:** Fish's Stretch to Screen is greyed out with a short note while Maximizable Window is off, and the
    build treats Picture size as Off. It never fails, and never turns Maximizable Window on by itself.
- `data/fish_manifest.json`: Maximizable window's summary and description ("keeping its shape") and Sharp Full
  Screen Picture's description ("the same black bars") each gain "or stretched to fill it, with Stretch to Screen on
  the Upscaling tab". New pins too (section 6).
- Translations: the changed manifest texts, the new GUI note, and the removed Fish note must go through the
  Translations catalogue, as every patch's visible text does.
- CHANGELOG: drop "For now Stretch to Screen is Plant Tycoon only".

## 4. How it works with each mode

| Mode | What happens with Stretch to Screen | Label |
|---|---|---|
| Maximizable Window **off** | The window is fixed at 800x600 and no Fish DLL draws scaled. Sharp Picture can't be installed without it (requires_settings), so Stretch has nothing to stretch. Decided: greyed out, and built as Off (3e). The screensaver is the stock 800x600 display-mode switch. | proved |
| Maximizable Window **on**, window at 800x600 | Stock: every `scaled()` returns 0 at the picture's own size (MW :159, SP :86, UA :241), so SDL flips 1:1 and the mouse is untouched. | proved |
| Resized or maximized window | The picture fills the client area, on any shape of client area, and the mouse is mapped per axis. Exactly 4:3 sizes look the same as bars. Any other size has no bars. A maximized window on a 16:9 screen is about 1.33x wider than it is tall. | proved (code), live look needed |
| **Big Window** on | Big Window makes the client area `4k x 3k` (1024x768, or the largest 4:3 size that fits, `bw_client_size`, big_window.h). Stretch gives exactly the bars rectangle there, so it opens the same. It differs only after the player resizes or maximizes the window. No change to Big Window.dll. | proved |
| **Fullscreen** (the game's Options) | A real 800x600 display mode. MW sets `fullscreen` (:475) and leaves it to SDL, and SP and UA check `SDL_FULLSCREEN`. Stretch has no effect. How a widescreen monitor shows 800x600 is up to the GPU or monitor's own scaling setting. | proved (DLLs) / unknown (what the owner sees) |
| **Screensaver**, windowed | `enter_borderless` (:396-423) makes the window a borderless popup over the whole monitor. With stretch the tank fills the monitor (for example 1707x1067 at 150% on 2560x1600). A click ends it and `leave_borderless` restores the window. The click that ends it only needs to reach the game, and it is mapped per axis like any other. | proved (code) |
| **Screensaver** with the Fullscreen option on | The stock mode switch. Unchanged. | proved |
| Sharp Picture's Direct3D fails | `sp_fail()`, and the flip goes on to Maximizable Window, which draws with GDI. That is stretched too, because MW reads the same key. The mouse is unchanged. | proved (code) |
| Filter off, Stretch on | The GUI ships Sharp Picture.dll in the plain Pixel-Sharp style (`upscaling_style`). Per-axis whole-number blocks, seams blended. | proved (code) |
| Minimised | Every `scaled()` returns 0 (`IsIconic`). | proved |
| GDI speed at a large stretched size | `timed_draw` (:186-201) already drops to COLORONCOLOR at a size where HALFTONE takes over 11 ms. Stretch draws no more pixels than a maximized window with bars plus the bar area, so the speed is about the same. | likely |

## 5. Test proof needed

Everything below runs without launching the game, in the style of `tests/`. The MSVC/Unicorn ones need the pinned
14.51 toolset (`E.toolchain_ready()`), so they run on laptop 1 or after the toolchain is installed.

**tests/test_fish_window.py**
- `FitMathsTests`: give the Python `fit()` a `stretch` argument. Add `test_stretch_fills_the_client_area`
  (`(0, 0, cw, ch)` for every size in `SIZES`), `test_stretch_edges_map_to_the_game_edges` (0 and 799 / 599 on each
  axis, at non-4:3 sizes such as 1920x1017, 1707x1067, 1000x900 and 640x900) and
  `test_every_game_pixel_is_reachable_when_stretched` (cw >= 800, ch >= 600).
- Fixture: hook `GetModuleFileNameW` and `GetPrivateProfileIntW` (the second returns the test's `Stretch`, default
  absent). **All existing tests must pass unchanged with no ini.** That is the proof that Off is today's behaviour.
- New emulated tests, with Stretch=1 unless noted:
  - `test_stretch_draws_over_the_whole_client_area`: `StretchDIBits` gets destination `(0, 0, cw, ch)`, and there
    is no non-empty `FillRect`.
  - `test_stretch_mouse_reaches_sdl_per_axis`: a copy of `test_mouse_reaches_sdl_in_picture_coordinates` with the
    stretched rectangle.
  - `test_stretch_sdls_pointer_and_clicks_agree`: a copy of `test_sdls_pointer_and_clicks_agree_at_every_size`,
    which runs the real SDL.dll WinMessage, DIB_PumpEvents and SDL_GetMouseState.
  - `test_stretch_own_size_is_stock`: 800x600 still flips through SDL, and the mouse is untouched.
  - `test_stretch_screensaver_fills_the_monitor`: borderless at `MONITOR_RECT`, a draw of `(0, 0, 1707, 1067)`, a
    click at (1706, 1066) reaches SDL as (799, 599), and the window comes back exactly.
  - `test_stretch_key_rule`: `Stretch=0`, `2`, `-1` and a missing key all draw bars. Only `1` stretches.
- Pin test `test_companion_dll_is_pinned_and_present` with the new hash (section 6). The emulator also checks that a
  rebuild comes out byte-for-byte the committed DLL.

**tests/test_sharp_picture.py and native/common/sharp_picture_harness.c**
- `_fish_fit_header` (217-224) still copies `fit_picture`, now with the fifth parameter.
- `run_fit` (harness :25-50): loop `s` over 0 and 1, set `sp_stretch = s`, compare `sp_fit` with
  `fit_picture(cw, ch, 800, 600, s)`. Change the edge-mapping guard from `w >= SP_FRAME_W` to
  `w >= SP_FRAME_W && h >= SP_FRAME_H`. Under stretch, h can be under 600 while w is over 800, and the y check would
  then fail for the reason in section 2, not because of a bug. Print `fit ok N sizes` for both.
  `test_fish_draws_in_maximizable_windows_rectangle` stays as it is.
- `check_frame` (:356-357): add the Fish cases `(1920, 1080, 1)` and `(1707, 1067, 1)`, asserting
  `rect == (0, 0, w, h)` and the same reference bars as Plant's stretch case. Pixel-Sharp at Strength 0 with
  stretch for Fish too.
- Source checks: Fish's `Sharp Picture.dll` source, `ftfp_fish_window.c` and `ftfp_fish_upscaled_art.c` each contain
  `GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1` (the same key and rule as Plant's existing
  check at :118). Fish's source no longer contains `sp_stretch = 0;   /* Maximizable Window's bars, always */`.
- `test_the_ini_holds_the_settings_windows_choice`: run the fit loop for `manifest("fish")` too
  (`Fish Tycoon Fix Patcher DLLs/Sharp Picture.ini`, `Stretch=1`).
- `test_the_upscaling_tabs_picture_size`: `UPSCALING_STRETCH_GAMES == {"fish", "plant"}`;
  `chosen_upscaling_fit(app, "fish") == "stretch"`; `saved_upscaling_fits` keeps Fish's stretch; and Fish with
  Maximizable Window off gives "off" and builds without a PatchError (or turns MW on, whichever the owner picks).

**A static pefile test (new, small; tests/test_fish_window.py)**
- `test_the_game_reads_the_mouse_only_through_sdl`: the vanilla exe imports no `GetCursorPos`, `ScreenToClient`,
  `ClientToScreen`, `SetCursorPos` or `SDL_WarpMouse`, and `SDL_GetMouseState` / `SDL_PollEvent` are called only
  from the five sites in section 1. This pins down the reason the mapping covers every mouse read.

**Unchanged and must still pass**
- Every `patched_sha256_by_settings` exe pin, `test_every_combination_is_pinned` and
  `test_pins_match_the_vanilla_executable`. Only companions change.
- Plant's sharp-picture and Big Window tests. The Plant DLLs should rebuild byte-identical (section 6).

**What a live check must look at** (later, under the idle-PC and heavy-job lock rules; screenshots by window capture)
1. Windowed 800x600 with Stretch to Screen: the same as Off. `Sharp Picture.log` says installed.
2. Drag the window wide (about 1600x600) and tall (about 800x1000), then maximize it on a 16:9 screen. There are no
   black bars, and the picture fills the window with the filter on (AI 4K) and off (Pixel-Sharp).
3. The cursor sits under the real Windows pointer at the four corners, the middle, and small targets: the tank
   buttons, store items, slider ends, a fish in the tank, the screensaver button. Hovers light up under the pointer,
   and a drag (a slider, moving a fish) follows the pointer on both axes.
4. Screensaver: covers the monitor, stretched, with no display-mode change. A click ends it and the window comes
   back as it was, maximized too.
5. Big Window: opens 1024x768 (or 4:3) and looks the same as with Off.
6. The Fullscreen option: unchanged (a real 800x600 mode). Note what the monitor shows (unknown above).
7. Restore back to 800x600: stock drawing again (the device released).
8. Windows display scaling at 150% and a second monitor: the maximized and screensaver cases on each.
9. Frame pacing in a big stretched window (the game stays at about 30 fps, with no stutter while dragging).
10. Picture size Off: the same as today (bars), as a regression check.

## 6. DLLs to rebuild and pin

| DLL | Source | Build | Pin | Why |
|---|---|---|---|---|
| `Maximizable Window.dll` | native/ftfp_fish_window | scripts/build_ftfp_fish_window.ps1 into assets/fish_tycoon_window | scripts/pin_fish_window.py; manifest `maximizable_window` size + sha256 (now 93184 / 9368D641...) | 3a |
| Fish `Sharp Picture.dll` | native/ftfp_fish_sharp_picture | scripts/build_ftfp_sharp_picture.ps1 into assets/fish_tycoon_sharp_picture | scripts/pin_sharp_picture.py; manifest `sharp_picture` file 1 (now 110080 / 8F61527A...) | 3b |
| Fish `Upscaled Art.dll` | native/ftfp_fish_upscaled_art | scripts/build_ftfp_upscaled_art.ps1 into assets/fish_tycoon_sharp_picture | manifest `sharp_picture` file 2 (now 124416 / 314D3B67...) | 3c (optional) |

- The two shared build scripts also rebuild Plant's `Sharp Picture.dll` and `Upscaled Art.dll`. Their sources don't
  change, and the scripts use `/Brepro`, so they should come out byte-identical. **likely** If they don't, don't
  commit the Plant outputs. This is **unknown** until it is built with 14.51.36231.
- Not rebuilt: `Big Window.dll`, `DS Exclusive Fish.dll` (its test checks only that it holds the Maximizable Window
  name, not a hash: **likely** it doesn't pin it), every Plant DLL, and the exes. **proved** for the exe pins: a
  companion change doesn't touch `patched_sha256_by_settings`.

## Open questions and unknowns

1. **Decided (owner, 2026-12-12: "whatever makes sense"):** with Maximizable window off, Fish's Stretch to Screen
   is greyed out with a short note, and the build treats Picture size as Off. It never fails with "needs Maximizable
   window", and never turns Maximizable window on by itself.
2. **Unknown:** the Fullscreen option stays a real 800x600 mode, and Stretch to Screen doesn't apply there. What a
   widescreen monitor shows depends on the GPU or monitor scaling. If the owner wants Fullscreen stretched too,
   that is a separate change: Fullscreen as a borderless window, like the screensaver.
3. **Unknown:** whether the shared build scripts rebuild Plant's DLLs byte-identical on 14.51.36231 (not on this
   laptop).
4. **Likely, not yet run:** that the real SDL.dll pointer path agrees with the clicks under stretch. The
   per-axis code is proved; the emulated test in section 5 proves it for real.
5. **Unknown, not related to the mouse:** what the game uses the desktop size it reads at 0x407C78 for. It is read
   once at start, before any window, so it can't be affected by how the picture is fitted.
6. Noticed on `feat/upscaling-fit`, outside this plan: HD art with the filter off and Maximizable window off hits
   the same requires_settings error as question 1.
7. **Answered: a leftover `Sharp Picture.ini` can't survive a re-patch.** (Laptop 2, traced on origin/main 930d8ce
   and feat/upscaling-fit eceb2f0; the line numbers are feat/upscaling-fit's.) So 3a as written is safe, and no fix
   is needed.

   The worry was this: Maximizable Window is on by default and, with 3a, reads `Stretch=` from any
   `Sharp Picture.ini` in its folder. A file left over from an earlier patch with Stretch on could keep it
   stretching after Picture size was set back to Off.

   Why it can't happen (**proved**, the same in both patchers and on both branches):
   - **Every patch builds a whole new folder.** `apply_manifest` copies the *vanilla* game folder into a fresh
     staging folder (fish_patcher.py:959-962; plant_patcher.py:610). It writes the exe and only the companions and
     .ini files of the settings that are on, into staging.
   - **Then it swaps the whole output folder.** It moves the old output folder away into the backup
     (`previous_output`) and moves staging into its place (fish :1000-1004; plant :651-653). Nothing from the old
     output folder is copied forward.
   - **The source can't be an earlier output.**
     - The source must hold the exact vanilla `Fish Tycoon.exe` / `Plant Tycoon.exe` (size and SHA-256,
       `validate_original_executable`, :175-195).
     - An output folder never does: the copied vanilla exe is deleted from staging (fish :964-966), and only
       `... - Modded.exe` is written.
     - The output folder also can't be the source folder or inside it (`resolve_paths`, :812-813).
   - **Only two writers touch an existing copy outside a patch run, and neither is a risk.** Neither writes
     `Sharp Picture.ini`.
     - `translations.apply_choice` writes `Translation.ini` only into copies that already have `Translations.dll`
       (`game_copies`, translations.py:353-373).
     - `unicode_font_window.apply_to_copy` updates `Unicode Text.ini` only when it already exists
       (unicode_font_window.py:88-102).
   - No other companion .ini exists today (a grep of src/ for `.ini"`). There is no `Time Warp.ini` yet. When Time
     Controls adds one, it goes through the same staging path and gets the same guarantee.
   - **What's left is out of the patcher's hands.** A player copying an old modded folder's
     `Fish Tycoon Fix Patcher DLLs\` over a new one by hand could still leave a stale file.

   Only for that case, two cheap guards are kept here as options. Neither is needed for the patcher itself:
   - (a) always write the ini with `Stretch=0` when Fish's Picture size is Off;
   - (b) Maximizable Window takes the flag from Sharp Picture through an export, `FtfpWindowStretch(int on)`,
     instead of reading the ini.

   A light regression test could lock the guarantee in: patch with `sharp_picture` on, then patch again with it
   off, and assert the companion folder has no `Sharp Picture.ini`. It needs the vanilla game copy (the
   `test_every_patch` style), so it's for the main PC.
8. **Build note:** `scripts/build_ftfp_sharp_picture.ps1` (lines 17-22) quietly **falls back to the newest MSVC**
   when 14.51.36231 is missing. That build would not match byte for byte. Install 14.51.36231 first (the owner
   approves the UAC prompt), and check each output's SHA-256 before running the pin scripts.
