#!/usr/bin/env python3
"""Unified offline interface for the Fish and Plant Tycoon fix patchers."""

from __future__ import annotations

import argparse
import contextlib
from dataclasses import dataclass
import io
import json
from pathlib import Path
from types import ModuleType
from typing import Iterable

import difficulty_sliders
import fish_patcher
import plant_patcher


ROOT = Path(__file__).resolve().parents[1]


class CombinedPatchError(RuntimeError):
    pass


@dataclass(frozen=True)
class GameSpec:
    id: str
    title: str
    vanilla_exe_name: str
    modded_exe_name: str
    modded_folder_name: str
    manifest_path: Path
    engine: ModuleType

    @property
    def exe_name(self) -> str:
        """Compatibility alias for the exact vanilla executable name."""
        return self.vanilla_exe_name


GAMES = {
    "fish": GameSpec(
        "fish",
        "Fish Tycoon",
        "Fish Tycoon.exe",
        "Fish Tycoon - Modded.exe",
        "Fish Tycoon - Modded",
        ROOT / "data" / "fish_manifest.json",
        fish_patcher,
    ),
    "plant": GameSpec(
        "plant",
        "Plant Tycoon",
        "Plant Tycoon.exe",
        "Plant Tycoon - Modded.exe",
        "Plant Tycoon - Modded",
        ROOT / "data" / "plant_manifest.json",
        plant_patcher,
    ),
}


def game_spec(game_id: str) -> GameSpec:
    try:
        return GAMES[game_id]
    except KeyError as exc:
        raise CombinedPatchError(f"Unknown game: {game_id}") from exc


def load_manifest(game_id: str) -> dict:
    spec = game_spec(game_id)
    return spec.engine.read_json(spec.manifest_path)


def patch_settings(game_id: str) -> dict[str, dict]:
    spec = game_spec(game_id)
    return spec.engine.manifest_settings(load_manifest(game_id))


def default_output_dir(game_id: str, vanilla_dir: str | Path) -> Path:
    spec = game_spec(game_id)
    vanilla = Path(vanilla_dir).expanduser()
    return vanilla.parent / spec.modded_folder_name


def output_dir_at(game_id: str, parent_dir: str | Path) -> Path:
    """Return the exact per-game modded folder beneath a chosen location."""
    spec = game_spec(game_id)
    return Path(parent_dir).expanduser() / spec.modded_folder_name


def find_game_in_parent(game_id: str, parent_dir: str | Path) -> list[Path]:
    """Find exact vanilla EXE matches in a parent or its immediate children."""
    spec = game_spec(game_id)
    root = Path(parent_dir).expanduser()
    if not root.is_dir():
        return []
    candidates = [root / spec.vanilla_exe_name]
    candidates.extend(
        child / spec.vanilla_exe_name
        for child in root.iterdir()
        if child.is_dir()
    )
    return [candidate for candidate in candidates if candidate.is_file()]


# --- Per-patch technical detail ----------------------------------------------


@dataclass(frozen=True)
class PatchDetail:
    """One byte-level change, described for a reader rather than a machine."""

    id: str
    file_offset: int
    virtual_address: int | None
    length: int
    note: str

    @property
    def where(self) -> str:
        if self.virtual_address is None:
            return f"file 0x{self.file_offset:X}"
        return f"VA 0x{self.virtual_address:X} (file 0x{self.file_offset:X})"


def _image_base(manifest: dict) -> int | None:
    target = manifest.get("target")
    if not isinstance(target, dict):
        return None
    try:
        return int(str(target.get("image_base")), 0)
    except (TypeError, ValueError):
        return None


