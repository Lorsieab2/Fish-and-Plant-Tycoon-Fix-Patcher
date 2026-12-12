# Time Controls for Fish Tycoon and Plant Tycoon: investigation and plan

Status: plan only, no code. Laptop 2, 2026-12-11. The owner asked for "more time speed options ... like how the vf chat
does it". The reference is VF's Time Controls: VF2 `runtime/native/b200time/b200time.cpp`, header items 1-7, and VF1
`native/vf1fun/features.inc`, "game speed and pause".

Everything below was read statically from vanilla copies of `Fish Tycoon.exe` and `Plant Tycoon.exe` (capstone), plus
FP's own DLL sources. No game was run. Labels: **proved** means seen in the disassembly or FP source and re-checked;
**likely**; **unknown**.

## The design carried over from VF

- A patch of its own, "Time Controls": on by default and in Owner's Defaults. It is not a cheat.
- A small Windows-style dialog with a status line: Pause | Resume, the game's own speeds plus the new faster ones. No
  new hotkeys.
- It sets the game's speed field the way the game's own control does, and keeps the chosen speed each frame unless
  paused.
- **A non-stock speed is never saved.** Both games replay closed hours at the speed in the save (see below), so:
  - Save writes a stock speed and puts the live one back right after.
  - Load turns any non-stock speed into Normal (paused stays paused).
- The game's own speed UI keeps showing the truth, and keeps the chosen speed when unpaused.
- A companion DLL only, with no exe edits. It installs as a loader tail and chains slots the way Extra Tanks, Extra
  Greenhouses and Prune Zoom already do. The install is all or nothing: if any site is not as expected, nothing is
  written.

## Fish Tycoon

### 1. Speed field, writers, readers, tick

`state+0x1E168` (the game-state object, vtable 0x44249C) is an unsigned dword holding real **minutes per age step**.
There is no separate stop flag: **any value above 100 counts as stopped**. **proved**

| Stock choice (Options radio id) | Field | Age steps an hour | vs Normal |
|---|---|---|---|
| Stop Time (8) | 9999 | 0 | |
| 1/2 speed (9) | 15 | 4 | 0.67x |
| Normal (10) | 10 | 6 | 1x |
| 2x speed (11) | 5 | 12 | 2x |
| **new 5x** | **2** | 30 | 5x |
| **new 10x** | **1** | 60 | 10x |

10x is the fastest possible: a field of 0 would divide by zero (`div [ecx+0x1E168]` at 0x41FFFF and 0x420953).
**proved**

Every writer of the field (a scan of every disp32 0x1E168 reference): **proved**
- 0x418AFB: the state constructor's default, 10. This also runs for a new game with no save (0x41AC01).
- 0x41AAAD: the new-game reset 0x41AA70 turns a stopped speed into 10 and keeps any other value. It is called by new
  player 0x41AE50 (from 0x4177FA and 0x417D61) and by 0x41B02E.
- 0x41C2E6 / 0x41C2FF: the tutorial prompt 0x41C2C0. "No" writes 10, "Yes" writes 5 and sets the tutorial flag
  `state+0x1E4F8`.
- 0x421976: while that flag is set, opening the tank screen writes 5 every time.
- 0x4230D7: Options OK (0x422F10) writes `edi`.
- Load 0x41AE70 copies the whole record, the speed included.

The tick: the tank screen's update slot 0x443A74 (stock 0x422180 → 0x4220A0 → 0x4218D0) runs the fish update 0x41FE70
**once every 300 s** of wall-clock time, and once more when the tank screen opens (0x421AAA). **proved**. That the slot
runs every frame is **likely**.

The fish update, for each fish: **proved**
1. bank += now − last stamp.
2. The catch-up cap (0x41FF1D):
   - more than 72 h: the bank becomes 72 h, with no per-speed cap;
   - otherwise, at 5 the cap is 32400 s, at 15 it is 18000 s, and at 10 **or any non-stock value** it is 25200 s
     (7 h).
