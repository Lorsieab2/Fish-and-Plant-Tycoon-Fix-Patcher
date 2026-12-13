# Porting VV's HD renderer to Fish Tycoon and Plant Tycoon: the plan

Status: plan only, 2026-12-12, written by FP laptop 2 for the FP main PC. No code. The renderer and every DLL part
are the main PC's work; laptop 2 does the packager (`laptop2/hd-packager`).

Sources:
- VV `feat/hd-shadow-renderer-vv1` at 94ebfaa:
  - `native/vvfp_sharp_picture/hd_render.h` (the hooks, recording, replay);
  - `vvfp_sharp_picture.c` (the frame);
  - `hd_art.h`, `hd_index.h`, `hd_registry.h`, `hd_math.h`;
  - `docs/wip/hd-patcher-contract.md`;
  - `src/package_hd_art.py`.
- FP `origin/main` (930d8ce), for the DLLs it would sit beside.
- FP `origin/feat/hd-art-swin` (5c898aa), for the art (`assets/hd_art/{ft,pt}/{2x,4x}/listing.json`).

Every address below was read from the vanilla exes in `game-copies\Vanilla Games` with capstone. No game was run.

Labels:
- **proved**: read in the vanilla code, or in FP code that already runs these sites;
- **likely**: strong evidence, not checked to the end;
- **unknown**: needs a check, usually live on the main PC.

## 1. The design, and why it fits FP

VV's renderer leaves the game drawing its own 800x600 picture on the CPU. Each of the game's drawing routines is
hooked at its entry and records what it draws, in order, with the game's own arithmetic. At the frame's present, the
GPU replays those commands at K pixels per logical pixel (K = 2 or 4), using the HD art where it exists. The result is
shown in the window with the filter's black bars or stretch. Any failure stops HD for the session, and the AI 4K
Filter draws as before.

Fish Tycoon and Plant Tycoon run on the same LDW engine as Virtual Villagers: the same loader, blitters, rectangle
fill, line, tinted blitter and colored font. **Every one of VV's six entry hooks has a match in both FP games, with
the same calling convention and stack size** (§2). FP's own Upscaled Art (`native/common/upscaled_art.h`) already
hooks four of these sites in both games, so the sites run in FP code today.

Where FP differs:
- **Fish Tycoon is SDL 1.2**: different surface layout, 16-bit rectangles, a different blend model, the frame shown
  by `SDL_Flip`, and the screen made by `SDL_SetVideoMode` (§3).
- **Fish's graphics object is laid out differently**: its clip rectangle is at +0x38, not +0x60 (§2.1).
- **FP has companions that change what pictures look like at load** (Blue Dead) and its own picture companions
  (Upscaled Art, Maximizable Window, Big Window) (§6).

## 2. The sites

### 2.1 The graphics object (VV's `gfx`, `this` of every draw)

| field | VV1 | Fish | Plant | |
|---|---|---|---|---|
| the surface draws go into (the screen) | +0x30 | +0x30 | +0x30 | **proved**: Fish 0x403D31 stores `SDL_SetVideoMode`'s result there and 0x40872F flips it; Plant 0x404665, Ex blitter |
| clip x1, y1, x2, y2 | +0x60 | **+0x38, +0x3C, +0x40, +0x44** | +0x60, +0x64, +0x68, +0x6C | **proved**: the rectangle fills, Fish 0x40361E-0x40366C, Plant 0x40387E-0x4038CC |
| logical width, height | +0x08, +0x0C | +0x08, +0x0C | +0x08, +0x0C | Fish **likely** (pushed into `SDL_SetVideoMode` at 0x403D3D/0x403D40); Plant **likely** (same layout as VV from +0x30 on) |

The Ex blitters (Fish 0x4045C5, Plant: same pattern) clamp against the **target surface's** w and h (SDL_Surface +8
and +0xC). VV's `hd_ex_scaled` takes the gfx's +8/+0xC. That is the same value for the screen, but not for an
offscreen target. **unknown**: check which the scaled path really uses before reusing `hd_ex_scaled` as is.

