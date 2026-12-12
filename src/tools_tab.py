"""The Tools tab and its windows, laid out and working like the Virtual
Villagers Fun Patcher's (src/vv_fun_patcher_gui.py there: _build_tools_tab,
Back Up Saves, Restore Saves, Rename Tribe), for one consistent tool across
the owner's patchers:

* "The game chosen on the One Game tab": Back Up Saves, Restore Saves...,
  Rename Players..., Copy Player Slot..., Game Mechanics..., Breeding
  Guide... and Picture Studio..., each a link with a "?" guide.
* "Each game": the same seven for Fish Tycoon and Plant Tycoon, one row per
  game, then Back Up Saves (Both)..., Rename Players..., Copy Player
  Slot..., Game Mechanics..., Breeding Guide... and Picture Studio...
  buttons.
* Back Up Saves lists the game's modded save folders (ticked: the patcher's
  own) and backs the ticked ones up, pausing a running game; Restore Saves
  lists every backup of the game, newest first, to restore whole or one slot,
  or delete; Rename Players picks the game, save folder and player; Copy
  Player Slot copies a player to an empty slot under a new name.

The work itself is in save_backup.py and save_tools.py.
"""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import zipfile

import breeding_guide
import picture_studio
import save_backup
import save_tools
import text_maker_window
import unicode_font_window
import translations_window
import save_folder
import save_folder_window

GAMES = {"fish": "Fish Tycoon", "plant": "Plant Tycoon"}
LIMIT = save_tools.NAME_BOX_BYTES          # every name box's limit, bytes as stored
LINK ={"foreground": "#0057c2", "cursor": "hand2", "font": ("Segoe UI", 9, "underline")}

# The "?" guides, one per tool (VV: data/how_to_use.json).
HELP = {
    "back_up_saves": (
        "Back Up Saves",
        [
            "Copies a modded copy's save folder into a new dated folder inside it: "
            "<save folder>\\Backups\\Backup <date and time>.",
            "Everything is copied: the game's saves and the patcher's own files for each player. "
            "Every copy is read back and checked against the original (size and SHA-256), and keeps "
            "the original's times. A copy that fails is kept as \"INCOMPLETE\" and never offered.",
            "If the game is running, it is paused for the copy (a moment) and then resumes by itself. "
            "Both games save when you quit and autosave while running, so a backup of a running game "
            "holds its last save or autosave; quit the game first to back up the very latest.",
            "The window lists the game's modded save folders; the patcher's own (\"- Modded\" and "
            "\"- Modded Upgrades\") are ticked.",
        ],
    ),
    "restore_saves": (
        "Restore Saves",
        [
            "Lists every backup of the game, newest first, with the players each one holds.",
            "Restore puts back the whole save folder, or one player only (that player's save files, "
            "the patcher's files for that player, and the player's name in the player list). It tells "
            "you exactly which files it will replace, add and remove before it starts.",
            "The game must be closed. Your saves as they are now are backed up first, as "
            "\"Backup <date> (before restore)\", so a restore can always be undone.",
            "Delete Backup removes one backup for good. Import Older .zip Backup adds a zip backup made "
            "by v1.0.17 to the list.",
        ],
    ),
    "rename_players": (
        "Rename Players",
        [
            "Changes a player's name in the game's player list and inside that player's own save files.",
            "Only players with a saved game can be renamed, and \"NEW PLAYER\" is not a name (the game "
            "uses it for empty slots). Up to 31 plain characters, as in the game; where the copy of the "
            f"game has Render Unicode with In-Game Fonts or Use Unicode Font, up to {LIMIT:,} bytes as the "
            "game stores them (the same limit as every name box in that copy, and in the other Fun "
            f"Patchers: up to {LIMIT:,} plain letters, fewer when letters need more bytes) in the "
            "characters it takes. The counter shows the bytes and the characters. A name that fits "
            "the game's own 31-byte field is kept there as it is; a longer one is kept there as its "
            "short form (its start and \"...\", or \"2...\", \"3...\" when two would start alike), "
            "so a copy of the game without it still loads the save, and the whole name is kept beside "
            "the save, in <Game> Fix Patcher Data\\Names <slot>.dat.",
            "The game must be closed: it saves when you quit, which would put the old name back. The "
            "save folder is backed up first, as \"Backup <date> (before rename)\".",
        ],
    ),
    "copy_player": (
        "Copy Player Slot",
        [
            "Copies a player's saved game into an empty player slot of the same save folder, under a new "
            "name: the game's save files for that slot and the patcher's own files for it (extra tanks or "
            "greenhouses, supply slots, DS fish, tank animals, seed boxes, new flowers and the rest), so "
            "the copy has everything the original has. The original is not changed.",
            "The game's player slots are its save files <Game>1.ldw to <Game>5.ldw: a slot with no such "
            "file is empty, whatever the player list still says. A slot in use can be copied over too: "
            "it asks first (No is the default) and the player there is replaced. The replaced player's "
            "files, or anything an earlier player left on an empty slot, are not deleted but moved into "
            "Backups\\Replaced by copy <date> - Player <n> - <name>, so nothing of them mixes in. The new "
            "name follows the "
            f"game's rules: up to 31 plain characters ({LIMIT:,} bytes where the copy has Render Unicode "
            "with In-Game Fonts or Use Unicode Font, the Names file copied with the new name's record), "
            "not \"NEW PLAYER\".",
            "The game must be closed. The save folder is backed up first, as \"Backup <date> (before "
            "copy)\", so Restore Saves can undo it.",
            "Move (the \"Do:\" choice) takes the player itself, keeping its name, to another slot with every "
            "file tied to its slot (its saves, the patcher's own files for it and its Names file) and leaves "
            "its slot empty. It lists every file first (No is the default), backs the folder up first (\"before "
            "move\"), keeps the files of a player in the slot it moves to in Backups\\Replaced by move <date> "
            "(never deleted) and puts everything back if anything fails.",
            "Delete sends every file of a slot to the Recycle Bin: its saves, the patcher's own files for it "
            "and its files inside every backup. Pictures stay and no new backup is made. It lists the files "
            "and asks twice (No is the default), and anything can be put back from the Recycle Bin.",
        ],
    ),
    "game_mechanics": (
        "Game Mechanics",
        [
            "A read-only page with a tab for each game: time and time away, health, food, sickness, "
            "breeding, eggs and seeds, the store items, research, selling, magic fish and plants, and an "
            "index of every random roll and timer.",
            "Every line is labelled: VERIFIED-E means the game's code was run and counted exactly, "
            "VERIFIED-C means it was read in the game's code, and UNCONFIRMED marks estimates. Where one "
            "of this patcher's settings changes a fact, a \"With the patcher\" line says how.",
            "It never opens or changes a save or game file.",
        ],
    ),
    "breeding_guide": breeding_guide.HELP,
    "picture_studio": picture_studio.HELP,
    "text_maker": text_maker_window.HELP,
    "unicode_font": unicode_font_window.HELP,
    "translations": translations_window.HELP,
    "save_folder": ("Save Folder", [
        "Where a patched copy of the game saves. The folder you choose stands in for Documents: the game makes "
        "its LDW save folder inside it. Each patched copy has its own choice; nothing chosen means Documents.",
        "Switching (with the game closed) copies everything in the save folder in use to the new one and checks "
        "every file; the originals stay where they are. If the new folder already has files with the same names, "
        "you are asked once, and those files are backed up first to LDW\\Save Folder Backups.",
        "Needs a copy patched with the Custom save folder setting (on by default).",
    ]),
}


