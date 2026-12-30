#!/usr/bin/env python3
"""Manifest-driven offline patcher for the supported Windows Fish Tycoon build."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import long_paths
from picture_kit import styles as picture_styles
import os
import re
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile
from typing import Any
from datetime import datetime, timezone

import difficulty_sliders
import ds_fish_loader
import translations


# Shown whenever an executable fails the exact identity check, so the
# player is told which copy of the game is supported instead of being
# left with a bare hash mismatch.
SUPPORTED_SOURCE_HINT = (
    "This patcher supports only the free Windows download from "
    "https://ldw.com. Copies from other sources are not supported."
)


class PatchError(RuntimeError):
    pass


EXCLUDED_OUTPUT_NAMES = {"fish tycoon - copy.exe"}


def excluded_output_files(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name.casefold() in EXCLUDED_OUTPUT_NAMES}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise PatchError(f"Could not read JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PatchError(f"JSON root must be an object: {path}")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def parse_int(value: Any, field: str) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 0)
        except ValueError as exc:
            raise PatchError(f"{field} is not a valid integer: {value}") from exc
    raise PatchError(f"{field} must be an integer or 0x-prefixed string.")


def parse_hex(value: Any, field: str) -> bytes:
    if not isinstance(value, str):
        raise PatchError(f"{field} must be a hexadecimal string.")
    text = "".join(value.split())
    try:
        return bytes.fromhex(text)
    except ValueError as exc:
        raise PatchError(f"{field} contains invalid hexadecimal bytes.") from exc


def is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def make_writable(path: Path) -> None:
    """Clear the read-only attribute on every file beneath path.

    copytree keeps each file's attributes, so a game installed read-only
    produced a read-only staging copy: the copied vanilla EXE could not be
    deleted, patching failed, and the staging folder could not be cleaned up.
    The modded copy is the player's to run and re-patch, so it is writable.
    """
    for item in [path, *path.rglob("*")]:
        mode = item.stat().st_mode
        if not mode & stat.S_IWRITE:
            os.chmod(item, mode | stat.S_IWRITE)


def remove_tree(path: Path) -> None:
    """Delete a folder even when some of its files are read-only."""

    def retry_writable(function, name, _error):
        os.chmod(name, stat.S_IWRITE)
        function(name)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry_writable)
    else:
        shutil.rmtree(path, onerror=retry_writable)


def pe_identity(data: bytes) -> dict[str, int]:
    if len(data) < 0x100 or data[:2] != b"MZ":
        raise PatchError("Target is not a valid DOS/PE executable.")
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    if pe_offset + 0x58 > len(data) or data[pe_offset:pe_offset + 4] != b"PE\0\0":
        raise PatchError("Target does not contain a valid PE header.")
    machine = struct.unpack_from("<H", data, pe_offset + 4)[0]
    timestamp = struct.unpack_from("<I", data, pe_offset + 8)[0]
    optional_magic = struct.unpack_from("<H", data, pe_offset + 24)[0]
    image_base = struct.unpack_from("<I", data, pe_offset + 24 + 28)[0]
    return {
        "pe_offset": pe_offset,
        "machine": machine,
        "timestamp": timestamp,
        "optional_magic": optional_magic,
        "image_base": image_base,
    }


def pe_sections(data: bytes, identity: dict[str, int]) -> dict[str, dict[str, int]]:
    pe_offset = identity["pe_offset"]
    section_count = struct.unpack_from("<H", data, pe_offset + 6)[0]
    optional_size = struct.unpack_from("<H", data, pe_offset + 20)[0]
    table_offset = pe_offset + 24 + optional_size
    table_end = table_offset + section_count * 40
    if table_end > len(data):
        raise PatchError("PE section table extends beyond the executable.")

    sections: dict[str, dict[str, int]] = {}
    for index in range(section_count):
        offset = table_offset + index * 40
        name = data[offset:offset + 8].split(b"\0", 1)[0].decode("ascii", errors="replace")
        raw_size = struct.unpack_from("<I", data, offset + 16)[0]
        raw_offset = struct.unpack_from("<I", data, offset + 20)[0]
        if raw_offset + raw_size > len(data):
            raise PatchError(f"PE section {name!r} extends beyond the executable.")
        sections[name] = {"offset": raw_offset, "size": raw_size}
    return sections


def validate_original_executable(exe: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    target = manifest.get("target")
    if not isinstance(target, dict):
        raise PatchError("Manifest target section is missing.")
    if not exe.is_file():
        raise PatchError(f"Required executable was not found: {exe}")
    data = exe.read_bytes()
    expected_size = parse_int(target.get("size"), "target.size")
    if len(data) != expected_size:
        raise PatchError(
            f"Unsupported Fish Tycoon.exe size: {len(data)}; expected {expected_size}.\n"
            f"{SUPPORTED_SOURCE_HINT}"
        )
    actual_hash = sha256_bytes(data)
    expected_hash = str(target.get("sha256", "")).upper()
    if actual_hash != expected_hash:
        raise PatchError(
            "Unsupported Fish Tycoon.exe SHA-256.\n"
            f"Actual:   {actual_hash}\nExpected: {expected_hash}\n"
            f"{SUPPORTED_SOURCE_HINT}"
        )
    identity = pe_identity(data)
    checks = {
        "machine": parse_int(target.get("machine"), "target.machine"),
        "timestamp": parse_int(target.get("pe_timestamp"), "target.pe_timestamp"),
        "optional_magic": parse_int(target.get("optional_magic"), "target.optional_magic"),
        "image_base": parse_int(target.get("image_base"), "target.image_base"),
    }
    for key, expected in checks.items():
        if identity[key] != expected:
            raise PatchError(
                f"Unsupported PE {key}: 0x{identity[key]:X}; expected 0x{expected:X}."
            )

    expected_resource = target.get("resource_section")
    if not isinstance(expected_resource, dict):
        raise PatchError("Manifest target.resource_section is missing.")
    resource_name = str(expected_resource.get("name", ""))
    resource = pe_sections(data, identity).get(resource_name)
    if resource is None:
        raise PatchError(f"Required PE resource section was not found: {resource_name}")
    expected_resource_offset = parse_int(
        expected_resource.get("offset"), "target.resource_section.offset"
    )
    expected_resource_size = parse_int(
        expected_resource.get("size"), "target.resource_section.size"
    )
    if resource["offset"] != expected_resource_offset or resource["size"] != expected_resource_size:
        raise PatchError(
            "Unsupported PE resource section layout: "
            f"offset 0x{resource['offset']:X}, size {resource['size']}; expected "
            f"offset 0x{expected_resource_offset:X}, size {expected_resource_size}."
        )
    resource_hash = sha256_bytes(
        data[resource["offset"]:resource["offset"] + resource["size"]]
    )
    expected_resource_hash = str(expected_resource.get("sha256", "")).upper()
    if resource_hash != expected_resource_hash:
        raise PatchError(
            "Unsupported PE resource section SHA-256.\n"
            f"Actual:   {resource_hash}\nExpected: {expected_resource_hash}"
        )
    return {
        "path": str(exe.resolve()),
        "size": len(data),
        "sha256": actual_hash,
        "resource_section_sha256": resource_hash,
        **{key: f"0x{value:X}" for key, value in identity.items()},
    }


def manifest_settings(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = manifest.get("settings", [])
    if not isinstance(raw, list):
        raise PatchError("Manifest settings must be a list.")
    result: dict[str, dict[str, Any]] = {}
    for index, setting in enumerate(raw):
        if not isinstance(setting, dict) or not isinstance(setting.get("id"), str):
            raise PatchError(f"settings[{index}] is invalid.")
        result[setting["id"]] = setting
    return result


def enabled_settings(manifest: dict[str, Any], args: argparse.Namespace) -> set[str]:
    settings = manifest_settings(manifest)
    enabled = {key for key, value in settings.items() if bool(value.get("default", False))}
    if getattr(args, "disable_all", False):
        enabled.clear()
    asked = list(getattr(args, "enable", None) or [])
    for key in asked:
        if key not in settings:
            raise PatchError(f"Unknown setting: {key}")
        enabled.add(key)
    # Settings that exclude each other (`conflicts_settings`, e.g. the two Unicode text settings): asking
    # for one turns off the other it excludes when that one is only on by default; asking for both is refused.
    clashes: dict[str, set[str]] = {}
    for key, setting in settings.items():
        for other in setting.get("conflicts_settings", []) or []:
            clashes.setdefault(key, set()).add(other)
            clashes.setdefault(other, set()).add(key)
    for key in asked:
        both = sorted(other for other in clashes.get(key, ()) if other in asked)
        if both:
            names = ", ".join(str(settings[other].get("name", other)) for other in both)
            raise PatchError(f"{settings[key].get('name', key)} and {names} cannot both be on; choose one.")
    for key in asked:
        enabled -= clashes.get(key, set())
    for key in getattr(args, "disable", None) or []:
        if key not in settings:
            raise PatchError(f"Unknown setting: {key}")
        enabled.discard(key)
    return enabled


def check_setting_requirements(manifest: dict[str, Any], enabled: set[str]) -> None:
    """A setting that builds on another (`requires_settings`) needs it on too, and two settings
    that exclude each other (`conflicts_settings`, e.g. the two Unicode text settings) are never on
    together."""
    settings = manifest_settings(manifest)
    for key in sorted(enabled):
        needed = settings[key].get("requires_settings", [])
        if not isinstance(needed, list) or not all(isinstance(item, str) for item in needed):
            raise PatchError(f"{key}: requires_settings must be a string list.")
        missing = [item for item in needed if item not in enabled]
        if missing:
            names = ", ".join(str(settings.get(item, {}).get("name", item)) for item in missing)
            raise PatchError(f"{settings[key].get('name', key)} needs {names}; turn that on too.")
        clashes = settings[key].get("conflicts_settings", [])
        if not isinstance(clashes, list) or not all(isinstance(item, str) for item in clashes):
            raise PatchError(f"{key}: conflicts_settings must be a string list.")
        both = [item for item in clashes if item in enabled]
        if both:
            names = ", ".join(str(settings.get(item, {}).get("name", item)) for item in both)
            raise PatchError(f"{settings[key].get('name', key)} and {names} cannot both be on; choose one.")


def conflicting_settings(manifest: dict[str, Any]) -> dict[str, set[str]]:
    """Each setting's `conflicts_settings`, both ways round."""
    result: dict[str, set[str]] = {}
    for key, setting in manifest_settings(manifest).items():
        for other in setting.get("conflicts_settings", []) or []:
            result.setdefault(key, set()).add(other)
            result.setdefault(other, set()).add(key)
    return result


