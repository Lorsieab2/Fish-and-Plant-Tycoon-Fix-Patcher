"""src/fast_repatch.py: patching again reuses the HD art the copy being replaced installed, and the result is byte for
byte what a full patch writes.

MadeUpArt (light, runs anywhere): a made-up Fish copy and art; a reuse is the same files as a full install, and every
doubt (no record, another version, other inputs, a file changed or removed by hand, a broken record, a folder link)
installs in full.

BothGames (heavy, needs the vanilla games, see tests/ldw_paths.py): for each game, patch, change one setting, patch
again, and compare with a fresh full patch of the changed settings, file by file; then a file of the HD art changed
by hand makes the next patch install it in full, with the same result."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fast_repatch  # noqa: E402
import fp_hd_art  # noqa: E402
import package_hd_art  # noqa: E402
from ldw_paths import VANILLA_GAMES  # noqa: E402

WINDOWS = sys.platform == "win32"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): _sha(p.read_bytes()) for p in Path(root).rglob("*") if p.is_file()}


class MadeUpArt(unittest.TestCase):
    """A Fish copy whose pictures are one loose, one in Assets\\ft.dat and one the patcher's own."""

    PICTURES = {"Images/loose.png": b"loose game picture", "Images/inside.png": b"ft.dat game picture",
                "ftfp/Images/mine.png": b"the patcher's picture", "Images/sub/deep.png": b"nested game picture"}

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.vanilla = self.base / "vanilla"
        (self.vanilla / "Images").mkdir(parents=True)
        (self.vanilla / "Images" / "loose.png").write_bytes(self.PICTURES["Images/loose.png"])
        (self.vanilla / "Images" / "mine.png").write_bytes(self.PICTURES["ftfp/Images/mine.png"])
        (self.vanilla / "Images" / "sub").mkdir()
        (self.vanilla / "Images" / "sub" / "deep.png").write_bytes(self.PICTURES["Images/sub/deep.png"])
        (self.vanilla / "Assets").mkdir()
        with zipfile.ZipFile(self.vanilla / "Assets" / "ft.dat", "w") as z:
            z.writestr("Images/inside.png", self.PICTURES["Images/inside.png"])
        self.art = self.base / "art"
        self.art.mkdir()
        entries = []
        for key, source in self.PICTURES.items():
            file = key.replace("/", "__") + ".png"
            png = b"hd " + key.encode()
            (self.art / file).write_bytes(png)
            entries.append({"file": file, "source": key, "source_sha256": _sha(source), "kind": "whole",
                            "logical_w": 8, "logical_h": 8, "texture_w": 16, "texture_h": 16, "gutter": 0,
                            "png_sha256": _sha(png)})
        (self.art / "listing.json").write_text(json.dumps({"format": package_hd_art.FORMAT, "version": 1,
                                                           "game": fp_hd_art.CODE["fish"], "scale": 2,
                                                           "pictures": entries}), encoding="utf-8")
        self.make_old()

    def make_old(self) -> None:
        """The copy being replaced: patched with the art in full, its record in its marker file."""
        shutil.rmtree(self.base / "old", ignore_errors=True)
        self.old = self.copy("old")
        self.old_state: dict = {}
        fast_repatch.install_hd("fish", 2, self.old, False, self.art, None, self.old_state)
        self.write_marker(self.old, self.old_state)

    def clean(self) -> None:
        shutil.rmtree(self.base / "new")
        shutil.rmtree(self.base / "fresh")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def copy(self, name: str) -> Path:
        target = self.base / name
        shutil.copytree(self.vanilla, target)
        return target

    @staticmethod
    def write_marker(copy: Path, state: dict) -> None:
        stored = {k: v for k, v in state.items() if k != "reused"}
        (copy / fast_repatch.MARKERS["fish"]).write_text(json.dumps({"hd_art_install": stored}), encoding="utf-8")

    def hd(self, copy: Path) -> Path:
        return fp_hd_art.hd_folder("fish", copy, 2)

    def again(self, blue_dead: bool = False, change=None) -> tuple[bool, Path, dict]:
        """Patches a new copy (the copy being replaced: self.old), and a fresh one the same way; returns whether the
        art was reused, the new copy, and its state, after checking both copies hold the same files."""
        new, fresh = self.copy("new"), self.copy("fresh")
        for copy in (new, fresh):
            if change:
                change(copy)
        state: dict = {}
        done = fast_repatch.install_hd("fish", 2, new, blue_dead, self.art, self.old, state)
        fresh_state: dict = {}
        fresh_done = fast_repatch.install_hd("fish", 2, fresh, blue_dead, self.art, None, fresh_state)
        self.assertEqual(_tree(new), _tree(fresh))
        self.assertEqual(done, fresh_done)
        self.assertFalse(fresh_state["reused"])
        self.assertEqual({k: v for k, v in state.items() if k != "reused"},
                         {k: v for k, v in fresh_state.items() if k != "reused"})
        self.assertEqual(state["files"], fast_repatch.record(self.hd(new)))
        return state["reused"], new, state

    def test_a_first_install_records_every_file_it_wrote(self) -> None:
        self.assertFalse(self.old_state["reused"])
        self.assertEqual(sorted(self.old_state["files"]), sorted(p.name for p in self.hd(self.old).iterdir()))
        self.assertEqual(len(self.old_state["files"]), 6)          # four pictures, listing.json and index.txt
        self.assertEqual(self.old_state["result"]["pictures"], 4)

    def test_nothing_changed_reuses_the_art(self) -> None:
        reused, _, _ = self.again()
        self.assertTrue(reused)

    def test_another_scale_left_over_is_removed_as_a_full_install_does(self) -> None:
        def stale(copy: Path) -> None:
            other = fp_hd_art.hd_folder("fish", copy, 4)
            other.mkdir(parents=True)
            (other / "stale.png").write_bytes(b"x")
        reused, new, _ = self.again(change=stale)
        self.assertTrue(reused)
        self.assertFalse(fp_hd_art.hd_folder("fish", new, 4).exists())

    def test_no_copy_to_replace_installs_in_full(self) -> None:
        new = self.copy("new")
        state: dict = {}
        fast_repatch.install_hd("fish", 2, new, False, self.art, None, state)
        self.assertFalse(state["reused"])

    def test_a_missing_or_broken_record_installs_in_full(self) -> None:
        marker = self.old / fast_repatch.MARKERS["fish"]
        (self.base / "outside.txt").write_bytes(b"outside")
        for text in (None, "not json", "[]", json.dumps({"hd_art_install": "x"}),
                     json.dumps({"hd_art_install": {**self.old_state, "files": []}}),
                     json.dumps({"hd_art_install": {**self.old_state, "files": {"index.txt": "x"}}}),
                     json.dumps({"hd_art_install": {**self.old_state, "files": {"../index.txt": [1, "x"]}}}),
                     # a file outside the HD folders (Codex on #136): never opened, so never truncated
                     json.dumps({"hd_art_install": {**self.old_state, "files": {
                         str(self.base / "outside.txt"): [7, _sha(b"outside")]}}}),
                     json.dumps({"hd_art_install": {**self.old_state, "files": {
                         "sub\\..\\..\\outside.txt": [7, _sha(b"outside")]}}}),
                     # a result missing what the patchers read, or of another type (Codex on #136): no KeyError
                     json.dumps({"hd_art_install": {**self.old_state, "result": {}}}),
                     json.dumps({"hd_art_install": {**self.old_state,
                                                    "result": {**self.old_state["result"], "pictures": "3"}}}),
                     json.dumps({"hd_art_install": {**self.old_state,
                                                    "result": {**self.old_state["result"], "damaged": None}}})):
            with self.subTest(text=text):
                if text is None:
                    marker.unlink(missing_ok=True)
                else:
                    marker.write_text(text, encoding="utf-8")
                reused, _, _ = self.again()
                self.assertFalse(reused)
                self.assertEqual((self.base / "outside.txt").read_bytes(), b"outside")
                self.clean()

    def test_an_unreadable_input_installs_in_full_and_records_nothing_to_reuse(self) -> None:
        real = fast_repatch._file_sha256

        def failing(path, copy_to=None):
            if Path(path).name == "loose.png":
                raise PermissionError(path)
            return real(path, copy_to)
        fast_repatch._file_sha256 = failing
        try:
            new = self.copy("new")
            state: dict = {}
            fast_repatch.install_hd("fish", 2, new, False, self.art, self.old, state)
        finally:
            fast_repatch._file_sha256 = real
        self.assertFalse(state["reused"])
        self.assertIsNone(state["fingerprint"])
        self.assertEqual(state["files"], fast_repatch.record(self.hd(new)))
        self.write_marker(new, state)
        self.assertIsNone(fast_repatch.earlier_state("fish", new))

    def test_another_version_installs_in_full(self) -> None:
        self.write_marker(self.old, {**self.old_state, "version": fast_repatch.VERSION + 1})
        self.assertFalse(self.again()[0])

    def test_changed_code_installs_in_full(self) -> None:
        self.write_marker(self.old, {**self.old_state, "fingerprint": "0" * 64})
        self.assertFalse(self.again()[0])

    def test_blue_dead_changed_installs_in_full(self) -> None:
        self.assertFalse(self.again(blue_dead=True)[0])

    def test_a_changed_game_picture_installs_in_full(self) -> None:
        def loose(copy: Path) -> None:
            (copy / "Images" / "loose.png").write_bytes(b"a mod's picture")

        def inside(copy: Path) -> None:
            with zipfile.ZipFile(copy / "Assets" / "ft.dat", "w") as z:
                z.writestr("Images/inside.png", b"a mod's picture")

        def added(copy: Path) -> None:
            (copy / "Images" / "inside.png").write_bytes(self.PICTURES["Images/inside.png"])

        def nested(copy: Path) -> None:      # a listed picture in a subfolder of Images (Codex on #136)
            (copy / "Images" / "sub" / "deep.png").write_bytes(b"a mod's picture")

        for change in (loose, inside, added, nested):
            with self.subTest(change=change.__name__):
                self.assertFalse(self.again(change=change)[0])
                self.clean()

    def test_changed_art_installs_in_full(self) -> None:
        (self.art / "Images__loose.png.png").write_bytes(b"other art")
        reused, _, state = self.again()
        self.assertFalse(reused)
        self.assertEqual(len(state["result"]["damaged"]), 1)

    def test_an_installed_file_changed_or_removed_by_hand_installs_in_full(self) -> None:
        for change in ("edit", "remove", "same size"):
            with self.subTest(change=change):
                self.make_old()
                target = self.hd(self.old) / "Images__loose.png.png"
                if change == "edit":
                    target.write_bytes(b"edited by hand")
                elif change == "remove":
                    target.unlink()
                else:
                    data = target.read_bytes()
                    target.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
                reused, new, _ = self.again()
                self.assertFalse(reused)
                self.assertEqual((self.hd(new) / "Images__loose.png.png").read_bytes(), b"hd Images/loose.png")
                self.clean()

    def test_a_file_added_by_hand_is_not_carried_over(self) -> None:
        (self.hd(self.old) / "extra.png").write_bytes(b"x")
        reused, new, _ = self.again()
        self.assertTrue(reused)
        self.assertFalse((self.hd(new) / "extra.png").exists())

    @unittest.skipUnless(WINDOWS, "directory junctions")
    def test_a_linked_art_folder_installs_in_full(self) -> None:
        elsewhere = self.base / "elsewhere"
        shutil.move(str(self.hd(self.old)), elsewhere)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(self.hd(self.old)), str(elsewhere)], check=True,
                       capture_output=True)
        try:
            self.assertFalse(self.again()[0])
        finally:
            os.rmdir(self.hd(self.old))

    @unittest.skipUnless(WINDOWS, "directory junctions")
    def test_a_linked_input_installs_in_full(self) -> None:
        """The install follows a link among its inputs, the record never enters one, so a link's target could change
        unseen (Codex on #136): any link in the art folder or the staged Images means a full install."""
        def junction(link: Path, target: Path) -> None:
            target.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)

        links = []
        try:
            with self.subTest(where="art"):
                junction(self.art / "bc3", self.base / "art-elsewhere")
                links.append(self.art / "bc3")
                self.make_old()
                self.assertIsNone(self.old_state["fingerprint"])
                new = self.copy("new")
                state: dict = {}
                fast_repatch.install_hd("fish", 2, new, False, self.art, self.old, state)
                self.assertFalse(state["reused"])
                os.rmdir(links.pop())
                shutil.rmtree(new)
            with self.subTest(where="staged Images"):
                self.make_old()

                def linked_images(copy: Path) -> None:
                    shutil.move(str(copy / "Images"), str(copy.parent / (copy.name + "-images")))
                    junction(copy / "Images", copy.parent / (copy.name + "-images"))
                    links.append(copy / "Images")
                reused, _, state = self.again(change=linked_images)
                self.assertFalse(reused)
                self.assertIsNone(state["fingerprint"])
        finally:
            for link in links:
                os.rmdir(link)


