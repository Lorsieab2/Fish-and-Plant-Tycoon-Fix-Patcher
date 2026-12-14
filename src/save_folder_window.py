"""The Save Folder window (Tools tab; ported from the Virtual Villagers Fun Patcher's
src/vv_save_folder_window.py at 5f102974e, only the names and helpers differ): where a patched copy of a game saves.

The owner, 2026-12-11: "Custom Save Folder Location for each of the games or all of them.  The default location =
Documents\\LDW\\(Game Name) but I would like players to have the ability to select their own locations."  Per patched
copy, the player picks a folder that stands in for Documents; the game then saves in <folder>\\LDW\\<game name>
(docs/wip/custom-save-folder-plan.md, option (a)).  The choice is "FTFP Save Folder.txt" in the copy's patcher folder
(src/save_folder.py), read by "FTFP Save Folder.dll" when the game starts: changing it needs no re-patch.

A switch (to a folder, back to Documents, or to another folder) copies EVERYTHING in the folder in use to the new
one and checks every file (size and SHA-256) before the choice file is written (the owner, 2026-12-11).  Files of
the same name already in the new folder: ONE question per switch ("Ask each time"); either way they are first backed
up to <new root>\\LDW\\Save Folder Backups\\<game> <date time>.  Nothing is ever moved or deleted: the folder in use
stays as it was, as a backup.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import save_backup
import save_folder as sf
import scroll_both

TITLE = "Save Folder"
COMPANION = sf.SAVE_FOLDER_DLL
# The button that copies everything from the copy's earlier save root again, without switching (the owner,
# 2026-12-12, ported from the Virtual Villagers Fun Patcher's f076ac283).
COPY_NOW = "Copy Everything Here Now"


def known_roots(documents: Path | None) -> list[Path]:
    """Documents and every save root the player picked: where earlier Save Folder Backups of a copy may be."""
    return ([documents] if documents is not None else []) + sf.remembered_roots()


def ships_companion(exe: Path) -> bool:
    """Whether this copy was patched with the save folder companion (then a change is only the choice file)."""
    return (sf.files_folder(exe) / COMPANION).is_file()


def describe(exe: Path, documents: Path | None) -> str:
    choice = sf.read_choice(exe)
    folder = sf.save_folder_for(exe, documents)
    where = str(folder) if folder is not None else "(Windows did not report your Documents folder)"
    if not choice.usable:
        return (f"{where}\n(The copy's choice file cannot be read, so the game saves in Documents. Choose a folder "
                "or Use Default to write it again.)")
    if choice.root is None:
        return f"{where}\n(the default: Documents)"
    problem = sf.last_problem(exe)
    return f"{where}\nLast problem: {problem}" if problem else where


def game_running(exe: Path) -> bool:
    """Whether this copy's executable is running (a switch is made only while the game is closed)."""
    try:
        return bool(save_backup.WindowsProcesses().find(exe.name))
    except (OSError, AttributeError, save_backup.BackupError):
        return False


def _folder_in_use(folder: Path) -> bool:
    """Whether a game that saves in `folder` is running."""
    try:
        return folder.is_dir() and save_backup.game_running(folder) > 0
    except (OSError, AttributeError, save_backup.BackupError):
        return False


def ask_about_clashes(app, plan: sf.SwitchPlan, cancel: str = "Cancel: switch nothing.") -> str | None:
    """The one question of a switch (or of Copy Everything Here Now) whose target already holds different files of
    the same name (the owner's "Ask each time"): KEEP_COPIED, KEEP_EXISTING, or None to do nothing."""
    answer = messagebox.askyesnocancel(
        TITLE,
        f"The new folder already holds {len(plan.clashes)} file(s) with the same names as this copy's files:\n\n"
        + "\n".join(sf.clash_lines(plan)) + "\n\n"
        f"Either way, the files already there are first backed up to:\n{plan.backup}\n\n"
        "Yes: use the saves being copied from the folder in use (they replace those files).\n"
        "No: keep the ones already in the new folder.\n"
        + cancel,
        icon="warning", default="cancel", parent=app)
    if answer is None:
        return None
    return sf.KEEP_COPIED if answer else sf.KEEP_EXISTING


