"""Paths past Windows' 260-character limit (MAX_PATH).

A modded copy is staged beside the chosen location and a save backup nests
inside its save folder ("...\\Backups\\Backup <date> (before restore) (in
progress)\\<Game> Fix Patcher Data\\..."), so with a deep location or a long
user name a full path can pass 260 characters, where plain Windows file calls
fail with "path too long". The extended-length form ("\\\\?\\C:\\..." or
"\\\\?\\UNC\\server\\share\\...") lifts that limit to about 32,000 characters,
so every file operation of the patcher and its save tools goes through it.
Paths shown to the player or written to logs stay in the plain form.
"""

from __future__ import annotations

import os
from pathlib import Path

_PREFIX = "\\\\?\\"
_UNC_PREFIX = "\\\\?\\UNC\\"


def extended(path: str | os.PathLike) -> Path:
    """The extended-length form of ``path`` on Windows (absolute, normalised); unchanged elsewhere."""
    if os.name != "nt":
        return Path(path)
    text = os.fspath(path)
    if text.startswith(_PREFIX):
        return Path(text)
    text = os.path.abspath(text)
    if text.startswith("\\\\"):
        return Path(_UNC_PREFIX + text[2:])
    return Path(_PREFIX + text)


def plain(path: str | os.PathLike) -> Path:
    """``path`` without the extended-length prefix, as the player knows it."""
    text = os.fspath(path)
    if text.startswith(_UNC_PREFIX):
        return Path("\\\\" + text[len(_UNC_PREFIX):])
    if text.startswith(_PREFIX):
        return Path(text[len(_PREFIX):])
    return Path(text)


# ---- links (symbolic links, junctions) -------------------------------------------------------------------------------
# Python's own walks enter junctions: on Python 3.13 and 3.14, Path.rglob, os.walk(followlinks=False) and
# shutil.copytree all go through a directory junction (os.path.islink misses it). A walk whose files are then moved,
# renamed or deleted must never do that: a junction inside a save folder could lead it into any folder on the PC.

FILE_ATTRIBUTE_REPARSE_POINT = 0x400
NAME_SURROGATE = 0x20000000     # a reparse tag that names another place: junctions, symbolic links (ntifs.h)


def is_link(path: str | os.PathLike | os.DirEntry) -> bool:
    """Whether ``path`` (a path or an os.DirEntry) leads somewhere else: a symbolic link, a directory junction, or any
    other reparse point whose tag is a name surrogate. Other reparse points are ordinary folders and files: OneDrive's
    Files On-Demand ones (Documents is often one) hold the player's real saves. Read without following the link; a
    path that cannot be read raises OSError."""
    if isinstance(path, os.DirEntry):
        if path.is_symlink():
            return True
        st = path.stat(follow_symlinks=False)
    else:
        st = os.stat(extended(path), follow_symlinks=False)
        if os.path.islink(extended(path)):
            return True
    attributes = getattr(st, "st_file_attributes", 0)
    return bool(attributes & FILE_ATTRIBUTE_REPARSE_POINT) and bool(getattr(st, "st_reparse_tag", 0) & NAME_SURROGATE)


def inside_link(path: str | os.PathLike, root: str | os.PathLike) -> bool:
    """Whether ``path`` or any folder between ``root`` (not included) and it is a link: a file reached through a
    junction is not the save folder's own. False for a path outside ``root``; a part that cannot be read counts as a
    link."""
    path, root = Path(path), Path(root)
    try:
        relative = path.relative_to(root)
    except ValueError:
        return False
    here = root
    for part in relative.parts:
        here = here / part
        try:
            if is_link(here):
                return True
        except OSError:
            return True
    return False


def files_under(folder: str | os.PathLike) -> list[Path]:
    """Every file under ``folder``, as ``folder / relative``, sorted: a link (to a folder or a file) is never entered
    or listed, so every file is the folder's own. A folder that cannot be listed is left out, as Path.rglob does."""
    folder = Path(folder)
    found: list[Path] = []

    def walk(real: Path, shown: Path) -> None:
        try:
            entries = sorted(os.scandir(real), key=lambda e: e.name.casefold())
        except OSError:
            return
        for entry in entries:
            try:
                if is_link(entry):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    walk(real / entry.name, shown / entry.name)
                elif entry.is_file(follow_symlinks=False):
                    found.append(shown / entry.name)
            except OSError:
                continue

    if extended(folder).is_dir():
        walk(extended(folder), folder)
    return found


def _within(inner: str, outer: str) -> bool:
    inner, outer = os.path.normcase(inner).rstrip("\\/"), os.path.normcase(outer).rstrip("\\/")
    return inner == outer or inner.startswith(outer + os.sep)


def copy_loop(source: str | os.PathLike, target: str | os.PathLike) -> str | None:
    """Why copying ``source`` to ``target`` with shutil.copytree (which follows every link) would never end, or None.
    The copy still goes THROUGH links (a game folder may keep part of itself elsewhere; leaving that out would quietly
    give a broken copy), so only a loop is refused: a link that leads to a folder holding it (the source, or any
    folder above), or a ``target`` inside a folder the copy reads (through a link too). Links are found without being
    followed; each linked folder is looked at once."""
    target_real = os.path.realpath(extended(target))
    seen: set[str] = set()

    def visit(folder: Path, real: str, holding: list[str]) -> str | None:
        if _within(target_real, real):
            return (f"the modded copy's folder {plain(target)} would be inside {plain(folder)}, which the copy reads, "
                    "so the copy would never end")
        key = os.path.normcase(real)
        if key in seen:
            return None
        seen.add(key)
        try:
            entries = sorted(os.scandir(extended(folder)), key=lambda e: e.name.casefold())
        except OSError:
            return None                     # copytree reports a folder it cannot read itself
        for entry in entries:
            child = folder / entry.name
            try:
                if not entry.is_dir(follow_symlinks=True):
                    continue
                link = is_link(entry)
            except OSError:
                continue
            child_real = os.path.realpath(extended(child)) if link else os.path.join(real, entry.name)
            if link and any(_within(above, child_real) for above in holding):
                return (f"{plain(child)} is a link to {plain(child_real)}, which holds it, so the copy would never "
                        "end")
            reason = visit(child, child_real, holding + [child_real])
            if reason:
                return reason
        return None

    source_real = os.path.realpath(extended(source))
    return visit(Path(plain(source)), source_real, [source_real])
