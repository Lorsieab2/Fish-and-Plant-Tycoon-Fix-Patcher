# HD art: pictures left out, and the proof that no game loads them

`src/hd_art_pipeline/ft_config.py` and `pt_config.py` list every picture each game shows. `fp_config.unused()` lists the files in each game's folder that they leave out. This page shows that none of those files is ever loaded.

VV's `docs/wip/hd-art-pipeline.md` (at 5d3ab44) has no evidence table for left-out pictures, so each file below gets one row saying what was checked and what was found.

The checks used the vanilla copies in `C:\Claude Worktrees\FP\hd-game-copies`. They were read only, and no game was run.

## How each file was checked

1. **Whole name and stem in the executable.** Every printable string in `Fish Tycoon.exe` / `Plant Tycoon.exe` was searched, ASCII and UTF-16, ignoring case. The search covered:
   - the file's stem;
   - the stem without trailing digits;
   - the stem up to its last `_`, which would catch a name built from a prefix.

   A row says "no hit" only when none of these is in the executable. Where a fragment is found, the row names the full string that contains it, and that string belongs to a different picture.
2. **Names built at run time.** Every printf format in each executable was listed, and each picture-name format was traced to its caller:
   - **Fish Tycoon** has 24 formats. `%s%s` (0x410724) and `%s%s%s` (0x410692) only join the art folder and a name the caller already has. `%s%d` (0x41D935, 0x4238B6, 0x427A1B) is string-table line 7 plus a number, which is money text. `%s%d.ldw` names save files. The rest are messages. No picture name is built from a number.
   - **Plant Tycoon** has 24 formats. `%s%d%d%s` (0x40A12F) builds `<stem><i><j>.png` for the multi-file grids: `male_bodies` / `female_bodies` (2 x 1 files, 32 x 10 cells; constructor at 0x43807D / 0x4381A1) and the actions sheets. Those files are in the configs. `%s%s` / `%s%s%s` (0x4118C4, 0x411832) join the folder and a name. `%s%s` (0x419BB3) and `%s%d` (0x42968C, 0x43474B) are string-table line 0x1A1 plus a number, which is text. `%s%d.ldw` names save files.

   Neither game has per-species or per-level picture folders.
3. **Other files that could name pictures.** These were searched for the same fragments, and none names a left-out picture:
   - every non-picture file in each game folder: Plant's `ldw.ini`, both Readmes, the DLLs, the sounds, and Fish's `ft.dat` members that are not pictures (`DRM/stylesheet.css`);
   - the patcher's DLL sources (`native/**/*.c|h|json|ini|txt`).

   Plant's strings (`sm.xml`, "String Table") are text and name no pictures.

## Fish Tycoon (22 files, plus Images\DRM)

| file | in the exe | other files | result |
|---|---|---|---|
| custompopup_bullet_button_off.png | no hit | no hit | never loaded |
| custompopup_bullet_button_on.png | no hit | no hit | never loaded |
| delete me.png | no hit | no hit | never loaded |
| item_fishfood.png | only the prefix `ITEM_`, in 27 other full `ITEM_*.png` names | patcher DLLs: other full `ITEM_*` names only | never loaded |
| item_orangebeaker.png | same as above | same | never loaded |
| options_lite_bg.png | no hit | no hit | never loaded |
| plant3a.png | no hit | no hit | never loaded |
| plant3b.png | no hit | no hit | never loaded |
| species_connectbar1.png | only `SPECIES_BG.bmp` and a web query string | DLLs: `species_` in code identifiers only | never loaded |
| species_connectbar2.png | same | same | never loaded |
| species_grandparentframes.png | same | same | never loaded |
| species_keypad.png | same | same | never loaded |
| species_parentframes.png | same | same | never loaded |
| species_pricebar.png | same | same | never loaded |
| species_seabed.png | same | same | never loaded |
| species_specimenframe.png | same | same | never loaded |
| supplyshop_bg_png.png | only `supplyshop_BG_OUT.bmp` | no hit | never loaded (the shop uses the .bmp) |
| tankobject_coral_red.png | no hit | no hit | never loaded |
| tool_dropper_grid.png | no hit | `ftfp_ds_store.c` names only `TOOL_dropper_{RADIOACTIVE,REVIVAL,CLONAFISH,MUTA_FIN,MUTA_BODY}` | never loaded |
| ui_maintank_top_lite.png | only `UI_MAINTANK_TOP_PNG.png` | no hit | never loaded |
| xhand.png | no hit | no hit | never loaded |
| yellowcoral.png | no hit | no hit | never loaded |

Also left out, as the plan says:
- `Images\DRM\` (30dayguarantee.gif, canyoufind.jpg, ft.jpg, FTpre_reminder.jpg, logo1.gif): DRM pictures;
- `icon.bmp`: the window icon, which Windows draws.

## Plant Tycoon (10 files)

| file | in the exe | other files | result |
|---|---|---|---|
| 30dayguarantee.gif | no hit | no hit | never loaded (DRM) |
| bushDetailE.png | only `bushDetailE2.png` | no hit | never loaded |
| font_triplex_sanslightlin_bold_16pt.png | no hit | Fish Tycoon's Unicode DLL only (it loads Fish's own font) | never loaded |
| ldwarialbold.png | no hit | no hit | never loaded (text_maker: no glyph table) |
| logo1.gif | only `logo1.png` (in the configs) | no hit | never loaded |
| main_wide_button.png | no hit | no hit | never loaded |
| paddington_tt_18.png | no hit | Fish Tycoon's DLLs only | never loaded |
| PTfontbig.png | no hit | no hit | never loaded (text_maker: no glyph table) |
| PTwinbuy.gif | no hit | no hit | never loaded (DRM) |
| Test Plant Parts.jpg | only `Test Plant Parts.png`, `_dead.png` and `_mask.png` (in the configs) | no hit | never loaded |

`icon.bmp` is also left out: it is the window icon, which Windows draws.

## Named by the game but not present

Plant Tycoon's sprite table names five files that are neither in the game nor in the patcher, so there is no art to make for them: SPLASH2_BG.jpg, SPLASH3_BG.bmp, MenuButtonMain.png, wheel-barrow.png and collection_jar_leaves.png.

The Steam asset set (`add_missing_ldw_assets`) only adds files the game lacks, and the LDW folder already has every one of its 250 pictures, so none of them is shown.
