from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
VERSION = "v1.0.33"
NAME = f"Fish-and-Plant-Tycoon-Fix-Patcher-{VERSION}.zip"
FILES = [
    "LICENSE",
    "README.md",
    "CHANGELOG.md",
    "How to Use.txt",
    "Launch Fish and Plant Tycoon Fix Patcher.bat",
    "assets/fish.png",
    "assets/plant.png",
    "assets/patcher_icon_64.png",
    "assets/patcher_icon_32.png",
    "assets/fish_title_icon_64.png",
    "assets/plant_title_icon_64.png",
    "data/fish_manifest.json",
    "data/plant_manifest.json",
    "data/translation_limits.json",
    "data/unicode/Blocks.txt",
    "data/unicode/DerivedAge.txt",
    "data/unicode/DerivedCoreProperties.txt",
    "data/unicode/EastAsianWidth.txt",
    "data/unicode/GraphemeBreakProperty.txt",
    "data/unicode/NameAliases.txt",
    "data/unicode/UnicodeData.txt",
    "data/unicode/emoji-data.txt",
    "data/unicode/emoji-sequences.txt",
    "data/unicode/emoji-zwj-sequences.txt",
    "data/unicode/fonts.json",
    "data/unicode/license.txt",
    "data/unicode/sources.json",
    "docs/fish-tycoon-technical-details.md",
    "docs/fish-tycoon-ds-fish-technical-map.md",
    "docs/fish-tycoon-ds-fish-testing-guide.md",
    "docs/fish-tycoon-pc-vs-ds-differences.md",
    "docs/fish-tycoon-ds-store-items-design.md",
    "docs/fish-tycoon-tank-expansion.md",
    "docs/fish-tycoon-extra-tanks-design.md",
    "docs/images/extra-tanks-extra-page.png",
    "docs/images/extra-tanks-stock-page.png",
    "docs/images/extra-tank-4-selling-off.png",
    "docs/images/extra-tank-4-selling-on.png",
    "docs/images/extra-tank-5-selling-off.png",
    "docs/images/extra-tank-5-selling-on.png",
    "docs/images/extra-tank-6-selling-off.png",
    "docs/images/extra-tank-6-selling-on.png",
    "docs/images/tank-3-sale-vs-tank-6-for-sale-on.png",
    "docs/images/extra-supply-slots-page-1.png",
    "docs/images/extra-supply-slots-page-2.png",
    "docs/images/extra-supply-slots-page-3.png",
    "docs/images/extra-supply-slots-locked.png",
    "docs/images/extra-supply-slots-store.png",
    "docs/images/supply-slot-tooltip-hormone.png",
    "docs/images/supply-slot-tooltip-food.png",
    "docs/images/supply-slot-tooltip-eggs.png",
    "docs/plant-tycoon-new-flowers-design.md",
    "docs/plant-tycoon-upgrades-design.md",
    "docs/plant-tycoon-extra-greenhouses-design.md",
    "docs/images/extra-greenhouses-switch.png",
    "docs/images/extra-nurseries-switch.png",
    "docs/images/extra-nurseries-nursery-1.png",
    "docs/images/extra-greenhouses-store.png",
    "docs/images/add-money-fish.png",
    "docs/images/add-money-plant.png",
    "docs/images/optimize-prices-fish.png",
    "docs/images/optimize-prices-fish-store.png",
    "docs/images/optimize-prices-plant.png",
    "docs/images/tank-counts-fish.png",
    "docs/images/greenhouse-counts-plant.png",
    "docs/images/radioactive-growth-hormone-fish.png",
    "docs/images/revival-potion-fish.png",
    "docs/images/revival-potion-plant.png",
    "docs/images/muta-chemicals-fish.png",
    "docs/images/muta-chemicals-plant.png",
    "docs/images/muta-chemicals-icons.png",
    "docs/images/auto-upgrades-fish.png",
    "docs/images/auto-upgrades-plant.png",
    "docs/images/extra-seed-box-store.png",
    "docs/images/seed-boxes-7-9-storage.png",
    "docs/images/extra-chemical-slots-page-1.png",
    "docs/images/extra-chemical-slots-page-2.png",
    "docs/images/extra-chemical-slots-store.png",
    "docs/images/tank-counts-fish-off.png",
    "docs/images/greenhouse-counts-plant-off.png",
    "docs/images/breeding-guide-fish-discovered-species.png",
    "docs/images/multiple-ornaments-tank.png",
    "docs/breeding-guide-interface.md",
    "docs/plant-tycoon-technical-details.md",
    "docs/golden-seahorse-defects.md",
    "docs/QA.md",
    "src/ds_fish_loader.py",
    "src/fish_patcher.py",
    "src/plant_patcher.py",
    "src/long_paths.py",
    "src/save_backup.py",
    "src/save_tools.py",
    "src/save_folder.py",
    "src/save_folder_window.py",
    "src/scroll_both.py",
    "src/tools_tab.py",
    "src/breeding_guide.py",
    "src/breeding_fish.py",
    "src/breeding_plant.py",
    "src/breeding_pictures.py",
    "src/picture_image.py",
    "src/picture_formats.py",
    "src/pictures_screens.py",
    "src/picture_studio.py",
    "src/upscaled_art.py",
    "src/waifu2x_upscale.py",
    "src/picture_kit/__init__.py",
    "src/picture_kit/__main__.py",
    "src/picture_kit/waifu2x.py",
    "src/picture_kit/upscaled_art.py",
    "src/picture_kit/studio.py",
    "src/picture_kit/styles.py",
    "src/picture_kit/filter_preview.py",
    "src/picture_kit/SHA256SUMS",
    "src/picture_preview.py",
    "src/pictures_fish.py",
    "src/pictures_fish_ds.py",
    "src/pictures_fish_art_table.py",
    "src/pictures_fish_items.py",
    "src/pictures_game_art.py",
    "src/pictures_plant.py",
    "src/pictures_plant_data.py",
    "src/pictures_plant_items.py",
    "docs/picture-studio-interface.md",
    "src/breeding_collectopedia.py",
    "src/game_mechanics.py",
    "src/game_mechanics_fish.py",
    "src/game_mechanics_plant.py",
    "src/game_mechanics_window.py",
    "docs/game-mechanics-window.md",
    "src/text_maker.py",
    "src/text_maker_window.py",
    "src/unicode_font_window.py",
    "src/text_raster.py",
    "src/unicode_data.py",
    "src/translation_fit.py",
    "src/translation_format.py",
    "src/translation_public.py",
    "src/translations_github.py",
    "src/translation_strings.py",
    "src/text_wrap.py",
    "src/word_break.py",
    "src/translations.py",
    "src/translations_window.py",
    "docs/translations.md",
    "src/experimental.py",
    "src/cheat.py",
    "src/difficulty_sliders.py",
    "src/tycoon_fix_patcher.py",
    "src/tycoon_fix_patcher_gui.py",
]


