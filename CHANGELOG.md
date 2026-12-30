# Changelog

## v1.0.39

Fixes from a last check of every open review comment. Most are rare, but several could lose something from a save, so patch your games again to get them. The HD art is the same as v1.0.38's.

Added on 2026-12-30:

- **The modded games can use 4 GB of memory instead of 2 GB** (the owner, 2026-12-30: "make all patchers use the 4gb memory limit"), on 64-bit Windows. Patch your games again to get it. Neither game came near the old limit in testing (at most 835 MB, Plant Tycoon with 4x HD art), so this is extra room, not a fix for a crash.
- **The HD art keeps more memory free while it loads.** Pictures still waiting to load now always count against the free memory; before, they were forgotten one frame later, so a scene with many big pictures could start more than fits (found in New Believers by the Virtual Villagers Fun Patcher; not seen in these games).
- **New: the patcher says how much memory the games need** (the owner, 2026-12-30), before it makes a modded copy and beside the HD art choice on the Upscaling tab.

In v1.0.39 from the start:

- **Shorter names for the patcher's files in the save folder** (the owner, 2026-12-29: "use short filenames. I keep getting path too long errors"). They are now in one folder, `Patcher`, with short names: `Fish Tycoon Fix Patcher Data\Extra Supply Slots 1.dat` is now `Patcher\Supplies 1.dat`. The game renames each of your files the first time it needs it, so nothing is lost, and older backups can still be restored. The folder Copy and Move Player Slot keep a replaced player in no longer has the player's name in it. If you have several patched copies that share one save folder, patch them all again: an older one doesn't know the new names.
- **Fixed: things the patcher keeps beside your save could be lost when another program had the file open** (a virus scanner or a backup, for a moment). The game took the file for a missing one, started empty, and wrote over it at the next save. It now waits for the file, and if it still can't be read, the old file is kept under another name ("... .unreadable-1.dat"). This covers the extra tanks, supply slots, chemical slots, greenhouses, nurseries, ornaments, tank animals, patcher fish and flowers, seed boxes, bought upgrades and long names.
- **Fixed: a fish, plant or item moved to or from an extra place could be lost if the disk refused the patcher's file.** The game now saves both files or neither (Extra Tanks, Extra Supply Slots, Extra Greenhouses and Nurseries).
- **Fixed: fish 22 to 30 of a bigger tank were deleted** when the save was opened with DS Store Items on and Bigger Tanks off. They now stay in the save, and are back when Bigger Tanks is on again.
- **Fixed: a Golden Seahorse bought without DS Store Items could make the other tank animals disappear** when DS Store Items was turned on again.
- **Fixed: bought extra greenhouses or nurseries were forgotten** after playing with that setting off.
- **Fixed: many long player names at once** no longer run out of room: every name the files hold is kept.
- **Fixed: "Treated" beside a plant's sale in Plant Tycoon's nursery** could stay from an earlier sale of the same pot. Visitors in Fish Tycoon are no longer more than a full stock tank brings with Bigger Tanks on.
- **Fixed: a translated line cut to fit could split a letter from its marks** in Burmese, Khmer and other scripts.
- The patcher itself: Move and Delete Player Slot stop if the files changed while a question was open; a translation line holding an email address is never saved to its file; the Upscaling preview follows the HD art choice; the Breeding Guide says why its pictures can't be kept; and very long folder paths are checked before patching and work when a player is replaced.

## v1.0.38

- **Fixed: thin lines and outlines with HD art on** (the owner, 2026-12-28). A picture that has no HD art, or whose HD art is still loading, is drawn from the game's own small picture, enlarged. The enlarging read one pixel into the next picture on the same sheet, which showed as thin lines (beside the menu words in Fish Tycoon, between the pieces of Plant Tycoon's message boxes), and mixed in the color of invisible pixels, which showed as gray or colored outlines around light pictures. It now stays inside each picture and leaves invisible pixels out. Both games, 2x and 4x.
- The HD art itself is the same as v1.0.37's. To get the fix in a game you already patched, patch it again.

## v1.0.37

- **New: the launcher offers to install Python** (the owner, 2026-12-28: "give prompts to install python and its dependencies"). On a PC with no Python 3.10 or newer that works, it says so and asks whether to install Python 3.13 with Windows' own installer tool (winget), then opens the patcher. If you say no, or Windows has no winget, it shows where to get Python. The "python" that is only a link to the Microsoft Store no longer counts as Python.
- **New: it also offers the one optional add-on, numpy**, which makes the picture preview on the Upscaling tab bigger and faster. If you say no, it doesn't ask again, and the patcher opens as before. Patching, the games and the HD art don't need any add-on.
- **New: an optional uninstaller** (the owner, 2026-12-28), `Uninstall Python and Add-ons.bat` in the patcher's folder. It asks about numpy and Python one at a time and removes only what this patcher installed; a Python or numpy that was already on your PC is never touched. Your games, saves and patched copies aren't touched either.
- Nothing is installed unless you answer Y. The patches and the HD art are the same as v1.0.36's.

## v1.0.36

- **Fixed: small colored details in the HD art's large pictures were gray or brown.** The large pictures (backgrounds, menus, help pages: 17 in Fish Tycoon, 27 in Plant Tycoon) are compressed so they fit in graphics memory, and where two different colors met, such as red plants on green, the compression mixed them. Plain colors were slightly off too. The colors are now kept, at 2x and 4x. The HD art ZIPs of this version replace the earlier ones: extract the new ones into the patcher's folder and patch again.

## v1.0.35

- **Fixed: the HD art's full-screen backgrounds were not shown on some graphics cards.** On computers whose graphics driver refuses one kind of temporary picture (seen with Intel graphics), the game's backgrounds (17 pictures in Fish Tycoon, 27 in Plant Tycoon, among them the menus, loading and help screens) kept the original art while everything else was HD, and "HD Graphics Log.txt" said there was "no graphics memory" for them. They are now loaded in a way these drivers accept.
- **Fixed: Fish Tycoon's colored text was white with the HD art on.** Text drawn in a color (the yellow "Counts: On" button, the black shadow behind the tank counts and other lines) keeps its color, as without the HD art.
- **Fixed: some HD pictures were lighter than the game's own.** 43 of Plant Tycoon's 251 HD pictures and 5 of Fish Tycoon's 328 had pale soft parts and light edges: the insects' wings, the collection jars, shadows, ornaments, buttons, villagers. They now have the original art's colors at 2x and 4x. Every HD picture was compared with the game's own art. The HD art ZIPs of this version replace the earlier ones.
- **Fixed: a translation could break Plant Tycoon's unused flowers.** With Add Unused Flowers on and a translation that changes the name "Nightingale", the 14 flowers' art records were read from the wrong place (wrong or missing flower pictures, or a crash). They are now kept apart from the texts a translation moves.

## v1.0.34

