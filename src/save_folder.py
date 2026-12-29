"""Where a game copy saves (ported from the Virtual Villagers Fun Patcher's src/vv_save_folder.py at 5f102974e;
only the names and the patcher files folder differ): the player's save root, the LDW folder and the executable's stem.

The owner, 2026-12-11: "Custom Save Folder Location for each of the games or all of them.  The default location =
Documents\\LDW\\(Game Name) but I would like players to have the ability to select their own locations."  Option (a)
(docs/wip/custom-save-folder-plan.md): the player picks, per patched copy, a folder that stands in for Documents (the
"save root"); the game keeps making LDW\\<stem> inside it.  Nothing picked = Documents, as the stock game.

The choice is one file in the patcher's files folder beside the executable, "FTFP Save Folder.txt"
(native/vvfp_save_folder/save_root.h reads the same format; "FTFP Save Folder.dll" applies it in the game):

    version=1
    folder=D:\\My Saves

The stem is the executable's name up to its FIRST dot, as the engine cuts it (strchr(name, '.') in every game's
SavePath): "Fish Tycoon 2.exe" saves in "...\\LDW\\Fish Tycoon 2", "Fish Tycoon.v2.exe" in "...\\LDW\\Fish Tycoon".

A switch copies (never moves or deletes) every file the copy keeps under its save root: see inventory and plan_switch.
"""
from __future__ import annotations

import ctypes
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import long_paths
import save_tools
import side_files

SAVE_FOLDER_DLL = "FTFP Save Folder.dll"
# The patcher files folder beside a patched executable (Fish's or Plant's): the save folder DLL, its choice file
# and its logs live there.
FILES_FOLDERS = ("Fish Tycoon Fix Patcher DLLs", "Plant Tycoon Fix Patcher DLLs")
_LONG_PREFIX = "\\\\?\\"
_LONG_UNC_PREFIX = "\\\\?\\UNC\\"


def files_folder(exe: str | os.PathLike[str]) -> Path:
    """The copy's patcher files folder: the one holding the save folder DLL, else the one there is."""
    parent = Path(exe).parent
    for name in FILES_FOLDERS:
        if (parent / name / SAVE_FOLDER_DLL).is_file():
            return parent / name
    for name in FILES_FOLDERS:
        if (parent / name).is_dir():
            return parent / name
    return parent / FILES_FOLDERS[1 if "plant" in exe_stem(exe).casefold() else 0]


def long_path(path: str | os.PathLike[str]) -> Path:
    """`path` as Windows opens it at any length (the same as the Virtual Villagers Fun Patcher's long_path)."""
    if os.name != "nt":
        return Path(path)
    text = os.fspath(path)
    if text.startswith(_LONG_PREFIX) or text.startswith("\\\\.\\"):
        return Path(text)
    text = os.path.abspath(text)
    if text.startswith("\\\\"):
        return Path(_LONG_UNC_PREFIX + text[2:])
    return Path(_LONG_PREFIX + text)

CHOICE_FILE = "FTFP Save Folder.txt"
CHOICE_VERSION = 1
# The longest save root: room under MAX_PATH for "\LDW\<stem>\<the game's and the patcher's files>"
# (native/vvfp_save_folder/save_root.h SAVE_ROOT_LIMIT is the same number).
ROOT_LIMIT = 150
LDW = "LDW"

# The save roots the player picked for any copy (the patcher window remembers them), so the tools that list every
# save folder of a game (Back Up Saves, Restore Saves, Copy Player Slot ...) find saves kept there too.
_remembered_roots: list[Path] = []


class SaveRootError(ValueError):
    """A save root the patcher will not use (the message says why, for the player)."""


@dataclass(frozen=True)
class Choice:
    """A copy's choice file.  `root` None = the default (Documents); `usable` False = a file that is there but is
    not a usable choice (the game then saves in Documents, as the stock game)."""

    root: Path | None
    usable: bool = True
    # The save root the copy used before its last switch ("" = Documents; None = not known): where Copy
    # Everything Here Now copies from.  The companion ignores this line (save_root.h skips unknown keys).
    previous: str | None = None


def exe_stem(exe: str | os.PathLike[str]) -> str:
    """The executable's name up to its first dot: the engine's save folder name."""
    name = Path(exe).name
    return name.split(".", 1)[0]


def choice_path(exe: str | os.PathLike[str]) -> Path:
    return files_folder(exe) / CHOICE_FILE


