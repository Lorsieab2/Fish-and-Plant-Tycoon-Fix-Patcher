# FP's HD art sets: how big they are in memory

Measured on feat/hd-renderer 028107a (`assets/hd_art/ft|pt/2x|4x`), read only. This is the input for copying VV's
#995 fix (freezes from a fixed budget that frees and reloads pictures, first-draw decodes in the frame, and 4x sets
bigger than a 32-bit game can hold). MiB = 2^20 bytes.

## Method

- Pictures: the entries of each set's `listing.json`. Each PNG's IHDR width and height matched the listing's
  `texture_w`/`texture_h`.
- PNG = the bytes of the `.png` files on disk.
- RGBA = w × h × 4, summed: the decoded size.
- BC3 = ceil(w/4) × ceil(h/4) × 16, summed: every picture compressed, without the 148-byte DDS header.
- "As shipped" = BC3 for the pictures `package_hd_art.uses_bc3` picks (whole pictures, both logical sides ≥
  BC3_MIN_LOGICAL, texture sides multiples of 4), and RGBA for the rest.

## Per set

| set | pictures | PNG on disk | RGBA decoded | BC3 (all) | uses_bc3 | as shipped (BC3 + RGBA) |
|---|---|---|---|---|---|---|
| Fish 2x | 328 | 80.9 MiB | 318.9 MiB | 79.8 MiB | 17 | 225.5 MiB |
| Fish 4x | 328 | 251.0 MiB | 1249.3 MiB | 312.3 MiB | 17 | 875.8 MiB |
| Plant 2x | 251 | 91.9 MiB | 414.1 MiB | 103.7 MiB | 27 | 267.1 MiB |
| Plant 4x | 251 | 281.4 MiB | 1639.6 MiB | 409.9 MiB | 27 | 1051.7 MiB |

Exact bytes (PNG / RGBA / BC3 all / as shipped):
- Fish 2x: 84,826,973 / 334,409,328 / 83,701,920 / 236,489,328
- Fish 4x: 263,225,165 / 1,310,022,528 / 327,505,632 / 918,342,528
- Plant 2x: 96,330,606 / 434,203,216 / 108,693,616 / 280,081,168
- Plant 4x: 295,093,339 / 1,719,291,648 / 429,822,912 / 1,102,803,456

## Largest single picture

| set | picture | size | RGBA | BC3 |
|---|---|---|---|---|
| Fish 2x | ftfp__Images__DS_EEL_HOME_BACK_Grid (and _FRONT_, a grid) | 1296×2144 | 10.6 MiB | 2.6 MiB |
| Fish 4x | the same | 2576×4256 | 41.8 MiB | 10.5 MiB |
| Plant 2x | Images__female_heads_old (and male_heads_old, whole) | 560×3900 | 8.3 MiB | 2.1 MiB |
| Plant 4x | the same | 1120×7800 | 33.3 MiB | 8.3 MiB |

- None of these four is BC3 under the current rule: the eel homes are grids, and the heads fail the logical-size
  rule.
- The full-screen backgrounds are 1600×1200 at 2x and 3200×2400 at 4x: 7.3 / 29.3 MiB RGBA and 1.8 / 7.3 MiB BC3
  each. There are 17 at 4x in Fish and 24 in Plant.

## Per-screen worst case (an upper bound by name, not a trace)

Each game's main screen: one background, plus every sheet that could appear on it, plus the fonts. Groups were picked by file name (fish_, FISH_, DS_ creatures, seahorse...;
heads, bodies, Ananas...); nothing was traced live.

| screen | 2x RGBA | 2x BC3 | 4x RGBA | 4x BC3 |
|---|---|---|---|---|
| Fish tank: maintank bg + 113 fish/creature sheets + 21 decor (plantanim, coral, bubbles, sparkles, DS eel home) + 6 fonts | 168.0 MiB | 42.0 MiB | 648.8 MiB | 162.2 MiB |
| Plant greenhouse: main_bg + 21 plant sheets (heads, bodies, Ananas) + 7 bugs/tables + 2 fonts | 116.5 MiB | 29.1 MiB | 455.4 MiB | 113.8 MiB |

A real tank holds a few species, so the tank figure is far above what one tank needs. It is the bound if every
species' sheets stay loaded.

## What it means for a 32-bit game

- Both 4x sets decoded (1.25 / 1.64 GiB) are more than a 32-bit process can hold beside the game. With BC3 for
  everything they come to 312 / 410 MiB.
- The 4x tank screen bound alone is 649 MiB as RGBA but 162 MiB as BC3.
- The fish, creature and plant sheets are grids and heads, which `uses_bc3` skips today. They are most of the
  per-screen total, so extending BC3 (or a per-cell budget) to grids is where the memory is.