def pinned_assets() -> list[tuple[str, int, str]]:
    """Every pinned bundled file as (repo-relative path, size, SHA-256): the
    Plant Tycoon asset merge and every companion setting of both games."""
    result = []
    for name in ("plant_manifest.json", "fish_manifest.json"):
        manifest = json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
        for setting in manifest["settings"]:
            for key in ("asset_merge", "companion"):
                bundle = setting.get(key)
                if isinstance(bundle, dict):
                    result.extend(
                        (f"{bundle['source']}/{entry['path']}", entry["size"], entry["sha256"].upper())
                        for entry in bundle["files"]
                    )
    return result


def bundled_asset_files() -> list[str]:
    """Every pinned asset file, as a repo-relative path, for the release ZIP.
    A file two settings share (Time Warp.ini, in both games' manifests) is listed once."""
    return list(dict.fromkeys(relative for relative, _size, _digest in pinned_assets()))


def upscaled_art_files() -> list[str]:
    """The Picture tab's Upscaled Art: the bundled 4x art of both games (assets/<game>_tycoon_upscaled_art, its
    listing and every picture it names)."""
    found = []
    for which in ("fish", "plant"):
        folder = f"assets/{which}_tycoon_upscaled_art"
        listing = json.loads((ROOT / folder / "upscaled_art.json").read_text(encoding="utf-8"))
        found.append(f"{folder}/upscaled_art.json")
        found += sorted(f"{folder}/{entry['file']}" for entry in listing.values())
    return found