def parse_choice(data: bytes) -> Choice:
    """Read the file's bytes as native/vvfp_save_folder/save_root.h does."""
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return Choice(None, usable=False)
    version: int | None = None
    folder: str | None = None
    previous: str | None = None
    for raw in text.split("\n"):
        line = raw.rstrip("\r").lstrip(" \t")
        if not line or line.startswith(";"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            continue
        if key.casefold() == "version":
            if not value.isascii() or not value.isdigit():
                return Choice(None, usable=False)
            version = int(value)
        elif key.casefold() == "folder":
            folder = value
        elif key.casefold() == "previous":
            previous = value
    if version != CHOICE_VERSION or folder is None:
        return Choice(None, usable=False)
    if previous is not None:
        previous = previous.rstrip(" \t")
        if previous:
            try:
                previous = str(normalize_root(previous))
            except SaveRootError:
                previous = None             # not a folder: not known
    folder = folder.rstrip(" \t")
    if not folder:
        return Choice(None, previous=previous)
    try:
        return Choice(normalize_root(folder), previous=previous)
    except SaveRootError:
        return Choice(None, usable=False)


def normalize_root(folder: str | os.PathLike[str]) -> Path:
    """An absolute save root without trailing separators ("D:" becomes "D:\\"); SaveRootError otherwise."""
    text = str(folder).replace("/", "\\")
    while len(text) > 3 and text.endswith("\\") and not text.endswith(":\\"):
        text = text[:-1]
    if len(text) == 2 and text[1] == ":":
        text += "\\"
    drive = len(text) >= 3 and text[0].isascii() and text[0].isalpha() and text[1:3] == ":\\"
    share = text.startswith("\\\\") and len(text) >= 5 and text[2] not in "?."
    if not (drive or share):
        raise SaveRootError("Pick a whole folder path, such as D:\\My Saves.")
    if len(text) > ROOT_LIMIT:
        raise SaveRootError(f"That folder's path is {len(text) - ROOT_LIMIT} characters too long "
                            f"(at most {ROOT_LIMIT}).")
    bad = set('"<>|*?') | {chr(c) for c in range(32)}
    if any(ch in bad for ch in text) or ":" in text[2:]:
        raise SaveRootError("That folder's name has a character Windows does not allow in a path.")
    return Path(text)


def read_choice(exe: str | os.PathLike[str]) -> Choice:
    """The copy's choice; no file = the default."""
    try:
        data = choice_path(exe).read_bytes()
    except FileNotFoundError:
        return Choice(None)
    except OSError:
        return Choice(None, usable=False)
    if len(data) >= 4096:
        return Choice(None, usable=False)
    return parse_choice(data)


def choice_text(root: str | os.PathLike[str] | None, previous: str | None = None) -> str:
    """The file's text for `root` (None or "" = the default).  `previous`: the save root used before this one
    ("" = Documents), when known."""
    value = "" if root is None or str(root).strip() == "" else str(normalize_root(str(root).strip()))
    text = ("; The folder that stands in for Documents for this copy of the game: its saves are in\n"
            "; <folder>\\LDW\\<the game's name>.  Empty = Documents.  Set it in the Fish & Plant Tycoon Fix Patcher.\n"
            f"version={CHOICE_VERSION}\nfolder={value}\n")
    if previous is not None:
        text += f"previous={'' if not str(previous).strip() else str(normalize_root(str(previous).strip()))}\n"
    return text


def write_choice(folder: str | os.PathLike[str], root: str | os.PathLike[str] | None,
                 previous: str | None = None) -> Path:
    """Write the choice file into the patcher's files folder `folder`, atomically (a temporary file, then a
    replace), so the game never reads half a file."""
    target = long_path(Path(folder) / CHOICE_FILE)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_bytes(choice_text(root, previous).encode("utf-8"))
    os.replace(temporary, target)
    return target


def documents_folder() -> Path | None:
    """The real Documents folder, as Windows resolves it (it follows a Documents moved to OneDrive)."""
    return save_tools.documents_folder()


def save_root_for(exe: str | os.PathLike[str], documents: Path | None = None) -> Path | None:
    """The folder that stands in for Documents for this copy: its chosen root, else Documents."""
    choice = read_choice(exe)
    if choice.root is not None:
        return choice.root
    return documents if documents is not None else documents_folder()


def save_folder_for(exe: str | os.PathLike[str], documents: Path | None = None) -> Path | None:
    """<save root>\\LDW\\<stem>: where this copy's game saves."""
    root = save_root_for(exe, documents)
    return None if root is None else root / LDW / exe_stem(exe)


def remember_roots(roots) -> list[Path]:
    """Set the save roots the tools also search (the patcher window's remembered list); returns them."""
    global _remembered_roots
    found: list[Path] = []
    for root in roots or ():
        try:
            path = normalize_root(str(root))
        except (SaveRootError, TypeError):
            continue
        if all(os.path.normcase(str(path)) != os.path.normcase(str(other)) for other in found):
            found.append(path)
    _remembered_roots = found
    return list(found)


def remembered_roots() -> list[Path]:
    return list(_remembered_roots)


def ldw_folders(documents: Path | None) -> list[Path]:
    """Every LDW folder a game may save in: Documents' first, then each remembered save root's."""
    folders: list[Path] = []
    seen: set[str] = set()
    for root in ([documents] if documents is not None else []) + _remembered_roots:
        folder = root / LDW
        key = os.path.normcase(str(folder))
        if key not in seen:
            seen.add(key)
            folders.append(folder)
    return folders


# ---------------------------------------------------------------------------
# Checks made when the player picks a folder (plan section 2.2, 7)
# ---------------------------------------------------------------------------

def _ansi_spellable(path: Path) -> bool:
    """Whether the game's ANSI API can spell the folder: exactly in the ANSI code page, or as its 8.3 short name
    (the folder must exist for the second)."""
    text = str(path)
    if sys.platform != "win32":
        return text.isascii()
    kernel32 = ctypes.windll.kernel32

    def exact(value: str) -> bool:
        lost = ctypes.c_int(0)
        size = kernel32.WideCharToMultiByte(0, 0x400, value, -1, None, 0, None, ctypes.byref(lost))
        return size > 0 and not lost.value

    if exact(text):
        return True
    buffer = ctypes.create_unicode_buffer(260)
    n = kernel32.GetShortPathNameW(text, buffer, 260)
    return 0 < n < 260 and exact(buffer.value)


def _is_cloud_synced(path: Path) -> bool:
    text = os.path.normcase(str(path))
    for variable in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        value = os.environ.get(variable)
        if value and (text + "\\").startswith(os.path.normcase(value.rstrip("\\")) + "\\"):
            return True
    return any(part.casefold().startswith("onedrive") for part in path.parts[1:])


LOG_FILE = "FTFP Save Folder Log.txt"


def last_problem(exe: str | os.PathLike[str]) -> str | None:
    """The last line of the companion's log beside it (written only when the save root could not be used: at the
    game's start, or during play), or None."""
    log = long_path(files_folder(exe) / LOG_FILE)
    try:
        lines = [line for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    except OSError:
        return None
    return lines[-1] if lines else None


def check_root(root: str | os.PathLike[str], game_folders=()) -> tuple[Path, list[str]]:
    """Check a folder the player picked.  Returns the normalized root and the warnings to show; raises
    SaveRootError for a folder the patcher refuses (the message says why): one the game could not write, or one
    whose name the game's ANSI calls cannot spell with no 8.3 short name either (the owner, 2026-12-11).  A
    removable or network drive gets no warning when it is picked (if it is not connected when the game starts, the
    companion uses Documents for that session and says so once); a OneDrive folder gets the owner's one-line note.  The folder is made when missing, the
    way the game would make it, and a test file is written and removed to be sure it can be written."""
    path = normalize_root(root)
    warnings: list[str] = []
    resolved = os.path.normcase(str(path))
    if any(part.casefold() == LDW.casefold() for part in path.parts[1:]):
        raise SaveRootError("Pick the folder that holds LDW, not the LDW folder or one inside it: the game makes "
                            "LDW\\<game name> inside the folder you pick.")
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "SystemRoot"):
        value = os.environ.get(variable)
        protected = os.path.normcase(value.rstrip("\\")) if value else ""
        if protected and (resolved == protected or resolved.startswith(protected + "\\")):
            raise SaveRootError("Pick a folder outside Program Files and Windows: Windows would quietly keep the "
                                "saves somewhere else.")
    for folder in game_folders:
        game = os.path.normcase(str(Path(folder)))
        if resolved == game or resolved.startswith(game.rstrip("\\") + "\\"):
            raise SaveRootError("Pick a folder outside the game's folder: reinstalling or re-patching the game "
                                "could remove it.")
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SaveRootError(f"That folder cannot be made: {exc.strerror or exc}.") from exc
    probe = path / ".ftfp-save-folder-check.tmp"
    try:
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as exc:
        raise SaveRootError(f"The game could not save in that folder: {exc.strerror or exc}.") from exc
    if not _ansi_spellable(path):
        raise SaveRootError("The game cannot use that folder's name: the games spell folder names in your "
                            "Windows language's code page, that name has letters outside it, and the drive "
                            "keeps no short (8.3) names to use instead.  Pick another folder, or rename it.")
    if _is_cloud_synced(path):
        warnings.append("Cloud syncing (OneDrive and the like) can lock a save file for a moment while it uploads.")
    if path.parent == path:
        warnings.append("That is the top of a drive: the game's LDW folder will be made there.")
    return path, warnings


# ---------------------------------------------------------------------------
# Switching folders: everything is copied and verified (plan section 6: copy, never move)
# ---------------------------------------------------------------------------

def _digest(path: Path) -> tuple[int, str]:
    import hashlib
    h = hashlib.sha256()
    size = 0
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
            size += len(block)
    return size, h.hexdigest()


FILE_ATTRIBUTE_REPARSE_POINT = long_paths.FILE_ATTRIBUTE_REPARSE_POINT
NAME_SURROGATE = long_paths.NAME_SURROGATE


def shown_path(path: str | os.PathLike[str]) -> str:
    """A path as the player reads it, without the long-path prefix long_path adds."""
    text = os.fspath(path)
    if text.startswith(_LONG_UNC_PREFIX):
        return "\\\\" + text[len(_LONG_UNC_PREFIX):]
    return text[len(_LONG_PREFIX):] if text.startswith(_LONG_PREFIX) else text


class SwitchError(SaveRootError):
    """A switch that could not finish: the choice file must not be written, and nothing is switched."""


def is_link(path: str | os.PathLike[str]) -> bool:
    """Whether `path` leads somewhere else: a symbolic link, a directory junction (os.path.islink misses those), or
    any other reparse point whose tag is a name surrogate. A copy that entered one could leave the save folder or
    loop. Other reparse points stay ordinary folders: OneDrive's Files On-Demand folders (Documents is often one)
    hold the player's real saves. The rule is long_paths.is_link's, shared with the save tools and the patchers."""
    return long_paths.is_link(path)


def _unreadable(path: str | os.PathLike[str], exc: OSError) -> SwitchError:
    return SwitchError(f"The folder {shown_path(path)} could not be read ({exc.strerror or exc}), so nothing was "
                       "copied and the save folder was NOT changed. Check that the game is closed and that you can "
                       "open that folder, then try again.")


def files_in(folder: Path, skipped: list[Path] | None = None) -> list[Path]:
    """Every file under `folder`, relative to it. A folder that cannot be listed raises SwitchError, so a copy is
    never planned from part of the files. A link or junction is never entered: each is added to `skipped` (as the
    player reads its path) instead."""
    base = long_path(folder)
    if not base.is_dir():
        return []
    found: list[Path] = []

    def stop(exc: OSError) -> None:
        raise _unreadable(exc.filename or base, exc)

    for current, folders, files in os.walk(base, onerror=stop, followlinks=False):
        entered = []
        for name in folders:
            path = os.path.join(current, name)
            try:
                link = is_link(path)
            except OSError as exc:
                raise _unreadable(path, exc) from exc
            if not link:
                entered.append(name)
            elif skipped is not None:
                skipped.append(Path(shown_path(path)))
        folders[:] = entered
        for name in files:
            found.append(Path(current, name).relative_to(base))
    return sorted(found)


BACKUPS = "Save Folder Backups"
SWITCH_LOG = "FTFP Save Folder Switch Log.txt"
# What the save folder feature keeps in a copy's patcher files folder, carried into the new folder when the copy is
# patched again (a re-patch rebuilds the copy from the unpatched game): the player's choice, the companion's log and
# the switch log (every switch and Copy Everything Here Now).  Losing the choice would quietly send the game back to
# Documents.
CARRIED_OVER = (CHOICE_FILE, LOG_FILE, SWITCH_LOG)


def carry_over(old_copy: str | os.PathLike[str], new_copy: str | os.PathLike[str]) -> list[str]:
    """Copy CARRIED_OVER from the copy being replaced (`old_copy`, the modded folder as it is) into the one being
    built (`new_copy`), byte for byte, in the same patcher files folder; the files that were carried, relative."""
    import shutil
    carried: list[str] = []
    for folder in FILES_FOLDERS:
        for name in CARRIED_OVER:
            source = long_path(Path(old_copy) / folder / name)
            if not source.is_file():
                continue
            target = long_path(Path(new_copy) / folder / name)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            carried.append(f"{folder}\\{name}")
    return carried


KEEP_COPIED = "copied"          # the files being copied from the folder in use replace the target's
KEEP_EXISTING = "existing"      # the target's own files stay; those are not copied


def is_backup_folder(path: Path) -> bool:
    """Whether `path` is (or is inside) an LDW\\Save Folder Backups folder: never a live save folder."""
    parts = [part.casefold() for part in Path(path).parts]
    return any(a == LDW.casefold() and b == BACKUPS.casefold() for a, b in zip(parts, parts[1:]))


def backup_name_pattern(stem: str):
    """The names Save Folder Backups gives this game's backups: "<stem> <yyyy-mm-dd hh-mm>", " (n)" when taken.
    The date keeps "Fish Tycoon" from matching "Fish Tycoon - Modded"'s backups."""
    import re
    return re.compile(re.escape(stem) + r" \d{4}-\d{2}-\d{2} \d{2}-\d{2}(?: \(\d+\))?", re.IGNORECASE)


def last_dot_name(exe: str | os.PathLike[str]) -> str:
    """The executable's name up to its LAST dot: the folder a companion that cut there would have used (ported from
    the Virtual Villagers Fun Patcher; copied only when such a folder is there)."""
    return Path(exe).stem


@dataclass
class DottedCarry:
    r"""One dotted executable name's patcher data, carried from LDW\<name up to its last dot> to LDW\<name up to its
    first dot> (carry_last_dot_data). Paths in `copied`, `kept` and `skipped` are relative to the data folder."""
    exe_name: str
    source: Path                # <root>\LDW\<last-dot name>\<Game> Fix Patcher Data
    target: Path                # <root>\LDW\<first-dot name>\<Game> Fix Patcher Data
    copied: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)       # already in the target: never overwritten
    skipped: list[str] = field(default_factory=list)    # a link (junction or symbolic link): never entered
    problem: str = ""                                    # why the carry stopped ("" = it did not)

    def lines(self) -> list[str]:
        """What the patch log says about it."""
        said = [f"Earlier patcher data of \"{self.exe_name}\": {len(self.copied)} file(s) copied from "
                f"{shown_path(self.source)} to {shown_path(self.target)} (this version keeps it beside the game's saves)."]
        said += [f"  Copied: {name}" for name in self.copied]
        said += [f"  Kept (already there, not replaced): {name}" for name in self.kept]
        said += [f"  Not entered (a folder shortcut): {name}" for name in self.skipped]
        if self.problem:
            said.append(f"WARNING: {self.problem} The earlier folder is left as it was.")
        return said

    def report(self) -> dict:
        return {"exe_name": self.exe_name, "from": shown_path(self.source), "to": shown_path(self.target),
                "copied": self.copied, "kept": self.kept, "skipped": self.skipped, "problem": self.problem}


