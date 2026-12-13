"""Fish Tycoon and Plant Tycoon: which pictures each game shows and how each is cut, for hd_art_build.

Shared by ft_config.py and pt_config.py.  One source of truth, the patcher's own tables:
* sprite sheets: the game's sprite records (pictures_game_art.game_table: Fish 0x4552F0, Plant
  pictures_plant_data.SPRITES), cut width // cols by height // rows (a 0 is clamped to 1);
* buttons: every image button is a 3 x 1 strip (pictures_screens: Fish 0x401731, Plant 0x4016F8), plus the
  other strips the screens cut (pictures_screens pieces: OptionsRadioButton 2 x 1, checkboxstrip 2 x 1, ...);
* Plant Tycoon's visitor bodies: one 32 x 10 grid over two files across (0x40A040 called with "male_bodies" /
  "female_bodies", 2, 1, 32, 10 at 0x43807D / 0x4381A1), so every <x>_Bodies<a>0.png is 16 x 10;
* fonts: the executable's glyph tables (text_maker.FONTS), re-laid as the game's loader does;
* the patcher's own pictures (data/<game>_manifest.json, companion and asset_merge): the grid its DLL gives
  them (pictures_game_art.patcher_grids, the DLL sources' grid() / BUTTON_INIT calls), the font tables of
  native/ftfp_<game>_unicode/unicode_fonts.h, and the game's layout for a picture that replaces game art.

Keys: the game's art is "Images/<name>" as the game names it (Fish Tycoon's Assets\\ft.dat members too: the game
finds them by that name, an Images folder file winning).  Patcher art is "<prefix>/Images/<name>" (ftfp / ptfp),
listed only when the game shows it: Plant Tycoon's added Steam pictures (asset_merge) only where the game
lacks that name, the companion pictures when their bytes differ from the game's own picture of that name.
Left out: pictures the executable never names (unused()), DRM pictures (Fish Tycoon's Images\\DRM) and
icon.bmp (drawn by Windows).
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

from hd_art_pipeline.hd_art_build import Picture

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

EXTENSIONS = (".png", ".bmp", ".jpg", ".jpeg", ".gif", ".tga")
EXE = {"fish": "Fish Tycoon.exe", "plant": "Plant Tycoon.exe"}
PREFIX = {"fish": "ftfp", "plant": "ptfp"}
FT_DAT_FOLDER = "ft.dat files"          # Fish Tycoon: ft.dat's members unpacked here, in the COPY's Assets folder

# Strips the patcher's DLLs cut that pictures_game_art.patcher_grids does not list (file -> cols, rows).
PATCHER_STRIPS = {
    "fish": {
        # ftfp_extra_tanks.c load_art: grid(name, cols)
        "extratank1button.png": (4, 1), "extratank2button.png": (4, 1), "extratank3button.png": (4, 1),
        "tankarrowleft.png": (2, 1), "tankarrowright.png": (2, 1),
        "forsaleoff.png": (2, 1), "forsaleon.png": (2, 1), "forsaleoff_de.png": (2, 1), "forsaleon_de.png": (2, 1),
        # ftfp_supply_slots.c: grid(name, 3)
        "supplyarrowleft.png": (3, 1), "supplyarrowright.png": (3, 1),
        # BUTTON_INIT: the game's 3 x 1 button (ftfp_fish_prices.c, ftfp_ds_store.c)
        "optimizepricesbutton.png": (3, 1), "maxpricesbutton.png": (3, 1),
        "optimizepricesstorebutton.png": (3, 1), "maxpricesstorebutton.png": (3, 1),
        "suppliesupgradesbutton.png": (3, 1),
    },
    "plant": {
        # file_button: the game's 3 x 1 button (ftfp_plant_prices.c, ftfp_sort_seeds.c)
        "optimize_prices_button.png": (3, 1), "max_prices_button.png": (3, 1), "sort_seeds_button.png": (3, 1),
    },
}
# Plant Tycoon's body grids: (stem, files across, files down, cols, rows) of the whole grid.
PLANT_BODY_GRIDS = (("male_bodies", 2, 1, 32, 10), ("female_bodies", 2, 1, 32, 10))
UNICODE_HEADERS = {"fish": "native/ftfp_fish_unicode/unicode_fonts.h",
                   "plant": "native/ftfp_plant_unicode/unicode_fonts.h"}


def _game_files(game: str, source: Path) -> dict:
    """{lower-case name: (name, path)} of every picture file the game finds, Images\\ winning over ft.dat."""
    out = {}
    if game == "fish":
        dat = source / "Assets" / "ft.dat"
        unpacked = source / "Assets" / FT_DAT_FOLDER
        with zipfile.ZipFile(dat) as archive:
            for name in archive.namelist():
                if name.lower().startswith("__macosx") or name.endswith("/") or "/" in name:
                    continue
                if not name.lower().endswith(EXTENSIONS):
                    continue
                path = unpacked / name
                data = archive.read(name)
                if not path.is_file() or path.read_bytes() != data:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                out[name.lower()] = (name, path)
    images = source / "Images"
    for path in images.iterdir() if images.is_dir() else ():
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            out[path.name.lower()] = (path.name, path)        # an Images file wins over ft.dat
    return out


def layouts(game: str) -> dict:
    """{lower-case file name: (cols, rows, note)} for every sheet whose cut is known."""
    import pictures_game_art as ga
    import pictures_screens as ps
    t = {}
    for name, cols, rows in ga.game_table(game):
        t[name.lower()] = (max(1, cols), max(1, rows), "sprite record")
    for pic in ps.pictures(game):
        for piece in pic.pieces:
            if getattr(piece, "file", "") and (piece.cols, piece.rows) != (1, 1):
                t.setdefault(piece.file.lower(), (piece.cols, piece.rows, "screen piece"))
    for name, _where in (ps.FISH_BUTTONS if game == "fish" else ps.PLANT_BUTTONS):
        t[name.lower()] = (3, 1, "button: normal, mouse over, pressed")
    if game == "plant":
        for stem, across, down, cols, rows in PLANT_BODY_GRIDS:
            for i in range(across):
                for j in range(down):
                    t[f"{stem}{i}{j}.png"] = (cols // across, rows // down,
                                               f"part of the {stem} grid ({across} x {down} files)")
    for name, (cols, rows) in ga.patcher_grids(game).items():
        t.setdefault(name, (max(1, cols), max(1, rows), "patcher sheet"))
    for name, (cols, rows) in PATCHER_STRIPS[game].items():
        t.setdefault(name, (cols, rows, "patcher strip"))
    return t


def _game_fonts(game: str, source: Path, files: dict) -> dict:
    """{lower-case font file: (glyph boxes, spacing)} from the executable's tables, re-laid by the loader's pass."""
    import text_maker as tm
    from PIL import Image
    exe = (source / EXE[game]).read_bytes()
    out = {}
    for spec in tm.FONTS[game]:
        name = spec.key.lower() + ".png"
        if spec.table is None or name not in files:
            continue
        width = Image.open(files[name][1]).size[0]
        records, _h = tm.relayout(tm.read_table(exe, spec.table), width)
        out[name] = ([tuple(r) for r in records], 0)
    return out


def _unicode_fonts(game: str) -> dict:
    """{lower-case "<font>_unicode.png": (glyph boxes, spacing)} from the patcher's DLL tables."""
    import text_maker as tm
    from PIL import Image
    text = (ROOT / UNICODE_HEADERS[game]).read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'name_\w+\[\] = "([^"]+)";\s*static int table_\w+\[\] = \{(.*?)\};', text, re.S):
        nums = [int(n) for n in re.findall(r"-?\d+", re.sub(r"/\*.*?\*/", "", m.group(2), flags=re.S))]
        records = [nums[i:i + 5] for i in range(0, len(nums) - 4, 5)]
        records = records[:next((i for i, r in enumerate(records) if r[0] == 0), len(records))]
        name = m.group(1) + ".png"
        path = _patcher_files(game).get(name.lower(), (None, None, None))[1]
        if path is None:
            continue
        records, _h = tm.relayout(records, Image.open(path).size[0])
        out[name.lower()] = ([tuple(r) for r in records], 0)
    return out