- **New: HD art for both games** (the owner, 2026-12-11). Each game has an **HD art** choice on the Upscaling tab: Disabled, 2x or 4x. The game's pictures, redrawn at 2x or 4x by the waifu2x AI upscaler, are drawn at their normal size, so the game looks sharper without anything getting bigger. HD art works together with the AI 4K Filter or Pixel-Sharp and the filter's Strength; with the filter off, it is shown with Pixel-Sharp. It is drawn whenever the filter would be: Plant Tycoon full screen or in a window bigger or smaller than 800x600, and Fish Tycoon in a maximized or resized window (Maximizable Window). It needs a graphics card with Shader Model 3; without one, the game shows the AI 4K Filter as before. Disabled by default and in Default Patches; Owner's Defaults sets 4x, with the AI 4K Filter at Strength 50 as before.
- **The HD art is a separate download**: GitHub takes no file of 2 GiB or more, so this release is the patcher's ZIP plus one HD art ZIP for each game and scale (`...-Fish-HD-Art-2x.zip`, `-4x`, and the same for Plant). Download the ones you want and extract each into the patcher's folder. The Upscaling tab names any scale that is not there yet, and a patch made with a scale whose ZIP is missing says so in the log and the success window (the game then shows its own pictures).
- How HD art behaves: a picture another mod changed keeps that mod's picture, and with Blue Dead or Red Dead the dead sheets are always the game's own. A damaged HD picture is left out (the game draws its own) instead of stopping the patch. If the HD drawing ever stops, "HD Graphics Log.txt" in the game's Fix Patcher DLLs folder says why, and the game goes on with its own pictures. The in-game HD drawing is new in this version (checked on both games' menus; the play screens not yet): if a picture looks wrong, set HD art to Disabled and let us know.
- **The patcher's own windows show the HD art too** when it is on: the Upscaling tab's preview, Picture Studio and its pickers, and the Breeding Guide's pictures. Each picture is made once, in the background, and kept in an "HD Art Pictures" folder beside the patcher; until it is ready, the window shows the original picture.
- **Every picture setting is on the Upscaling tab now** (the owner, 2026-12-11 and 12-12, as in the Virtual Villagers patcher). Each game has a **Picture size: Off / Stretch to Screen** choice, then the AI 4K Filter's own switch (the "Sharp Full Screen Picture (AI 4K Filter)" row is no longer on the Patches tab, and Plant Tycoon's Settings... window for it is gone), its style and Strength (grayed out while the filter is off), HD art and the preview. Off keeps the game's own shape: with the filter off the game looks as it does without the patcher; with it on, the picture keeps its shape with black bars. Stretch to Screen fills the screen, with or without the filter; without it, the game's own pixels are made big (Pixel-Sharp). Off by default and in every preset, Owner's Defaults too. A "stretch" saved in the old Settings window is kept while the filter is ticked. Fish Tycoon's Stretch to Screen came in the update below.
- **The old Upscaled Art is retired** (the owner, 2026-12-12): the HD art replaces it. A copy saved with the old Upscaled Art style still loads and is patched with the AI 4K Filter.
- **New setting: Time Controls, in both games** (on by default and in Owner's Defaults). A Time Controls... button in the Main Menu's Options (Fish Tycoon: under the Game Speed choices; Plant Tycoon: beside Done) opens a small window with Pause, Resume and the speeds: Fish Tycoon's 1/2, Normal and 2x plus new 5x and 10x; Plant Tycoon's Slow, Normal and Fast (5x) plus a new 10x. A save made at 5x or 10x is stored at Normal and the game goes on at your speed; a load always starts at the game's own speed, so time away is never played at 5x or 10x. Time Warp plays its hours at Normal. Its texts can be translated.
- **New setting: Custom save folder, in both games** (on by default and in Owner's Defaults). Each patched copy can keep its saves in a folder you choose instead of Documents: Tools tab, Save Folder..., with the game closed. It applies from the next game start, with no patching again; the game still makes its own LDW folder inside the one you choose. Switching copies (never moves) everything from the save folder in use, checks the copies, and asks once if a file of the same name is already there; your saves in Documents are never moved or deleted. A folder that can't be read, or a folder shortcut (junction or link) inside it, stops or is skipped with a message instead of being copied half-way. "Copy Everything Here Now" copies again on demand. If the chosen folder can't be used when the game starts, the game saves in Documents as usual and tells you once. A re-patch keeps your choice. With no folder chosen it changes nothing.
- **Both scroll bars on the patcher's in-game windows** (the owner, 2026-12-12): Time Warp's "How many hours?" window (both games) and the Time Controls window can be resized and always show a horizontal and a vertical scroll bar (grayed while everything fits), so they scroll both ways when made smaller than their content (mouse wheel, Shift+wheel or the bars).

### Added after first upload

- **Fixed: save tools could reach files through a folder shortcut.** Copy Player Slot's Move and Delete, the backups list and the save backup no longer go into a folder shortcut (junction or link) inside the save folder, so they never move or delete files kept somewhere else. Making a modded copy still copies through shortcuts in the game folder, but stops with a clear message, before copying anything, when a shortcut points back at the game folder or a folder above it, or when the modded copy would land inside a folder it is copying.
- **New: Stretch to Screen for Fish Tycoon too.** The picture fills the window, a maximized window or the screensaver's whole monitor, and every click still lands where you point. The AI 4K Filter, Pixel-Sharp and the HD art all stretch the same way. It needs Maximizable window: without it the choice is grayed out with a short note, and the patch is made with Picture size Off (the patcher never turns Maximizable window on by itself).
- **Fixed: a game copy whose exe name has a dot in it** (for example "Fish Tycoon v1.2.exe") kept the patcher's own data (DS Fish, Tank Animals, Auto Upgrades, Extra Tanks, Ornaments, Supply Slots, Extra Greenhouses, Unused Flowers, Seed Boxes, Chemical Slots, Store Upgrades and the Unicode Text marker) in another folder than the game's saves. The patcher now cuts the name at its first dot, as the games do, so they share the game's folder. When you patch such a copy again, the data the earlier version kept under the other name is copied over (never moved, and a file already there is never replaced; the log lists what was copied), so your bought tanks, ornaments, slots and greenhouses carry over.
- **Community translations are only shipped or offered once scanned clean.** A translation in the patcher's download, or in the list of Download from GitHub..., must be recorded as scanned clean by VirusTotal, and its file must be exactly the one that was scanned; anything else is left out, and a download that does not match is refused. Translations sent in as a pull request are checked for the right form and by the patcher's own checker, with the result posted on the pull request, and are scanned after they are accepted.
- **Patching again is faster** (the owner: "Patching again to change settings must be fast and redo only what changed"). With HD art on, a patch reuses the HD art the copy it replaces already has, when nothing it is made from changed: the same scale, Blue Dead / Red Dead, HD art files, game pictures and patcher version. Each reused file is checked against the size and SHA-256 recorded when it was installed. Anything else, such as an older copy, another version or a file changed by hand, installs the HD art in full as before. The patched copy is byte for byte what a full patch makes. A re-patch of each game with HD art 2x took about 15 seconds instead of 30.
- **Fixed: the in-game windows with both scroll bars** (Time Warp's "How many hours?" and Time Controls) now always open fully on screen, with the title bar in reach, even on a small screen. Clicking a button no longer jumps the window's content; only moving with Tab or the arrow keys scrolls to the control you reach.
- **Fixed: the keyboard stopped working in the Time Controls window after Pause or Resume.** Pressing Pause (or Resume) grayed out the button you were on, so Tab, Esc and Enter did nothing until you clicked something. The keyboard now moves to the other button (Pause to Resume, Resume to Pause), so you can keep going with the keyboard.

## v1.0.33

- **The "Picture" tab is now called "Upscaling"** (the owner, 2026-12-11). Nothing else on it changed; the ini file and its settings keep their names.
- **Upscaled Art is hidden for now** (the owner, 2026-12-11: until the new HD plan is ready). The Upscaling tab offers the AI 4K Filter and Pixel-Sharp; a copy saved with Upscaled Art is patched with the AI 4K Filter. Its 4x art is no longer in the download, which is much smaller, and Picture Studio's "Upscaled Art 4x" size is gone with it. Owner's Defaults is unchanged: Sharp Full Screen Picture (AI 4K Filter) at Strength 50.
- **The AI 4K Filter is smoother when popups and screens change**: each game's picture is sent to the graphics card through three textures in turn, so the card never waits for the last one to finish drawing (from the Virtual Families patcher; picture kit 8). Both `Sharp Picture.dll` are rebuilt; no executable pin changes.
- **Fixed: the Upscaling tab's live preview could crash the patcher** (a Tk error when Python tidied the preview's drawing thread). Python's tidy-up waits while the preview draws.

## v1.0.32

- **New: the Picture tab, with three picture styles for each game** (the owner, 2026-12-08). When Sharp Full Screen Picture (AI 4K Filter) is on and the window is bigger than the game, each game's picture can be drawn with the **AI 4K Filter** (as before), **Pixel-Sharp** (each game pixel a crisp square block, only the seams softened) or **Upscaled Art**: every picture of the game, and every picture the patcher adds or replaces (the DS fish, store items, buttons, font sheets, the new flowers, ...), redrawn 4x by waifu2x and drawn into a 4x picture, so the game's own art is shown in 4x detail. The 4x art ships with the patcher (Fish Tycoon 356 pictures, Plant Tycoon 260; waifu2x itself is not included) and is copied, each file checked, into "<game> Fix Patcher DLLs\Upscaled Art"; the companion `Upscaled Art.dll` (started by `Sharp Picture.dll`, no new loader tail, no executable pin changes) draws it. A picture without 4x art is enlarged smoothly, never in square blocks. Game files and saves are unchanged.
- **Owner's Defaults turns on the AI 4K Filter at Strength 50** (the owner, 2026-12-09: "Yes, AI 4K at 50%"): it ticks Sharp Full Screen Picture (AI 4K Filter) in both games with the Picture style set to the AI 4K Filter and its Strength at 50. Default Patches still leaves it off.
- **The patcher's window icon is the two games' own icons**: Fish Tycoon's on the left, Plant Tycoon's on the right (the owner, 2026-12-09).
- **Big game icons beside the patcher's title** (the owner, 2026-12-10, for every patcher): each game's own icon at 64 px, shown at its own size, Fish Tycoon's on the left and Plant Tycoon's on the right. Plant Tycoon's is its 64x64 icon; Fish Tycoon has none, so its 32x32 icon is doubled with square pixels (the owner's pick).
- **Fixed: closing the patcher while the Picture tab's preview was still drawing could crash it** (found by the Virtual Families patcher; picture kit v7). The drawing thread no longer holds on to the window.
- **New: a Strength slider for the AI 4K Filter** on the Picture tab, for each game (0 to 100 in steps of 5; the default 50, the owner's pick). Lower keeps the original pixel art (0 is Pixel-Sharp); higher is smoother (100 is the AI 4K Filter exactly as before). Written as `Strength=` into "Sharp Picture.ini"; both `Sharp Picture.dll` are rebuilt (picture kit v5: the filter's last pass mixes in Pixel-Sharp; no executable pin changes).
- **New: a live preview on the Picture tab** for each game: "Preview: what the game will look like with these settings". A close-up of a fish in Tank 1 (Fish Tycoon) or a grown plant in its pot in the greenhouse (Plant Tycoon), drawn from your vanilla game folder's own pictures (nothing of the game ships with the patcher) and redrawn as you change the style, the Strength or black bars / stretch, at the size your screen will show it, with a 1x / 2x zoom. Upscaled Art is previewed as Pixel-Sharp, with a note. If the game's pictures cannot be read, a test picture is shown. Without numpy in your Python the preview is smaller and slower (picture kit v6).
- **The 4K filter is named the AI 4K Filter everywhere** (the owner, 2026-12-09): "Sharp Full Screen Picture (AI 4K Filter)".
- **Picture Studio: new export sizes "Upscaled Art 4x"** (drawn from the same 4x art, at 4x the game's layout; no waifu2x needed) **and "waifu2x 2x / 4x"** (needs waifu2x-ncnn-vulkan in a Tools\waifu2x folder beside the patcher).

## v1.0.31

- **Owner's Defaults no longer ticks Sharp Full Screen Picture (AI 4K Filter)** (updated in place, 2026-12-08). It is off in Default Patches and Owner's Defaults in both games; tick it yourself to use it.
- **New setting: Big Window (1024x768), in both games (on by default and in Owner's Defaults).** The game's window opens big: a 1024x768 window (Windows enlarges it by your display scaling, so about 1536x1152 at 150%), as in the Virtual Villagers and Virtual Families patchers, with the Sharp Full Screen Picture (AI 4K Filter) on or off. Leaving full screen and restoring a maximized window bring it back to that size; on a screen too small for it the window takes the largest 4:3 size that fits, never below 800x600. The 800x600 picture is scaled smoothly (or by the 4K filter when that is on) and every click lands where you point. Fish Tycoon: needs Maximizable window (on by default); full screen is unchanged. Plant Tycoon: the mouse is now mapped exactly in a bigger window and in full screen (the stock game's clicks drifted there). It runs as the loader-tail companion `Big Window.dll` in each game (import slots only, all or nothing, a one-line log), so no executable pin changes; Plant Tycoon's `Sharp Picture.dll` is rebuilt.

## v1.0.30

- **Copy Player Slot can now Move and Delete a slot, as in the Virtual Villagers Fun Patcher.** Move takes a player, with its name, to another slot together with every file tied to its slot (saves, the patcher's own files and their `.previous`/`.tmp`/`.unreadable` copies, the `Names <slot>.dat` sidecar) and updates the player list; the source slot is left empty. It lists every file first, backs the folder up first (`(before move)`), keeps an occupied target's files in `Backups\Replaced by move <date> - Player <n> - <name>` and rolls back if anything fails. Delete sends every file of a slot, including its files inside each backup, to the Recycle Bin (never a permanent delete, pictures stay, no new backup) after a list and a second question. Both games.
- **New setting: Sharp Full Screen Picture (AI 4K Filter), in both games** (off by default, as in the Virtual Villagers patcher; on in Owner's Defaults). When the game's 800x600 picture is shown bigger (Plant Tycoon: full screen, maximized or resized; Fish Tycoon: a maximized or resized window or the screensaver, with Maximizable window, which it needs), it is drawn with the Virtual Villagers and Virtual Families patchers' filter: an edge-directed 2x scaler (twice, 4x, above twice the size) and a Catmull-Rom fit, on the graphics card (Direct3D 9Ex), stepping down to 2x by itself when the graphics cannot keep up, and back to the game's own drawing if Direct3D fails. Black bars keep the picture's shape; Plant Tycoon's row has a Settings... button to stretch it instead. The mouse is unchanged: every click lands where it did (Fish Tycoon draws in Maximizable window's own rectangle). At 800x600 nothing changes. It runs as the loader-tail companion `Sharp Picture.dll` in each game (import slots only, all or nothing), so no executable pin changes. Not yet seen in a running game.
- **New: Difficulty Sliders (Fish Tycoon and Plant Tycoon),** as in the Virtual Families and Virtual Villagers patchers. Each slider is its own patch row with a Settings... button (a 0.1x-10x slider in tenths and a number box; the label reads -10 to 10, 1 the normal game) and a "?" guide. Off by default; Select All Patches and Owner's Defaults tick them, Owner's Defaults at 1x. Fish Tycoon: Store Prices, Sale Prices, Growth Speed, Sickness Chance, Hunger. Plant Tycoon: Store Prices, Sale Prices, Growth Speed, Infestation Chance, Thirst. The numbers go into `Difficulty Sliders.ini` beside the loader-tail companion `Difficulty Sliders.dll` (one per game; every site checked, all or nothing, a one-line log), so no executable pin changes. At 1x every hook does exactly the game's own arithmetic. Sale prices multiply the price actually paid (asking or treated), rounded down, money kept within signed 32 bits; chances are multiplied after every other effect (Snail and Curing included) and never pass always; the game's own random rolls are never added or removed. Store Prices scale every price shown and charged, rounded down and at least $1, in the stock store and in DS Store Items, Multiple Ornaments and Store Upgrades and Items (through the sliders DLL's `FtfpStorePrice` export; those three DLLs are rebuilt); what Everything is Free or Free upgrades makes free stays $0. Breeding/pollination success is left out: neither game has a breeding or pollination roll.
- **New settings: "Dead fish and brown/dead plant parts are colored blue" and "...colored red" (both games, off by default; they exclude each other; Owner's Defaults ticks blue, Select All ticks blue only).** "Clearly denotes dead fish and plants with a bright blue overlay." (or red). Fish Tycoon's dead-fish pictures and Plant Tycoon's brown (dead) foliage pictures are painted pure blue RGB(0,0,255) or pure red RGB(255,0,0) as the game loads them, every visible pixel, its alpha kept so the sprite's shape stays, so dead fish and every dead branch, leaf or part of a dead plant show that colour wherever they are drawn (tanks, greenhouses, the nursery, the selling screens, the pruning zoom); living fish and parts look exactly as before. Turning one on turns the other off. One companion DLL per game, `Blue Dead Fish.dll` and `Blue Dead Plants.dll`, replaces one checked call in the game's image loader (nothing is written if the code is not the stock code) and reads the colour from `Dead Colour.ini`, which the patcher writes beside it (missing or unreadable means blue); no executable pin changes; saves are unchanged.

## v1.0.29

- **The pruning zoom always opens in the same place,** centred on the greenhouse benches (as in the iOS version), whichever pot is clicked. The zoomed plant is centred in it as before, and cuts map to the real plant exactly as before.

## v1.0.28

- **New setting: Disable Press C for Cash Cheat (Fish Tycoon, on by default).** "No fair cheating." The hidden c key on the tank screen no longer adds $1000 (u and w are unchanged). It is a tiny companion DLL (`No C Cheat.dll`) that changes one byte, and only if the game's code is the stock code. It is also on in Owner's Defaults.
- **Plant Tycoon: zoom in when pruning, as in the iOS version.** New setting "Zoom in when pruning" (on by default, and in Owner's Defaults): with the shears, a click on a plant opens a grey, see-through box over that part of the greenhouse with the pot and plant drawn twice as large by the game's own drawing, the part the shears would cut flashing white as the game flashes it on the bench. Clicks in the box prune a working copy, with Undo and Redo (up to 20 steps); the real plant and everything behind the box stay unchanged until the X closes the zoom, which writes the prunes exactly as the game's own prunes would have. The zoom is modal; leaving the greenhouse or saving keeps the prunes first. The buttons' names are translatable (mod/prune_zoom.undo, .redo, .close; French: Annuler, Rétablir, Fermer). It runs as the loader-tail companion `Prune Zoom.dll` (one checked code site and three chained table slots, all or nothing), so no executable pin changes; Translations.dll is rebuilt for the new lines.

## v1.0.27

- **Translations: labels the games push as plain text are translated too.** Fish Tycoon's main menu button "Change Player" and Plant Tycoon's Stats, Seeds, Supplies, Nursery and Collect labels do not come from the string table, so a translation never reached them. Translations.dll now points each of those pushes at the translation of the same line, fitted to the room left up to the screen edge (Fish Tycoon's "Change Player" is moved left, with its click area, so a long translation ends inside the screen and is shown whole); with no translation (or any other code there) nothing changes. Plant Tycoon's other plain-text labels now have keys of their own (mod/plant_tycoon_exe.*): "Change Scene", the three snapshot tooltips, "Seedbox is upgradable from the shop", "Collected: %i out of 48", "%s in %i Min." and the 48 insect names, with French lines.

- **Game Mechanics names every body, fin, flower and foliage.** Both games' pages have a new "Names and numbers" part listing each gene's number with its in-game name and rarity or seed tier (Fish Tycoon bodies and fins 0-20 and the DS 23-29, Plant Tycoon foliage 1-23 and flowers 1-37), and the gene numbers and (a, b) pairs written elsewhere on the pages now carry the names too. No facts changed.
- **Plant Tycoon: click the greenhouse background to deselect.** New setting "Click the greenhouse to deselect" (on by default): with nothing in your hand, a click on the empty floor of the greenhouse goes from a selected plant back to "No plant selected", exactly as at the start of the screen. Pots, the left panel, tools, chemicals, the faucet, buttons and arrows work as before. It runs as the loader-tail companion `Click to Deselect.dll`, so no executable pin changes.
- **New setting: Snail and Plant of Curing stack (Fish Tycoon, on by default).** The Cleaning Snail's 50% halving of sickness odds now also works when you own the Plant of Curing, so owning both quarters the odds about half the time. The stock game never stacks them; this is a choice, not a Fix Vanilla Bugs fix. It is a small companion DLL (`Snail and Curing.dll`) that checks the game's code and changes nothing if it is not the stock code.

- **Long names are saved the moment the game saves.** A name that was still waiting to be written beside the save (its slot not known yet, or the first write failed) is now written when the game saves, so quitting right after setting a name can no longer lose it. This is in Unicode Text for both games.

- **Game Mechanics explains the music.** Both games' pages have a new
  "Music and sounds" part, read from each game's code. Fish Tycoon: its only
  music, Tanked.xm, plays once when the first-time help question opens; the
  sound that comes by itself on the tank screen is one of three long sound
  clips (equal odds, every 3.5 minutes or so, skipped under Stop Time or when
  you were away); the Sounds option is one switch for everything. Plant
  Tycoon: the menu piece and four songs, which screens start them, the song
  order, the Options check boxes and sliders, and the greenhouse wind-chimes.
  All of it is cosmetic only: nothing in either game reads it back.
- **Thai, Lao, Khmer, Burmese, Chinese and Japanese wrap between words.**
  These scripts have no spaces, so a line that must wrap now breaks between
  words, not in the middle of one. Chinese and Japanese may still break between
  any two characters when one word alone is too wide, and keep the kinsoku
  rules (no line starts with `。、」）` or ends with `「（`). The Translations
  window's Wrap to fit does it with ICU's dictionaries (longest match,
  `src/word_break.py`); in the game, `Translations.dll` asks Windows' own
  `icu.dll` break iterator first (Windows 10 1703 and later) and falls back to
  the same dictionaries in a `word-lists` folder beside the DLL, read only when
  such text needs breaking. The lists ship unchanged in
  `assets/translations/word-lists` with ICU's licence (about 2.4 MB zipped).
  In the game too, a Chinese or Japanese word wider than the room now breaks
  between characters instead of being cut with "...".
- **Translations fit the screen.** Every line a translation can replace now
  has a room in pixels where the game draws it, in
  `data/translation_limits.json` (numbers only, no game text). It is measured
  by running the games' own code in Unicorn
  (`scripts/build_translation_limits.py`): every function that looks a line
  up by a fixed id, the Help pages, the tutorial messages, the Plant Options
  dialog and the Fish screens are run twice, the second time with every text
  64 pixels wider. How a line moved gives its alignment, and its room is then
  the screen's edge, the picture it sits in (a button frame, a panel), a text
  box's own fields (the Unicode setting's `box_room` rule), or the widest text
  the game's message, question or tooltip box keeps on the 800 x 600 screen
  (Fish message 758 pixels; Plant message 696, question 708, tooltip 780).
  A room runs to the screen's edge: a line may run past its box, over the
  next word or a check box, but never off the screen. This gives a measured
  room for 81 of Fish Tycoon's 248 lines and 121 of Plant Tycoon's 391. The
  Counts button's label has the screen's edge as its room (796 pixels).
  Every other line, and every other patcher DLL text, gets the
  safe rule: the English's widest line plus a quarter (at least 16 pixels),
  never past the screen. A Windows popup's text (Time Warp's dialog) has no
  limit: Windows wraps it.
- **The first live check's French lines.** In Unicorn, with the French test
  translation, every line is drawn whole and none runs off the screen:
  "Morceaux de musique", "Arrêter le temps", "ARGENT", "Poubelle" and
  "Pépinière" may run past their boxes or over a neighbour (the owner's rule:
  things may run out of boxes, they just must not run off the screen). The
  Counts button's label ("Compteurs : oui") moves left to end at the screen's
  edge instead of being cut; English is drawn exactly as before, and only a
  label wider than the whole screen is cut, from its end.
- **The editor and the validator warn.** A translated line wider than its
  room, measured with the game's font the way Wrap to fit measures (the Text
  Maker's layout, with the patcher-made and Windows-drawn letters), is shown
  "too wide" in red, with the line, the key, its width and the room. It is a
  warning only: the line is still used. Check names the same lines. Wrap to
  fit and Wrap all now re-break to the recorded room (the widest English line
  where none is recorded).
- **The game fits it.** Translations.dll measures every used line with the
  game's own measure (Fish 0x4023D0, Plant 0x402380; where Unicode Text.dll
  draws wide letters its hook on that measure sees them) once the fonts are
  made. A line wider than its room is re-broken where the English has line
  breaks (at spaces, after hyphens, between Chinese and Japanese characters
  with the kinsoku rules, never inside a letter with its marks or an emoji),
  otherwise cut with "..." after the last whole letter that fits; if even
  that does not fit, or the text is taller than its box, the English is
  shown. Printf formats are never cut, lines with a number choice are left
  alone (English if too wide), and nothing grows past a line's byte limit.
  Translations.log says how many lines were re-broken, cut or shown in
  English. Checked in Unicorn against both games: every game line at a long
  German-like, Chinese, Thai, Arabic and emoji width, in Windows-1252 and
  UTF-8, and the games' own screens (Plant main menu, Options, message and
  question boxes; Fish Options and message box) drawn with what the DLL
  returns. Not yet seen in a running game. Lines no run reaches use the safe
  rule's room, which is an estimate, and patcher DLL texts drawn by the DLLs
  themselves are checked against the safe rule only.
- **DS fish bodies and fins now animate like the stock fish** (DS Exclusive
  Fish, Fish Tycoon; art only, the game files are unchanged, and not yet seen
  in a running game). The stock game wags each fish's tail and flaps each fin
  on its own timer, but the seven DS bodies and fins only had one still pose,
  so they slid along without moving. Their sheets now hold the same six-step
  flap as the stock sheets: the fin flattens and its tip sweeps back and forth,
  the tail flicks up and thins, and the fins stay attached through every step.
  Teen and dead fish are unchanged. New tests check the frame counts, that
  the frames really differ, and that the fins stay on their edge.

- **Patch boxes use the patch's own translation** (Translations.dll, Plant
  Tycoon; checked in the emulator, not yet seen in a running game). Sort Seeds'
  question, its Yes and No buttons, and Extra Greenhouses' "full" box put their
  text in a stock line's place while the box is built, and the game showed that
  stock line's translation instead (OK, Cancel, the restart question, the
  "box full" line). Now the patch's own text is translated by its own line, and
  Yes and No take the Yes and No lines. A new test gives every translation line
  of both games a unique marker text and follows it to where the game draws it
  (the game's lookup, each patch DLL's pointers, counted texts, DS fish and
  Unused Flowers names, patch boxes).
- **Mixed left-to-right and right-to-left lines in their true order**
  (Unicode Text.dll, both games, Render Unicode with In-Game Fonts and Use
  Unicode Font; not yet seen in a running game). A line that holds Hebrew,
  Arabic or another right-to-left script is put in visual order as a whole
  by the Unicode bidi algorithm (UAX #9): Windows' Uniscribe gives every
  character its level for the whole line (a left-to-right base, as the games
  write), and the line's runs are ordered by ScriptLayout across all of them,
  so "Fish مرحبا 123 שלום Tycoon" reads Fish, שלום, 123, مرحبا, Tycoon.
  Numbers in right-to-left text read left to right in the game's own digits,
  the spaces fall on the right side, each right-to-left run is shaped whole
  with a right-to-left base (joined Arabic, mirrored brackets), and the width
  the game lays a name or label out with is the drawn width. A line with no
  right-to-left letter is drawn exactly as before (checked pixel for pixel
  against v1.0.26).
- **Flags are flags** (same DLL and settings; not yet seen in a running
  game). Windows' Segoe UI Emoji draws a flag as its two letters ("JP");
  a flag (🇯🇵 🇺🇸 🇫🇷, and the subdivision flags such as England's 🏴) is now
  one picture in its own colours, from Twemoji Mozilla 0.7.0 (Mozilla's
  COLR build of Twemoji, 1.4 MB, the same file Firefox ships), shipped beside
  the DLL in its Fonts folder with its license and loaded for the game only.
  The DLL draws its colour layers itself, as Direct2D does not see a font
  loaded for one program. Other emoji still come from Segoe UI Emoji,
  unchanged; Twemoji Mozilla also draws an emoji Windows lacks. Twemoji
  artwork: Copyright 2019 Twitter, Inc and other contributors, CC-BY 4.0
  (README credits).
- Tests: `tests/test_unicode_bidi.py` (Uniscribe's levels and ScriptLayout
  run natively, the games' own draw and measure in Unicorn) and
  `tests/test_unicode_flags.py` (JP, US, FR and GB-ENG as one colour picture
  each; other emoji the same picture as without the shipped fonts). The
  preview sheet has rows for mixed lines and flags.
- **Wrap to fit in the translation editor.** The games break a line only at
  a line break the text itself has, so a translation longer than the English,
  or Chinese, Japanese or Thai (no spaces), did not fit unless the translator
  broke it by hand. The editor now has **Wrap to fit** (the selected line) and
  **Wrap all** (every line wider than its English; it shows the count first),
  and **Undo wrap**. Each line is re-broken so none is wider than the widest
  line of the English, measured with the game's own font (the Text Maker's
  measuring, including the patcher-made and Windows-drawn letters). Breaks
  follow the Unicode line-breaking rules: at spaces and after hyphens, between
  Chinese, Japanese and kana characters with the kinsoku rules (no line starts
  with 。、）」！？ and the like or ends with （「『【), never inside a letter
  with its accents, an emoji or flag, or a placeholder (%d, %s, {name}, a
  number choice); a word wider than the room is cut. Thai has no word list
  here: it breaks at spaces only, and a long Thai run is reported as "cannot
  wrap". Only line breaks and spaces change, never the words. The preview's
  too-wide warning now uses the same rule.
- **Fish's big font: tildes and diaereses are whole again.** In Render Unicode with In-Game Fonts,
  the Fish name prompt's font (paddington_tt_30) drew the tilde of N, A and O and the diaeresis of
  capitals as a 1-pixel tick ("Núñez" looked like "Núnez" with a mark). The font's own ~ is a
  1-pixel placeholder and its capital diaeresis sits beside the A's top, so only one row of it was
  taken. The patcher now takes the accent as the ink the accented letter has and the plain letter
  lacks, never uses a 1-pixel tilde or diaeresis, and draws the tilde in the font's style instead.
  The small Fish font's capitals with a diaeresis gain their full dots too. A test checks every
  patcher-made accent of all four fonts (tests/test_unicode_font_marks.py).
- **Long names stay inside Plant Tycoon's sign and prompt.** The main menu's name sign drew a long
  name whole, past the red sign on both sides and off the window, so its emoji and flag never
  showed: the name is a label the game centres on the menu picture's sign, and the DLL gave it
  the whole screen's room. It now gets the sign's own room and ends in "…" there, for a
  player's long name and any long text. The nickname prompt's box spans the dialog edge to edge,
  so the scrolled name was drawn over the dialog's frame on both sides; it now keeps inside the
  frame with room for the caret. Fish Tycoon's nickname prompt keeps room for its caret the same
  way (the "_" ran a few pixels over the rope frame). Tested with the games' own box code in
  Unicorn and very long CJK, emoji, flag and Arabic names (tests/test_unicode_name_spots.py).

## v1.0.26

- **Housekeeping: the pin scripts keep every pin.** The scripts that record which executables the
  patcher may build no longer drop the combinations they do not derive (scripts/pin_keys.py,
  tests/test_pin_keys.py), and the 768 Plant pins for combinations the patcher refuses (Extra
  Greenhouses or Extra Nurseries without Store Upgrades and Items) are gone: nothing looked them up.
  Nothing changes in the patched games.
- **Long names, everywhere.** With Render Unicode with In-Game Fonts or Use
  Unicode Font on, every name box takes names up to 1,200 bytes (up to 1,200
  plain letters; fewer when letters need more bytes): the five player rows and
  the new player's box; Rename Players and Copy Player Slot take the same. It
  is one limit, shared with the other Fun Patchers, and the 300-character cap
  is gone. Characters are counted as you see them (a letter with its accents,
  an emoji with its skin tone or a flag is one), and Backspace removes one
  whole character. A long name scrolls in its box while you type it. The save
  itself is not changed: a name that fits its field is kept there exactly as
  before; a longer one is kept there as its short form (its start and "...",
  or "2...", "3..." when two would start alike) and the whole name is kept
  beside the save, in `<Game> Fix Patcher Data\Names`. The game shows the
  whole name wherever it shows that name, fitted with an ellipsis (…) only
  where the game leaves room for a name's usual length. Back Up Saves, Restore
  Saves and Copy Player Slot carry the Names files with the saves. With both
  settings off the game still loads and plays such a save and shows the short
  form.
- **The shared text rules** (docs/UNICODE_SPEC.md section 2, the same in the
  game and in the patcher's tools):
  - characters are grapheme clusters by one table, `NAME_BOX_BYTES` and the
    cluster data written once in `src/unicode_data.py` and generated into the
    DLL's header (`scripts/build_unicode18_tables.py`): UAX #29 (Unicode 18.0)
    plus the spec's joins (every mark Mn/Mc/Me, and the character after a
    ZWJ, join the one before; never next to a line break);
  - the write rule: a Windows-1252 character is its one byte, any other its
    UTF-8 bytes (all UTF-8 when the mix would read back as other text), in
    the save's fields and in a text box, so the 1,200 bytes are what the save
    keeps;
  - the read rule: each UTF-8 sequence is its character, any other byte its
    Windows-1252 character (not Latin-1: a box holding 0x80 copies as €).
- **Short forms** replace the old "first 31 letters, `?` for others": the
  longest start of whole characters that fits with "...", unique across the
  five slots ("2...", "3..."), the same short form again for the same name.
  Names saved as "?" short forms by v1.0.25 still show their whole names.
  The stock games use these fields only as text (save files are named by
  slot number; neither game reads or writes the registry), so UTF-8 bytes
  there are safe.
- **Names files, the shared format.** `Names <slot>.dat` now has a header
  line, then one `short<TAB>room<TAB>whole<TAB>CRC-32` record a name. Records
  are never removed (older autosave copies stay readable), the first record
  of a short form wins, and a record that is cut short, merged, has a wrong
  CRC, no "..." mark, a control character or more than 1,200 bytes is
  skipped. A record is written at once through `Names <slot>.dat.tmp` and
  `MoveFileEx(REPLACE_EXISTING | WRITE_THROUGH)`; if the write fails it stays
  pending and is written again at a draw (every 2 s) and at exit. v1.0.25's
  "short NUL full NUL" files are read and become the new format, their
  record first, when a name is added. A failed rename puts every file back.
- **Typing.** Backspace removes one whole character; an accent typed right
  after a character the box refused (no room) is refused too, so it never
  lands on the box's last character.
- **Copy and Paste in Text Boxes.** A paste is put in NFC first (an "e" and a
  combining accent become "é"), cut at whole characters counted over the
  box's text and the paste together (an accent that would join the box's last
  character and no longer fits is not pasted), and up to 8,192 UTF-16 units
  are read from the clipboard (was 2,408). A held Ctrl+V pastes once (key
  repeats are swallowed). With both Unicode settings off a paste still keeps
  only printable ASCII, what the games' stock fonts draw.
- **Rename Players / Copy Player Slot** count "N / 1,200 bytes" and the
  characters, and say which short form the save will keep.
- **Drawing, the shared Unicode spec's row 3** (Unicode Text.dll, both games;
  not yet seen in a running game):
  - a letter no font has is an empty box in the game font's style (its capital
    height, two thirds as wide, half its stem as stroke), never the game's "?";
    the Text Maker draws the same box;
  - the fallback chain is the shared list in its order: Segoe UI, Segoe UI
    Historic, Segoe UI Symbol, Segoe UI Emoji, Yu Gothic, Meiryo, Microsoft
    YaHei, Microsoft JhengHei, Malgun Gothic, SimSun-ExtB, Nirmala UI, Ebrima,
    Gadugi, Leelawadee UI ... Cambria Math, the Noto fonts if installed, then
    the faces kept from before and the fonts the patcher ships; a face is used
    only when it is installed and its character map has every code point;
  - letters Windows draws are made in each game font's style (the em at which
    Segoe UI's H is as tall as the font's capitals, its weight, baseline, side
    bearings and alpha steps: `native/ftfp_<game>_unicode/unicode_styles.h`,
    measured by the Text Maker's code);
  - a letter and its combining marks that make one precomposed letter (NFC)
    are that letter, so e + U+0301 is the game's own é; Arabic, Hebrew,
    Syriac, Thaana, N'Ko, the Indic scripts, Thai, Lao, Tibetan, Myanmar,
    Khmer and Mongolian are shaped and ordered by Uniscribe a whole run at a
    time (with their marks, digits and the spaces between their words);
  - names are fitted to each spot's real room, read from the box as the game
    made it (a player row's own width; Plant Tycoon's rows are 26 spaces wide,
    narrower than the old 26-underscore estimate; Fish Tycoon's main-menu
    "Player:" label its side of the screen);
  - a box that is not a name (the registration boxes, the price box) refuses a
    letter that would make the text wider than the stock game allows there;
  - neither game has a word wrapper (its text breaks only at "\n"), so there
    is nothing to hook with UAX #14 line breaking; a test keeps that checked;
  - Use Unicode Font fits each game font's em so the fox sentence is as wide
    as the game draws it (60%-130%), keeping its line height, baseline,
    weight and shading.
- **Unicode Font...** (Tools tab): any installed font with a search, or a
  .ttf/.otf/.ttc file, previewed in each game font as the stock game shows it
  and as Use Unicode Font will draw it; Save keeps it for every later patch
  and updates modded copies that already have Unicode Text.ini. A font file
  is copied beside Unicode Text.dll (`File=`) and loaded for the game only;
  `--unicode-font-file` on the command lines.
- **Game Text...** (was Text Maker...): "As the stock game shows it", "As
  Use Unicode Font draws it", and each character labelled (game),
  (patcher-made), (drawn by Windows: face) or (missing).
- `scripts/make_unicode_preview.py` draws a sheet of every game font's own,
  patcher-made and fallback letters with the DLL's and the games' own code.
- Tests (all in the games' own code under Unicorn, and against the Python
  tools): the DLL's rows and Names files equal `src/save_tools.py`'s for the
  same names; guard bytes after the 32-byte field, the box's buffer and the
  getText destination at 1,200 bytes; Python and C agree on GraphemeBreakTest
  18.0 with the spec's joins; `tests/test_name_limit.py` fails if any other
  file spells the limit.

## v1.0.25

- **Translation safety.** A translation check speaks only for the commit it
  checked: newer pushes cancel older runs, the head is asked again before
  anything is posted, and a Share on GitHub... file is committed only when its
  SHA-256 is the scanned file's, after the issue is read again. Adding or
  downloading a translation replaces an installed one only when the language,
  code and translator all match (the old one goes to the Recycle Bin); anyone
  else's file is kept under a name of its own, never a name that came with the
  patcher or from GitHub. Edit... copies are per game.
- **Public translations folder.** `translations/fish/` and `translations/plant/`
  on GitHub hold every shared translation, one file per language named after
  its code (`fr.tsv`, `pt-BR.tsv`; `<code>-<credit slug>.tsv`, then `-2`, `-3`...
  when that language is already there, so nobody's file is overwritten; the
  older `<Game> - <language>.txt` names still work). `translations/README.md`
  explains downloading, translating, the credit row and uploading with Add
  file, Upload files (a pull request is opened automatically without write
  access), with the Share on GitHub... warning word for word.
- **Download from GitHub...** in the Translations window lists that folder
  (default branch, GitHub's public read-only API, no login): language and
  credit, the date each file last changed, and Not installed / Installed /
  Update available (by the file's git blob SHA). Several can be chosen; each
  is checked as data, at most 2 MB, before it goes into `translations\<game>`.
  Only api.github.com and raw.githubusercontent.com are contacted; no
  internet, GitHub's rate limit and bad files are reported plainly.
- **VirusTotal.** Every user-submitted translation file (pull requests,
  Share on GitHub... issues, and again after it reaches main) must be a UTF-8
  `.tsv` / `.txt` of at most 2 MB under `translations/<game>/`, and is then
  looked up or uploaded on VirusTotal. Any engine reporting it malicious or
  suspicious fails the check (the engines are named in a comment); no
  answer, a timeout or no `VT_API_KEY` secret fails it too ("not scanned").
  Submitted files are therefore visible to VirusTotal's partners.
- **Pull-request validator** (`translation-pr.yml`, pull_request_target): the
  base branch's own check runs on the changed files, fetched through the API
  as data and never checked out; format, keys, placeholders, person and
  number choices and email addresses are checked, each problem with its line,
  and the result is commented. The owner accepts by merging.
- **Share on GitHub...** accepts now go to the same folder as `<code>.tsv`,
  and only after the VirusTotal scan (the file accepted must be the file
  scanned).
- **Release**: accepted translations still ship, now `.tsv` as well as `.txt`;
  "(TEST)" files (language or credit starting with "(TEST)", or "test" in the
  name) never do and come only from the public folder.
- **The trash takes chemicals, eggs, medicines and ornaments** (Fix Vanilla
  Bugs, both games). The owner: "I can't trash any chemicals, eggs or
  decorations in fish tycoon", and "Check plant tycoon too (do not trash
  tools)". This was the stock game, not a patch: every build behaved the same.
  - Fish Tycoon, the cause: a supply let go goes through the release
    0x421B20 to the use 0x420B70, which tests only the tank (impl +
    0xA8..0xB4); outside it, 0x42165C tests only the isolation tank and
    otherwise shows hint 0xD, "This must be used directly in a tank." (the
    hint table at 0x457A04), the trash can included, and the supply goes
    back to its slot. The ornament drop 0x41F660 tests only the tank buttons
    and then settles the ornament where it was let go (0x41F7BF), so on the
    trash can it just rested there. DS Store Items (0x421B52) and Multiple
    Ornaments (0x421D43) threw away only their own supplies and copies.
  - Fish Tycoon, the fix: 0x42165C jumps to 0x43F900 (the zero tail of
    .text). A medicine, chemical or egg picked up from slot 2, 3 or 4 and
    let go on the trash can (the same rectangle the fish trash tests) is
    thrown away: the whole slot, every dose or hatch left, emptied as the
    game empties a used-up slot, with the fish trash's sound and no question
    (the game asks only about a live fish, and DS Store Items' supplies
    already went this way). The stock items, the Unknown Chemical, the
    starter eggs and the patcher's items all go, from the stock slots and
    from Extra Supply Slots' pages 2 and 3 (lent to a stock slot while held),
    with or without Universal supply slots. Anywhere else the hints are as
    before, and a supply let go in the tank is used exactly as before. The
    fish food is a tool and is never thrown away.
  - Fish Tycoon, ornaments: 0x41F7BF jumps to 0x43F9A0. A store ornament
    (Shell, Pagoda, Diver, Fancy Coral, Sunken Antique Column, Sunken Ship)
    let go on the trash can goes after the game's "Delete this fish?" (the
    trash can's question, which Multiple Ornaments already asks for a copy):
    its record and its store ownership are cleared, so it no longer brings a
    customer and can be bought again; the fish trash's sound plays. No, or
    anywhere else: it settles as before. The eel's rock stays DS Store
    Items' (with its eel), the copies Multiple Ornaments'.
  - Plant Tycoon, the cause: the trash 0x424680 sells seeds and deletes
    plants only; a chemical bottle (held 5-8) let go on the bin stayed in
    the hand, and one clicked on the bin with a plant selected asked
    "Delete this plant?" about that plant.
  - Plant Tycoon, the fix: the trash once the bin is hit (0x4246EB, to
    0x464A60) and the press off the pots (0x4272E5, to 0x464AA0, where Store
    Upgrades and Items' own stub comes back) throw a held bottle away with
    every dose left, with the bin's sound and no question, as a seed packet;
    a selected plant is not asked about or deleted. Every chemical (the
    fertilizers too), from either page of Extra Chemical Slots. The tools
    (the watering can, the shears, the net and the rest of the rack) are
    still refused: they never reach the bin, as stock. Seeds and plants are
    unchanged.
  - Tests: tests/test_trash_stock_items.py runs the games' own release,
    drop, trash and press code in Unicorn on the vanilla and patched
    executables: the stock hint and the kept item without the fix (vanilla,
    Universal supply slots, DS Store Items, Extra Supply Slots, Store
    Upgrades and Items), every item kind thrown away whole with it (every
    slot kind, the trash can's corners, a maximized window), the hints and
    the use on the tank unchanged, the fish food and the Plant tools
    refused, ornaments after the question and kept on No.
- **Translations window: select several, Delete..., Export several.** The
  "Translations in the patcher" list now selects several at once: click
  selects one, Ctrl+click adds or removes one, Shift+click selects a range,
  and Ctrl+A or the new **Select All** button selects them all. Its first row
  is "English (original)"; the language the game uses is still chosen in the
  "Language in the game" dropdown above, as before. Edit..., Check and Share
  on GitHub... act on one translation, as before.
- **Delete...** (or the Delete key in the list) moves the selected
  translation files to the Windows Recycle Bin after one Yes/No that lists
  them (No is the default and changes nothing). It is never a plain delete:
  the files go through SHFileOperationW with FOF_ALLOWUNDO,
  FOF_NOCONFIRMATION and FOF_SILENT (and FOF_WANTNUKEWARNING, so on a drive
  without a Recycle Bin Windows asks instead of destroying the file); if the
  Recycle Bin call fails, the error is shown and nothing else is tried.
  "English (original)" is built into the game and is always skipped (the
  question says so). Translations that came with the patcher can be deleted
  from your copy too; they come back with the next patcher update. If the
  game uses a translation you delete, it goes back to English (original)
  exactly as choosing English does (Translation.ini and Translation.txt are
  removed from the game copies), and an open editor of a deleted file closes
  without saving.
- **Export translation...** with several selected saves one file each, under
  its own name, into a folder you choose (it asks before replacing a file
  already there, No by default). With one selected it works as before.
- **Fish Tycoon's Screensaver works on Windows 10 and 11** (Maximizable
  window, on by default). The tank screen's Screensaver button slides the
  interface off and, in windowed mode, switches the whole display to 800x600
  (SDL_SetVideoMode with SDL_FULLSCREEN, from 0x41E3DD through 0x408CB0;
  ChangeDisplaySettings in SDL.dll). The game is not DPI aware, so with
  Windows display scaling above 100% that 800x600 picture is enlarged past
  the screen and cut off; the mode change also blanks the screen for a
  moment and moves other windows to fit 800x600. The game has no .scr file,
  command line or registry use: the screensaver is only this in-game mode.
  Maximizable Window.dll now takes the jump at 0x41E3DD: the game window
  becomes a borderless window over the monitor it is on (MonitorFromWindow,
  so a second monitor too) and the tank is drawn scaled with its shape kept,
  and the display mode never changes. A click or a key ends it as before
  (0x421F80, 0x41ED10), and at the screensaver's end (its call of 0x407B70 at
  0x421FCD) the window's style, size, place and maximized state are put back
  exactly (GetWindowPlacement / SetWindowPlacement). Both sites are checked
  for their stock bytes and written together or not at all (the maximize
  part installs either way); if the window cannot be used, the game's own
  fullscreen switch runs as before, and with the Fullscreen option on the
  screensaver is the stock one. No executable pin changes; the DLL is
  re-pinned. Unicorn tests run the game's own slide-off frame, click and key
  handlers against the rebuilt DLL (tests/test_fish_window.py).
  While the screensaver runs, a click or key only ends it with every
  companion too: Extra Tanks, Extra Supply Slots, Multiple Ornaments and DS
  Store Items hook the tank's clicks only inside the handler the stock mouse
  (0x421F80) calls when the screensaver flag is clear, and Tank Counts' mouse
  wrapper checks the flag; tests/test_screensaver_clicks.py traces the stock
  click and key handlers with the flag set and checks none of their sites runs.
- **DS Exclusive Fish: every DS fish needs Fish Environment level 3.** A fish
  with a DS body or a DS fin now keeps its health only at Fish Environment
  level 3, exactly like the game's own rare fish: -19 / -6 / 0 health a step
  at level 1 / 2 / 3. Before, the health tick used each DS gene's own DS
  tier, so a Trigger body or Clown fin fish (DS tier 1) gained health at
  level 1 and a Discus, Roundy, Tang or Blue fish (DS tier 2) at level 2.
  `DS Exclusive Fish.dll`'s existing health-tier hook (`0x41DF68`, byte-checked
  and all-or-nothing as before) now gives any fish with a DS part tier 3;
  PC fish are unchanged. Eggs, breeding, the Unknown Chemical, prices, art,
  labels, the sickness odds and the tutorial goal are unchanged. Game
  Mechanics (Health, Research), the README and the DS fish docs say so.
- **Translations: every patch can be translated.** Every text a patch shows
  now has a line in "Make a translation": besides the store items, counts and
  popups of v1.0.24, the DS Exclusive Fish species-name words (28 fin and 28
  body words, at most 15 and 16 letters so a name always fits), the unused
  flowers' names (14 flower and 23 foliage words), the Radioactive Growth
  Hormone's, Radioactive Plant Formula's and Formula Bomb's descriptions, the
  Time Warp's price question, confirmation and "done" boxes and the Revival
  Potion's full-nursery box. The editor groups the lines by patch (the notes
  start "Patch: <setting>"), the game's own lines first.
- **Plurals in any language for the patches' numbers.** "2 doses left", the
  counts' parts ("8 adults"), "3 prices set.", the nursery limit and the Time
  Warp's hours and age steps are counted texts whose English holds the choice
  (`%d {%1: one=dose | other=doses} left`); Tank Counts, Greenhouse Counts, DS
  Store Items, Store Upgrades and Items, Extra Chemical Slots, Optimize Prices
  (both games) and Extra Greenhouses ask Translations.dll for them with the
  real numbers (`FtfpTranslateCounted`), so Russian, Polish, Arabic... get
  their own forms. Without a translation the English is exactly as before.
  These lines replace the v1.0.24 pieces ("adult"/"adults", "dose"/"doses",
  " price set."...): translate the new lines instead.
- **"%" in translations.** A "%" is a placeholder only when it is one of the
  line's English conversions as written; any other is plain text, so French
  "2 %", "2 %", "2 %" and "50 % de réduction" validate. In a format line
  (one with conversions, which the game or a DLL hands to sprintf) each plain
  "%" is written "%%" by the editor's checks and by Translations.dll, so it
  shows as one "%" and "% d" never reads an argument; the extra byte counts
  in the line's limit. Lines without conversions are shown as written. A
  conversion that is not the English's ("%i" for "%d", "%3d") is now text, so
  the English's own one is reported missing.
- Unused Flowers builds its species names again once the translation is
  applied (`FtfpTranslationApplied`).
- New tests: `tests/test_translation_coverage.py` (every visible DLL text and
  executable-patch text has a key; a commented allow-list says why the rest
  is never shown) and `tests/test_translations_every_patch.py` (every patcher
  DLL and every counted text in Unicorn: translated, too long, missing).
- Rebuilt and re-pinned: Translations.dll, Tank Counts.dll, Greenhouse
  Counts.dll, DS Store Items.dll, Store Upgrades and Items.dll, Extra Chemical
  Slots.dll, both Optimize Prices.dll, Extra Greenhouses.dll, Unused
  Flowers.dll (companion pins only; no executable byte changes).
- **(TEST) - French AI Translation** for both games, in the repository's
  `translations/fish/fr.tsv` and `translations/plant/fr.tsv` (not in the
  patcher's ZIP; get it with "Download from GitHub..."). Machine-made for
  testing, credited "(TEST) AI translation": every line of both templates
  (the games' own lines and every patch's text) in French, with French plural
  choices (one = 0 and 1, many, other) and no-break spaces before : ; ! ?.
  Species-name words (DS fish fins and bodies, new flower names) stay in
  English like the games' own species names; "NEW PLAYER" is never
  translated. `tests/test_test_french_translation.py` checks it.

## v1.0.24

- **Copy and Paste in Text Boxes** (new setting, both games; on by default and
  in Select All, Default Patches and Owner's Defaults, "Modded Upgrades"
  copy). While a game text box has typing focus (the box the game last drew
  with its focus), Ctrl+V / Shift+Insert paste the clipboard's text
  (CF_UNICODETEXT) at the caret (the boxes' caret is at the end), Ctrl+C /
  Ctrl+Insert copy the box's whole text (a player's full name, never the
  31-letter short form) and Ctrl+X cuts; the keys are taken in the game
  window's procedure and never reach the game. A paste is posted as the
  game's own character events, so the box takes it as if typed: CR, LF (CR LF
  as one) and Tab become spaces, other control characters and lone
  surrogates are left out, the box keeps its byte limit (a name 300 letters,
  1,200 bytes) and its letters (the price box digits only), and a letter with
  its combining marks, variation selectors, skin tone or zero-width-joined
  emoji goes in whole or not at all. With either Unicode setting any script;
  without them printable ASCII only, which is what both stock games' boxes get
  from the keyboard (Fish Tycoon's event loop posts only 0x20-0x7E, Plant
  Tycoon's only one-byte SDL text). The clipboard is opened with the game's
  window and always closed; a busy clipboard does nothing; at most 2,408
  UTF-16 units are read. It runs as Unicode Text.dll, a loader tail (no
  executable pins): `Unicode Text.ini` gets Paste=1, and Mode=none when
  neither Unicode setting is on, when the DLL changes only the box draw's
  site and, so an empty box is found too, its caret blink's time call. Also:
  a letter past U+FFFF sent to the window as two WM_CHARs is joined and
  posted as its one letter (checked live in Plant Tycoon; Fish Tycoon's
  window is an ANSI one, whose GetMessageA turns such halves into '?' before
  any window procedure, so there such letters come, as before, joined from
  the emoji panel's VK_PACKET and an input method's text). Tests:
  tests/test_text_clipboard.py, tests/test_unicode_names.py (viewing a long
  name never shortens it).
- **Colour emoji in the games** (Render Unicode with In-Game Fonts and Use
  Unicode Font, both games). A letter from a colour font (Segoe UI Emoji's
  emoji; any font with a COLR, CBDT, sbix or SVG table) is drawn by Direct2D
  and DirectWrite as the Text Maker draws it (a DC render target on the same
  DIB, grayscale anti-aliasing, colour fonts on), at the GDI font's em size on
  its baseline: it keeps the font's own colours (never tinted with the text's
  colour) and takes the text's alpha. d2d1.dll and dwrite.dll are loaded when
  first needed, so the DLL still loads on old Windows; without them, or when a
  call fails, the letter is drawn in one colour by GDI as before. Tests:
  tests/test_unicode_colour.py (Unicorn: the colour letter's surface, colours
  kept, alpha, the pen and the measure, both modes; natively, the DLL's own
  raster_glyph from a 32-bit helper: emoji in colour, the same pixels as the
  Text Maker's drawing, one-colour letters unchanged, the one-colour fallback).
- **Full names survive a crash** (both games). "Names <slot>.dat" is written as
  soon as a name is committed: the new player's box accepted (the game then
  copies it into row 1) or a player renamed, no longer only at the next draws
  or at exit (those stay as the fallback). It is written to "Names
  <slot>.dat.tmp" and moved over the old file, so a crash leaves the old file
  or the new one whole; if Windows refuses the move it is written in place as
  before. Tests: tests/test_unicode_names.py.
- **Owner's Defaults keeps Render Unicode with In-Game Fonts on** (the owner:
  "For Owner's Defaults, I'd like to have the ingame fonts toggled on."). Use
  Unicode Font stays off in it, as in Select All and Default Patches. Tests:
  tests/test_patch_presets.py, tests/test_every_patch.py.

- **Use Unicode Font (overrides in-game fonts)** (new setting, both games; off
  by default and in Owner's Defaults, "Modded Upgrades" copy). All of the
  game's text, ASCII too, is drawn with one Windows font chosen beside the setting in the patcher (a list
  of the installed fonts, Segoe UI by default), then the fonts for other
  scripts for a letter it lacks, at the game fonts' line heights and in the
  game's colours; typing, long names and any script as with Render Unicode
  with In-Game Fonts. The two settings exclude each other (conflicts_settings,
  both ways): Select All, Default Patches and Owner's Defaults tick Render
  Unicode with In-Game Fonts. It ships the same Unicode Text.dll (without the font pictures); the
  patcher writes `Unicode Text.ini` beside it (Mode=system, Font=...; Mode=
  ingame for the other setting), so the DLL leaves the game's fonts alone and
  draws every letter at run time. `--unicode-font` sets the font from the
  command line. Tests: tests/test_unicode_glyphs.py (the ini, the mode, every
  letter from the chosen font), tests/test_patch_presets.py,
  tests/test_every_patch.py.
- **Any script** (Render Unicode with In-Game Fonts, stage 3). Text is UTF-8
  now, in both games: names, and any text the game draws (Translations.dll
  writes UTF-8, as Unicode Text.dll's FtfpUnicodeTextActive now answers 1). A
  byte that does not start a whole UTF-8 letter reads as its Latin-1 letter, so
  every old save and text reads as before. Each letter is drawn from the first
  source that has it: the game's own font (with the patcher-made letters; a run
  of them is drawn and measured by the game's own code, pixel for pixel), then
  Windows' fonts at run time (GDI and Uniscribe: Segoe UI, Yu Gothic, Meiryo,
  Microsoft YaHei, Malgun Gothic, Nirmala UI and the other script fonts,
  Segoe UI Historic for cuneiform, Segoe UI Emoji, Segoe UI Symbol), sized to
  the game font's line, tinted to the text's colour and kept; a letter no font
  has is '?'. Typing takes any letter: Fish Tycoon every keysym.unicode letter
  of a normal key (SDL 1.2's UCS-2), and through the game's window the emoji
  panel's letters (VK_PACKET) and an input method's finished text
  (ImmGetCompositionStringW), surrogate pairs as one letter; Plant Tycoon every
  letter of SDL 2's text input. The text box keeps UTF-8: a letter goes in
  whole or not at all, Backspace takes off a whole letter, a name box stops at
  300 letters. Colour emoji: see the entry above. Tests:
  tests/test_unicode_glyphs.py, tests/test_unicode_text.py,
  tests/test_unicode_names.py.
- **Long names** (Render Unicode with In-Game Fonts, stage 2). Every name box
  in both games (the five player rows of the player list and the new player's
  box) takes up to 300 letters, the one limit of the DLL and of Rename Players
  and Copy Player Slot: the game's text box holds at most 1200 bytes (its
  setLimit clamps at 0x4B0) and a letter is up to 4 bytes in UTF-8. The game's
  own 32-byte fields keep a short form (each letter's Latin-1 byte, "?" for any
  other, cut after 31 letters), so the stock game still loads the save; the full
  name goes into `<Game> Fix Patcher Data\Names <slot>.dat` beside the save,
  used only while the player list still holds its short form. Rename Players
  writes it and Copy Player Slot copies it under the new name. Wherever the game
  draws a player's short form it draws the full name, through one hook on the
  game's text draw and one on its measure (Fish 0x4087E0 / 0x4023D0, Plant
  0x408E20 / 0x402380), fitted with an ellipsis to the width the game left for
  a name (the wider of the short form and its own 26-underscore placeholder);
  a text box no longer cuts letters off its own text while it is too wide
  (0x40B7E9 / 0x40C1F9) but shows it fitted: the end while you type, the start
  otherwise. Tests: tests/test_unicode_names.py, tests/test_save_tools.py.
- **Picture Studio, Screens, bars and buttons: the words.** Each screen now has
  its words, drawn as the games draw them: the game's own text (read from your
  copy of the game), in its own bitmap fonts (the Text Maker's), its colours
  (0xAABBGGRR) and its placing (left, centred, right, centred between two
  points, centred in a button). Fish Tycoon: the cash line, the isolation
  tank's fish (name, status, age), TIME STOPPED, the Supplies store's cash and
  a picked item (title, description, price, or research level and progress
  bar), the Sell Fish screen's cash, fish for sale and price, the Species
  chart's price and family tree, the Trophy case's empty slots (#1/7 ...
  #7/7 and their question marks), the Options popup (new: its headers, radio
  buttons and labels, OK and Cancel, Fullscreen too) and rope message boxes
  sized for real messages. Plant Tycoon: every button label (tabs, Price,
  Sell, Sell All, the menu, Help, Story, Collections, the snapshot scene's
  Main / Take Snapshot / Change Scene), the greenhouse's CASH and cash, "No
  plant selected" and a picked pot's words, the menu's version, copyright and
  player name, and message and question boxes sized for real messages as the
  game sizes them (from the text's width). Sample values: cash $1000, names,
  prices, ages. New placements: Plant Tycoon's Sell All button (115, 407), the
  snapshot scene's three buttons, CheckboxStrip.png as 2 x 1 frames. Tests:
  tests/test_picture_screen_words.py runs the games' text width, height, draw
  and placing code and the screens' constructors in Unicorn
  (tests/screen_emulator.py); the tab's note names what is read without
  running.
- **Picture Studio, Screens, bars and buttons: more of what the games draw,
  drawn by the games' own code.** Plant Tycoon's screens, dialogs, boxes and
  tooltips are now built and drawn in Unicorn with the game's own code and
  every draw call compared (tests/draw_emulator.py,
  tests/test_picture_screen_draws.py). New: the Options dialog (its words,
  sliders, radio buttons, music track check boxes and Done, over the main
  menu; a ticked check box is CheckboxStrip.png's second frame); the 33
  tutorial messages over the screen each appears on, with the arrow the
  tutorial points (the message box centred on the screen); the questions
  over the menu or greenhouse; a dialog darkens the screen under it; the
  chemical tray's tooltips ("Plant Food / Remaining uses: 3"); the hidden
  "Replay Tutorial Instruction" text button; a disabled button's dimmed label
  (unused by the game: nothing disables a button). The greenhouse gains its
  pots, the tool tray's soil bag and watering can and the trays' and trash
  bin's names; the Seed box and Store their headings, tray names and cash; a
  screen's own tab its name; Help page 1 loses its back arrow and page 6 its
  next arrow, as in the game. The main menu's button labelled "Options" (on
  quit_button.png) opens Options and the one labelled "Quit" (on
  options_button.png) quits, checked in Unicorn. Fish Tycoon: the supply
  slots' tooltips (the patcher's DS Store Items) in the hint's rope box over
  tank 1, checked against the patcher's own code. The tab's note names what
  is still read without running (Fish Tycoon's screen words and box sizes, a
  picked pot's words).
- **Picture Studio, Screens, bars and buttons: Fish Tycoon drawn by its own
  code, and plants, seeds, shelves and bugs on their screens.** Fish
  Tycoon's screens, message boxes and Options popup are now built and drawn
  by the game's own code in Unicorn on a new game's state and every draw
  compared (tests/draw_emulator.py FishScreens): tank 1, the main menu, the
  trophy case, Help, the intro, the Supplies store, Sell Fish, the rope
  message boxes (sizes, OK and Cancel) and the Options popup (headers, radio
  buttons, their labels). Fixed where the pictures differed: Options'
  Fullscreen On and Off are centred as a pair as the game centres them; the
  main menu gains the game's version label; Sell Fish gains the selling
  area's door. New: a new game's tank 1 with its starting supplies in the
  slots, and the supply slots' tooltips with the slot's item under them.
  Plant Tycoon, new: the greenhouse with sample plants in its pots (several
  kinds at several ages, grown and drawn by the plant compositing of Make
  your own, at the pots' places); the Store with every tool, chemical and
  ornament on its shelves and its four tools in the tray (exactly as the
  game draws it), and with sample seed packets on the seed shelf; the Seed
  box with sample seeds in its trays (the trays' places checked in Unicorn)
  and its information box's unknown seeds and pollen; the Collections screen
  with a few bugs caught (bug data given to the game's own constructor and
  draw: leaves, bugs in their jars, the spider of the day on its web, and
  "Collected: n out of 48", now on every Collections picture).
- **Checked: neither game has Virtual Families' bank crash.** Virtual Families
  1 crashes to the desktop when its bank chart divides by 0. Every integer
  division in Fish Tycoon.exe (190) and Plant Tycoon.exe (199) was listed and
  traced. 60 in each are the C runtime's own, 31 (Fish) and 34 (Plant) divide
  by a constant, and the rest divide by a pixel count, a sprite's frame count,
  a length or count checked for 0 first, or a value the game never sets to 0.
  The only divisor that game data could make 0 is Fish Tycoon's game speed
  (the age step, seconds / 60 / speed), and the game only ever sets it to 5,
  10, 15 or 9999, in play and in the saves it writes. Random(0) does not
  divide. The patcher's own code was checked as well: no division in any
  executable patch, and the companion DLLs divide only by constants or after
  a check. Tests: tests/test_div_zero_audit.py (every site and its kind, and
  the game's own code in Unicorn: the age step faults at speed 0 and counts as
  stock at 5, 10 and 15, Random(0) returns 0, and the guarded sites skip their
  division at 0).
- **Fixed: a Fish Tycoon save with game speed 0 crashed the game** (Fix
  Vanilla Bugs). The load copies the save's speed as it is (the stock "over
  100 becomes 10" check runs only when there is no save), so a hand-edited,
  Cheat Engine edited or damaged save with speed 0 crashed to the desktop as
  soon as a fish aged (an integer divide by 0 at 0x41FFFF). Such a save now
  loads at speed 10, a new game's speed: the load's jump at 0x41AF54 goes
  through a few bytes at 0x43F8D0 before the Golden Seahorse routine. Every
  other speed loads as before. Tests: tests/test_vanilla_fixes.py (the load
  and the age step in Unicorn, stock and patched).

## v1.0.23

- **Fixed: the "Counts: On" / "Counts: Off" button was light blue, not yellow**
  (Tank Counts, Greenhouse Counts). The games' text draw takes its colour as
  0xAABBGGRR (SDL_MapRGBA gets the low byte as red), so the button's yellow
  (255, 208, 64) was written the wrong way round and showed as (64, 208, 255).
  It is now the game's yellow, as its captions. Tests:
  tests/test_tank_greenhouse_counts.py.
- **Render Unicode with In-Game Fonts** (new setting, both games; on by default,
  "Modded Upgrades" copy; on in Owner's Defaults too). Stage 1: Latin-1.
  Typing in the game takes every Latin-1 letter (U+00A0-U+00FF, AltGr too):
  Fish Tycoon's key path kept only ASCII (keysym.unicode < 0x80, then 0x20-0x7E
  at 0x403ED4) and Plant Tycoon's SDL_TEXTINPUT took only one-byte text
  (0x40439B); both now hand the game's own text box the Latin-1 byte, which
  it already stores. Every font the games load gets the Latin-1 and
  Windows-1252 letters it lacks, patcher-made in its style (Fish Tycoon's
  three fonts about 120 each, Paddington's empty boxes for % * + < = > [ \ ]
  ^ { | } ~ included; Plant Tycoon's PT Font Small its 29 missing), on copies
  of the fonts' pictures in Images; the game's own art is not changed. Runs as
  "Unicode Text.dll", which checks its four (Fish) or two (Plant) sites and
  writes all or none; it is loaded last, after every other companion, and its
  setting adds no pins: the executable without it must match the other
  settings' pin, then the loader gets the DLL added. Names stay one byte a
  letter, so saves keep their layout and load in the stock game (which shows
  a missing letter as a blank). Rename Players and Copy Player Slot accept
  Latin-1 names for a save folder whose copy has the setting. The DLL exports
  FtfpUnicodeTextActive for the Translations setting. Tests:
  tests/test_unicode_text.py (the DLL's own code in Unicorn: every key and
  every Latin-1 letter typed, all-or-none install, the game's own font loader
  and draw pixel for pixel, a save with such a name loaded by the stock and
  the patched game), tests/test_patch_presets.py (settings that exclude each
  other), tests/test_save_tools.py.
- **Patches that exclude each other.** A setting can name others it cannot be
  on with (`conflicts_settings`): ticking one unticks the other, the presets
  and Patch Selection Settings never tick both (Select All keeps the default
  one) and the patcher refuses both.
- **Text Maker** (Tools tab, both games): type anything in the games' own
  fonts, drawn exactly as the game draws it (checked pixel for pixel against
  the game's own font loader and draw run in Unicorn), with colour, shadow or
  outline, size and background, and Export PNG with a transparent background.
  Every font each game has: Fish Tycoon's Paddington 18 and 30 and Triplex
  Sans Bold 16, Plant Tycoon's PT Font Small (and PT Font Big and LDW Arial
  Bold, in its folder but unused). An accent picker and an "Any Unicode" box;
  letters a font lacks are made for it ("patcher-made"): accents from the
  font's own pixels, everything else (CJK, Greek, Cyrillic, cuneiform, colour
  emoji...) drawn by Windows in the font's size, baseline and weight.
- **Picture Studio: every item of both games, and the Moray Eel three ways.**
  Make your own has a new Items tab (Category, Item, Picture) with every item,
  owned or not, drawn exactly as the game draws it. Fish Tycoon, 50 items:
  medicines and chemicals, fish food (flakes, pellets, live food by Fish Food
  research level), fish eggs, equipment, tank plants and creatures,
  ornaments, the Second Tank and research, each in the supply store (at rest
  on its shadow, pointed at at 120%, picked at every percent the store pulses
  it to), in its supply slot, on the mouse, and in the tank (food falling, a
  chemical's drop, eggs, the equipment and ornaments). Plant Tycoon, 175
  items: every seed packet, chemical, tool upgrade, nursery ornament and pot,
  on its store shelf (on its shadow, with the tick once owned), in the seed or
  chemical tray, in the Tools box, on the mouse (pouring, watering, cutting,
  catching), and each pot with each soil. The patcher's items (DS Store
  Items, Extra Supply Slots, Store Upgrades and Items, Time Warp, Add Money
  ...) are marked "(patcher)"; seven pictures in Fish Tycoon's files that the
  game never draws are marked "(unused)" and shown whole (Plant Tycoon has
  none). The Creatures tab now has the Moray Eel out of its home (swimming),
  in its home (all 32 frames, idle and the snap) and its home alone. A new
  "Save all on this tab..." saves every picture of a Make your own tab (the
  Items tab in a folder per category). The numbers are the games' own, checked
  against the executables (store records, sprite table, supply icons and
  cursors, tank effects and the store's scaled draws run in Unicorn, Plant
  Tycoon's shelves, Tools box and mouse pictures, item names) and pinned
  pixel for pixel against the game's art: tests/test_picture_items.py.
  Plant Tycoon's Bugs tab now names the 48 collectible bugs, numbered in the
  game's (and the Collections screen's) order (1. Blue Butterfly (Common) ...
  48. Golden Spider (Rare)), with each one's leaf on the Collections screen besides its
  6 pictures, and "Save all on this tab" saves them in a folder per bug group.
  Each bug's name carries the game's rarity (1-4 of a family Common, 5-8
  Uncommon, 9-12 Rare: the duplicate payout table 0x4167DC). Items keep the
  games' own names: Unusual Fish Eggs, and the Common, Endangered, Extinct
  and Legendary Seeds packets.
  A new All game art tab (both games) has every picture file of the game,
  one picture per sprite cell, cut exactly as the game cuts it (3,528 in Fish
  Tycoon, 2,138 in Plant Tycoon, by category), with the files the game's
  executable never names marked "(unused)" and the patcher's own art marked
  "(patcher)"; "Save all on this tab" saves them all.
- **Picture Studio: the backgrounds.** All game art now reads the games' BMP,
  JPEG and GIF pictures too (Fish Tycoon's 16 BMPs, Plant Tycoon's 21 JPEGs
  and 3 GIFs). The JPEGs come out exactly as the game's own libjpeg-9 decodes
  them, pixel for pixel (tests/test_picture_formats.py runs the game's DLL).
  Five files Plant Tycoon's sprite table names are not in its folder
  (SPLASH2_BG.jpg, SPLASH3_BG.bmp, MenuButtonMain.png, wheel-barrow.png,
  collection_jar_leaves.png): the tab names them and draws nothing for them.
  "(unused)" is stricter: a file counts as used only when the game names it
  (its whole name, or its stem as a word of its own), so logo1.gif,
  bushDetailE.png and Test Plant Parts.jpg are now marked unused; Fish
  Tycoon's species screen pieces stay unused (the game builds no file name
  from a pattern).
- **Picture Studio: Screens, bars and buttons** (new Make your own tab, both
  games). The pictures the games make of several pieces, put together as the
  games' own draw code does: whole screens (Fish Tycoon's three tanks, main
  menu, supplies with every item, sell, species, trophy case, help pages,
  intro, credits, splash, game won; Plant Tycoon's main menu, loading,
  greenhouse, seed box, store, nursery, Collections, help pages, story,
  snapshot scenes, credits, game won); Fish Tycoon's Health and Fed meters
  and research bar empty and filled at several levels, alone and joined to
  their frames (green, yellow, red as the game picks them); Plant Tycoon's
  health and water meters and the loading bar at several levels; every
  button in each state (normal, mouse over, pressed, and in Plant Tycoon
  disabled; Fish Tycoon draws no disabled button); the rope boxes of Fish
  Tycoon's hints and tooltips and Plant Tycoon's dialog boxes and message
  boxes. The words on screens and buttons (the games' font text) are not
  drawn, and the tab says so. Tests: tests/test_picture_screens.py.
- **Picture Studio: the bugs as the game draws them.** The Bugs tab adds each
  bug in the greenhouse at the size the game gives it (a random 70-99% when
  it comes: samples at 70, 85 and 99%), on its shadow when it walks, the
  Hiding Beetle playing dead (half see-through), a spider fading as it
  drops, and each bug in its jar on the Collections screen over its leaf
  (the spider of the day on its web). The game draws a bug see-through only
  in those two cases; the 70-99% is its size.
- **Picture Studio: what items do.** Plant Tycoon's chemicals show their
  sprays and sparkles on a pot, frame by frame (Muta-Flower and Muta-Foliage
  have the Mutation Liquid's; the patcher's other chemicals start none), the
  soil bag its falling soil and the watering can its falling water. Fish
  Tycoon's patcher chemicals show the drop in the tank (the stock chemical's)
  and the Exotic Fish Eggs the eggs' splash.
- **Translations** (new setting, on by default; Tools tab, Translations...):
  play both games in another language, or make a translation yourself. Choose
  the language in the window and it applies from the next game start, with no
  re-patching; "English (original)" changes nothing. "Make a translation"
  writes every English line of the game (read from your own copy) and of the
  patcher's own texts and opens a built-in editor: English and translation
  side by side, search, untranslated only, progress, placeholders in colour, a
  preview in the game's own font with a too-long warning, autosave. "Add
  translation file..." (or drag and drop) checks and adds a file; "Export
  translation..."; "Share on GitHub..." opens the new translation issue form
  after a Yes/No and a typed credit name. Email addresses are never saved and
  are rejected from translation files. The format is the shared LDW format v1
  (UTF-8, tab-separated, keys with the English's hash, printf placeholders,
  number choices with CLDR plural rules); any bad line stays English.
  `Translations.dll` hooks each game's string lookup (chaining onto Store
  Upgrades and Items' jump in Plant Tycoon), makes Fish Tycoon's Goals lines
  choose by the real number, and translates the patcher DLLs' texts through
  their relocations, with length limits wherever a text sits in a fixed
  buffer. A GitHub Action, on the owner's "accept-translation" label, checks a
  shared file as data and opens a pull request adding it to
  `translations/<game>/`; accepted translations ship in the release.
  Loaded as a loader tail after Unicode Text.dll; adds no executable pins.
  See docs/translations.md.

## v1.0.22

- **Rarity names** (Breeding Guide, its collection list and Picture Studio). Fish Tycoon's
  middle rarity is now "Uncommon": Common / Uncommon / Rare (the eggs keep their
  names, "Unusual Fish Eggs"). Plant Tycoon's flower and foliage parts go by tier,
  from the soil they need to grow: Tier 1 (class A, e.g. Citrus), Tier 2 (class B,
  e.g. Rosaceae), Tier 3 (class C, e.g. Nox), Tier 4 (class D, e.g. Arthurium) and
  Tier 5 (the Legendary flowers); a species is as high as its higher part. The seed
  packets keep their names.
- **Plant Tycoon: one chemical tooltip at a time** (Extra Chemical Slots). On
  page 2 of the Tools box two tooltips could be drawn over each other (the
  slot's "Mutation Liquid Vaporbomb / 12 doses left" over another one, the
  text garbled). A tooltip of the game's own kind brings itself up whenever
  the mouse is over its area, and page 1's four slots lie under page 2's
  second row and the foot of its first, so page 1's tooltips (and the blank
  ones of empty slots) still came up on page 2. A tooltip that is not shown
  now has no area at all: only the slot under the mouse on the page shown,
  holding a chemical, shows its tooltip -- never one from the other page or
  the game's own tray tooltips, and the tools have none. Tests:
  tests/test_chem_slots.py (every mouse point of the Tools box on both pages).
  The store's Upgrades view had the same fault (the stock items' tooltips came
  up under its items): fixed the same way in Store Upgrades and Items; tests:
  tests/test_store_tooltips.py.
- **Fish Tycoon: every supply slot tooltip has its rope edge, and only one
  shows at a time** (DS Store Items). The Fish Food tooltip (one line, no
  "doses left") showed a dark box with no rope around it: the game's own box
  code draws its rope only around a box tall enough for the rope's side bars,
  and the one-line box was too low, so only the fill was drawn. Tooltip boxes
  are now never smaller than the rope needs (the game's rope bars, read from
  the game), so the Fish Food box and every other one -- every slot on every
  page of Extra supply slots -- has its whole rope, its lines centred in it.
  Only the slot under the mouse on the page shown has a tooltip: never two at
  once, never one from another page, and none while a game hint is up.
  Tests: tests/test_supply_slot_tooltips.py (the stock box code run with the
  real rope bars; every mouse point on every page).
- **Patch selection, as in the Virtual Villagers Fun Patcher.** Above the
  One Game / Both Games tabs, one row of buttons, each with a "?", sets both
  games at once: **Select All Patches** (every patch but the Everything is
  Free cheat), **Default Patches** (the recommended set), **Owner's
  Defaults** (new: every patch in both games except Everything is Free, so
  Free upgrades, Add Money, Buy Multiple Golden Seahorses and the Optimize
  Prices button included) and
  **Deselect All Patches**. They replace the per-game Defaults / Enable All /
  Disable All buttons. Below them, **Patch Selection Settings...** opens a
  window listing every patch name once with the games that have it: tick
  names, then **Tick These** or **Untick These** changes them in every game.
  Settings that make a price $0 (Free upgrades, Everything is Free) stay off
  by default, now pinned by a test. Choices are still remembered in
  `patcher_local_settings.json`.
- **New default settings** (the owner: anything that costs something in the
  game, money, tech points or food, and anything that adds new content stays
  on; cheats and free things are off unless you tick them). On by default
  now: every fix as before (Fix Vanilla Bugs, Crimson Comet 20% curing fix,
  Unknown Chemical: 3 uses, Universal supply slots 2-4, No old-age plant
  deaths, R refreshes the seed shop, Add Missing Assets to LDW Version,
  Maximizable window, Tank and greenhouse counts), and newly DS Exclusive
  Fish, DS Store Items, Time Warp, Bigger tanks, 3 extra tanks, Extra supply
  slots, Multiple ornaments, Add unused flowers, Add new store upgrades and
  items, Sort Seeds, 5 extra greenhouses, 5 extra nurseries and Extra
  chemical slots, so the default copies are "- Modded Upgrades". Off by
  default: Everything is Free, Free upgrades, Add Money, and newly Buy
  Multiple Golden Seahorses and the Optimize Prices button. Owner's Defaults
  still turns on everything but Everything is Free. A saved selection is
  kept as it was; Default Patches applies the new list.
- **Game Mechanics, Plant Tycoon: the 48 bugs, one by one.** A new "Bugs one by
  one" section lists every collectible bug by its number in the game's own
  collection order (1-12 butterflies, 13-24 beetles, 25-36 dragonflies,
  37-48 spiders), with its family, its rarity (Common, Uncommon or Rare, the
  game's own) and how it appears: the 32 random-draw bugs with their share
  of random draws (the game's rolls multiplied), the 16 plant bugs with the foliage or flower by
  name and gene, the age it needs (7 for foliage, 24 for flowers) and, for
  the five genes that cannot bring a pot into play themselves, which genes
  of the pot's other half do. "Bugs" now names every gene and gives the
  whole reward for catching all 48: the one-time $5000 grant, the
  permanent +4 visitor score (the top visitor limit of 55 needs it), the
  nursery display, and what it does not change. Tests:
  tests/test_game_mechanics_bugs.py (every name, family, rarity, gene link
  and random pick read back out of the vanilla executable).

## v1.0.21

- **Fish Tycoon: the treated price is shown beside the price you set** (DS
  Store Items). A fish treated with the Radioactive Growth Hormone sells for
  its species' highest selling price whatever asking price is set, so the two
  screens that show a price you set now show the treated price too, for a
  treated fish only: the Fish Store (the selling screen Sell Fish opens) shows
  the sold fish's "Price: $40" (the price you set) with "Treated: $475" (what
  it was paid) at the foot of the sold fish's box, and the Species Chart (the
  window where you set the price, for the fish in the isolation tank) shows
  "Treated: $475" under "Price: $40", following the price as you change it.
  The number is exactly what the sale pays. Nothing is added in the tanks
  (the Sale Tank included), and untreated fish look as before. The
  Radioactive Growth Hormone's store description and Game Mechanics now say
  "Allows treated fish to sell at max price, regardless of their set value."
- **Plant Tycoon: the treated price beside the set price.** A plant treated
  with the Radioactive Plant Formula (or its Bomb) shows "Treated: $<max>",
  the price a sale pays, beside its set price in two places only: the
  nursery's bottom bar ("Asking Price: $665 Treated: $1186" when you click it,
  "Plant sold! Price: $665 Treated: $1186" when it sells) and the Set Price of
  Plant window, under its price, following the price as you type it.
  Untreated plants and the greenhouses show only the set price, as before.
  The store describes the formula and its Bomb with "Allows treated plants to
  sell at max price, regardless of their set value." (also in Game
  Mechanics). Store Upgrades and Items.dll; tests:
  tests/test_plant_treated_price.py.