def _link_or_unreadable(path: Path) -> bool:
    """`path` is a link (or cannot be read, so it is treated as one); a missing path is not."""
    try:
        return long_paths.is_link(long_path(path))
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _short(title: str, relative: Path) -> Path:
    """Where a file of the old data folder is once the game has used it (side_files.py)."""
    game_id = "fish" if title.startswith("Fish") else "plant"
    what, space, rest = relative.name.partition(" ")
    for new, old in side_files.OLD_NAMES[game_id].items():
        if relative.name.casefold().startswith(old.casefold() + " "):
            what, space, rest = new, " ", relative.name[len(old) + 1:]
            break
    return Path(side_files.FOLDER) / relative.with_name(what + space + rest)


def carry_last_dot_data(copy_folder: str | os.PathLike[str], exe_names, title: str,
                        documents: Path | None = None) -> list[DottedCarry]:
    r"""Before this version the companions cut a dotted executable name at its LAST dot ("Fish Tycoon - Modded.v2.exe"
    kept its tanks, ornaments, slots... in LDW\Fish Tycoon - Modded.v2), while the game, and now the companions, cut
    at the FIRST dot (LDW\Fish Tycoon - Modded). For each of `exe_names` (the copy's executables, before and after the
    patch) whose two cuts differ, the patcher's own data folder, "<title> Fix Patcher Data", is COPIED from the
    last-dot folder into the first-dot one, under the save root the copy in `copy_folder` uses (its chosen folder,
    else Documents). Only that folder: the companions write nothing else there, and the last-dot folder may be
    another copy's real save folder, whose saves are its own. Never moved, the old folder is left as it is; a file
    the target already has is never replaced; a link (junction or symbolic link) is never entered (the walk of
    long_paths.files_under, and every folder from LDW down is checked). Nothing here raises: a problem is reported
    in the result's `problem`, and the patch goes on."""
    data = f"{title} Fix Patcher Data"
    done: list[DottedCarry] = []
    seen: set[str] = set()
    for name in exe_names:
        name = Path(str(name)).name
        stem, twin = exe_stem(name), last_dot_name(name)
        if not stem or not twin or twin.casefold() == stem.casefold() or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        try:
            root = save_root_for(Path(copy_folder) / name, documents)
        except OSError:
            root = None
        if root is None:
            continue
        ldw = Path(root) / LDW
        carry = DottedCarry(name, ldw / twin / data, ldw / stem / data)
        try:
            if not long_path(carry.source).is_dir():
                continue                                    # nothing was kept under the old name
            for folder in (ldw / twin, carry.source, ldw / stem, carry.target):
                if _link_or_unreadable(folder):
                    carry.skipped.append(shown_path(folder))
                    carry.problem = f"{shown_path(folder)} is a folder shortcut (or cannot be read), so nothing was copied."
                    break
            else:
                for path in long_paths.files_under(carry.source):
                    relative = path.relative_to(carry.source)
                    destination = carry.target / relative
                    # a folder between the target and the file that is a link (a missing one is made below)
                    if any(_link_or_unreadable(carry.target / Path(*relative.parts[:n]))
                           for n in range(1, len(relative.parts))):
                        carry.skipped.append(str(relative))
                    elif long_path(destination).exists() or long_path(ldw / stem / _short(title, relative)).exists():
                        carry.kept.append(str(relative))
                    else:
                        _copy_verified(path, destination)
                        carry.copied.append(str(relative))
        except OSError as exc:
            carry.problem = f"The earlier patcher data in {shown_path(carry.source)} could not all be copied ({exc})."
        done.append(carry)
    return done


