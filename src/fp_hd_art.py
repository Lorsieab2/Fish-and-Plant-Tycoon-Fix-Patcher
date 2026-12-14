"""Fish Tycoon's and Plant Tycoon's side of installing the HD art (docs/wip/hd-renderer-port-plan.md, section 5).

package_hd_art.py is VV's shared packager, copied byte for byte from the Virtual Villagers Fun Patcher
(feat/hd-shadow-renderer-vv1, 94ebfaa). This module gives it what is FP's own, without changing it:

* The art: assets/hd_art/<ft|pt>/<k>x (listing.json and the PNGs, from the HD art pipeline).
* Where it goes: "<Game> Tycoon Fix Patcher DLLs\\HD Art\\<k>x" in the game copy, beside Sharp Picture.dll, which
  will hold the HD renderer. The chosen scale's folder is made fresh, the other scale's is removed, and Disabled (0)
  removes both.
* The sources the source check reads:
  - "Images/<name>": the game's own picture. A loose file in the copy's Images folder wins, as in the game's loader.
    Otherwise Fish Tycoon reads it from Assets\\ft.dat, a plain zip, so the member's bytes are taken from there.
    index.txt's FNV is then of those bytes, the ones the loader hands SDL.
  - "ftfp/Images/<name>" / "ptfp/Images/<name>": the patcher's own picture, which the patch has put in the copy's
    Images folder. It is checked as the file the game will load there.
* Blue Dead (the main PC, 2026-12-12): with "Dead fish and brown/dead plant parts are colored blue" on, the dead sheets
  are left out of index.txt. The game then draws them from their own tinted pixels, so dead fish and plants keep
  their color. The rule is Blue Dead's own (native/ftfp_blue_dead_*): Fish's names ending "dead_Grid.png", Plant's
  ending "_dead.png", in any case.

Standard library only, like package_hd_art's install.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import package_hd_art  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "hd_art"
CODE = {"fish": "ft", "plant": "pt"}
PREFIX = {"fish": "ftfp", "plant": "ptfp"}
FILES_FOLDER = {"fish": "Fish Tycoon Fix Patcher DLLs", "plant": "Plant Tycoon Fix Patcher DLLs"}
HD_FOLDER = "HD Art"
SCALES = (2, 4)
DEAD_SUFFIX = {"fish": "dead_grid.png", "plant": "_dead.png"}
FT_DAT = ("Assets", "ft.dat")


def art_folder(game: str, scale: int) -> Path:
    """The repository's art for one game and scale."""
    if game not in CODE or scale not in SCALES:
        raise ValueError(f"no HD art for {game} at {scale}x")
    return ART / CODE[game] / f"{scale}x"


def release_label(game: str, scale: int) -> str:
    """One game's HD art at one scale on the release page, "Fish HD Art 2x": its own ZIP, beside the patcher's,
    because GitHub refuses a release asset of 2 GiB or more and both games' art is about 2.4 GiB
    (scripts/build_release.py). Its files sit at assets/hd_art/<ft|pt>/<k>x, so it unzips into the patcher's folder."""
    if game not in CODE or scale not in SCALES:
        raise ValueError(f"no HD art for {game} at {scale}x")
    return f"{game.title()} HD Art {scale}x"


def missing_scales(game: str) -> list[int]:
    """The scales whose art is not in this patcher's folder (its HD art ZIP not unzipped here yet)."""
    return [s for s in SCALES if not (art_folder(game, s) / "listing.json").is_file()]


def missing_note(game: str) -> str:
    """The Upscaling tab's line about the HD art ZIPs this patcher's folder lacks ("" when it has every scale)."""
    missing = missing_scales(game)
    if not missing:
        return ""
    names = " and ".join(f'"{release_label(game, s)}"' for s in missing)
    scales = " and ".join(f"{s}x" for s in missing)
    return (f"{scales} not downloaded yet: get {names} from the release page, unzip it into this patcher's folder "
            f"(the one with the Launch .bat file), then start the patcher again. Without it, that scale draws the "
            f"game's own pictures.")


def hd_folder(game: str, game_folder: Path, scale: int) -> Path:
    """The game copy's folder for one scale's art, beside the renderer's DLL."""
    return Path(game_folder) / FILES_FOLDER[game] / HD_FOLDER / f"{scale}x"