def loader_tail_dlls(manifest: dict[str, Any], enabled: set[str]) -> dict[str, str]:
    """{setting: DLL} for the enabled settings whose companion is a loader tail
    (src/ds_fish_loader.py, with_tails): left out of the pin key, added to the loader last."""
    settings = manifest_settings(manifest)
    result: dict[str, str] = {}
    for key in sorted(enabled):
        companion = settings.get(key, {}).get("companion")
        if isinstance(companion, dict) and companion.get("loader_tail"):
            if companion.get("startup_loader"):
                raise PatchError(f"{key}: a loader tail cannot also be a startup loader.")
            result[key] = str(companion["loader_tail"])
    return result


def pin_settings(manifest: dict[str, Any], enabled: set[str]) -> set[str]:
    """The settings whose combination the manifest pins: every enabled one but the loader tails."""
    return set(enabled) - set(loader_tail_dlls(manifest, enabled))


def loader_profile(manifest: dict[str, Any], enabled: set[str], game: str):
    """The startup loader these settings get (src/ds_fish_loader.py), or None when none."""
    profile_for = ds_fish_loader.plant_profile if game == "plant" else ds_fish_loader.fish_profile
    tails = loader_tail_dlls(manifest, enabled)
    core = set(enabled) - set(tails)
    base = profile_for(core) if needs_startup_loader(manifest, core) else None
    return ds_fish_loader.with_tails(game, base, list(tails.values())) if tails else base


