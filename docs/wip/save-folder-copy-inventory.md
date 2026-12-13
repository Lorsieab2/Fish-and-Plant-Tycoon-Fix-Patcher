# Custom save folder: every file a Fish or Plant copy keeps (inventory)

Status: inventory only, 2026-12-12, FP laptop 2. Read only; no code changed. Base: origin/feat/save-folder e623a51.

**The requirement** (the owner, via VV): "how about existing files and backups and everythng? i want that too!"
Switching a copy's save folder must COPY, never move, every file the game and the patcher keep for that copy,
wherever it lives: saves, backups, patcher data and logs. The files go into the new root in the same layout,
verified, with one question for same-named files. A "Copy Everything Here Now" button re-runs the copy. VV's
approach is on VV PR #994 (docs/wip/custom-save-folder-plan.md §6); FP will mirror it.

**Words used below:**
- *copy*: one patched game folder, with its exe `<stem>.exe`;
- *stem*: the exe's name up to its first dot (`save_folder.exe_stem`);
- *DLL folder*: `<copy>\Fish Tycoon Fix Patcher DLLs` or `<copy>\Plant Tycoon Fix Patcher DLLs`;
- *root*: the folder that stands in for Documents (Documents itself when nothing is chosen);
- *save folder*: `<root>\LDW\<stem>`.

**How redirection works today:**
- Inside the game, "FTFP Save Folder.dll" (`native/vvfp_save_folder/vvfp_save_folder.c`, `VvfpStartup`) hot-patches
  shell32's eight Documents lookups. So every Documents path the game **and every FP companion DLL** asks for
  answers the chosen root, and everything they write under Documents goes to the new save folder from the next
  start on.
- The patcher itself (Python) is not redirected. It finds saves through `save_tools.save_folders`, which searches
  Documents\LDW and then each remembered root's LDW (`save_folder.ldw_folders`).
- The switch (`save_folder.plan_switch` / `apply_switch`, from `save_folder_window.change`) already copies, verified
  by size and SHA-256, **every file and subfolder of `<old root>\LDW\<stem>`** to `<new root>\LDW\<stem>`:
  - one question when the target holds same-named files (`clash_lines`, keep copied or existing);
  - the target's same-named files are backed up first to `<new root>\LDW\Save Folder Backups\<stem> <date>`;
  - every step is logged, and the choice file is written last.

  So most of the list below is **already copied**. The gaps are in §3.

## 1. Per copy, under the save folder (`<root>\LDW\<stem>\`): follows the root, copied today

| what | path pattern | written by | moves with the root today | copy on switch |
|---|---|---|---|---|
| Stock saves | `<stem>\Fish Tycoon<n>.ldw` / `Plant Tycoon<n>.ldw`. `0` is the settings and slot names; slot k is `k`, `k+20` and `k+40` (`save_tools.FORMATS`, `slot_file_offsets (0, 20, 40)`) | the game (`%s%d.ldw`, under `SHGetSpecialFolderPathA`) | yes (in-game redirect) | yes, already (whole folder) |
| The game's log | `<stem>\ldwLog.txt` (seen in Plant folders; Fish's exe names it too) | the game | yes | yes, already |
| Plant's tray file | `<stem>\VSTray4.vst` (seen in every Plant save folder) | the game (Plant) | yes | yes, already |
| Player-made and sync copies | `<stem>\Fish Tycoon4 - Copy.ldw`, `...-LAPTOP-XXXX.ldw` (OneDrive conflict copies), `ldwLog-<PC>.txt` | the player / OneDrive | n/a | yes, already (every file is copied) |
| Patcher data (per slot) | `<stem>\Fish Tycoon Fix Patcher Data\<what> <slot>.dat` and its `.previous.dat` copy: `DS Fish`, `Tank Animals`, `Auto Upgrades`, `Extra Tanks`, `Extra Supply Slots`, `Ornaments`, `Names` | DLLs, through `CSIDL_PERSONAL`: `ftfp_ds_fish.c:sidecar_path`, `ftfp_ds_store.c:ta_path`, `ds_store/auto_upgrades.h:auto_path`, `ftfp_extra_tanks.c:sidecar_path`, `ftfp_supply_slots.c:sidecar_path`, `ftfp_ornaments.c:sidecar_path`, `common/unicode_names.h` | yes (in-game redirect) | yes, already |
| Patcher data (per slot), Plant | `<stem>\Plant Tycoon Fix Patcher Data\<what> <slot>.dat`: `New Flowers`, `Extra Greenhouses`, `Extra Chemical Slots`, `Plant Upgrades`, `Auto Upgrades`, `Seed Boxes`, `Names` | `ftfp_new_flowers.c:sidecar_path`, `ftfp_extra_greenhouses.c:sidecar_path`, `chem_slots/chem_slots_file.h:chem_file_path`, `ftfp_plant_upgrades.c:sidecar_path`, `plant_upgrades/auto_upgrades.h:auto_path`, `ftfp_seed_boxes.c:sidecar_path`, `common/unicode_names.h` | yes | yes, already |
| Unicode marker | `<stem>\<Game> Tycoon Fix Patcher Data\Unicode Text.ini` (which font level the saves were written with; read by `save_tools.unicode_level`) | `common/unicode_marker.h:unicode_data_folder` | yes | yes, already. **Must** go with the saves: it says how their names are encoded |
| Save Tools backups | `<stem>\Backups\Backup <yyyy-mm-dd hh-mm-ss>\...` (the saves and the Data folder, without Backups itself) | `save_backup.py:_new_backup_folder` (Back Up Saves); `save_tools.py:copy_slot` (set-aside copies, also under `Backups`) | stays in the folder it was made in | yes, already (whole folder, Backups included) |

