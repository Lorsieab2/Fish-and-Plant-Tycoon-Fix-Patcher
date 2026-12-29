"""Walks that never go through a link (src/long_paths.py: is_link, files_under, inside_link) and the game copy's loop
guard (long_paths.copy_loop), with real directory junctions.

Python's own walks enter junctions (Path.rglob, os.walk(followlinks=False), shutil.copytree on Python 3.13 and
3.14), so a save tool that moved or deleted the files it found could reach any folder on the PC. The save tools'
walks now never enter a link. The patchers' copy of the game folder still goes THROUGH links (leaving a linked part
out could give a broken copy), and refuses only a loop. Every folder here is under a temporary folder.
"""

from __future__ import annotations

from argparse import Namespace
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import long_paths  # noqa: E402
import save_backup  # noqa: E402
import save_tools  # noqa: E402

WINDOWS = os.name == "nt"


def junction(link: Path, target: Path) -> None:
    import _winapi
    _winapi.CreateJunction(str(target), str(link))


@unittest.skipUnless(WINDOWS, "directory junctions")
class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.outside = self.root / "Outside"
        self.outside.mkdir()


class LinkTests(Base):
    def test_a_junction_is_a_link_and_a_folder_is_not(self) -> None:
        (self.root / "Folder").mkdir()
        junction(self.root / "Link", self.outside)
        self.assertFalse(os.path.islink(self.root / "Link"))          # what the old checks relied on
        self.assertTrue(long_paths.is_link(self.root / "Link"))
        self.assertFalse(long_paths.is_link(self.root / "Folder"))
        entries = {e.name: long_paths.is_link(e) for e in os.scandir(self.root)}
        self.assertEqual(entries, {"Folder": False, "Link": True, "Outside": False})

    def test_only_name_surrogate_reparse_points_are_links(self) -> None:
        # OneDrive's Files On-Demand folders are reparse points too, and hold real saves: those are walked.
        folder = self.root / "Outside"
        real = os.stat(folder, follow_symlinks=False)
        for attributes, tag, link in ((0x10, 0, False), (0x410, 0x9000601A, False),
                                      (0x410, 0xA0000003, True), (0x410, 0xA000000C, True)):
            with self.subTest(tag=hex(tag)):
                fake = mock.Mock(st_mode=real.st_mode, st_file_attributes=attributes, st_reparse_tag=tag)
                with mock.patch.object(long_paths.os, "stat", return_value=fake):
                    self.assertEqual(long_paths.is_link(folder), link)

    def test_inside_link_checks_every_folder_on_the_way(self) -> None:
        (self.outside / "Deep").mkdir()
        (self.outside / "Deep" / "x.ldw").write_bytes(b"x")
        (self.root / "Own").mkdir()
        (self.root / "Own" / "y.ldw").write_bytes(b"y")
        junction(self.root / "Link", self.outside)
        self.assertTrue(long_paths.inside_link(self.root / "Link" / "Deep" / "x.ldw", self.root))
        self.assertFalse(long_paths.inside_link(self.root / "Own" / "y.ldw", self.root))
        self.assertFalse(long_paths.inside_link(self.outside / "Deep" / "x.ldw", self.root / "Own"))

    def test_save_backup_uses_the_shared_rule(self) -> None:
        junction(self.root / "Link", self.outside)
        self.assertTrue(save_backup._is_link(self.root / "Link"))
        self.assertFalse(save_backup._is_link(self.outside))
        self.assertTrue(save_backup._is_link(self.root / "missing"))  # unreadable: never followed


class FilesUnderTests(Base):
    def test_never_through_a_junction_outside_or_a_looping_one(self) -> None:
        folder = self.root / "Saves"
        (folder / "Sub").mkdir(parents=True)
        (folder / "a.ldw").write_bytes(b"a")
        (folder / "Sub" / "b.ldw").write_bytes(b"b")
        (self.outside / "victim.ldw").write_bytes(b"not ours")
        junction(folder / "Elsewhere", self.outside)
        junction(folder / "Sub" / "Loop", folder)
        self.assertTrue(any("victim" in str(p) for p in folder.rglob("*")))     # what rglob did
        found = long_paths.files_under(folder)
        self.assertEqual([str(p.relative_to(folder)) for p in found], ["a.ldw", "Sub\\b.ldw"])
        self.assertTrue(all(str(p).startswith(str(folder)) for p in found))     # the caller's own form
        self.assertEqual(long_paths.files_under(self.root / "missing"), [])