def build_executable(
    manifest: dict[str, Any], original: bytes, enabled: set[str], game: str,
    patch_records, apply_bytes, expected_hash_for, key_for,
) -> tuple[bytes, list[dict[str, Any]], list[dict[str, str]], str]:
    """The patched executable for these settings, checked against the manifest's pins.

    The settings that are loader tails are left out first: the executable for the others is
    built exactly as before (patch records, then the startup loader the companions need) and
    must match their pin. Only then is the loader rebuilt over the same patched bytes with the
    tail DLLs added after the others. The 4 GB memory limit goes on last of all. Returns (executable, patch summary, loader summary,
    the pinned SHA-256 of the executable without the tails)."""
    profile_for = ds_fish_loader.plant_profile if game == "plant" else ds_fish_loader.fish_profile
    tails = loader_tail_dlls(manifest, enabled)
    core = enabled - set(tails)
    patches = patch_records(manifest, core)
    if [p.get("id") for p in patch_records(manifest, enabled)] != [p.get("id") for p in patches]:
        raise PatchError("A loader-tail setting must not change any patch record.")
    pre_loader, patch_summary = apply_bytes(original, patches)
    patched, loader_summary = pre_loader, []
    core_loader = needs_startup_loader(manifest, core)
    if core_loader:
        try:
            patched, loader_summary = ds_fish_loader.append_startup_loader(pre_loader, profile_for(core))
        except ds_fish_loader.LoaderError as exc:
            raise PatchError(f"Startup loader: {exc}.") from exc
    expected_hash = expected_hash_for(manifest, core)
    patched_hash = sha256_bytes(patched)
    changed = bool(patches) or bool(loader_summary)
    if changed and not expected_hash:
        raise PatchError(f"Manifest has no expected output hash for enabled settings: {key_for(core)}")
    if changed and patched_hash != expected_hash:
        raise PatchError(
            f"Patched output hash mismatch: {patched_hash}; expected {expected_hash}."
        )
    if tails:
        try:
            profile = ds_fish_loader.with_tails(
                game, profile_for(core) if core_loader else None, list(tails.values()))
            patched, loader_summary = ds_fish_loader.append_startup_loader(pre_loader, profile)
        except ds_fish_loader.LoaderError as exc:
            raise PatchError(f"Startup loader: {exc}.") from exc
    # Last, for every copy whatever its settings, so no pin above changes: 4 GB of memory instead of 2 GB.
    try:
        patched = ds_fish_loader.use_4gb(patched)
    except ds_fish_loader.LoaderError as exc:
        raise PatchError(f"4 GB memory limit: {exc}.") from exc
    return patched, patch_summary, loader_summary, expected_hash


def active_patch_records(manifest: dict[str, Any], enabled: set[str]) -> list[dict[str, Any]]:
    raw = manifest.get("patches")
    if not isinstance(raw, list):
        raise PatchError("Manifest patches must be a list.")
    result: list[dict[str, Any]] = []
    for index, patch in enumerate(raw):
        if not isinstance(patch, dict):
            raise PatchError(f"patches[{index}] is invalid.")
        requires = patch.get("requires", [])
        if not isinstance(requires, list) or not all(isinstance(item, str) for item in requires):
            raise PatchError(f"patches[{index}].requires must be a string list.")
        excludes = patch.get("excludes", [])
        if not isinstance(excludes, list) or not all(isinstance(item, str) for item in excludes):
            raise PatchError(f"patches[{index}].excludes must be a string list.")
        if all(item in enabled for item in requires) and not any(item in enabled for item in excludes):
            result.append(patch)
    return result


def settings_key(enabled: set[str]) -> str:
    return ",".join(sorted(enabled))


def companion_setting_ids(manifest: dict[str, Any]) -> set[str]:
    """Settings that ship a runtime companion (a DLL and its files) with the game."""
    return {
        key for key, value in manifest_settings(manifest).items()
        if isinstance(value.get("companion"), dict)
    }


def needs_startup_loader(manifest: dict[str, Any], enabled: set[str]) -> bool:
    settings = manifest_settings(manifest)
    return any(
        bool(settings[setting_id]["companion"].get("startup_loader"))
        for setting_id in enabled & companion_setting_ids(manifest)
    )


def companion_plan(
    manifest: dict[str, Any], manifest_path: Path, enabled: set[str]
) -> list[dict[str, Any]]:
    """Validate every file an enabled companion setting copies into the game.

    Each file is pinned by size and SHA-256 in the manifest and must resolve
    inside the patcher, so a damaged or swapped release file is refused
    before anything is written. A companion file goes to its own game-relative
    destination: the DLL into the patcher's folder beside the executable,
    images into the game's Images folder (which the game reads before ft.dat).
    """
    root = manifest_path.parent.parent
    plan: list[dict[str, Any]] = []
    settings = manifest_settings(manifest)
    for setting_id in sorted(enabled & companion_setting_ids(manifest)):
        companion = settings[setting_id]["companion"]
        declared = Path(str(companion.get("source", "")))
        source = (root / declared).resolve()
        if declared.is_absolute() or not declared.parts or not is_within(source, root):
            raise PatchError(f"{setting_id}: companion source must be a folder inside the patcher: {declared}")
        files = companion.get("files")
        if not isinstance(files, list) or not files:
            raise PatchError(f"{setting_id}: companion.files must be a non-empty list.")
        for index, entry in enumerate(files):
            relative = Path(str(entry.get("path", "")))
            destination = Path(str(entry.get("destination", "")))
            for label, value in (("path", relative), ("destination", destination)):
                if not value.parts or value.is_absolute() or ".." in value.parts:
                    raise PatchError(f"{setting_id}: files[{index}] has an unsafe {label}: {value}")
            bundled = source / relative
            if not bundled.is_file():
                raise PatchError(f"{setting_id}: companion file is missing: {bundled}")
            expected_size = parse_int(entry.get("size"), f"{setting_id}.files[{index}].size")
            expected_hash = str(entry.get("sha256", "")).upper()
            if bundled.stat().st_size != expected_size or sha256_file(bundled) != expected_hash:
                raise PatchError(f"{setting_id}: companion file failed its size/SHA-256 check: {bundled}")
            plan.append({
                "setting": setting_id,
                "source": bundled,
                "destination": destination.as_posix(),
                "sha256": expected_hash,
            })
    return plan


UNICODE_DLL = "Unicode Text.dll"
UNICODE_INI = "Unicode Text.ini"
UNICODE_SYSTEM_SETTING = "unicode_system_font"
UNICODE_INGAME_SETTING = "unicode_ingame_fonts"
COPY_PASTE_SETTING = "copy_paste_text_boxes"
DEFAULT_UNICODE_FONT = "Segoe UI"


def clean_font_name(font: str | None) -> str:
    """A font family name as the DLL reads it (one line, at most 63 letters), Segoe UI when empty."""
    name = " ".join(str(font or "").replace("=", " ").split())[:63].strip()
    return name or DEFAULT_UNICODE_FONT