def _patcher_files(game: str) -> dict:
    """{lower-case name: (name, path, additive)} of every picture the patcher's settings put in Images\\
    (additive: an asset_merge file, copied only where the game lacks that name)."""
    manifest = json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))
    out = {}
    for setting in manifest["settings"]:
        for key in ("asset_merge", "companion"):
            bundle = setting.get(key)
            if not isinstance(bundle, dict):
                continue
            for entry in bundle["files"]:
                dest = str(entry.get("destination", entry["path"])).replace("\\", "/")
                if dest.lower().startswith("images/") and dest.lower().endswith(EXTENSIONS) \
                        and "/" not in dest[7:]:
                    out[dest[7:].lower()] = (dest[7:], ROOT / bundle["source"] / entry["path"], key == "asset_merge")
    return out


def _named(exe: bytes, name: str) -> bool:
    import pictures_game_art as ga
    return ga.named(exe, name.lower())


def _picture(key: str, path: Path, name: str, table: dict, fonts: dict, note: str = "") -> Picture:
    low = name.lower()
    if low in fonts:
        glyphs, spacing = fonts[low]
        return Picture(key=key, path=path, kind="glyphs", glyphs=glyphs, spacing=spacing,
                       note=(note + "; " if note else "") + "bitmap font")
    cols, rows, why = table.get(low, (1, 1, ""))
    if (cols, rows) == (1, 1):
        return Picture(key=key, path=path, kind="whole", note=note)
    return Picture(key=key, path=path, kind="grid", cols=cols, rows=rows,
                   note="; ".join(n for n in (note, why) if n))