def file_offset_to_va(manifest: dict, offset: int) -> int | None:
    """Map a file offset to a virtual address using the recorded section layout.

    Falls back to image base + offset, which holds for these two builds because
    every section's raw offset equals its RVA. Returns None if neither the
    layout nor an image base is recorded, rather than inventing an address.
    """
    base = _image_base(manifest)
    if base is None:
        return None
    layout = (manifest.get("target") or {}).get("section_layout")
    if isinstance(layout, list):
        for section in layout:
            try:
                raw = int(str(section["raw_offset"]), 0)
                size = int(str(section["raw_size"]), 0)
                rva = int(str(section["virtual_address"]), 0)
            except (KeyError, TypeError, ValueError):
                continue
            if raw <= offset < raw + size:
                return base + rva + (offset - raw)
    return base + offset


def setting_patch_details(game_id: str, setting_id: str) -> list[PatchDetail]:
    """Every byte-level change a single setting is responsible for.

    A patch is attributed to a setting when that setting appears in its
    `requires`. Entries are grouped by the location they change, because a
    location is what a reader thinks of as one change: several manifest patches
    can write the same place, differing only in which other settings are also
    enabled, and listing each of those separately would overstate how much the
    setting does. Where such variants exist the note says so. The PE checksum
    records are excluded; they are bookkeeping, not behaviour, and there is one
    per setting combination.
    """
    manifest = load_manifest(game_id)
    patches = manifest.get("patches")
    if not isinstance(patches, list):
        return []

    grouped: dict[int, list[dict]] = {}
    for patch in patches:
        if not isinstance(patch, dict):
            continue
        if str(patch.get("id", "")).startswith("update_pe_checksum"):
            continue
        if setting_id not in (patch.get("requires") or []):
            continue
        try:
            offset = int(str(patch.get("offset")), 0)
        except (TypeError, ValueError):
            continue
        grouped.setdefault(offset, []).append(patch)

    details: list[PatchDetail] = []
    for offset in sorted(grouped):
        variants = grouped[offset]
        first = variants[0]
        note = str(first.get("note", "")).strip()
        replacements = {"".join(str(v.get("replacement", "")).split()) for v in variants}
        if len(variants) > 1:
            if len(replacements) > 1:
                note += (
                    f" One of {len(variants)} variants for this location; which bytes are "
                    "written depends on the other settings you enable."
                )
            else:
                note += (
                    f" The manifest carries {len(variants)} entries for this location so the "
                    "change applies under each combination of the other settings; the bytes "
                    "written are the same."
                )
        details.append(
            PatchDetail(
                id=str(first.get("id", "")),
                file_offset=offset,
                virtual_address=file_offset_to_va(manifest, offset),
                length=len("".join(str(first.get("expected", "")).split())) // 2,
                note=note.strip(),
            )
        )
    return details


def setting_asset_files(game_id: str, setting_id: str) -> list[str]:
    """Game-relative paths of every file an asset setting merges into the output."""
    setting = patch_settings(game_id).get(setting_id, {})
    merge = setting.get("asset_merge")
    if not isinstance(merge, dict):
        return []
    return [
        str(entry.get("path", ""))
        for entry in merge.get("files", [])
        if isinstance(entry, dict) and entry.get("path")
    ]


def setting_companion_files(game_id: str, setting_id: str) -> list[str]:
    """Game-relative destinations of every file a companion setting copies in."""
    setting = patch_settings(game_id).get(setting_id, {})
    companion = setting.get("companion")
    if not isinstance(companion, dict):
        return []
    return [
        str(entry.get("destination", ""))
        for entry in companion.get("files", [])
        if isinstance(entry, dict) and entry.get("destination")
    ]


