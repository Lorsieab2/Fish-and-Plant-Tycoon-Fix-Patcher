# laptop2/integration: DLLs to rebuild and re-pin

laptop2/integration is origin/main (930d8ce) with, merged in this order:
- feat/save-folder 4decf78 (fast-forward);
- feat/time-controls a8a3ce5;
- feat/scroll-bars-native 6d178df;
- laptop2/tk-main-thread (5965ba1, then 7d46588, the translations list thread);
- feat/hd-renderer 028107a;
- five docs branches: fish-stretch-plan, hd-renderer-port-plan, scroll-bars-inventory, save-folder-copy-inventory and
  hd-set-sizes.

## Result: no DLL had to be taken from one side over the other

Git never had to choose between two binaries: no merge had a DLL that both sides changed.
- **time-controls into save-folder**: time-controls rebuilt Translations.dll (the census), and nothing on the
  save-folder side touched it.
- **scroll-bars-native**: it rebuilt the four DLLs that include the scroll and Time Warp headers it changed: DS Store
  Items, Store Upgrades and Items, and both Time Controls. Our side changed only native/ftfp_translations since the
  merge base.
- **hd-renderer**: it changed only native/common/hd/*, sharp_picture.h, the four Sharp Picture / Upscaled Art
  projects and their DLLs.
  - Our side changed native/common/scroll_both.h, time_controls_dialog.h and time_warp_popup.h.
  - Neither side's headers are included by the other side's DLLs (followed through every #include).

## Every committed DLL against the merged sources

For each DLL under assets/:
- the commit that last wrote it;
- its sources: its native/<project>/ files, plus every native/common file they include, followed recursively.

None changed after that commit:

| DLL | built at | project |
|---|---|---|
| Translations.dll | a8a3ce5 | ftfp_translations |
| DS Store Items.dll | 6d178df | ftfp_ds_store |
| Store Upgrades and Items.dll | 6d178df | ftfp_plant_upgrades |
| Time Controls.dll (Fish) | 6d178df | ftfp_fish_time_controls |
| Time Controls.dll (Plant) | 6d178df | ftfp_plant_time_controls |
| Sharp Picture.dll (Fish, Plant) | 6e4d22a | ftfp_fish_sharp_picture, ftfp_plant_sharp_picture |
| FTFP Save Folder.dll | b4673fb | vvfp_save_folder |
| every other DLL | unchanged from main | |

- Every companion file's size and SHA-256 in data/fish_manifest.json and data/plant_manifest.json matches the file.
- The translation census rerun on the merged tree (scripts/build_translation_limits.py) writes the committed
  data/translation_limits.json and translation_limits.h unchanged. No translatable text changed across the sides.

## So, for the main PC

- No rebuild is forced by the merge. If a rebuild with 14.52 shows a different binary for any DLL above, the cause is
  the toolset, not the merge. The ones last built at 6d178df / 6e4d22a / a8a3ce5 were built on the main PC already.
- The executable pins (patched_sha256_by_settings) were merged per key, with no key changed on both sides. Re-pin
  them if the full suite's pin tests disagree.

## Merge conflicts resolved

- tests/test_unicode_text.py: the loader tails come from the manifest (4decf78's version). time_controls is one of
  them.
- data/fish_manifest.json, data/plant_manifest.json (scroll-bars-native): three-way merged per setting id, keeping
  the restored order (ds_store after ds_fish, plant_upgrades after new_flowers). The only changes taken were
  scroll-bars-native's new sizes and hashes for its four rebuilt DLLs.
- CHANGELOG.md: both sides' entries kept.
- src/tycoon_fix_patcher_gui.py: the patch Settings... window keeps scroll_both.scroll_window and hd-renderer's
  sliders-only body (the Sharp Picture settings moved to the Upscaling tab).
- tests/test_every_patch.py: Time Controls kept, the retired Upscaled Art dropped.