### 2.2 Entry hooks (in memory, all or none, first whole instructions checked and copied to the trampolines)

| VV hook | VV1 | Fish entry, stock bytes | Plant entry, stock bytes | ret | |
|---|---|---|---|---|---|
| H1 picture loader (image, name) | 0x40A530 | 0x409AB0 `81 EC 40 01 00 00` | 0x40A4D0 `81 EC 40 01 00 00` | 4 | **proved** (Upscaled Art hooks both) |
| H2 Ex blitter (src, x, y, sx1, sy1, sx2, sy2, alpha, scale, centred) | 0x403D70 | 0x4041C0 `83 EC 4C D9 EE` | 0x404610 `83 EC 5C D9 EE` | 0x28 | **proved** (Upscaled Art hooks both) |
| H3 tinted blitter (sprite, x, y, sx1, sy1, sx2, sy2, tint, alpha, scale) | 0x408C60 | 0x408240 `83 EC 34 53 8B D9` | 0x408820 `83 EC 34 53 8B D9` | 0x28 | **proved**: bytes, ret, and it calls Lock, MapRGBA and the twin below |
| H4 rectangle fill (int rect[4], r, g, b, a) | 0x403240 | 0x403610 `83 EC 0C 55 56` | 0x403870 `83 EC 14 55 56` | 0x14 | **proved**: clips the rect in place against gfx clip, `SDL_FillRect` (Fish 0x403750, Plant 0x4039A5), `SDL_MapRGBA` |
| H5 line (x1, y1, x2, y2, r, g, b, a) | 0x403460 | 0x4038C0 `83 EC 18 8B 44 24 24` | 0x403B00 `83 EC 18 8B 44 24 24` | 0x20 | **proved**; a straight line calls the rectangle fill (Fish 0x4039B4, Plant 0x403BF4), as in VV |
| H8 colored font copy (font, color) | 0x402510 | 0x402730 `83 EC 0C 56 8B F1` | 0x402700 `83 EC 0C 56 8B F1` | 4 | **proved**: bytes, one caller each (the text's 0x40884A / 0x408E8A, which Upscaled Art hooks); it makes the copy with `SDL_CreateRGBSurface` (Fish 0x4027C3, Plant 0x402793) |

The **twin Ex blitter** is Fish 0x405FC0 (`83 EC 4C D9 EE 8B D1`) and Plant 0x406280 (`83 EC 5C D9 EE 89 0C 24`).
- Its only caller is the tinted blitter (Fish 0x40853F, Plant 0x408B1F). This is VV's "0x405AD0: the Ex blitter's
  scaled body, tinted (not reached in stock)", **proved** by its single caller.
- So, as in VV, the H3 hook records the tinted draw itself and suppresses the inner draws. The twin needs no hook of
  its own.
- **unknown**: VV's H3 decides "the hook tints it itself" from the image's hit-test flag (`image[4]`). FP's tint first
  calls 0x4076B0 (a clip) and then 0x4095D0 on the sprite before branching. Read that branch before copying the
  condition.

### 2.3 Import-slot hooks

| VV | Fish (SDL.dll 1.2) slot / thunk / callers | Plant (SDL2.dll 2.0.3) slot / thunk / callers | |
|---|---|---|---|
| H6 `SDL_UpperBlit` | 0x44018C / 0x42A600 / 4: 0x4041AE plain blitter, 0x404283 Ex, 0x40606F twin, 0x408946 text | 0x46520C / 0x44E696 / 5: 0x4045F4, 0x4046DB, 0x406335, 0x408F7C, 0x403FFC (screenshot) | **proved** (Upscaled Art hooks both slots) |
| H7 `SDL_FreeSurface` | 0x440178 / 0x42A5E2 / 3 | 0x46517C / 0x44E66C / 5 | **proved** |
| `SDL_CreateRGBSurface` (screen, loader stand-in, temps) | 0x440174 / 0x42A5DC / 2: the font copy, the loader stand-in (0x409C8D). **Not the screen** | 0x465178 / 0x44E666 / 4: font copy, screenshot 0x403FB7, **screen 0x407E5B** (in 0x407DC0), loader stand-in 0x40A6B2 | **proved** |
| `SDL_ConvertSurface` (temps outside the loader) | not imported; the loader converts with `SDL_DisplayFormatAlpha` / `SDL_DisplayFormat` (0x409CB6 / 0x409CBD) | 0x465198 / 0x44E744 / 1: only inside the loader (0x40A6E0) | **proved**: no conversion outside the loader in either game, so FP does not need VV's `hd_convert` hook |
| H9 the frame | `SDL_Flip` 0x4401C8 / 0x42A62A, one call 0x408736 (the gfx +0x30 surface) | the frame routine 0x404050: `SDL_UpdateTexture` 0x404065 (rect NULL), then Clear 0x40406E, Copy 0x40407F, Present 0x404088 | **proved**; Plant's frame routine is VV's, byte for byte in shape |

Loader ranges for VV's return-address tests (`HD_LOADER_LO/HI`, which tell the stand-in from a temp):
- Fish 0x409AB0-0x409CF0; Plant 0x40A4D0-0x40A720. **likely**: the next function starts there.
- Plant's screen maker range is 0x407DC0-0x4081A0. **likely**.

Draws the hooks don't see. Every other `SDL_LockSurface` caller only **reads** pixels:
- Fish 0x409D10 (`SDL_GetRGBA`);
- Plant 0x40A740 (`SDL_GetRGBA`) and 0x4037B0 (`SDL_GetRGB`, from 0x407AE2).

That makes the list complete for the vanilla games (**proved** by the callers list). VV's "anything drawn another
way" risk is then only the companions (§6).

## 3. Fish Tycoon: what SDL 1.2 changes in the renderer (all **proved** from SDL 1.2's layout and FP's Fish DLLs)

- **Rectangles are `SDL_Rect {Sint16 x, y; Uint16 w, h}`.** The Ex blitter builds them with 16-bit stores
  (0x40420C-0x40423B), and Upscaled Art's `blit_fn` takes `short *`. VV's `hd_upper_blit` reads ints: Fish needs a
  16-bit copy of it.
- **The surface layout:**
  - pitch is a `Uint16` at +0x10;
  - the clip rectangle is 4 x 16-bit at +0x20 (SDL2: 4 x int at +0x24);
  - the format's bpp is at +4, and its masks at +0x10;
  - `common/upscaled_art.h`'s `UA_SDL2` macros already hold both layouts.
- **Blending:**
  - SDL 1.2 has no `SDL_GetSurfaceBlendMode`, `AlphaMod` or `ColorMod`, which VV's `hd_sdl_blend` calls.
  - Blending comes from the surface's flags (`SDL_SRCALPHA` 0x00010000, `SDL_SRCCOLORKEY` 0x00001000) and the
    format's per-surface alpha and colorkey.
  - The game's pictures come from `SDL_DisplayFormatAlpha` (per-pixel alpha, `SDL_SRCALPHA`), or from
    `SDL_DisplayFormat` (opaque).
  - Fish needs its own `hd_sdl_blend` that maps those flags to HD_BLEND_COPY or HD_BLEND_SDL_PIXEL. **likely**: those
    are the only two cases the game makes. **unknown**: whether anything sets a colorkey or a per-surface alpha.
- **The screen:**
  - It is SDL's video surface from `SDL_SetVideoMode`, not an `SDL_CreateRGBSurface`.
  - SDL frees the old one itself on the next mode change (the Fullscreen option 0x403D27/0x403D4B, the screensaver
    0x40877C), never through the `SDL_FreeSurface` import.
  - Recommended: decide "the screen" at each recorded draw from `SDL_GetVideoSurface()`. The game doesn't import it,
    but the vanilla SDL.dll exports it (**proved**). Drop the old SCREEN record when it changes.
  - This needs no `SDL_SetVideoMode` hook. That slot already carries Maximizable Window and Big Window (§6).
    **likely**.
- **Full screen is a real 800x600 display mode.** HD (like the filter today) has nothing to add there and must step
  aside. Fish Sharp Picture already skips full screen and exact 800x600 windows. HD helps Fish only in a window bigger
  than 800x600, which needs Maximizable Window. **proved** (ftfp_fish_sharp_picture.c, `scaled()`).
- **The frame:**
  - At `SDL_Flip`, HD replays and presents in Maximizable Window's rectangle (its black bars, rounded the way it
    rounds them), so every click lands where it did. Fish Sharp Picture does exactly this today.
  - Its window procedure redraws on WM_PAINT. HD needs the same: present the last replayed target again, with no new
    recording. **proved** that Sharp Picture does this; **unknown** for HD.
  - Fish has no frame texture, so VV's `hd_take_frame` has nothing to do in Fish.