def setting_companion_details(game_id: str, setting_id: str) -> list[PatchDetail]:
    """The executable changes a companion setting's startup loader makes."""
    setting = patch_settings(game_id).get(setting_id, {})
    companion = setting.get("companion")
    if isinstance(companion, dict) and companion.get("loader_tail"):
        import ds_fish_loader

        # A loader tail: its DLL is loaded after every other companion (alone, as here, when no
        # other companion is on), and its executable is otherwise the other settings' pin.
        return [
            PatchDetail(id=f"startup_loader_{index}", file_offset=offset, virtual_address=va,
                        length=length, note=note)
            for index, (offset, va, length, note) in enumerate(
                ds_fish_loader.described_changes(
                    ds_fish_loader.with_tails(game_id, None, [str(companion["loader_tail"])])))
        ]
    if not isinstance(companion, dict) or not companion.get("startup_loader"):
        return []
    import ds_fish_loader

    return [
        PatchDetail(id=f"startup_loader_{index}", file_offset=offset, virtual_address=va,
                    length=length, note=note)
        for index, (offset, va, length, note) in enumerate(
            ds_fish_loader.described_changes(
                ds_fish_loader.plant_profile({setting_id}) if game_id == "plant"
                else ds_fish_loader.fish_profile({setting_id})))
    ]


def setting_checksum_note(game_id: str) -> str:
    """One line covering the checksum records, which are otherwise noise."""
    manifest = load_manifest(game_id)
    count = sum(
        1
        for patch in manifest.get("patches", [])
        if isinstance(patch, dict) and str(patch.get("id", "")).startswith("update_pe_checksum")
    )
    if not count:
        return ""
    return (
        f"Plus one of {count} PE checksum records, chosen to match whichever "
        "combination of settings you enable, so the executable stays internally "
        "consistent."
    )


def _namespace(
    game_id: str,
    vanilla_dir: str | Path,
    output_dir: str | Path,
    enabled: Iterable[str],
    dry_run: bool,
    unicode_font: str | None = None,
    unicode_font_file: str | None = None,
    sharp_picture_fit: str | None = None,
    sliders: dict | None = None,
    sharp_picture_style: str | None = None,
    sharp_picture_strength: int | None = None,
    sharp_picture_compressed: bool | None = None,
) -> argparse.Namespace:
    spec = game_spec(game_id)
    return argparse.Namespace(
        sliders=dict(sliders or {}),
        unicode_font=unicode_font,
        unicode_font_file=unicode_font_file,
        sharp_picture_fit=sharp_picture_fit,
        sharp_picture_style=sharp_picture_style,
        sharp_picture_strength=sharp_picture_strength,
        sharp_picture_compressed=sharp_picture_compressed,
        game_dir=str(Path(vanilla_dir).expanduser()),
        manifest=str(spec.manifest_path),
        output_dir=str(Path(output_dir).expanduser()),
        dry_run=dry_run,
        enable=sorted(set(enabled)),
        disable=None,
        disable_all=True,
    )


def run_game(
    game_id: str,
    vanilla_dir: str | Path,
    output_dir: str | Path,
    enabled: Iterable[str],
    *,
    dry_run: bool,
    unicode_font: str | None = None,
    unicode_font_file: str | None = None,
    sharp_picture_fit: str | None = None,
    sliders: dict | None = None,
    sharp_picture_style: str | None = None,
    sharp_picture_strength: int | None = None,
    sharp_picture_compressed: bool | None = None,
) -> dict:
    spec = game_spec(game_id)
    args = _namespace(game_id, vanilla_dir, output_dir, enabled, dry_run, unicode_font, unicode_font_file,
                      sharp_picture_fit, sliders, sharp_picture_style, sharp_picture_strength,
                      sharp_picture_compressed)
    try:
        result = int(spec.engine.apply_manifest(args))
    except Exception as exc:
        raise CombinedPatchError(f"{spec.title}: {exc}") from exc
    if result != 0:
        raise CombinedPatchError(f"{spec.title}: patch engine returned {result}")
    summary = getattr(args, "last_apply_summary", None)
    if not isinstance(summary, dict):
        raise CombinedPatchError(f"{spec.title}: patch engine returned no summary")
    return summary


