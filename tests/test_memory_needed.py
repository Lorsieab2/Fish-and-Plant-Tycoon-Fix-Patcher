"""4 GB for every modded copy, and the patcher's message about the memory the games need (the owner, 2026-12-30)."""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import ds_fish_loader  # noqa: E402
import fish_patcher  # noqa: E402
import memory_needed  # noqa: E402
import plant_patcher  # noqa: E402
import tycoon_fix_patcher as combined  # noqa: E402
import tycoon_fix_patcher_gui as gui  # noqa: E402
from ldw_paths import VANILLA_GAMES  # noqa: E402

GIB = 2 ** 30


def small_pe(flags: int = 0x0103, extra: bytes = b"") -> bytes:
    data = bytearray(0x200)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", data, 0x80 + 22, flags)
    return bytes(data) + extra


class FourGigabytes(unittest.TestCase):
    def test_only_the_flag_and_the_checksum_change(self) -> None:
        for extra in (b"", b"odd"):
            before = small_pe(extra=extra)
            after = ds_fish_loader.use_4gb(before)
            self.assertEqual(struct.unpack_from("<H", after, 0x80 + 22)[0], 0x0123)
            self.assertEqual(struct.unpack_from("<I", after, 0x80 + 88)[0], ds_fish_loader.pe_checksum(after))
            changed = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
            self.assertLessEqual(changed, {0x80 + 22, *range(0x80 + 88, 0x80 + 92)})
            self.assertEqual(ds_fish_loader.use_4gb(after), after)

    def test_something_else_than_a_program_is_refused(self) -> None:
        for data in (b"", b"test executable", b"MZ" + bytes(0x100), small_pe()[:0x90]):
            with self.assertRaises(ds_fish_loader.LoaderError):
                ds_fish_loader.use_4gb(data)

    def test_both_games_with_every_default_and_with_nothing_ticked(self) -> None:
        for game, patcher in (("fish", fish_patcher), ("plant", plant_patcher)):
            exe = VANILLA_GAMES / combined.GAMES[game].title / combined.GAMES[game].vanilla_exe_name
            if not exe.is_file():
                self.skipTest("no vanilla games")
            manifest, original = combined.load_manifest(game), exe.read_bytes()
            defaults = set(gui.preset_selection("default_patches", game))
            key = (lambda core, m=manifest: patcher.settings_key(core, m)) if game == "plant" else patcher.settings_key
            for enabled in (set(), defaults):
                with self.subTest(game=game, settings=len(enabled)):
                    built = fish_patcher.build_executable(
                        manifest, original, enabled, game, patcher.active_patch_records, patcher.apply_patch_bytes,
                        patcher.expected_patched_hash, key)[0]
                    pe = struct.unpack_from("<I", built, 0x3C)[0]
                    self.assertTrue(struct.unpack_from("<H", built, pe + 22)[0] & 0x20)
                    self.assertEqual(struct.unpack_from("<I", built, pe + 88)[0], ds_fish_loader.pe_checksum(built))


class TheMessage(unittest.TestCase):
    def test_every_game_and_hd_art_choice_has_its_numbers(self) -> None:
        for game in combined.GAMES:
            for scale, _label in gui.PICTURE_HD_CHOICES:
                memory, graphics = memory_needed.NEEDED[game][scale]
                self.assertGreater(memory, 0)
                self.assertGreater(graphics, 0)
                self.assertIn(memory_needed.line(game, scale), memory_needed.message({game: scale}, None))

    def test_what_it_says(self) -> None:
        text = memory_needed.message({"fish": 0, "plant": 4}, (32 * GIB, 16 * GIB))
        self.assertIn("Fish Tycoon (no HD art): about 300 MB of memory and up to 300 MB of graphics memory.", text)
        self.assertIn("Plant Tycoon (4x HD art): about 600 MB of memory and up to 1.8 GB of graphics memory.", text)
        self.assertIn("This PC has 32 GB of memory, 16.0 GB free right now.", text)
        self.assertNotIn("may not be enough", text)
        self.assertIn("may not be enough", memory_needed.message({"plant": 4}, (4 * GIB, GIB // 4)))
        self.assertNotIn("smaller HD art", memory_needed.message({"fish": 0}, None))

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_this_pc(self) -> None:
        total, free = memory_needed.this_pc()
        self.assertGreater(total, free)
        self.assertGreater(free, 0)


class TheQuestion(unittest.TestCase):
    def start(self, answer: bool, dry_run: bool):
        value = lambda v: SimpleNamespace(get=lambda: v)
        app = SimpleNamespace(busy=False, _configs=lambda both: {"fish": {}, "plant": {}}, _save_settings=mock.Mock(),
                              _set_busy=mock.Mock(), status_var=mock.Mock(), log=mock.Mock(), _in_worker=mock.Mock(),
                              picture_hd={"fish": value(2), "plant": value(4)})
        with mock.patch.object(gui.messagebox, "askokcancel", return_value=answer) as asked:
            gui.App._start(app, True, dry_run)
        return app, asked

    def test_asked_before_copies_are_made_and_cancel_makes_none(self) -> None:
        app, asked = self.start(True, False)
        self.assertIn("Fish Tycoon (2x HD art)", asked.call_args.args[1])
        self.assertIn("Plant Tycoon (4x HD art)", asked.call_args.args[1])
        app._in_worker.assert_called_once()
        app, _asked = self.start(False, False)
        app._in_worker.assert_not_called()
        app._set_busy.assert_not_called()

    def test_a_dry_run_does_not_ask(self) -> None:
        app, asked = self.start(False, True)
        asked.assert_not_called()
        app._in_worker.assert_called_once()


if __name__ == "__main__":
    unittest.main()