def change(app, exe: Path, root: str | None, remember: Callable[[Path], None]) -> bool:
    """Switch the copy's save root (None: the default).  Everything in the folder in use is copied to the new one
    and verified first (the owner, 2026-12-11); only then is the choice file written.  True when it was."""
    documents = sf.documents_folder()
    old_folder = sf.save_folder_for(exe, documents)
    old_choice = sf.read_choice(exe)
    files = sf.files_folder(exe)
    if not ships_companion(exe):
        messagebox.showerror(TITLE, "This copy was patched without Custom save folder. Patch it again with that "
                                    "setting on first, then choose its save folder.", parent=app)
        return False
    if game_running(exe) or (old_folder is not None and _folder_in_use(old_folder)):
        messagebox.showerror(TITLE, "Close the game first: the save folder can only be switched while it is "
                                    "closed.", parent=app)
        return False
    new_root: Path | None = None
    if root is not None:
        try:
            new_root, warnings = sf.check_root(root, game_folders=[exe.parent])
        except sf.SaveRootError as exc:
            messagebox.showerror(TITLE, str(exc), parent=app)
            return False
        if warnings and not messagebox.askokcancel(TITLE, "\n\n".join(warnings), parent=app):
            return False
    new_base = new_root if new_root is not None else documents
    if new_base is None:
        messagebox.showerror(TITLE, "Windows did not report where your Documents folder is.", parent=app)
        return False
    new_folder = new_base / sf.LDW / sf.exe_stem(exe)
    if old_folder is None or os.path.normcase(str(new_folder)) == os.path.normcase(str(old_folder)):
        sf.write_choice(files, new_root, old_choice.previous)
        sf.switch_log(exe, [f"Save root set to {new_root or 'Documents'} (nothing to copy)."])
        if new_root is not None:
            remember(new_root)
        return True
    try:
        plan = sf.plan_switch(old_folder, new_folder, exe=exe, other_roots=known_roots(documents))
    except sf.SwitchError as exc:
        sf.switch_log(exe, [f"Switch to {new_folder} stopped before copying: {exc}"])
        messagebox.showerror(TITLE, str(exc), parent=app)
        return False
    keep = sf.KEEP_COPIED
    if plan.clashes:
        keep = ask_about_clashes(app, plan)
        if keep is None:
            sf.switch_log(exe, [f"Switch to {new_folder} cancelled: {len(plan.clashes)} file(s) already there."])
            return False
    try:
        result = sf.apply_switch(plan, keep, log=lambda lines: sf.switch_log(exe, lines))
    except (sf.SwitchError, OSError) as exc:
        messagebox.showerror(TITLE, str(exc), parent=app)
        return False
    # Written last, with the root used before (for Copy Everything Here Now).
    previous = str(old_choice.root) if old_choice.usable and old_choice.root is not None else ""
    sf.write_choice(files, new_root, previous)
    sf.switch_log(exe, [f"Save root set to {new_root or 'Documents'}; the game now saves in {new_folder}."])
    if new_root is not None:
        remember(new_root)
    lines = [f"The game now saves in {new_folder}.",
             f"Copied and checked {len(result.copied)} file(s) from {old_folder.parent}: the saves and their "
             "backups, the patcher's files for this copy, and the earlier Save Folder Backups. The originals are "
             "still there, untouched."]
    if result.same:
        lines.append(f"{len(result.same)} file(s) were already there, identical.")
    if result.kept:
        lines.append(f"Kept {len(result.kept)} file(s) that were already in the new folder.")
    if result.backup is not None:
        lines.append(f"The older copies of the files that were already there are in {result.backup}.")
    lines += skipped_lines(plan)
    messagebox.showinfo(TITLE, "\n\n".join(lines), parent=app)
    return True


