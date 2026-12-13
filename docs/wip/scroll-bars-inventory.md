# Scroll bars: every FP window the rule covers (inventory)

Status: inventory only, 2026-12-12, FP laptop 2. Read only; no code changed.

> **Final scope (2026-12-12, the owner, via VV): "nah, just mainly windows dialogues, long in-game popups get
> scroll bars."**
> - Windows (Win32) dialogs (Time Warp's hours dialog, Time Controls) and every patcher Tk window always show both
>   scroll bars, grayed when nothing overflows, and are resizable with a minimum size.
> - Game-drawn boxes get a scroll bar only when they are long. **Prune Zoom gets none** (§a2 P1 is withdrawn).
> - Not covered: plain message boxes, tooltips, the game's stock popups, full-screen pages and developer scripts.
>
> The rest of this file is the first, wider inventory, kept for the record. The Tk conversion is on
> laptop2/scroll-bars-tk; the main PC does the Win32 dialogs.

**The rule** (the owner, via VV): every in-game Windows dialog, every event popup and every patcher or tool window
shows **both** scroll bars, always visible (disabled when nothing overflows), and its content scrolls both ways.
Small Yes/No/OK MessageBoxes are excluded. VV is building the approach; this list is what it will be applied to.

**Searched:**
- `origin/main` 930d8ce: all of `native/` (`.c`, `.h`), `src/` (with `src/picture_kit/`) and `scripts/`;
- `origin/feat/time-controls` bafedec and `origin/feat/save-folder` e623a51: the files they add or change.

**Search terms:**
- Win32: `CreateWindow*`, `DialogBox*`, `CreateDialog*`, `PropertySheet`, `RegisterClass*`,
  `GetOpenFileName`, `SHBrowseForFolder`, `TaskDialog`, `MessageBox*` (also through `GetProcAddress`);
- Tk: `Tk()`, `Toplevel(`, `simpledialog`, `filedialog`, `colorchooser`, `messagebox`.

**"Scrolls now"** means the window's whole content scrolls. A scrolled list or text inside a window that doesn't
scroll is noted separately, as "inner".

## (a) In-game Windows dialogs (native/)

FP has only two in-game Windows dialogs. Neither is a property sheet, and nothing in `native/` uses `CreateWindow`
for a real window: the only `CreateWindowExW` calls are in the test harnesses (§d).

| # | where | how it's built | scrolls now | what both bars would take |
|---|---|---|---|---|
| 1 | `native/common/time_warp_popup.h` `tw_ask_hours()`. Used by `ftfp_ds_store.c` (Fish, Time Warp item) and `ftfp_plant_upgrades.c` (Plant, Time Warp item). On main and both branches. | `DialogBoxIndirectParamW` from a template built in memory (`tw_template`, no resources): 210x86 dialog units, `DS_MODALFRAME \| DS_CENTER \| WS_POPUP \| WS_CAPTION \| WS_SYSMENU`, Segoe UI 9. Five controls: two static lines, a digits-only edit, OK, Cancel. Dialog procedure `tw_proc`. | No | Add `WS_VSCROLL \| WS_HSCROLL` to the template's style. In `tw_proc`, on `WM_INITDIALOG` and `WM_SIZE`, set the ranges with `SetScrollInfo(..., SIF_ALL \| SIF_DISABLENOSCROLL)`: the bars stay visible and are disabled when the content fits. Handle `WM_VSCROLL` / `WM_HSCROLL` (and the mouse wheel) with `ScrollWindowEx(..., SW_SCROLLCHILDREN)`. The bars take client area, so the template grows by one bar's width and height (about 10 dialog units) or the controls move in. Making the dialog resizable (`WS_THICKFRAME`) is the only way it can ever overflow: at a fixed size it never does. Shared header, so one change covers both games. |
| 2 | `native/common/time_controls_dialog.h` `tc_show()`, **origin/feat/time-controls only**. Used by `ftfp_fish_time_controls.c` and `ftfp_plant_time_controls.c` (the "Time Controls..." button in Options). | The same pattern as #1: `DialogBoxIndirectParamW` from an in-memory template, `TC_WIDTH` wide and as tall as its speed count. Controls: a status line, Pause, Resume, "Speed:", one radio per speed (up to `TC_MAX_SPEEDS` 6), Close. | No | The same as #1. #1 and #2 are copies of one template builder, so a shared scrolling dialog procedure helper in `native/common/` would serve both. |

**Event popups.** FP has no event or story system like VV's. The game draws its own popups (Fish's hint panel
0x417E90, Plant's Set Price of Plant popup 0x42FFE0, the Options popups) with its own engine, not as Windows windows.
FP changes some of them:
- DS Store's tooltips are drawn in the hint panel's style (`ftfp_ds_store.c` ~1487);
- Store Upgrades adds a "Treated: $M" line to the Set Price popup's overlay (`ftfp_plant_upgrades.c`
  `price_popup_overlay`);