## 4. Where HD lives, and the chain order

VV puts the renderer inside its filter DLL ("VVFP Sharp Picture.dll"). The filter owns the frame hooks, and when HD
fails the filter takes over the same frame. **Recommended for FP: the same, inside each game's "Sharp Picture.dll"**
(`native/ftfp_fish_sharp_picture`, `native/ftfp_plant_sharp_picture`). That way:
- the frame chain stays as it is: Fish Maximizable Window → Sharp Picture on `SDL_Flip`; Plant Sharp Picture on its
  five SDL2 slots;
- the shared `Sharp Picture.ini` carries `HDScale=` and `HDBudgetMB=` (contract §b) beside the existing `Style=`,
  `Strength=` and `Stretch=`;
- "HD on" installs Sharp Picture.dll even with the filter off (contract §c, `upscaling_companion_needed`).

The entry hooks (§2.2) belong to no other FP DLL except Upscaled Art and Blue Dead (§6). The two loaders and the
draw routines are free otherwise. The search covered every FP DLL source on main. **proved**.

Sharp Picture.dll is a loader tail (`loader_tail`, src/ds_fish_loader.py `with_tails`), so HD installs after every
non-tail companion. Its entry checks find stock bytes unless Upscaled Art is on.

Answering the mouse:
- Plant's Big Window asks `FtfpSharpPictureRect` where the picture is.
- While HD draws, that answer must be HD's rectangle, the same fit as the filter (VV: `VvfpSharpPictureRect` reads
  `g_active`, which HD shares).