def skipped_lines(plan) -> list[str]:
    """What the copy did not enter (links, junctions, another root's backups out of reach), for the message."""
    if not plan.skipped:
        return []
    shown = "\n".join(str(p) for p in plan.skipped[:5]) + ("\n..." if len(plan.skipped) > 5 else "")
    return [f"Not copied: {len(plan.skipped)} folder(s) that are links or junctions to somewhere else, or another "
            f"save root's backups that could not be reached (all in the switch log):\n{shown}"]


def copy_now(app, exe: Path) -> bool:
    """Copy Everything Here Now: the same copy as a switch, from the copy's earlier save root to the one in use,
    without switching (for files made in the old folder later).  The same rules: the game closed, ONE question for
    files already here that differ, those backed up first, every copy verified, nothing deleted, all logged.  The
    choice file is not touched.  True when something was copied."""
    documents = sf.documents_folder()
    choice = sf.read_choice(exe)
    if not choice.usable:
        messagebox.showerror(TITLE, "This copy's save folder setting cannot be read. Choose its folder again "
                                    "first.", parent=app)
        return False
    previous = choice.previous
    if previous is None and choice.root is not None:
        previous = ""                       # chosen before the patcher recorded it: the copy used Documents
    current_base = choice.root if choice.root is not None else documents
    previous_base = (Path(previous) if previous else documents) if previous is not None else None
    if current_base is None or previous_base is None or \
            os.path.normcase(str(previous_base)) == os.path.normcase(str(current_base)):
        messagebox.showinfo(TITLE, "No earlier save folder is known for this copy, so there is nothing to copy "
                                   "here.", parent=app)
        return False
    source = previous_base / sf.LDW / sf.exe_stem(exe)
    destination = current_base / sf.LDW / sf.exe_stem(exe)
    if game_running(exe) or _folder_in_use(destination) or _folder_in_use(source):
        messagebox.showerror(TITLE, "Close the game first: files can only be copied while it is closed.",
                             parent=app)
        return False
    try:
        plan = sf.plan_switch(source, destination, exe=exe, other_roots=known_roots(documents))
    except sf.SwitchError as exc:
        sf.switch_log(exe, [f"Copy Everything Here Now from {previous_base} stopped before copying: {exc}"])
        messagebox.showerror(TITLE, str(exc).replace("the save folder was NOT changed", "nothing changed"),
                             parent=app)
        return False
    if not plan.files:
        sf.switch_log(exe, [f"Copy Everything Here Now from {previous_base}: nothing new "
                            f"({len(plan.same)} file(s) already here, identical)."])
        messagebox.showinfo(TITLE, f"Everything from {source.parent} is already here.", parent=app)
        return False
    keep = sf.KEEP_COPIED
    if plan.clashes:
        keep = ask_about_clashes(app, plan, "Cancel: copy nothing.")
        if keep is None:
            sf.switch_log(exe, [f"Copy Everything Here Now from {previous_base} cancelled: "
                                f"{len(plan.clashes)} file(s) already here."])
            return False
    try:
        result = sf.apply_switch(plan, keep, log=lambda lines: sf.switch_log(
            exe, [f"Copy Everything Here Now: {line}" for line in lines]))
    except (sf.SwitchError, OSError) as exc:
        messagebox.showerror(TITLE, str(exc).replace("The switch stopped", "The copy stopped").replace(
            "so the save folder was NOT changed: the game keeps using", "so it is not complete; the game still uses"),
            parent=app)
        return False
    lines = [f"Copied and checked {len(result.copied)} file(s) from {source.parent} into {destination.parent}. "
             "The originals are still there, untouched."]
    if result.same:
        lines.append(f"{len(result.same)} file(s) were already here, identical.")
    if result.kept:
        lines.append(f"Kept {len(result.kept)} file(s) that were already here.")
    if result.backup is not None:
        lines.append(f"The older copies of the files that were already here are in {result.backup}.")
    lines += skipped_lines(plan)
    messagebox.showinfo(TITLE, "\n\n".join(lines), parent=app)
    return True