GAMES = {"fish": ("Fish Tycoon", ".fish_tycoon_bug_fix_output.json", "FishTycoonBugFixPatchLog.json"),
         "plant": ("Plant Tycoon", ".plant_tycoon_fix_output.json", "PlantTycoonFixPatchLog.json")}
# Lines of the marker file and the patch log that name the folder or the time (and the report's "reused"); every
# other byte of every file must be the same.
VOLATILE = {"created_utc", "timestamp_utc", "backup_dir", "output_dir", "output_exe", "reused"}


def _plain(value):
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


@unittest.skipUnless(all((VANILLA_GAMES / title / f"{title}.exe").is_file() for title, _, _ in GAMES.values()),
                     f"needs the vanilla games in {VANILLA_GAMES}")
class BothGames(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def patch(self, game: str, output: Path, strength: int) -> dict:
        import tycoon_fix_patcher as tfp
        import tycoon_fix_patcher_gui as gui
        title, _, log = GAMES[game]
        tfp.capture_run({game: {"vanilla_dir": str(VANILLA_GAMES / title), "output_dir": str(output),
                                "enabled": sorted(gui.preset_selection("owners_defaults", game)),
                                "sharp_picture_hd": 2, "sharp_picture_strength": strength,
                                "sharp_picture_fit": "stretch"}}, dry_run=False)
        report = json.loads((output / log).read_text(encoding="utf-8"))
        return next(e for e in report["companion_files"] if "/HD Art/" in str(e.get("path", "")))

    def same(self, game: str, a: Path, b: Path) -> None:
        _, marker, log = GAMES[game]
        ta, tb = _tree(a), _tree(b)
        self.assertEqual(sorted(ta), sorted(tb))
        differ = sorted(k for k in ta if ta[k] != tb[k])
        self.assertLessEqual(set(differ), {marker, log}, differ)
        for name in (marker, log):
            self.assertEqual(_plain(json.loads((a / name).read_text(encoding="utf-8"))),
                             _plain(json.loads((b / name).read_text(encoding="utf-8"))), name)

    def test_patch_change_one_setting_patch_again_is_a_full_patch(self) -> None:
        for game, (title, _, _) in GAMES.items():
            with self.subTest(game=game):
                again, fresh = self.base / game / "again" / title, self.base / game / "fresh" / title
                self.assertNotIn("reused", self.patch(game, again, 50))
                first = _tree(again)
                self.assertEqual(self.patch(game, again, 70).get("reused"), True)
                self.assertNotEqual(_tree(again), first)        # the setting changed a file
                self.assertNotIn("reused", self.patch(game, fresh, 70))
                self.same(game, again, fresh)
                # A file of the installed art changed by hand: the next patch installs it in full, the same again.
                hd = fp_hd_art.hd_folder(game, again, 2)
                victim = next(p for p in sorted(hd.iterdir()) if p.suffix in (".png", ".dds"))
                victim.write_bytes(b"changed by hand")
                self.assertNotIn("reused", self.patch(game, again, 70))
                self.same(game, again, fresh)
                shutil.rmtree(self.base / game)


if __name__ == "__main__":
    unittest.main()