FONT_FILE_SUFFIXES = (".ttf", ".otf", ".ttc")


def unicode_font_file(font_file: str | Path | None) -> Path | None:
    """The font file chosen in the Tools tab's "Unicode Font..." window, when it is a .ttf, .otf or
    .ttc that is there; else None (the family name alone is used)."""
    if not font_file:
        return None
    path = Path(str(font_file)).expanduser()
    return path if path.suffix.lower() in FONT_FILE_SUFFIXES and path.is_file() else None


def font_file_name(path: Path) -> str:
    """The name the font file gets beside the DLL (File= in Unicode Text.ini): one line, no "=",
    at most 120 characters, its suffix kept."""
    stem = " ".join(path.stem.replace("=", " ").split())[:116] or "font"
    return stem + path.suffix.lower()


def unicode_ini(manifest: dict[str, Any], enabled: set[str], font: str | None = None,
                font_file: str | Path | None = None) -> tuple[str, bytes] | None:
    """(destination, text) of the "Unicode Text.ini" written beside "Unicode Text.dll" when one of
    its settings is on (native/common/unicode_config.h): "Mode=ingame" for Render Unicode with
    In-Game Fonts, "Mode=system" and the chosen font for Use Unicode Font, "Mode=none" when only
    Copy and Paste in Text Boxes ships it; "Paste=1" with Copy and Paste in Text Boxes; "File=" the
    font file chosen in the "Unicode Font..." window, copied beside the DLL (install_unicode_ini) and
    loaded for the game only. Always written with the DLL, so a copy patched again with other
    settings does not keep the old mode."""
    settings = manifest_settings(manifest)
    for setting_id in sorted(enabled):
        companion = settings.get(setting_id, {}).get("companion")
        if not isinstance(companion, dict) or companion.get("loader_tail") != UNICODE_DLL:
            continue
        dll = next((f for f in companion.get("files", []) if Path(str(f.get("destination", ""))).name == UNICODE_DLL), None)
        if dll is None:
            continue
        folder = Path(str(dll["destination"])).parent.as_posix()
        if UNICODE_SYSTEM_SETTING in enabled:
            mode = "system"
        elif UNICODE_INGAME_SETTING in enabled:
            mode = "ingame"
        else:
            mode = "none"
        names = [str(settings[s].get("name", s)) for s in sorted(enabled)
                 if isinstance(settings.get(s, {}).get("companion"), dict)
                 and settings[s]["companion"].get("loader_tail") == UNICODE_DLL]
        paste = 1 if COPY_PASTE_SETTING in enabled else 0
        chosen = unicode_font_file(font_file)
        text = (f"; Written by the patcher for {', '.join(names)}.\r\n"
                f"[Unicode Text]\r\nMode={mode}\r\nFont={clean_font_name(font)}\r\nPaste={paste}\r\n")
        if chosen is not None:
            text += f"File={font_file_name(chosen)}\r\n"
        return f"{folder}/{UNICODE_INI}", text.encode("utf-8")
    return None


def install_unicode_ini(manifest: dict[str, Any], enabled: set[str], staging: Path, font: str | None,
                        font_file: str | Path | None = None) -> list[dict[str, Any]]:
    found = unicode_ini(manifest, enabled, font, font_file)
    if found is None:
        return []
    destination, data = found
    target = staging / Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    replaced = target.exists()
    target.write_bytes(data)
    summary = [{"setting": "unicode", "path": destination, "action": "replaced" if replaced else "added"}]
    chosen = unicode_font_file(font_file)
    if chosen is not None:
        # the chosen font file beside the DLL (the DLL loads it with AddFontResourceExW(FR_PRIVATE))
        name = font_file_name(chosen)
        copy = target.parent / name
        replaced = copy.exists()
        shutil.copyfile(chosen, copy)
        summary.append({"setting": "unicode", "path": f"{Path(destination).parent.as_posix()}/{name}",
                        "action": "replaced" if replaced else "added"})
    return summary


SHARP_PICTURE_SETTING = "sharp_picture"
SHARP_PICTURE_DLL = "Sharp Picture.dll"
SHARP_PICTURE_INI = "Sharp Picture.ini"
SHARP_PICTURE_FITS = ("bars", "stretch")
MAXIMIZABLE_WINDOW_SETTING = "maximizable_window"   # Fish's Stretch to Screen needs it (it maps the mouse)
# The Picture tab's styles ("Style=" in the ini; the owner, 2026-12-08): AI 4K Filter (the edge-directed filter, the
# default), Pixel-Sharp (whole-number blocks, seams blended). The old Upscaled Art style and its "Upscaled Art.dll"
# are retired (the owner, 2026-12-12: "if you mean the old upscaled art, sure retire it"); the HD renderer inside
# Sharp Picture.dll draws the HD art instead. A saved "upscaled-art" choice still loads: it is never offered, never
# written to the ini, and reads as the AI 4K Filter.
UPSCALED_ART_HIDDEN = True
SHARP_PICTURE_STYLES = tuple(k for k in picture_styles.KEYS
                             if not (UPSCALED_ART_HIDDEN and k == picture_styles.UPSCALED_ART))


def shown_style(style: str | None) -> str | None:
    """`style`, or the AI 4K Filter for a hidden one."""
    return picture_styles.AI_4K if UPSCALED_ART_HIDDEN and style == picture_styles.UPSCALED_ART else style


# HD art (the owner, 2026-12-11: "HD art: Disabled / 2x / 4x" on the Upscaling tab, Owner's Defaults 4x): the game's
# pictures redrawn 2x or 4x (the HD art pipeline; assets/hd_art/<ft|pt>/<k>x with listing.json) and drawn at their
# normal size by the HD renderer. Written as "HDScale=2" or "=4" into "Sharp Picture.ini" (nothing when Disabled, as
# the Virtual Villagers patcher writes it), and that scale's art copied into "<companion folder>/HD Art/<k>x".
HD_SCALES = (0, 2, 4)
HD_ART = Path(__file__).resolve().parents[1] / "assets" / "hd_art"
HD_ART_FOLDER = "HD Art"
HD_ART_GAMES = {"fish": "ft", "plant": "pt"}


def hd_scale_or_default(value) -> int:
    """An HD art scale as the settings hold it: 0 (Disabled), 2 or 4; anything else is 0."""
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    return value if isinstance(value, int) and not isinstance(value, bool) and value in HD_SCALES else 0