3. Stopped (above 100): the bank is set to 0.
4. steps = bank / 60 / speed.

Research uses the same speed (0x420915, 0x420953). Customers, sales and hints run on real time at every speed, as at
stock 2x.

### 2. Save, load and catch-up

- **Save** 0x419100 (thiscall, vtable slot **0x4424D4**). Slot 0 is the 0xE8-byte settings block and slot 11 a 0x2A
  block. Any other slot writes the 0x1E3C8-byte game record from `state+8`, so the speed is at record offset 0x1E160
  (file offset 0x1E178 after the 0x18-byte "ldwg" header). **proved**
- The callers are the autosave 0x4190C0 (through the vtable: slot 0, the game slot, then slot+20 as a backup) and the
  quit save in the destructor 0x41A5F0, which calls directly at **0x41A663** (game slot) and 0x41A66B (slot 0).
  **proved**
- **Load** 0x41AE70 (slot **0x4424D0**) only copies bytes. **proved**
- **Catch-up** is not in Load. Each fish keeps its last-update stamp in the save. The first fish update after loading
  (when the tank screen opens) plays now − stamp **at the speed in the field, which is the saved speed**: capped at 7 h
  (non-stock) or 72 h (when away longer than 72 h). A save holding 1 (10x) could replay up to 72 h × 60 = **4320 age
  steps**. That is exactly VF1's "aged 26 years and died" bug, so the never-save rule is essential here. **proved**

### 3. The stock UI, and where the button goes

- The speed is set only in the **Main Menu → Options** popup (0x422530, OnCommand 0x422F10, slot 0x443AC4):
  - a "Game Speed" header;
  - four radios (`OptionsRadioButton.png`, 26x26): Stop Time (16,162), Normal (146,162), 1/2 speed (16,190), 2x speed
    (146,190), relative to the 270x350 popup;
  - each radio is checked only when the field equals its exact value. **proved**
- The tank screen shows "TIME STOPPED" at exactly 9999 (0x41CFFC). Nothing else shows the speed. **proved**
- **Stock bug at a non-stock speed (must be handled):** at 2 or 1 no radio is checked. OK then writes the stale stack
  value at `[esp+0x10]` (0x42302A), which is the event code **8**. So changing only the difficulty at 10x would set
  speed 8. Cancel writes nothing. **proved**
- The popup has no room for another control: the speed rows end at y 216, Fullscreen starts at 230, OK is at 294.
- **Suggested button (owner question 2):**
  - **A. Tank screen, bottom right:** a Screensaver-style button just above the stock Screensaver button (710,548,
    80x51), at about (710,494). It is always at hand during play. Whether the space is free of the panel art, the
    isolation tank, the trash and the supply slots is **unknown** and needs a look at the panel picture.
  - **B. Main Menu:** a sixth step of the menu's diagonal, under Exit (266,353), at about (306,413), beside where Options
    lives. It only works from the menu.
  - The store's Upgrades screen (like Time Warp) works only while DS Store's Upgrades page is on, so it is not
    recommended.

### 4. Hook plan (companion DLL, loader tail)

**(a) Keeping the speed.** Wrap the tank update slot **0x443A74** (stock 0x422180). No FP DLL uses it.
- Keep `last_written`. If the field differs from it and holds a stock value, the game changed it (Options, the
  tutorial, new game, load): adopt that value and drop the 5x/10x choice.
- Otherwise write the wanted value (2 or 1).
- **Pause is the stock 9999.** That gives "TIME STOPPED" and the Stop radio for free, and the update already throws away
  paused time.
- On Resume, let one update run while still at 9999 (set the 300 s timer `impl+0x30` to 0), then write the speed.
  Otherwise up to 300 s of paused time would age at the new speed. **likely**
- At 10x, each 300 s update gives 5 age steps in one burst. Lowering the timer would smooth this out (**likely** safe,
  but it needs a live check on the main PC).

