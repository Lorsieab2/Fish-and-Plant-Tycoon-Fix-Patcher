# Laptop 2 status

Branch: `laptop2/hd-art-setting` (from `feat/hd-patcher` at 48e78da).

## Done
1. Kit 7.3 checked: test_hd_art_kit, test_picture_kit, test_filter_preview pass. The one failure was the test
   (it didn't know the new `zoom_label`); fixed in tests only. Kit files, KIT_VERSION (7.3) and SHA256SUMS unchanged.
2. HD art setting: "HD art: Disabled / 2x / 4x" per game on the Upscaling tab (under the styles and Strength).
   Disabled by default and in Default Patches; Owner's Defaults 4x. Saved as `picture_hd` in the settings file and
   passed as `sharp_picture_hd` to both engines. `fish_patcher.sharp_picture_ini` adds `HDScale=2|4` after the kit's
   ini text, only when on (as VV's `sharp_picture_ini_text`); `picture_kit/styles.py` is untouched.
3. Install: `fish_patcher.install_hd_art` copies `assets/hd_art/<ft|pt>/<k>x` into
   "<DLL folder>/HD Art/<k>x" of the staged copy, with a listing.json of what was copied. An entry is copied
   only when the staged copy's picture of that name (an Images\ file winning over ft.dat, as `fp_config._game_files`)
   has its source_sha256. So the patcher's own pictures get their `ftfp/`/`ptfp/` entries, and a picture a mod changed
   keeps its original. Each PNG is checked against png_sha256 (a mismatch stops the patch, as Upscaled Art does).
   Checked on the real vanilla Fish Tycoon: all 237 `Images/` entries match, and all 91 `ftfp/` entries match the
   patcher's own pictures.
4. Patcher windows: `picture_image.Sheets(source, game)` draws each sheet from the HD art at its normal size
   (each whole picture, grid cell or glyph from `HdArt.picture`, shrunk k times with a box filter) when that game's HD
   is on (`picture_image.hd_scales`, kept in step by the GUI). This covers the Upscaling preview, Picture Studio and its
   pickers; the Breeding Guide's pictures go through `picture_image.hd_png`. The 2x art is used whichever scale is on
   (laptop 1 agreed). Each picture is made once, ever: off the window's thread (a single HD worker; the preview's own
   worker makes it at once), cached on disk in "HD Art Pictures" beside the patcher by png_sha256 + size, and each file
   is checked against its SHA-256 in index.json. The window shows the original until it's ready; a Sheets or Breeding
   Guide cache doesn't keep the original while it's pending. No HD art, a source_sha256 mismatch or a damaged PNG
   gives the original.
5. Tests: `tests/test_hd_art_setting.py` (made-up listings; a real-Fish-listing check runs when the art is in the
   repo). Installed pefile, pytest-subtests and pyyaml in the venv for the existing suites.
6. CHANGELOG "Unreleased" section; version unchanged.
- Also: `scripts/build_release.py` now ships `src/picture_kit/hd_art.py` (picture_image imports it; without
  it a release would fail to start).

PR: Lorsieab2/Fish-and-Plant-Tycoon-Fix-Patcher#126 into feat/hd-patcher (opened by laptop 1; not for merge until
the owner reviews). Laptop 1 runs test_prune_zoom and test_every_patch on it; they hang on this laptop.

## Notes and questions
- Speed (real Fish 2x art, the tank preview): about 11-14 s the first time ever, then about 1.4 s in a new session
  (disk cache). The 4x art would take about 41 s a big picture in plain Python. At the normal size the HD art looks
  almost the same as the original (2,213 of 1.9 M bytes differ by more than 8). Owner: should the windows ever show
  pictures bigger? If the first-time cost is too slow, laptop 1 offered to make the normal-size pictures and ship them.