def sharp_picture_ini(manifest: dict[str, Any], enabled: set[str], fit: str | None = None,
                      style: str | None = None, strength=None, hd=None) -> tuple[str, bytes] | None:
    """(destination, text) of the "Sharp Picture.ini" written beside Plant Tycoon's "Sharp Picture.dll" when
    Sharp Full Screen Picture (AI 4K Filter) is on: "Stretch=1" when the Settings window chose stretch, else
    "Stretch=0" (black bars, the default). Always written with the DLL, so a copy patched again keeps no old
    choice. The Picture tab's style and AI 4K Filter Strength ("Strength=", 0..100; picture kit v5) too, and
    "HDScale=" when HD art is on."""
    if SHARP_PICTURE_SETTING not in enabled:
        return None
    companion = manifest_settings(manifest).get(SHARP_PICTURE_SETTING, {}).get("companion")
    if not isinstance(companion, dict) or companion.get("loader_tail") != SHARP_PICTURE_DLL:
        return None
    dll = next((f for f in companion.get("files", [])
                if Path(str(f.get("destination", ""))).name == SHARP_PICTURE_DLL), None)
    if dll is None:
        return None
    folder = Path(str(dll["destination"])).parent.as_posix()
    text = picture_styles.ini_text(shown_style(style), fit == "stretch", strength)
    k = hd_scale_or_default(hd)
    return f"{folder}/{SHARP_PICTURE_INI}", text + f"HDScale={k}\r\n".encode("ascii") if k else text


def install_sharp_picture_ini(manifest: dict[str, Any], enabled: set[str], staging: Path,
                              fit: str | None, style: str | None = None, strength=None,
                              hd=None) -> list[dict[str, Any]]:
    found = sharp_picture_ini(manifest, enabled, fit, style, strength, hd)
    if found is None:
        return []
    destination, data = found
    target = staging / Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    replaced = target.exists()
    target.write_bytes(data)
    return [{"setting": SHARP_PICTURE_SETTING, "path": destination, "action": "replaced" if replaced else "added"}]


def install_hd_art(manifest: dict[str, Any], enabled: set[str], staging: Path, hd, which: str,
                   art: Path | None = None, previous: Path | None = None,
                   state: dict | None = None) -> list[dict[str, Any]]:
    """The HD art at the chosen scale installed into "<companion folder>/HD Art/<k>x" of the staged copy by the HD
    art packager (src/fp_hd_art.py, VV's package_hd_art): listing.json, the checked PNGs, the BC3 .dds copies the
    build made, and the index.txt the HD renderer in Sharp Picture.dll reads. A picture is installed only when the
    staged copy's picture is the one it was made from (source_sha256), so a picture a mod changed keeps its original;
    a damaged or missing PNG is left out the same way (named in the log's "damaged"). With either dead-colour setting
    (Blue Dead, Red Dead) on, the dead sheets are left out of index.txt, so they draw from their own tinted pixels.
    HD art Disabled removes both scales' folders. A chosen scale whose art is not in the patcher's folder (its HD art
    ZIP, a separate release download, not unzipped there) installs nothing and is reported as "missing", naming the
    ZIP to download (hd_art_warnings), so it is never silent.

    `previous`, the modded copy this patch replaces: its installed art is reused when its record shows the same
    inputs and its files are unchanged, byte for byte what a full install writes (src/fast_repatch.py); `state` is
    filled with the record the new copy keeps in its marker file."""
    import fast_repatch
    import fp_hd_art
    k = hd_scale_or_default(hd)
    found = sharp_picture_ini(manifest, enabled)
    if found is None:
        return []
    folder = Path(found[0]).parent.as_posix()
    if Path(folder).as_posix() != fp_hd_art.FILES_FOLDER[which]:
        raise PatchError(f"HD art: the companion folder {folder!r} is not {fp_hd_art.FILES_FOLDER[which]!r}.")
    source = fp_hd_art.art_folder(which, k) if k and art is None else (
        Path(art) / HD_ART_GAMES[which] / f"{k}x" if k else None)
    if k == 0 or not (source / "listing.json").is_file():
        fp_hd_art.install(which, 0, staging)                    # nothing stale stays
        if k == 0:
            return []
        return [{"setting": SHARP_PICTURE_SETTING, "path": f"{folder}/{HD_ART_FOLDER}/{k}x", "action": "missing",
                 "pictures": 0, "download": fp_hd_art.release_label(which, k)}]
    dead = any(sid in enabled for sid in DEAD_COLOUR_SETTINGS)
    done_state: dict = {}
    done = fast_repatch.install_hd(which, k, staging, dead, source, previous, done_state)
    reused = done_state.pop("reused", False)    # in the report only: the marker file is the same either way
    if state is not None:
        state.update(done_state)
    entry = {"setting": SHARP_PICTURE_SETTING, "path": f"{folder}/{HD_ART_FOLDER}/{k}x", "action": "added",
             "pictures": done["pictures"], "kept_original": len(done["left_out"]) + len(done["blue_dead_left_out"]),
             "damaged": done["damaged"]}
    if reused:
        entry["reused"] = True                  # unchanged since the last patch: taken from the copy it replaces
    return [entry]


def hd_art_warnings(report: dict[str, Any]) -> list[str]:
    """One line per HD art scale a patch chose but could not install, its ZIP not in the patcher's folder: shown in
    the log and in the success window."""
    return [f"HD art {Path(item['path']).name} was chosen, but \"{item['download']}\" is not in the patcher's folder, "
            f"so this copy draws the game's own pictures. Download it from the release page, unzip it into the "
            f"patcher's folder (the one with the Launch .bat file) and patch again."
            for item in report.get("companion_files", ()) if item.get("action") == "missing" and item.get("download")]


DEAD_COLOUR_SETTINGS = {"blue_dead": "blue", "red_dead": "red"}
DEAD_COLOUR_INI = "Dead Colour.ini"


