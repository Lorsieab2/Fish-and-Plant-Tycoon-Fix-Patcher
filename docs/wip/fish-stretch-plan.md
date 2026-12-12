# Fish Tycoon: "Stretch to Screen" (plan)

Status: plan only (laptop 2, 2026-12-12). No code, no binaries. Read against `main` 930d8ce.

## The design (owner, final 2026-12-12)

From VV's Upscaling tab plan (VV PR #1001, VV main 31e0107f9, `docs/wip/upscaling-tab-plan.md`), as laptop 1
relayed it:

- Picture size is **Off** or **Stretch to Screen**. Off by default and in Owner's Defaults.
- Filter off + Stretch: `Sharp Picture.dll` ships with `Style=pixel-sharp` and `Stretch=1`.
- Filter on + Off: `Stretch=0`.
- Filter on + Stretch: `Stretch=1`.

Plant Tycoon already stretches (`ftfp_plant_sharp_picture.c` reads `Stretch=` from `Sharp Picture.ini`; its Big
Window asks `FtfpSharpPictureRect` where the picture went, so the mouse follows). Fish Tycoon can't yet. The GUI
grays out Fish's Stretch until this lands.

## Why Fish can't stretch today

Two DLLs draw Fish Tycoon's scaled window, and the mouse mapping lives in only one of them:

- **Maximizable Window.dll** (`native/ftfp_fish_window`) wraps `SDL_SetVideoMode` and `SDL_Flip`. At any client
  size other than 800x600 it draws the picture with GDI (HALFTONE, or COLORONCOLOR when that is too slow) into
  `fit_picture()`'s kept-shape rectangle, with black bars. It also maps the mouse back to the picture for that same
  rectangle, in both places SDL reads it:
  - the button and move messages, in its window procedure (`picture_point`);
  - SDL's own pointer reads (`GetCursorPos` + `ScreenToClient` in `DIB_PumpEvents`), through SDL.dll's
    `ScreenToClient` import slot (`hook_screen_to_client`).

  Both mappings go through `scaled(&f, &client)`, which returns the rectangle.
- **Sharp Picture.dll** (`native/ftfp_fish_sharp_picture`) wraps the same `SDL_Flip` slot after Maximizable Window,
  and draws the filter into a Direct3D 9Ex device of its own, in exactly Maximizable Window's rectangle:
  `sp_stretch = 0` and `sp_round = 0` (rounded down as `fit_picture` rounds). It never touches the mouse. If
  Direct3D fails, the picture isn't 32 bits, or the window is 800x600 or full screen, the flip goes on to
  Maximizable Window's GDI path.

So the rule is: whatever draws, the rectangle must be Maximizable Window's, because that is where the mouse is
mapped. Stretch has to change that one rectangle, and Sharp Picture has to follow it.

## 1. The changes, DLL by DLL

### Who reads `Stretch=`: Sharp Picture reads it, and tells Maximizable Window

Recommended: **`Sharp Picture.dll` reads `Stretch=` from its own `Sharp Picture.ini`** (exactly as Plant's does:
`GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1`). It then **hands it to Maximizable Window
through a new export**. Maximizable Window never opens the ini itself.

Why this way round, rather than Maximizable Window finding the ini beside itself:

- **One reader, one switch.** The filter and the mouse can't disagree, because Maximizable Window's flag is the
  only one and Sharp Picture's `sp_stretch` is set from what Maximizable Window accepted.
- **No stale stretch.** Stretch is on only when `Sharp Picture.dll` is actually loaded (its setting is on) *and*
  its ini says `Stretch=1`. A `Sharp Picture.ini` left behind in the companion folder after the setting is turned
  off can't make the window stretch, because nothing loads the DLL that would read it. (I didn't confirm whether a
  re-patch clears that folder; this way it doesn't matter.)
- **The design already guarantees it.** Stretch on always ships `Sharp Picture.dll` (Filter off + Stretch ships
  it as Pixel-Sharp). And Fish's Sharp Picture already `requires_settings: ["maximizable_window"]`.