def fish_patcher_hides_upscaled_art() -> bool:
    """Upscaled Art hidden in this release (src/fish_patcher.py UPSCALED_ART_HIDDEN): its art is not shipped."""
    import sys
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    import fish_patcher
    return fish_patcher.UPSCALED_ART_HIDDEN


def shipped_translations(root: Path | None = None) -> list[str]:
    """Every accepted community translation in the public folder (translations/<game>/<code>.tsv, and
    the older *.txt names): shipped in the ZIP, so it is in every player's language list, credited
    from its @translator row. A "(TEST)" file is never shipped (the owner): one whose language or
    credit starts with "(TEST)" (the header, the main rule) or whose file name contains "test" (a
    backstop); players get those only through Download from GitHub... translations/README.md and
    the .gitkeep files are not shipped either."""
    import sys
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    import translation_public as tp
    root = root or ROOT
    found = []
    for game in tp.GAMES:
        for path in sorted((root / tp.FOLDER / game).glob("*")):
            if path.is_file() and tp.is_translation_name(path.name) and not tp.is_test_translation(path.name, path.read_bytes()):
                found.append(path.relative_to(root).as_posix())
    return sorted(found)


def imported_modules(entry: str = "tycoon_fix_patcher_gui") -> set[str]:
    """Every src module the patcher can import, starting from the GUI and
    following each import (top level or inside a function) through src."""
    sources = {path.stem for path in (ROOT / "src").glob("*.py")}
    seen: set[str] = set()
    todo = [entry]
    while todo:
        name = todo.pop()
        if name in seen or name not in sources:
            continue
        seen.add(name)
        tree = ast.parse((ROOT / "src" / f"{name}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                todo.extend(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                todo.append(node.module.split(".")[0])
            elif (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "import_module"
                  and node.args and isinstance(node.args[0], ast.Constant)):
                todo.append(str(node.args[0].value).split(".")[0])
    return seen


def missing_modules(files: list[str]) -> list[str]:
    """The src files the patcher imports that the release list leaves out."""
    return sorted(f"src/{name}.py" for name in imported_modules() if f"src/{name}.py" not in files)


def main() -> int:
    global FILES
    missing = missing_modules(FILES)
    if missing:
        raise RuntimeError(f"release list is missing modules the patcher imports: {missing}")
    FILES = FILES + bundled_asset_files() + shipped_translations()
    if not fish_patcher_hides_upscaled_art():
        FILES += upscaled_art_files()
    OUTPUTS.mkdir(exist_ok=True)
    target = OUTPUTS / NAME
    temp = OUTPUTS / (NAME + ".tmp")
    temp.unlink(missing_ok=True)
    with zipfile.ZipFile(
        temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for relative in FILES:
            archive.write(ROOT / relative, relative)
    temp.replace(target)
    with zipfile.ZipFile(target) as archive:
        if sorted(archive.namelist()) != sorted(FILES):
            raise RuntimeError("release archive manifest mismatch")
        if len(set(archive.namelist())) != len(archive.namelist()):
            raise RuntimeError("release archive has a duplicate entry")
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"release archive CRC failure: {bad}")
        if any(name.lower().endswith(".exe") for name in archive.namelist()):
            raise RuntimeError("release must not contain game executables")
        # Check the bundled assets as packaged, not as they sit on disk.
        for relative, size, digest in pinned_assets():
            data = archive.read(relative)
            if len(data) != size or hashlib.sha256(data).hexdigest().upper() != digest:
                raise RuntimeError(f"release asset does not match its pin: {relative}")
    digest = hashlib.sha256(target.read_bytes()).hexdigest().upper()
    manifest = {
        "file": target.name,
        "size": target.stat().st_size,
        "sha256": digest,
        "entries": FILES,
    }
    (OUTPUTS / f"{target.stem}.manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