## v1.0.20

- **Fixed: Copy Player Slot found no empty slot** when the player list still
  named a slot whose save file was gone ("There is no empty slot in this save
  folder to copy to"). As in the game, the player slots are the files
  "<Game>1.ldw" to "<Game>5.ldw": a slot without its file is empty and can be
  copied to, and a slot whose file holds a player is listed under that
  player's name even when the list says "NEW PLAYER". Rename Players, the
  Breeding Guide and Picture Studio list players the same way.
- **Copy Player Slot can copy over a player.** Every slot but the source is
  offered; one in use is marked "(replace)", and copying there asks a warning
  that names the player who will be replaced (No is the default, so Return
  and Escape answer No). The replaced player's files, and anything an earlier
  player left on an empty slot, are no longer deleted: they are moved into
  "Backups\Replaced by copy <date> - Player <n> - <name>", keeping their
  paths, and moved back if the copy fails. The wording and folder names match
  the Virtual Villagers and Virtual Families patchers.
  Tests: tests/test_save_tools.py.

## v1.0.19

- **Copy Player Slot** (Tools tab, new), both games: copies a player into an
  empty slot of the same save folder under a new name, with the patcher's own
  files for that player (extra tanks and greenhouses, supply slots, DS fish,
  tank animals, seed boxes, new flowers and the rest), so the copy has
  everything the original has. It asks first, needs the game closed, never
  copies over a slot in use, and backs the save folder up first as
  "(before copy)". Tests: tests/test_save_tools.py.
- **Fixed: Fish Tycoon's supply slot tooltips** ("Fish Food", "N doses left")
  ran off the left of the screen and outside their dark box, over the "Tank 1"
  label. The box was always 20 pixels wide: DS Store Items measured the text
  with the hints' colour (0x45B26C, which is 0) as if it were a font. It now
  measures in the font the text is really drawn in (the game's default font),
  so the box fits the text and stays on screen with its rope edge.
- **Extra Chemical Slots: the page arrows sit beside the Tools box**, one on
  each side (as Extra Greenhouses' arrows sit beside the greenhouse), with
  "1/2" / "2/2" under the right one, instead of on the box's "Tools" plaque
  where they covered the word. Either arrow turns the page.
- **Picture Studio: fish eggs.** Make your own has an Eggs tab: the 16
  pictures of eggs dropped into a tank, see-through as the game's tank effect
  draws them (checked against the game's effects pass in Unicorn). The Baby
  stage is named "Baby, just hatched". The game draws nothing for a fish
  before it hatches (age 0), and has no old-age look.
- **Picture Studio: unused plant parts.** A new Make your own tab, "Unused
  parts", draws the 12 parts in Plant Tycoon's own shape tables that no plant
  ever grows (no constructor makes them: checked in Unicorn with every way of
  answering its random rolls), alive or dead, exactly as the game's branch
  draw draws them. Fish Tycoon has no unused fish parts: its 21 bodies and 21
  fins are all bred, and its art holds no other fish sheets.
- **Picture Studio: dead plants at every stage.** Make your own's Plant tab has
  a State (Alive / Dead) for any stage, seed to max bloom with every effect,
  each checked against the game's own draw; the old "Dead" stage is "Normal
  bloom" + "Dead". The help says what the game never draws: no wilting or
  infested look (its plant draw checks only health 0).
- **Picture Studio: the patcher's parts are always there.** Make your own
  offers the DS Exclusive Fish bodies and fins, DS Store Items' animals and
  the eel's rock, and the 14 Unused Flowers whatever settings are found for
  the save (before, only when the save's game copy or data files showed the
  setting), marked "(patcher)"; their pictures ship with the patcher. With no
  save chosen nothing is hidden by Show Spoilers (Fish Tycoon offered no fish
  at all). Discoveries are read with the DS Fish and New Flowers data files
  whenever the save has them.
- **Picture Studio: more plant stages.** Make your own's Plant Stage now also
  has Seed (just planted: the game draws the planted soil only), Sprout (age
  3) and Growing (age 15), each checked against the game's own draw in Unicorn
  like the other stages.
- **Picture Studio: "Facing"**. The box under the preview is now "Facing:"
  (Facing left / Facing right / Turning), in "From my save" and in Make your
  own's Fish and Creatures tabs. Plant Tycoon has no facing or frames, so the
  plant window no longer shows those fish boxes.
- **Picture Studio: decorations and creatures in their own sub-list.** In
  "From my save", a tank that holds fish lists its decorations, creatures and
  anything else that is not a fish in a "Decorations and creatures" node after
  the fish (Plant Tycoon: "Decorations and other things" in a greenhouse). "Save
  all in this tank/greenhouse" still saves the whole tank, the non-fish in a
  folder of that name inside it, and says how many of each it saved.
- **Fixed: Picture Studio drew Radioactive Plant Formula plants wrong** (Plant
  Tycoon, "From my save"). A plant given the formula carries flowers on the
  extra spots Store Upgrades and Items.dll adds to the game's shape tables at
  start-up; the studio drew them with the stock tables, where those spots are
  empty, so the flowers landed at the picture sheet's corner: loose flowers far
  up and to the left, the plant itself pushed small to the right. A saved plant
  with a flower on such a spot is now drawn with the formula's tables, as the
  patched game draws it (checked call for call against the game's draw run in
  Unicorn, for every formula foliage and for every pot in a real save).

## v1.0.18

- **Fixed: the patcher would not start** ("No module named 'cheat'") from the
  first v1.0.18 download, which left out `src/cheat.py`. The build now refuses
  to make a ZIP that leaves out any module the patcher imports.
- **Picture Studio** (Tools tab, new). Shows the fish, creatures and
  decorations in a Fish Tycoon save, tank by tank (Tanks 4-6 too), and
  pictures you make from any fin, body, stage and state, drawn exactly as the
  game draws them, and saves them as transparent PNGs at the game's size, 2x,
  4x or a custom size, with or without a small margin; "Save all in this tank"
  saves a folder of them. Plant Tycoon too: every pot greenhouse by greenhouse
  (Greenhouses 2-6 with extra greenhouses) and the decorations, and plants made
  from any flower and foliage at seedling, budding, normal bloom, max bloom,
  max bloom with every effect or dead, in any shape and pot, plus decorations,
  bugs and pots. As in the game, a fish under 20 is not named (with Show
  Spoilers off it is "Baby fish" / "Teen fish", in the list and file names). The
  drawing rules are the game's own, ported to Python and checked against the
  games' draw code run in Unicorn; no Pillow is needed (a small PNG reader and
  writer, src/picture_image.py). Tests: tests/test_pictures_fish.py,
  tests/test_pictures_plant.py, tests/test_picture_image.py,
  tests/test_picture_studio.py.

- **Breeding Guide, Collectopedia**, both games: a new tab, a checklist of
  every species (Fish: body x fin; Plant: foliage x flower; the DS Exclusive
  Fish and Unused Flowers too when that setting is on for the save). A box is
  ticked exactly where the save's own discovered record (and the setting's
  data file) says the species was obtained; read only, fresh for each save
  and player, and the player cannot untick it. A Grid view (a row per body or
  foliage, a column per fin or flower, each with its picture and
  "collected/all"; a tooltip names the species) and a sortable List view
  (name, parts, rarity, collected); "n of N species collected", per rarity in
  the game's words and per part; All / Collected / Missing and Search; Export
  to .xlsx / .csv. With Show Spoilers off a species not collected is "?", no
  name or picture, and an undiscovered part is "?" (the no-leak tests cover
  the tab, its tooltips and its exports).
- Breeding Guide, Plant Tycoon's Seed Pictures: a grid, a row per foliage
  ordered by the game's classes (A Common, B Endangered, C and D Extinct; the
  game's foliage order within) and a column per seed tier, lowest first (the
  four frames (foliage - 1) x 4 + k, k by the packet's flower at 0x41DD54:
  Common, Endangered, Extinct, the rarest Extinct flowers), then the patcher's
  Legendary Seed with Unused Flowers on. Spoilers off keeps the discovered
  foliages' rows only.
- **Extra Seed Box** (Plant Tycoon, Add new store upgrades and items): the
  six seed box items on the Upgrades view (the Fourth to Ninth) are one item
  now, bought like the Extra Greenhouse: each click asks Yes / No for the next
  box in order ("Buy the Fourth Seed Box for $1000?"), $1000 each ($0 with
  Free upgrades or Everything is Free); the tooltip says which is next
  ("Extra Seed Box 4 of 6"), a tick and "You already have all six extra seed
  boxes!" once all are yours. It stands where the stock store shows its seed
  box, beside the Extra Greenhouse; the tool shelf is otherwise just the
  greenhouse and the sprinklers. Saves keep their boxes (nothing changes in
  `Seed Boxes <slot>.dat`), and Seed Storage still pages Boxes 1-3, 4-6 and
  7-9. Mockup: docs/images/extra-seed-box-store.png.
- **Extra Nursery item a bit smaller** (Plant Tycoon, 5 extra nurseries). The
  golden pot on the Upgrades view's Nursery shelf was drawn at its full 76 x 64
  (the plant store's draw ignores the 0.84 scale it was given), taller than the
  Time Warp clock and the coins beside it. It is now pre-scaled to the clock's
  visible height (52 px), standing on the same shelf line, from a new row 20 of
  the Upgrades chemicals sheet, drawn at scale 1 at (449, 296); its click and
  tooltip rectangle is its picture's (453-514 x 305-356). Tests:
  tests/test_nursery_icon.py.
- **Extra chemical slots** (Plant Tycoon, new setting, off by default,
  EXPERIMENTAL; needs Add new store upgrades and items, which it turns on;
  Enable All turns it on). The greenhouse's Tools box is a 4 x 2 grid (the
  four tools, and the 4-slot chemical tray under them); a second page of 8
  chemical slots fills both rows, 12 in all. Bought once on the Upgrades
  screen: Extra Chemical Slots, on the chemicals shelf's third row under the
  Formula Bomb, $10,000 ($0 with Free upgrades, through the Upgrades DLL's
  price), with a tick afterwards; until then the tray is the stock four. Then
  a small gold arrow (the game's own, pre-scaled) and "1/2" / "2/2" in the
  game's font sit on the Tools box's plaque, clear of every other control;
  clicking the arrow or carrying a chemical over it turns the page (the tools
  stay on page 1; a tool in the hand stays there). Each page-2 slot is run by
  the game's own code: picked up, its record takes a stock tray record's place
  (that slot's own bottle waits and is drawn in its place), so every chemical,
  the game's and the Upgrades screen's, is used with its doses, kept in the
  hand while doses remain, and the Upgrades screen's four go in the trash
  (PR #76) exactly as from page 1. The store fills a chemical onto its own
  bottle on either page, else the first free slot of page 1, then of page 2,
  and refuses ("There is no room in your Chemical Tray.") only when all 12
  are full. A held bottle let go or clicked on another slot of either page
  moves there (empty), stacks (the same chemical) or swaps. Every chemical
  slot of both pages has a tooltip of the game's own kind with the chemical's
  name and doses left ("Revival Potion / 2 doses left"), none over an empty
  slot or the bottle in the hand; they replace the stock tray tooltips while
  the setting is on, bought or not. The tray is shared by every greenhouse
  (with 5 extra greenhouses too) and untouched by the Time Warp. The save
  keeps its stock layout (a page-2 bottle in the hand is put back for the
  save and picked up again after); page 2 and the purchase are kept per save
  slot in "Plant Tycoon Fix Patcher Data\Extra Chemical Slots <slot>.dat"
  (written atomically, set aside if unreadable, understood by Back Up Saves);
  a new game empties it. Turning the setting off loses nothing: Store
  Upgrades and Items then puts page 2's chemicals into the stock tray on load
  as far as they fit, and the file keeps the rest and the purchase (rewritten
  only when the game saves). New companion "Extra Chemical Slots.dll"
  (native/ftfp_chem_slots), loaded after every other companion: seven code
  sites (five greenhouse calls, the tray's add and room) overlapping no other
  patch, and the greenhouse screen's mouse and activation slots, chained with
  Greenhouse Counts and Extra Greenhouses; all or none. Store Upgrades and
  Items: the item, the save events passed on, the setting-off fallback, and
  two more rows of its chemicals sheet (the item and the arrows). Tests:
  tests/test_chem_slots.py (Unicorn, the vanilla executable, both DLLs).
- **Muta-Fin and Muta-Body** (Fish Tycoon, DS Store Items) and **Muta-Flower
  and Muta-Foliage** (Plant Tycoon, Add new store upgrades and items), four
  new chemicals on the Upgrades screens, $2,500 for 3 doses each ($0 with Free
  upgrades or Everything is Free). Each is its game's own mutation chemical
  for one part only. Fish: the stock Unknown Chemical's dose (0x420E93) with
  its body-or-fin roll left out: the same fish (live, health not 0, not a
  seahorse-type record, any age, the tank on screen, over the stock loop's
  records, so Bigger tanks too), the same 26.03% each, the same step (stock,
  or DS Exclusive Fish's step_gene through a new export, so the DS genes come
  only with it), the same sprite rebuild, sparkle and next update; the other
  part never changes. Plant: the Mutation Liquid's own step function (0x42FA80)
  entered at its flower or foliage branch, then the rest of its case
  (0x426EFA: discovery, Unused Flowers' discovery, the encyclopedia, the
  sparkles); its 50/50 direction and bounces, Unused Flowers' 37 bound, the
  foliage regrowth. Doses, stacking, Universal and Extra supply slots, the
  supply-slot tooltips, the trash and German texts as the other patcher
  chemicals. Icons are recolours of the stock bottles (scripts/build_muta_assets.py:
  royal blue, sea green, pink, green), the Plant ones in chemical-sheet rows
  21-22 (chemicals 48-49; the sheet is 23 rows, the dialog picture bound
  0x32). DS Exclusive Fish lends DS Store Items 32 sprite entries (was 26).
  The Breeding Guide's how-to-get texts name them. Tests compare every Muta
  dose with the stock chemical's, byte for byte, over many seeds of the
  game's own rand() (tests/test_muta_chemicals.py).
- Supply slot tooltips are patch-accurate, read from the running game's own
  code: the Unknown Chemical shows its count only when the use's "set to 1"
  (0x4210B7) is gone (Unknown Chemical: 3 uses, Universal supply slots), and
  each stock egg shows its stack only when that egg's own hatch keeps the
  stack (Universal supply slots' patches at 0x4213A7, 0x421476 and 0x421549),
  instead of inferring the eggs from the use trampoline. Tests build the
  pinned executable of every setting that changes a count (and Enable All),
  put each supply in its slot with 1-3 left, and use it on the tank with the
  game's own code until the slot is empty: the uses always equal the
  tooltip's number. Fix vanilla bugs' Plant of Incubation adds a baby to a
  batch, never a batch, so egg tooltips are unchanged by it.
- **Everything is Free**, both games, a new setting: "Every store item and
  upgrade is free. Obviously a cheat mod, have fun!" Off by default and the
  first **cheat** setting (`"cheat": true`, src/cheat.py): the patcher shows
  CHEAT beside its name, styled as the EXPERIMENTAL label, and **Enable All
  no longer turns it on** (Defaults leaves it off too; tick it yourself;
  Disable All turns it off). Every price the player pays is $0 and shown as
  $0; only prices change, every limit stays. Fish Tycoon: the stock store's
  prices all live in the state's item table (+0x74 + item x 20, research at
  0x240/0x254/0x268), and each read of it is zeroed in place, 20 patches: the
  panel's price line (0x4274AD), the Buy click's money test (0x428118), the
  supply-slot purchase and its Money Spent (0x427553/0x427560; the universal
  slots and Extra Supply Slots buy through it), the permanent-item purchase
  (0x427B83/0x427B90), the Golden Seahorse refund (0x427EA2/0x427EAF, so it
  refunds $0) and the six research charges (0x427600). The table, which the
  save holds, is never written. Plant Tycoon: the purchase dialog's price
  (dialog + 0x84) is read as 0 by its seven cash tests (never too poor), its
  17 "Price: $%d" lines and its four Buy charges (AddCash at
  0x432D96-0x432E1D), 28 patches; seeds, tools, chemicals, nursery items and
  every Upgrades item sold through the dialog (Legendary Seeds, the formula,
  the potions, Revita-Seed, the Bomb, Seed Boxes 4-9) go through it. The
  setting ships "Everything Free.ini" beside the DLLs; DS Store Items, Store
  Upgrades and Items (Free upgrades implied: Time Warp, Add Money for $0 that
  still adds $1,000, the Extra Tank, Extra Supply Slots, the Extra Greenhouse
  and Nursery, the Auto items) and Multiple Ornaments (copies) read it at
  start-up. No patch overlaps another setting's or any companion DLL's site
  (scripts/pin_everything_free.py checks, and tests/test_everything_free.py
  emulates every kind of purchase, patched and stock, in Unicorn).

- **Supply slot tooltips and page numbers** (Fish Tycoon). DS Store Items:
  every supply slot, the stock four and the extra ones, shows a tooltip while
  the mouse is over it, in the game's own hint box (the hint object's own
  box drawing, 0x423280: its fill and rope edges) just under the top bar, in
  the hint font: the item's name (the game's own names, German too) and what
  is left of it as the game will spend it -- "2 doses left", "1 use left" for
  the stock Unknown Chemical (its count with Unknown Chemical: 3 uses or
  Universal supply slots), "1 batch left" for eggs (the stack with Universal
  supply slots); the fish food by name only. None over an empty slot, while
  a hint is up or while something is held. Drawn where the game draws its
  hints, after what the hand holds (0x41D127, a new DS Store Items site that
  no other companion or patch touches). It belongs to DS Store Items, so it
  shows whenever that setting is on, with or without Extra supply slots,
  which tells it what each place shows (FtfpSupplySlotsShown). Extra supply
  slots: "1/3", "2/3" or "3/3" under the slot arrows once the slots are
  bought, in the game's own font, small and in the bar's yellow.
- **Extra supply slots** (Fish Tycoon, new setting, off by default,
  EXPERIMENTAL; needs DS Store Items, which it turns on; Enable All turns it
  on). Eleven supply slots instead of four, in three pages beside the tank
  screen's slots (page 1 the stock four, page 2 four more, page 3 three more),
  turned by two small arrows right of slot 4 (the stock UP_ARROW art, as the
  extra tanks' arrows), or by carrying an item over an arrow. Bought once on
  the Upgrades screen: Extra Supply Slots, $10,000 ($0 with Free upgrades);
  before that the arrows are grey and refuse with "You don't own the extra
  supply slots yet!" where Extra Tanks says its own. Each extra slot is a
  stock slot record run by the game's own code: picked up, it takes the
  place of the stock slot its item is used from (the stock slot's own record
  waits and comes back), so every medicine, chemical and egg, DS Store Items'
  Radioactive Growth Hormone, Revival Potion, ClonaFish and Exotic Fish Eggs
  too, works from it exactly as from slots 2-4, the trash included; the
  stock store's Buy and DS Store Items' purchases fill the first free slot
  over all three pages (a stack of the same item first with Universal supply
  slots). Supplies can be dragged between any two slots, on any page (moved,
  stacked or swapped; without Universal supply slots slots 2-4 keep their
  kind). The save keeps its stock layout; the seven slots and the purchase
  are kept per save slot in "Fish Tycoon Fix Patcher Data\Extra Supply Slots
  <slot>.dat" (written atomically, set aside if unreadable, understood by
  Back Up Saves); a new game empties them. New companion "Extra Supply
  Slots.dll" (native/ftfp_supply_slots), loaded after Extra Tanks (or first,
  loading Multiple Ornaments / DS Exclusive Fish itself); ten sites, all or
  none, five of them chained with Extra Tanks, Multiple Ornaments and DS
  Store Items. Turning it off keeps the file: the items come back when it is
  turned on again. Tests: tests/test_supply_slots.py (Unicorn, the vanilla
  and Universal supply slots executables, DS Store Items beside it, and the
  executable with every Fish setting on).
- **Seventh, Eighth and Ninth Seed Box** (Plant Tycoon, Add new store
  upgrades and items): $1000 each like the Sixth ($0 with Free upgrades),
  bought in order after the Sixth through the stock purchase dialog (its
  "You need the previous upgrade first!", "You already have this item!" and
  can't-afford answers, the Fourth-Sixth's art, the tick once owned). They
  stand in their own column on the tool shelf at x 322, left of the Extra
  Greenhouse and the Automatic Sprinklers, overlapping nothing. Each opens a
  40-seed drawer in a third chest: the Seed Storage arrows now step through
  "Boxes 1-3", "Boxes 4-6" and "Boxes 7-9" (each page once it has a box,
  then round again), with every drawer, click, drag and drop working as in
  boxes 1-6; the greenhouse fills boxes 7-9 once 1-6 are full; Sort Seeds
  fills 1-3, then 4-6, then 7-9 (360 seeds at most, the same check that no
  seed is lost). `Seed Boxes <slot>.dat` is version 2 (the six purchases and
  both new chests); a version 1 file loads with boxes 7-9 empty and is
  rewritten as version 2 at the next save; a damaged file is set aside as
  `.unreadable`, never deleted; a new game starts with none. Game Mechanics:
  a new "How many seeds you can hold" section (120, 240 or 360 in boxes, the
  8-slot tray, up to 75 ripe seeds on plants per greenhouse, 450 with
  Greenhouses 2-6, and the totals), checked against the code. Mockups:
  docs/images/seed-boxes-7-9-store.png and seed-boxes-7-9-storage.png.
- Treated fish and plants sell for the highest possible price (both games).
  A fish given a Radioactive Growth Hormone dose (DS Store Items), and a plant
  given the Radioactive Plant Formula or its Bomb (Store Upgrades and Items),
  is marked; when it is sold you are paid its species' highest selling price,
  the Breeding Guide's "Highest selling" with Max effects (Fish: 2B - 1 with B
  after both Advertising levels, a Golden Guppy $475; Plant: the highest
  asking price a visitor still buys at with every effect at its best, a
  Fabled Lemonbush $1186), into the money, Money Earned and the selling
  scene's sold-fish price. The sale chance and timing are still the asking
  price's. Fish: the one sale call (0x4244D4, the Sale Tank and Tanks 4-6 lent
  its place); the mark is the fish record's +0x48, a dword no game code reads
  (written only by the birth, as 0, and the record copy 0x41E850), so it
  follows the fish through moves, Tanks 4-6, saves and ClonaFish clones (a
  clone of a treated fish is treated); newborns never are; cleared at the
  sale, death, the trash or a revival. Plant: the sale's two price reads
  (0x435CF2, 0x435D12), every nursery, the off-screen ones too; the mark is
  'R' in the pot's +0x9F, the byte the Revival Potion's 'S' uses on dead
  plants (a plant that dies loses 'R' first), so it follows the pot through
  Extra Greenhouses and saves; cleared at the sale, death or replanting. The
  three items' store texts say so ("Treated fish sell for the highest
  possible price!", German "Behandelte Fische werden zum Höchstpreis
  verkauft!"; "Treated plants sell for the highest possible price!"). The
  price maths is native/common/max_sale_price.h, checked against the Python
  for every species.