- **It's the Plant pattern, reversed.** Plant's Big Window asks Sharp Picture (`FtfpSharpPictureRect`). Here the
  DLL that owns the mouse is Maximizable Window, so Sharp Picture asks it.

### Maximizable Window.dll (`native/ftfp_fish_window/ftfp_fish_window.c`, `.def`)

1. A file-level flag, `static int stretch_to_screen;` (0 by default, so stock behaviour without Sharp Picture).
2. A new export, `int __stdcall FtfpWindowStretch(int on)`:
   - sets `stretch_to_screen = on != 0` **only when `installed`** (its three slots are ours);
   - returns the value now in force (1 = stretching). When not installed, it returns 0 and changes nothing.

   Add `FtfpWindowStretch = _FtfpWindowStretch@4` to the `.def`.
3. `scaled()`: where it now sets `*f = fit_picture(...)`, use the whole client area when stretching:
   `f = {0, 0, client->right, client->bottom}`, else `fit_picture(...)` as now.
   - Leave `fit_picture` itself unchanged. `tests/test_sharp_picture.py` (`_fish_fit_header`) copies it into the
     Direct3D harness by regex, and it stays the kept-shape fit.
4. Nothing else needs to change. Everything that draws or maps already goes through `scaled()`:
   - `paint_scaled`: its four `fill_black` calls are empty rectangles when `f` is the whole client area (each
     returns early on `right <= left || bottom <= top`);
   - `StretchDIBits` gets the whole client area;
   - `timed_draw`'s HALFTONE-to-COLORONCOLOR step-down works per client size as before;
   - `picture_point` and `hook_screen_to_client` call `to_picture(v, 0, client_w, 800)`, which is correct for a
     stretch: the two axes simply have different scales;
   - at exactly 800x600, `scaled()` still returns 0 first, so it stays stock.
5. Update the header comment: "kept shape" becomes "kept shape, or stretched to fill when Sharp Picture asks".

### Sharp Picture.dll, Fish (`native/ftfp_fish_sharp_picture/ftfp_fish_sharp_picture.c`)

1. In `FtfpStartup`, after `sp_read_style(ini)`, read the wish:
   `want = GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1` (only when the ini path was built).
2. After `install()` succeeds, ask Maximizable Window. Take
   `GetProcAddress(GetModuleHandleA("Maximizable Window.dll"), "FtfpWindowStretch")` and set
   `sp_stretch = fn != NULL && fn(want) == 1`.
   - If the export is missing (an older `Maximizable Window.dll`), or Maximizable Window isn't installed,
     `sp_stretch` stays 0. Then both DLLs keep the bars and the mouse still matches.
   - `sp_round = 0` stays. It is unused while stretching (`sp_fit` returns the whole client area first).
3. If `install()` fails, don't call the export at all. Then Maximizable Window keeps bars, and its own GDI path
   draws them with the mouse matching.
4. Update the comments: "The picture always keeps its shape here (no stretch)" becomes "bars, or stretched to
   fill (`Stretch=1`), as Maximizable Window maps the mouse".
5. Add `Stretch=` to the log line, e.g. `Sharp Picture: installed (stretch)`. This is optional; it helps owner bug
   reports.

### Nothing else in native/

- `common/sharp_picture.h` already does stretch (`sp_fit` with `sp_stretch`), so no change.
- Big Window and DS Exclusive Fish don't change (see 2).

### Patcher side (laptop 1's Upscaling tab work; listed so nothing is missed)

- `fish_patcher.sharp_picture_ini` is game-neutral. It already writes `Stretch=0/1` into
  `Fish Tycoon Fix Patcher DLLs/Sharp Picture.ini` from the fit it's given (`picture_styles.ini_text`). Only the
  Upscaling tab's mapping (Off → `bars`, Stretch to Screen → `stretch`) and un-graying Fish's choice are needed.
- Stretch to Screen in Fish needs Maximizable Window on, because without it the window can't be resized. Gray
  out the choice (or turn Maximizable Window on with it) when Maximizable Window is off, the same way Sharp
  Picture already requires it.
