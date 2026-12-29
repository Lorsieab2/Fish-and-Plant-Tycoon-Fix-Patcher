"""The short names of the patcher's files beside the saves (src/side_files.py, native/common/side_path.h):
the tools and the game's add-ons agree on them, and a save still under the old names loses nothing."""
from __future__ import annotations

from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]

import save_backup  # noqa: E402
import save_tools  # noqa: E402
import side_files  # noqa: E402
from test_save_tools import NoGame, make_folder  # noqa: E402


class Names(unittest.TestCase):
    def test_the_add_ons_use_the_same_names(self) -> None:
        found = {game: {"Names": "Names"} for game in side_files.OLD_NAMES}
        games = {folder: game for game, folder in side_files.OLD_FOLDERS.items()}
        for path in (ROOT / "native").rglob("*.[ch]"):
            text = path.read_text(encoding="utf-8", errors="replace")
            for folder, old, new in re.findall(
                    r'return side_path\(out, cap, L"([^"]+)", L"([^"]+)", L"([^"]+)"', text):
                found[games[folder]][new] = old
        self.assertEqual(found, side_files.OLD_NAMES)
        header = (ROOT / "native" / "common" / "side_path.h").read_text(encoding="utf-8")
        self.assertIn(f'#define SIDE_FOLDER L"\\\\{side_files.FOLDER}"', header)
        marker = (ROOT / "native" / "common" / "unicode_marker.h").read_text(encoding="utf-8")
        self.assertIn(f'#define FTFP_UNICODE_MARKER L"{side_files.MARKER}"', marker)
        self.assertIn(f'#define FTFP_UNICODE_OLD_MARKER L"{side_files.OLD_MARKER}"', marker)

    def test_they_are_short(self) -> None:
        for game, names in side_files.OLD_NAMES.items():
            for new, old in names.items():
                self.assertLessEqual(len(f"{side_files.FOLDER}\\{new} 45.previous.dat"), 36)
                self.assertLessEqual(len(new), len(old))
                self.assertEqual(side_files.short_name(game, old), new)
                self.assertEqual(side_files.short_name(game, new), new)


class OldNames(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def make(self, game_id: str):
        folder = make_folder(self.root, game_id, ["Ann", "Bo", "", "", ""])
        old = folder / side_files.OLD_FOLDERS[game_id]
        old.mkdir()
        what = "Tanks" if game_id == "fish" else "Greenhouses"
        return folder, old, what, side_files.OLD_NAMES[game_id][what]

    def test_the_file_there_is_found_and_the_new_name_wins(self) -> None:
        for game_id in side_files.OLD_NAMES:
            folder, old, what, before = self.make(game_id)
            new = folder / "Patcher" / f"{what} 2.dat"
            self.assertEqual(side_files.path(game_id, folder, what, 2), new)
            (old / f"{before} 2.dat").write_bytes(b"old")
            self.assertEqual(side_files.path(game_id, folder, what, 2), old / f"{before} 2.dat")
            new.parent.mkdir()
            new.write_bytes(b"new")
            self.assertEqual(side_files.path(game_id, folder, what, 2), new)

    def test_copying_a_slot_takes_its_old_named_files_under_the_new_names(self) -> None:
        for game_id in side_files.OLD_NAMES:
            folder, old, what, before = self.make(game_id)
            (old / f"{before} 2.dat").write_bytes(b"two")
            (old / f"{before} 22.dat").write_bytes(b"stale")
            (old / f"{before} 3.dat").write_bytes(b"left by an earlier player")
            (folder / "Patcher").mkdir()
            (folder / "Patcher" / f"{what} 22.dat").write_bytes(b"twenty-two")
            report = save_tools.copy_slot(game_id, folder, 2, 3, "Cy", NoGame())
            self.assertEqual((folder / "Patcher" / f"{what} 3.dat").read_bytes(), b"two")
            self.assertEqual((folder / "Patcher" / f"{what} 23.dat").read_bytes(), b"twenty-two")
            self.assertFalse((old / f"{before} 3.dat").exists(), "set aside, or it would mix into the copy")
            self.assertEqual((Path(report["set_aside"]) / old.name / f"{before} 3.dat").read_bytes(),
                             b"left by an earlier player")
            self.assertEqual((old / f"{before} 2.dat").read_bytes(), b"two", "the original is not changed")

    def test_move_and_an_old_backup_see_both_names(self) -> None:
        for game_id in side_files.OLD_NAMES:
            folder, old, what, before = self.make(game_id)
            (old / f"{before} 2.dat").write_bytes(b"two")
            backup = save_backup.copy_save_folder(folder).backup_folder
            (old / f"{before} 2.dat").unlink()                       # the game renamed it and played on
            (folder / "Patcher").mkdir()
            (folder / "Patcher" / f"{what} 2.dat").write_bytes(b"later")
            save_backup.restore_backup(game_id, folder, backup, 2, NoGame())
            self.assertEqual(side_files.path(game_id, folder, what, 2).read_bytes(), b"two")
            self.assertFalse((folder / "Patcher" / f"{what} 2.dat").exists(), "or the later one would win")
            save_tools.move_slot(game_id, folder, 2, 4, NoGame())
            self.assertEqual(side_files.path(game_id, folder, what, 4).read_bytes(), b"two")
            self.assertEqual(save_tools.slot_files(game_id, folder, 2), [])


if __name__ == "__main__":
    unittest.main()