def install_dead_colour_ini(manifest: dict[str, Any], enabled: set[str], staging: Path) -> list[dict[str, Any]]:
    """Write "Dead Colour.ini" ("Colour=blue" or "Colour=red") beside the Blue Dead DLL for whichever of the two
    dead-colour settings is on; the DLL reads it (missing or unreadable means blue)."""
    chosen = next((c for sid, c in DEAD_COLOUR_SETTINGS.items() if sid in enabled), None)
    if chosen is None:
        return []
    settings = manifest_settings(manifest)
    dll = next((f for sid in DEAD_COLOUR_SETTINGS if sid in settings
                for f in (settings[sid].get("companion") or {}).get("files", [])), None)
    if dll is None:
        return []
    destination = f"{Path(str(dll['destination'])).parent.as_posix()}/{DEAD_COLOUR_INI}"
    target = staging / Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    replaced = target.exists()
    newline = chr(13) + chr(10)
    text = f"; Written by the patcher: the colour of dead fish and plants (blue or red).{newline}"            f"[Dead Colour]{newline}Colour={chosen}{newline}"
    target.write_bytes(text.encode("ascii"))
    return [{"setting": "blue_dead" if chosen == "blue" else "red_dead", "path": destination,
             "action": "replaced" if replaced else "added"}]


def install_companion_files(plan: list[dict[str, Any]], staging: Path) -> list[dict[str, Any]]:
    """Copy each planned companion file into the staged output, read back."""
    summary: list[dict[str, Any]] = []
    for item in plan:
        target = staging / Path(item["destination"])
        target.parent.mkdir(parents=True, exist_ok=True)
        replaced = target.exists()
        shutil.copy2(item["source"], target)
        if sha256_file(target) != item["sha256"]:
            raise PatchError(f"Companion file failed its post-write SHA-256 check: {target}")
        summary.append({
            "setting": item["setting"],
            "path": item["destination"],
            "action": "replaced" if replaced else "added",
        })
    return summary


def expected_patched_hash(manifest: dict[str, Any], enabled: set[str]) -> str:
    variants = manifest.get("patched_sha256_by_settings")
    if variants is not None:
        if not isinstance(variants, dict) or not all(isinstance(key, str) and isinstance(value, str) for key, value in variants.items()):
            raise PatchError("patched_sha256_by_settings must be a string-to-string object.")
        return str(variants.get(settings_key(enabled), "")).upper()
    return str(manifest.get("patched_sha256", "")).upper()


def apply_patch_bytes(data: bytes, patches: list[dict[str, Any]]) -> tuple[bytes, list[dict[str, Any]]]:
    output = bytearray(data)
    summary: list[dict[str, Any]] = []
    occupied: list[tuple[int, int, str]] = []
    for index, patch in enumerate(patches):
        patch_id = str(patch.get("id", f"patch_{index}"))
        offset = parse_int(patch.get("offset"), f"patches[{index}].offset")
        expected = parse_hex(patch.get("expected"), f"patches[{index}].expected")
        replacement = parse_hex(patch.get("replacement"), f"patches[{index}].replacement")
        if len(expected) != len(replacement):
            raise PatchError(f"{patch_id}: expected and replacement lengths differ.")
        end = offset + len(expected)
        if offset < 0 or end > len(output):
            raise PatchError(f"{patch_id}: patch range is outside the executable.")
        for prior_start, prior_end, prior_id in occupied:
            if offset < prior_end and end > prior_start:
                raise PatchError(f"{patch_id}: overlaps {prior_id}.")
        actual = bytes(output[offset:end])
        if actual != expected:
            raise PatchError(
                f"{patch_id}: target bytes do not match at file offset 0x{offset:X}.\n"
                f"Actual:   {actual.hex(' ').upper()}\nExpected: {expected.hex(' ').upper()}"
            )
        output[offset:end] = replacement
        occupied.append((offset, end, patch_id))
        summary.append(
            {
                "id": patch_id,
                "offset": f"0x{offset:X}",
                "length": len(expected),
                # Carried into the patch log so the record of a run explains
                # what each change actually does.
                "note": str(patch.get("note", "")),
                "expected": expected.hex(" ").upper(),
                "replacement": replacement.hex(" ").upper(),
            }
        )
    return bytes(output), summary


def resolve_paths(args: argparse.Namespace, manifest: dict[str, Any]) -> tuple[Path, Path, Path]:
    game_dir = Path(args.game_dir).expanduser().resolve()
    target = manifest["target"]
    exe_name = str(target.get("exe_name", "Fish Tycoon.exe"))
    exe = game_dir / exe_name
    output_cfg = manifest.get("output", {})
    default_folder = str(output_cfg.get("default_folder_name", "Fish Tycoon - Modded"))
    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if getattr(args, "output_dir", None)
        else game_dir.parent / default_folder
    )
    if not game_dir.is_dir():
        raise PatchError(f"Vanilla game folder does not exist: {game_dir}")
    if output_dir == game_dir or is_within(output_dir, game_dir):
        raise PatchError("The modded output folder must be separate from the vanilla game folder.")
    return game_dir, exe, output_dir


def output_names(
    manifest: dict[str, Any], enabled: set[str], output_dir: Path, default_exe: str
) -> tuple[Path, str]:
    """The modded folder and EXE for these settings.

    Settings that add new content (``"separate_output": true``) get their own
    copy, "<Game> - Modded Upgrades", beside the plain "<Game> - Modded", so the
    two never replace each other. A folder the user named themselves is kept;
    only the default name is swapped.
    """
    output_cfg = manifest.get("output", {})
    exe_name = str(output_cfg.get("exe_name", default_exe))
    settings = manifest_settings(manifest)
    if not any(settings.get(setting_id, {}).get("separate_output") for setting_id in enabled):
        return output_dir, exe_name
    folder = output_cfg.get("upgrades_folder_name")
    exe = output_cfg.get("upgrades_exe_name")
    if not folder or not exe:
        return output_dir, exe_name
    default_folder = str(output_cfg.get("default_folder_name", ""))
    if output_dir.name.casefold() == default_folder.casefold():
        output_dir = output_dir.parent / str(folder)
    return output_dir, str(exe)


def output_family(identifier: Any) -> str:
    """Drop the trailing -v<N> revision from a manifest id.

    Output folders are recognized by family, not by exact id. Every manifest
    revision bump would otherwise orphan the folders written by the previous
    release, and the patcher would refuse to replace them.
    """
    return re.sub(r"-v\d+$", "", str(identifier or ""))


def recognized_output(path: Path, manifest: dict[str, Any]) -> bool:
    marker = path / ".fish_tycoon_bug_fix_output.json"
    if not marker.is_file():
        return False
    try:
        value = read_json(marker)
    except PatchError:
        return False
    family = output_family(manifest.get("id"))
    return bool(family) and output_family(value.get("manifest_id")) == family