class SlotWalkTests(Base):
    """Move and Delete Slot never reach a file through a junction in the save folder."""

    def make(self, game_id: str) -> tuple[Path, Path]:
        from test_save_tools import make_folder
        folder = make_folder(self.root, game_id, ["Ana", "Bo", "Cy"], f"{game_id} copy")
        data = folder / f"{save_tools.FORMATS[game_id].title} Fix Patcher Data"
        data.mkdir(exist_ok=True)
        (data / "Extra Tanks 2.dat").write_bytes(b"ours")
        return folder, data

    def test_slot_files_never_go_through_a_junction(self) -> None:
        for game_id in save_tools.FORMATS:
            with self.subTest(game=game_id):
                self.outside = Path(tempfile.mkdtemp(dir=self.root))
                folder, data = self.make(game_id)
                (self.outside / "Extra Tanks 2.dat").write_bytes(b"not ours")
                junction(data / "Linked", self.outside)
                junction(data / "Loop", folder)
                files = save_tools.slot_files(game_id, folder, 2)
                self.assertIn(data / "Extra Tanks 2.dat", files)
                self.assertFalse([p for p in files if "Linked" in p.parts or "Loop" in p.parts], files)

    def test_backup_files_never_go_through_a_junction(self) -> None:
        for game_id in save_tools.FORMATS:
            with self.subTest(game=game_id):
                self.outside = Path(tempfile.mkdtemp(dir=self.root))
                folder, _ = self.make(game_id)
                title = save_tools.FORMATS[game_id].title
                own = folder / save_backup.BACKUPS_FOLDER / "Backup 2026-12-01 10-00-00"
                own.mkdir(parents=True)
                (own / f"{title}2.ldw").write_bytes(b"backup")
                (self.outside / f"{title}2.ldw").write_bytes(b"not ours")
                junction(folder / save_backup.BACKUPS_FOLDER / "Backup 2026-12-02 10-00-00", self.outside)
                junction(own / "Loop", folder)
                found = save_tools.backup_files(game_id, folder, 2)
                self.assertEqual(found, [own / f"{title}2.ldw"])

    def test_a_linked_data_folder_is_never_entered(self) -> None:
        """The game's "Fix Patcher Data" folder itself a junction: Move, Delete and Copy Player Slot see none of
        its files (files_under walks the folder it is given, so slot_files checks the folder first)."""
        from test_save_tools import NoGame
        for game_id in save_tools.FORMATS:
            with self.subTest(game=game_id):
                self.outside = Path(tempfile.mkdtemp(dir=self.root))
                folder, data = self.make(game_id)
                fmt = save_tools.FORMATS[game_id]
                shutil.rmtree(data)
                for name in ("Extra Tanks 2.dat", "Extra Tanks 3.dat"):
                    (self.outside / name).write_bytes(b"not ours")
                junction(data, self.outside)
                self.assertEqual([p for p in save_tools.slot_files(game_id, folder, 2) if p.parent == data], [])
                self.assertEqual(save_tools._slot_side_files(game_id, folder, 2), [])
                self.assertEqual(save_tools._slot_side_files(game_id, folder, 3), [])
                save_tools.copy_slot(game_id, folder, 2, 3, "Bo Again", NoGame(), overwrite=True)   # Cy replaced
                self.assertEqual(sorted(p.name for p in self.outside.iterdir()), ["Extra Tanks 2.dat", "Extra Tanks 3.dat"])
                self.assertEqual((self.outside / "Extra Tanks 3.dat").read_bytes(), b"not ours")

    def test_nothing_is_written_through_a_linked_patcher_folder(self) -> None:
        """The files are still in the old folder and "Patcher", where a copy would go, is a junction."""
        from test_save_tools import NoGame
        for game_id in save_tools.FORMATS:
            with self.subTest(game=game_id):
                self.outside = Path(tempfile.mkdtemp(dir=self.root))
                folder, _data = self.make(game_id)
                (self.outside / "Tanks 3.dat").write_bytes(b"not ours")
                junction(folder / "Patcher", self.outside)
                before = {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}
                with self.assertRaises(save_tools.SaveToolError):
                    save_tools.copy_slot(game_id, folder, 2, 3, "Bo Again", NoGame(), overwrite=True)
                with self.assertRaises(save_tools.SaveToolError):
                    save_tools.rename_slot(game_id, folder, 2, "Bob", NoGame())
                self.assertEqual({p.name: p.read_bytes() for p in self.outside.iterdir()}, {"Tanks 3.dat": b"not ours"})
                self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}, before)

    def test_delete_slot_sends_nothing_from_outside(self) -> None:
        from test_save_tools import NoGame
        folder, data = self.make("fish")
        (self.outside / "Extra Tanks 2.dat").write_bytes(b"not ours")
        junction(data / "Linked", self.outside)
        sent: list[Path] = []
        first = save_tools.plan_delete("fish", folder, 2)
        save_tools.delete_slot("fish", folder, 2, NoGame(), confirmed_list=True, confirmed_final=True,
                               expected=first.signature(), recycle=lambda paths: sent.extend(paths))
        self.assertTrue(sent)
        self.assertFalse([p for p in sent if "Linked" in Path(p).parts], sent)
        self.assertEqual((self.outside / "Extra Tanks 2.dat").read_bytes(), b"not ours")