**(b) Save writes a stock speed.** Wrap slot 0x4424D4 and the direct call at 0x41A663.
- For a game slot (not 0 or 11) holding a non-stock value: write the stock speed (owner question 3), call the previous
  function, then put the live value back.
- DS Store hooks these sites with fixed expected bytes, so it must install first; Extra Tanks and Supply Slots chain.
  As a loader tail this DLL installs last. Check every on/off combination of those patches.

**(c) Load.** Wrap slot 0x4424D0.
- After a successful game-slot load, any value not in {5, 10, 15, 9999} becomes 10. That includes a stray 8 from the
  stock bug. 9999 stays, so paused stays paused.
- Reset the 5x/10x choice.

**(d) The stock Options popup.** Wrap OnCommand slot **0x443AC4** (stock 0x422F10). No FP DLL uses it.
- On OK at 1 or 2 with none of radios 8-11 checked: call the stock handler, then put the live speed back. This undoes
  the 8.
- If a radio is checked, adopt that stock speed.
- Leaving all four radios unchecked at 5x/10x is truthful.
- An optional "5x"/"10x" note on the tank screen could be drawn in overlay slot 0x443A70, chained after Tank Counts.

**(e) Opening the dialog.**
- For A: add the button when the tank screen opens (slot 0x443A78, stock 0x421F50), using the stock sequence
  0x401B10 / 0x4015E0 / 0x40A9E0, as DS Store's Upgrades button does. Handle its id in OnCommand slot 0x443A60 (stock
  0x41EDC0, which takes ids 1-5). Pick an id that doesn't clash with Extra Tanks' controls.
- For B: Main Menu OnCommand slot 0x4439A4 (stock 0x41CBB0; ids 1-8 through the jump table at 0x41CDA0).

## Plant Tycoon

### 1. Speed field, writers, readers, tick

`state+0x534` (the singleton `[0x49333C]`, returned by 0x41FCD0) is an int holding real **minutes per age unit**. The
age tick divides by it in floating point (`fidiv [ecx+0x534]` at 0x42E000). Unlike Fish, **Stop adds 9999 to the
current value**, and stopped means ≥ 9999. **proved**

| Stock choice | Field | Age units an hour | vs Normal |
|---|---|---|---|
| Stop Time | old value + 9999 | 0 | |
| Slow | 15 | 4 | 0.67x |
| Normal | 10 | 6 | 1x |
| Fast | 2 | 30 | **5x (already stock)** |
| (possible new 2x) | 5 | 12 | 2x |
| **new 10x** | **1** | 60 | 10x |

A field of 0 is not "stopped": it would divide by zero, giving an infinite age. So 1 (10x) is the fastest possible, and
"10x Fast" cannot be stored. **proved**

Every writer (a scan for +0x534 and 0x270F): **proved**
- 0x41D235, in the option defaults 0x41D200: writes 10. Called by the state constructor and for a new game with no save.
- The Options dialog click handler 0x42BF70 (slot 0x4693EC):
  - Stop at 0x42C269 (+9999, only when not already stopped);
  - Slow 0x42C2A4 (15), Normal 0x42C2E0 (10), Fast 0x42C319 (2);
  - each first runs the plant update 0x41D810 **at the old speed**, when `[state+0x30]` is not 0.
- **The Space key** in the greenhouse (0x4232F0, slot 0x469228):
  - paused: field − 9999, and a result of 0 becomes 10 ("Unpaused");
  - running: +9999 ("Time Paused").

  This is a stock pause hotkey. It works unchanged at field 1.
- Before New Game (0x416146, 0x41AFF1): a stopped speed becomes 10. A running speed is kept, so an in-memory 10x
  would carry into a new game.
- The intro "Would you like some help?" Yes (0x421FF6) writes 2 (Fast). That this is the Yes button is **likely**.
- Load: a memcpy of the save, the speed included.