def inventory(ldw: Path, stem: str, exe: str | os.PathLike[str] | None = None,
              other_ldws=(), skipped: list[Path] | None = None) -> list[tuple[Path, Path]]:
    r"""Everything the game and the patcher keep for one copy under a save root's LDW folder (the owner, 2026-12-12:
    "how about existing files and backups and everythng? i want that too!"; docs/wip/save-folder-copy-inventory.md),
    as (path relative to LDW, the file):

    * LDW\<stem>: the saves (<Game> Tycoon<n>.ldw), the game's ldwLog.txt, Plant's VSTray4.vst, the patcher's
      "Patcher" folder (every <what> <slot>.dat sidecar and the Unicode.ini marker; side_files.py),
      Back Up Saves' Backups folder, and anything else in it;
    * LDW\<the exe's name up to its last dot>, when that is another folder;
    * LDW\Save Folder Backups\<stem> <date time>: the backups earlier switches made, from this LDW and from
      `other_ldws` (Documents' and every remembered root's), each name once.

    Nothing outside LDW depends on the save root: the patcher files folder (settings, logs, the choice file) sits
    beside the executable and stays as it is.

    A folder that cannot be read raises SwitchError (files_in). Links and junctions are not entered but added to
    `skipped`, and so is the Save Folder Backups folder of another known root that cannot be reached (a drive that is
    not plugged in): that root is not the one in use."""
    ldw = Path(ldw)
    folders = [stem]
    if exe is not None:
        twin = last_dot_name(exe)
        if twin and twin.casefold() != stem.casefold():
            folders.append(twin)
    found: list[tuple[Path, Path]] = []
    seen: set[str] = set()

    def add(relative: Path, path: Path) -> None:
        key = os.path.normcase(str(relative))
        if key not in seen:
            seen.add(key)
            found.append((relative, path))

    for folder in folders:
        for relative in files_in(ldw / folder, skipped):
            add(Path(folder) / relative, ldw / folder / relative)
    pattern = backup_name_pattern(stem)
    roots: list[Path] = []
    for candidate in (ldw, *[Path(p) for p in other_ldws]):
        if os.path.normcase(str(candidate)) not in {os.path.normcase(str(r)) for r in roots}:
            roots.append(candidate)
    for root in roots:
        backups = long_path(root / BACKUPS)
        try:
            entries = list(backups.iterdir())
        except FileNotFoundError:
            continue
        except OSError as exc:
            if os.path.normcase(str(root)) == os.path.normcase(str(ldw)):
                raise _unreadable(backups, exc) from exc
            if skipped is not None:                 # another known root, out of reach: not the folder in use
                skipped.append(Path(shown_path(backups)))
            continue
        names = []
        for entry in entries:
            try:
                if not entry.is_dir() or not pattern.fullmatch(entry.name):
                    continue
                if is_link(entry):
                    if skipped is not None:
                        skipped.append(Path(shown_path(entry)))
                    continue
            except OSError as exc:
                raise _unreadable(entry, exc) from exc
            names.append(entry.name)
        for name in sorted(names):
            for relative in files_in(root / BACKUPS / name, skipped):
                add(Path(BACKUPS) / name / relative, root / BACKUPS / name / relative)
    return found