The Python tools read this folder too (Breeding Guide `breeding_guide.Extras`, Picture Studio
`picture_studio.SIDECAR_FOLDERS`, `pictures_plant.sidecar_path`, `breeding_plant.discovered`). They follow the root
only when it is in the remembered list (`save_folder.remember_roots`).

## 2. Per copy, beside the exe (the DLL folder and the copy folder): stays with the copy, nothing to copy

These live inside the game copy, not under the root, so a switch does not touch them and they stay where they
are. They are already "with the copy" whichever root it uses, so they need no copying.

| what | path pattern | written by |
|---|---|---|
| The save folder choice | `<DLL folder>\FTFP Save Folder.txt` | `save_folder.write_choice` (read by `vvfp_save_folder/save_root.h`) |
| The save folder logs | `<DLL folder>\FTFP Save Folder Log.txt` (in game), `FTFP Save Folder Switch Log.txt` (patcher) | `vvfp_save_folder.c` (its log), `save_folder.switch_log` |
| Patch settings (.ini) | `<DLL folder>\Difficulty Sliders.ini`, `Sharp Picture.ini`, `Dead Colour.ini`, `Tank Counts.ini`, `Greenhouse Counts.ini`, `Extra Greenhouses.ini`, `Extra Nurseries.ini`, `Everything Free.ini`, `Free Upgrades.ini`, `Add Money.ini`, `Time Warp.ini`, `Unicode Text.ini` (Font=, File=, plus the copied font file), `Translation.ini` | written by the patcher when patching (`fish_patcher.py` / `plant_patcher.py` companion plans: `unicode_ini`, `install_dead_colour_ini`, ...; `unicode_font_window.apply_to_copy`; `translations.apply_choice`); `Time Warp.ini` by `time_warp_popup.h:tw_done` in game |
| Companion logs | `<DLL folder>\<Feature>.log`: Big Window, Blue Dead, Click to Deselect, Difficulty Sliders, DS Exclusive Fish, DS Store Items, Extra Chemical Slots, Extra Greenhouses, Extra Supply Slots, Extra Tanks, Multiple Ornaments, No C Cheat, Optimize Prices, Prune Zoom, Sharp Picture, Snail and Curing, Translations, Unicode Text | each DLL's `write_install_log` / `write_log` (`ftfp_translations.c:write_log`, `big_window.h:bw_write_log`) |
| Patch report and marker | `<copy>\FishTycoonBugFixPatchLog.json` / `PlantTycoonFixPatchLog.json`, `.fish_tycoon_bug_fix_output.json` / `.plant_tycoon_fix_output.json`, `PlantTycoonFixRestoreLog.json` | `fish_patcher.apply_manifest`, `plant_patcher.apply_manifest`, `plant_patcher.restore_backup` |
| Re-patch backups | `<copy's parent>\.fish_tycoon_patch_backups\<stamp>\` / `.plant_tycoon_patch_backups\<stamp>\` (the previous exe, its manifest, `previous_output\`) | `fish_patcher.apply_manifest`, `plant_patcher.apply_manifest` |
| Game config | Plant's exe names `ldw.ini`. It is read, probably from the game folder; no write was found | the game |

Neither stock exe uses the registry or AppData: the only folder API is `SHGetSpecialFolderPathA` (Documents), and
no `Reg*` import or `Software\` key was found in either exe.

## 3. Not copied today: the gaps

| what | path pattern | written by | per copy? | copy on switch? |
|---|---|---|---|---|
| Earlier switch backups | `<old root>\LDW\Save Folder Backups\<stem> <yyyy-mm-dd hh-mm>[ (n)]\` | `save_folder.plan_switch` / `apply_switch` (made in the **target** root's LDW at an earlier switch) | yes, by the `<stem> ` prefix | **yes** (the owner: "backups and everything"). Copy each folder whose name starts with `<stem> ` into `<new root>\LDW\Save Folder Backups\`, same name. Careful: `Fish Tycoon` is a prefix of `Fish Tycoon - Modded`, so match the date after it (`^<stem> \d{4}-\d\d-\d\d \d\d-\d\d( \(\d+\))?$`). |
| Older zip backups (v1.0.17) | `<Documents>\LDW\Fish and Plant Tycoon Fix Patcher Save Backups\*.zip` | the old patcher (`save_backup.OLD_BACKUPS_FOLDER`; now read only, by `import_zip_backup`) | no: one folder for both games and every copy | **Suggest no**: it isn't one copy's, and Restore Saves' "Import Older .zip Backup" already brings a zip into a save folder's Backups. If VV copies shared folders, copy it only when absent at the target. |
| The same copy's saves in other roots | `<another remembered root>\LDW\<stem>\` | the game, from an earlier choice | yes | **Question for VV.** The switch copies only the folder **in use**. After A → B → C, B's folder (and anything played there) is left. "Copy Everything Here Now" could offer every remembered root that holds `LDW\<stem>`. |

## 4. Shared by every copy (patcher-wide): not copied

These belong to the patcher install, not to a game copy. They do not change with any copy's root.

| what | path | written by |
|---|---|---|
| Patcher settings (with the remembered roots) | `<patcher>\patcher_local_settings.json` | `tycoon_fix_patcher_gui.App._save_settings` |
| Translations and the choice | `<patcher>\translations\<game>\*`, `<patcher>\translation_choice.json` | `translations.install_file`, `translations_github.download`, `translations.apply_choice` |
| Picture Studio and Breeding Guide picture cache | `<patcher>\Picture Studio Pictures\` (taken from a copy's art) | `picture_image.CACHE_FOLDER` (the cache Picture Studio and the Breeding Guide fill) |
| waifu2x GPU choice | `%LOCALAPPDATA%\picture_kit\gpu.txt` (else the temp folder) | `picture_kit/waifu2x.py:_gpu_choice` |
| Picture Studio and Game Text output | wherever the player saves it (Save PNG / Export PNG file dialog) | `picture_studio.save_png`, `text_maker_window.export` |
| Exported translations | wherever the player saves them | `translations_window.export` |

## 5. Per copy or shared, in one line each

- **Per copy, keyed by the stem**, under the root: `LDW\<stem>\` (everything in §1) and the `<stem> <date>` folders in
  `LDW\Save Folder Backups\`.
- **Per copy, inside the copy**: the DLL folder and the patch report (§2).
- **Shared**: §4, and the old zip backup folder.
- Two copies whose exes have the same stem (`Fish Tycoon.exe` in two folders) already share one save folder in the
  stock game. Copying "the copy's" files then also carries the other copy's saves. That is the stock behaviour,
  but worth one line in the question.

## 6. What the copy step needs (for when VV's approach lands)

1. Keep `plan_switch` copying the whole `<old root>\LDW\<stem>` folder. It already covers saves, logs, the Data
   folder, the Unicode marker and Save Tools backups.
2. Add the old root's `LDW\Save Folder Backups\<stem> <date>` folders (the exact pattern in §3), into the same
   names under the new root, with the same verify, clash question and log.
3. Nothing from the DLL folder or the copy folder (§2): it never leaves the copy.
4. Nothing patcher-wide (§4). Decide with VV about the old zip folder and other remembered roots (§3).
5. "Copy Everything Here Now": run 1 and 2 from the folder in use, plus any other remembered roots' `LDW\<stem>`
   if VV agrees, into the chosen root, and write the choice file last.
