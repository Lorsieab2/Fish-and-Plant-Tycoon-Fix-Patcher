from __future__ import annotations

from argparse import Namespace
import itertools
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import importlib.util
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fish_patcher
import four_gb
import plant_patcher
import tycoon_fix_patcher as combined
import tycoon_fix_patcher_gui as gui

SMALL_EXE = four_gb.small_exe()


class CombinedPatcherTests(unittest.TestCase):
    def test_exact_two_game_contract(self) -> None:
        self.assertEqual(list(combined.GAMES), ["fish", "plant"])
        self.assertEqual(combined.GAMES["fish"].exe_name, "Fish Tycoon.exe")
        self.assertEqual(combined.GAMES["plant"].exe_name, "Plant Tycoon.exe")
        self.assertEqual(
            combined.GAMES["fish"].modded_exe_name,
            "Fish Tycoon - Modded.exe",
        )
        self.assertEqual(
            combined.GAMES["plant"].modded_exe_name,
            "Plant Tycoon - Modded.exe",
        )

    def test_default_output_folders_are_separate_siblings(self) -> None:
        fish = combined.default_output_dir("fish", Path("C:/Games/Fish Tycoon"))
        plant = combined.default_output_dir("plant", Path("C:/Games/Plant Tycoon"))
        self.assertEqual(fish.as_posix(), "C:/Games/Fish Tycoon - Modded")
        self.assertEqual(plant.as_posix(), "C:/Games/Plant Tycoon - Modded")

    def test_chosen_parent_creates_only_exact_modded_folder_names(self) -> None:
        parent = Path("C:/My Modified Games")
        self.assertEqual(
            combined.output_dir_at("fish", parent).as_posix(),
            "C:/My Modified Games/Fish Tycoon - Modded",
        )
        self.assertEqual(
            combined.output_dir_at("plant", parent).as_posix(),
            "C:/My Modified Games/Plant Tycoon - Modded",
        )

    def test_find_game_in_parent_checks_root_and_immediate_children(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            fish_dir = root / "Installed Fish"
            fish_dir.mkdir()
            fish_exe = fish_dir / "Fish Tycoon.exe"
            fish_exe.write_bytes(b"fish")
            nested = fish_dir / "Too Deep"
            nested.mkdir()
            (nested / "Fish Tycoon.exe").write_bytes(b"ignored")
            self.assertEqual(
                combined.find_game_in_parent("fish", root),
                [fish_exe],
            )

    def test_find_game_in_parent_requires_exact_vanilla_name(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "Fish Tycoon - Modded.exe").write_bytes(b"modded")
            self.assertEqual(combined.find_game_in_parent("fish", root), [])

    def test_manifests_pin_exact_modded_executable_names(self) -> None:
        self.assertEqual(
            combined.load_manifest("fish")["output"]["exe_name"],
            "Fish Tycoon - Modded.exe",
        )
        self.assertEqual(
            combined.load_manifest("plant")["output"]["exe_name"],
            "Plant Tycoon - Modded.exe",
        )

    def test_apply_removes_vanilla_exe_name_from_modded_folder(self) -> None:
        for game_id, engine in (
            ("fish", fish_patcher),
            ("plant", plant_patcher),
        ):
            spec = combined.GAMES[game_id]
            with self.subTest(game=game_id), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                vanilla = root / spec.title
                output = root / spec.modded_folder_name
                vanilla.mkdir()
                source = vanilla / spec.vanilla_exe_name
                source.write_bytes(SMALL_EXE)
                (vanilla / "support.dat").write_bytes(b"support")
                args = Namespace(
                    game_dir=str(vanilla),
                    manifest=str(spec.manifest_path),
                    output_dir=str(output),
                    dry_run=False,
                    enable=[],
                    disable=None,
                    disable_all=True,
                )
                identity = {
                    "path": str(source),
                    "sha256": engine.sha256_file(source),
                }
                with mock.patch.object(
                    engine, "validate_original_executable", return_value=identity
                ):
                    self.assertEqual(engine.apply_manifest(args), 0)
                self.assertFalse((output / spec.vanilla_exe_name).exists())
                self.assertTrue((output / spec.modded_exe_name).is_file())
                self.assertEqual((output / "support.dat").read_bytes(), b"support")

    def test_current_manifest_versions_and_default_settings(self) -> None:
        fish = combined.load_manifest("fish")
        plant = combined.load_manifest("plant")
        self.assertEqual(fish["version"], "v1.3.0")
        self.assertEqual(plant["version"], "v1.1.0")
        self.assertEqual(
            list(combined.patch_settings("fish")),
            [
                "fix_vanilla_bugs",
                "crimson_comet_20_percent_cure",
                "unknown_chemical_three_uses",
                "universal_supply_slots",
                "golden_seahorse_repurchase",
                "bigger_tanks",
                "maximizable_window",
                "tank_greenhouse_counts",
                "optimize_prices",
                "ds_fish",
                "ds_store",
                "time_warp",
                "free_upgrades",
                "add_money",
                "everything_free",
                "extra_tanks",
                "extra_supply_slots",
                "multiple_ornaments",
                "unicode_ingame_fonts",
                "translations",
                "unicode_system_font",
                "copy_paste_text_boxes",
                "snail_curing_stack",
                "disable_c_cheat",
                "big_window",
                "sharp_picture",
                "slider_fish_sale_prices",
                "slider_fish_growth_speed",
                "slider_fish_sickness",
                "slider_fish_hunger",
                "slider_fish_store_prices",
                "blue_dead",
                "red_dead",
                "custom_save_folder",
                "time_controls",
            ],
        )
        self.assertEqual(
            list(combined.patch_settings("plant")),
            ["fix_vanilla_bugs", "no_old_age_plant_deaths", "seed_refresh_key", "add_missing_ldw_assets", "tank_greenhouse_counts", "new_flowers",
             "plant_upgrades", "sort_seeds", "optimize_prices", "time_warp", "free_upgrades", "add_money",
             "everything_free", "extra_greenhouses", "extra_nurseries", "extra_chemical_slots",
             "unicode_ingame_fonts", "translations", "unicode_system_font", "copy_paste_text_boxes",
             "greenhouse_click_deselect", "prune_zoom", "big_window", "sharp_picture", "slider_plant_sale_prices",
             "slider_plant_growth_speed", "slider_plant_infestation", "slider_plant_thirst", "slider_plant_store_prices",
             "blue_dead", "red_dead", "custom_save_folder", "time_controls"],
        )

    def test_unknown_chemical_text_is_corrected_in_both_languages(self) -> None:
        # The three-use setting changes what one purchase gives, so every
        # store description of it must say so, not only the English one.
        manifest = combined.load_manifest("fish")
        ids = {p["id"] for p in fish_patcher.active_patch_records(
            manifest, {"unknown_chemical_three_uses"})}
        self.assertIn("unknown_chemical_store_description_three_doses", ids)
        self.assertIn("unknown_chemical_store_description_three_doses_de", ids)
        german = next(p for p in manifest["patches"]
                      if p["id"] == "unknown_chemical_store_description_three_doses_de")
        text = bytes.fromhex("".join(german["replacement"].split()))
        self.assertEqual(text.rstrip(b"\0").decode("latin-1"), "Reicht f\u00fcr 3 Behandlungen.")

    def test_all_fish_setting_combinations_have_pinned_hashes(self) -> None:
        manifest = combined.load_manifest("fish")
        for key, digest in manifest["patched_sha256_by_settings"].items():
            self.assertTrue(key)
            self.assertEqual(len(digest), 64)

    def test_disable_all_is_supported_by_both_engines(self) -> None:
        args = Namespace(disable_all=True, enable=None, disable=None)
        self.assertEqual(
            fish_patcher.enabled_settings(combined.load_manifest("fish"), args),
            set(),
        )
        self.assertEqual(
            plant_patcher.enabled_settings(combined.load_manifest("plant"), args),
            set(),
        )

    def test_both_resource_sections_are_pinned_for_icon_preservation(self) -> None:
        for game_id in combined.GAMES:
            resource = combined.load_manifest(game_id)["target"]["resource_section"]
            self.assertEqual(resource["name"], ".rsrc")
            self.assertGreater(resource["size"], 0)
            self.assertEqual(len(resource["sha256"]), 64)

    def test_patch_ranges_apply_to_synthetic_guarded_inputs(self) -> None:
        for game_id, engine in (
            ("fish", fish_patcher),
            ("plant", plant_patcher),
        ):
            manifest = combined.load_manifest(game_id)
            enabled = set(combined.patch_settings(game_id))
            records = engine.active_patch_records(manifest, enabled)
            data = bytearray(int(manifest["target"]["size"]))
            for record in records:
                offset = engine.parse_int(record["offset"], "offset")
                expected = engine.parse_hex(record["expected"], "expected")
                data[offset : offset + len(expected)] = expected
            result, summary = engine.apply_patch_bytes(bytes(data), records)
            self.assertEqual(len(summary), len(records))
            for record in records:
                offset = engine.parse_int(record["offset"], "offset")
                replacement = engine.parse_hex(record["replacement"], "replacement")
                self.assertEqual(
                    result[offset : offset + len(replacement)], replacement
                )

    def test_restore_interface_is_exposed(self) -> None:
        self.assertTrue(callable(combined.restore_game))

    def test_requested_creator_description_is_exact(self) -> None:
        self.assertEqual(
            gui.CREATOR_DESCRIPTION,
            "🪴 Created with Codex AI, with contributions from Claude AI. Made with love by Lorsieab2 :) 🐟",
        )
        self.assertEqual(
            gui.CREATOR_TEXT,
            "Created with Codex AI, with contributions from Claude AI. Made with love by Lorsieab2 :)",
        )

    def test_supplied_picture_assets_are_used(self) -> None:
        self.assertEqual(gui.FISH_PICTURE_PATH, ROOT / "assets" / "fish.png")
        self.assertEqual(gui.PLANT_PICTURE_PATH, ROOT / "assets" / "plant.png")
        self.assertTrue(gui.FISH_PICTURE_PATH.is_file())
        self.assertTrue(gui.PLANT_PICTURE_PATH.is_file())
        source = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn('text="🐟🪴"', source)
        self.assertIn("self.iconphoto(True, self.window_icon, self.window_icon_small)", source)
        self.assertIn("image=self.plant_heading", source)
        self.assertIn("image=self.fish_heading", source)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "needs Pillow")
    def test_title_icons_are_each_games_own_icon_at_64_px(self) -> None:
        # The owner (2026-12-10, every patcher): the game's own icon at 64 px beside the title, at its own size.
        from PIL import Image
        for game, path in gui.TITLE_ICON_PATHS.items():
            with self.subTest(game=game):
                with Image.open(path) as im:
                    self.assertEqual(im.size, (64, 64))
                    self.assertEqual(im.mode, "RGBA")
                    self.assertGreater(im.getextrema()[3][1], 0)              # something drawn
        with Image.open(gui.TITLE_ICON_PATHS["fish"]) as im:                 # 32 px doubled: square 2x2 pixels
            px = im.load()
            self.assertTrue(all(px[x, y] == px[x + 1, y] == px[x, y + 1] == px[x + 1, y + 1]
                                for x in range(0, 64, 2) for y in range(0, 64, 2)))
        source = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(encoding="utf-8")
        self.assertLess(source.index("image=self.fish_heading"), source.index("image=self.plant_heading"))

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "needs Pillow")
    def test_window_icon_is_the_two_game_icons_side_by_side(self) -> None:
        # The owner: "put the fish tycoon icon on one side and the plant tycoon one on the other side".
        from PIL import Image
        for path, size in zip(gui.WINDOW_ICON_PATHS, (64, 32)):
            icon = Image.open(path).convert("RGBA")
            self.assertEqual(icon.size, (size, size))
            left = icon.crop((0, 0, size // 2, size)).getbbox()
            right = icon.crop((size // 2, 0, size, size)).getbbox()
            self.assertIsNotNone(left, path)
            self.assertIsNotNone(right, path)


class FinderAndRefusalTests(unittest.TestCase):
    def _install(self, root: Path, folder: str, exe: str) -> Path:
        directory = root / folder
        directory.mkdir(parents=True, exist_ok=True)
        (directory / exe).write_bytes(b"exe")
        return directory











    def test_unsupported_build_is_refused_with_the_supported_source(self) -> None:
        # A copy from anywhere else reaches the identity check and must be told
        # where the supported download lives, not just shown a hash mismatch.
        for module, manifest_name, exe_name in (
            (fish_patcher, "fish_manifest.json", "Fish Tycoon.exe"),
            (plant_patcher, "plant_manifest.json", "Plant Tycoon.exe"),
        ):
            manifest = module.read_json(ROOT / "data" / manifest_name)
            with tempfile.TemporaryDirectory() as raw:
                exe = Path(raw) / exe_name
                exe.write_bytes(b"a build this patcher does not support")
                with self.assertRaises(module.PatchError) as caught:
                    module.validate_original_executable(exe, manifest)
            self.assertIn("ldw.com", str(caught.exception))

    def test_gui_exposes_the_finder_and_preset_controls(self) -> None:
        for name in (
            "_build_detect_box",
            "_find_one",
            "_find_both",
            "_apply_detected",
            "_apply_preset",
            "_open_patch_selection_settings",
            "_set_busy",
        ):
            self.assertTrue(callable(getattr(gui.App, name)), name)
        source = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('text="Find Both in Parent Folder..."', source)
        self.assertNotIn("scan_for_games", source)
        for text in ("Select All Patches", "Default Patches", "Owner's Defaults",
                     "Deselect All Patches"):
            self.assertIn(f'("{text}", ', source)
        self.assertIn('text="Patch Selection Settings..."', source)
        # The page is taller than the window, so the body must stay scrollable, both ways.
        self.assertIn("scroll_both.ScrollFrame(self, padding=18)", source)
        self.assertNotIn('bind_all("<MouseWheel>"', source)


class ResourceSectionPinTests(unittest.TestCase):
    """Both engines enforce the .rsrc pin their manifests declare."""

    def _synthetic_pe(self) -> bytes:
        import struct

        data = bytearray(0x400)
        data[:2] = b"MZ"
        struct.pack_into("<I", data, 0x3C, 0x80)
        data[0x80:0x84] = b"PE\0\0"
        struct.pack_into("<HHI", data, 0x84, 0x14C, 1, 0x12345678)
        struct.pack_into("<H", data, 0x80 + 20, 0xE0)
        struct.pack_into("<H", data, 0x80 + 24, 0x10B)
        struct.pack_into("<I", data, 0x80 + 24 + 28, 0x400000)
        table = 0x80 + 24 + 0xE0
        data[table:table + 5] = b".rsrc"
        struct.pack_into("<II", data, table + 16, 0x100, 0x200)
        data[0x200:0x300] = b"R" * 0x100
        return bytes(data)

    def _manifest(self, data: bytes, resource_sha: str) -> dict:
        return {
            "target": {
                "size": len(data),
                "sha256": fish_patcher.sha256_bytes(data),
                "pe_timestamp": "0x12345678",
                "machine": "0x014C",
                "optional_magic": "0x010B",
                "image_base": "0x00400000",
                "resource_section": {
                    "name": ".rsrc", "offset": "0x200", "size": 0x100, "sha256": resource_sha,
                },
            }
        }

    def test_both_engines_check_the_resource_section(self) -> None:
        data = self._synthetic_pe()
        good = fish_patcher.sha256_bytes(data[0x200:0x300])
        for engine in (fish_patcher, plant_patcher):
            with self.subTest(engine=engine.__name__), tempfile.TemporaryDirectory() as raw:
                exe = Path(raw) / "game.exe"
                exe.write_bytes(data)
                identity = engine.validate_original_executable(exe, self._manifest(data, good))
                self.assertEqual(identity["resource_section_sha256"], good)
                with self.assertRaises(engine.PatchError) as caught:
                    engine.validate_original_executable(exe, self._manifest(data, "0" * 64))
                self.assertIn("resource section", str(caught.exception))


class SectionLayoutTests(unittest.TestCase):
    """Guards the PE section layout every setting combination produces.

    A patch that grows a section's VirtualSize past the next section's
    VirtualAddress makes an image the Windows loader refuses outright, with
    "This app can't run on your PC" and no other clue. These checks run against
    the layout recorded in the manifest, so they need no copy of the game.
    """

    def _layout(self, game_id: str) -> list[dict]:
        target = combined.load_manifest(game_id)["target"]
        return target.get("section_layout", [])

    def _tails(self, game_id: str) -> set[str]:
        manifest = combined.load_manifest(game_id)
        return set(fish_patcher.loader_tail_dlls(manifest, set(combined.patch_settings(game_id))))

    def _combinations(self, game_id: str):
        # Loader tails (Unicode Text, Translations, Copy and Paste...) only add a DLL to the
        # loader: no patch record names them (test_loader_tails_have_no_patch_records), so a
        # combination with them has exactly the records of the same combination without them.
        ids = sorted(set(combined.patch_settings(game_id)) - self._tails(game_id))
        for size in range(len(ids) + 1):
            for combo in itertools.combinations(ids, size):
                yield set(combo)

    def test_loader_tails_have_no_patch_records(self) -> None:
        for game_id in combined.GAMES:
            tails = self._tails(game_id)
            if game_id == "fish":
                self.assertTrue(tails)
            for patch in combined.load_manifest(game_id)["patches"]:
                named = set(patch.get("requires", [])) | set(patch.get("excludes", []))
                self.assertFalse(named & tails, (game_id, patch.get("id")))

    def test_fish_records_its_section_layout(self) -> None:
        layout = self._layout("fish")
        self.assertTrue(layout, "fish manifest must record target.section_layout")
        self.assertEqual(
            [section["name"] for section in layout],
            [".text", ".rdata", ".data", ".shr", ".rsrc"],
        )

    def test_no_setting_combination_overruns_the_next_section(self) -> None:
        for game_id in combined.GAMES:
            layout = self._layout(game_id)
            if not layout:
                continue
            engine = combined.GAMES[game_id].engine
            manifest = combined.load_manifest(game_id)
            # File offset of each section's VirtualSize field.
            size_fields = {
                int(section["header_offset"], 0) + 8: section["name"]
                for section in layout
            }
            for enabled in self._combinations(game_id):
                sizes = {
                    section["name"]: int(section["virtual_size"], 0)
                    for section in layout
                }
                for patch in engine.active_patch_records(manifest, enabled):
                    offset = int(str(patch["offset"]), 0)
                    name = size_fields.get(offset)
                    if name is None:
                        continue
                    raw = bytes.fromhex("".join(str(patch["replacement"]).split()))
                    self.assertEqual(len(raw), 4, f"{patch['id']} must write 4 bytes")
                    sizes[name] = int.from_bytes(raw, "little")
                ordered = sorted(
                    layout, key=lambda section: int(section["virtual_address"], 0)
                )
                for current, following in zip(ordered, ordered[1:]):
                    end = int(current["virtual_address"], 0) + sizes[current["name"]]
                    start = int(following["virtual_address"], 0)
                    self.assertLessEqual(
                        end,
                        start,
                        f"{game_id} [{combined.GAMES[game_id].engine.settings_key(enabled) or 'none'}]: "
                        f"{current['name']} ends at 0x{end:X}, past {following['name']} "
                        f"at 0x{start:X}",
                    )

    def test_every_combination_has_exactly_one_checksum_patch(self) -> None:
        # Two patches writing the same offset would be rejected at apply time,
        # and none at all leaves a stale checksum from the vanilla build.
        manifest = combined.load_manifest("fish")
        engine = combined.GAMES["fish"].engine
        for enabled in self._combinations("fish"):
            checksum_patches = [
                patch
                for patch in engine.active_patch_records(manifest, enabled)
                if str(patch["id"]).startswith("update_pe_checksum")
            ]
            # DS Fish, DS Store Items and the Maximizable window patch no
            # manifest bytes: the startup loader recomputes the checksum
            # itself, after every other change.
            loader_only = {"ds_fish", "ds_store", "time_warp", "free_upgrades", "add_money", "maximizable_window",
                           "optimize_prices", "tank_greenhouse_counts", "multiple_ornaments", "extra_tanks",
                           "extra_supply_slots", "unicode_ingame_fonts", "translations", "unicode_system_font",
                           "copy_paste_text_boxes"}
            expected = 0 if not (enabled - loader_only) else 1
            self.assertEqual(
                len(checksum_patches),
                expected,
                f"{engine.settings_key(enabled) or 'none'} has "
                f"{len(checksum_patches)} checksum patches, expected {expected}",
            )


class SettingWarningTests(unittest.TestCase):
    """A setting's warning is visible wherever the setting can be ticked."""

    def test_universal_slots_warning_is_shown_in_both_tabs(self) -> None:
        warning = combined.patch_settings("fish")["universal_supply_slots"]["warning"]
        self.assertIn("Use up slots 2-4", warning)
        self.assertNotIn("Use up slots 2-4", combined.patch_settings("fish")["universal_supply_slots"]["description"])
        with tempfile.TemporaryDirectory() as raw:
            with mock.patch.object(gui, "SETTINGS_PATH", Path(raw) / "patcher_local_settings.json"):
                # Skip only when there is no display at all; any failure while
                # building the patcher's own window must fail the test.
                import tkinter

                try:
                    tkinter.Tk().destroy()
                except tkinter.TclError as exc:
                    self.skipTest(f"no display for Tk: {exc}")
                app = gui.App()
                try:
                    app.withdraw()
                    app.game_choice.set("fish")
                    app._rebuild_one_game()
                    texts = []
                    pending = [app]
                    while pending:
                        widget = pending.pop()
                        pending.extend(widget.winfo_children())
                        try:
                            texts.append(str(widget.cget("text")))
                        except Exception:
                            continue
                    shown = [t for t in texts if t == f"Warning: {warning}"]
                    # Once in the One Game panel, once in the Both Games panel.
                    self.assertEqual(len(shown), 2)
                finally:
                    app.destroy()


class GuiOwnInterpreterTests(unittest.TestCase):
    """The patcher window keeps its images and variables in its own Tk interpreter.

    A Tk image or variable made without a master belongs to tkinter's default root: whichever
    Tk was made first and is still alive. With another root alive (a dialog's, or an earlier
    test's), the window's title-bar icon was made in that other interpreter, and iconphoto
    failed ("can't use pyimage9 as iconphoto: not a photo image"). This made the GUI tests fail
    or pass depending on which tests ran before them."""

    def test_the_window_builds_while_another_tk_root_is_alive(self) -> None:
        import tkinter

        try:
            other = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"no display for Tk: {exc}")
        other.withdraw()
        try:
            with tempfile.TemporaryDirectory() as raw:
                with mock.patch.object(gui, "SETTINGS_PATH", Path(raw) / "patcher_local_settings.json"):
                    app = gui.App()
                    try:
                        app.withdraw()
                        own = str(app.tk.call("image", "names"))
                        self.assertIn(str(app.window_icon), own)
                        self.assertNotIn(str(app.window_icon), str(other.tk.call("image", "names")))
                        self.assertIs(app.game_choice._root, app)
                        self.assertIs(app.status_var._root, app)
                        self.assertTrue(all(v._root is app for game in app.patch_vars.values() for v in game.values()))
                    finally:
                        app.destroy()
        finally:
            other.destroy()


class ReleasePackagingTests(unittest.TestCase):
    """The ZIP is what players actually get, so what it references must be in it."""

    def _release_files(self) -> set[str]:
        source = (ROOT / "scripts" / "build_release.py").read_text(encoding="utf-8")
        block = source.split("FILES = [", 1)[1].split("]", 1)[0]
        return set(re.findall(r'"([^"]+)"', block))

    def test_every_packaged_file_exists(self) -> None:
        for relative in self._release_files():
            self.assertTrue((ROOT / relative).is_file(), f"missing: {relative}")

    def test_readme_doc_links_are_packaged(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        packaged = self._release_files()
        for link in set(re.findall(r"\]\((docs/[^)#]+)\)", readme)):
            self.assertIn(link, packaged, f"README links {link}, which the ZIP omits")

    def test_documents_named_in_patch_notes_are_packaged(self) -> None:
        packaged = self._release_files()
        for game_id in combined.GAMES:
            manifest = combined.load_manifest(game_id)
            for patch in manifest["patches"]:
                for named in re.findall(r"docs/[A-Za-z0-9._-]+\.md", str(patch.get("note", ""))):
                    self.assertIn(
                        named,
                        packaged,
                        f"{patch['id']} points at {named}, which the ZIP omits",
                    )

    def test_technical_doc_version_matches_the_manifest(self) -> None:
        """A version in a shipped doc must not drift from the manifest it describes.

        The doc goes out in the release ZIP, so a stale heading tells a reader
        they are looking at an implementation that no longer exists.
        """
        heading = (ROOT / "docs" / "fish-tycoon-technical-details.md").read_text(
            encoding="utf-8"
        ).splitlines()[0]
        version = str(combined.load_manifest("fish")["version"])
        # Compare the whole version token, not a substring: "v1.2.10" occurs
        # inside "v1.2.100", so a containment check would accept a drifted
        # heading, which is the very thing this guard exists to catch.
        found = re.search(r"v\d+(?:\.\d+)*", heading)
        self.assertIsNotNone(found, f"no version token in heading {heading!r}")
        self.assertEqual(
            found.group(0),
            version,
            f"technical details heading names {found.group(0)}, manifest is {version}",
        )

    def test_no_shipped_doc_calls_a_working_setting_broken(self) -> None:
        # Guards against the reverse drift: a setting that now works still being
        # described as non-functional in the packaged docs.
        for name in ("README.md", "How to Use.txt"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("DOES NOT WORK", text)
            self.assertNotIn("does not work, leave it off", text.lower())

    def test_shipped_docs_give_the_real_save_location(self) -> None:
        # Both games name the save FOLDER after the executable
        # (GetModuleFileNameA) and the FILES after the game, as the owner's
        # own "Fish Tycoon - Modded\\Fish Tycoon1.ldw" saves show. The docs
        # once had this backwards.
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        howto = (ROOT / "How to Use.txt").read_text(encoding="utf-8")
        self.assertIn(r"Documents\LDW\<exe name>\<game name><number>.ldw", readme)
        self.assertIn(r"Documents\LDW\(exe name)\(game name)(number).ldw", howto)
        for text in (readme, howto):
            self.assertNotIn("Fish Tycoon - Modded1.ldw", text)

    def test_release_version_matches_the_changelog(self) -> None:
        source = (ROOT / "scripts" / "build_release.py").read_text(encoding="utf-8")
        version = re.search(r'VERSION = "([^"]+)"', source).group(1)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        newest = re.search(r"^## (v[\d.]+)", changelog, re.M).group(1)
        self.assertEqual(version, newest, "build_release VERSION and the newest CHANGELOG entry disagree")


class OutputRecognitionTests(unittest.TestCase):
    """Upgrading in place must keep working when the manifest id is revised."""

    CASES = (
        ("fish", fish_patcher, ".fish_tycoon_bug_fix_output.json",
         ["fish-tycoon-pc-fixes-v7", "fish-tycoon-pc-fixes-v8", "fish-tycoon-pc-fixes-v9", "fish-tycoon-pc-fixes-v10", "fish-tycoon-pc-fixes-v11", "fish-tycoon-pc-fixes-v12", "fish-tycoon-pc-fixes-v13"]),
        ("plant", plant_patcher, ".plant_tycoon_fix_output.json",
         ["plant-tycoon-pc-fixes-v1"]),
    )

    def test_previous_manifest_revisions_are_still_recognized(self) -> None:
        for game_id, engine, marker_name, shipped_ids in self.CASES:
            manifest = combined.load_manifest(game_id)
            for shipped in shipped_ids + [str(manifest["id"])]:
                with tempfile.TemporaryDirectory() as raw:
                    out = Path(raw)
                    (out / marker_name).write_text(
                        json.dumps({"manifest_id": shipped}), encoding="utf-8"
                    )
                    self.assertTrue(
                        engine.recognized_output(out, manifest),
                        f"{game_id} refuses to upgrade a folder written by {shipped}",
                    )

    def test_current_id_is_in_the_same_family_as_what_shipped(self) -> None:
        for game_id, engine, _marker, shipped_ids in self.CASES:
            manifest = combined.load_manifest(game_id)
            current = engine.output_family(manifest["id"])
            for shipped in shipped_ids:
                self.assertEqual(engine.output_family(shipped), current)

    def test_a_foreign_or_missing_marker_is_refused(self) -> None:
        manifest = combined.load_manifest("fish")
        for marker in (
            {"manifest_id": "plant-tycoon-pc-fixes-v1"},
            {"manifest_id": "something-else-v1"},
            {"manifest_id": ""},
            {},
        ):
            with tempfile.TemporaryDirectory() as raw:
                out = Path(raw)
                (out / ".fish_tycoon_bug_fix_output.json").write_text(
                    json.dumps(marker), encoding="utf-8"
                )
                self.assertFalse(fish_patcher.recognized_output(out, manifest), marker)
        with tempfile.TemporaryDirectory() as raw:
            self.assertFalse(fish_patcher.recognized_output(Path(raw), manifest))


class ExistingOutputFolderTests(unittest.TestCase):
    """An unrelated folder in the output's place is refused before any write."""

    ENGINES = (("fish", fish_patcher), ("plant", plant_patcher))

    def _game(self, root: Path, game_id: str) -> tuple[Path, Path]:
        spec = combined.GAMES[game_id]
        vanilla = root / spec.title
        vanilla.mkdir()
        (vanilla / spec.vanilla_exe_name).write_bytes(SMALL_EXE)
        return vanilla, root / "out" / spec.modded_folder_name

    def _identity(self, engine):
        return mock.patch.object(
            engine, "validate_original_executable", return_value={"path": "x", "sha256": "x"}
        )

    def _args(self, game_id: str, vanilla: Path, output: Path, dry_run: bool) -> Namespace:
        return Namespace(
            game_dir=str(vanilla), manifest=str(combined.GAMES[game_id].manifest_path),
            output_dir=str(output), dry_run=dry_run, enable=[], disable=None, disable_all=True,
        )

    def test_dry_run_refuses_an_unrecognized_output_folder(self) -> None:
        for game_id, engine in self.ENGINES:
            with self.subTest(game=game_id), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                vanilla, output = self._game(root, game_id)
                output.mkdir(parents=True)
                (output / "my notes.txt").write_text("not a patcher folder", encoding="utf-8")
                with self._identity(engine), self.assertRaises(engine.PatchError):
                    engine.apply_manifest(self._args(game_id, vanilla, output, dry_run=True))

    def test_a_refused_apply_writes_no_backup(self) -> None:
        for game_id, engine in self.ENGINES:
            with self.subTest(game=game_id), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                vanilla, output = self._game(root, game_id)
                output.mkdir(parents=True)
                with self._identity(engine), self.assertRaises(engine.PatchError):
                    engine.apply_manifest(self._args(game_id, vanilla, output, dry_run=False))
                self.assertEqual(sorted(p.name for p in output.parent.iterdir()), [output.name])

    def test_both_games_writes_neither_when_one_output_is_unrecognized(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            fish_vanilla, fish_output = self._game(root, "fish")
            plant_vanilla, plant_output = self._game(root, "plant")
            plant_output.mkdir(parents=True)
            configs = {
                "fish": {"vanilla_dir": fish_vanilla, "output_dir": fish_output, "enabled": []},
                "plant": {"vanilla_dir": plant_vanilla, "output_dir": plant_output, "enabled": []},
            }
            with self._identity(fish_patcher), self._identity(plant_patcher):
                with self.assertRaises(combined.CombinedPatchError):
                    combined.capture_run(configs, dry_run=False)
            self.assertFalse(fish_output.exists())

    def test_failed_swap_puts_the_previous_output_back(self) -> None:
        for game_id, engine in self.ENGINES:
            with self.subTest(game=game_id), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                vanilla, output = self._game(root, game_id)
                args = self._args(game_id, vanilla, output, dry_run=False)
                with self._identity(engine):
                    self.assertEqual(engine.apply_manifest(args), 0)
                (output / "player file.txt").write_text("keep me", encoding="utf-8")
                with self._identity(engine), mock.patch.object(
                    engine.os, "replace", side_effect=OSError("folder in use")
                ), self.assertRaises(OSError):
                    engine.apply_manifest(args)
                self.assertEqual(
                    (output / "player file.txt").read_text(encoding="utf-8"), "keep me"
                )


class PatchDetailTests(unittest.TestCase):
    """The per-patch detail the GUI shows must be complete and truthful."""

    def test_every_setting_has_detail_and_every_change_is_explained(self) -> None:
        for game_id in combined.GAMES:
            for setting_id in combined.patch_settings(game_id):
                details = combined.setting_patch_details(game_id, setting_id) + combined.setting_companion_details(
                    game_id, setting_id
                )
                files = combined.setting_asset_files(game_id, setting_id) + combined.setting_companion_files(
                    game_id, setting_id
                )
                self.assertTrue(details or files, f"{game_id}/{setting_id} has no detail")
                for detail in details:
                    self.assertTrue(
                        detail.note, f"{detail.id} has no note to show the reader"
                    )
                    self.assertGreater(detail.length, 0, detail.id)

    def test_virtual_addresses_match_the_known_layout(self) -> None:
        # VA = image base + file offset holds for both builds, and these two are
        # quoted throughout the docs, so they pin the mapping.
        plant = combined.setting_patch_details("plant", "no_old_age_plant_deaths")
        self.assertEqual([d.virtual_address for d in plant], [0x42E23B])
        fish = {
            d.file_offset: d.virtual_address
            for d in combined.setting_patch_details("fish", "crimson_comet_20_percent_cure")
        }
        self.assertEqual(fish[0x204CE], 0x4204CE)
        self.assertEqual(fish[0x1E11], 0x401E11)

    def test_each_location_is_listed_once(self) -> None:
        # A reader counts changes by location. Several manifest entries can
        # write the same place, differing only in which other settings are on;
        # listing each separately overstates what the setting does.
        for game_id in combined.GAMES:
            for setting_id in combined.patch_settings(game_id):
                offsets = [
                    d.file_offset
                    for d in combined.setting_patch_details(game_id, setting_id)
                ]
                self.assertEqual(
                    len(offsets),
                    len(set(offsets)),
                    f"{game_id}/{setting_id} lists a location more than once",
                )

    def test_shared_locations_say_that_variants_exist(self) -> None:
        # The Unknown Chemical count reset is written by more than one manifest
        # entry at 0x210B7; the reader should be told rather than shown a bare
        # duplicate or a silently dropped variant.
        detail = next(
            d
            for d in combined.setting_patch_details("fish", "unknown_chemical_three_uses")
            if d.file_offset == 0x210B7
        )
        self.assertIn("entries for this location", detail.note)

    def test_checksum_records_are_not_listed_as_changes(self) -> None:
        for game_id in combined.GAMES:
            for setting_id in combined.patch_settings(game_id):
                for detail in combined.setting_patch_details(game_id, setting_id):
                    self.assertNotIn("checksum", detail.id)
        self.assertIn("checksum", combined.setting_checksum_note("fish").lower())

    def test_detail_covers_every_behavioural_patch_of_a_setting(self) -> None:
        # Nothing a setting installs may be missing from what the reader sees.
        for game_id in combined.GAMES:
            manifest = combined.load_manifest(game_id)
            for setting_id in combined.patch_settings(game_id):
                installed = {
                    int(str(p["offset"]), 0)
                    for p in manifest["patches"]
                    if setting_id in (p.get("requires") or [])
                    and not str(p["id"]).startswith("update_pe_checksum")
                }
                shown = {d.file_offset for d in combined.setting_patch_details(game_id, setting_id)}
                self.assertEqual(
                    installed,
                    shown,
                    f"{game_id}/{setting_id}: detail omits {sorted(installed - shown)}",
                )

    def test_gui_renders_the_detail_behind_a_disclosure(self) -> None:
        source = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(encoding="utf-8")
        self.assertIn("_technical_details", source)
        self.assertIn("setting_patch_details", source)
        self.assertIn("Technical details", source)


class AssetMergeTests(unittest.TestCase):
    """Add Missing Assets merges bundled files into the output, and only then."""

    def _fixture(self, root: Path, enable: list[str]) -> tuple[Namespace, Path, Path]:
        manifest = combined.load_manifest("plant")
        bundle = root / "repo" / "assets" / "bundle"
        (bundle / "sounds").mkdir(parents=True)
        (bundle / "sounds" / "new.ogg").write_bytes(b"steam sound")
        (bundle / "images").mkdir()
        (bundle / "images" / "have.png").write_bytes(b"steam image")
        (bundle / "images" / "same.png").write_bytes(b"shared image")
        setting = next(s for s in manifest["settings"] if s["id"] == "add_missing_ldw_assets")
        setting["asset_merge"] = {
            "source": "assets/bundle",
            "files": [
                {"path": rel, "size": (bundle / rel).stat().st_size,
                 "sha256": plant_patcher.sha256_file(bundle / rel)}
                for rel in ("sounds/new.ogg", "images/have.png", "images/same.png")
            ],
        }
        manifest_path = root / "repo" / "data" / "plant_manifest.json"
        plant_patcher.write_json(manifest_path, manifest)

        vanilla = root / "Plant Tycoon"
        (vanilla / "images").mkdir(parents=True)
        (vanilla / "Plant Tycoon.exe").write_bytes(SMALL_EXE)
        (vanilla / "images" / "have.png").write_bytes(b"ldw image")
        (vanilla / "images" / "same.png").write_bytes(b"shared image")
        output = root / "Plant Tycoon - Modded"
        args = Namespace(
            game_dir=str(vanilla), manifest=str(manifest_path), output_dir=str(output),
            dry_run=False, enable=enable, disable=None, disable_all=True,
        )
        return args, output, bundle

    def _apply(self, args: Namespace) -> None:
        identity = {"path": "x", "sha256": "x"}
        with mock.patch.object(plant_patcher, "validate_original_executable", return_value=identity):
            self.assertEqual(plant_patcher.apply_manifest(args), 0)

    def test_merge_is_additive_and_never_replaces(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            args, output, _ = self._fixture(Path(raw), ["add_missing_ldw_assets"])
            self._apply(args)
            self.assertEqual((output / "sounds" / "new.ogg").read_bytes(), b"steam sound")
            self.assertEqual((output / "images" / "have.png").read_bytes(), b"ldw image")
            actions = {a["path"]: a["action"] for a in args.last_apply_summary["assets"]}
            self.assertEqual(actions, {
                "sounds/new.ogg": "added",
                "images/have.png": "kept game's version",
                "images/same.png": "identical, ignored",
            })

    def test_dry_run_reports_the_same_actions_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            args, output, _ = self._fixture(Path(raw), ["add_missing_ldw_assets"])
            args.dry_run = True
            self._apply(args)
            self.assertFalse(output.exists())
            actions = {a["path"]: a["action"] for a in args.last_apply_summary["assets"]}
            self.assertEqual(actions["sounds/new.ogg"], "would add")
            self.assertEqual(actions["images/same.png"], "identical, ignored")

    def test_disabling_and_repatching_removes_the_merged_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            args, output, _ = self._fixture(Path(raw), ["add_missing_ldw_assets"])
            self._apply(args)
            self.assertTrue((output / "sounds" / "new.ogg").is_file())
            args.enable = []
            self._apply(args)
            self.assertFalse((output / "sounds").exists())
            self.assertEqual((output / "images" / "have.png").read_bytes(), b"ldw image")

    def test_a_tampered_bundled_file_is_refused_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            args, output, bundle = self._fixture(Path(raw), ["add_missing_ldw_assets"])
            (bundle / "sounds" / "new.ogg").write_bytes(b"something else")
            with self.assertRaises(plant_patcher.PatchError):
                self._apply(args)
            self.assertFalse(output.exists())

    def test_asset_setting_does_not_change_the_pinned_exe_hash(self) -> None:
        manifest = combined.load_manifest("plant")
        both = {"no_old_age_plant_deaths", "add_missing_ldw_assets"}
        self.assertEqual(
            plant_patcher.expected_patched_hash(manifest, both),
            plant_patcher.expected_patched_hash(manifest, {"no_old_age_plant_deaths"}),
        )
        self.assertFalse(plant_patcher.active_patch_records(manifest, {"add_missing_ldw_assets"}))

    def test_shipped_bundle_matches_its_pins(self) -> None:
        manifest = combined.load_manifest("plant")
        plan = plant_patcher.asset_merge_plan(
            manifest, combined.GAMES["plant"].manifest_path, {"add_missing_ldw_assets"}
        )
        self.assertTrue(plan)
        root = ROOT.resolve()
        for item in plan:
            self.assertTrue(Path(item["source"]).resolve().is_relative_to(root), item["source"])

    def test_git_stores_every_bundled_file_byte_for_byte(self) -> None:
        # Line-ending conversion once stored Images/stylesheet.css with LF
        # endings, so every checkout without autocrlf failed its pin and the
        # default Plant Tycoon patch refused to run. The working copy on a
        # Windows machine looked correct, so compare what git itself stores.
        if not shutil.which("git") or not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        source = "assets/plant_tycoon_steam"
        paths = [f"{source}/{rel}" for rel in combined.setting_asset_files("plant", "add_missing_ldw_assets")]
        stored = dict(
            (line.split("\t", 1)[1], line.split()[1])
            for line in subprocess.run(
                ["git", "ls-files", "-s", "--", source], cwd=ROOT,
                capture_output=True, text=True, check=True,
            ).stdout.splitlines()
        )
        actual = subprocess.run(
            ["git", "hash-object", "--no-filters", "--stdin-paths"], cwd=ROOT,
            input="\n".join(paths) + "\n", capture_output=True, text=True, check=True,
        ).stdout.split()
        for path, blob in zip(paths, actual):
            self.assertEqual(stored.get(path), blob, f"git does not store {path} byte-for-byte")

    def test_bundle_source_outside_the_patcher_is_refused(self) -> None:
        manifest = combined.load_manifest("plant")
        setting = next(s for s in manifest["settings"] if s["id"] == "add_missing_ldw_assets")
        for bad in ("C:/Users/someone/Downloads/assets", "../outside", ""):
            setting["asset_merge"]["source"] = bad
            with self.subTest(source=bad), self.assertRaises(plant_patcher.PatchError):
                plant_patcher.asset_merge_plan(
                    manifest, combined.GAMES["plant"].manifest_path, {"add_missing_ldw_assets"}
                )


class SavedSettingsTests(unittest.TestCase):
    """A setting added in a later release must not load as unticked."""

    class _Var:
        def __init__(self, value=""):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    def _app(self):
        from types import SimpleNamespace

        app = SimpleNamespace(
            game_choice=self._Var("plant"),
            output_parent=self._Var(),
            path_vars={g: {k: self._Var() for k in ("vanilla", "output", "backup")} for g in combined.GAMES},
            patch_vars={
                g: {k: self._Var(bool(v.get("default", False))) for k, v in combined.patch_settings(g).items()}
                for g in combined.GAMES
            },
        )
        app._selected_settings = lambda game_id: gui.App._selected_settings(app, game_id)
        return app

    def _load(self, data: dict):
        app = self._app()
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "patcher_local_settings.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with mock.patch.object(gui, "SETTINGS_PATH", path):
                gui.App._load_settings(app)
        return {g: {k: v.get() for k, v in app.patch_vars[g].items()} for g in combined.GAMES}

    def test_v1_0_14_file_keeps_the_new_default_and_the_old_choices(self) -> None:
        loaded = self._load({"games": {
            "plant": {"enabled": ["no_old_age_plant_deaths"]},
            "fish": {"enabled": ["crimson_comet_20_percent_cure"]},
        }})
        self.assertTrue(loaded["plant"]["add_missing_ldw_assets"])
        self.assertTrue(loaded["plant"]["no_old_age_plant_deaths"])
        self.assertTrue(loaded["fish"]["crimson_comet_20_percent_cure"])
        self.assertFalse(loaded["fish"]["unknown_chemical_three_uses"])

    def test_v1_0_14_file_with_the_old_fix_off_keeps_it_off(self) -> None:
        loaded = self._load({"games": {"plant": {"enabled": []}}})
        self.assertFalse(loaded["plant"]["no_old_age_plant_deaths"])
        self.assertTrue(loaded["plant"]["add_missing_ldw_assets"])

    def test_a_saved_untick_of_the_new_setting_is_kept(self) -> None:
        app = self._app()
        app.patch_vars["plant"]["add_missing_ldw_assets"].set(False)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "patcher_local_settings.json"
            with mock.patch.object(gui, "SETTINGS_PATH", path):
                gui.App._save_settings(app)
                saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("add_missing_ldw_assets", saved["games"]["plant"]["known"])
        loaded = self._load(saved)
        self.assertFalse(loaded["plant"]["add_missing_ldw_assets"])
        self.assertTrue(loaded["plant"]["no_old_age_plant_deaths"])

    def test_an_unwritable_settings_file_does_not_block_closing_or_patching(self) -> None:
        # _close and _start both save first; an exception there left the
        # window impossible to close and the patch run never started. The
        # write failure is injected rather than made with chmod, which does
        # not stop an elevated (root) test run from writing.
        app = self._app()
        app.status_var = self._Var()
        app.log = mock.Mock()
        app.busy = False
        app.destroy = mock.Mock()
        app._save_settings = lambda: gui.App._save_settings(app)
        unwritable = mock.Mock()
        unwritable.write_text.side_effect = PermissionError(13, "Permission denied")
        with mock.patch.object(gui, "SETTINGS_PATH", unwritable), mock.patch.object(
            gui.messagebox, "showwarning"
        ) as warned:
            first = gui.App._save_settings(app)
            second = gui.App._save_settings(app)
            gui.App._close(app)
        self.assertEqual(unwritable.write_text.call_count, 3)
        self.assertIn("Could not save your settings", first)
        self.assertEqual(first, second)
        self.assertIn("Could not save your settings", app.status_var.get())
        # The status line is overwritten when a run starts, so the log keeps
        # one lasting copy per session, not one per click.
        self.assertEqual(app.log.insert.call_count, 1)
        self.assertIn("Could not save your settings", app.log.insert.call_args[0][1])
        # Closing tells the player before the window goes, then still closes.
        warned.assert_called_once()
        app.destroy.assert_called_once()

    def test_legacy_list_names_only_real_settings(self) -> None:
        for game_id, ids in gui.LEGACY_KNOWN_SETTINGS.items():
            self.assertTrue(set(ids) <= set(combined.patch_settings(game_id)), game_id)


class ReadOnlyGameFilesTests(unittest.TestCase):
    """A game installed with read-only files must still patch and restore."""

    ENGINES = (("fish", fish_patcher), ("plant", plant_patcher))

    @staticmethod
    def _read_only(path: Path) -> None:
        import os
        import stat

        os.chmod(path, stat.S_IREAD)

    @staticmethod
    def _writable(path: Path) -> bool:
        # The owner write bit mirrors the Windows read-only attribute. Unlike
        # os.access it does not report True for root on a read-only file.
        import stat

        return bool(path.stat().st_mode & stat.S_IWRITE)

    def _tree(self, raw: str, game_id: str) -> tuple[Path, Path, Namespace]:
        spec = combined.GAMES[game_id]
        root = Path(raw)
        vanilla = root / spec.title
        (vanilla / "Images").mkdir(parents=True)
        (vanilla / spec.vanilla_exe_name).write_bytes(SMALL_EXE)
        (vanilla / "Images" / "art.png").write_bytes(b"art")
        for path in (vanilla / spec.vanilla_exe_name, vanilla / "Images" / "art.png"):
            self._read_only(path)
        output = root / "out" / spec.modded_folder_name
        args = Namespace(
            game_dir=str(vanilla), manifest=str(spec.manifest_path), output_dir=str(output),
            dry_run=False, enable=[], disable=None, disable_all=True,
        )
        return vanilla, output, args

    def _cleanup(self, raw: str) -> None:
        import os
        import stat

        for path in Path(raw).rglob("*"):
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
        shutil.rmtree(raw)

    def _identity(self, engine, exe: Path):
        return mock.patch.object(
            engine, "validate_original_executable",
            return_value={"path": str(exe), "sha256": engine.sha256_file(exe)},
        )

    def test_read_only_game_patches_and_repatches(self) -> None:
        for game_id, engine in self.ENGINES:
            spec = combined.GAMES[game_id]
            raw = tempfile.mkdtemp()
            try:
                with self.subTest(game=game_id):
                    vanilla, output, args = self._tree(raw, game_id)
                    with self._identity(engine, vanilla / spec.vanilla_exe_name):
                        self.assertEqual(engine.apply_manifest(args), 0)
                        self.assertEqual(engine.apply_manifest(args), 0)
                    self.assertFalse((output / spec.vanilla_exe_name).exists())
                    self.assertTrue(self._writable(output / spec.modded_exe_name))
                    self.assertTrue(self._writable(output / "Images" / "art.png"))
                    # The vanilla folder itself is left exactly as it was.
                    self.assertFalse(self._writable(vanilla / spec.vanilla_exe_name))
            finally:
                self._cleanup(raw)

    def test_a_repatch_keeps_the_save_folders_choice_and_logs(self) -> None:
        # A re-patch rebuilds the copy from the unpatched game: the save folder's choice (else the game would
        # quietly save in Documents again), the companion's log and the switch log come along unchanged.
        import save_folder

        for (game_id, engine), folder in zip(self.ENGINES, save_folder.FILES_FOLDERS):
            spec = combined.GAMES[game_id]
            raw = tempfile.mkdtemp()
            try:
                with self.subTest(game=game_id):
                    vanilla, output, args = self._tree(raw, game_id)
                    with self._identity(engine, vanilla / spec.vanilla_exe_name):
                        self.assertEqual(engine.apply_manifest(args), 0)
                        kept = {
                            save_folder.CHOICE_FILE: save_folder.choice_text(r"D:\My Saves", previous="").encode(),
                            save_folder.LOG_FILE: "2026-12-12 09:00:00  using D:\\My Saves\r\n".encode(),
                            save_folder.SWITCH_LOG: "2026-12-12 09:00:00  Copy Everything Here Now: ok\r\n".encode(),
                        }
                        (output / folder).mkdir(exist_ok=True)
                        for name, data in kept.items():
                            (output / folder / name).write_bytes(data)
                        (output / folder / "not ours.txt").write_bytes(b"a file the patcher does not keep")
                        self.assertEqual(engine.apply_manifest(args), 0)
                    for name, data in kept.items():
                        self.assertEqual((output / folder / name).read_bytes(), data, name)
                    self.assertFalse((output / folder / "not ours.txt").exists())
                    exe = output / spec.modded_exe_name
                    self.assertEqual(save_folder.read_choice(exe).root, Path(r"D:\My Saves"))
                    self.assertEqual(save_folder.read_choice(exe).previous, "")
                    log = {"fish": "FishTycoonBugFixPatchLog.json", "plant": "PlantTycoonFixPatchLog.json"}[game_id]
                    report = json.loads((output / log).read_text(encoding="utf-8"))
                    self.assertEqual(report["save_folder_files_carried_over"],
                                     [f"{folder}\\{name}" for name in save_folder.CARRIED_OVER])
            finally:
                self._cleanup(raw)

    def test_a_first_patch_carries_nothing(self) -> None:
        import save_folder

        with tempfile.TemporaryDirectory() as raw:
            self.assertEqual(save_folder.carry_over(Path(raw) / "missing", Path(raw) / "new"), [])

    def test_a_failed_apply_leaves_no_staging_folder(self) -> None:
        for game_id, engine in self.ENGINES:
            spec = combined.GAMES[game_id]
            raw = tempfile.mkdtemp()
            try:
                with self.subTest(game=game_id):
                    vanilla, output, args = self._tree(raw, game_id)
                    # Fail after the staging copy exists: the post-write hash
                    # check of the staged EXE reports a mismatch.
                    with self._identity(engine, vanilla / spec.vanilla_exe_name), mock.patch.object(
                        engine, "sha256_file", return_value="0" * 64
                    ), self.assertRaises((OSError, engine.PatchError)):
                        engine.apply_manifest(args)
                    leftovers = [p.name for p in output.parent.iterdir() if "staging" in p.name]
                    self.assertEqual(leftovers, [])
            finally:
                self._cleanup(raw)

    def test_restore_replaces_a_read_only_modded_exe(self) -> None:
        for game_id, engine in self.ENGINES:
            spec = combined.GAMES[game_id]
            raw = tempfile.mkdtemp()
            try:
                with self.subTest(game=game_id):
                    vanilla, output, args = self._tree(raw, game_id)
                    with self._identity(engine, vanilla / spec.vanilla_exe_name):
                        engine.apply_manifest(args)
                    backup = Path(args.last_apply_summary["backup_dir"])
                    target = output / spec.modded_exe_name
                    target.write_bytes(b"patched bytes")
                    self._read_only(target)
                    restore = Namespace(backup_dir=str(backup), output_dir=str(output))
                    self.assertEqual(engine.restore_backup(restore), 0)
                    self.assertEqual(target.read_bytes(), SMALL_EXE)
            finally:
                self._cleanup(raw)


if __name__ == "__main__":
    unittest.main()