def refuse_unrecognized_output(output_dir: Path, manifest: dict[str, Any]) -> None:
    # looked at as it is written to (a path past 260 characters too): exists() of the plain path says no there
    there = long_paths.extended(output_dir)
    if there.exists() and not recognized_output(there, manifest):
        raise PatchError(
            f"Output folder already exists and is not recognized as this patcher's output: {output_dir}"
        )


def notify_windows_shell_file_changed(path: Path) -> bool:
    """Ask Explorer to discard a stale cached icon for the replaced EXE path."""
    if os.name != "nt":
        return False
    try:
        shell32 = ctypes.windll.shell32
        # SHCNE_UPDATEITEM, SHCNF_PATHW | SHCNF_FLUSH
        shell32.SHChangeNotify(0x00002000, 0x00001005, str(path), None)
        return True
    except Exception:
        return False


def apply_manifest(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).expanduser().resolve()
    manifest = read_json(manifest_path)
    game_dir, vanilla_exe, output_dir = resolve_paths(args, manifest)
    identity = validate_original_executable(vanilla_exe, manifest)
    enabled = enabled_settings(manifest, args)
    output_dir, output_exe_name = output_names(manifest, enabled, output_dir, "Fish Tycoon - Modded.exe")
    check_setting_requirements(manifest, enabled)
    original = vanilla_exe.read_bytes()
    # The companions' loader goes on last, over the patched bytes: one new read/execute
    # section and the C runtime's call of WinMain routed through it (src/ds_fish_loader.py).
    # It loads DS Fish's DLL when that is on (which loads the Maximizable window's), else the
    # window's; a loader-tail DLL (Unicode Text) after them all.
    patched, patch_summary, loader_summary, _pin = build_executable(
        manifest, original, enabled, "fish", active_patch_records, apply_patch_bytes,
        expected_patched_hash, settings_key)
    patched_hash = sha256_bytes(patched)
    companions = companion_plan(manifest, manifest_path, enabled)
    # Checked before anything is written, and in a dry run too, so a Both
    # Games run cannot write one game's folder and then refuse the other's.
    refuse_unrecognized_output(output_dir, manifest)

    report = {
        "operation": "dry-run" if args.dry_run else "apply",
        "timestamp_utc": utc_now(),
        "manifest": str(manifest_path),
        "manifest_id": manifest.get("id"),
        "manifest_version": manifest.get("version"),
        "vanilla_game_dir": str(game_dir),
        "output_dir": str(output_dir),
        "output_exe_name": output_exe_name,
        "target": identity,
        "enabled_settings": sorted(enabled),
        "patches": patch_summary,
        "startup_loader": loader_summary,
        "companion_files": [
            {"setting": item["setting"], "path": item["destination"], "action": "would add"}
            for item in companions
        ],
        "output_exe_sha256": patched_hash,
        "memory_limit": "4 GB (large address aware)",
    }
    if args.dry_run:
        args.last_apply_summary = report
        print(json.dumps(report, indent=2))
        print("DRY RUN PASS: exact executable identity, all patch bytes and all companion files validated; no files written.")
        return 0

    # Every file operation below uses the extended-length path form, so a deep
    # output location never fails with "path too long" (src/long_paths.py).
    output_fs = long_paths.extended(output_dir)
    game_fs = long_paths.extended(game_dir)
    output_parent = output_fs.parent
    output_parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = output_parent / ".fish_tycoon_patch_backups" / stamp
    suffix = 1
    while backup_dir.exists():
        backup_dir = output_parent / ".fish_tycoon_patch_backups" / f"{stamp}_{suffix:02d}"
        suffix += 1
    backup_dir.mkdir(parents=True)
    backup_exe = backup_dir / vanilla_exe.name
    shutil.copy2(vanilla_exe, backup_exe)
    backup_manifest = {
        "format": 1,
        "created_utc": utc_now(),
        "manifest_id": manifest.get("id"),
        "original_game_dir": str(game_dir),
        "output_dir": str(output_dir),
        "source_exe_name": vanilla_exe.name,
        "output_exe_name": output_exe_name,
        "original_sha256": identity["sha256"],
        "backup_exe": backup_exe.name,
    }
    write_json(backup_dir / "fish_tycoon_patch_backup_manifest.json", backup_manifest)

    loop = long_paths.copy_loop(game_fs, output_parent)    # the copy goes through links; only a loop is refused
    if loop:
        raise PatchError(f"The game folder cannot be copied: {loop}. Remove or change that link, or choose another "
                         "folder for the modded copy.")
    staging = Path(tempfile.mkdtemp(prefix=".ftfp-staging-", dir=output_parent))
    try:
        shutil.rmtree(staging)
        shutil.copytree(game_fs, staging, ignore=excluded_output_files)
        make_writable(staging)
        copied_vanilla_exe = staging / vanilla_exe.name
        if copied_vanilla_exe.is_file() and copied_vanilla_exe.name != output_exe_name:
            copied_vanilla_exe.unlink()
        staged_exe = staging / output_exe_name
        staged_exe.write_bytes(patched)
        if sha256_file(staged_exe) != patched_hash:
            raise PatchError("Staged executable failed its post-write SHA-256 check.")
        report["companion_files"] = install_companion_files(companions, staging)
        if "translations" in enabled:          # the language chosen on the Tools tab (src/translations.py)
            translations.write_choice_into(staging, "fish")
        report["companion_files"] += install_unicode_ini(manifest, enabled, staging, getattr(args, "unicode_font", None),
                                                         getattr(args, "unicode_font_file", None))
        # the Upscaling tab's style and Picture size. Stretch to Screen needs Maximizable Window (it maps the mouse for
        # the stretched picture and reads the same Stretch= key); without it the picture size is Off (bars).
        fit = getattr(args, "sharp_picture_fit", None) if MAXIMIZABLE_WINDOW_SETTING in enabled else "bars"
        report["companion_files"] += install_sharp_picture_ini(manifest, enabled, staging, fit,
                                                               getattr(args, "sharp_picture_style", None),
                                                               getattr(args, "sharp_picture_strength", None),
                                                               getattr(args, "sharp_picture_hd", None))
        hd_state: dict = {}
        report["companion_files"] += install_hd_art(manifest, enabled, staging, getattr(args, "sharp_picture_hd", None),
                                                    "fish", previous=output_fs if output_fs.is_dir() else None,
                                                    state=hd_state)
        report["companion_files"] += install_dead_colour_ini(manifest, enabled, staging)
        report["companion_files"] += difficulty_sliders.install_ini("fish", manifest, enabled, staging,
                                                                    getattr(args, "sliders", None))
        report["backup_dir"] = str(long_paths.plain(backup_dir))
        report["output_exe"] = str(output_dir / output_exe_name)
        # A re-patch rebuilds the copy: the save folder's choice and logs come along (src/save_folder.py).
        import save_folder
        report["save_folder_files_carried_over"] = save_folder.carry_over(output_fs, staging)
        write_json(staging / ".fish_tycoon_bug_fix_output.json", {
            "manifest_id": manifest.get("id"),
            "manifest_version": manifest.get("version"),
            "created_utc": utc_now(),
            "vanilla_game_dir": str(game_dir),
            "backup_dir": str(long_paths.plain(backup_dir)),
            **({"hd_art_install": hd_state} if hd_state else {}),   # what the next patch may reuse (fast_repatch)
        })
        write_json(staging / "FishTycoonBugFixPatchLog.json", report)

        refuse_unrecognized_output(output_dir, manifest)
        # The copy's executables before the patch (a player may have renamed one with a dot) and after it.
        exe_names = sorted({p.name for p in output_fs.glob("*.exe")} if output_fs.is_dir() else set())
        exe_names.append(output_exe_name)
        previous = backup_dir / "previous_output"
        if output_fs.exists():
            shutil.move(str(output_fs), str(previous))
        try:
            os.replace(staging, output_fs)
        except OSError:
            # Put the previous modded folder back rather than leave the player
            # with none; it would otherwise survive only inside the backup.
            if previous.exists() and not output_fs.exists():
                shutil.move(str(previous), str(output_fs))
            raise
        # A dotted executable name: the earlier companions kept their data under the name up to its LAST dot,
        # this version's read it under the FIRST (as the game): carried over, copied, never moved or replaced.
        carried = save_folder.carry_last_dot_data(output_fs, exe_names, "Fish Tycoon")
        report["last_dot_data_carried_over"] = [carry.report() for carry in carried]
        for carry in carried:
            for line in carry.lines():
                print(line)
        report["base_game_icon_resources_preserved"] = True
        report["windows_shell_icon_refresh_requested"] = notify_windows_shell_file_changed(
            output_dir / output_exe_name
        )
        write_json(output_fs / "FishTycoonBugFixPatchLog.json", report)
    except Exception:
        if staging.exists():
            try:
                remove_tree(staging)
            except OSError:
                pass
        raise

    print(json.dumps(report, indent=2))
    for warning in hd_art_warnings(report):
        print(f"WARNING: {warning}")
    print(f"PATCH PASS: created separate modded game folder: {output_dir}")
    args.last_apply_summary = report
    return 0