@dataclass
class SwitchPlan:
    r"""Moving a copy from the save root in use to another one: every file the game and the patcher keep for it
    (inventory), and which of them the target already holds.  Every path in `files`, `clashes` and `same` is
    relative to the new LDW folder (`destination.parent`), in the same layout as under the old one."""
    source: Path                # the folder in use: <root>\LDW\<stem>
    destination: Path           # the new one: <new root>\LDW\<stem>
    files: list[Path]           # what is copied (or, for a clash kept, left)
    clashes: list[Path]         # the target already holds a different file of that name
    backup: Path                # <new root>\LDW\Save Folder Backups\<stem> <yyyy-mm-dd hh-mm>
    origins: dict[str, Path] = field(default_factory=dict)     # normcase(relative) -> the file copied
    same: list[Path] = field(default_factory=list)              # the target already holds an identical copy
    skipped: list[Path] = field(default_factory=list)           # links, junctions, out-of-reach backups (as shown)

    def origin(self, relative: Path) -> Path:
        return self.origins[os.path.normcase(str(relative))]

    @property
    def target(self) -> Path:
        return self.destination.parent


@dataclass
class SwitchResult:
    copied: list[Path]
    kept: list[Path]            # the target's own files, kept (KEEP_EXISTING)
    backed_up: list[Path]       # the target's files of the same name, copied to `backup` first
    backup: Path | None
    same: list[Path] = field(default_factory=list)   # already there, identical: nothing to do


