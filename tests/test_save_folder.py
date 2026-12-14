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
        # a dotted exe name, and dots in the folders that never count (native/common/exe_stem.h cuts the same)
        self.assertEqual(sf.exe_stem(r"D:\My.Games\v1.6\Fish Tycoon v1.2.exe"), "Fish Tycoon v1")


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
        self.assertEqual([str(p) for p in plan.clashes], [f"{self.GAME}\\Fish Tycoon0.ldw"])
        self.assertEqual(plan.backup, self.destination.parent / "Save Folder Backups" / f"{self.GAME} 2026-12-11 09-05")
        result = sf.apply_switch(plan, sf.KEEP_COPIED)
        # The backup keeps the files as they were laid out under LDW.
        self.assertEqual((plan.backup / self.GAME / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, already there")
        self.assertEqual((self.destination / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, in use")
        self.assertEqual((self.destination / "other.txt").read_bytes(), b"theirs")
        self.assertEqual(result.backup, plan.backup)
        self.assertEqual(result.kept, [])

    def test_keeping_the_ones_already_there_still_backs_them_up(self) -> None:
        _tree(self.destination, {"Fish Tycoon0.ldw": b"slot zero, already there"})
        plan = sf.plan_switch(self.source, self.destination)
        result = sf.apply_switch(plan, sf.KEEP_EXISTING)
        self.assertEqual((self.destination / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, already there")
        self.assertEqual((plan.backup / self.GAME / "Fish Tycoon0.ldw").read_bytes(), b"slot zero, already there")
        self.assertEqual((self.destination / "Fish Tycoon1.ldw").read_bytes(), b"slot one, in use")
        self.assertEqual([str(p) for p in result.kept], [f"{self.GAME}\\Fish Tycoon0.ldw"])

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


class InventoryTests(unittest.TestCase):
    """A switch copies EVERY file the game and the patcher keep for the copy, wherever it is under the save root's
    LDW folder, in the same layout (the owner, 2026-12-12: "how about existing files and backups and everythng? i
    want that too!"; ported from the Virtual Villagers Fun Patcher's f076ac283).  One test per location of
    docs/wip/save-folder-copy-inventory.md section 1 and gap 1."""

    GAME = "Fish Tycoon"
    EXE = "Fish Tycoon.v2.exe"          # the engine cuts at the first dot; a companion cutting at the last would not
    TWIN = "Fish Tycoon.v2"
    DATA = "Fish Tycoon/Fish Tycoon Fix Patcher Data"

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.documents = self.base / "Documents"
        self.ldw = self.documents / "LDW"
        self.new_root = self.base / "D" / "My Saves"
        self.exe = self.base / "Game" / self.EXE
        self.source = self.ldw / self.GAME
        self.destination = self.new_root / "LDW" / self.GAME
        sf.remember_roots([])
        self.addCleanup(sf.remember_roots, [])

    def plan(self, **kwargs) -> sf.SwitchPlan:
        return sf.plan_switch(self.source, self.destination, exe=self.exe, **kwargs)

    def assert_copied(self, files: dict[str, bytes]) -> None:
        """Planned, copied in the same layout under the new LDW, verified, and the originals untouched."""
        _tree(self.ldw, files)
        plan = self.plan()
        wanted = {k.replace("/", "\\").casefold() for k in files}
        self.assertTrue(wanted <= {str(p).casefold() for p in plan.files}, (wanted, plan.files))
        sf.apply_switch(plan)
        for relative, data in files.items():
            self.assertEqual((self.new_root / "LDW" / relative).read_bytes(), data, relative)
            self.assertEqual((self.ldw / relative).read_bytes(), data, relative)

    def test_the_saves_their_older_generations_and_the_games_files(self) -> None:
        self.assert_copied({f"{self.GAME}/Fish Tycoon0.ldw": b"settings and slot names",
                            f"{self.GAME}/Fish Tycoon1.ldw": b"slot 1",
                            f"{self.GAME}/Fish Tycoon21.ldw": b"slot 1 (k + 20)",
                            f"{self.GAME}/Fish Tycoon41.ldw": b"slot 1 (k + 40)",
                            f"{self.GAME}/ldwLog.txt": b"the game's log",
                            f"{self.GAME}/VSTray4.vst": b"Plant's tray file"})

    def test_the_patchers_sidecars_and_the_unicode_marker(self) -> None:
        self.assert_copied({f"{self.DATA}/DS Fish 1.dat": b"sidecar",
                            f"{self.DATA}/DS Fish 1.previous.dat": b"its previous copy",
                            f"{self.DATA}/Extra Tanks 1.dat": b"sidecar",
                            f"{self.DATA}/Names 1.dat": b"names",
                            f"{self.DATA}/Unicode Text.ini": b"level=2"})

    def test_back_up_saves_backups(self) -> None:
        self.assert_copied({f"{self.GAME}/Backups/Backup 2026-12-01 12-00-00/Fish Tycoon1.ldw": b"a backup",
                            f"{self.GAME}/Backups/Backup 2026-12-01 12-00-00/Fish Tycoon Fix Patcher Data/"
                            "Extra Tanks 1.dat": b"its sidecar"})

    def test_the_folder_a_last_dot_companion_would_have_used(self) -> None:
        self.assert_copied({f"{self.TWIN}/Fish Tycoon Fix Patcher Data/Extra Tanks 1.dat": b"there"})

    def test_earlier_save_folder_backups_here_and_in_every_known_root(self) -> None:
        elsewhere = self.base / "E" / "Older Root"
        _tree(elsewhere / "LDW" / sf.BACKUPS, {f"{self.GAME} 2026-11-01 08-00 (2)/{self.GAME}/Fish Tycoon1.ldw":
                                               b"older"})
        self.assert_copied({f"{sf.BACKUPS}/{self.GAME} 2026-12-01 10-00/Fish Tycoon1.ldw": b"earlier"})
        sf.apply_switch(self.plan(other_roots=[self.documents, elsewhere]))
        self.assertEqual((self.new_root / "LDW" / sf.BACKUPS / f"{self.GAME} 2026-11-01 08-00 (2)" / self.GAME
                          / "Fish Tycoon1.ldw").read_bytes(), b"older")

    def test_nothing_of_another_game_and_nothing_beside_the_exe(self) -> None:
        _tree(self.ldw, {f"{self.GAME}/Fish Tycoon1.ldw": b"ours",
                         "Fish Tycoon - Modded/Fish Tycoon1.ldw": b"another copy",
                         "Plant Tycoon/Plant Tycoon1.ldw": b"the other game",
                         f"{sf.BACKUPS}/Fish Tycoon - Modded 2026-12-01 10-00/x.ldw": b"another copy's",
                         f"{sf.BACKUPS}/Plant Tycoon 2026-12-01 10-00/x.ldw": b"the other game's",
                         f"{sf.BACKUPS}/{self.GAME} notes/x.txt": b"not a backup name"})
        _tree(self.exe.parent, {f"{FISH_FILES}/{sf.CHOICE_FILE}": b"stays",
                                "patcher_local_settings.json": b"stays"})
        self.assertEqual([str(p) for p in self.plan().files], [f"{self.GAME}\\Fish Tycoon1.ldw"])

    def test_a_file_found_twice_is_copied_once_from_the_ldw_in_use(self) -> None:
        name = f"{sf.BACKUPS}/{self.GAME} 2026-12-01 10-00/Fish Tycoon1.ldw"
        elsewhere = self.base / "E"
        _tree(self.ldw, {name: b"from the folder in use"})
        _tree(elsewhere / "LDW", {name: b"from elsewhere"})
        plan = self.plan(other_roots=[elsewhere])
        self.assertEqual(len(plan.files), 1)
        sf.apply_switch(plan)
        self.assertEqual((self.new_root / "LDW" / name).read_bytes(), b"from the folder in use")

    def test_identical_files_already_there_are_neither_asked_about_nor_copied(self) -> None:
        self.assert_copied({f"{self.GAME}/Fish Tycoon1.ldw": b"slot 1", f"{self.GAME}/ldwLog.txt": b"log"})
        again = self.plan()
        self.assertEqual((again.files, again.clashes), ([], []))
        self.assertEqual(len(again.same), 2)
        result = sf.apply_switch(again)
        self.assertEqual((result.copied, len(result.same)), ([], 2))
        self.assertFalse((self.new_root / "LDW" / sf.BACKUPS).exists())

    def test_the_new_backup_never_takes_the_name_of_one_being_copied(self) -> None:
        now = datetime.datetime(2026, 12, 11, 9, 5)
        _tree(self.ldw, {f"{sf.BACKUPS}/{self.GAME} 2026-12-11 09-05/Fish Tycoon1.ldw": b"earlier",
                         f"{self.GAME}/Fish Tycoon1.ldw": b"in use"})
        _tree(self.destination, {"Fish Tycoon1.ldw": b"already there"})
        plan = self.plan(now=now)
        self.assertEqual(plan.backup.name, f"{self.GAME} 2026-12-11 09-05 (2)")
        sf.apply_switch(plan)
        self.assertEqual((plan.backup / self.GAME / "Fish Tycoon1.ldw").read_bytes(), b"already there")
        self.assertEqual((self.new_root / "LDW" / sf.BACKUPS / f"{self.GAME} 2026-12-11 09-05"
                          / "Fish Tycoon1.ldw").read_bytes(), b"earlier")

    def test_a_clash_in_any_location_is_in_the_one_question(self) -> None:
        _tree(self.ldw, {f"{self.TWIN}/a.dat": b"ours", f"{self.GAME}/Backups/Backup x/Fish Tycoon1.ldw": b"ours"})
        _tree(self.new_root / "LDW", {f"{self.TWIN}/a.dat": b"theirs",
                                      f"{self.GAME}/Backups/Backup x/Fish Tycoon1.ldw": b"x"})
        lines = sf.clash_lines(self.plan())
        self.assertEqual(sorted(lines), sorted([f"{self.TWIN}\\ (1 file)", "Backups\\ (1 file)"]))


class PreviousRootTests(unittest.TestCase):
    """The choice file remembers the save root used before the last switch (previous=), for Copy Everything Here
    Now; the companion skips the line (native/vvfp_save_folder/save_root.h ignores unknown keys)."""

    def test_previous_round_trips(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / FISH_FILES
            folder.mkdir()
            exe = Path(temp) / "Fish Tycoon.exe"
            sf.write_choice(folder, Path(temp) / "New", previous=str(Path(temp) / "Old"))
            self.assertEqual(sf.read_choice(exe).previous, str(Path(temp) / "Old"))
            self.assertEqual(sf.read_choice(exe).root, Path(temp) / "New")
            sf.write_choice(folder, None, previous="")
            self.assertEqual(sf.read_choice(exe).previous, "")
            sf.write_choice(folder, None)
            self.assertIsNone(sf.read_choice(exe).previous)

    def test_a_previous_line_that_is_not_a_folder_is_not_known(self) -> None:
        choice = sf.parse_choice(b"version=1\nfolder=\nprevious=relative\\path\n")
        self.assertIsNone(choice.previous)
        self.assertTrue(choice.usable)

    def test_the_native_reader_skips_the_line(self) -> None:
        header = (ROOT / "native" / "vvfp_save_folder" / "save_root.h").read_text(encoding="utf-8", errors="replace")
        self.assertNotIn("previous", header)        # an unknown key: save_root.h only reads version= and folder=


class CopyNowTests(unittest.TestCase):
    """Copy Everything Here Now: the same copy as a switch, from the earlier save root to the one in use, without
    switching; the choice file is not touched."""

    GAME = "Fish Tycoon"

    def setUp(self) -> None:
        import save_folder_window as window
        self.window = window
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.exe = base / "Game" / f"{self.GAME}.exe"
        self.files = self.exe.parent / FISH_FILES
        self.files.mkdir(parents=True)
        self.exe.write_bytes(b"")
        self.documents = base / "Documents"
        self.old = self.documents / "LDW" / self.GAME
        _tree(self.old, {"Fish Tycoon1.ldw": b"in use"})
        self.root = base / "Picked"
        self.new = self.root / "LDW" / self.GAME
        sf.remember_roots([])
        self.addCleanup(sf.remember_roots, [])
        self.info = mock.patch.object(window.messagebox, "showinfo").start()
        for patch in (mock.patch.object(window, "ships_companion", return_value=True),
                      mock.patch.object(window, "game_running", return_value=False),
                      mock.patch.object(window, "_folder_in_use", return_value=False),
                      mock.patch.object(sf, "documents_folder", return_value=self.documents),
                      mock.patch.object(window.messagebox, "showerror"),
                      mock.patch.object(window.messagebox, "askokcancel", return_value=True),
                      mock.patch.object(window.messagebox, "askyesnocancel",
                                        side_effect=AssertionError("an unexpected question"))):
            patch.start()
        self.addCleanup(mock.patch.stopall)
        self.assertTrue(window.change(None, self.exe, str(self.root), lambda root: None))
        self.assertEqual(sf.read_choice(self.exe).previous, "")       # it was Documents
        self.choice = (self.files / sf.CHOICE_FILE).read_bytes()

    def test_files_made_in_the_old_folder_later_are_copied_and_nothing_is_switched(self) -> None:
        _tree(self.old, {"Fish Tycoon2.ldw": b"made later",
                         "Fish Tycoon Fix Patcher Data/Extra Tanks 2.dat": b"later"})
        self.assertTrue(self.window.copy_now(None, self.exe))
        self.assertEqual((self.new / "Fish Tycoon2.ldw").read_bytes(), b"made later")
        self.assertEqual((self.new / "Fish Tycoon Fix Patcher Data/Extra Tanks 2.dat").read_bytes(), b"later")
        self.assertEqual((self.files / sf.CHOICE_FILE).read_bytes(), self.choice)
        self.assertIn("Copied and checked 2 file(s)", self.info.call_args.args[1])
        log = (self.files / sf.SWITCH_LOG).read_text(encoding="utf-8")
        self.assertIn("Copy Everything Here Now: Copied and verified 2 file(s)", log)

    def test_a_second_run_finds_everything_already_here(self) -> None:
        self.assertFalse(self.window.copy_now(None, self.exe))
        self.assertIn("already here", self.info.call_args.args[1])

    def test_a_file_here_that_differs_is_the_one_question_and_cancel_copies_nothing(self) -> None:
        (self.old / "Fish Tycoon1.ldw").write_bytes(b"played on in the old folder")
        _tree(self.old, {"Fish Tycoon3.ldw": b"new"})
        with mock.patch.object(self.window.messagebox, "askyesnocancel", return_value=None) as asked:
            self.assertFalse(self.window.copy_now(None, self.exe))
        self.assertEqual(asked.call_count, 1)
        self.assertIn("Cancel: copy nothing.", asked.call_args.args[1])
        self.assertFalse((self.new / "Fish Tycoon3.ldw").exists())
        with mock.patch.object(self.window.messagebox, "askyesnocancel", return_value=False):
            self.assertTrue(self.window.copy_now(None, self.exe))
        self.assertEqual((self.new / "Fish Tycoon1.ldw").read_bytes(), b"in use")
        self.assertEqual((self.new / "Fish Tycoon3.ldw").read_bytes(), b"new")
        backups = list((self.root / "LDW" / sf.BACKUPS).iterdir())
        self.assertEqual((backups[0] / self.GAME / "Fish Tycoon1.ldw").read_bytes(), b"in use")

    def test_a_choice_made_before_previous_was_recorded_copies_from_documents(self) -> None:
        sf.write_choice(self.files, self.root)
        _tree(self.old, {"Fish Tycoon4.ldw": b"later"})
        self.assertTrue(self.window.copy_now(None, self.exe))
        self.assertEqual((self.new / "Fish Tycoon4.ldw").read_bytes(), b"later")

    def test_no_earlier_folder_means_nothing_to_copy(self) -> None:
        sf.write_choice(self.files, None)
        self.assertFalse(self.window.copy_now(None, self.exe))
        self.assertIn("No earlier save folder", self.info.call_args.args[1])

    def test_a_running_game_copies_nothing(self) -> None:
        _tree(self.old, {"Fish Tycoon2.ldw": b"made later"})
        with mock.patch.object(self.window, "game_running", return_value=True):
            self.assertFalse(self.window.copy_now(None, self.exe))
        self.assertFalse((self.new / "Fish Tycoon2.ldw").exists())

    def test_switching_back_records_the_root_it_left(self) -> None:
        (self.new / "Fish Tycoon1.ldw").write_bytes(b"played on")
        with mock.patch.object(self.window.messagebox, "askyesnocancel", return_value=True) as asked:
            self.assertTrue(self.window.change(None, self.exe, None, lambda root: None))
        self.assertEqual(asked.call_count, 1)
        self.assertEqual((self.old / "Fish Tycoon1.ldw").read_bytes(), b"played on")
        self.assertIsNone(sf.read_choice(self.exe).root)
        self.assertEqual(sf.read_choice(self.exe).previous, str(self.root))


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



def _junction(link: Path, target: Path) -> None:
    import _winapi
    _winapi.CreateJunction(str(target), str(link))


@unittest.skipUnless(os.name == "nt", "Windows folders")
class WalkSafetyTests(unittest.TestCase):
    """PR #129's review: a folder the walk cannot list stops the switch before anything is written (os.walk skipped it
    silently), and a junction or other link is never entered but reported (os.path.islink misses junctions)."""

    GAME = "Fish Tycoon"

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.ldw = self.base / "Documents" / "LDW"
        self.source = self.ldw / self.GAME
        self.destination = self.base / "D" / "My Saves" / "LDW" / self.GAME
        _tree(self.source, {"Fish Tycoon1.ldw": b"slot 1", "Backups/Backup x/Fish Tycoon1.ldw": b"a backup"})
        sf.remember_roots([])
        self.addCleanup(sf.remember_roots, [])

    def test_a_folder_that_cannot_be_listed_stops_before_anything_is_written(self) -> None:
        real = os.walk

        def walk(top, onerror=None, followlinks=False):
            for item in real(top, onerror=onerror, followlinks=followlinks):
                if Path(item[0]).name == "Backups":
                    onerror(PermissionError(13, "Access is denied", item[0]))
                yield item

        with mock.patch.object(sf.os, "walk", side_effect=walk):
            with self.assertRaises(sf.SwitchError) as caught:
                sf.plan_switch(self.source, self.destination)
        message = str(caught.exception)
        self.assertIn("could not be read (Access is denied)", message)
        self.assertIn("NOT changed", message)
        self.assertIn(str(self.source / "Backups"), message)
        self.assertNotIn("\\\\?\\", message)                  # shown as the player reads it
        self.assertFalse(self.destination.parent.exists())

    def test_the_save_folder_backups_in_use_that_cannot_be_listed_stop_it_too(self) -> None:
        (self.ldw / sf.BACKUPS).mkdir()
        real = Path.iterdir

        def iterdir(path):
            if path.name == sf.BACKUPS:
                raise PermissionError(13, "Access is denied", str(path))
            return real(path)

        with mock.patch.object(Path, "iterdir", iterdir):
            with self.assertRaisesRegex(sf.SwitchError, "could not be read"):
                sf.plan_switch(self.source, self.destination)

    def test_another_roots_backups_out_of_reach_are_reported_not_fatal(self) -> None:
        elsewhere = self.base / "E" / "Unplugged"
        (elsewhere / "LDW" / sf.BACKUPS).mkdir(parents=True)
        real = Path.iterdir

        def iterdir(path):
            if path.name == sf.BACKUPS and "Unplugged" in str(path):
                raise OSError(21, "The device is not ready", str(path))
            return real(path)

        with mock.patch.object(Path, "iterdir", iterdir):
            plan = sf.plan_switch(self.source, self.destination, other_roots=[elsewhere])
        self.assertEqual(len(plan.files), 2)
        self.assertEqual(plan.skipped, [elsewhere / "LDW" / sf.BACKUPS])

    def test_a_junction_is_skipped_and_reported_never_entered(self) -> None:
        outside = self.base / "Outside"
        _tree(outside, {"not a save.txt": b"somewhere else"})
        _junction(self.source / "Elsewhere", outside)
        _junction(self.source / "Loop", self.source.parent)        # entering it would loop
        stamp = f"{self.GAME} 2026-12-01 10-00"
        (self.ldw / sf.BACKUPS).mkdir()
        _junction(self.ldw / sf.BACKUPS / stamp, outside)
        self.assertTrue(sf.is_link(self.source / "Elsewhere"))
        self.assertFalse(os.path.islink(self.source / "Elsewhere"))  # what the old check used
        self.assertFalse(sf.is_link(self.source / "Backups"))
        plan = sf.plan_switch(self.source, self.destination)
        self.assertEqual(sorted(str(p) for p in plan.files),
                         [f"{self.GAME}\\Backups\\Backup x\\Fish Tycoon1.ldw", f"{self.GAME}\\Fish Tycoon1.ldw"])
        self.assertEqual(sorted(plan.skipped), sorted([self.source / "Elsewhere", self.source / "Loop",
                                                       self.ldw / sf.BACKUPS / stamp]))
        logged: list[str] = []
        sf.apply_switch(plan, log=logged.extend)
        self.assertEqual(sum("Not entered" in line for line in logged), 3)
        self.assertFalse((self.destination / "Elsewhere").exists())
        self.assertEqual((outside / "not a save.txt").read_bytes(), b"somewhere else")

    def test_paths_are_shown_without_the_long_path_prefix(self) -> None:
        self.assertEqual(sf.shown_path(sf.long_path("C:\\Saves\\LDW")), "C:\\Saves\\LDW")
        self.assertEqual(sf.shown_path(sf.long_path("\\\\server\\share\\LDW")), "\\\\server\\share\\LDW")

    def test_only_name_surrogate_reparse_points_are_links(self) -> None:
        # OneDrive's Files On-Demand folders are reparse points too, and hold real saves: those are entered.
        folder = self.source / "Backups"
        cases = ((0x10, 0, False), (0x410, 0x9000601A, False),          # a plain folder; a cloud placeholder
                 (0x410, 0xA0000003, True), (0x410, 0xA000000C, True))  # a junction; a symbolic link
        real = os.stat
        for attributes, tag, link in cases:
            with self.subTest(tag=hex(tag)):
                st = real(folder, follow_symlinks=False)
                fake = mock.Mock(st_mode=st.st_mode, st_file_attributes=attributes, st_reparse_tag=tag)
                with mock.patch.object(sf.os, "stat", return_value=fake):
                    self.assertEqual(sf.is_link(folder), link)

    def test_the_window_stops_on_a_planning_error_and_names_what_was_skipped(self) -> None:
        text = (ROOT / "src" / "save_folder_window.py").read_text(encoding="utf-8")
        self.assertEqual(text.count("plan = sf.plan_switch("), 2)
        self.assertEqual(text.count("    except sf.SwitchError as exc:\n"), 2)
        self.assertEqual(text.count("lines += skipped_lines(plan)"), 2)
        import save_folder_window as window
        plan = mock.Mock(skipped=[Path("C:/a"), Path("C:/b")])
        self.assertIn("Not copied: 2 folder(s)", window.skipped_lines(plan)[0])
        self.assertEqual(window.skipped_lines(mock.Mock(skipped=[])), [])


if __name__ == "__main__":
    unittest.main()