- The Maximizable window setting's summary and description (`scripts/pin_fish_window.py`, `SETTING`) say "keeping
  its shape". Add "or stretched to fill, with Stretch to Screen on the Upscaling tab".

## 2. How it fits with the rest

| Situation | What happens with Stretch to Screen |
|---|---|
| **Big Window** (`ftfp_fish_big_window`) | Opens the client area at 1024x768, or the largest 4:3 size that fits the work area. That is 4:3, so stretched and kept-shape are the same picture. Stretch first shows when the player resizes or maximizes. No change, no rebuild. |
| **Fullscreen** (the game's option) | A real 800x600 display mode, left to SDL. Both DLLs step aside (`fullscreen` / `SDL_FULLSCREEN`). Stretch has no effect; the monitor or graphics driver decides. No change. The tab's help text might say "in a window". |
| **The screensaver** (windowed) | Maximizable Window makes the window borderless over its monitor, and the picture goes through the same `scaled()`. So with Stretch on, the tank fills the whole monitor (on 16:9, stretched) instead of having bars. A click or key still ends it, and the window comes back exactly as it was. Recommended: keep that. It *is* "Stretch to Screen", and it needs no extra code. Keeping bars only for the screensaver would need a second rectangle for the mouse while it runs. It's an owner call only if they want bars there. |
| **Filter off, Stretch on** | The design ships `Sharp Picture.dll` with `Style=pixel-sharp`, `Stretch=1`, so Pixel-Sharp draws the stretch. |
| **Sharp Picture fails** (no Direct3D 9Ex, a non-32-bit surface, a device error: `sp_fail`) | The flip falls through to Maximizable Window's own HALFTONE path. Its flag is already set, so it **stretches too** and the mouse still matches. This is the case the single switch exists for. |
| **Sharp Picture off, Stretch somehow on** (an old settings file, or a hand-edited ini) | `Sharp Picture.dll` isn't loaded, so nobody calls `FtfpWindowStretch` and Maximizable Window keeps bars. Safe. |
| **Back at 800x600** (window restored) | Stock: `scaled()` returns 0 before looking at the flag. |
| **Shrunk below 800x600** (down to half, `WM_GETMINMAXINFO`) | Stretch works the same way. Each axis maps with its own scale, clamped to 0..799 and 0..599. |

## 3. How the tests prove it

The rule to prove: **at every window size, the pointer lands on the same game pixel that is drawn under it, for
the button messages and for SDL's own pointer reads, with bars and with stretch.**

### `tests/test_fish_window.py` (Unicorn, the real DLL rebuilt byte for byte, the real SDL.dll)

- **Maths:** a `stretch_fit(cw, ch) = (0, 0, cw, ch)` beside `fit()`.
  - Over `FitMathsTests.SIZES` (they include 1920x1017, 1000x600 and 800x900, which aren't 4:3), the game pixel
    at the centre of each client block maps back to itself:
    `to_picture((2*gx+1)*cw // 1600, 0, cw, 800) == gx` for a spread of `gx`, and the same for `gy`.
  - When enlarged, every game column and row is reachable.
- **The export:**
  - Before install, `FtfpWindowStretch(1)` returns 0 and changes nothing.
  - After install it returns 1. `FtfpWindowStretch(0)` returns 0 and brings the bars back.
- **Drawing:** with stretch, `StretchDIBits` gets destination `(0, 0, cw, ch)` and there are no `FillRect` calls.
  Without stretch, the existing assertions stand unchanged.
- **The mouse, both paths:** re-run `test_mouse_reaches_sdl_in_picture_coordinates` and
  `test_sdls_pointer_and_clicks_agree_at_every_size` with stretch on, with `stretch_fit` in place of `fit`:
  - the messages, through the DLL's window procedure, then SDL's real `WinMessage`;
  - the pointer, through SDL's real `DIB_PumpEvents` → hooked `ScreenToClient` → `SDL_GetMouseState`;
  - the button events and `SDL_GetMouseState` must be the same game pixel at every size.

  A subTest per mode keeps the bars cases exactly as they are.
- **The screensaver:** with stretch on, `enter_borderless` and then a flip draw into the whole monitor rectangle
  (`MONITOR_RECT`). A click at a monitor corner maps to (0, 0) / (799, 599).

### `tests/test_scaled_window_clicks.py` (the whole game path)

Run `test_every_tank_button_and_arrow` and `test_a_fish_carried_to_every_tank` in both modes over its `SIZES`
(1920x1017 and 1366x705 are where stretch and bars differ most). Every tank button, arrow and carried fish must
reach its control when stretched.

### `tests/test_sharp_picture.py`

- **Source rows:**
  - Fish's source reads `Stretch` with the same `GetPrivateProfileIntW` call as Plant's;
  - it asks `FtfpWindowStretch`;
  - it no longer sets `sp_stretch = 0` unconditionally.
- **The ini:** extend `test_the_ini_holds_the_settings_windows_choice` to the Fish manifest, with path
  `Fish Tycoon Fix Patcher DLLs/Sharp Picture.ini`. The same `Stretch=0/1` rows.
- **The Direct3D harness** (`test_fish_draws_in_maximizable_windows_rectangle`): add Fish cases with
  `stretch=1` (1920x1080, 2560x1440, and a non-4:3 one such as 1366x705). Assert `rect == (0, 0, w, h)`, which
  is exactly Maximizable Window's stretched `f`. The bars cases keep comparing with `fit_picture`.
- **The flip in Unicorn** (`test_fish_flip` area): run `FtfpStartup` with a stub `Maximizable Window.dll` export:
  - with `Stretch=1` in the ini, the stub is called with 1;
  - with `Stretch=0`, or no ini, it's called with 0 or not at all;
  - with the export missing, nothing fails and bars stay.

### Live check (main PC, laptop 1)

Maximize on a 16:9 screen with Stretch to Screen, and again with the filter turned off:

1. The picture fills the window.
2. The game's own cursor sits under the Windows pointer at all four corners.
3. Tank Six's button opens Tank Six, not the Trophy Case (the old `test_scaled_window_clicks` bug).
4. The screensaver fills the monitor, and a click ends it.

## 4. What gets rebuilt and re-pinned (main PC)

Laptops commit source only, so all of this is the main PC's job.

0. **Install MSVC 14.51.36231 first.** Both build scripts pin it for byte-identical output (`/Brepro`).
   `build_ftfp_sharp_picture.ps1` *falls back to the newest MSVC* if 14.51 is missing. That would build, but it
   would not match byte for byte and the rebuild tests would fail. So install it, and the owner approves the UAC
   prompt. Windows SDK 10.0.26100.0 as now.
1. **Maximizable Window.dll:**
   - `scripts/build_ftfp_fish_window.ps1` builds `assets/fish_tycoon_window/Maximizable Window.dll`;
   - `python scripts/pin_fish_window.py "<vanilla Fish Tycoon folder>"` re-records it, and re-records
     `DS Exclusive Fish.dll`. That DLL's bytes don't change; it loads Maximizable Window by name.
   - The executable pins it rewrites come out with the same values, because the exe holds the DLL's name, not its
     bytes. A diff of `patched_sha256_by_settings` should be empty; check that.
2. **Sharp Picture.dll (Fish):**
   - `scripts/build_ftfp_sharp_picture.ps1` builds both games' DLLs. **Plant's must come out byte-identical**,
     because nothing in its source or `common/` changes. Check its SHA-256 against the manifest before pinning.
   - `python -X utf8 scripts/pin_sharp_picture.py` re-records Fish's `Sharp Picture.dll`. It's a loader tail, so
     no executable pin changes. `Upscaled Art.dll` is unchanged.
3. **Not rebuilt:** Big Window.dll, DS Exclusive Fish.dll, every Plant DLL, and the shaders.
4. Then run `test_fish_window`, `test_scaled_window_clicks`, `test_sharp_picture`, `test_screensaver_clicks`,
   `test_big_window` and `test_every_patch` (the main PC runs the long emulator suites).

## Owner questions

Only one, and it has a recommended default: should the screensaver stretch over the whole monitor when Stretch to
Screen is on? Recommended: yes, the same as the window. That needs no extra code.