def restore_backup(args: argparse.Namespace) -> int:
    backup_dir = Path(args.backup_dir).expanduser().resolve()
    manifest_path = backup_dir / "fish_tycoon_patch_backup_manifest.json"
    backup = read_json(manifest_path)
    source_exe_name = str(
        backup.get("source_exe_name", backup.get("exe_name", "Fish Tycoon.exe"))
    )
    output_exe_name = str(
        backup.get("output_exe_name", backup.get("exe_name", "Fish Tycoon - Modded.exe"))
    )
    backup_exe = backup_dir / str(backup.get("backup_exe", source_exe_name))
    expected_hash = str(backup.get("original_sha256", "")).upper()
    if not backup_exe.is_file() or sha256_file(backup_exe) != expected_hash:
        raise PatchError("Backup executable is missing or failed its SHA-256 check.")
    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir
        else Path(str(backup.get("output_dir", ""))).resolve()
    )
    if not output_dir.is_dir():
        raise PatchError(f"Restore output folder does not exist: {output_dir}")
    target = output_dir / output_exe_name
    temp = output_dir / f".{output_exe_name}.restore.tmp"
    shutil.copy2(backup_exe, temp)
    make_writable(temp)
    if target.exists():
        # Replacing a read-only file fails on Windows.
        make_writable(target)
    os.replace(temp, target)
    if sha256_file(target) != expected_hash:
        raise PatchError("Restored executable failed its SHA-256 check.")
    report = {
        "operation": "restore",
        "timestamp_utc": utc_now(),
        "backup_dir": str(backup_dir),
        "restored_exe": str(target),
        "sha256": expected_hash,
    }
    write_json(output_dir / "FishTycoonBugFixRestoreLog.json", report)
    print(json.dumps(report, indent=2))
    print(f"RESTORE PASS: restored original executable in {output_dir}")
    return 0


def list_settings(args: argparse.Namespace) -> int:
    manifest = read_json(Path(args.manifest).expanduser().resolve())
    for setting_id, value in manifest_settings(manifest).items():
        print(f"{setting_id}\tdefault={bool(value.get('default', False))}\t{value.get('name', '')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline Fish Tycoon PC bug-fix patcher")
    commands = parser.add_subparsers(dest="command", required=True)
    apply_cmd = commands.add_parser("apply", help="Validate and create a separate patched game folder")
    apply_cmd.add_argument("--game-dir", required=True)
    apply_cmd.add_argument("--manifest", required=True)
    apply_cmd.add_argument("--output-dir")
    apply_cmd.add_argument("--dry-run", action="store_true")
    apply_cmd.add_argument("--enable", action="append")
    apply_cmd.add_argument("--unicode-font", help="Use Unicode Font: the Windows font family (default Segoe UI)")
    apply_cmd.add_argument("--unicode-font-file", help="Use Unicode Font: a .ttf, .otf or .ttc font file, copied "
                                                       "beside Unicode Text.dll and loaded for the game only")
    apply_cmd.add_argument("--disable", action="append")
    apply_cmd.add_argument("--disable-all", action="store_true")
    apply_cmd.set_defaults(func=apply_manifest)
    restore_cmd = commands.add_parser("restore", help="Restore an output EXE from a patcher backup")
    restore_cmd.add_argument("--backup-dir", required=True)
    restore_cmd.add_argument("--output-dir")
    restore_cmd.set_defaults(func=restore_backup)
    settings_cmd = commands.add_parser("settings", help="List manifest settings")
    settings_cmd.add_argument("--manifest", required=True)
    settings_cmd.set_defaults(func=list_settings)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except PatchError as exc:
        print(f"PATCH ERROR: {exc}")
        return 2
    except Exception as exc:
        print(f"UNEXPECTED ERROR: {exc}")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