Readers:
- The age tick 0x42DF80 (each pot's vtable +4): it throws away banked time while stopped. Its leftover cap compares
  exactly with 2, 10 and 15, but the leftover is only 0-1 s, so this does no harm at 1 or 5.
- The plant hover text (0x423764): "Time Paused", or a time-to-bloom of `(210 − age×10) × speed / 10`, which is exact
  at 1 and 5.
- Bug arrivals (0x417BF0) and a "Time Paused" notice (0x41B0CB).

All **proved**.

The tick: the greenhouse tick slot 0x469240 (0x428810) runs the update 0x41D810 every 60 s, and immediately on
entering the greenhouse. 0x41D810 updates all 15 pots. Extra Greenhouses wraps it, so the extra greenhouses use the
same field. **proved**

### 2. Save, load and catch-up

- **Save** 0x41D120 (state vtable slot **0x467D6C**): slots 1-5 write 0x53FB0 bytes from `state+8`, so the speed
  (with +9999 when stopped) is at **file offset 0x52C**. Every save goes through the vtable; there are no direct calls.
  **proved**
- **Load** 0x41EE00 (slot **0x467D68**): a memcpy, then the price repair and the pot rebuild. There is no speed check
  and no update. **proved**
- **Catch-up:** each pot keeps its last-update stamp. The first update after loading (on entering the greenhouse) plays
  all of now − stamp at the field's value, which is the saved speed. **There is no cap.** This matches TIME_AWAY in
  `src/game_mechanics_plant.py` and the README's Time Warp. So a save holding 1 would replay a week away at 10x.
  **proved**

### 3. The stock UI, and where the button goes

- The speed is set only in **Main Menu → Options** (0x42AF10; it is not reachable from the greenhouse):
  - 640x508 on `GreenDlgTileGrid.png`;
  - "Game Speed" at (130,415);
  - radios of 32x32 (`radioblank.png` / `radioselected.png`) at y 415, x 280 / 396 / 512 / 628 for Stop / Slow /
    Normal / Fast.
- The Options draw (0x42B710, slot 0x469418) tests exactly ≥ 9999, == 15, == 10 and == 2. **At any other value it
  draws no speed radios at all**: the radios vanish. **proved**
- In the greenhouse the only time controls are Space and the "Time Paused" line in the plant info. The game's tip says
  "The speed of time can be changed from Options."
- **Suggested button (owner question 2):**
  - **A. Greenhouse top strip:** a text-only button styled like the stock "Replay Tutorial Instruction" button (white
    text, no picture). It is always at hand during play.
  - **B. Options:** a "Time Controls..." text button right of Fast (about x 665-715, y 415-445) or between the labels and
    Done. Both are tight, and it is only reachable from the menu.
  - The store's Upgrades shelf is full (Time Warp, Add Money, Extra Nursery).
  - None of the positions has been checked on screen.

### 4. Hook plan (companion DLL, loader tail, chaining slots as Prune Zoom's `known_slot` does)

**(a) Keeping the speed.** Chain the greenhouse tick slot **0x469240** (Extra Greenhouses already chains it).
- If the field is the applied value + 9999, the game paused it (Space or Options): show Paused.
- If it is a different stock value, the player used Options: adopt it.
- Otherwise write the wanted value back.
- When the dialog changes the speed, do it the way Options does:
  - first, if `[state+0x30]` is not 0, `call 0x41D810` to settle time at the old speed;
  - then write 2, 10, 15 or 1;
  - Pause adds 9999; Resume subtracts 9999, and a result of 0 becomes 10.

**(b) Save.** Chain slot **0x467D6C** (Prune Zoom already chains it). Avoid the byte sites 0x41D120 (New Flowers),
0x41D156 (Extra Greenhouses) and 0x41D160 (Unicode).
- For slot 1-5 with a base speed not in 2/10/15: optionally settle with 0x41D810 first, write the stock speed (+9999 if
  stopped), call the next handler, then restore the live value.

**(c) Load.** Chain slot **0x467D68** (no FP DLL uses it).
- After a successful load of slot 1-5, a base speed not in 2/10/15 (0 included) becomes 10, keeping +9999 if stopped.
- Reset the wanted speed to the field.

**(d) The stock Options UI.** Chain the Options draw slot **0x469418**.
- After it runs, if the field is 1 or 5 (not stopped), draw the four `radioblank` images through 0x409080, as the stock
  code does, so the row is shown with nothing selected instead of vanishing.
- Clicks need nothing: Slow/Normal/Fast write absolute values, and Stop adds 9999.

**(e) Opening the dialog.**
- For A: the greenhouse draw slot 0x46923C (Greenhouse Counts chains it) plus the mouse slot 0x469224 (Greenhouse
  Counts, Extra Greenhouses, Chemical Slots and Prune Zoom chain it).
- For B: the Options draw and click slots above.
- The dialog itself is built like `time_warp_popup.h`.

## Shared concerns

- **Time Warp** (DS Store for Fish, Plant Upgrades for Plant) plays its hours through the live speed. At 10x, a 10-hour
  warp would give 600 steps instead of 60 (72 h = 4320 units). Recommendation: Time Warp uses the stock speed. Either
  the Time Warp DLL asks Time Controls through an export, or Time Controls wraps the warp. It should also say "Resume"
  (not only "turn time back on in Options") when refused while paused. (Owner question 4.)
- **Difficulty Sliders' Growth Speed** multiplies on top of the chosen speed. This is expected. Fish's
  `speed×600/tenths` is at least 6, so it is safe.
- **New game:** reset the choice to the field after a new game. Fish's tutorial forces 2x each time the tank screen
  opens while the tutorial runs. Plant's intro Yes forces Fast. The adopt rule handles both, at the cost of dropping
  5x/10x during the tutorial.
- **Plant's player-name scan** 0x41FB10 loads all five slots. If it runs mid-session it would quietly bring back a saved
  stock speed. **unknown**; check live on the main PC.
- **The quit save (Fish)** loses up to 5 minutes: the time since the last 300 s update is replayed at the stock speed
  after reload. Settling the update inside Save would avoid that, but could pop up births or deaths mid-save. Recommend
  accepting it.
- **Real-time systems** (customers, sales, bugs, restock, autosave) don't speed up at 5x/10x, the same as stock Fast/2x.
  Research (Fish) does speed up.

## Files the implementation would touch (later, not now)

- New DLLs under `native/` (one per game, or one shared source with per-game sites):
  - the loader-tail entries;
  - the patch entry in the manifests and `fish_patcher.py` / `plant_patcher.py`;
  - the patch list in `tycoon_fix_patcher_gui.py` (on by default and in Owner's Defaults);
  - README;
  - emulator tests in the style of `tests/test_every_patch.py`.
- Laptop 1 is editing several of those files for the save folder right now, so the implementation waits for that work.
  Shipped DLLs are built on the main PC.

## Questions for the owner (laptop 1 asks them once)

1. **Plant's choices.** Plant's stock Fast is already 5x Normal. Should Plant offer Slow, Normal, Fast (5x) and a new
   10x? Or also a 2x between Normal and Fast? Fish would offer 1/2, Normal, 2x, plus new 5x and 10x.
2. **Where the button goes.** Fish: (A) on the tank screen above the Screensaver button, or (B) on the Main Menu under
   Exit. Plant: (A) a text button in the greenhouse's top strip, or (B) beside the speed row in Options. A is always at
   hand during play; B sits next to the game's own speed setting, but only from the menu.
3. **What a save holds at 5x/10x:** Normal always, or the last stock speed the player chose (for example 2x or Fast)?
   VF uses Normal.
4. **Time Warp at 5x/10x:** play the warped hours at the stock speed (recommended), or at the live 5x/10x speed (up to
   10 times as many steps)?