- **Max Prices button**, both games, part of the Optimize Prices button
  setting: a second button, "Max Prices", left of each Optimize Prices
  button in the same style (Fish Tycoon: the Species Chart's bar at x
  400-519 and the Fish Store's bar at x 420-539, between "Your cash" and
  Optimize Prices; Plant Tycoon: the Nursery's brick strip at x 449-611).
  It asks "Set every discovered species to its highest selling price?
  Fish/Plants at this price sell much more slowly." and on Yes sets every
  discovered species to the highest asking price a buyer still accepts, the
  Breeding Guide's "highest selling", then says "N prices set.". Fish
  Tycoon: 2 x base price - 1 in every save, because the sale roll
  (0x424240) compares the asking price only with the species' own base price
  (0x4243DC-0x4243EA); ornaments, the Golden Seahorse and Advertising change
  the odds, never the limit (Advertising's research raises the base price
  itself, read at the click). Plant Tycoon: the price visitors see must stay
  below 2 x value (0x436BE0); the Golden Berries of Wealth (state + 0x2183,
  a quarter off the price seen, 0x436E22) are the only save-wide step and
  raise the limit; Plant Food, pruning, dead leaves, health, flowers and
  pests are each plant's own and are left out. The maths is the guide's own
  price search (shop_max_price in src/breeding_*.py, pm_*_max in
  native/common/price_math.h, checked equal for every species value). The
  same companion DLL, the same vtable slots: the install is still all or
  none.
- Game Mechanics, both games: the number of species. Fish Tycoon 441
  (21 bodies x 21 fins; the species-discovered count, 0x419240, walks the
  same 21 x 21 entries), 784 with DS Exclusive Fish (28 x 28, 343 more, its
  DLL's own count). Plant Tycoon 529 (23 foliages x 23 flowers; the
  Statistics screen's Species Discovered, 0x44C572-0x44C59F, walks the same
  23 x 23 flags), 851 with Unused Flowers (23 x 37, 322 more, added at
  0x44C5A1). Tested against the Breeding Guide models and the executables'
  own loops.
- Breeding Guide, both games, Show Spoilers off: the Fins, Bodies, Flowers
  and Foliage tabs and their picture tabs list exactly the parts the save has
  discovered, with "n of N discovered" at the top (the patcher's DS fish and
  Unused Flowers counted only when that setting is on for the save). A part
  is discovered when a species the save has discovered has it: neither game
  keeps a flag per part (Fish Tycoon: a species' asking price, 0x41E2D0;
  Plant Tycoon: a byte per species, 0x42E2C4 and 0x426F11; the DS Fish and
  Unused Flowers DLLs keep the same per-species record in their data files).
  The picture tabs leave undiscovered parts out instead of showing a "?", as
  the sheets do, and the Seed Pictures show only the discovered foliages'
  packets. Nothing undiscovered is named anywhere with spoilers off: the
  Magic Fish of Mutation is no longer called the Wasp Grouper (in "how it is
  obtained", the effects buttons and their notes) until it is discovered, the
  Golden Berries of Wealth and Flower of Knowledge are no longer named by
  their species, and the rarest seed packets no longer name Arthurium and
  Tilia until both are discovered. Exports follow the same rule.
- Plant Tycoon, 5 extra greenhouses: the gold arrows moved from beside the
  greenhouse's name to the two sides of the screen, centred on the middle
  shelf (x 220-269 and 748-797, y 236-285). Both lie wholly outside the grid
  the game picks a pot by (0x423970: x 270-730, y 43-475), so a click or drag
  on any plant, pruning included, works everywhere as in the stock game; tall
  top-row plants no longer cover them. They are drawn over the plants (from
  0x429066, after the pots, plants and sparkles) and under whatever the hand
  holds (a dragged plant, seeds, pollen, a tool) and popups. A press inside an
  arrow is the arrow's even where the widest full-grown plants (Fern, Bonsai,
  Dieffenbachia, Oak, Tiger Fern) reach under it, and switches greenhouse once;
  a plant dropped on an arrow moves on as before. The name and the greenhouse
  counts stay where they were. The nursery arrows move up 3 px (y 1-50) so
  they end above every nursery plant's click box (0x436420).

## v1.0.17

New content for both games (DS fish, fins and store animals; the 14 unused
flowers and a store Upgrades page), bigger tanks, 3 extra tanks (Tanks 4-6),
5 extra greenhouses and nurseries, tank and greenhouse counts, the
Auto-Feeder, Automatic Sprinklers and Auto-Healers, a Tools tab, and fixes.

### Both games

- **Experimental settings.** 3 extra tanks, Bigger tanks: 30 fish, Multiple
  ornaments, 5 extra greenhouses and 5 extra nurseries carry the owner's
  "EXPERIMENTAL - USE AT OWN RISK" label: it is shown in red beside each name in
  the patcher, their summaries and descriptions start with it, and they are off
  by default ("Defaults" leaves them off; "Enable All" still turns them on).
  One shared flag (`"experimental": true` in the manifests, src/experimental.py).

- **Everything in one update.** The new settings work together:
  - DS Store Items' animals (the Golden Seahorse with it, the Puffer, Ray and
    Eel) move with their tank into Tanks 4-6 and are kept there in "Extra Tanks
    <slot>.dat" (version 4: each tank's 5 animal records after its block; a
    version-3 file has its animals in records 26-30 moved over when it loads).
    Buying an animal again ("one of each" with Buy Multiple Golden Seahorses off)
    sees the ones in Tanks 4-6.
  - The Time Warp warps Tanks 4-6 too.
  - Tank counts count the tank on screen, Tanks 4-6 included, and are drawn
    over 3 extra tanks' arrows, tank name and For sale button; the Optimize Prices button loads
    before Extra Greenhouses, which chains its two Nursery slots.
  - The Radioactive Growth Hormone, Revival Potion and ClonaFish reach all 30
    slots with Bigger tanks (they read the game's own bounds, which Bigger tanks
    rewrites), and the Optimize Prices button reads the 30-fish bound.