def open_save_folder(app, exe: Path | None = None, remember: Callable[[Path], None] | None = None) -> None:
    """The window, for the patched copy `exe` (None: the player browses to one)."""
    remember = remember or (lambda root: None)
    dialog = tk.Toplevel(app)
    dialog.title(TITLE)
    dialog.transient(app)
    frame = scroll_both.scroll_window(dialog, padding=16)
    ttk.Label(
        frame,
        text=("Where this patched copy of the game saves. The folder you choose stands in for Documents: the game "
              "makes LDW\\<game name> inside it, as it does in Documents. Each patched copy has its own choice; "
              "nothing chosen means Documents, as the unpatched game. Switching copies everything this copy "
              "keeps -- its saves and their backups, the patcher's files for it, earlier Save Folder Backups -- "
              "to the new folder, checking every file; the originals stay where they are. Copy Everything Here "
              "Now copies again from the earlier folder, for files made there since. If the folder cannot "
              "be used when the "
              "game starts (a drive that is not plugged in), the game saves in Documents for that session and says "
              "so once.\n\n"
              "A OneDrive folder works too, but cloud syncing can lock a save file for a moment while it uploads."),
        wraplength=560, justify="left",
    ).pack(anchor="w")
    exe_var = tk.StringVar(value=str(exe) if exe else "")
    row = ttk.Frame(frame)
    row.pack(fill="x", pady=(12, 0))
    ttk.Label(row, text="Patched game:").pack(side="left")
    ttk.Entry(row, textvariable=exe_var, width=60).pack(side="left", padx=(6, 0), fill="x", expand=True)
    where = ttk.Label(frame, text="", wraplength=560, justify="left")

    def current() -> Path | None:
        text = exe_var.get().strip()
        path = Path(text) if text else None
        return path if path is not None and path.is_file() and path.suffix.lower() == ".exe" else None

    def refresh(*_args) -> None:
        path = current()
        where.configure(text="Saves are in: " + (describe(path, sf.documents_folder()) if path
                                                 else "(choose a patched game's .exe)"))

    def browse() -> None:
        chosen = filedialog.askopenfilename(parent=dialog, title="The patched game",
                                            filetypes=(("Games", "*.exe"),))
        if chosen:
            exe_var.set(chosen)

    def pick() -> None:
        path = current()
        if path is None:
            return
        chosen = filedialog.askdirectory(parent=dialog, title="The folder that stands in for Documents",
                                         mustexist=False)
        if chosen and change(dialog, path, chosen, remember):
            refresh()

    def default() -> None:
        path = current()
        if path is not None and change(dialog, path, None, remember):
            refresh()

    def copy_here() -> None:
        path = current()
        if path is not None and copy_now(dialog, path):
            refresh()

    def open_folder() -> None:
        path = current()
        folder = sf.save_folder_for(path) if path else None
        if folder is None:
            return
        if not folder.is_dir():
            messagebox.showinfo(TITLE, f"{folder} does not exist yet: the game makes it the first time it saves.",
                                parent=dialog)
            return
        os.startfile(folder)  # noqa: S606 -- the player's own folder, in Explorer

    ttk.Button(row, text="Browse...", command=browse).pack(side="left", padx=(6, 0))
    where.pack(anchor="w", pady=(12, 0))
    buttons = ttk.Frame(frame)
    buttons.pack(anchor="w", pady=(12, 0))
    ttk.Button(buttons, text="Change...", command=pick).pack(side="left")
    ttk.Button(buttons, text="Use Default (Documents)", command=default).pack(side="left", padx=(8, 0))
    ttk.Button(buttons, text=COPY_NOW, command=copy_here).pack(side="left", padx=(8, 0))
    ttk.Button(buttons, text="Open Save Folder", command=open_folder).pack(side="left", padx=(8, 0))
    ttk.Button(buttons, text="Close", command=dialog.destroy).pack(side="left", padx=(8, 0))
    exe_var.trace_add("write", refresh)
    refresh()