class CopyLoopTests(Base):
    """The patchers' game copy goes through links, and refuses only a copy that would never end."""

    def setUp(self) -> None:
        super().setUp()
        self.game = self.root / "Games" / "Plant Tycoon"
        (self.game / "Images").mkdir(parents=True)
        (self.game / "Images" / "a.png").write_bytes(b"a")

    def test_a_link_elsewhere_is_copied_through(self) -> None:
        (self.outside / "b.png").write_bytes(b"b")
        junction(self.game / "Linked", self.outside)
        self.assertIsNone(long_paths.copy_loop(self.game, self.root / "Games"))

    def test_a_link_to_the_game_folder_or_above_is_a_loop(self) -> None:
        for name, target in (("Self", self.game), ("Up", self.game.parent), ("Top", self.root)):
            with self.subTest(link=name):
                junction(self.game / "Images" / name, target)
                reason = long_paths.copy_loop(self.game, self.root / "Out")
                self.assertIn(f"{name} is a link to", reason)
                self.assertIn("would never end", reason)
                os.rmdir(self.game / "Images" / name)                     # removes the junction only

    def test_a_target_inside_a_linked_folder_is_a_loop(self) -> None:
        out = self.root / "Out"
        out.mkdir()
        junction(self.game / "ToOut", out)
        self.assertIn("would be inside", long_paths.copy_loop(self.game, out))

    def test_plant_patcher_refuses_a_looping_game_folder(self) -> None:
        import hashlib
        import ds_fish_loader
        import plant_patcher
        import tycoon_fix_patcher as combined
        from test_new_flowers_patcher import synthetic_plant_exe
        repo = self.root / "repo"
        manifest_path = repo / "data" / "plant_manifest.json"
        plant_patcher.write_json(manifest_path, combined.load_manifest("plant"))
        for folder in ("plant_tycoon_flowers", "plant_tycoon_upgrades"):
            shutil.copytree(ROOT / "assets" / folder, repo / "assets" / folder)
        (self.game / "Plant Tycoon.exe").write_bytes(synthetic_plant_exe())
        junction(self.game / "Images" / "Loop", self.game)
        output = self.root / "Games" / "Plant Tycoon - Modded"
        args = Namespace(game_dir=str(self.game), manifest=str(manifest_path), output_dir=str(output),
                         dry_run=False, enable=["new_flowers", "plant_upgrades"], disable=None, disable_all=True)
        digest = hashlib.sha256(ds_fish_loader.append_startup_loader(       # as test_long_paths' staged copy
            synthetic_plant_exe(), ds_fish_loader.PLANT)[0]).hexdigest().upper()
        with mock.patch.object(plant_patcher, "validate_original_executable",
                               return_value={"path": "x", "sha256": "x"}), \
                mock.patch.object(plant_patcher, "expected_patched_hash", return_value=digest):
            with self.assertRaisesRegex(plant_patcher.PatchError, "cannot be copied: .*Loop is a link to"):
                plant_patcher.apply_manifest(args)
        self.assertEqual([p.name for p in (self.root / "Games").iterdir() if p.name.startswith(".ftfp-staging")], [])
        self.assertTrue((self.game / "Images" / "a.png").is_file())

    def test_both_patchers_check_before_the_copy(self) -> None:
        for name in ("fish_patcher.py", "plant_patcher.py"):
            text = (ROOT / "src" / name).read_text(encoding="utf-8")
            self.assertLess(text.index("long_paths.copy_loop(game_fs, output_parent)"),
                            text.index("shutil.copytree(game_fs, staging"), name)


if __name__ == "__main__":
    unittest.main()
