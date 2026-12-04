"""Copy Player Slot's Move and Delete choices (save_tools.move_slot, delete_slot), in temp folders."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import save_backup  # noqa: E402
import save_tools  # noqa: E402
from test_save_tools import NoGame, make_folder  # noqa: E402

NAMES = ["Ana", "Bo", "Cy", "Di", "Ed"]


def tree(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and p.relative_to(folder).parts[0] != "Backups"}


class MoveDeleteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def make(self, game_id: str, names=NAMES) -> Path:
        folder = make_folder(self.root, game_id, names, f"{game_id} m")
        fmt = save_tools.FORMATS[game_id]
        data = folder / f"{fmt.title} Fix Patcher Data"
        data.mkdir(exist_ok=True)
        for slot in range(1, 6):
            for extra in fmt.slot_file_offsets:
                n = slot + extra
                (data / f"Extra Tanks {n}.dat").write_bytes(b"tanks%d" % n)
            (data / f"Tank Animals {slot}.previous.dat").write_bytes(b"prev%d" % slot)
            (data / f"DS Fish {slot}.dat.tmp").write_bytes(b"tmp%d" % slot)
            (data / f"Tank Animals {slot}.unreadable-1.dat").write_bytes(b"aside%d" % slot)
            (data / f"Picture {slot}.png").write_bytes(b"png%d" % slot)
            (data / f"Names {slot}.dat").write_bytes(
                save_tools.render_names(b"", [save_tools.NameRecord(f"Long{slot}...", 31, f"Long Name {slot}")]))
        return folder

    def test_move_to_an_empty_slot(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            self.root = Path(tempfile.mkdtemp(dir=self.temp.name))
            folder = self.make(game_id, ["Ana", "Bo", "Cy", "NEW PLAYER", "Ed"])
            for leftover in save_tools.slot_files(game_id, folder, 4):
                leftover.unlink()
            before = tree(folder)
            report = save_tools.move_slot(game_id, folder, 2, 4, NoGame())
            after = tree(folder)
            self.assertEqual(save_tools.read_slot_names(game_id, folder), ["Ana", "NEW PLAYER", "Cy", "Bo", "Ed"])
            self.assertTrue(save_tools.slot_is_active(game_id, folder, 4, "Bo"))
            self.assertFalse(save_tools.slot_is_empty(game_id, folder, 4))
            self.assertTrue(save_tools.slot_is_empty(game_id, folder, 2))
            started = (folder / f"{fmt.title}0.ldw").read_bytes()[fmt.started_offset:][:5]
            self.assertEqual((started[1], started[3]), (0, 1))
            self.assertEqual(save_tools.slot_files(game_id, folder, 2), [], "the source is empty")
            for extra in fmt.slot_file_offsets:
                self.assertEqual(after[f"{fmt.title}{4 + extra}.ldw"], before[f"{fmt.title}{2 + extra}.ldw"])
                self.assertEqual(after[f"{fmt.title} Fix Patcher Data\\Extra Tanks {4 + extra}.dat"],
                                 b"tanks%d" % (2 + extra))
            names = f"{fmt.title} Fix Patcher Data\\Names 4.dat"
            self.assertEqual(after[names], before[f"{fmt.title} Fix Patcher Data\\Names 2.dat"])
            self.assertEqual(save_tools.read_names(game_id, folder, 4)[0].whole, "Long Name 2")
            self.assertEqual(save_tools.read_names(game_id, folder, 2), [])
            self.assertEqual(after[f"{fmt.title} Fix Patcher Data\\Tank Animals 4.previous.dat"], b"prev2")
            self.assertEqual(after[f"{fmt.title} Fix Patcher Data\\DS Fish 4.dat.tmp"], b"tmp2")
            self.assertEqual(after[f"{fmt.title} Fix Patcher Data\\Tank Animals 4.unreadable-1.dat"], b"aside2")
            self.assertEqual(after[f"{fmt.title} Fix Patcher Data\\Picture 2.png"], b"png2", "pictures stay")
            for other in (1, 3, 5):                      # other slots are not touched
                for rel, body in before.items():
                    if f" {other}." in rel or rel.endswith(f"{fmt.title}{other}.ldw"):
                        self.assertEqual(after[rel], body)
            self.assertTrue(Path(report["backup"]).name.endswith("(before move)"))
            self.assertTrue((Path(report["backup"]) / f"{fmt.title}2.ldw").is_file(), "backed up before the move")
            self.assertIsNone(report["set_aside"])
            self.assertEqual(len(save_backup.list_backups(game_id, folder)), 1)

    def test_move_over_an_occupied_slot_sets_its_files_aside(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            self.root = Path(tempfile.mkdtemp(dir=self.temp.name))
            folder = self.make(game_id)
            before = tree(folder)
            with self.assertRaises(save_tools.SaveToolError):
                save_tools.move_slot(game_id, folder, 2, 3, NoGame())
            self.assertEqual(tree(folder), before, "an occupied target needs overwrite")
            report = save_tools.move_slot(game_id, folder, 2, 3, NoGame(), overwrite=True)
            aside = Path(report["set_aside"])
            self.assertTrue(aside.name.startswith("Replaced by move ") and aside.name.endswith(" - Player 3 - Cy"))
            for extra in fmt.slot_file_offsets:
                self.assertEqual((aside / f"{fmt.title}{3 + extra}.ldw").read_bytes(),
                                 before[f"{fmt.title}{3 + extra}.ldw"])
            self.assertEqual((aside / f"{fmt.title} Fix Patcher Data" / "Names 3.dat").read_bytes(),
                             before[f"{fmt.title} Fix Patcher Data\\Names 3.dat"])
            after = tree(folder)
            self.assertEqual(after[f"{fmt.title} Fix Patcher Data\\Names 3.dat"],
                             before[f"{fmt.title} Fix Patcher Data\\Names 2.dat"])
            self.assertEqual(save_tools.read_slot_names(game_id, folder)[2], "Bo")
            self.assertEqual(save_tools.slot_files(game_id, folder, 2), [])
            self.assertEqual(report["replaced"], "Cy")

    def test_a_failure_part_way_rolls_back(self) -> None:
        for game_id in save_tools.FORMATS:
            self.root = Path(tempfile.mkdtemp(dir=self.temp.name))
            folder = self.make(game_id)
            before = tree(folder)
            fmt = save_tools.FORMATS[game_id]
            real = Path.replace
            for stop in (f"{fmt.title} Fix Patcher Data", f"{fmt.title}0.ldw.tmp"):
                def failing(path, target, stop=stop):
                    if (stop.endswith(".tmp") and path.name == stop) or \
                            (not stop.endswith(".tmp") and path.name == "Names 2.dat"):
                        raise OSError("disk full")
                    return real(path, target)
                with mock.patch.object(Path, "replace", failing):
                    with self.assertRaises(OSError):
                        save_tools.move_slot(game_id, folder, 2, 3, NoGame(), overwrite=True)
                self.assertEqual(tree(folder), before, "every file and the player list are back")
                self.assertFalse(list(folder.rglob("*.tmp.tmp")))

    def test_move_is_refused_while_the_game_runs_or_files_changed(self) -> None:
        folder = self.make("fish")
        before = tree(folder)

        class Running:
            def find(self, exe_name):
                return [mock.Mock(pid=1)]

        with mock.patch.object(save_backup, "game_running", return_value=1):
            with self.assertRaises(save_tools.SaveToolError):
                save_tools.move_slot("fish", folder, 2, 3, Running(), overwrite=True)
        shown = save_tools.plan_move("fish", folder, 2, 3, True).signature()
        (folder / "Fish Tycoon Fix Patcher Data" / "Extra Tanks 2.dat").write_bytes(b"changed!!")
        with self.assertRaises(save_tools.SaveToolError):
            save_tools.move_slot("fish", folder, 2, 3, NoGame(), overwrite=True, expected=shown)
        for source, target in ((2, 2), (0, 3), (2, 6)):
            with self.assertRaises(save_tools.SaveToolError):
                save_tools.move_slot("fish", folder, source, target, NoGame())
        self.assertEqual({k: v for k, v in tree(folder).items() if "Extra Tanks 2.dat" not in k},
                         {k: v for k, v in before.items() if "Extra Tanks 2.dat" not in k})

    def backup_with(self, game_id: str, folder: Path) -> Path:
        report = save_backup.copy_save_folder(folder)
        return Path(report.backup_folder)

    def test_delete_sends_exactly_the_linked_files_and_keeps_pictures(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            self.root = Path(tempfile.mkdtemp(dir=self.temp.name))
            folder = self.make(game_id)
            backup = self.backup_with(game_id, folder)
            (backup / f"{fmt.title} Fix Patcher Data" / "Picture 2.png").write_bytes(b"png")
            sent: list[Path] = []
            first = save_tools.plan_delete(game_id, folder, 2)
            report = save_tools.delete_slot(game_id, folder, 2, NoGame(), confirmed_list=True,
                                            confirmed_final=True, expected=first.signature(),
                                            recycle=lambda paths: sent.extend(paths))
            data = f"{fmt.title} Fix Patcher Data"
            expected = {f"{fmt.title}{2 + e}.ldw" for e in fmt.slot_file_offsets}
            expected |= {f"{data}\\Extra Tanks {2 + e}.dat" for e in fmt.slot_file_offsets}
            expected |= {f"{data}\\{n}" for n in ("Tank Animals 2.previous.dat", "DS Fish 2.dat.tmp",
                                                 "Tank Animals 2.unreadable-1.dat", "Names 2.dat")}
            expected |= {f"Backups\\{backup.name}\\{rel}" for rel in set(expected)}
            self.assertEqual({str(p.relative_to(folder)) for p in sent}, expected)
            self.assertEqual(len(report["recycled"]), len(expected))
            self.assertFalse([p for p in sent if p.suffix == ".png"])
            self.assertEqual(sorted(p.name for p in folder.rglob("Picture*.png")).count("Picture 2.png"), 2)
            self.assertEqual(list(backup.glob("*0.ldw")), [backup / f"{fmt.title}0.ldw"])
            self.assertEqual(len(save_backup.list_backups(game_id, folder)), 1, "no new backup")

    def test_delete_needs_both_confirmations(self) -> None:
        folder = self.make("plant")
        sent: list = []
        for answers in ((False, False), (True, False), (False, True)):
            with self.assertRaises(save_tools.SaveToolError):
                save_tools.delete_slot("plant", folder, 2, NoGame(), confirmed_list=answers[0],
                                       confirmed_final=answers[1], recycle=sent.extend)
        self.assertEqual(sent, [])
        self.assertTrue((folder / "Plant Tycoon2.ldw").is_file())

    def test_delete_failure_stops_and_the_deletable_list_has_slots_with_files(self) -> None:
        folder = self.make("fish", ["Ana", "NEW PLAYER", "Cy", "Di", "Ed"])
        self.assertEqual([s for s, _n in save_tools.deletable_slots("fish", folder)], [1, 2, 3, 4, 5])

        def failing(paths):
            raise OSError("no Recycle Bin")
        with self.assertRaises(OSError):
            save_tools.delete_slot("fish", folder, 3, NoGame(), confirmed_list=True, confirmed_final=True,
                                   recycle=failing)
        self.assertTrue((folder / "Fish Tycoon3.ldw").is_file())


if __name__ == "__main__":
    unittest.main()
