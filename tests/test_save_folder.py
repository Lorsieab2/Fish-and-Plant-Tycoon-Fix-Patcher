"""The save root a patched copy uses (src/save_folder.py, ported from the Virtual Villagers Fun Patcher's
src/vv_save_folder.py and tests/test_save_folder.py at 5f102974e).

Every folder here is under a temporary folder: nothing reads or writes the real Documents.
"""
from __future__ import annotations

import datetime
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import save_folder as sf  # noqa: E402

FISH_FILES = "Fish Tycoon Fix Patcher DLLs"
PLANT_FILES = "Plant Tycoon Fix Patcher DLLs"


class StemTests(unittest.TestCase):
    def test_the_stem_ends_at_the_first_dot_as_the_engine_cuts_it(self) -> None:
        # both exes: strchr(name, '.') after the last backslash (Fish 0x402C21, Plant 0x402D01)
        self.assertEqual(sf.exe_stem("Fish Tycoon.exe"), "Fish Tycoon")
        self.assertEqual(sf.exe_stem(r"C:\Games\PT\Plant Tycoon 2.5.exe"), "Plant Tycoon 2")
        self.assertEqual(sf.exe_stem("a.b.c.exe"), "a")
        self.assertEqual(sf.exe_stem("NoDot"), "NoDot")