def _stamp(now) -> str:
    return now.strftime("%Y-%m-%d %H-%M")


def plan_switch(source: Path, destination: Path, now=None, exe: str | os.PathLike[str] | None = None,
                other_roots=()) -> SwitchPlan:
    r"""Everything the copy keeps is copied to the new save root (the owner, 2026-12-11: "anything that normally goes
    in the default saves folder gets copied to the "custom" one", and 2026-12-12: "how about existing files and
    backups and everythng? i want that too!"): see inventory.  `source` and `destination` are <root>\LDW\<stem>;
    `exe` names the copy (for the last-dot folder); `other_roots`: more save roots (Documents, the remembered ones)
    whose Save Folder Backups of this game come too.  A file the target already holds, identical, is skipped.
    A folder that cannot be read raises SwitchError before anything is written; links and junctions are listed in
    `skipped`, never entered."""
    import datetime
    now = now or datetime.datetime.now()
    source, destination = Path(source), Path(destination)
    stem = destination.name
    skipped: list[Path] = []
    found = inventory(source.parent, stem, exe, [Path(r) / LDW for r in other_roots], skipped)
    target = destination.parent
    files: list[Path] = []
    clashes: list[Path] = []
    same: list[Path] = []
    origins: dict[str, Path] = {}
    for relative, path in found:
        origins[os.path.normcase(str(relative))] = path
        there = long_path(target / relative)
        if not there.exists():
            files.append(relative)
        elif there.is_file() and _digest(long_path(path)) == _digest(there):
            same.append(relative)
        else:
            files.append(relative)
            clashes.append(relative)
    planned = {os.path.normcase(str(relative.parts[1])) for relative in files
               if len(relative.parts) > 2 and relative.parts[0] == BACKUPS}
    backups = target / BACKUPS
    backup = backups / f"{stem} {_stamp(now)}"
    n = 2
    while long_path(backup).exists() or os.path.normcase(backup.name) in planned:
        backup = backups / f"{stem} {_stamp(now)} ({n})"
        n += 1
    return SwitchPlan(source, destination, files, clashes, backup, origins, same, skipped)