- Fish: Maximizable Window maps the mouse for its own rectangle, and HD draws in it.

## 5. How the art is found (contract §0, §a)

- **Repository**:
  - FP has `assets/hd_art/{ft,pt}/{2x,4x}/listing.json` (format `vvfp-hd-art-listing`, version 1) and the PNGs on
    `feat/hd-art-swin`.
  - Fish 4x: 328 pictures (164 grid, 158 whole, 6 glyphs).
  - Plant 4x: 251 pictures (173 whole, 76 grid, 2 glyphs).
  - No part files; the largest texture side is 5640 (ft) and 7800 (pt), so nothing needs tiles at 8,192.
  - BC3 candidates (whole, both sides 512 or more): 17 in ft, 27 in pt.
- **Game copy**: `<Game> Tycoon Fix Patcher DLLs\HD Art\<k>x\` beside Sharp Picture.dll, holding `listing.json`, the
  PNGs, the `.dds` and `index.txt`, made by `package_hd_art.install`. That is laptop 2's next job, on
  `laptop2/hd-packager`.
- **Names**: index.txt names a picture by its file name in lower case. Both games' loaders take a name and open
  `\images\<name>`:
  - Fish falls back to `Assets\ft.dat`, read from memory with `SDL_RWFromMem` (0x409BF1) and `IMG_LoadTyped_RW`;
  - Plant's loader has the same memory path (`SDL_RWFromMem` 0x40A61C). The vanilla Plant copy ships no archive,
    so in practice it opens `Images\` (**likely**).
- **The run-time check** (contract §a.3, the FNV of "the file the game opened"):
  - It works for any picture loaded from `Images\`: all 242 of Plant's listed game pictures are loose files there.
  - **Fish is different. All 237 of its listed game pictures are members of `Assets\ft.dat`**, a plain (unencrypted)
    zip of 516 entries. The vanilla `Images\` holds none of them. Each member's SHA-256 equals the listing's
    `source_sha256`. **proved**, from the vanilla copy.
  - So in Fish there is no file to hash for those pictures. The DLL must hash the member bytes the loader hands to
    `SDL_RWFromMem` (0x409BF1), or whichever loose `Images\` file the loader opened instead (a loose file wins).
  - The packager writes index.txt's `fnv` from those same member bytes (laptop2/hd-packager does this). A Fish
    picture whose bytes the DLL cannot see must keep its original art, never count as a match.
- **Patcher pictures**:
  - The listings key them as `ftfp/Images/...` (91) and `ptfp/Images/...` (9), not VV's `vvfp/<name>`.
  - `install` maps them to the patcher's repo files through `extra_sources`. The packager port handles the prefix.
  - Some replace a game picture of the same file name (pt `ptfp/Images/flowers64x64_grid.png`, "patcher art replacing
    the game's"), so two listing entries share one index name. `install` must keep only the one whose source matches
    the file actually in the game copy (patch-time source check). **proved** that the duplicates exist; handled in
    the packager.

## 6. Living with FP's other picture companions

| companion | what happens with HD on | |
|---|---|---|
| **Sharp Picture / AI 4K Filter** | HD lives inside it (§4). HD off: the filter exactly as released. HD on: HD draws every frame; if it fails, the filter draws from the next frame on. | design |
| **Maximizable Window (Fish)** | Needed for HD to show at all in Fish (§3). HD draws in its rectangle; its mouse mapping is untouched. Its GDI drawing doesn't run while Sharp Picture draws. | **proved** for the filter, the same path for HD |
| **Big Window** | Fish: only the window's size (`SDL_SetVideoMode` slot), no conflict. Plant: the mouse through `FtfpSharpPictureRect`, which HD must answer while it draws (§4). | **proved** |
| **Upscaled Art** (Style=upscaled-art) | **The same sites**: loader, Ex blitter, the font-copy call, `SDL_UpperBlit`, `SDL_FreeSurface` and the frame. Both check stock bytes, so whichever installs second refuses (all or none). Nothing breaks, but only one works. HD replaces it. | **proved** |
| **Blue Dead (Fish, Plant)** | It tints the dead sheets' **pixels at load** (Fish: the `SDL_DisplayFormatAlpha` call 0x409CB6; Plant: the `SDL_ConvertSurface` call 0x40A6E0). The file on disk is unchanged, so the FNV check passes and HD would draw the HD art in the **stock** colors: dead fish and plants lose their blue or red. Listed dead sheets: ft `fish_adult_dead_grid.png`, `fish_teen_dead_grid.png`, `ftfp/Images/FISH_DS_adult_dead_Grid.png`; pt every `*_dead.png`. **Must be handled.** Agreed by the main PC (2026-12-12): with Blue Dead on, the patcher leaves those sheets out of index.txt (a per-build choice, not two art sets), so they draw from their own (tinted) 1x pixels at k. Better, later: tinted HD copies made at patch time, the way the contract §e makes skin tones. | **proved** conflict |
| **Unicode Text** | Draws through the game's thunks (`GAME_SDL_CREATE` 0x42A5DC / 0x44E666 and the blit/free thunks), so the import-slot hooks record its glyph surfaces as TEMP pictures drawn from their 1x pixels at k. Its `*_unicode.png` sheets are in the listings (ft 3, pt 1); whether it loads them through the game's loader (so HD art applies) is **unknown**. | **likely** safe |
| **Plant's screenshot** (0x403F30: a temp surface, the screen blitted into it, `SDL_SaveBMP_RW`, freed) | Recorded as an offscreen draw from the screen and freed: wasted work, and screenshots stay 800x600 from the CPU picture. | **likely** harmless |
| Translations, Time Controls, the store and tank DLLs | They draw through the game's routines or not at all. | **likely** no conflict |

**Which FP kit pieces HD replaces.** Upscaled Art, in full:
- `native/common/upscaled_art.h`, `native/ftfp_{fish,plant}_upscaled_art`;
- `src/upscaled_art.py`, `src/picture_kit/upscaled_art.py`;
- the "Upscaled Art\" folder art;
- the `Style=upscaled-art` choice.

VV's owner cancelled Upscaled Art there ("cancel them. the filter is fine", 2026-12-09). Recommended: retire it in FP
when HD ships, and never offer both. That's the owner's call, through the main PC.

The filter (`common/sharp_picture.h`, the picture kit's) stays: it is HD's fallback.

## 7. What to copy from VV, and what is FP's own

- **Byte for byte**:
  - `hd_registry.h`, `hd_index.h`, `hd_art.h` (index.txt, tiles, the budget);
  - `hd_shaders.hlsl` and its generated headers;
  - the log ("HD Graphics Log.txt" beside the DLL).
- **Per game**:
  - the site table (§2.2) in place of `HD_VV1`;
  - the gfx clip offset (Fish +0x38);
  - the loader and screen-maker ranges;
  - Fish's SDL 1.2 surface accessors, 16-bit blit rectangles, blend mapping and screen rule (§3);
  - Fish's frame at `SDL_Flip`, with the WM_PAINT redraw.
- **`hd_math.h`** (the game's own scaled-draw arithmetic):
  - FP's Ex blitters are another compile (`sub esp,4Ch/5Ch; fldz`, against VV's `sub esp,60h; fld [esp+80h]`).
  - `common/upscaled_art.h` already mirrors FP's scaled and faded draws, and is tested against the game code in
    Unicorn (`tests/fish_draw_emulator.py`).
  - **unknown** whether VV's `hd_ex_scaled` gives the same rectangles. Compare it with upscaled_art.h's geometry in
    the emulator before trusting it.
- **Tests**: VV's `tests/test_hd_renderer.py` style, on FP's Unicorn harness (`tests/fish_draw_emulator.py`,
  `tests/test_every_patch.py`'s World). Record a frame, replay it at K = 1, and compare it with the CPU picture pixel
  for pixel, as VV's 1x reference does.

## 8. Open items (the **unknown** and **likely** above)

1. FP's tinted blitter: which branch calls the twin, and what replaces VV's `image[4]` hit-test test (0x4076B0,
   0x4095D0).
2. The Ex blitters' clamp: target surface w and h, or gfx +8/+0xC, for offscreen targets.
3. `hd_ex_scaled` against FP's arithmetic (upscaled_art.h, emulator).
4. Fish blend flags: any colorkey or per-surface alpha in use.
5. Fish screen via `SDL_GetVideoSurface()` across the Fullscreen option and the screensaver (live).
6. Fish's run-time FNV of ft.dat members, the buffer passed to `SDL_RWFromMem` at 0x409BF1 (§5; the packager
   side is done on laptop2/hd-packager).
7. Unicode Text's sheets: loaded through the game's loader or not.
8. Blue Dead: agreed. The packager leaves the dead sheets out of index.txt when Blue Dead is on
   (laptop2/hd-packager).
9. Live, main PC:
   - Fish at 2x/4x in a maximized window;
   - Plant at 2x/4x, windowed and full screen;
   - the GPU memory at 4x on an integrated GPU (contract's table: VV1 4x with BC3 is 0.81 GB; FP's sets are smaller:
     ft 328 and pt 251 pictures).