class FilesFolderTests(unittest.TestCase):
    def test_the_folder_holding_the_dll_else_the_one_there_is(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            game = Path(temp)
            exe = game / "Plant Tycoon.exe"
            self.assertEqual(sf.files_folder(exe), game / PLANT_FILES)
            self.assertEqual(sf.files_folder(game / "Fish Tycoon.exe"), game / FISH_FILES)
            (game / FISH_FILES).mkdir()
            self.assertEqual(sf.files_folder(exe), game / FISH_FILES)
            (game / PLANT_FILES).mkdir()
            (game / PLANT_FILES / sf.SAVE_FOLDER_DLL).write_bytes(b"")
            self.assertEqual(sf.files_folder(game / "Renamed.exe"), game / PLANT_FILES)

    def test_the_dll_name_matches_the_loader_and_the_choice_file(self) -> None:
        import ds_fish_loader
        self.assertEqual(sf.SAVE_FOLDER_DLL, ds_fish_loader.SAVE_FOLDER_DLL)
        self.assertEqual(sf.CHOICE_FILE, Path(sf.SAVE_FOLDER_DLL).stem + ".txt")
        self.assertEqual(sf.LOG_FILE, Path(sf.SAVE_FOLDER_DLL).stem + " Log.txt")


class ChoiceFileTests(unittest.TestCase):
    def test_the_default_is_documents(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "Fish Tycoon.exe"
            docs = Path(temp) / "Docs"
            self.assertEqual(sf.read_choice(exe), sf.Choice(None))
            self.assertEqual(sf.save_folder_for(exe, docs), docs / "LDW" / "Fish Tycoon")

    def test_a_chosen_root_holds_ldw_and_the_stem(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "Game" / "Plant Tycoon.1.exe"
            target = sf.write_choice(exe.parent / PLANT_FILES, r"D:\My Saves\\")
            self.assertEqual(target, sf.long_path(sf.choice_path(exe)))
            self.assertEqual(sf.read_choice(exe), sf.Choice(Path(r"D:\My Saves")))
            self.assertEqual(sf.save_folder_for(exe, Path(temp) / "Docs"), Path(r"D:\My Saves") / "LDW" / "Plant Tycoon")
            self.assertFalse(target.with_name(target.name + ".tmp").exists())

    def test_an_empty_folder_line_is_the_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "x.exe"
            sf.write_choice(exe.parent / FISH_FILES, None)
            self.assertEqual(sf.read_choice(exe), sf.Choice(None))

    def test_parsing_matches_the_native_reader(self) -> None:
        cases = {
            b"\xef\xbb\xbfversion=1\r\nfolder=E:\\Saves\r\n": sf.Choice(Path(r"E:\Saves")),
            b"; note\n\n  version=1\nFOLDER=E:\n": sf.Choice(Path("E:\\")),
            b"version=1\nfolder=\\\\nas\\share\\ft\n": sf.Choice(Path(r"\\nas\share\ft")),
            "version=1\nfolder=E:\\Spiele\\Fische\u00e4\n".encode(): sf.Choice(Path("E:\\Spiele\\Fische\u00e4")),
            b"version=1\nfolder=   \n": sf.Choice(None),
            b"version=1\nother=2\nfolder=F:\\a\n": sf.Choice(Path(r"F:\a")),
        }
        unusable = [
            b"", b"folder=E:\\Saves\n", b"version=2\nfolder=E:\\Saves\n", b"version=1\n",
            b"version=x\nfolder=E:\\Saves\n", b"version=1\nfolder=Saves\n", b"version=1\nfolder=\\\\?\\E:\\x\n",
            b"version=1\nfolder=E:\\a|b\n", b"version=1\nfolder=E:\\\xff\n",
            b"version=1\nfolder=E:\\" + b"a" * 200 + b"\n",
        ]
        for data, expected in cases.items():
            with self.subTest(data=data):
                self.assertEqual(sf.parse_choice(data), expected)
        for data in unusable:
            with self.subTest(data=data):
                self.assertFalse(sf.parse_choice(data).usable)

    def test_the_root_limit_matches_the_native_header(self) -> None:
        header = (ROOT / "native" / "vvfp_save_folder" / "save_root.h").read_text(encoding="utf-8")
        self.assertIn(f"#define SAVE_ROOT_LIMIT {sf.ROOT_LIMIT}\n", header)
        self.assertIn(f"#define SAVE_ROOT_VERSION {sf.CHOICE_VERSION}\n", header)


class FindersTests(unittest.TestCase):
    def tearDown(self) -> None:
        sf.remember_roots([])

    def test_remembered_roots_are_searched_after_documents(self) -> None:
        docs = Path(r"X:\Docs")
        self.assertEqual(sf.ldw_folders(docs), [docs / "LDW"])
        sf.remember_roots([r"D:\My Saves", "D:/My Saves/", "relative", r"E:\x"])
        self.assertEqual(sf.ldw_folders(docs), [docs / "LDW", Path(r"D:\My Saves\LDW"), Path(r"E:\x\LDW")])


class CompanionLogTests(unittest.TestCase):
    def test_the_last_problem_is_the_logs_last_line(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "Game" / "Fish Tycoon.exe"
            files = exe.parent / FISH_FILES
            files.mkdir(parents=True)
            self.assertIsNone(sf.last_problem(exe))
            (files / sf.LOG_FILE).write_text("2026-12-11 10:00:00  first\r\n2026-12-11 11:00:00  second\r\n\r\n",
                                             encoding="utf-8")
            self.assertEqual(sf.last_problem(exe), "2026-12-11 11:00:00  second")


def _tree(base: Path, files: dict[str, bytes]) -> None:
    for name, data in files.items():
        path = base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def _read(base: Path) -> dict[str, bytes]:
    return {str(p.relative_to(base)): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}


class SwitchTests(unittest.TestCase):
    """A switch copies everything and verifies it; files already in the target are backed up first and then
    replaced or kept, as the player answers; nothing is ever deleted (the owner, 2026-12-11)."""

    GAME = "Fish Tycoon"
    IN_USE = {
        "Fish Tycoon0.ldw": b"slot zero, in use",
        "Fish Tycoon1.ldw": b"slot one, in use",
        "ldwLog.txt": b"the game's log",
        "Fish Tycoon Fix Patcher/Extra Tanks 1.dat": b"patcher data",
    }

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.source = base / "Documents" / "LDW" / self.GAME
        self.destination = base / "D" / "My Saves" / "LDW" / self.GAME
        _tree(self.source, self.IN_USE)

    def in_use(self) -> dict[str, bytes]:
        return {k.replace("/", "\\"): v for k, v in self.IN_USE.items()}

    def test_everything_is_copied_and_verified_and_the_originals_stay(self) -> None:
        plan = sf.plan_switch(self.source, self.destination)
        self.assertEqual(plan.clashes, [])
        result = sf.apply_switch(plan)
        self.assertEqual(_read(self.destination), _read(self.source))
        self.assertEqual(_read(self.source), self.in_use())
        self.assertEqual(len(result.copied), 4)
        self.assertIsNone(result.backup)
        self.assertFalse((self.destination.parent / sf.BACKUPS).exists())

    def test_files_already_there_are_backed_up_then_replaced(self) -> None:
        _tree(self.destination, {"Fish Tycoon0.ldw": b"slot zero, already there", "other.txt": b"theirs"})
        plan = sf.plan_switch(self.source, self.destination, now=datetime.datetime(2026, 12, 11, 9, 5))
        self.assertEqual([str(p) for p in plan.clashes], ["Fish Tycoon0.ldw"])
        self.assertEqual(plan.backup, self.destination.parent / "Save Folder Backups" / f"{self.GAME} 2026-12-11 09-05")
        result = sf.apply_switch(plan, sf.KEEP_COPIED)
        self.assertEqual((plan.backup / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, already there")
        self.assertEqual((self.destination / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, in use")
        self.assertEqual((self.destination / "other.txt").read_bytes(), b"theirs")
        self.assertEqual(result.backup, plan.backup)
        self.assertEqual(result.kept, [])

    def test_keeping_the_ones_already_there_still_backs_them_up(self) -> None:
        _tree(self.destination, {"Fish Tycoon0.ldw": b"slot zero, already there"})
        plan = sf.plan_switch(self.source, self.destination)
        result = sf.apply_switch(plan, sf.KEEP_EXISTING)
        self.assertEqual((self.destination / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, already there")
        self.assertEqual((plan.backup / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, already there")
        self.assertEqual((self.destination / "Fish Tycoon1.ldw").read_bytes(), b"slot one, in use")
        self.assertEqual([str(p) for p in result.kept], ["Fish Tycoon0.ldw"])

    def test_a_second_backup_in_the_same_minute_gets_its_own_folder(self) -> None:
        _tree(self.destination, {"Fish Tycoon0.ldw": b"x"})
        now = datetime.datetime(2026, 12, 11, 9, 5)
        sf.apply_switch(sf.plan_switch(self.source, self.destination, now=now))
        second = sf.plan_switch(self.source, self.destination, now=now)
        self.assertEqual(second.backup.name, f"{self.GAME} 2026-12-11 09-05 (2)")

    def test_a_file_that_does_not_verify_stops_the_switch(self) -> None:
        plan = sf.plan_switch(self.source, self.destination)
        real = sf._digest

        def digest(path):
            size, value = real(path)
            return (size, "different") if Path(path).name == "ldwLog.txt" and "My Saves" in str(path) else (size, value)

        logged: list[str] = []
        with mock.patch.object(sf, "_digest", side_effect=digest):
            with self.assertRaises(sf.SwitchError) as caught:
                sf.apply_switch(plan, log=logged.extend)
        self.assertIn("NOT changed", str(caught.exception))
        self.assertIn("ldwLog.txt", str(caught.exception))
        self.assertTrue(any("failed to copy" in line for line in logged))
        self.assertEqual(_read(self.source), self.in_use())

    def test_the_question_lists_each_family_with_dates(self) -> None:
        _tree(self.destination, {"Fish Tycoon0.ldw": b"x", "Fish Tycoon Fix Patcher/Extra Tanks 1.dat": b"y"})
        lines = sf.clash_lines(sf.plan_switch(self.source, self.destination))
        self.assertEqual(len(lines), 2)
        self.assertTrue(any(line.startswith("Fish Tycoon0.ldw: being copied 20") and "already there 20" in line
                            for line in lines), lines)
        self.assertIn("Fish Tycoon Fix Patcher\\ (1 file)", lines)

    def test_the_backups_are_never_a_save_folder(self) -> None:
        backup = self.destination.parent / sf.BACKUPS / f"{self.GAME} 2026-12-11 09-05"
        self.assertTrue(sf.is_backup_folder(backup))
        self.assertTrue(sf.is_backup_folder(self.destination.parent / sf.BACKUPS))
        self.assertFalse(sf.is_backup_folder(self.destination))

    def test_the_switch_log_keeps_every_line(self) -> None:
        exe = Path(self.temp.name) / "Game" / "Fish Tycoon.exe"
        sf.switch_log(exe, ["one", "two"])
        sf.switch_log(exe, ["three"])
        log = exe.parent / FISH_FILES / sf.SWITCH_LOG
        self.assertEqual([line.split("  ", 1)[1] for line in log.read_text(encoding="utf-8").splitlines()],
                         ["one", "two", "three"])


class CheckRootTests(unittest.TestCase):
    def test_a_missing_folder_is_made_and_an_ldw_folder_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root, _ = sf.check_root(Path(temp) / "New" / "Saves")
            self.assertTrue(root.is_dir())
            self.assertEqual(list(root.iterdir()), [])
            with self.assertRaises(sf.SaveRootError):
                sf.check_root(Path(temp) / "LDW")
            with self.assertRaises(sf.SaveRootError):
                sf.check_root(Path(temp) / "Game" / "Saves", game_folders=[Path(temp) / "Game"])
        if os.environ.get("ProgramFiles"):
            with self.assertRaises(sf.SaveRootError):
                sf.check_root(Path(os.environ["ProgramFiles"]) / "Fish Tycoon Saves")

    def test_a_folder_the_game_cannot_spell_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(sf, "_ansi_spellable", return_value=False):
            with self.assertRaises(sf.SaveRootError) as caught:
                sf.check_root(Path(temp) / "Saves")
            self.assertIn("short (8.3) names", str(caught.exception))

    def test_a_folder_that_cannot_be_written_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(Path, "write_bytes", side_effect=PermissionError(13, "Access is denied")):
            with self.assertRaises(sf.SaveRootError) as caught:
                sf.check_root(Path(temp) / "Saves")
            self.assertIn("could not save in that folder", str(caught.exception))

    def test_a_onedrive_folder_is_allowed_with_a_note(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            _, warnings = sf.check_root(Path(temp) / "OneDrive" / "Saves")
            self.assertTrue(any("Cloud syncing" in w for w in warnings))
            _, warnings = sf.check_root(Path(temp) / "Plain")
            self.assertFalse(any("Cloud syncing" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