def _when(path: Path) -> str:
    import datetime
    try:
        return datetime.datetime.fromtimestamp(long_path(path).stat().st_mtime).strftime(
            "%Y-%m-%d %H:%M")
    except (OSError, ValueError, OverflowError):
        return "date unknown"


def clash_lines(plan: SwitchPlan, limit: int = 12) -> list[str]:
    """The files the target already holds, grouped by what they are (a file of the save folder, or a folder of
    files: one of the save folder's, the last-dot folder, Save Folder Backups), with the dates of both copies where
    they can be read."""
    stem = plan.destination.name.casefold()
    groups: dict[str, list[Path]] = {}
    for relative in plan.clashes:
        parts = relative.parts[1:] if relative.parts[0].casefold() == stem else relative.parts
        key = parts[0] if len(parts) > 1 else str(Path(*parts))
        groups.setdefault(key, []).append(relative)
    lines = []
    for key, members in groups.items():
        shown = members[0].parts[1:] if members[0].parts[0].casefold() == stem else members[0].parts
        if len(members) == 1 and str(Path(*shown)) == key:
            lines.append(f"{key}: being copied {_when(plan.origin(members[0]))}, "
                         f"already there {_when(plan.target / members[0])}")
        else:
            lines.append(f"{key}\\ ({len(members)} file{'s' if len(members) != 1 else ''})")
    if len(lines) > limit:
        lines = lines[:limit] + [f"...and {len(lines) - limit} more"]
    return lines