- **Tank and greenhouse counts** (on by default, both games). Fish Tycoon's
  tank screen shows, at the top left of the water, "Fish: 12 of 21 (8 adults,
  3 teens, 1 baby)" for the tank on screen (of 30 with Bigger tanks), its
  creatures ("Creatures: Golden Seahorse, Moray Eel", read from DS Store
  Items' animal records) and "Isolation tank: 1 of 1 (1 adult)". With 3 extra
  tanks it counts Tanks 4-6 too, and the lines move down (y 136) under the
  tank's name and For sale button. Plant Tycoon's greenhouse shows "Plants: 9
  of 15 (5 mature, 2 with buds, 2 seedlings)" along the top for the
  greenhouse on screen, Greenhouses 2-6 too; once an extra greenhouse is
  bought (the gold arrows show) the line moves under the arrows (y 62). The
  stages are the games'
  own: a fish is a baby at age 1-5, a teen at 6-19 and an adult from 20 (the
  view builder's picture thresholds, 0x413F1C and 0x413F65); a plant is a
  seedling before age 21 and has buds until 24, when it is mature (the
  selected plant's countdowns, 0x4237E3 and 0x423866). Dead fish and plants
  are shown apart as "Dead: n"; Fish Tycoon follows the game's German. Sick
  fish are named by sickness ("Sick: 2 fungus, 1 ick", German "Krank: ...
  Pilzinfektion, ... Weisspünktchen"; fish +0x40, 1 and 2), with "Low
  Health: n" (German "Niedrige Gesundheit") for live fish whose health bar
  the game draws red (health 25 or less, 0x41BF33), and plants by
  the status panel's words ("Infested: 2  Unhealthy: 1"; pot +0x28 set, else
  health below 30). A "Counts: On" / "Counts: Off" button (the water's top
  right; the greenhouse wall's top right) hides or shows them, remembered in
  "Tank Counts.ini" / "Greenhouse Counts.ini" beside the DLL, never in a
  save; it takes only a press on itself while nothing is held. Once an extra
  greenhouse is bought the plant button moves to (646, 4), right of the right
  gold arrow and above the greenhouse's name. Drawn
  every frame in each game's own font, on top of the tank or greenhouse (see
  "drawn on top" below), and display only. Each game's companion DLL
  (`Tank Counts.dll`, `Greenhouse Counts.dll`) is loaded by the startup loader
  (after Extra Tanks.dll; Extra
  Greenhouses.dll starts it itself) and loads the DLL the loader loaded before,
  so every combination without the counts keeps its pin. Pictures:
  [docs/images/tank-counts-fish.png](docs/images/tank-counts-fish.png),
  [docs/images/tank-counts-fish-off.png](docs/images/tank-counts-fish-off.png),
  [docs/images/greenhouse-counts-plant.png](docs/images/greenhouse-counts-plant.png),
  [docs/images/greenhouse-counts-plant-off.png](docs/images/greenhouse-counts-plant-off.png).

- No path is too long: the patcher's staging copy and the save backups use
  Windows' extended-length paths, so a deep output or save folder never fails
  with "path too long"; the staging folder's name is also shorter.

- The companion DLLs are named after their settings and kept in
  "Fish Tycoon Fix Patcher DLLs" / "Plant Tycoon Fix Patcher DLLs" inside
  the modded copy: DS Exclusive Fish.dll, DS Store Items.dll, Unused
  Flowers.dll, Store Upgrades and Items.dll, Extra Seed Boxes.dll.

- **Optimize Prices button** (new setting, on by default in both games, in
  the plain "- Modded" copy). Fish Tycoon: an "Optimize Prices" button on the
  Species Chart's bottom bar, left of Done; Plant Tycoon: one on the Nursery's
  bottom bar, at the right. It asks "Set every discovered species to its best
  price per day?" (the game's own Yes/No box); on Yes every discovered
  species' asking price becomes the Breeding Guide's "best per day" price for
  the shop as it is now, and an OK box says "N prices set." Fish: each
  species' base price (with the Advertising rises), the ornaments owned, the
  Golden Seahorse and the Advertising level, with a full selling tank (21 fish,
  or 30 with Bigger tanks; the crowd counts at most 21 adults, as the game does).
  Plant: each species' value, the Golden Berries
  of Wealth, and the visitor limit from the ornaments owned, the magic plants
  found and the bug collection with all 15 sale spots filled, for a healthy,
  flowering plant. The maths is the guide's own, ported to C
  (`native/common/price_math.h`) and checked against the Python for
  thousands of inputs. Only discovered species' price cells are written
  (the ones the game's own price controls write, so the screens and saves
  agree); the DS species and the Unused Flowers are included when those
  settings are on, through new lookups in their DLLs. A companion DLL,
  "Optimize Prices.dll", which the startup loader now loads after any other
  companion; it wraps two slots of the screen's table after checking both
  are the stock ones, or changes nothing.

- **Tools** tab, laid out like the Virtual Villagers Fun Patcher's: links
  for the game on the One Game tab and for each game, each with a "?" guide,
  opening Back Up Saves, Restore Saves, Rename Players and Game Mechanics
  windows that work like VV's. A backup is a checked copy
  (SHA-256, times kept) in the save folder's own Backups folder; a running
  game is paused for it and resumed. A restore, with the game closed, puts
  back the whole folder or one player slot, after backing up the saves as they
  are now. Every change backs the save folder up first.
- **Breeding Guide** (Tools tab), both games: a sortable, searchable sheet
  per part (Fish: Fins and Bodies; Plant: Flowers and Foliage) with how each
  is obtained, its rarity and its species; the species with the pairs that
  breed them, the best price per day and the highest price that sells, each
  with 0 and with Max effects; a Breeding Calculator and a Breeding Planner,
  each with three effects choices: 0 effects, Max effects without the
  mutation, and Max effects with it (Fish: "with Wasp Grouper"; Plant: "with
  Mutation Liquid", the seed after one dose); no mutation changes a price.
  Rarities are in the games' own words: Fish Tycoon's Common, Unusual
  (formerly shown as "Half-rare") and Rare, Plant Tycoon's Common,
  Endangered and Extinct seed packets, Legendary for the Unused Flowers.
  Every part's "how it is obtained" gives each route's exact odds and price
  from the game's code (eggs, starter eggs, Unknown Chemical, seed packets,
  Mutation Liquid, Legendary and Exotic eggs), checked by emulation. It
  names the exact parent pairs by the game's own body, fin, flower and
  foliage names, one line per parent ("Shark with Leaffish, Carp", with the
  chance for a DS or Unused Flowers pair), and names the parts the Unknown
  Chemical or Mutation Liquid turn into it; with spoilers off it names only
  discovered parts and counts the rest ("and 4 pairs with undiscovered
  fins"). No text in the guide shows internal gene numbers, sums or index
  ranges any more (the parts sheets' Index column is gone). A scrolling
  details pane sits under every sheet. Picture tabs: Fin, Body and Egg
  Pictures (Fish Tycoon), Flower, Foliage and Seed Pictures (Plant Tycoon),
  each grouped by rarity in the game's words, with the name and rarity under
  every picture in a scrolling grid. The pictures live inside the patcher:
  the first time the guide finds any copy of the game (the game folder picked
  on the Game tab, the patcher's "- Modded" or "- Modded Upgrades" copies, a
  default install, or a folder picked with the picture tabs' "Find game..."
  button) it copies every sheet it needs, read only (its Images folder, then
  Fish Tycoon's ft.dat, as the game loads them), into "Breeding Guide
  Pictures\Fish" or "\Plant" in the patcher's folder, with a manifest of each
  file's size and SHA-256, written in a temporary folder and swapped in
  whole; from then on every save folder and player shows them with no game
  copy needed. A cache that does not match its manifest is made again, never
  used. The patcher's own art (the DS sheets, Exotic Fish Eggs, the Unused
  Flowers' flower sheet, Legendary Seeds) comes from the patcher's own
  assets. No game art is in the repository or the release: the cache is
  built on the player's machine from their own copy and is ignored by git.
  With spoilers off an undiscovered part is a "?" with no name; with no cache
  and no copy yet, one line says to pick the game folder on the Game tab or
  click "Find game...". It reads the chosen save
  and player only, opens on the species that save has discovered (each
  species' own discovered flag; a species merely made of seen parts is not
  listed, suggested or planned through), and Show Spoilers (remembered)
  shows everything. DS Exclusive Fish
  and Unused Flowers species appear only for a copy patched with them.
  Export to .xlsx (written with the standard library) or .csv. The Fish
  Tycoon rules and prices are checked against the vanilla executable in
  Unicorn (tests/test_breeding_fish.py).
- **Game Mechanics** (Tools tab): how both games really work, read from their
  code, with every random roll's exact odds and what each patcher setting
  changes. It is read-only.
- **Free upgrades**, a new setting (both games), off by default; it needs
  the store's Upgrades screen (DS Store Items / Add new store upgrades and
  items) and turns it on, as Time Warp does. Every item on that screen costs
  $0 (shown as $0, no money taken); stock limits, the purchase questions and
  what each item does are unchanged, and the game's own store items keep their
  prices. Checked by running the store DLLs' own code against the vanilla
  executables in Unicorn (tests/test_store_extras.py).
- **Add Money cheat ($1,000)**, a new setting (both games), off by default,
  with the same dependency. A pile of gold coins (the owner's picture) on the
  Upgrades screen: $950, or $0 with Free upgrades, then +$1,000, any number of
  times. Money stops at the game's maximum: $2,147,483,647 in Fish Tycoon (a
  signed 32-bit int), $4,000,000,000 in Plant Tycoon (its own cash code,
  0x41ED70).
  The item is labelled "Add $1,000" (German "Plus 1.000 $"): Fish Tycoon's title
  font has no "+" and drew a box instead.
- **Time Warp**, a new setting (both games), off by default. A clock (the owner's
  icon) on the store's Upgrades screen: a flat $500 to play 1-72 real-time hours
  as time away, typed into a small Windows popup and confirmed Yes/No. No
  catch-up cap: Fish Tycoon feeds the hours in 4-hour pieces through its own
  fish update; Plant Tycoon moves each plant's clock and runs its own plant
  update, and the seed-restock timer moves too. Refused while time is stopped.
  Live-tested in both games (Normal, 2x / Fast, Stop Time, cancel, no money).
  After the warp has been played, an OK box says what it did, e.g. "Time Warp
  done: 12 hours played (72 age steps). $500 paid." (age units in Plant Tycoon;
  $0 paid with Free upgrades); a refusal shows no such box.
- With a setting that adds new content on (DS Exclusive Fish or DS Store
  Items; Add unused flowers or Add new store upgrades and items), the copy is
  "Fish Tycoon - Modded Upgrades" / "Plant Tycoon - Modded Upgrades" (folder
  and EXE), beside the plain "- Modded" copy, so the two never replace each
  other. A folder you name yourself keeps its name.
- **Restore Saves, one player slot:** the patcher's own files of that slot now
  include their temporary, previous and set-aside copies (for example
  "DS Fish 2.unreadable-1.dat", "Tank Animals 2.previous.dat") and the files
  beside the game's older copies of that save (slot + 20, and + 40 in Plant
  Tycoon). Before, such a file counted as belonging to no slot, so one copy
  that differed refused every one-slot restore.
- **Game Mechanics: every magic fish and magic plant, one by one.** How to get
  each (eggs or shop seeds with exact odds, breeding pairs, the Unknown Chemical
  or Mutation Liquid), its value and what finding it does, plus the win screens,
  the Trophy Case, statistics and one-time messages. Found from the code: a new
  game's two Seed Storage seeds always breed Plant Tycoon's Magic Tree of
  Fragrance. Both pages now cover the same topics, each mapping the other
  game's topics (or saying "not in <game>"), and both say the stores handle no
  hidden keys (no timed stock in Fish Tycoon; only the seed shelves in Plant
  Tycoon). Tests keep the parity.
- **Game Mechanics: Clocks and Hidden keys, clicks and cheats.** Each page now
  starts with a Clocks section (game time = age steps/units, real time = wall
  clock; what Stop Time, message boxes and a closed game do to each timer), and
  every duration names its clock (a test enforces it). New section listing every
  hidden key, click and cheat, from the code: Fish Tycoon's typed tank cheats
  (c +$1000, u full version, w fake win), the hidden Trophy Case strip, the
  selling shop's hidden click spots and all 40 shop tips; Plant Tycoon's
  hotkeys (Space pauses, F1 snapshot, F3 pointer, F10 unchecked price box), the
  faucet's 50 random tips, the nursery decoration clicks and the Sundial. Dead
  code (Fish's expiry check, Plant's "d then w" $50,000 cheat) is marked not
  reachable, also enforced by a test.
- **Game Mechanics accuracy pass.** Every fact on both pages was re-checked
  against the game code: 18 Fish and 21 Plant corrections (for example Growth
  Hormone runs one step's checks, the first-sale bonus only exists in tutorial
  games, the plant-bug qualifier lists, the Crude Butterfly Net, exact Extinct
  and Legendary seed odds), new patched lines for Bigger tanks and Add unused
  flowers, and every time now says real-life time or in-game age steps/units.
- **Game Mechanics: every store item, upgrade and research explained.** Fish:
  each medicine and chemical (doses, odds, which tank), every permanent item,
  ornament and the Second Tank, and Fish Environment and Advertising in full.
  Plant: Soil, Water, Shears, Net and Seed box upgrades one by one, every
  chemical's reach, each nursery ornament's two scores, and the modded Legendary
  Seeds, Radioactive Plant Formula and Fourth-Sixth Seed Boxes.
- **Game Mechanics**: a new "Which tank counts" section (Fish) and "Where things count" section (Plant): magic fish only in their own tank, owned items and ornaments everywhere, food and Ick/Fungal treatment also reach the isolation fish, magic plants permanent once discovered, plants for sale still in their pot.
- **Game Mechanics**: Fish Food research is explained in full (food
  duration per level, sickness odds, food look), and the starter-eggs entry
  shows why the first baby is always a Greenfin Spotanus and how a player
  can still end up without one.
- **Game Mechanics** covers every setting of this release in one consistent
  account: Bigger tanks at 30 fish (Tank 1, Tank 2, the Sale Tank and, with
  3 extra tanks, Tanks 4-6; the isolation tank holds 1), the store animals'
  own records, the Radioactive Growth Hormone's instant births, the Revival
  Potion, ClonaFish, the Revita-Seed and the Formula Bomb, Tanks 4-6 with
  their For sale buttons, the extra greenhouses and nurseries, and the tank
  and greenhouse counts.
- **Breeding Guide**: the Plant Tycoon help now says how "best price per
  day" is worked out (one pot grown to age 24 and sold, then replanted), in
  place of an old sentence that called it the highest price that sells.
- **Breeding Guide pictures**: a save folder whose own game copy is gone
  (e.g. "Fish Tycoon - Modded" after only "- Modded Upgrades" is kept) showed
  "No game copy was found" and "(no picture)" everywhere: the guide looked
  only for the copy named after the save folder, and was not told the game
  folder picked on the Game tab. It now looks in every folder the patcher
  knows (the Game tab's game folder, the output folder and copies and the
  folders they sit in, the default installs) and keeps the pictures in its
  own cache, so they show for every save folder and player of both games.
- **Tank and greenhouse counts are drawn on top.** The counts and their
  "Counts: On" button were drawn right after the screen's background, so
  decorations, ornaments, a big rock or the aerator's bubbles could cover
  them. Fish Tycoon's counts are now drawn first thing in the tank screen's
  overlay (its table's slot 0x443A70), after the tank's whole draw and its
  controls (3 extra tanks' arrows, tank name and For sale button and
  Multiple ornaments' copies included) and before what the hand holds (a
  dragged fish or ornament, a held tool). Plant Tycoon's are drawn at
  0x4291D2 in the greenhouse overlay, after the tables, pots, plants, bugs and
  tools and before what the hand holds, the bottom bar's money and news line
  and the timed messages; 5 extra greenhouses' greenhouse name, drawn after
  the overlay, never overlaps them. Popups and dialogs stay on top. The
  text, its places and the button are unchanged. Neither DLL touches the
  tank's background call (0x422013) or the greenhouse's background slot
  (0x469238) any more.
- **What the patcher adds goes in the trash.** The stock trash can (Fish: bottom
  right of the tank screen; Plant: the Trash bin by the cash) takes fish, seeds
  and plants, never a supply, chemical or ornament. Audited every item the
  patcher adds; the ones it did not take now go:
  - Fish (DS Store Items): Exotic Fish Eggs, the Radioactive Growth Hormone,
    the Revival Potion and ClonaFish let go on the trash can are thrown away,
    the whole slot with every dose or hatch left (the slot emptied as the game
    empties a used-up one), with the fish trash's sound and no question (the
    game asks only about a live fish). New site 0x421B52 (the release's call
    of the supply use).
  - Fish (DS Store Items): the Moray Eel and its rock now go together also
    when one of them is in Tanks 4-6 and the other is not (3 extra tanks'
    held tanks are searched after the stock ones).
  - Plant (Add new store upgrades and items): the Radioactive Plant Formula,
    the Formula Bomb, the Revival Potion and Revita-Seed, held from the
    chemical tray and let go or clicked on the bin, are thrown away with
    every dose left, with the bin's sound and no question, as a seed packet
    (the bottle leaves the tray as the game empties a used-up one). A plant
    selected at the time is never asked about or deleted. New sites 0x425FF2
    (the mouse-up's trash call) and 0x4272DC (the press off the pots).
  - Already taken, unchanged: Multiple ornaments' copies (after the game's
    question, any tank, Tanks 4-6 too; never the original), the DS store
    animals and the Golden Seahorse (the fish trash), anything in Tanks 4-6
    and Greenhouses 2-6 (shown in a stock place, so the stock trash runs),
    Legendary and new-flower seeds (sold for their value).
  - Never taken, as stock: the tools (Fish: the food; Plant: the watering
    can, shears, net and the other rack tools) and the game's own medicines,
    chemicals and eggs.
  - Tests: tests/test_trash_patcher_items.py runs every case on the vanilla
    executables in Unicorn (dropped on the can, by one pixel off it, in a
    maximized window, Tanks 1-6, the tools and stock supplies kept).
- **"Contains N doses."** Every patcher chemical's store description ends
  with the stock wording (the owner's rule): the Radioactive Growth Hormone
  said "Enough for 3 treatments." and the Radioactive Plant Formula Bomb
  "Contains 3 bombs."; both now say "Contains 3 doses.", as the Revival
  Potion, ClonaFish, Revita-Seed and the formula already did. The German
  Fish Tycoon texts keep the game's own "Reicht für 3 Behandlungen.".
  tests/test_consumable_doses.py checks every store item's text against the
  doses a purchase really gives.
- The patcher window keeps its pictures and remembered choices in its own
  Tk interpreter: with another Tk window still open, its title-bar icon
  could fail to load ("can't use pyimage as iconphoto").

### Plant Tycoon

- **5 extra greenhouses** (EXPERIMENTAL - USE AT OWN RISK), a new setting,
  off by default, in the "Modded Upgrades" copy (needs Add new store upgrades
  and items). Every greenhouse screen is named ("Greenhouse 1" the stock
  one). Up to six greenhouses of 15
  pots, 90 pots in all. An Extra Greenhouse item on the store's Upgrades
  screen sells Greenhouses 2-6 in order, $10,000 each ($0 with Free
  upgrades), ticked when all five are owned; a new game starts with none.
  The game's own gold arrows on the greenhouse screen page through
  Greenhouse 1 (the stock one) and the ones you own, and the screen says
  "Greenhouse n of m". Every
  greenhouse is the stock screen with the game's own code running on its
  pots, so every plant, chemical, tool, upgrade and magic plant works the same
  in each, and every greenhouse grows while you look elsewhere, while you are
  away and through the Time Warp (checked in emulation byte for byte against
  the stock pots). Drag a plant onto an arrow to move it to the same pot place
  in the next (or previous) greenhouse, or its first empty pot if that place
  is taken; pollen and seeds taken from a plant are carried between
  greenhouses, and held tools, chemicals and tray seeds stay in hand. Without
  extra nurseries the nursery keeps its 15 spots: at most 15 plants are for
  sale at once, counting every greenhouse. Greenhouses 2-6 are kept per save
  slot in "Plant Tycoon Fix Patcher Data\Extra Greenhouses <slot>.dat"; the
  save keeps its stock layout. Empty them before switching the setting off.
  Design: docs/plant-tycoon-extra-greenhouses-design.md; pictures:
  docs/images/extra-greenhouses-switch.png, extra-greenhouses-store.png.
- **5 extra nurseries** (EXPERIMENTAL - USE AT OWN RISK), a new setting, off
  by default (needs Add new store upgrades and items). An Extra Nursery item
  on the Upgrades screen's Nursery shelf sells Nurseries 2-6 in order,
  $10,000 each ($0 with Free upgrades). Without any, the stock limit of 15
  plants for sale holds; each one bought adds 15 (90 with all five). Each
  nursery is the stock nursery screen with its own 15 spots, visitors, prices
  and sales, named at the top ("Nursery 1" the stock one), with gold arrows
  to page through the ones you own; tagged plants fill them in order. While
  you are in the nursery all bought nurseries sell at once through the
  game's own buy roll (visitors only for the one on screen).
  Picture: docs/images/extra-nurseries-switch.png.
- The Time Warp also moves the clocks of the extra greenhouses' plants.
- Free upgrades also makes the Extra Greenhouse and Extra Nursery free.
- **R refreshes the seed shop**, a new setting, on by default. Press R in the
  Supplies store to restock the seed shelves at once (Legendary Seeds too),
  through the game's own restock roll (0x41DC60). Three byte changes: the
  store's ignored-key case goes through 32 bytes in the zero tail of .text.
  Proven by emulating the patched key handler.
- **Sort Seeds button**, a new setting, off by default. A "Sort Seeds"
  button on the Seed Storage title bar asks "Sort Seeds in Seed Boxes?" (Yes /
  No), then sorts every seed in the unlocked seed box space: by the class of
  the plant it grows (A to D), its foliage, its flower, then its parents
  (unknown "?" first), packed from the first slot, boxes 1-3 before 4-6.
  The sort is built in a copy and written only if it holds exactly the same
  seeds. Works with the Fourth-Sixth Seed Box arrows. Game Mechanics has a
  "Sorting seeds" section.
- **Add unused flowers**, a new setting, off by default. The 14 flower heads that
  ship in the game's art but no plant uses become flowers 24-37:
  - the owner's names: Nightingale, Rosetta, Lilac, Veronica, Violetta, Stella,
    Silvermist, Anagallis, Buttercup, Cerulean, Phalaena, Mirabilis
    (recoloured golden), Indigoberry and Prunus;
  - 322 new species, all in the rarest class;
  - reached by Mutation Liquid (now running over flowers 1-37 with unchanged
    odds) and by breeding.
  - It runs as "Unused Flowers.dll", loaded by a startup loader the patcher
    appends to Plant Tycoon.exe (the same loader as DS Fish), all or nothing.
  - It also stops the game's own out-of-range writes and the crash a new
    flower would otherwise cause in Bio-organic Plant Food, the Fertilizer
    Bomb and Mutation Liquid.
  - Saves keep their stock layout; the new species' prices and discoveries
    go in a file per save slot.
  - Mirabilis: a third of its trumpet tube, fading out, no green bulb,
    anchored halfway between the bell and the tube's end.
- **Add new store upgrades and items**, a new setting, off by default,
  needs Add unused flowers. An Upgrades link on the bricks of the Supplies
  store opens a view with only the new items, where they would sit in the
  store:
  - Legendary Seeds (three a day, $5000, prismatic packets, any foliage with a
    new flower; the stock packets keep their stock flowers);
  - Breeding with one of the new flowers follows the DS fish rule: the
    parents' average, an odd sum rounded up or down at random (stock x
    stock still rounds up, as in the game). It is part of Add unused
    flowers, so it works without the store upgrades too.
  - Radioactive Plant Formula ($10,000, 3 doses): far beyond spamming
    Fertilizer Bombs and Plant Food. Every branch grows (dead ones and the
    ones the plant's shape normally hides), the largest size, full bloom,
    and a flower on every spot of every branch and leaf: up to 6 per part,
    hundreds on a big plant. No dead leaves, full health, and always 5
    seeds (the owner: they were not consistent): a plant already pollinated
    gets all its seeds ripe at once (through the game's own ripening: its
    pollination age is moved 7 units back), and any other gives all 5 at
    its next pollination, infested or not (the old formula only gave back
    a pollinated plant's held-back seeds, still to ripen over 7 units, and
    left a plant pollinated later at the stock 5, 4 or 3). The mark is
    cleared when a new plant is planted in the pot. The Formula Bomb gives
    every plant it reaches the same.
  - Radioactive Plant Formula Bomb ($30,000, 3 doses): the stock Fertilizer
    every plant it reaches the same. A plant for sale stays for sale (the
    owner: the chemicals should not clear the Sell tag): the formula set
    the game's one-byte "branch roll done" flag (+0x9C) with a 4-byte
    write, which also cleared the next bytes, the on-sale flag (+0x9D) and
    the sold flag (+0x9E); it now writes the one byte, as the game does.
  - Radioactive Plant Formula Bomb ($30,000, 3 bombs): the stock Fertilizer
    Bomb's art made rainbow. One bomb gives every live plant in the
    greenhouse on screen one Radioactive Plant Formula dose: the pots the
    Fertilizer Bomb reaches, read from its own code.
  - Revival Potion ($10,000, 3 doses): a dead plant comes back to life at
    full health, with its value and price set again by the game's rules;
    parts dead before it died stay dead, as with the game's own healing.
    A plant that was for sale when it died is for sale again (the game
    takes a dead plant off sale at every update; the DLL remembers it in the
    pot's record, byte +0x9F, which no game code uses, so it follows the
    plant through Greenhouses 2-6, the nurseries and the save). If the
    nurseries are already full (Extra Greenhouses: 15 for sale per nursery
    owned, over every greenhouse) it stays off sale and a message says so.
  - Revita-Seed ($2,500, 3 doses): a plant that has given all its seeds can
    be pollinated again, exactly like a fresh plant.
  - the Fourth, Fifth and Sixth Seed Box ($1000 each): a second chest on
    the Seed Storage screen behind gold arrows, also filled by the greenhouse
    once boxes 1-3 are full.
  - It runs as "Store Upgrades and Items.dll" and "Extra Seed Boxes.dll", loaded
    by the unused-flowers DLL; the stock images are never replaced and saves
    keep their stock layout.
- The release ZIP now packages every companion setting's files (New Flowers'
  were missing).
- **Fix Vanilla Bugs**, a new setting (as in Fish Tycoon), on by default.
  Fixed: a new save no longer starts with every plant at the Flower of
  Knowledge (Nox Orchid) price, V + 3 x (V/4), though it has not found the Nox
  Orchid. The stock new game (0x41EF30) priced every species (0x41DBD0, called
  at 0x41EFB8) before it cleared the magic plant flags (0x41F170), so it used
  the flag of the save that was open, and the game opens your last save when
  it starts. The call at 0x41EFB8 now goes through a few bytes in the zero tail
  of .text (0x464950) that clear those same seven flags (state +
  0x2180..0x2186) first. Finding the Flower of Knowledge still raises every
  price, and Unused Flowers' 322 species follow suit. Proven by emulating the
  vanilla and patched code (tests/test_knowledge_price_new_game.py). Fish
  Tycoon has no such price.
- Fix Vanilla Bugs also repairs existing saves with Nox prices but no Nox
  Orchid: they are re-priced the first time they load. The load's call at
  0x41EEF9 (just after the save is copied in) goes through 0x464970 first. A
  save is repaired only when its Flower of Knowledge flag is clear and every
  species it has not discovered (V of 4 or more) asks exactly V + 3 x (V/4),
  a price the stock rule cannot give without the flag (V -+ Random(V/2) stays
  within V/2 - 1 of V). Only those undiscovered species are re-priced, by the
  price setup's own formula and Random calls; discovered species keep their
  prices, which you may have set, and a save with any other undiscovered
  price is left alone. Nothing else in the save changes, the game saves the
  new prices at its next save, and the repair never runs twice. Unused
  Flowers re-prices its 322 species in the New Flowers file by the same rule.
  Proven by emulating the vanilla and patched load
  (tests/test_knowledge_price_load_repair.py).
- **Credits:** Plant Tycoon's new flower names are by Virtual_Lady and
  Lorsieab2 (README, How to Use, the patcher window and the setting).
- Plant Tycoon, 5 extra greenhouses: the gold arrows now stand right beside
  "Greenhouse n of 6" on the top wall (x 367-416 and 583-632), where they can
  be seen and clicked; they were under the stock left panel and the camera
  button. Dragging a plant onto them uses the new places.
- **Automatic Sprinklers and Auto-Healer** on the store's Upgrades view (the
  sprinklers on the tool shelf under the Extra Greenhouse, the healer beside the
  Formula Bomb; chemical sheet rows 16 and 17): $10,000 each ($0 with Free
  upgrades), bought once with the same Yes / No as Add Money. At the top of
  every age unit of every live potted plant (every greenhouse, Greenhouses 2-6
  too, time away and the Time Warp unit by unit; hooks at 0x42E134 and
  0x42E2DF) and after each update: water 800 (never dry, below 100, and below
  the 900 above which the pest odds triple); pests cleared (one Plants
  Cured each) and health 100. A dead plant is never touched; a plant that dies of
  old age during a catch-up stays as the game leaves it. Dead branches from the
  age-7 roll are part of growth and stay.
- Unpurchase as in Fish Tycoon; ownership in "Plant Tycoon Fix Patcher
  Data\Auto Upgrades <slot>.dat".
- Mockups: docs/images/auto-upgrades-fish.png, docs/images/auto-upgrades-plant.png.

### Fish Tycoon

- **3 extra tanks**, a new setting, off by default, EXPERIMENTAL - USE AT OWN
  RISK, in the "Fish Tycoon - Modded Upgrades" copy. It needs DS Store Items
  (and turns it on): the tanks are bought on its Upgrades screen, the Extra
  Tank item, $10,000 each ($0 with Free upgrades), Tank 4, then 5,
  then 6; until then a tank's button is greyed out and refuses ("You
  don't own this tank yet!"), and the arrows skip it. Tank 4 looks like
  Tank 1, Tank 5 like Tank 2, Tank 6 like the Sale Tank without
  its For Sale sign (the game's own background and decoration draws). Tank 4, Tank 5 and Tank 6 are full tanks
  like Tank 1 and Tank 2, for breeding: fish live, age, eat, get sick,
  breed and give birth in them, and food, medicines, chemicals, eggs,
  ornaments, research, the plants, the magic fish, the Golden Seahorse, the
  DS store animals and Bigger tanks (30 fish) work there exactly as in a stock
  tank. Two
  small arrows left of the Tank 1 button page the tank buttons to the three
  new tanks and back; drag a fish, animal or ornament onto a button to move it
  there, or onto an arrow to move it to the previous or next tank (Tank 1,
  Tank 2, the Sale Tank, Tank 4, Tank 5, Tank 6, round). Each extra tank
  has a "For sale" button (Off at first): On shows the Sale Tank's For Sale!
  sign and sells its fish together with the Sale Tank's through the game's
  own sale roll, each selling tank lent the Sale Tank's place in turn (one
  sale a second, the same odds; the sale scene's pictures and "Fish for sale"
  count cover every selling tank; the crowd stays within the stock maximum).
  Every tank screen shows its name: Tank 1, Tank 2, Tank 3 (the Sale Tank),
  Tank 4, Tank 5, Tank 6. The toggles are saved per slot. The DS store
  animals move with their tank: in Tanks 4-6 they keep their own 5 animal
  places per tank, saved in the extra tanks' file (version 4 of it stores
  each tank's 5 animal records after its block; a version-3 file's animals,
  kept in fish records 26-30, are moved over when it loads), and DS Store
  Items' "one of each" check (with Buy Multiple Golden Seahorses off) sees
  the animals in Tanks 4-6 too. The game has room for four tanks
  only, so a companion DLL (`Fish Tycoon Fix Patcher DLLs\Extra Tanks.dll`)
  keeps three more tank blocks and runs the game's own code on them: the tank
  on screen is swapped into Tank 1's place, and every fish update runs the
  game's own update once more over the other blocks. The saves keep their
  stock layout; each slot's extra tanks are in `Fish Tycoon Fix Patcher
  Data\Extra Tanks <slot>.dat`. Empty them before turning the setting off.
  Checked tick for tick against a stock tank in emulation
  (tests/test_extra_tanks.py). Design:
  [docs/fish-tycoon-extra-tanks-design.md](docs/fish-tycoon-extra-tanks-design.md).
- **Maximizable window**, a new setting, on by default, in the plain
  "Fish Tycoon - Modded" copy. In windowed mode the Maximize button works and
  the window can be resized by its edges. Fish Tycoon draws through SDL 1.2 at
  a fixed size, and SDL gives its window no maximize box and pins its size.
  At any other size than the game's own, the picture is scaled to fill the
  window with its shape kept, black bars where it does not fit, smoothed
  (GDI HALFTONE; at a size where smoothing would take over 11 ms a frame,
  nearest pixel instead, so the game keeps its 33 ms frame), and the mouse
  is mapped back to the game's coordinates. At the game's own size (restored)
  and in fullscreen, everything goes through SDL exactly as before. A
  companion DLL (`Fish Tycoon Fix Patcher DLLs\Maximizable Window.dll`)
  routes the game's SDL_SetVideoMode and SDL_Flip imports through itself,
  after checking both and their thunks (0x42A606, 0x42A62A), both or neither.
  With DS Exclusive Fish on, its DLL loads this one. Plant Tycoon is not
  included: it draws through SDL2 (a different renderer). Emulated in
  tests/test_fish_window.py.
- **Fix Vanilla Bugs**, a new setting, on by default. In the stock game the
  two plants do each other's job: the $200 Plant of Incubation rescues
  starving fish and the $350 Plant of Nutrition adds 1 egg per batch. Four
  code bytes swap which plant each effect checks, so the Plant of Incubation
  adds the egg (Exotic Fish Eggs too) and the Plant of Nutrition rescues
  starving fish. Names, pictures, prices and saves are unchanged.
- **Tank creatures have full meters** (owner's request). With Fix Vanilla
  Bugs the Golden Seahorse is bought with health 100 and food 100 (stock:
  health 80-94, food 50), and with DS Store Items so are the Puffer Fish,
  Sting Ray and Moray Eel (they copied the seahorse's 80-94 and 50). A
  creature already in a save, the eel in its rock included, is filled to
  100 and 100 the first time the save is loaded with the patch, by the game's
  own load before anything reads the meters; the game saves it as usual.
  Nothing in the game ever lowers these meters (the age step skips them, and
  overfeeding never hurts them), so they stay full and no sidecar is needed.
  Only the two meters change: fish and everything else in the save load
  exactly as before. Proven by emulating the game's purchase and load code,
  stock and patched, and the DS Store Items DLL's (tests/test_vanilla_fixes.py,
  tests/test_store_extras.py).
- **Bigger tanks: 30 fish**, a new setting, off by default. Tank 1, Tank 2
  and the Sale Tank (Tank 3) hold 30 fish instead of 21 (the isolation tank
  still holds one; with 3 extra tanks, Tanks 4-6 hold 30 too, by the game's
  own AddFish limit): 28 byte changes to every place that assumes 21, so fish
  22-30 get everything fish 1-21 get (ageing, food, health, sickness and its
  spread, breeding, magic fish, medicines, chemicals, growth hormone, the
  store animals' effects, customers, selling). 30 is 10 x 3, so the loops the
  compiler unrolled three at a time only change their count. Every adult in
  the selling tank is for sale with the stock odds per fish, one sale a
  second at most as in the stock game; the crowd counts at most 21 adults,
  the stock game's most (one short routine). The state already has 31 fish
  records per tank and saves all of them, so the save layout is unchanged.
  Each family of effects is run in the game's own code, stock and patched,
  with the fish in slot 0 and in slot 29, and gives the same result
  (tests/test_fish_30.py). An earlier preview had this at 26 fish.
- **DS Exclusive Fish**, a new setting, off by default (fish manifest
  v1.3.0). The Nintendo DS version's seven extra bodies and seven extra fins,
  343 new species:
  - Reached only through the Unknown Chemical and the Magic Fish of Mutation,
    which can now step a Spotanus body or Twin-Fin fin one place further, with
    unchanged odds. Eggs, the store and two PC parents never give them.
  - A pair with a DS parent breeds by the DS game's rule (the average, an odd
    total rounded up or down at random); PC x PC is unchanged.
  - Prices, rarity tiers, names and fin placement come from the DS game.
    Sprites are generated from the DS art in the PC's 18-frame turn layout,
    with every DS fin placed per body/fin pair as the DS draws it.
  - Runs as a companion DLL ("DS Exclusive Fish.dll") loaded by a small startup
    loader the patcher appends to the executable. It checks all 69 places it
    changes in the running game and installs all of them or none, and writes
    a one-line log of the result. DS species data that does not fit the save
    goes in a separate file per save slot; saves keep their stock layout.
  - Docs: docs/fish-tycoon-ds-fish-testing-guide.md (how to get each fish),
    docs/fish-tycoon-ds-fish-technical-map.md (every address),
    docs/fish-tycoon-pc-vs-ds-differences.md (how the PC and DS differ for
    magic fish, items and research).
- **DS Store Items**, a new setting, off by default, that needs DS Exclusive
  Fish. An Upgrades button in the Supplies store opens the DS version's
  store items:
  - Puffer Fish, Sting Ray and Moray Eel, $1250 each: tank companions built
    like the Golden Seahorse, with the DS effects rescaled to the PC's age
    steps (health for healthy fed fish, food, and the eel's 1-in-10 save of
    a dying fish). The Golden Seahorse keeps its PC effects and gains its DS
    one.
  - The animals, the Golden Seahorse included, never take a fish's place:
    each tank has 5 animal places of its own, kept beside the save in
    "Fish Tycoon Fix Patcher Data\Tank Animals <slot>.dat" (written each
    time the game saves, atomically, and read back), so all 30 fish slots of
    Bigger tanks stay the fish's. A save from an earlier build, which kept
    them in fish slots 26-30, has them moved there the first time it loads;
    those slots are cleared only once the file is written. The file names
    the save it belongs to, so a save restored from a backup never picks up
    a later one's animals (such a file is set aside, never deleted). With
    Buy Multiple Golden Seahorses on they can be bought more than once.
  - The Puffer Fish puffs up now and then while it swims.
  - Holding an animal shows its name in the tank's info panel, as a fish's
    does: Golden Seahorse, Magic Pufferfish, Blue-Spotted Stingray, Moray
    Eel (the stock game showed none, not even for the Golden Seahorse). The
    store sells them under these names. Magic fish, medicines, chemicals and
    the store animals' own effects never touch the animals.
  - The Moray Eel's rock is a movable decoration; the eel goes home in it,
    moves with it, and is dragged out by its head. Trashing the eel trashes
    its rock, and the other way round. At home it idles in the cave mouth
    (a frame every 10 seconds) and every 30-90 seconds plays the DS's
    action burst at the DS's pace: it ducks, peeks, lunges and snaps out in
    front of the rock with a bite. Where the DS shows it behind the rock,
    it is drawn in front of it.
  - DS fins now sit on the body in the game: a left-facing fish (frames
    0-5) draws its fins at x + 50 - anchor and a right-facing one at x +
    anchor, the other way round from what the DS pair anchors assumed, so
    every DS fin was 8-26 px toward the head.
  - Exotic Fish Eggs, $2300: hatch only DS-exclusive bodies and fins.
    With Universal supply slots on, they stack and hatch from any of
    slots 2-4, like the stock eggs.
  - Radioactive Growth Hormone, $10,000 ($0 with Free upgrades), 3 doses:
    the stock Growth Hormone's bottle, shelf picture and dropper recoloured
    green (scripts/build_growth_hormone_assets.py, from the game's own art;
    picture: docs/images/radioactive-growth-hormone-fish.png). It is bought
    into slot #3 like the stock chemicals ("Replace chemical in slot #3?"
    if one is there; with Universal supply slots it stacks 3 doses a
    purchase and works from any of slots 2-4) and used on a tank the same
    way. Each dose reaches every live fish in the tank you use it on, any
    age (the owner: the stock Growth Hormone stops at 40, and stays
    stock). Every pregnant one gives birth at once through the game's own
    birth code, call for call (the litter, the Magic Fish mutation of the
    father's genes, the Magic Fish of Fertility's and the Plant of
    Fertility's extra babies, and a full tank losing the babies, all as a
    natural birth; the isolation tank never gives birth, as stock). The
    babies stay babies, exactly as born (the owner: a dose had raised them
    to 20, the age the game shows a species name from, so baby fish showed
    their names); a later dose grows them up. Then each fish that was in the
    tank before the births becomes an adult
    (age 20) if younger, gets full health (100) and is cured of ick or
    fungus (counted under Fish Cured); older fish keep their age. Dead fish,
    other tanks and the store animals are not reached. Fry are fish in the
    tank (eggs hatch straight into age-1 fish), so they grow up too; eggs
    on the shelf are not touched.
    On every difficulty, Hard included, the next update runs only one
    step's health, sickness and food checks, as the stock hormone does on
    Easy and Medium, so the fish stay healthy (the stock Growth Hormone is
    unchanged: on Hard it still runs every skipped step). DS Exclusive Fish now lends the
    store 24 sprite entries (was 16).
  - Revival Potion, $10,000 ($0 with Free upgrades), 3 doses, the owner's
    amber flask: a slot-#3 chemical like the hormone. Each dose revives
    every dead fish in the tank on screen at full health (100). A dead fish
    is only health 0 in the game, kept in the tank until you throw it away;
    the potion sets health 100 and the fish's clock to now, so the time it
    lay dead is not played as time away. Age, food, sickness and pregnancy
    stay as they were.
  - ClonaFish, $2,500 ($0 with Free upgrades), 3 doses, the owner's magenta
    bottle: each dose clones every live fish in the tank on screen once,
    any species, so each dose doubles the tank (the owner: it first cloned
    only fish no other fish shared a species with); an exact copy of its
    record, through the game's own AddFish, in slot order until the tank is
    full. The fish there before the dose are copied, so this dose's clones
    are cloned by the next dose, not this one. "The tank is full!" shows if not one
    could be cloned.
  - The new items read the game's own limits (the update's slots and tanks,
    the hormone's loop end, AddFish's), so they work the same with Bigger
    tanks, 30 per tank and extra tanks.
  - The new icons match their neighbours' visible size (the stock Growth
    Hormone's: 57 px in the store, 31 on the shelf); previews in
    docs/images/revival-potion-fish.png and revival-potion-plant.png.
  - Selling-tank customers no longer look at any seahorse-type companion
    (stock code read the Golden Seahorse's species data out of range).
  - Runs as "DS Store Items.dll", loaded by "DS Exclusive Fish.dll"; all or
    nothing, with its own log. Besides the game's own save, only the
    animals' "Tank Animals <slot>.dat" (and, with 3 extra tanks, the extra
    tanks' file) is written.
- **Multiple ornaments**, a new setting, off by default, in the "- Modded
  Upgrades" copy (owner's request: "the effect only works once and doesn't
  stack, the others are just for decorating!"):
  - The Shell, Pagoda, Diver, Fancy Coral, Sunken Antique Column and Sunken
    Ship can be bought again once owned, at their stock price, even with one
    already in that tank or another. Up to 10 extra copies per tank.
  - A copy is drawn, falls to the gravel, and is picked up, dragged, dropped
    and moved to another tank's button by the game's own ornament code, so it
    behaves exactly like the original; the trash can takes a copy (after the
    game's "Delete?" question), never an original.
  - The effect is counted once, as in the stock game: an ornament's only
    effect is that you own it (one more customer in the selling scene, fewer
    "more decor" thoughts), game-wide. Copies never touch it, and the
    customer and thought numbers are identical with 0, 1 or 3 copies
    (checked by emulating the game's own code).
  - Copies are kept beside each save slot in "Fish Tycoon Fix Patcher
    Data\Ornaments <slot>.dat" (written whole, then moved into place); the
    save keeps its stock layout and size. A file that cannot be read is set
    aside as "Ornaments <slot>.unreadable-N.dat", never deleted.
  - Runs as "Multiple Ornaments.dll", loaded by the startup loader before
    DS Exclusive Fish's or the Maximizable window's DLL; ten places, all or
    none, with its own log. Picture:
    docs/images/multiple-ornaments-tank.png.
- **Maximizable window: clicks land under the cursor.** In a maximized or
  resized window the game's own cursor was drawn at the unscaled pointer
  position (SDL reads the pointer itself with GetCursorPos + ScreenToClient
  after every batch of messages), while clicks were scaled, so a click landed
  up and to the left of the cursor: Tank Five or Six opened the Trophy Case
  (the magic fish shelf) and its Done button could not be hit. The DLL now
  also scales SDL's own ScreenToClient, so the cursor, hovers, clicks and drags
  all agree. At the window's own size nothing changes.
- **3 extra tanks: one place for "You don't own this tank yet!".** It was
  drawn beside the mouse, so a click on Tank Six put it off screen. It is now
  centred across the screen just under the top bar, for every button, arrow
  and drop.
- **3 extra tanks: carry over an arrow to reach Tanks 4-6.** Carrying a fish,
  DS store animal or ornament over either small arrow turns the tank buttons
  to the other page (once each time it comes onto an arrow), so it can be
  dropped on any of the six tanks' buttons. Letting go on an arrow itself
  keeps it where it was (before, an arrow moved it to the previous or next
  tank).
- **Optimize Prices on the Fish Store screen.** The Species Chart opens only
  with a fish in the isolation tank, so the Optimize Prices button is now also
  on the Fish Store screen, opened with Sell Fish, on its bottom bar between
  "Your cash" and Done. It is the Species Chart's button, lettered in the
  game's own font on that screen's bar, and a click does exactly what the
  chart's does: the same question, the same prices for every discovered
  species (native/common/price_math.h) and the same "N prices set." The chart
  keeps its button. "Optimize Prices.dll" now wraps four slots, the chart's
  command and opening and the Fish Store's, all four or none; the sale
  scene's customers and sales (and Extra Tanks' changes to them) are
  untouched. Picture: docs/images/optimize-prices-fish-store.png.
- The Optimize Prices pin script keeps the setting where it is in the
  manifest when it re-pins (it used to move it after the Maximizable window).
- **Auto-Feeder and Auto-Healer** on DS Store Items' Upgrades page, beside
  ClonaFish: $10,000 each ($0 with Free upgrades), bought once with the
  game's purchase question. In each age step of every live fish in every tank
  (Tanks 1-2, the Sale Tank, the isolation tank, all 30 slots with Bigger
  tanks, Tanks 4-6 with 3 extra tanks, on screen or not, time away and the Time
  Warp included), right after the sickness roll (a new hook at 0x4204B3): the
  Auto-Feeder keeps food full at 100 (never below 5, never starving; while it is
  owned a feeding by hand never costs health for overfeeding, a hook at
  0x4121F4); the Auto-Healer clears
  fungus and ick (one Fish Cured each) and sets health to 100, again at the
  step's death test. A dead fish is never touched. The owner's art: the green
  feeder and the same machine in hot pink (scripts/build_auto_healer_source.py),
  57 px tall like the store's other pictures (scripts/build_auto_upgrades_assets.py;
  DS Exclusive Fish lends two more sprite entries, 244 and 245).
- Clicking an owned one again asks "Unpurchase ...?" (Yes / No): Yes switches it
  off at once, no refund; buying it again costs the full price.
- Ownership per slot in "Fish Tycoon Fix Patcher Data\Auto Upgrades <slot>.dat",
  written with the save (a .tmp renamed over); a new game owns neither.

## v1.0.16

Fixes from a full audit of both games' patches and of the patcher around them.
Every patch was re-traced in the game code, every setting combination was
re-applied to the supported LDW executables, and each patched build was put
through the Windows loader with its patch bytes checked in memory. The patches
themselves were all correct; the fixes below are in the patcher, its texts and
its documentation.

### Fish Tycoon

- **Unknown Chemical: 3 uses** now also corrects the German store text,
  "Reicht für eine Behandlung." becomes "Reicht für 3 Behandlungen." (the
  game's own wording for Growth Hormone). Only the English line was changed
  before. Manifest v1.2.11; the pinned hashes of the eight combinations that
  include this setting changed, the other seven did not.
- **Universal supply slots 2-4** now warns, in both tabs, that switching it on
  or off on a save that already holds supplies changes their uses: an egg or
  Unknown Chemical bought with the setting off lasts three uses once it is on,
  and stacks or items in other slots misbehave after it is turned off. The
  executable cannot tell a leftover record from a real stack, so the warning
  asks players to use up slots 2-4 first.
- The Fish engine now enforces the resource-section pin its manifest declares,
  as the documentation already said it did.

### Both games

- **Patch Both** no longer writes one game and then refuses the other. An
  existing output folder the patcher did not create is now refused in the
  dry run, before anything is written, and a failed final swap puts the
  previous modded folder back.
- Games whose files are read-only now patch, re-patch and restore. Before,
  patching failed with "Access is denied" and left a staging folder behind
  on every attempt.
- The patcher window no longer gets stuck when its settings file cannot be
  saved (for example when it is extracted somewhere read-only): it still
  patches and closes, and says once that your choices will not be
  remembered.
- The save-location documentation is corrected. Both games keep saves in
  `Documents\LDW\<exe name>\<game name><number>.ldw`, so a modded copy has
  its own folder; the docs had the folder and file names swapped.

## v1.0.15

### Add Missing Assets to LDW Version

New Plant Tycoon setting, on by default. It adds sounds and images the LDW
download is missing, using the Steam version's files, which now ship in
`assets/plant_tycoon_steam/`. LDW no longer updates the games, so this is the
one exception to shipping no game files.

- Only additive. A file is copied into the modded folder only where the game
  lacks it. A game file is never replaced, and a bundled file identical to the
  game's own is ignored. The patch log records each file as added, identical
  and ignored, or kept at the game's version.
- Turning the setting off and patching again produces a folder without the
  added files, because every run rebuilds the modded folder from the vanilla
  one.
- Every bundled file is pinned by size and SHA-256 in the manifest, and all
  are checked before anything is written. `scripts/pin_plant_assets.py`
  regenerates the pins.
- `.gitattributes` keeps git from converting line endings in the bundle, so
  every checkout gets the exact pinned bytes. The release build checks every
  packaged asset against its pin, and a test compares what git stores with
  the pins.
- The executable is not touched, so the pinned executable hashes are
  unchanged and the setting has no effect on them.
- Upgrading keeps the new default. The saved settings file now records which
  settings existed when it was written, so a setting added later starts at its
  default instead of loading as unticked. Files from v1.0.14 and earlier are
  read the same way, and every choice they did record is kept.
- Plant manifest is now v1.1.0 (`plant-tycoon-pc-fixes-v2`). Folders written
  by the previous revision are still recognised and replaced normally.


## v1.0.14

The patcher now shows what each setting actually changes, not just what it is
for. No patch data, manifest or executable output changed.

- Every setting gained a **Technical details** disclosure listing each byte-level
  change it installs: the virtual address, the file offset, the size, and the
  note explaining what that change does and why. Collapsed by default, so the
  window stays readable for players and the detail is one click away for anyone
  who wants it.
- The PE checksum records are summarised in one line rather than listed
  individually; there is one per setting combination and they are bookkeeping
  rather than behaviour.
- Entries are grouped by the location they change, so several manifest entries
  writing the same place appear once, with a note saying variants exist.
- Tests assert every setting has detail, every change carries a note, the
  virtual addresses match the known layout, and nothing a setting installs is
  missing from what the reader sees.


## v1.0.13

Quality pass. No patch data, manifest or executable output changed.

- The packaged Fish technical details still carried a v1.2.6 heading while the
  manifest had moved to v1.2.10, so a reader of the release ZIP was told they
  were looking at a version that no longer exists. Corrected, and tests now
  fail if that heading stops naming the manifest version, or if a shipped doc
  describes a working setting as non-functional.
- Removed the orphaned v1.0.8 tag, left behind when that release was deleted.


## v1.0.12

### Buy Multiple Golden Seahorses

The Golden Seahorse setting works, and is renamed from "allow repurchase" to
"Buy Multiple Golden Seahorses" to say what it actually does. Its display name
changed; its id did not, so saved selections still resolve.

The base game blocks a second purchase in three separate places, all keyed off
the ownership dword at `state + index*20 + 0x78`:

- the store click handler compares that dword against the `+0x7C` field at VA
  0x4282CA and refuses when they differ
- the purchase routine returns at VA 0x427B66 before the code that deducts the
  price, so a confirm prompt appears but nothing is charged or granted
- the panel redraw shows "This is in your inventory." instead of the price at
  VA 0x42735C

Each is wrapped so store item 11 takes the normal buy path and every other item
keeps its original behaviour. Verified in game: the price shows, the purchase
charges, and the seahorse appears in the first free tank.

The setting is now on by default, alongside the other three fixes.

Everything shipped for this setting before v1.0.12 was wrong. It targeted item
18, the Diver Ornament; its jump landed one byte before its own wrapper; and
its second hook sat on the research items' code path. Those are recorded in
docs/golden-seahorse-defects.md.

### Other

- Plant Tycoon's old-age setting now spells out the routine: a plant's age
  starts at 0, becomes eligible once it passes 1720.0 internal age units (the
  double at VA 0x4695E0), and from then every update rolls Random(1000) and
  kills on 0-9, a 1% chance per eligible update that keeps recurring for the
  rest of the plant's life. The patch makes that range empty, so the chance is
  exactly 0. Plants still die of neglect and disease.
- Credited Claude AI's contribution in the patcher and in the repository
  description.

### Documentation

- Corrected the save-location claim. The docs said each modded build used its
  own "- Modded save location", which reads as a separate folder. It does not:
  both games build the path as `Documents\LDW\<game name>\<exe name><slot>.ldw`,
  where the folder is the game's own fixed name and only the file names come
  from the executable, through the `%s%d.ldw` format string in each build. A
  modded copy writes its files beside the original ones in the same folder.
- Documented that slot 0 is the settings file rather than a save, and that it
  follows the executable name too, so a modded copy starts with fresh settings
  instead of inheriting the original game's.
- Documented that renaming a modded executable changes which .ldw files it
  reads, so its saves appear to vanish until it is named back.


## v1.0.11

Golden Seahorse repurchase now works. It had four defects, not one.

- It targeted store item index 18, which is the Diver Ornament. The Golden
  Seahorse is index 11. Counting the 24-byte store name records from VA
  0x004578B4 gives 26 items, matching the `cmp edi, 0x19` bound on both store
  switches, with indices 0-7 the eight consumables the slots feature targets.
- The store-selection redirect resolved to VA 0x43F7FF, one byte before its
  wrapper at 0x43F800, landing on padding. Both it and the wrapper's internal
  branches are rebuilt against the correct addresses.
- The purchase-side hook at VA 0x004281BE was on the switch arm for the three
  research items, which the seahorse never reaches, and its wrapper ran off its
  own end into padding, crashing the game on any research item. Both patches
  are removed; those items are byte-identical to vanilla again.
- The section VirtualSize overlap was fixed in v1.0.9.

The setting now skips the single ownership gate at VA 0x004282B0 for item 11
only, and leaves every other item on its original path. It stays off by
default, as before. The three-setting build without it is byte-identical to the
output recorded in QA.md for v1.0.3.

Fish manifest is v1.2.6; every pinned hash and PE checksum regenerated.

Every other patch was audited the same way and all of them check out:

- Crimson Comet: the wrapper's `setb al` leaves the upper bytes of EAX zero
  because the roll is under 100, so the caller's `test eax, eax` reads it
  correctly. 20 percent confirmed.
- Unknown Chemical: the NOPped store is standalone, and EAX is reloaded before
  its next use, so removing it disturbs no register flow.
- Universal slots: every branch inside the 961-byte payload lands on an
  instruction boundary of the payload, and all 14 addresses it branches out to
  are genuine instruction boundaries in the original code.
- Plant old-age deaths: `jg` is a signed compare and the operand sign-extends,
  so 0xFF really is -1 and every roll 0-999 skips the branch.

Also fixed: output folders are now recognized by manifest family rather than by
exact id, so revising the manifest no longer makes the patcher refuse to
replace a folder an earlier release created. That break shipped in v1.0.10.


## v1.0.10

- Every patch now carries an accurate technical note: the address it changes,
  the instruction or string before and after, and why. The notes are written
  into the patch log beside each change, so a run records what it did and not
  just which bytes moved.
- Rewrote the setting descriptions the patcher shows, so each one states what
  it repairs, how, and how many places it touches.
- Documented three defects in the Golden Seahorse repurchase setting, two of
  them still unfixed, in docs/golden-seahorse-defects.md. The setting is
  labelled as non-working in the patcher and stays off by default.
- Removed the install-location scanning added in v1.0.7. Finding games is back
  to choosing the parent folder that holds them, the way the Virtual Villagers
  patcher does it: Find Both in Parent Folder, or one button per game.
- The release ZIP now contains docs/golden-seahorse-defects.md, which the
  README and several patch notes link to, and tests check that every document
  referenced from the README or a patch note is actually packaged.


## v1.0.9

Fixes Fish Tycoon builds that Windows refused to start with "This app can't
run on your PC".

- The two Golden Seahorse patches set the `.text` section's VirtualSize to
  0x40000, the section's raw end offset, rather than a size. That pushed
  `.text` to RVA 0x41000, past `.rdata` at 0x40000, and the Windows loader
  rejects an image whose sections overlap. Corrected to 0x3F000, the value the
  slots patch already used and the largest that clears `.rdata`.
- Every combination that enabled Golden Seahorse was affected: 8 of the 16.
  Combinations without it were unaffected, and Plant Tycoon was never
  affected.
- No PE checksum patch covered the Golden Seahorse combinations, so those
  builds kept a checksum computed for different bytes. There is now exactly one
  checksum patch per combination, each recomputed.
- Recorded the target's PE section layout in the manifest, and added tests that
  walk every setting combination to check no section overruns the next one and
  that each combination has exactly one checksum patch. These run offline and
  need no copy of the game.
- Regenerated every pinned output hash. Fish manifest is now v1.2.5.

## v1.0.8

- Autodetect no longer searches Steam or GOG library folders. Only the free
  Windows downloads from LDW's own site are supported, and no other
  distribution has been checked against the pinned executable identities.
- Documented that supported rule in the README and How to Use, replacing the
  v1.0.7 wording that listed storefront paths among the searched locations and
  so implied those copies would work.
- Noted that autodetect only fills in a path, and that whatever it finds still
  has to pass the exact identity check.
- An unsupported executable is now refused with the supported download source
  instead of a bare size or hash mismatch, so a copy from elsewhere — wherever
  it was found — says what to do about it.

## v1.0.7

- Added an `Autodetect Games` button that searches the usual Windows install
  locations for the exact `Fish Tycoon.exe` and `Plant Tycoon.exe` and fills in
  the vanilla and modded folder fields for whatever it finds.
- Added a `Scan a Folder...` button that runs the same search, deeper, in one
  folder or drive you choose.
- The search skips Windows system folders and any existing `- Modded` folder,
  runs on a background thread with live progress, and stops at a folder and
  time budget so a slow or cloud-synced location cannot hang the patcher.
- When one game is found in more than one place, the patcher asks which install
  to use instead of guessing.
- Added `Defaults`, `Enable All`, and `Disable All` buttons to each game's
  patch list.
- Moved the per-game `Find [Game]...` buttons up beside the new autodetect
  controls, so they work on both tabs, and every action button is now locked
  while a scan, patch, or restore is running.
- The window body now scrolls, so nothing is squeezed on a shorter screen.
- The search revisits a folder reached again from a nearer root, so a game in
  the default Steam library is still found after its Program Files ancestor was
  walked first.
- README: documented the requirements, the game search, the output-folder
  naming under its own heading, and how to run the tests.

## v1.0.5

- Added separate `Find Fish Tycoon in Parent Folder...` and
  `Find Plant Tycoon in Parent Folder...` buttons to the Both Games tab,
  alongside the existing combined finder.
- The finder accepts one exact vanilla executable in the selected folder or
  one of its immediate subfolders and refuses missing or ambiguous matches.

## v1.0.4

- Renamed generated game folders to exactly `Fish Tycoon - Modded` and
  `Plant Tycoon - Modded`.
- Renamed generated executables to exactly `Fish Tycoon - Modded.exe` and
  `Plant Tycoon - Modded.exe` so each modified game uses its matching isolated
  save location.
- Added a remembered GUI option for choosing the parent location where the
  modified game folders are created.
- Removed the vanilla executable filename from each generated modded folder.

## v1.0.3

- Replaced both picture assets with the final transparent PNGs supplied by
  Lorsieab2.
- Added emoji-sized plant and fish pictures around the creator sentence.
- Surrounded the main patcher title with the plant and fish pictures.
- Added a paired plant-and-fish application icon to the native window title
  bar.

## v1.0.2

- Replaced the text emoji banner with the two exact fish and potted-plant
  pictures supplied by Lorsieab2.
- Removed the pictures' dark square backgrounds and preserved transparent PNG
  assets in the GUI and release package.

## v1.0.1

- Added the requested `🐟🪴` picture-style emoji banner.
- Added the exact creator description:
  `🪴 Created with Codex AI. Made with love by Lorsieab2 :) 🐟`

## v1.0.0

- Combined the current Fish Tycoon Fix Patcher v1.2.4 and Plant Tycoon Fix
  Patcher v1.0.0 engines and manifests.
- Added One Game and Both Games workflows modeled on the Virtual Villagers Fun
  Patcher.
- Added remembered, auto-filled vanilla/modded paths and clickable folder
  links.
- Preserved exact-build validation, guarded patches, pinned hashes, backups,
  restore, full-folder copying, readback verification, and original icon
  resources.
## v1.0.7

- Added an opt-in Golden Seahorse repurchase setting targeting store item
  index 18 and its two already-owned purchase gates.