- on feat/time-controls, Time Controls grows Fish's Options popup by 52 px.

Bars on these would mean drawing scroll bars in the game's own engine and hooking its input. **A ruling is needed on
whether "event popup" covers game-drawn popups in FP.** My reading is that it doesn't, since FP has no event popups.

## (a2) Popups FP's DLLs draw in the game (added after VV's ruling)

VV's answers (2026-12-12):
- the game's own stock popups are excluded;
- every window or popup **we** make gets both bars, including a popup a patcher DLL draws in the game;
- tooltips are excluded.

All sizes are in the game's 800x600 pixels, read from the DLL sources on main (930d8ce).

**Covered: FP-drawn popups.**

| # | where | what, and its size | how it's drawn | scrolls now | what both bars would take |
|---|---|---|---|---|---|
| P1 (**withdrawn by the final scope: no bars**) | `native/ftfp_prune_zoom/ftfp_prune_zoom.c` (Plant: the pruning zoom, "Zoom in when pruning") | A modal box, **279 x 432** (`BOX_W`, `BOX_H`: three pots wide, three rows tall). It is centred on the clicked pot's cell and kept inside x 240-800, y 0-506 (`AREA_*`), so it sits in the greenhouse. Inside, the pot and plant are drawn again at **200 %** (`ZOOM_PERCENT`). Three 20 x 20 buttons sit in the top-right corner (inset 5, gap 4): Undo, Redo, X. The hover labels under the buttons are tooltips. | Drawn each frame from the greenhouse overlay with the game's own code: the half-transparent grey box (the game's FillRect 0x407B80, alpha 0.5); the pot, soil, tag and plant through the game's drawing at 2x; all clipped to the box (graphics clip +0x60..+0x6C). Every press and release is taken while it is open (modal). | No. A zoomed plant taller or wider than the box is just clipped. | The biggest of these jobs, because there are no Windows controls in it. The bars are drawn with the game's routines (rect fill and art) inside the box's right and bottom edges, about 12 px each, which shrinks the view to about 267 x 420. A scroll offset is added to the 2x drawing's origin and to the click-to-part mapping. The click hook handles the bars: arrows, track and thumb drag. The bars are drawn greyed when the 2x plant fits. The buttons stay fixed in the corner. All of it lives in this one DLL. |

**Excluded as tooltips (VV's ruling), listed so they're known:**
- DS Store's supply-slot tooltips (`ftfp_ds_store.c` ~1484-1500):
  - drawn in the game's hint-panel style (rope edge, 0x423280), as wide as the text, at least 44 x 54;
  - shown under the top bar while the mouse is over a slot.
- Chem Slots' tray tooltips (`ftfp_chem_slots.c` ~69-175): the game's own tooltip control (0x409870), one per slot.
- Prune Zoom's button labels ("Undo", "Redo", "Close" under each button).

**Excluded as the game's own stock boxes (FP only supplies the text).** These are the game's small Yes/No and OK
boxes, the in-game counterpart of a message box:
- Fish: the game's question/message box 0x4221A0 / 0x401D00 / 0x422440, used by:
  - DS Store (`DIALOG_INIT`, its confirmations);
  - Ornaments (Buy and Delete confirmations, `api.confirm`);
  - Fish Prices (Yes/No, then "N prices set.").
- Plant: the game's box 0x42AB50 family (`run_modal`, `dialog_done` 0x42AAA0), used by:
  - Plant Prices (Yes/No and "N prices set.");
  - Sort Seeds (its question);
  - Extra Greenhouses ("Your seed box is already full!", OK).

**Pages, not popups: they replace or extend a stock 800x600 screen, nothing pops over it.** Suggest they're not
covered; confirm with VV:
- DS Store's Upgrades page: a second page of the Supplies store, from the "SuppliesUpgradesButton.png" button.
- Store Upgrades and Items' Upgrades view (Plant): the store with only the new items, from the "Upgrades" link.
- Chem Slots' page 2 of the Tools box (gold arrows).
- Extra Tanks' and Extra Supply Slots' extra pages.
- Extra Greenhouses' arrows.

**On origin/feat/time-controls:** Time Controls changes stock popups rather than making new ones.
- Fish's Options popup grows from 270 x 350 to **270 x 402** for its "Time Controls..." button row.
- Plant's Options gets a 163 x 39 button beside Done.
- The button opens Windows dialog #2 above, which is covered. The two Options popups stay the game's own (excluded)
  unless VV counts a stock popup that FP enlarged as "ours". **One question for VV.**

## (b) Tk windows (src/)

| # | where | how it's built | scrolls now | what both bars would take |
|---|---|---|---|---|
| 1 | `src/tycoon_fix_patcher_gui.py` `App` (`tk.Tk`), `_build_ui` 444. Holds the tabs (One Game, Both Games, Picture/Upscaling, Tools) and the detect box. | A `tk.Canvas` with a `create_window` frame ("the page is taller than most screens"). | **Vertical only**: a vertical `ttk.Scrollbar`, `bind_all("<MouseWheel>")` → `_scroll_content`. No horizontal bar; the frame's width follows the canvas (`_viewport_resized`). | Add a horizontal `ttk.Scrollbar` (`xscrollcommand`), and stop forcing the frame to the canvas width. Keep both bars packed even when everything fits, and disable them then (a `ttk.Scrollbar` can't be greyed by its own `set()`: the helper sets `state(["disabled"])` when the view is `(0.0, 1.0)`). Shift+wheel scrolls horizontally. |
| 2 | `tycoon_fix_patcher_gui.py` `App._show_patch_help` 662 | Toplevel, `resizable(False, False)`, wrapped labels (wraplength 480). | No | Body into the shared scrolled frame; allow resizing (a fixed-size window never overflows). |
| 3 | `tycoon_fix_patcher_gui.py` `App._open_patch_selection_settings` 733 (Patch Selection) | Toplevel, one `Checkbutton` per patch (`patches_by_name()`, dozens), then buttons. | **No**, and it's the one most likely to run off the screen today. | Shared scrolled frame around the checkbutton list; keep the buttons outside it, always visible. |
| 4 | `tycoon_fix_patcher_gui.py` `App._show_success` 1455 ("complete") | Toplevel 840x420, minsize 700x340, one LabelFrame of path links per game. | No | Shared scrolled frame (the long paths overflow sideways). |
| 5 | `tycoon_fix_patcher_gui.py` `App.open_patch_settings` 1572 (a patch's Settings: sliders, Sharp Picture's fit) | Toplevel, `resizable(False, False)`, a frame filled by `_slider_settings` / `_sharp_picture_settings`. | No | Shared scrolled frame; allow resizing. |
| 6 | `src/tools_tab.py` `ToolsTab.show_help` 227 | Toplevel, `resizable(False, False)`, labels. | No | As #2. |
| 7 | `tools_tab.py` `ToolsTab._dialog` 241. One builder for Back Up Saves (266, 315), Restore Saves (343), Rename Players (526) and Copy Player Slot (669). | Toplevel + padded frame, returned to each caller. | No | Put the scrolled frame inside `_dialog` itself: one change covers all five dialogs. |
| 8 | `tools_tab.py` `ToolsTab.ask_preview` 824 (the save tools' preview before writing) | Toplevel with `grab_set`, a `tk.Text` with **both** bars. | Inner only (the Text, both ways). The window around it doesn't scroll. | Shared scrolled frame for the window. The inner Text keeps its own bars, which already meet the rule. |
| 9 | `src/game_mechanics_window.py` `open_window` 30 (Game Mechanics) | Toplevel, geometry and minsize, a `ttk.Notebook` with one tab per game; each tab is a `tk.Text` (`_build_tab`, wrap="word"). | Inner, vertical only (each tab's Text has a vertical bar, `_build_tab`; it wraps words, so it never overflows sideways). | Per tab: give the Text both bars and `wrap="none"`, or keep word wrap with a disabled horizontal bar. Plus the window frame. |
| 10 | `src/breeding_guide.py` `show_help` 981 | Toplevel, `resizable(False, False)`, a `tk.Text` with a vertical bar. | Inner, vertical only | A horizontal bar on the Text (or the shared frame); allow resizing. |
| 11 | `breeding_guide.py` `BreedingGuide.__init__` 1034 (Breeding Guide, about 1000 lines) | Toplevel, geometry and minsize. A Notebook of Treeviews, Listboxes, Texts and Canvases. Both bars: the table Treeview (1298-1299) and the grid Canvas (1525-1526). Vertical only: the Texts and Canvas at 995, 1322 and 1363, the progress box (1512) and the have-list (1846). | Inner only, mixed | Window: the shared scrolled frame. Inner: give every Treeview, Listbox, Text and Canvas both bars. This is the largest piece of work; list each inner widget when it's done. |
| 12 | `breeding_guide.py` `BreedingGuide._collect_show_tip` 1662 | A hover tooltip: a Toplevel with `wm_overrideredirect(True)` and one label. | n/a | **Suggest excluding it**: a tooltip, not a window. |
| 13 | `src/picture_studio.py` `show_help` 104 | Toplevel, `resizable(False, False)`, a `tk.Text` with a vertical bar. | Inner, vertical only | As #10. |
| 14 | `picture_studio.py` `PictureStudio.__init__` 269 (Picture Studio) | Toplevel, geometry and minsize; a Notebook, a Treeview (vertical bar), a preview Canvas. | Inner, vertical only | Shared frame for the window; a horizontal bar on the Treeview; both bars on the preview Canvas (a zoomed picture is larger than the view). |
| 15 | `src/text_maker_window.py` `TextMakerWindow.__init__` 77 (Game Text) | Toplevel, geometry and minsize; a Canvas, a Text and a Treeview, with both bars on some. | Inner, mixed | Shared frame for the window; both bars on each inner widget that lacks one. |
| 16 | `text_maker_window.py` `TextMakerWindow._open_blocks` 333 ("Unicode 18.0 blocks") | Toplevel: a block Combobox, a grid of character buttons paged with Previous/Next. | No (it pages instead) | Shared scrolled frame. |
| 17 | `src/translations_window.py` `TranslationsWindow.__init__` 180 (Translations) | Toplevel, geometry and minsize, a Listbox. | Inner: the Listbox has **no** bar | Both bars on the Listbox, plus the shared frame. |
| 18 | `translations_window.py` `TranslationsWindow.show_guide` 599 | Toplevel, labels. | No | As #2. |
| 19 | `translations_window.py` `CreditDialog.__init__` 627 ("Credit name") | Toplevel, `grab_set`: one entry and buttons. | No | Shared scrolled frame (small; the bars will mostly be disabled). |
| 20 | `translations_window.py` `DownloadDialog.__init__` 678 ("Download from GitHub") | Toplevel with geometry, a Treeview. | Inner: the Treeview has no bar | Both bars on the Treeview, plus the shared frame. |
| 21 | `translations_window.py` `TranslationEditor.__init__` 804 (Translation editor) | Toplevel, geometry and minsize, a Treeview (vertical bar, 839) and a Text. | Inner, vertical only | A horizontal bar on the Treeview and both bars on the Text, plus the shared frame. |
| 22 | `src/unicode_font_window.py` `UnicodeFontWindow.__init__` 129 (Unicode font) | Toplevel 1000x720, a Listbox and a preview Canvas. | No bars at all | Both bars on the Listbox and the Canvas, plus the shared frame. |
| 23 | `src/save_folder_window.py` `open_save_folder` 147, **origin/feat/save-folder** (also on feat/time-controls). The Tools tab's Save Folder window. | Toplevel, a padded frame: an explanation label, a path Entry with Browse, a wrapped status label, buttons. | No | Shared scrolled frame. |
| 24 | `scripts/capture_breeding_guide.py` `main` 109 | A `tk.Tk` that opens the Breeding Guide for screenshots (a developer script, not shipped). | n/a | **Suggest excluding it** (not a patcher or tool window the player sees). It drives #11, which gets the bars. |

On feat/save-folder the windows in `tools_tab.py` and `tycoon_fix_patcher_gui.py` are the same ones (their line
numbers move by 4-12). The `src/picture_kit/` files make no window of their own: they fill frames that #1 and #14
give them.

**One shared Tk helper covers most of (b).** Every window above packs one padded `ttk.Frame` into its Toplevel. A
helper `scrolled_body(window) -> frame` would put that frame inside a canvas, with a vertical and a horizontal
`ttk.Scrollbar` on a grid. Both bars always shown, disabled at `(0.0, 1.0)`, wheel and Shift+wheel bound to the
window under the mouse, not `bind_all` (which #1 uses). That covers 2-10, 13, 16 and 18-23 by changing one line
each. #1, #11, #14, #15, #17 and #20-22 also need their inner lists, texts and canvases given both bars. VV's
approach will decide the helper's exact shape.

## (c) Excluded: small message boxes and the system's own dialogs (checked)

Windows `MessageBoxW`:
- `native/common/time_warp_popup.h`:
  - 62: "Please type a whole number of hours from 1 to 72.", OK, from the hours dialog;
  - 132 `tw_confirm_as`, Yes/No;
  - 138 `tw_tell_as`, OK (it also shows `tw_done`'s result).
- `native/vvfp_save_folder/vvfp_save_folder.c` 197/203 (feat/save-folder, feat/time-controls): `MessageBoxW` through
  `GetProcAddress`, OK with a warning, when the chosen save folder can't be used.

Tk `messagebox` (all small OK, Yes/No or OK/Cancel boxes):

| file | calls |
|---|---|
| `tycoon_fix_patcher_gui.py` | showerror 7, showinfo 3, showwarning 4, askyesno 1 |
| `tools_tab.py` | showerror 11, showinfo 11, askyesno 7 |
| `translations_window.py` | showinfo 13, showerror 5, askyesno 5 |
| `breeding_guide.py` | showwarning 2, showerror 1, showinfo 1 |
| `picture_studio.py` | showinfo 1, showwarning 1 |
| `text_maker_window.py` | showerror 3 |
| `unicode_font_window.py` | showerror 2 |
| `save_folder_window.py` (feat/save-folder) | showerror 5, showinfo 2, askokcancel 1, askyesnocancel 1 |

Other small Tk dialogs, the same kind as a message box:
- `translations_window.py` 351 and 355 use `simpledialog.askstring` (a language's name and code). One entry each.
  **Suggest excluding them like message boxes**; confirm with VV.

Windows' own file and color pickers (`filedialog.askdirectory`, `askopenfilename(s)`, `asksaveasfilename`,
`colorchooser.askcolor`) are system dialogs FP doesn't build, so it can't add bars to them:
- `tycoon_fix_patcher_gui.py` 1186, 1213, 1228, 1243, 1252, 1283;
- `tools_tab.py` 439;
- `breeding_guide.py` 1748, 2022;
- `picture_studio.py` 763, 871, 896, 958;
- `text_maker_window.py` 277, 292, 300, 476;
- `translations_window.py` 335, 407, 464, 468;
- `unicode_font_window.py` 186;
- `save_folder_window.py` (the folder picker).

## (d) Not player windows (checked)

`native/common/big_window_harness.c` 51, `sharp_picture_harness.c` 84 and `upscaled_art_harness.c` 406 make
`CreateWindowExW` "STATIC" windows for the emulator tests only. They're never shipped and never shown to a player.

## Questions for VV / the main PC

Answered by VV on 2026-12-12 (see §a2 and the main PC's message): 1 excluded (the game's own popups), 2 tooltips and
the developer script excluded, but the askstring boxes become a Toplevel of our own with both bars, 3 yes, resizable.
Still open: are the in-game pages (§a2) covered, and is Fish's enlarged Options popup?


1. Does "event popup" cover the game's own popups in FP (§a)? FP has no event system.
2. Are tooltips (#12), the Tk `simpledialog.askstring` boxes and the developer script (#24) excluded?
3. Fixed-size windows (`resizable(False, False)`: #2, #5, #6, #10, #13; and the two Win32 dialogs) never overflow.
   Should they become resizable, so the bars can ever be enabled?