def _copy_verified(source: Path, destination: Path) -> None:
    """Copy one file through a temporary file beside the destination, then replace; the copy's size and SHA-256
    must match the source's."""
    import shutil
    source = long_path(source)
    destination = long_path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".ftfp-copy.tmp")
    try:
        shutil.copy2(source, temporary)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()          # only ever our own half-written temporary file
    if _digest(source) != _digest(destination):
        raise OSError(f"the copy does not match the original ({destination.name})")


def switch_log(exe: str | os.PathLike[str], lines: list[str]) -> None:
    """Append to the copy's switch log in its patcher files folder (every switch, what was copied and kept)."""
    import datetime
    log = long_path(files_folder(exe) / SWITCH_LOG)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8", newline="\r\n") as handle:
            for line in lines:
                handle.write(f"{stamp}  {line}\n")
    except OSError:
        pass


def apply_switch(plan: SwitchPlan, keep: str = KEEP_COPIED, log=None) -> SwitchResult:
    """Copy the folder in use to the new one (the owner's "Ask each time", 2026-12-11):

    1. The target's files of the same name are first copied to `plan.backup` and verified (size and SHA-256).
    2. Every file is copied and verified; a file of the same name is replaced (KEEP_COPIED) or left as it is
       (KEEP_EXISTING).
    3. Only when everything verified may the caller write the choice file.  Any failure raises SwitchError naming
       what failed; the caller then writes nothing, so the game keeps the folder in use.

    Nothing is ever deleted: the folder in use is only read, and a replaced file's older copy is in the backup."""
    if keep not in (KEEP_COPIED, KEEP_EXISTING):
        raise ValueError(keep)
    log = log if log is not None else (lambda lines: None)
    log([f"Copy: {plan.source.parent} -> {plan.target}: {len(plan.files)} file(s) to copy, {len(plan.same)} "
         f"already there and identical, {len(plan.clashes)} already there and different "
         f"({'replaced by the copied ones' if keep == KEEP_COPIED else 'kept'})."])
    if plan.skipped:
        log([f"Not entered (a link, a junction, or another root's backups out of reach): {path}"
             for path in plan.skipped])
    failed: list[str] = []
    backed_up: list[Path] = []
    for relative in plan.clashes:
        try:
            _copy_verified(plan.target / relative, plan.backup / relative)
            backed_up.append(relative)
        except OSError as exc:
            failed.append(f"{relative} (backup: {exc.strerror or exc})")
    if failed:
        log([f"Switch stopped: the backup of {len(failed)} file(s) failed: " + "; ".join(failed)])
        raise SwitchError(_failure("backing up the files already in the new folder", failed, plan))
    if backed_up:
        log([f"Backed up {len(backed_up)} file(s) of the new folder to {plan.backup}."])
    clashes = {os.path.normcase(str(p)) for p in plan.clashes}
    copied: list[Path] = []
    kept: list[Path] = []
    for relative in plan.files:
        if os.path.normcase(str(relative)) in clashes and keep == KEEP_EXISTING:
            kept.append(relative)
            continue
        try:
            _copy_verified(plan.origin(relative), plan.target / relative)
            copied.append(relative)
        except OSError as exc:
            failed.append(f"{relative} ({exc.strerror or exc})")
    if failed:
        log([f"Switch stopped: {len(failed)} file(s) failed to copy: " + "; ".join(failed)])
        raise SwitchError(_failure("copying", failed, plan))
    log([f"Copied and verified {len(copied)} file(s); kept {len(kept)} already there; {len(plan.same)} were "
         "already there and identical."])
    return SwitchResult(copied, kept, backed_up, plan.backup if backed_up else None, list(plan.same))


def _failure(what: str, failed: list[str], plan: SwitchPlan) -> str:
    shown = "\n".join(failed[:8]) + ("\n..." if len(failed) > 8 else "")
    return (f"The switch stopped while {what}, so the save folder was NOT changed: the game keeps using "
            f"{plan.source}.\n\n{shown}\n\nThe originals are untouched."
            + (f" The older copies of the files already in the new folder are in {plan.backup}."
               if long_path(plan.backup).exists() else ""))
