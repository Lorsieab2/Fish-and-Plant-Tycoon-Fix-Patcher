"""Patching again is faster: the HD art an earlier patch installed is reused when nothing it is made from changed.

The owner (via VV): "Patching again to change settings must be fast and redo only what changed". A re-patch still
builds the whole modded copy afresh (the game copied, the executable patched, every companion file installed and
checked); only the HD art, most of a re-patch's time (installing 4x art checks and indexes hundreds of pictures:
about 12 seconds a game), can be taken from the copy being replaced instead, and only when the result is certain to
be byte for byte what installing it again would write:

* the inputs' fingerprint is the same: the game, the scale, Blue Dead / Red Dead, the art folder's every byte, every
  place in the staged copy the install can read a game picture from (every file in its Images folder, Fish's whole
  ft.dat, and the file at any other listed picture's path: more than the install reads, never less), the code that
  installs it (this file, fp_hd_art.py, package_hd_art.py, fish_patcher.py) and the Pillow and zlib versions that
  write its split pictures;
* the earlier copy recorded that fingerprint, and the size and SHA-256 of every file it installed, in its marker file
  (".fish_tycoon_bug_fix_output.json" / ".plant_tycoon_fix_output.json", rewritten by every patch);
* each file is checked as it is copied into the new copy: its size and SHA-256 those recorded.

Anything else -- no record, another version, other inputs, a file changed, added or removed by hand, a folder
shortcut, a copy that fails -- installs the art in full, as a first patch does. The record is written by every
patch, a full one too, so a fresh patch and a re-patch leave the same files.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import zlib

import fp_hd_art
import long_paths
import package_hd_art

VERSION = 1
STATE_KEY = "hd_art_install"
MARKERS = {"fish": ".fish_tycoon_bug_fix_output.json", "plant": ".plant_tycoon_fix_output.json"}
CODE = ("fast_repatch.py", "fp_hd_art.py", "package_hd_art.py", "fish_patcher.py")
# fp_hd_art.install's result fields the patchers read (fish_patcher.install_hd_art), with their types
RESULT_FIELDS = {"scale": int, "pictures": int, "left_out": list, "damaged": list, "blue_dead_left_out": list}


class LinkedInput(ValueError):
    """An input of the HD art is a link (junction or symbolic link): the install follows it, the record would not."""


def _refuse_links(root: Path) -> None:
    """Raises LinkedInput when `root` or anything under it is a link; the walk never enters one."""
    root = Path(root)
    if long_paths.is_link(root):
        raise LinkedInput(str(root))
    for here, folders, files in os.walk(long_paths.extended(root), followlinks=False):
        for name in folders + files:
            if long_paths.is_link(Path(here) / name):
                raise LinkedInput(str(Path(here) / name))
_SRC = Path(__file__).resolve().parent


def _file_sha256(path: Path, copy_to: Path | None = None) -> str:
    """The file's SHA-256; with `copy_to`, its bytes are written there as they are read."""
    digest = hashlib.sha256()
    with open(long_paths.extended(path), "rb") as handle:
        out = open(long_paths.extended(copy_to), "wb") if copy_to is not None else None
        try:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
                if out is not None:
                    out.write(block)
        finally:
            if out is not None:
                out.close()
    return digest.hexdigest()


def record(folder: Path) -> dict[str, list]:
    """{relative path (with "/"): [size, SHA-256]} of every file in `folder` (a link is never entered or listed)."""
    folder = Path(folder)
    return {path.relative_to(folder).as_posix(): [path.stat().st_size, _file_sha256(path)]
            for path in long_paths.files_under(folder)}


def fingerprint(which: str, scale: int, staging: Path, art: Path, blue_dead: bool) -> str:
    """Everything the installed HD art is made from (see the module's text), as one SHA-256."""
    try:
        import PIL
        pillow = PIL.__version__
    except ImportError:
        pillow = ""
    digest = hashlib.sha256()

    def feed(*values) -> None:
        digest.update(json.dumps(values).encode("utf-8") + b"\n")

    feed("v", VERSION, which, int(scale), bool(blue_dead), pillow, zlib.ZLIB_RUNTIME_VERSION)
    for name in CODE:
        feed("code", name, _file_sha256(_SRC / name))
    art = Path(art)
    staging = Path(staging)
    # The install follows links and record() never enters one, so a link among the inputs could change unseen:
    # any link there (raised as LinkedInput, a ValueError) means no fingerprint, so a full install.
    _refuse_links(art)
    for relative, (size, sha) in sorted(record(art).items()):
        feed("art", relative, size, sha)
    images = staging / "Images"           # where fp_hd_art.sources looks first, as the game does
    if long_paths.is_link(images):
        raise LinkedInput(str(images))
    if images.is_dir():
        for path in sorted(images.iterdir(), key=lambda p: p.name):
            if long_paths.is_link(path):
                raise LinkedInput(str(path))
            if path.is_file():
                feed("images", path.name, _file_sha256(path))
    dat = staging.joinpath(*fp_hd_art.FT_DAT)
    if dat.exists() and (long_paths.inside_link(dat, staging) or long_paths.is_link(dat)):
        raise LinkedInput(str(dat))
    feed("ft.dat", _file_sha256(dat) if which == "fish" and dat.is_file() else None)
    for entry in package_hd_art.read_listing(art)["pictures"]:
        key = entry["source"]
        # a top-level "Images/<name>" is covered by the Images loop above; anything else (another folder, or a
        # subfolder of Images, which fp_hd_art.sources reads at its own path) is hashed here
        if not (key.startswith("Images/") and key.count("/") == 1):
            source = staging.joinpath(*key.split("/"))
            if source.exists() and (long_paths.inside_link(source, staging) or long_paths.is_link(source)):
                raise LinkedInput(str(source))
            feed("picture", key, _file_sha256(source) if source.is_file() else None)
    return digest.hexdigest()