def run_games(
    configs: dict[str, dict],
    *,
    dry_run: bool,
) -> list[dict]:
    ordered = [game_id for game_id in GAMES if game_id in configs]
    if not ordered:
        raise CombinedPatchError("No games were selected.")

    # Validate and render every exact input before any output folder is written.
    preflight: list[dict] = []
    for game_id in ordered:
        config = configs[game_id]
        preflight.append(
            run_game(
                game_id,
                config["vanilla_dir"],
                config["output_dir"],
                config.get("enabled", ()),
                dry_run=True,
                unicode_font=config.get("unicode_font"),
                unicode_font_file=config.get("unicode_font_file"),
                sharp_picture_fit=config.get("sharp_picture_fit"),
                sharp_picture_style=config.get("sharp_picture_style"),
                sharp_picture_strength=config.get("sharp_picture_strength"),
                sharp_picture_compressed=config.get("sharp_picture_compressed"),
                sliders=config.get("sliders"),
            )
        )
    if dry_run:
        return preflight

    results = []
    for game_id in ordered:
        config = configs[game_id]
        results.append(
            run_game(
                game_id,
                config["vanilla_dir"],
                config["output_dir"],
                config.get("enabled", ()),
                dry_run=False,
                unicode_font=config.get("unicode_font"),
                unicode_font_file=config.get("unicode_font_file"),
                sharp_picture_fit=config.get("sharp_picture_fit"),
                sharp_picture_style=config.get("sharp_picture_style"),
                sharp_picture_strength=config.get("sharp_picture_strength"),
                sharp_picture_compressed=config.get("sharp_picture_compressed"),
                sliders=config.get("sliders"),
            )
        )
    return results


def capture_run(configs: dict[str, dict], *, dry_run: bool) -> tuple[list[dict], str]:
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        results = run_games(configs, dry_run=dry_run)
    return results, stream.getvalue()


def restore_game(
    game_id: str,
    backup_dir: str | Path,
    output_dir: str | Path,
) -> str:
    spec = game_spec(game_id)
    args = argparse.Namespace(
        backup_dir=str(Path(backup_dir).expanduser()),
        output_dir=str(Path(output_dir).expanduser()),
    )
    stream = io.StringIO()
    try:
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            result = int(spec.engine.restore_backup(args))
    except Exception as exc:
        raise CombinedPatchError(f"{spec.title}: {exc}") from exc
    if result != 0:
        raise CombinedPatchError(f"{spec.title}: restore engine returned {result}")
    return stream.getvalue()


def slider_arguments(items) -> dict:
    """--slider ID=N, each: {id: number}; an unknown id or a number out of 0.1-10 is an error."""
    values = {}
    for item in items or ():
        setting_id, _, text = str(item).partition("=")
        value = difficulty_sliders.parse_multiplier(text)
        if setting_id.strip() not in difficulty_sliders.BY_ID or value is None or difficulty_sliders.clamp(value) != value:
            raise SystemExit(f"--slider {item}: give a slider id and a number from 0.1 to 10 in tenths")
        values[setting_id.strip()] = value
    return values


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="Fish & Plant Tycoon Fix Patcher")
    parser.add_argument("--game", choices=tuple(GAMES), required=True)
    parser.add_argument("--vanilla-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--enable", action="append", default=[])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--unicode-font", help="Use Unicode Font: the Windows font family (default Segoe UI)")
    parser.add_argument("--unicode-font-file", help="Use Unicode Font: a .ttf, .otf or .ttc font file")
    parser.add_argument("--slider", action="append", default=[], metavar="ID=N",
                        help="a Difficulty Slider's number, 0.1 to 10 (1 the normal game), e.g. "
                             "slider_fish_sickness=0.5; the slider's row must be enabled too")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    output = args.output_dir or default_output_dir(args.game, args.vanilla_dir)
    try:
        results = run_games(
            {
                args.game: {
                    "vanilla_dir": args.vanilla_dir,
                    "output_dir": output,
                    "enabled": args.enable,
                    "unicode_font": args.unicode_font,
                    "unicode_font_file": args.unicode_font_file,
                    "sliders": slider_arguments(args.slider),
                }
            },
            dry_run=not args.apply,
        )
    except CombinedPatchError as exc:
        print(f"PATCH ERROR: {exc}")
        return 2
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