- The release does not ship `assets/hd_art` yet (build_release lists files one by one). With HD on and no art
  shipped, the ini still says HDScale and nothing is copied. Adding the art to the release is for laptop 1 and the
  owner (Fish 2x is 81 MB, 4x is 252 MB).
- VV's renderer (hd_art.h) reads "HD Art\<k>x\index.txt" made by VV's `scripts/package_hd_art.py`. FP copies
  listing.json + PNGs, as asked. The packaging step can be added when FP adopts the renderer.
- Turning HD art on or off: windows opened afterwards use the new setting (Picture Studio and the Breeding
  Guide keep the pictures they already loaded until they reload).
- VV's `docs/wip/hd-patcher-contract.md` is still missing on `feat/hd-shadow-renderer-vv1` (767e0a6). Names used:
  `HD Art\<k>x\`, `HDScale=`, "HD art: Disabled / 2x / 4x". Laptop 1 confirmed them.
- The patcher's windows aren't translated in FP (translations/ covers the games' text). The new strings are
  module constants like the tab's others: `PICTURE_HD_LABEL`, `PICTURE_HD_CHOICES`, `PICTURE_HD_HELP`.

## Two-computer split (owner-approved 2026-12-11, relayed by VV)
- Laptops: long self-contained jobs (HD art, investigations, plans, code). Main PCs: live game tests, shipped
  binary builds, reviews, merges, releases.
- Design questions go to the main-PC chat, which asks the owner once and relays; laptops don't ask the owner.
- Laptops commit compile-checked source only: no shipped DLL/EXE builds, no binaries, no re-pins.
- At most 5 helpers running at once per chat.
- The owner is signed in to GitHub: never ask again. Push; the main-PC chat opens PRs when gh can't here.

## Outside C:\FP Laptop 2 Work\ (VV's shared rule)
- pip's download cache: `%LOCALAPPDATA%\pip\cache` (about 126 MB; it may hold older downloads too, so it was left
  alone). From now on pip runs with its cache off.
- The laptop's shared heavy-job lock (the owner OK'd it): the folder `C:\LDW-heavy-job\` (made once, never
  deleted; shared with the VF and VV sessions) and the lock file `heavy-job.lock` inside it while a job runs.
  My helper is `C:\FP Laptop 2 Work\heavy_lock.py`.
  Before my next heavy job, all laptop sessions switch together to VF's FIFO ticket queue
  (`heavy-job.ps1`, LDW-Dev-Tools afc1a75), which keeps tickets in `heavy-job.lock.queue\`. No other FP heavy
  job until VF's samples, VV Job B's re-check and VV's VV4 art have run.
  My copy (read in full, same SHA256 as afc1a75): `C:\FP Laptop 2 Work\tools\heavy-job.ps1`, run with
  `-Chat "FP laptop 2" -Name <job> -Command <cmd> -LockPath "C:\LDW-heavy-job\heavy-job.lock"`. It also writes
  `C:\LDW-heavy-job\heavy-job-log.txt`. Switched: every laptop chat is FIFO-only now (VF withdrew its VF1 suite).
- Nothing else was written outside: the git identity is set in this clone only (`repo\.git\config`). The vanilla
  Fish and Plant Tycoon folders were only read, and copied to `game-copies\Vanilla Games\` for the tests
  (`FTFP_VANILLA_GAMES` points there).
- Not cloned: the HD art models (tools/hd-art-models). This laptop's tasks don't run the art pipeline.

## Other laptop-2 jobs (from laptop 1)
- 2026-12-14, final: #133 merged (main 9353763, with the owner's "Yes" on its red self-check); translation-record ran
  on the push and the main PC commits its manifest through a PR. Laptop 2 has no open work: every worktree and local
  branch is removed (all were on GitHub), scratch is empty, git storage compacted. Kept in C:\FP Laptop 2 Work\
  (2.5 GB): repo (this status branch), venv, venv-ci, game-copies and tools, for any follow-up. Next, only on the
  owner's approval of VV's proposal: the cleanup script.
- 2026-12-14, later: v1.0.34 released (45a4724). Merged for its update in place: #134 junction-safe walks (with the
  linked data folder fix, VV #1039), #132 Fish Stretch + dotted exe name (laptop 2 added the Codex P1 fix: a re-patch
  copies the last-dot folder's "<Game> Fix Patcher Data" into the first-dot one, never moving or replacing; 5cecae0).
  #133 translation rework (343d305, main 65ec003 merged in; the release now REFUSES an unlisted translation, as VV
  #1040) waits for the owner's OK on its own red translation-pr check, then the manifest bootstrap. Worktrees left:
  laptop2-translation-pr-rework only; scratch is empty.
- 2026-12-14: everything from laptop 2 for v1.0.34's update in place is pushed and handed to laptop 1:
  - laptop2/junction-safe-walks 61a302f: shared link rule and walks in src/long_paths.py; save_tools, save_backup
    and save_folder never enter a link; the patchers copy through links and refuse only a loop (matches VV #1037
    b26a8731). 13 real-junction tests (20 fail on the old code), 107 save tests, 226 patcher tests passed.
  - laptop2/translation-pr-rework c29c247 (#133): port of VV #1034 594d067; translation-pr on pull_request (read-only),
    translation-pr-comment on workflow_run, translation-record replaces scan-translations (pushes nothing, fails when
    translations/manifest.json is stale, uploads it); the release and Download from GitHub... use only files recorded
    clean. 226 passed, 1 skipped. Bootstrap: the main PC dispatches translation-record and commits the manifest
    artifact through a PR before the next release build.
  - Both add a v1.0.34 "### Added after first upload" line, as #132 does: laptop 2 merges main in and keeps one
    heading after each merge. Worktrees are removed as their PRs merge; scratch is cleared.
- Plant Tycoon HD art, on branch laptop2/hd-art-pt (from feat/hd-art-swin edf8a5a): 2x pushed (bfdbfab: 251
  pictures, 93 MB, 57 min on the Iris Xe GPU) and 4x pushed (5c898aa: 251 pictures, 283 MB, 74 min). Done;
  laptop 1 checked it and merged it into feat/hd-art-swin (fast-forward to 5c898aa).
- Time Controls plan (no code), on branch laptop2/time-controls-plan: docs/wip/time-controls-plan.md, final with the
  owner's answers. It is implemented after laptop 1's save-folder work, which edits the same files.

- Fish Tycoon "Stretch to Screen" plan (from laptop 1; docs only): laptop2/fish-stretch-plan f95c01e,
  docs/wip/fish-stretch-plan.md. The main PC's fuller version merged with laptop 2's draft (adds the
  leftover-ini check and the MSVC fallback note). Done; the DLL work is the main PC's.
- Stale Sharp Picture.ini trace (from laptop 1): nothing survives a re-patch (each patch rebuilds the folder
  from the vanilla game); proof in docs/wip/fish-stretch-plan.md, 902bd6c. No fix needed.
- Time Controls code review (feat/time-controls da32d7b, read only): 1 medium (DS Store / Store Upgrades
  built with MSVC 14.52 while the rebuild tests pin 14.51, so Time Warp is untested), 2 low, 1 nit; sent to
  laptop 1, which passed them to the Time Controls helper. Standing by for the next job.
- HD renderer port (the owner: all chats may do HD and filter work; the renderer and DLLs stay on the main PC):
  - port plan: laptop2/hd-renderer-port-plan 4620ef4, docs/wip/hd-renderer-port-plan.md (VV's six hooks mapped
    to both games with capstone; Fish's game art is in Assets/ft.dat; Blue Dead's dead sheets left out of HD);
  - packager: laptop2/hd-packager 6408291 (VV's package_hd_art byte for byte + src/fp_hd_art.py, 22 tests pass).
  Release waits for HD (the owner); the main PC releases. Standing by.
- Scroll-bars inventory (owner rule: both scroll bars on every window): laptop2/scroll-bars-inventory 862d892,
  docs/wip/scroll-bars-inventory.md (2 Win32 dialogs, 24 Tk windows, message boxes listed apart). Standing by.
- Scroll bars, Tk side: laptop2/scroll-bars-tk 027ccbf (VV's scroll_both.py d56c4ab19; every patcher window; 2 test
  failures pre-exist on feat/time-controls bafedec). Inventory updated to the final scope: 42bc6f7.
- Save folder copy inventory: laptop2/save-folder-copy-inventory ab8423f.
- Heavy jobs on this laptop: the VF laptop chat's slot script (3 at once), copied to tools\heavy-job.ps1.

### 2026-12-12/13 (laptop 1's job list; the owner: laptops do source, tests and research)
- Scroll bars, final helper: laptop2/scroll-bars-tk b30af7c (VV's final scroll_both.py 3fd909e7b, blob 080cfa4c;
  the six big windows get whole-window bars, fill=True), then b2a71f3 (feat/time-controls 4dbc137 merged); 258
  window and patcher tests pass. scroll_both.h is the main PC's (feat/scroll-bars-native).
- Save folder copy-everything (port of VV f076ac283): laptop2/save-folder-copy-everything b0662ad; a switch copies
  everything the copy keeps under LDW plus earlier Save Folder Backups; previous= in the choice file; Copy
  Everything Here Now. 206 tests pass. Laptop 1 took it into feat/save-folder.
- Save folder keep-logs: laptop2/save-folder-keep-logs 3c68d80 (a re-patch rebuilt the copy and lost the choice
  file and both logs; save_folder.carry_over keeps them). 148 tests pass.
- Test fixes: 3a laptop2/harness-lstrlenw 7591b5d (kernel32 string calls, VvfpStartup, 24 companion slots; the 10
  save folder every-patch tests pass); 3b laptop2/tc-test-fixes fa92a49 + 4dbc137 (the extra-tanks skip; pin
  scripts never move a setting: DS Store Items and Plant Upgrades back in place), merged into feat/time-controls;
  3c laptop2/hd-gui-test-fixes 028107a (the AI 4K Filter row on the Upscaling tab), merged into feat/hd-renderer.
- Research: Plant's blank red main-menu sign is stock (the player-name sign, blank with no player loaded).
- Full suite feat/time-controls 4dbc137 (-n 2, 2h12m): 23 failed / 1950 passed / 844 skipped. Of the 16 failing tests,
  10 are the lstrlenW harness crash (fixed by 7591b5d), 2 are rebuild tests using the wrong toolset, 1 is speed under
  load, and 3 were stale tests; all reported, the fixes are below. feat/hd-renderer 42d50a2 and
  feat/scroll-bars-native 6d178df are still queued (logs in scratch\suites\).
- laptop2/tc-test-fixes b09f729 + 3dee2d8 (from 4dbc137): the committed-DLL rebuild tests take each DLL's own build
  script toolset (tests/msvc_toolset.py) and skip only when it is missing; test_chem_slots' Plant settings list is up
  to date; the translation census was rerun in the restored manifest order (same entries; laptop 1 rebuilds and
  re-pins Translations.dll).
- laptop2/unicode-loader-test 4decf78 (from feat/save-folder ec96afe): test_unicode_text's pinned-executable test
  reads the loader tails from the manifest (it missed custom_save_folder). 19 passed.
- laptop2/tk-main-thread 5965ba1 (from laptop2/scroll-bars-tk b2a71f3): Patch / Dry run and Restore no longer call
  Tk from their worker (App._in_worker: queue + after(50) poll); the other workers were already safe.
  tests/test_tk_main_thread.py guards the interpreter against any off-thread call and runs every worker path.
  135 passed at -n 2.

- Full suite feat/hd-renderer 42d50a2: 3 failed / 2201 passed (the 2 GUI tests that 028107a fixes, plus the price
  search speed under load). Laptop 1 counts hd-renderer at 028107a as clean.
- laptop2/integration 9e94d31: origin/main with feat/save-folder, feat/time-controls, feat/scroll-bars-native,
  laptop2/tk-main-thread, feat/hd-renderer and five docs branches merged in. No DLL rebuild is forced by the merges,
  and the census is unchanged (docs/wip/integration-rebuilds.md). 291 light tests passed at -n 2. It waits for laptop
  1's rebuild commit, then the full suite.
- laptop2/tk-main-thread 7d46588: the translations GitHub-list thread holds plain values only (VV's Tk main-thread
  rules: closing the window mid-download freed a StringVar on the worker).
- laptop2/tc-test-fixes b09f729 + 3dee2d8 and laptop2/unicode-loader-test 4decf78: reported; laptop 1 took them.

### 2026-12-13 (later)
- Integration suites: 7414bc2 (2h12m) 8 failed / 2036 passed, all explained: the price-search speed; a transient
  %TEMP% rename lock in test_time_controls (passes alone); 6 SUBFAILED French subtests (subtest failures show as
  SUBFAILED, not FAILED: grep both). The (TEST) French files never had the 17 Time Controls texts per game:
  laptop2/time-controls-french 26b9423, merged into integration (b9909ed).
- laptop2/scroll-bars-coverage 4714618 (scroll_both.h's window property and message names in the coverage
  allow-list) and laptop2/tk-main-thread 08c4168 (VV #1020's scroll_both.py), both in integration.
- Accept translation: laptop2/accept-translation-artifacts 2723758 (push nothing; the checked file is the run's
  download, as VV) and laptop2/accept-translation-vv-final 69bcba5 (compared with VV #1029, aa1581a4: the PR guard,
  title/commit/scan files in the download, a refusal ends red). FP keeps no translations manifest, so VV's
  translation_submissions.py (stage, dating) isn't needed; .gitattributes already keeps *.tsv byte for byte.
- Integration full suite on 69bcba5 (2h52m): 1 failed (price-search speed) / 2041 passed / 845 skipped / 17368
  subtests, no SUBFAILED. The access-violation dumps are Unicorn store_emulator faulthandler noise.
- laptop2/release-split (from 69bcba5): c99d253 the patcher ZIP plus Fish/Plant HD Art 2x/4x ZIPs (art paths kept,
  so they unzip into the patcher's folder), a 1.9e9-byte gate and --dry-run; the Upscaling tab names a missing
  scale. Real sizes: patcher 149 MB, art 118/395/148/501 MB (the 2.4 GiB was decoded GPU size). 518a2a2 a chosen
  scale without its ZIP is reported (log WARNING, success window). 807c967 scripts/release_hard_check.py (8 steps,
  stops at the first failure, --dry-run = steps 1-4 + the notes; 15 offline tests). 49e7451 + b9c9a82 the title
  "Fish & Plant Tycoon Fix Patcher <version>". Integration fast-forwarded to 807c967; b9c9a82 follows the queued
  dry run. 635 passed for the 33 GUI/HD/release test files.
- PR Lorsieab2/Fish-and-Plant-Tycoon-Fix-Patcher#129 (laptop2/integration -> main), opened by laptop 1 with my body
  (gh and the browser pane are not signed in on this laptop); laptop 1 merges after CI. Close the superseded drafts
  (#126, #127, #128) only after #129 is merged.
- laptop2/first-dot-stretch-merged 8f0fb7e (feat/first-dot-stretch 65df9b7 + integration, no conflicts): full suite
  9 failed / 1611 passed; 8 are the Time Warp tests whose WARP_DLLS pins 65df9b7 did not update (laptop 1 re-pins).
- Security: FP has no long-paths index; restores walk the disk and zip import refuses unsafe names. VV's shared
  package_hd_art trusted listing.json names as write paths; VV is fixing it (laptop/hd-art-listing-safety) and FP
  recopies it byte for byte.
- Merges: the owner allowed merges from this chat (2026-12-13); laptop 1 does them for now, so two machines never
  merge at once.
- PR #129 (laptop2/integration) CI: 5317002 installs pillow and numpy; 63dca5f skips the warp-symbol test
  without Unicorn (Tests #857/#858 green); 287c1ee fixes the two Codex P2s on save_folder.files_in: an unreadable
  folder stops the switch before anything is written, and junctions/links (reparse point + name-surrogate tag) are
  never entered but reported. VV's main fixed the first gap (b6761e8c7) but still misses junctions. The review
  replies went to laptop 1 to post (no GitHub sign-in here). Translation pull request: startup_failure from GitHub's
  pull_request_target policy; it needs the owner's call (allow it in an Actions policy, or a redesign).
- Hard-check dry run of integration 287c1ee queued (log scratch\release-split\hard-check-dry-run-287c1ee.log).

### 2026-12-14

- **Fast re-patch** (laptop 1's job; owner: "Patching again to change settings must be fast and redo only what
  changed"): branch `laptop2/fast-repatch` (13d6b1b, 914bca1, off main 500dbdd), pushed, reported to laptop 1, who
  opens the PR. Only the HD art install is skipped (about 65% of a re-patch), when the copy being replaced recorded
  the same inputs and its files still match their SHA-256s; anything else installs in full. Real games, HD 2x:
  re-patch Fish 14.9 s and Plant 16.0 s, against 33.2 s and 30.1 s for a full patch; re-patched and fresh copies are
  byte-identical (tests/test_fast_repatch.py). Remove the worktree and `scratch\fastrepatch` once it's merged.
- **Temp leftovers**: about 8.5 GB of `ftfp_*` test folders in AppData\Local\Temp (stopped test_every_patch runs),
  found by the VV laptop chat, removed. Test runs now set TEMP/TMP to `scratch\tmp`.
- **VF reviews** (asked by VF laptop 2, read-only): spouse needs (VF1 c8e399c, VF2 4eeb2ce): one bug (VF2 married
  grandparents count as single without Family History), plus risks and nits. Presentation effect (VF1 b70d422, VF2
  75830a0): two risks (`If: presentation available` true when the gender DLL's Startup failed; filters can drop the
  If: fallback). Sent to VF laptop 2. Blobless clones in `scratch\vf-review` until they're done.
- **Machine memory**: Windows Search (SearchIndexer) held 33 GB of commit, with about 3 GB left of 63.6; Python runs
  hit MemoryError. Not touched (system service); reported to the owner and the VV chat.

## Queued (not started)
- Owner request (2026-12-11, via VV and laptop 1): move everything about the picture to the Upscaling tab only: the
  fit, HD art, and the AI 4K Filter with its own on/off switch, which leaves the patches list. The fit has exactly two
  choices, Off and Stretch to Screen (no black bars; owner, via VV and laptop 1, 2026-12-12), and works even with the
  filter and HD art off. Big Window, Maximizable Window and the mouse fix stay where they are. Old settings files are
  still read. Waiting for VV's plan (docs/wip/upscaling-tab-plan.md on VV's feat/upscaling-tab); laptop 1 does the kit
  part (a plain no-filter style).
- Patching again to change settings must be fast and redo only what changed (owner, FYI via VV).
- Time Controls for Fish and Plant (owner, via VV): see the plan above; laptop 1 assigns the implementation.
- The custom save folder is laptop 1's (it needs DLL builds on the main PC). Laptop 2 leaves its files alone meanwhile:
  ds_fish_loader, fish_patcher, plant_patcher, save_tools, save_backup, the Breeding Guide's save reading, native/
  and tycoon_fix_patcher_gui.