def earlier_state(which: str, previous: Path | None) -> dict | None:
    """The record the copy being replaced keeps in its marker file, or None."""
    if previous is None:
        return None
    try:
        marker = json.loads((long_paths.extended(previous) / MARKERS[which]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    state = marker.get(STATE_KEY) if isinstance(marker, dict) else None
    if (not isinstance(state, dict) or state.get("version") != VERSION or not isinstance(state.get("files"), dict)
            or not isinstance(state.get("result"), dict) or not isinstance(state.get("fingerprint"), str)):
        return None
    result = state["result"]
    for key, kind in RESULT_FIELDS.items():        # what the patchers read from it: a broken record installs in full
        if not isinstance(result.get(key), kind) or isinstance(result.get(key), bool):
            return None
    for value in state["files"].values():           # [size, SHA-256] each
        if (not isinstance(value, list) or len(value) != 2 or not isinstance(value[0], int)
                or isinstance(value[0], bool) or not isinstance(value[1], str)):
            return None
    return state


def _reuse(old: Path, new: Path, files: dict) -> bool:
    """Copies the recorded files from `old` to `new`; False unless each one is the size and SHA-256 recorded."""
    try:
        if not long_paths.extended(old).is_dir() or long_paths.is_link(old) or not files:
            return False
        old_root, new_root = os.path.abspath(old), os.path.abspath(new)
        for relative in files:
            parts = relative.split("/")
            # only plain names: no "", ".", "..", drive ("C:"), root or backslash, so nothing outside the two
            # HD folders is ever read or written (a hand-edited marker could name any file)
            if any(part in ("", ".", "..") or "\\" in part or ":" in part for part in parts):
                return False
            source, target = old.joinpath(*parts), new.joinpath(*parts)
            if (os.path.commonpath([old_root, os.path.abspath(source)]) != old_root
                    or os.path.commonpath([new_root, os.path.abspath(target)]) != new_root):
                return False
            if long_paths.inside_link(source, old):
                return False
            size, sha = files[relative]
            long_paths.extended(target.parent).mkdir(parents=True, exist_ok=True)
            if _file_sha256(source, copy_to=target) != sha or target.stat().st_size != size:
                return False
        return True
    except (OSError, TypeError, ValueError):
        return False


def install_hd(which: str, scale: int, staging: Path, blue_dead: bool, art: Path, previous: Path | None = None,
               state: dict | None = None) -> dict:
    """fp_hd_art.install's result for this scale, from the copy being replaced (`previous`) when its record shows the
    same inputs and its files are still exactly the ones it recorded, else from a full install. `state` (when given)
    is filled with the record to keep in the new copy's marker file, and "reused"."""
    staging = Path(staging)
    try:
        made_from = fingerprint(which, scale, staging, art, blue_dead)
    except (OSError, ValueError, KeyError, TypeError):  # unreadable: installed in full, and nothing for next time
        made_from = None
    earlier = earlier_state(which, previous)
    dest = fp_hd_art.hd_folder(which, staging, scale)
    done = None
    if earlier is not None and made_from is not None and earlier["fingerprint"] == made_from:
        for other in fp_hd_art.SCALES:                          # as fp_hd_art.install: no other scale stays
            if other != scale:
                shutil.rmtree(fp_hd_art.hd_folder(which, staging, other), ignore_errors=True)
        shutil.rmtree(dest, ignore_errors=True)
        if _reuse(fp_hd_art.hd_folder(which, Path(previous), scale), dest, earlier["files"]):
            done, files = dict(earlier["result"]), earlier["files"]
        else:
            shutil.rmtree(dest, ignore_errors=True)
    reused = done is not None
    if not reused:
        done = fp_hd_art.install(which, scale, staging, blue_dead=blue_dead, art=art)
        files = record(dest)
    if state is not None:
        state.clear()
        state.update({"version": VERSION, "fingerprint": made_from, "files": files,
                      "result": json.loads(json.dumps(done)), "reused": reused})
    return done