class ToolsTab:
    def __init__(self, app, tab: ttk.Frame) -> None:
        self.app = app
        self.help_windows: dict[str, tk.Toplevel] = {}
        self.chosen_text = tk.StringVar(master=tab)
        self._build(tab)
        app.game_choice.trace_add("write", lambda *_a: self._show_chosen())
        self._show_chosen()

    # ------------------------------------------------------------------ layout

    def _link(self, parent, text: str, command) -> tk.Label:
        label = tk.Label(parent, text=text, **LINK)
        label.bind("<Button-1>", lambda _e: command())
        return label

    def _help(self, parent, key: str) -> ttk.Button:
        return ttk.Button(parent, text="?", width=2, command=lambda: self.show_help(key))

    def _build(self, tab: ttk.Frame) -> None:
        box = ttk.LabelFrame(tab, text="The game chosen on the One Game tab", padding=10)
        box.pack(fill="x")
        ttk.Label(box, textvariable=self.chosen_text, foreground="#245a9a").pack(anchor="w")
        links = ttk.Frame(box)
        links.pack(anchor="w", pady=(6, 0))
        for index, (text, key, command) in enumerate((
            ("Back Up Saves", "back_up_saves", lambda: self.back_up([self.app.game_choice.get()])),
            ("Restore Saves...", "restore_saves", lambda: self.restore(self.app.game_choice.get())),
            ("Rename Players...", "rename_players", lambda: self.rename(self.app.game_choice.get())),
            ("Copy Player Slot...", "copy_player", lambda: self.copy_player(self.app.game_choice.get())),
            ("Game Mechanics...", "game_mechanics", lambda: self.mechanics(self.app.game_choice.get())),
            ("Breeding Guide...", "breeding_guide", lambda: self.breeding(self.app.game_choice.get())),
            ("Picture Studio...", "picture_studio", lambda: self.studio(self.app.game_choice.get())),
            ("Game Text...", "text_maker", lambda: self.text_maker(self.app.game_choice.get())),
            ("Unicode Font...", "unicode_font", self.unicode_font),
            ("Translations...", "translations", lambda: self.translations(self.app.game_choice.get())),
            ("Save Folder...", "save_folder", lambda: self.save_folder(self.app.game_choice.get())),
        )):
            self._link(links, text, command).pack(side="left", padx=(0 if index == 0 else 18, 0))
            self._help(links, key).pack(side="left", padx=(3, 0))

        box = ttk.LabelFrame(tab, text="Each game (their folders on the One Game and Both Games tabs)", padding=10)
        box.pack(fill="x", pady=(10, 0))
        grid = ttk.Frame(box)
        grid.pack(anchor="w")
        columns = (
            ("back_up_saves", "Back up saves", lambda game: self.back_up([game])),
            ("restore_saves", "Restore saves...", self.restore),
            ("rename_players", "Rename players...", self.rename),
            ("copy_player", "Copy player slot...", self.copy_player),
            ("game_mechanics", "Game mechanics...", self.mechanics),
            ("breeding_guide", "Breeding guide...", self.breeding),
            ("picture_studio", "Picture studio...", self.studio),
            ("text_maker", "Game text...", self.text_maker),
            ("translations", "Translations...", self.translations),
            ("save_folder", "Save folder...", self.save_folder),
        )
        for column, (key, _text, _command) in enumerate(columns, start=1):
            self._help(grid, key).grid(row=0, column=column, padx=(12, 0), pady=(0, 2))
        for row, (game_id, title) in enumerate(GAMES.items(), start=1):
            ttk.Label(grid, text=f"{row}. {title}").grid(row=row, column=0, sticky="w", padx=(0, 8), pady=2)
            for column, (_key, text, command) in enumerate(columns, start=1):
                self._link(grid, text, lambda c=command, g=game_id: c(g)).grid(
                    row=row, column=column, padx=(12, 0), pady=2)
        buttons = ttk.Frame(box)
        buttons.pack(fill="x", pady=(10, 0))
        for index, (text, key, command) in enumerate((
            ("Back Up Saves (Both)...", "back_up_saves", lambda: self.back_up(list(GAMES))),
            ("Rename Players...", "rename_players", lambda: self.rename(None)),
            ("Copy Player Slot...", "copy_player", lambda: self.copy_player(None)),
            ("Game Mechanics...", "game_mechanics", lambda: self.mechanics(None)),
            ("Breeding Guide...", "breeding_guide", lambda: self.breeding(None)),
            ("Picture Studio...", "picture_studio", lambda: self.studio(None)),
            ("Game Text...", "text_maker", lambda: self.text_maker(None)),
            ("Unicode Font...", "unicode_font", self.unicode_font),
            ("Translations...", "translations", lambda: self.translations(None)),
        )):
            ttk.Button(buttons, text=text, command=command).pack(side="left", padx=(0 if index == 0 else 8, 0))
            self._help(buttons, key).pack(side="left", padx=(2, 0))

    def _show_chosen(self) -> None:
        self.chosen_text.set(GAMES.get(self.app.game_choice.get(), "No game chosen yet"))

    # -------------------------------------------------------------------- help

    def show_help(self, key: str) -> tk.Toplevel:
        window = self.help_windows.get(key)
        if window is not None and window.winfo_exists():
            window.deiconify()
            window.lift()
            return window
        title, lines = HELP[key]
        window = tk.Toplevel(self.app)
        window.title(f"How to use: {title}")
        window.transient(self.app)
        window.resizable(False, False)
        frame = ttk.Frame(window, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=title, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        for line in lines:
            ttk.Label(frame, text=line, wraplength=480, justify="left").pack(anchor="w", pady=(0, 6))
        ttk.Button(frame, text="Close", command=window.destroy).pack(anchor="e", pady=(6, 0))
        window.bind("<Escape>", lambda _e: window.destroy())
        self.help_windows[key] = window
        return window

    def _dialog(self, title: str) -> tuple[tk.Toplevel, ttk.Frame]:
        dialog = tk.Toplevel(self.app)
        dialog.title(title)
        dialog.transient(self.app)
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        return dialog, frame

    def _log(self, text: str) -> None:
        self.app.log.insert("end", text)
        self.app.log.see("end")

    # --------------------------------------------------------------- back up

    def back_up(self, games: list[str]) -> None:
        found = [(game_id, folder) for game_id in games for folder in save_backup.find_save_folders(game_id)]
        if not found:
            names = " or ".join(GAMES[g] for g in games)
            messagebox.showinfo(
                "Back Up Saves",
                f"No modded save folders were found for {names} in {save_tools.ldw_folder()}.\n\n"
                "A modded copy makes its save folder the first time it is played.",
            )
            return
        dialog, frame = self._dialog("Back Up Saves")
        ttk.Label(frame, text="Choose the save folders to back up:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(
            frame,
            text=("Each folder is copied into a new dated folder inside it: <save folder>\\Backups\\Backup "
                  "<date and time>. If the game is running it is paused for the copy and then resumes by "
                  "itself; it holds its last save or autosave, so quit the game first to back up the very "
                  "latest."),
            wraplength=640, justify="left",
        ).pack(anchor="w", pady=(4, 10))
        choices: list[tuple[Path, tk.BooleanVar]] = []
        current = None
        for game_id, folder in found:
            if game_id != current:
                current = game_id
                ttk.Label(frame, text=GAMES[game_id]).pack(anchor="w", pady=(6, 0))
            label = folder.name
            try:
                if save_backup.game_running(folder):
                    label += "   (running: will be paused for the copy)"
            except save_backup.BackupError:
                pass
            var = tk.BooleanVar(master=frame, value=save_backup.is_patcher_save_folder(game_id, folder.name))
            ttk.Checkbutton(frame, text=label, variable=var).pack(anchor="w", padx=(14, 0))
            choices.append((folder, var))
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(14, 0))

        def start() -> None:
            chosen = [folder for folder, var in choices if var.get()]
            if not chosen:
                messagebox.showinfo("Back Up Saves", "Tick at least one save folder.", parent=dialog)
                return
            dialog.destroy()
            self._run_backups(chosen)

        ttk.Button(buttons, text="Back Up Selected", command=start).pack(side="left")
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="left", padx=(8, 0))
        dialog.grab_set()

    def _run_backups(self, folders: list[Path]) -> None:
        outcomes = []
        for folder in folders:
            try:
                outcomes.append((folder, save_backup.back_up_save_folder(folder), None))
            except (save_backup.BackupError, OSError) as exc:
                outcomes.append((folder, None, str(exc)))
        made = sum(1 for _f, result, _e in outcomes if result is not None)
        self.app.status_var.set(f"Back Up Saves: {made} of {len(outcomes)} save folder(s) backed up.")
        dialog, frame = self._dialog("Back Up Saves")
        for folder, result, error in outcomes:
            ttk.Label(frame, text=folder.name, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(8, 0))
            if result is None:
                ttk.Label(frame, text=f"NOT backed up: {error}", wraplength=640, justify="left",
                          foreground="#a01010").pack(anchor="w", padx=(14, 0))
                continue
            lines = [
                f"Backed up {result.file_count} file(s), {save_backup.describe_size(result.total_bytes)}; every "
                "copy was checked against the original (size and SHA-256).",
                f"Backup folder: {result.backup_folder}",
            ]
            if result.paused:
                lines.append("The game was running: it was paused for the copy and resumed.")
            lines.extend(f"Warning: {problem}" for problem in result.resume_problems)
            for line in lines:
                ttk.Label(frame, text=line, wraplength=640, justify="left").pack(anchor="w", padx=(14, 0))
            self._log(f"\n=== Saves backed up ===\n{folder}\n-> {result.backup_folder}\n")
        ttk.Button(frame, text="Close", command=dialog.destroy).pack(anchor="w", pady=(14, 0))

    # --------------------------------------------------------------- restore

    def restore(self, game_id: str) -> None:
        folders = save_backup.find_save_folders(game_id)
        if not folders:
            messagebox.showinfo("Restore Saves", f"No modded save folders were found for {GAMES[game_id]}.")
            return
        title = GAMES[game_id]
        dialog, frame = self._dialog(f"Restore Saves - {title}")
        ttk.Label(frame, text="Choose a backup to restore:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(
            frame,
            text=("Newest first. The game must be closed: quit it from its own menu before restoring. Your "
                  "saves as they are now are backed up first, as \"Backup <date> (before restore)\", so a "
                  "restore can be undone."),
            wraplength=720, justify="left",
        ).pack(anchor="w", pady=(4, 8))
        listbox = tk.Listbox(frame, width=115, height=12, exportselection=False, font=("Segoe UI", 9))
        listbox.pack(fill="both", expand=True)
        details = ttk.Label(frame, text="", wraplength=720, justify="left")
        details.pack(anchor="w", pady=(6, 0))
        scope = tk.StringVar(master=frame, value="whole")
        slot_choice = tk.StringVar(master=frame)
        options = ttk.Frame(frame)
        options.pack(anchor="w", pady=(8, 0))
        ttk.Radiobutton(options, text="The whole save folder", value="whole", variable=scope).grid(
            row=0, column=0, sticky="w")
        ttk.Radiobutton(options, text="One player only:", value="slot", variable=scope).grid(
            row=1, column=0, sticky="w")
        slots = ttk.Combobox(options, textvariable=slot_choice, state="readonly", width=40)
        slots.grid(row=1, column=1, sticky="w", padx=(8, 0))
        entries: list[tuple[Path, save_backup.BackupInfo]] = []

        def describe(folder: Path, info: save_backup.BackupInfo) -> str:
            variant = folder.name.removeprefix(f"{title} - ")
            return f"[{variant}]   {info.describe()}"

        def refresh() -> None:
            entries.clear()
            listbox.delete(0, "end")
            for folder in folders:
                for info in save_backup.list_backups(game_id, folder):
                    entries.append((folder, info))
            entries.sort(key=lambda item: item[1].when, reverse=True)
            for folder, info in entries:
                listbox.insert("end", describe(folder, info))
            if entries:
                listbox.selection_set(0)
            else:
                listbox.insert("end", "No backups yet. Use Back Up Saves to make one.")
            selected()

        def current():
            picked = listbox.curselection()
            return entries[picked[0]] if entries and picked else None

        def selected(_event=None) -> None:
            item = current()
            if item is None:
                details.configure(text="")
                slots.configure(values=[])
                slot_choice.set("")
                return
            details.configure(text=f"Backup folder: {item[1].folder}")
            values = [f"Player {slot}: {name}" for slot, name in item[1].players.items()]
            slots.configure(values=values)
            slot_choice.set(values[0] if values else "")

        def chosen_slot():
            if scope.get() != "slot":
                return None
            text = slot_choice.get()
            return int(text.split(":", 1)[0].removeprefix("Player ")) if text.startswith("Player ") else False

        def do_restore() -> None:
            item = current()
            if item is None:
                return
            slot = chosen_slot()
            if slot is False:
                messagebox.showinfo("Restore Saves", "This backup holds no player save to choose.", parent=dialog)
                return
            self._run_restore(dialog, game_id, item[0], item[1], slot)
            refresh()

        def delete() -> None:
            item = current()
            if item is None:
                return
            folder, info = item
            if not messagebox.askyesno(
                "Delete Backup",
                f"Delete this backup permanently?\n\n{describe(folder, info)}\n\n{info.folder}\n\n"
                "Your current saves are not affected.",
                parent=dialog, default="no",
            ):
                return
            try:
                save_backup.delete_backup(folder, info.folder)
            except (save_backup.BackupError, OSError) as exc:
                messagebox.showerror("Delete Backup", str(exc), parent=dialog)
            refresh()

        def import_zip() -> None:
            chosen = filedialog.askopenfilename(
                parent=dialog, title="Choose a .zip save backup made by v1.0.17",
                initialdir=str(save_tools.default_backups_folder()), filetypes=[("Save backups", "*.zip")],
            )
            if not chosen:
                return
            name = Path(chosen).name.casefold()
            folder = next((f for f in folders if name.startswith(f.name.casefold() + " ")), None)
            if folder is None:
                folder = folders[0]
                if not messagebox.askyesno(
                    "Import Older .zip Backup",
                    f"Which save folder this zip came from is not in its name. Add it to {folder.name}?",
                    parent=dialog,
                ):
                    return
            try:
                made = save_backup.import_zip_backup(game_id, folder, Path(chosen))
            except (OSError, zipfile.BadZipFile, save_backup.BackupError) as exc:
                messagebox.showerror("Import Older .zip Backup", f"Nothing was imported:\n\n{exc}", parent=dialog)
                return
            refresh()
            messagebox.showinfo("Import Older .zip Backup", f"Added to {folder.name} as {made.name}.", parent=dialog)

        listbox.bind("<<ListboxSelect>>", selected)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text="Restore...", command=do_restore).pack(side="left")
        ttk.Button(buttons, text="Delete Backup...", command=delete).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Import Older .zip Backup...", command=import_zip).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Close", command=dialog.destroy).pack(side="left", padx=(8, 0))
        refresh()
        dialog.grab_set()

    def _run_restore(self, parent, game_id: str, folder: Path, info, slot) -> None:
        try:
            if save_backup.game_running(folder):
                messagebox.showerror(
                    "Restore Saves",
                    f"{save_backup.game_exe_name(folder)} is running.\n\nQuit the game from its own menu first, "
                    "then restore: a running game writes its saves over the restored ones when it quits. "
                    "Nothing was changed.",
                    parent=parent,
                )
                return
            plan = save_backup.plan_restore(game_id, folder, info.folder, slot)
        except (save_backup.BackupError, OSError) as exc:
            messagebox.showerror("Restore Saves", str(exc), parent=parent)
            return
        if plan.changes == 0:
            messagebox.showinfo("Restore Saves", "Your saves already match this backup; there is nothing to restore.",
                                parent=parent)
            return
        what = "the whole save folder" if slot is None else f"player {slot} only"
        lines = ([f"Replace: {p}" for p in plan.replace] + [f"Add: {p}" for p in plan.add]
                 + [f"Remove: {p}" for p in plan.remove])
        if plan.player_name is not None:
            lines.append(f"Player {slot}'s name in the player list: {plan.player_name}")
        shown = "\n".join(lines[:20]) + (f"\n... and {len(lines) - 20} more" if len(lines) > 20 else "")
        when = info.when.strftime("%Y-%m-%d %H:%M:%S")
        if not messagebox.askyesno(
            "Restore Saves",
            f"Restore {what} of {folder.name} from the backup of {when}?\n\n{len(plan.replace)} file(s) will be "
            f"replaced, {len(plan.add)} added and {len(plan.remove)} removed:\n\n{shown}\n\nYour saves as they "
            "are now are backed up first, so this can be undone.",
            parent=parent, default="no",
        ):
            return
        try:
            result = save_backup.restore_backup(game_id, folder, info.folder, slot)
        except (save_backup.BackupError, OSError) as exc:
            self.app.status_var.set("Restore Saves: the restore did not complete.")
            messagebox.showerror("Restore Saves", str(exc), parent=parent)
            return
        undo = (f"\n\nYour saves from before the restore are in:\n{result.before_restore.backup_folder}"
                if result.before_restore else "")
        self.app.status_var.set(f"Restore Saves: {folder.name} restored from the backup of {when}.")
        self._log(f"\n=== Saves restored ({what}) ===\n{info.folder}\n-> {folder}\n")
        messagebox.showinfo(
            "Restore Saves",
            f"Restored {what} from the backup of {when}: every file was checked against the backup.{undo}",
            parent=parent,
        )

    # ---------------------------------------------------------------- rename

    def rename(self, game_id: str | None) -> None:
        dialog, frame = self._dialog("Rename Players")
        ttk.Label(
            frame,
            text=("Changes a player's name in the game's player list and inside that player's own save files. "
                  "The game must be closed: it saves when you quit it, which would put the old name back. "
                  "The save folder is backed up first, into <save folder>\\Backups\\Backup <date and time> "
                  "(before rename)."),
            wraplength=560, justify="left",
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        titles = list(GAMES.values())
        game_var = tk.StringVar(master=dialog, value=GAMES[game_id] if game_id else titles[0])
        folder_var = tk.StringVar(master=dialog)
        name_var = tk.StringVar(master=dialog)
        counter_var = tk.StringVar(master=dialog)
        problem_var = tk.StringVar(master=dialog)
        state: dict = {"folders": [], "slots": []}
        ttk.Label(frame, text="Game:").grid(row=1, column=0, sticky="w")
        ttk.Combobox(frame, textvariable=game_var, values=titles, state="readonly", width=48).grid(
            row=1, column=1, columnspan=2, sticky="we", pady=2)
        ttk.Label(frame, text="Save folder:").grid(row=2, column=0, sticky="w")
        folder_box = ttk.Combobox(frame, textvariable=folder_var, state="readonly", width=48)
        folder_box.grid(row=2, column=1, columnspan=2, sticky="we", pady=2)
        ttk.Label(frame, text="Player:").grid(row=3, column=0, sticky="nw", pady=(4, 0))
        slot_list = tk.Listbox(frame, height=5, width=60, exportselection=False, font=("Segoe UI", 9))
        slot_list.grid(row=3, column=1, columnspan=2, sticky="we", pady=(4, 2))
        ttk.Label(frame, text="New name:").grid(row=4, column=0, sticky="w", pady=(8, 0))
        name_entry = ttk.Entry(frame, textvariable=name_var, width=36)
        name_entry.grid(row=4, column=1, sticky="w", pady=(8, 0))
        counter = ttk.Label(frame, textvariable=counter_var)
        counter.grid(row=4, column=2, sticky="w", padx=(8, 0), pady=(8, 0))
        ttk.Label(frame, textvariable=problem_var, foreground="#a01010", wraplength=560, justify="left").grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(4, 0))
        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=3, sticky="w", pady=(12, 0))
        rename_button = ttk.Button(buttons, text="Rename")
        rename_button.pack(side="left")
        ttk.Button(buttons, text="Close", command=dialog.destroy).pack(side="left", padx=(8, 0))

        def game() -> str:
            return next(g for g, t in GAMES.items() if t == game_var.get())

        def chosen():
            picked = slot_list.curselection()
            return state["slots"][picked[0]] if picked and state["slots"] else None

        def check(*_args) -> None:
            name = name_var.get()
            text, over = save_tools.counter_text(
                game(), state["folders"][folder_box.current()]
                if state["folders"] and folder_box.current() >= 0 else None, name,
                chosen()[0] if chosen() else None)
            counter_var.set(text)
            counter.configure(foreground="#a01010" if over else "")
            item = chosen()
            problem = None
            if not state["folders"]:
                problem = "No save folder was found for this game."
            elif item is None:
                problem = "Choose a player."
            elif name:
                folder = state["folders"][folder_box.current()]
                try:
                    save_tools.validate_name(game(), name, save_tools.unicode_names(game(), folder))
                except save_tools.SaveToolError as exc:
                    problem = str(exc)
                if problem is None and name == item[1]:
                    problem = "That is already this player's name."
            problem_var.set(problem or "")
            rename_button.configure(state="normal" if problem is None and name else "disabled")

        def load_slots(*_args) -> None:
            slot_list.delete(0, "end")
            state["slots"] = []
            index = folder_box.current()
            if 0 <= index < len(state["folders"]):
                folder = state["folders"][index]
                try:
                    found = save_tools.players(game(), folder)
                except (OSError, save_tools.SaveToolError) as exc:
                    problem_var.set(f"The player list could not be read: {exc}")
                    found = []
                for slot, name in found:
                    state["slots"].append((slot, name))
                    slot_list.insert("end", f"Player {slot}: {name}")
                if not state["slots"]:
                    slot_list.insert("end", "No saved players in this folder.")
                else:
                    slot_list.selection_set(0)
            check()

        def load_folders(*_args) -> None:
            state["folders"] = save_backup.find_save_folders(game())
            folder_box.configure(values=[folder.name for folder in state["folders"]])
            if state["folders"]:
                folder_box.current(0)
            else:
                folder_var.set("")
            load_slots()

        def start() -> None:
            item = chosen()
            if item is None or not state["folders"]:
                return
            folder = state["folders"][folder_box.current()]
            new_name = name_var.get()
            if not messagebox.askyesno(
                "Rename Players",
                f"Rename \"{item[1]}\" (player {item[0]}) in {folder.name} to \"{new_name}\"?\n\n"
                "The save folder is backed up first.",
                parent=dialog,
            ):
                return
            try:
                report = save_tools.rename_slot(game(), folder, item[0], new_name)
            except (OSError, save_tools.SaveToolError, save_backup.BackupError) as exc:
                self.app.status_var.set("Rename Players: nothing was renamed.")
                messagebox.showerror("Rename Players", str(exc), parent=dialog)
                load_slots()
                return
            self.app.status_var.set(f"Rename Players: {report['old_name']} is now {report['new_name']}.")
            self._log(f"\n=== Player renamed ===\n{folder}: {report['old_name']!r} -> {report['new_name']!r}\n")
            messagebox.showinfo(
                "Rename Players",
                f"\"{report['old_name']}\" is now \"{report['new_name']}\" (player {item[0]}, {folder.name}).\n\n"
                f"{len(report['changed'])} save file(s) changed.\n\nBackup: {report['backup']}",
                parent=dialog,
            )
            name_var.set("")
            load_slots()

        rename_button.configure(command=start)
        game_var.trace_add("write", load_folders)
        folder_box.bind("<<ComboboxSelected>>", load_slots)
        slot_list.bind("<<ListboxSelect>>", check)
        name_var.trace_add("write", check)
        frame.columnconfigure(1, weight=1)
        load_folders()
        dialog.grab_set()
        name_entry.focus_set()

    # ------------------------------------------------------------ copy a slot

    def copy_player(self, game_id: str | None) -> None:
        dialog, frame = self._dialog("Copy Player Slot")
        ttk.Label(
            frame,
            text=("Copies a player's saved game, and the patcher's own files for it, into another slot under a "
                  "new name: an empty slot, or one in use, whose player is then replaced (it asks first). The "
                  "original is not changed. The game must be closed. The save folder is backed up first, into "
                  "<save folder>\\Backups\\Backup <date and time> (before copy).\n\n"
                  "Move instead takes the player itself, keeping its name, to another slot with every file "
                  "tied to its slot (its saves, the patcher's own files for it and its Names file) and leaves "
                  "its slot empty. You see every file before saying Yes; the folder is backed up first (\"before "
                  "move\"), and the files of a player in the slot it moves to are kept in "
                  "Backups\\Replaced by move <date>.\n\n"
                  "Delete sends every file of a slot -- its saves, the patcher's own files for it and its "
                  "files inside every backup -- to the Recycle Bin, where it can be put back. Pictures stay. "
                  "You see every file and are asked twice."),
            wraplength=560, justify="left",
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        titles = list(GAMES.values())
        game_var = tk.StringVar(master=dialog, value=GAMES[game_id] if game_id else titles[0])
        folder_var = tk.StringVar(master=dialog)
        target_var = tk.StringVar(master=dialog)
        name_var = tk.StringVar(master=dialog)
        counter_var = tk.StringVar(master=dialog)
        problem_var = tk.StringVar(master=dialog)
        mode_var = tk.StringVar(master=dialog, value="copy")
        state: dict = {"folders": [], "slots": [], "targets": []}
        ttk.Label(frame, text="Game:").grid(row=1, column=0, sticky="w")
        ttk.Combobox(frame, textvariable=game_var, values=titles, state="readonly", width=48).grid(
            row=1, column=1, columnspan=2, sticky="we", pady=2)
        ttk.Label(frame, text="Save folder:").grid(row=2, column=0, sticky="w")
        folder_box = ttk.Combobox(frame, textvariable=folder_var, state="readonly", width=48)
        folder_box.grid(row=2, column=1, columnspan=2, sticky="we", pady=2)
        ttk.Label(frame, text="Do:").grid(row=3, column=0, sticky="nw", pady=(4, 0))
        modes = ttk.Frame(frame)
        modes.grid(row=3, column=1, columnspan=2, sticky="w", pady=(4, 0))
        for text, value in (("Copy (a second player, under a new name)", "copy"),
                            ("Move (the same player and all its files; its slot is left empty)", "move"),
                            ("Delete (every file of the slot to the Recycle Bin; pictures stay)", "delete")):
            ttk.Radiobutton(modes, text=text, value=value, variable=mode_var).pack(anchor="w")
        from_label = ttk.Label(frame, text="Copy player:")
        from_label.grid(row=4, column=0, sticky="nw", pady=(4, 0))
        slot_list = tk.Listbox(frame, height=5, width=60, exportselection=False, font=("Segoe UI", 9))
        slot_list.grid(row=4, column=1, columnspan=2, sticky="we", pady=(4, 2))
        to_label = ttk.Label(frame, text="To slot:")
        to_label.grid(row=5, column=0, sticky="w", pady=(8, 0))
        target_box = ttk.Combobox(frame, textvariable=target_var, state="readonly", width=44)
        target_box.grid(row=5, column=1, sticky="w", pady=(8, 0))
        ttk.Label(frame, text="New name:").grid(row=6, column=0, sticky="w", pady=(8, 0))
        name_entry = ttk.Entry(frame, textvariable=name_var, width=36)
        name_entry.grid(row=6, column=1, sticky="w", pady=(8, 0))
        counter = ttk.Label(frame, textvariable=counter_var)
        counter.grid(row=6, column=2, sticky="w", padx=(8, 0), pady=(8, 0))
        ttk.Label(frame, textvariable=problem_var, foreground="#a01010", wraplength=560, justify="left").grid(
            row=7, column=0, columnspan=3, sticky="w", pady=(4, 0))
        buttons = ttk.Frame(frame)
        buttons.grid(row=8, column=0, columnspan=3, sticky="w", pady=(12, 0))
        copy_button = ttk.Button(buttons, text="Copy...")
        copy_button.pack(side="left")
        ttk.Button(buttons, text="Close", command=dialog.destroy).pack(side="left", padx=(8, 0))

        def game() -> str:
            return next(g for g, t in GAMES.items() if t == game_var.get())

        def chosen():
            picked = slot_list.curselection()
            return state["slots"][picked[0]] if picked and state["slots"] else None

        def target():
            """(slot, name of the player there or None) of the chosen slot to copy to."""
            index = target_box.current()
            item = chosen()
            options = [t for t in state["targets"] if item is None or t[0] != item[0]]
            return options[index] if 0 <= index < len(options) else None

        def load_targets(*_args) -> None:
            item = chosen()
            options = [t for t in state["targets"] if item is None or t[0] != item[0]]
            target_box.configure(values=[f"Player {slot} (empty)" if name is None
                                         else f"Player {slot}: {name} (replace)" for slot, name in options])
            empty = [i for i, (_slot, name) in enumerate(options) if name is None]
            if options:
                target_box.current(empty[0] if empty else 0)
            else:
                target_var.set("")
            check()

        def check(*_args) -> None:
            mode = mode_var.get()
            name = name_var.get()
            text, over = save_tools.counter_text(
                game(), state["folders"][folder_box.current()]
                if state["folders"] and folder_box.current() >= 0 else None, name,
                target()[0] if target() else None)
            from_label.configure(text={"copy": "Copy player:", "move": "Move player:", "delete": "Delete slot:"}[mode])
            to_label.configure(text="" if mode == "delete" else "Move to slot:" if mode == "move" else "To slot:")
            target_box.configure(state="disabled" if mode == "delete" else "readonly")
            name_entry.configure(state="normal" if mode == "copy" else "disabled")
            counter_var.set(text if mode == "copy" else "(the player keeps its name)" if mode == "move" else "")
            counter.configure(foreground="#a01010" if over and mode == "copy" else "")
            copy_button.configure(text=mode.capitalize() + "...")
            problem = None
            if not state["folders"]:
                problem = "No save folder was found for this game."
            elif chosen() is None:
                problem = "There is no slot with files to delete." if mode == "delete" else f"Choose a player to {mode}."
            elif mode != "delete" and target() is None:
                problem = f"There is no other slot in this save folder to {mode} to."
            elif mode == "copy" and name:
                folder = state["folders"][folder_box.current()]
                try:
                    save_tools.validate_name(game(), name, save_tools.unicode_names(game(), folder))
                except save_tools.SaveToolError as exc:
                    problem = str(exc)
            problem_var.set(problem or "")
            copy_button.configure(state="normal" if problem is None and (name or mode != "copy") else "disabled")

        def load_slots(*_args) -> None:
            slot_list.delete(0, "end")
            state["slots"], state["targets"] = [], []
            index = folder_box.current()
            if 0 <= index < len(state["folders"]):
                folder = state["folders"][index]
                try:
                    found = save_tools.players(game(), folder)
                    count = save_tools.FORMATS[game()].slots
                    if mode_var.get() == "delete":      # any slot with a file, a player or leftovers
                        found_all = save_tools.deletable_slots(game(), folder)
                    else:
                        found_all = found
                except (OSError, save_tools.SaveToolError) as exc:
                    problem_var.set(f"The player list could not be read: {exc}")
                    found, found_all, count = [], [], 0
                for slot, name in found_all:
                    state["slots"].append((slot, name or "(no player)"))
                    slot_list.insert("end", f"Player {slot}: {name or '(no player)'}")
                used = dict(found)
                state["targets"] = [(slot, used.get(slot)) for slot in range(1, count + 1)]
                if not state["slots"]:
                    slot_list.insert("end", "No saved players in this folder.")
                else:
                    slot_list.selection_set(0)
            load_targets()

        def load_folders(*_args) -> None:
            state["folders"] = save_backup.find_save_folders(game())
            folder_box.configure(values=[folder.name for folder in state["folders"]])
            if state["folders"]:
                folder_box.current(0)
            else:
                folder_var.set("")
            load_slots()

        def ask_preview(title: str, message: str, lines: list[str], question: str) -> bool:
            """Yes / No under a scrolled list of every change; No is the default (Return, Escape and
            closing the window say No)."""
            top = tk.Toplevel(dialog)
            top.title(title)
            top.transient(dialog)
            answer = {"yes": False}
            box = ttk.Frame(top, padding=16)
            box.pack(fill="both", expand=True)
            ttk.Label(box, text=message, wraplength=640, justify="left").pack(anchor="w")
            area = ttk.Frame(box)
            area.pack(fill="both", expand=True, pady=(8, 0))
            listing = tk.Text(area, width=96, height=16, wrap="none", font="TkDefaultFont")
            down = ttk.Scrollbar(area, orient="vertical", command=listing.yview)
            across = ttk.Scrollbar(area, orient="horizontal", command=listing.xview)
            listing.configure(yscrollcommand=down.set, xscrollcommand=across.set)
            listing.grid(row=0, column=0, sticky="nsew")
            down.grid(row=0, column=1, sticky="ns")
            across.grid(row=1, column=0, sticky="we")
            area.rowconfigure(0, weight=1)
            area.columnconfigure(0, weight=1)
            listing.insert("1.0", "\n".join(lines))
            listing.configure(state="disabled")
            ttk.Label(box, text=question).pack(anchor="w", pady=(8, 0))
            row = ttk.Frame(box)
            row.pack(anchor="e", pady=(12, 0))

            def say(yes: bool) -> None:
                answer["yes"] = yes
                top.destroy()

            ttk.Button(row, text="Yes", command=lambda: say(True)).pack(side="left")
            no = ttk.Button(row, text="No", command=lambda: say(False), default="active")
            no.pack(side="left", padx=(8, 0))
            for key in ("<Return>", "<KP_Enter>", "<Escape>"):
                top.bind(key, lambda _event: say(False))
            top.protocol("WM_DELETE_WINDOW", lambda: say(False))
            no.focus_set()
            top.grab_set()
            top.wait_window()
            dialog.grab_set()
            return answer["yes"]

        def start_move(item, picked, folder) -> None:
            slot, replacing = picked
            title = "Move Player Slot"
            try:
                plan = save_tools.plan_move(game(), folder, item[0], slot, overwrite=replacing is not None)
            except (OSError, save_tools.SaveToolError) as exc:
                messagebox.showerror(title, str(exc), parent=dialog)
                return
            if replacing is not None and not messagebox.askyesno(
                    title, f"Player {slot} holds the {replacing} player. It will be replaced by {plan.name}, "
                           f"moved from Player {item[0]} with all its files. The whole save folder ({folder}) is "
                           f"backed up first, and {replacing}'s files are kept in Backups\\Replaced by move <date>. "
                           "Replace it?", default="no", icon="warning", parent=dialog):
                return
            message = (f"{plan.name} will move from Player {item[0]} to Player {slot}, keeping its name, with its "
                       f"saves and the patcher's own files for it. Player {item[0]} will be empty. The whole save "
                       f"folder ({folder}) is backed up first.\n\nEverything that will change "
                       f"({len(plan.moves)} file(s) moved):")
            if not ask_preview(title, message, plan.preview(), "Move it?"):
                return
            try:
                report = save_tools.move_slot(game(), folder, item[0], slot, overwrite=replacing is not None,
                                              expected=plan.signature())
            except (OSError, save_tools.SaveToolError, save_backup.BackupError) as exc:
                self.app.status_var.set("Move Player Slot: nothing was moved.")
                messagebox.showerror(title, str(exc), parent=dialog)
                load_slots()
                return
            self.app.status_var.set(f"Move Player Slot: {report['name']} moved from player {item[0]} to player {slot}.")
            self._log(f"\n=== Player moved ===\n{folder}: player {item[0]} -> player {slot} {report['name']!r}\n")
            messagebox.showinfo(
                title,
                f"\"{report['name']}\" was moved from player {item[0]} to player {slot} ({folder.name}), with "
                f"{len(report['moved'])} file(s). Player {item[0]} is empty."
                + (f"\n\n{report['replaced']}'s files are kept in {report['set_aside']}."
                   if report["set_aside"] else "")
                + f"\n\nBackup: {report['backup']}",
                parent=dialog,
            )
            load_slots()

        def start_delete(item, folder) -> None:
            title = "Delete Player Slot"
            try:
                plan = save_tools.plan_delete(game(), folder, item[0])
            except (OSError, save_tools.SaveToolError) as exc:
                messagebox.showerror(title, str(exc), parent=dialog)
                return
            who = plan.name or "an earlier player"
            message = (f"Every file of Player {item[0]} ({who}) goes to the Recycle Bin: its saves, the patcher's "
                       f"own files for it and its files in the backups. Pictures stay where they are. Other slots "
                       f"are not touched. No new backup is made: anything can be put back from the Recycle Bin. "
                       f"({folder})\n\n{len(plan.files)} file(s) to the Recycle Bin:")
            if not ask_preview(title, message, plan.preview(), "Delete it?"):
                return
            if not messagebox.askyesno(
                    title, f"Delete {who} from Player {item[0]}? Its {len(plan.files)} file(s), in this save folder "
                           "and in its backups, go to the Recycle Bin. Delete it?",
                    default="no", icon="warning", parent=dialog):
                return
            try:
                report = save_tools.delete_slot(game(), folder, item[0], confirmed_list=True, confirmed_final=True,
                                                expected=plan.signature())
            except (OSError, save_tools.SaveToolError) as exc:
                self.app.status_var.set("Delete Player Slot: nothing was deleted.")
                messagebox.showerror(title, str(exc), parent=dialog)
                load_slots()
                return
            self.app.status_var.set(f"Delete Player Slot: player {item[0]} sent to the Recycle Bin.")
            self._log(f"\n=== Player slot deleted ===\n{folder}: player {item[0]} {who!r}, "
                      f"{len(report['recycled'])} file(s) sent to the Recycle Bin\n")
            messagebox.showinfo(title, f"Player {item[0]} ({who}) was deleted: {len(report['recycled'])} file(s) "
                                       "are in the Recycle Bin, where they can be put back.", parent=dialog)
            load_slots()

        def start() -> None:
            item, picked = chosen(), target()
            mode = mode_var.get()
            if item is None or (picked is None and mode != "delete") or not state["folders"]:
                return
            folder = state["folders"][folder_box.current()]
            if mode == "delete":
                start_delete(item, folder)
                return
            if mode == "move":
                start_move(item, picked, folder)
                return
            slot, replacing = picked
            new_name = name_var.get()
            # The same wording as the other LDW patchers' Copy Player Slot; No is the default, so
            # Return and Escape both answer No.
            if replacing is None:
                question = (f"Player {slot} is empty. It will get a copy of {item[1]} (Player {item[0]}), "
                            f"named {new_name}. The whole save folder ({folder}) is backed up first. Copy it?")
            else:
                question = (f"Player {slot} holds the {replacing} player. It will be replaced by a copy of "
                            f"{item[1]} (Player {item[0]}), named {new_name}. The whole save folder "
                            f"({folder}) is backed up first, and {replacing}'s files are kept in "
                            f"Backups\\Replaced by copy <date>. Replace it?")
            if not messagebox.askyesno("Copy Player Slot", question, default="no",
                                       icon="question" if replacing is None else "warning", parent=dialog):
                return
            try:
                report = save_tools.copy_slot(game(), folder, item[0], slot, new_name,
                                              overwrite=replacing is not None)
            except (OSError, save_tools.SaveToolError, save_backup.BackupError) as exc:
                self.app.status_var.set("Copy Player Slot: nothing was copied.")
                messagebox.showerror("Copy Player Slot", str(exc), parent=dialog)
                load_slots()
                return
            self.app.status_var.set(f"Copy Player Slot: {report['old_name']} copied to player {slot} "
                                    f"as {report['new_name']}.")
            self._log(f"\n=== Player copied ===\n{folder}: player {item[0]} {report['old_name']!r} -> "
                      f"player {slot} {report['new_name']!r}\n")
            messagebox.showinfo(
                "Copy Player Slot",
                f"\"{report['old_name']}\" (player {item[0]}) is copied to player {slot} as "
                f"\"{report['new_name']}\" ({folder.name}).\n\n{len(report['copied'])} file(s) copied."
                + (f"\n\n{report['replaced']}'s files are kept in {report['set_aside']}."
                   if report["replaced"] and report["set_aside"] else "")
                + f"\n\nBackup: {report['backup']}",
                parent=dialog,
            )
            name_var.set("")
            load_slots()

        copy_button.configure(command=start)
        game_var.trace_add("write", load_folders)
        folder_box.bind("<<ComboboxSelected>>", load_slots)
        target_box.bind("<<ComboboxSelected>>", check)
        slot_list.bind("<<ListboxSelect>>", load_targets)
        name_var.trace_add("write", check)
        mode_var.trace_add("write", load_slots)      # Delete lists every slot with a file
        frame.columnconfigure(1, weight=1)
        load_folders()
        dialog.grab_set()
        name_entry.focus_set()

    # -------------------------------------------------------------- mechanics

    def mechanics(self, game_id: str | None) -> None:
        import game_mechanics_window

        game_mechanics_window.open_window(self.app, game_id or self.app.game_choice.get())

    # --------------------------------------------------------------- breeding

    def breeding(self, game_id: str | None) -> None:
        """The Breeding Guide, told every folder the patcher knows a game copy may be in:
        the output folder, each game's "- Modded" output copy and the folder it sits in
        (where "- Modded Upgrades" goes too), and the game folder picked on the Game tab
        and the folder it sits in. The guide finds the save's own copy there, to see which
        settings it was patched with, and any copy to read the pictures from."""
        app = self.app
        parents = [app.output_parent.get().strip()]
        for game in GAMES:
            for key in ("output", "vanilla"):
                folder = app.path_vars[game][key].get().strip().strip('"')
                if folder:
                    parents.extend([folder, str(Path(folder).parent)])
        breeding_guide.open_window(
            app, game_id or app.game_choice.get(), settings=app.breeding_settings,
            save_settings=app._save_settings, game_parents=[p for p in parents if p],
        )

    # ---------------------------------------------------------- picture studio

    def studio(self, game_id: str | None) -> None:
        """Picture Studio, with the Breeding Guide's Show Spoilers setting (one setting for
        both) and the same folders to find the game copies in. It reads none of the patcher
        window's own settings ("Enable All" and the rest): what a save has comes from the
        save's own game copy and files."""
        app = self.app
        parents = [app.output_parent.get().strip()]
        for game in GAMES:
            for key in ("output", "vanilla"):
                folder = app.path_vars[game][key].get().strip().strip('"')
                if folder:
                    parents.extend([folder, str(Path(folder).parent)])
        picture_studio.open_window(
            app, game_id or app.game_choice.get(), settings=app.breeding_settings,
            save_settings=app._save_settings, game_parents=[p for p in parents if p],
        )

    # -------------------------------------------------------------- text maker

    def text_maker(self, game_id: str | None) -> None:
        """The Text Maker, reading the fonts from the game copies the patcher knows of (the
        game folder picked on the Game tab and its "- Modded" output copy)."""
        app = self.app
        folders = {game: [app.path_vars[game][key].get() for key in ("vanilla", "output")] for game in GAMES}
        text_maker_window.open_window(app, game_id or app.game_choice.get(), folders)

    # ------------------------------------------------------------ unicode font

    def unicode_font(self) -> None:
        """The Unicode Font window (src/unicode_font_window.py): Use Unicode Font's font, one for both
        games, previewed in every game font the patcher can find."""
        app = self.app
        folders = {game: [app.path_vars[game][key].get() for key in ("vanilla", "output")] for game in GAMES}
        unicode_font_window.open_window(app, folders)

    # ------------------------------------------------------------ save folder

    def save_folder(self, game_id: str | None) -> None:
        """The Save Folder window (src/save_folder_window.py) for the game's patched copy, when there is one."""
        app = self.app
        exe = None
        if game_id is not None:
            output = app.path_vars[game_id]["output"].get().strip()
            folder = Path(output) if output else None
            if folder is not None and folder.is_dir():
                exes = sorted((p for p in folder.glob("*.exe")
                               if p.name.casefold().startswith(GAMES[game_id].casefold())),
                              key=lambda p: (not save_folder_window.ships_companion(p), p.name.casefold()))
                exe = exes[0] if exes else None
        save_folder_window.open_save_folder(app, exe, remember=self._remember_save_root)

    def _remember_save_root(self, root: Path) -> None:
        app = self.app
        roots = [*save_folder.remembered_roots(), root]
        app.save_roots = [str(path) for path in save_folder.remember_roots(roots)]
        saver = getattr(app, "_save_settings", None)
        if callable(saver):
            saver()

    # ------------------------------------------------------------ translations

    def translations(self, game_id: str | None) -> None:
        """The Translations window (src/translations_window.py), told every folder a copy of each game
        may be in: the game folders on the Game tabs, their output copies and the output folder."""
        app = self.app
        folders = {game: [app.path_vars[game][key].get() for key in ("vanilla", "output")] + [app.output_parent.get()]
                   for game in GAMES}
        translations_window.open_window(app, game_id or app.game_choice.get(), folders)