def dead_sheets(game: str, listing: dict) -> set[str]:
    """The lower-case names (as index.txt names pictures) of the sheets Blue Dead tints."""
    names = {e["source"].rsplit("/", 1)[-1].lower() for e in listing["pictures"]}
    return {n for n in names if n.endswith(DEAD_SUFFIX[game])}


def _loose(game_folder: Path, name: str) -> Path | None:
    images = Path(game_folder) / "Images"
    path = images / name
    if path.is_file():
        return path
    if images.is_dir():       # the game's file system ignores case; a copy on another one may not
        low = name.lower()
        return next((p for p in images.iterdir() if p.name.lower() == low and p.is_file()), None)
    return None


def sources(game: str, listing: dict, game_folder: Path, work: Path) -> dict[str, str]:
    """package_hd_art.install's extra_sources: each listing key whose game picture is not the plain file
    <game folder>/<key> -> the file holding its bytes. Fish's ft.dat members are written into `work`."""
    game_folder, work = Path(game_folder), Path(work)
    out: dict[str, str] = {}
    members: dict[str, str] | None = None
    archive = None
    try:
        for e in listing["pictures"]:
            key = e["source"]
            folder, _, name = key.rpartition("/")
            if folder == f"{PREFIX[game]}/Images":
                found = _loose(game_folder, name)
                if found is not None:
                    out[key] = str(found)
            elif folder == "Images":
                found = _loose(game_folder, name)
                if found is not None:
                    out[key] = str(found)
                    continue
                if game != "fish":
                    continue
                if members is None:
                    dat = game_folder.joinpath(*FT_DAT)
                    members = {}
                    if dat.is_file():
                        archive = zipfile.ZipFile(dat)
                        for m in archive.namelist():
                            if not m.endswith("/") and not m.startswith("__MACOSX/"):
                                members.setdefault(m.rsplit("/", 1)[-1].lower(), m)
                member = members.get(name.lower())
                if member is not None:
                    target = work / "ft.dat" / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(member))
                    out[key] = str(target)
    finally:
        if archive is not None:
            archive.close()
    return out


def _leave_out(dest: Path, names: set[str]) -> list[str]:
    """Takes these pictures (and their glyph and tile lines) out of an installed index.txt and deletes their files.
    Returns the names taken out."""
    index = dest / "index.txt"
    kept, dropped, drop = [], [], False
    for line in index.read_text(encoding="ascii").splitlines():
        fields = line.split("\t")
        if fields[0] == "P":
            drop = fields[1] in names
            if drop:
                dropped.append(fields[1])
                if fields[2] != "*":
                    (dest / fields[2]).unlink(missing_ok=True)
        elif drop and fields[0] == "T":
            (dest / fields[7]).unlink(missing_ok=True)
        if not drop:
            kept.append(line)
    index.write_text("\n".join(kept) + "\n", encoding="ascii", newline="\n")
    return dropped


def install(game: str, scale: int, game_folder: Path, blue_dead: bool = False, art: Path | None = None) -> dict:
    """Installs one scale's HD art into the game copy (scale 0: removes both scales' folders, HD Disabled).
    Returns package_hd_art.install's result (None when Disabled), plus "blue_dead_left_out"."""
    game_folder = Path(game_folder)
    for s in SCALES:
        if s != scale:
            shutil.rmtree(hd_folder(game, game_folder, s), ignore_errors=True)
    if scale == 0:
        return {"scale": 0, "pictures": 0, "left_out": [], "damaged": [], "blue_dead_left_out": []}
    art = Path(art) if art is not None else art_folder(game, scale)
    listing = package_hd_art.read_listing(art)
    dest = hd_folder(game, game_folder, scale)
    with tempfile.TemporaryDirectory() as work:
        result = package_hd_art.install(art, game_folder, dest, sources(game, listing, game_folder, Path(work)))
    result["blue_dead_left_out"] = _leave_out(dest, dead_sheets(game, listing)) if blue_dead else []
    result["pictures"] -= len(result["blue_dead_left_out"])
    return result


if __name__ == "__main__":
    if len(sys.argv) in (4, 5) and sys.argv[1] in CODE:
        print(json.dumps(install(sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]),
                                 len(sys.argv) == 5 and sys.argv[4] == "blue-dead")))
    else:
        raise SystemExit("python fp_hd_art.py fish|plant 0|2|4 <game copy> [blue-dead]")