def pictures(game: str, source: Path) -> list:
    """Every picture the game shows, from `source` (a COPY of the game's folder), then the patcher's."""
    source = Path(source)
    exe = (source / EXE[game]).read_bytes().lower()
    files = _game_files(game, source)
    table = layouts(game)
    fonts = _game_fonts(game, source, files)
    out = []
    for low, (name, path) in sorted(files.items()):
        if low in table or low in fonts or _named(exe, name):
            out.append(_picture(f"Images/{name}", path, name, table, fonts))
    pfonts = dict(fonts)
    pfonts.update(_unicode_fonts(game))
    for low, (name, path, additive) in sorted(_patcher_files(game).items()):
        game_file = files.get(low)
        if game_file is not None and (additive or game_file[1].read_bytes() == path.read_bytes()):
            continue                     # never copied over the game's own (asset_merge), or the same picture
        note = "patcher art" + (" replacing the game's" if game_file else "")
        out.append(_picture(f"{PREFIX[game]}/Images/{name}", path, name, table, pfonts, note))
    return out


def unused(game: str, source: Path) -> list:
    """Picture files of the game copy that are left out: never named by the executable (DRM pictures too)."""
    source = Path(source)
    exe = (source / EXE[game]).read_bytes().lower()
    files = _game_files(game, source)
    table = layouts(game)
    left = [name for low, (name, _p) in files.items() if low not in table and not _named(exe, name)]
    images = source / "Images"
    left += [p.relative_to(source).as_posix() for p in images.rglob("*")
             if p.is_file() and p.parent != images and p.suffix.lower() in EXTENSIONS]
    return sorted(left, key=str.lower)


def missing(game: str, source: Path) -> list:
    """Sheets the game's sprite table names that are in neither the game copy nor the patcher."""
    import pictures_game_art as ga
    have = set(_game_files(game, Path(source))) | set(_patcher_files(game))
    return [n for n, _c, _r in ga.game_table(game) if n.lower() not in have]
