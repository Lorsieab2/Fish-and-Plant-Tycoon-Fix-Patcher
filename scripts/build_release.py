from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
VERSION = "v1.0.39"
NAME = f"Fish-and-Plant-Tycoon-Fix-Patcher-{VERSION}.zip"
# GitHub refuses a release asset of 2 GiB or more, and both games' HD art is about 2.4 GiB, so the release is the
# patcher's ZIP (no HD art) plus one ZIP per game and scale ("Fish HD Art 2x", fp_hd_art.release_label), whose files
# keep their assets/hd_art/<ft|pt>/<k>x paths so they unzip into the patcher's folder. A hard gate: the build fails
# when any asset is ASSET_LIMIT bytes or more (and --dry-run when its upper bound is).
ASSET_LIMIT = 1_900_000_000
HD_ART_ROOT = "assets/hd_art/"
FILES = [
    "LICENSE",
    "README.md",
    "CHANGELOG.md",
    "How to Use.txt",
    "Launch Fish and Plant Tycoon Fix Patcher.bat",
    "Uninstall Python and Add-ons.bat",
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
    "src/side_files.py",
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
    "src/fast_repatch.py",
    "src/fp_hd_art.py",
    "src/memory_needed.py",
    "src/package_hd_art.py",
    "src/waifu2x_upscale.py",
    "src/picture_kit/__init__.py",
    "src/picture_kit/__main__.py",
    "src/picture_kit/waifu2x.py",
    "src/picture_kit/upscaled_art.py",
    "src/picture_kit/studio.py",
    "src/picture_kit/styles.py",
    "src/picture_kit/filter_preview.py",
    "src/picture_kit/hd_art.py",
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


def _hd_modules():
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    import fp_hd_art
    import package_hd_art
    return fp_hd_art, package_hd_art


def hd_art_name(game: str, scale: int) -> str:
    """The release asset of one game's HD art at one scale: ...-v1.0.34-Fish-HD-Art-2x.zip."""
    fp_hd_art, _ = _hd_modules()
    return f"Fish-and-Plant-Tycoon-Fix-Patcher-{VERSION}-{fp_hd_art.release_label(game, scale).replace(' ', '-')}.zip"


def hd_art_sets(make: bool = True) -> dict[tuple[str, int], list[str]]:
    """Each game's HD art at each scale (assets/hd_art/<ft|pt>/<k>x), one release asset each: listing.json, every PNG
    and the BC3 .dds of each big picture, made here first when `make` (package_hd_art.make_bc3; one made from the
    same PNG is kept), as the Virtual Villagers build does before it packs."""
    fp_hd_art, package_hd_art = _hd_modules()
    sets = {}
    for game in ("fish", "plant"):
        for scale in fp_hd_art.SCALES:
            art = fp_hd_art.art_folder(game, scale)
            if make:
                package_hd_art.make_bc3(art)
            sets[(game, scale)] = [p.relative_to(ROOT).as_posix() for p in package_hd_art.shipped_files(art)]
    return sets


def dds_sizes() -> dict[str, int]:
    """The exact size of every .dds a build makes (a 128-byte header and 16 bytes per 4x4 block), so a dry run can
    size the HD art ZIPs before make_bc3 has run."""
    fp_hd_art, package_hd_art = _hd_modules()
    sizes = {}
    for game in ("fish", "plant"):
        for scale in fp_hd_art.SCALES:
            art = fp_hd_art.art_folder(game, scale)
            for e in package_hd_art.read_listing(art)["pictures"]:
                if package_hd_art.uses_bc3(e):
                    blocks = ((e["texture_w"] + 3) // 4) * ((e["texture_h"] + 3) // 4)
                    sizes[(art / package_hd_art.bc3_name(e)).relative_to(ROOT).as_posix()] = 128 + 16 * blocks
    return sizes


def zip_upper_bound(files: list[str], known: dict[str, int] | None = None) -> int:
    """At most how many bytes a ZIP of these files can take: each file's bytes (a .dds not made yet: `known`), plus
    0.1% for deflate's worst case on data that will not compress, its two headers and the end record."""
    known = known or {}
    total = 22
    for relative in files:
        size = known[relative] if relative in known else (ROOT / relative).stat().st_size
        total += size + size // 1000 + 64 + 30 + 46 + 2 * len(relative.encode("utf-8"))
    return total


def check_asset_size(name: str, size: int) -> None:
    """The hard gate: GitHub refuses a release asset of 2 GiB or more; every one stays under ASSET_LIMIT bytes."""
    if size >= ASSET_LIMIT:
        raise RuntimeError(f"release asset {name} is {size:,} bytes; every asset must stay under {ASSET_LIMIT:,} "
                           f"(GitHub refuses 2 GiB or more): split it further")


def check_split(plan: list[tuple[str, list[str]]]) -> None:
    """The patcher's ZIP holds no HD art, each HD art ZIP only its own game and scale, and no file is in two assets."""
    (patcher_name, patcher), *art = plan
    if patcher_name != NAME:
        raise RuntimeError(f"the patcher's ZIP must come first: {patcher_name}")
    if any(f.startswith(HD_ART_ROOT) for f in patcher):
        raise RuntimeError("the patcher's ZIP must not carry HD art (it goes in the HD art ZIPs)")
    fp_hd_art, _ = _hd_modules()
    for (game, scale), (name, files) in zip(((g, s) for g in ("fish", "plant") for s in fp_hd_art.SCALES), art):
        folder = fp_hd_art.art_folder(game, scale).relative_to(ROOT).as_posix() + "/"
        if name != hd_art_name(game, scale) or not files or any(not f.startswith(folder) for f in files):
            raise RuntimeError(f"{name} must hold only {folder}")
    everything = [f for _name, files in plan for f in files]
    if len(set(everything)) != len(everything):
        raise RuntimeError("a file is in two release assets")


def _translation_public():
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    import translation_public
    return translation_public


def _translation_candidates(root: Path) -> list[tuple[str, bytes]]:
    """Every non-"(TEST)" translation file in the public folder, as (repository path, bytes)."""
    tp = _translation_public()
    found = []
    for game in tp.GAMES:
        for path in sorted((root / tp.FOLDER / game).glob("*")):
            if path.is_file() and tp.is_translation_name(path.name):
                data = path.read_bytes()
                if not tp.is_test_translation(path.name, data):
                    found.append((path.relative_to(root).as_posix(), data))
    return found


def shipped_translations(root: Path | None = None) -> list[str]:
    """Every accepted community translation in the public folder (translations/<game>/<code>.tsv, and
    the older *.txt names): shipped in the ZIP, so it is in every player's language list, credited
    from its @translator row. Each must be listed clean in translations/manifest.json with its exact
    SHA-256 and pass the validator, or the build stops (assert_translations_shippable). A "(TEST)" file
    is never shipped and needs no record (the owner): one whose language or credit starts with "(TEST)"
    (the header, the main rule) or whose file name contains "test" (a backstop); players get those only
    through Download from GitHub... translations/README.md, manifest.json and the .gitkeep files are not
    shipped either."""
    return sorted(path for path, _data in _translation_candidates(root or ROOT))


def assert_translations_shippable(files: list[str], root: Path | None = None) -> None:
    """Every shipped translation is one translations/manifest.json lists as scanned clean, with the SHA-256
    of the exact bytes that ship, and one the patcher's validator accepts. translation-record.yml leaves a
    file VirusTotal flagged, or never scanned, out of the manifest, and Download from GitHub... never offers
    it (src/translations_github.py); the release refuses it too, by the same rules (listed_clean,
    sha256_matches, as the Virtual Villagers patcher), naming every such file. A refusal cannot go unnoticed,
    where a left-out translation could."""
    if not files:
        return
    root = root or ROOT
    tp = _translation_public()
    try:
        listed = tp.manifest_files((root / tp.MANIFEST).read_bytes())
    except OSError as error:
        raise RuntimeError(f"{tp.MANIFEST} could not be read ({error.strerror or error}), so no public translation "
                           "can ship: " + ", ".join(files)) from None
    problems = []
    for relative in files:
        data = (root / relative).read_bytes()
        entry = listed.get(relative)
        if entry is None:
            problems.append(f"{relative} (not listed)")
        elif not tp.listed_clean(entry):
            verdict = entry.get("verdict")
            problems.append(f"{relative} (listed as {verdict!r}, not clean)" if verdict != tp.CLEAN
                            else f"{relative} (listed clean with no SHA-256)")
        elif not tp.sha256_matches(data, entry["sha256"]):
            problems.append(f"{relative} (its SHA-256 is not the one listed)")
        else:
            check = tp.check_file(relative, data)
            if not check.ok:
                problems.append(f"{relative} (refused by the validator: {'; '.join(check.problems[:3])})")
    if problems:
        raise RuntimeError(
            "only translations that translations/manifest.json lists as clean, with a matching SHA-256, and that the "
            "validator accepts can ship; run the translation-record workflow, commit its translation-manifest "
            "download through a pull request (a file it leaves out must be removed) and build again: "
            + "; ".join(problems))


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
            elif (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                  and any(getattr(target, "id", "").endswith("_MODULES") for target in node.targets)):
                # a table of modules picked at run time (picture_studio.RENDERER_MODULES)
                todo.extend(value.value for value in node.value.values if isinstance(value, ast.Constant)
                            and isinstance(value.value, str))
    return seen


def missing_modules(files: list[str]) -> list[str]:
    """The src files the patcher imports that the release list leaves out."""
    return sorted(f"src/{name}.py" for name in imported_modules() if f"src/{name}.py" not in files)


def release_plan(make: bool = True) -> list[tuple[str, list[str]]]:
    """Every release asset as (ZIP name, its files): the patcher's ZIP first, then each game's HD art per scale."""
    missing = missing_modules(FILES)
    if missing:
        raise RuntimeError(f"release list is missing modules the patcher imports: {missing}")
    translations = shipped_translations()
    assert_translations_shippable(translations)
    patcher = FILES + bundled_asset_files() + translations
    plan = [(NAME, patcher)] + [(hd_art_name(g, s), files) for (g, s), files in hd_art_sets(make).items()]
    check_split(plan)
    return plan


def dry_run() -> list[dict]:
    """Each asset's file count and the most bytes its ZIP can take, made and written nowhere; gated like a build."""
    known = dds_sizes()
    rows = []
    for name, files in release_plan(make=False):
        bound = zip_upper_bound(files, known)
        check_asset_size(name, bound)
        rows.append({"file": name, "entries": len(files), "at_most": bound})
    return rows


def build_zip(name: str, files: list[str], pinned: bool) -> dict:
    """One release asset, checked as packaged (`pinned`: the patcher's ZIP, whose bundled assets match their pins)."""
    target = OUTPUTS / name
    temp = OUTPUTS / (name + ".tmp")
    temp.unlink(missing_ok=True)
    with zipfile.ZipFile(
        temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for relative in files:
            archive.write(ROOT / relative, relative)
    try:
        check_asset_size(name, temp.stat().st_size)
    except RuntimeError:
        temp.unlink(missing_ok=True)
        raise
    temp.replace(target)
    with zipfile.ZipFile(target) as archive:
        if sorted(archive.namelist()) != sorted(files):
            raise RuntimeError(f"release archive manifest mismatch: {name}")
        if len(set(archive.namelist())) != len(archive.namelist()):
            raise RuntimeError(f"release archive has a duplicate entry: {name}")
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"release archive CRC failure: {name}: {bad}")
        if any(entry.lower().endswith(".exe") for entry in archive.namelist()):
            raise RuntimeError("release must not contain game executables")
        if pinned:
            # Check the bundled assets as packaged, not as they sit on disk.
            for relative, size, digest in pinned_assets():
                data = archive.read(relative)
                if len(data) != size or hashlib.sha256(data).hexdigest().upper() != digest:
                    raise RuntimeError(f"release asset does not match its pin: {relative}")
    h = hashlib.sha256()
    with open(target, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    manifest = {
        "file": target.name,
        "size": target.stat().st_size,
        "sha256": h.hexdigest().upper(),
        "entries": files,
    }
    (OUTPUTS / f"{target.stem}.manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--dry-run"]:
        rows = dry_run()
        for row in rows:
            print(f"{row['file']}: {row['entries']} files, at most {row['at_most']:,} bytes")
        print(json.dumps(rows, indent=2))
        return 0
    if argv:
        raise SystemExit("python scripts/build_release.py [--dry-run]")
    OUTPUTS.mkdir(exist_ok=True)
    built = [build_zip(name, files, pinned=(name == NAME)) for name, files in release_plan()]
    for manifest in built:
        print(f"{manifest['file']}: {len(manifest['entries'])} files, {manifest['size']:,} bytes, {manifest['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
