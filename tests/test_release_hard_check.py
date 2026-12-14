"""The release hard check (scripts/release_hard_check.py): the parts that run without GitHub or a full build."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import release_hard_check as hc  # noqa: E402


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=", *args], cwd=repo, check=True,
                          capture_output=True, text=True).stdout.strip()


class MainHoldsTheHead(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        git(self.repo, "init", "-q", "-b", "work")
        (self.repo / "a.txt").write_text("a")
        git(self.repo, "add", "a.txt")
        git(self.repo, "commit", "-q", "-m", "a")
        self.head = git(self.repo, "rev-parse", "HEAD")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_the_same_commit_and_a_merge_with_the_same_tree_pass(self) -> None:
        self.assertEqual(hc.check_main(self.repo, self.head, self.head), self.head)
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "a merge-like commit, same tree")
        self.assertEqual(hc.check_main(self.repo, self.head, "HEAD"), git(self.repo, "rev-parse", "HEAD"))

    def test_main_with_untested_changes_fails(self) -> None:
        (self.repo / "b.txt").write_text("b")
        git(self.repo, "add", "b.txt")
        git(self.repo, "commit", "-q", "-m", "untested")
        with self.assertRaisesRegex(hc.HardCheckFailed, "changes the tested head"):
            hc.check_main(self.repo, self.head, "HEAD")

    def test_main_without_the_head_fails(self) -> None:
        (self.repo / "b.txt").write_text("b")
        git(self.repo, "add", "b.txt")
        git(self.repo, "commit", "-q", "-m", "later")
        later = git(self.repo, "rev-parse", "HEAD")
        with self.assertRaisesRegex(hc.HardCheckFailed, "does not contain"):
            hc.check_main(self.repo, later, self.head)


class TheUnzippedZips(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_a_folder_that_holds_anything_is_refused(self) -> None:
        (self.tmp / "x").mkdir()
        self.assertEqual(hc.empty_folder(self.tmp / "x"), self.tmp / "x")
        (self.tmp / "x" / "old").write_text("")
        with self.assertRaisesRegex(hc.HardCheckFailed, "not empty"):
            hc.empty_folder(self.tmp / "x")

    def patcher(self, files: dict[str, str]) -> Path:
        folder = self.tmp / "unzipped"
        for name, text in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, encoding="utf-8")
        return folder

    def test_every_module_imports_from_the_unzipped_folder(self) -> None:
        self.assertEqual(hc.smoke_patcher(self.patcher({"src/a.py": "import b\n", "src/b.py": "X = 1\n"})), [])

    def test_a_missing_module_fails(self) -> None:
        problems = hc.smoke_patcher(self.patcher({"src/a.py": "import fp_not_packaged_xyz\n"}))
        self.assertEqual(len(problems), 1)
        self.assertIn("a: cannot be imported: ModuleNotFoundError", problems[0])

    def test_a_module_from_outside_fails(self) -> None:
        outside = self.tmp / "elsewhere"
        outside.mkdir()
        (outside / "stray_module_xyz.py").write_text("")
        code = f"import sys\nsys.path.append({str(outside)!r})\nimport stray_module_xyz\n"
        problems = hc.smoke_patcher(self.patcher({"src/a.py": code}))
        self.assertEqual(len(problems), 1)
        self.assertIn("stray_module_xyz: loaded from outside the unzipped release", problems[0])

    def test_an_art_zip_matches_its_manifest_and_listing(self) -> None:
        art = self.tmp / "art"
        (art / "assets/hd_art/ft/2x/bc3").mkdir(parents=True)
        names = ["assets/hd_art/ft/2x/listing.json", "assets/hd_art/ft/2x/a.png", "assets/hd_art/ft/2x/bc3/a.dds"]
        for name in names:
            (art / name).write_text("x")
        shipped = lambda folder: [folder / "listing.json", folder / "a.png", folder / "bc3" / "a.dds"]  # noqa: E731
        manifest = {"file": "Fish-HD-Art-2x.zip", "entries": names}
        self.assertEqual(hc.check_art(art, manifest, shipped), [])
        (art / "assets/hd_art/ft/2x/stray.png").write_text("x")
        problems = hc.check_art(art, manifest, shipped)
        self.assertEqual(len(problems), 2)
        self.assertIn("stray.png", problems[0])
        self.assertIn("listing's shipped files", problems[1])


class TheGateAndTheNotes(unittest.TestCase):
    def test_the_size_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.zip").write_bytes(b"x" * 10)
            hc.check_sizes(Path(tmp), [{"file": "a.zip", "size": 10}], 11)
            with self.assertRaisesRegex(hc.HardCheckFailed, "must stay under 10"):
                hc.check_sizes(Path(tmp), [{"file": "a.zip", "size": 10}], 10)
            with self.assertRaisesRegex(hc.HardCheckFailed, "in its manifest"):
                hc.check_sizes(Path(tmp), [{"file": "a.zip", "size": 9}], 100)

    def test_the_changelog_section(self) -> None:
        text = "# Changelog\n\n## Unreleased\n\n- next\n\n## v1.0.33\n\n- one\n- two\n\n## v1.0.32\n\n- old\n"
        self.assertEqual(hc.changelog_section(text, "v1.0.33"), "- one\n- two")
        with self.assertRaisesRegex(hc.HardCheckFailed, "no \"## v1.0.34\""):
            hc.changelog_section(text, "v1.0.34")

    def test_the_notes_hold_every_asset_and_the_commit(self) -> None:
        manifests = [{"file": "P.zip", "size": 1234, "sha256": "AB" * 32},
                     {"file": "P-Fish-HD-Art-2x.zip", "size": 5, "sha256": "CD" * 32}]
        notes = hc.release_notes("- one", manifests, "f" * 40)
        self.assertTrue(notes.startswith("- one\n"))
        self.assertIn(f"| `P.zip` | 1,234 | `{'AB' * 32}` |", notes)
        self.assertIn(f"| `P-Fish-HD-Art-2x.zip` | 5 | `{'CD' * 32}` |", notes)
        self.assertIn(f"Built from commit `{'f' * 40}`.", notes)
        self.assertNotIn(hc.ADDED_HEADING, notes)
        updated = hc.release_notes("- one", manifests, "f" * 40, added=["P-Fish-HD-Art-2x.zip"])
        self.assertTrue(updated.endswith(f"{hc.ADDED_HEADING}\n\n- `P-Fish-HD-Art-2x.zip`\n"))

    def test_the_title(self) -> None:
        self.assertEqual(hc.release_title("v1.0.34"), "Fish & Plant Tycoon Fix Patcher v1.0.34")

    def test_create_or_update_in_place(self) -> None:
        create = hc.publish_commands("v1", "T", "abc", Path("n.md"), [Path("a.zip")], update=False, repo="o/r")
        self.assertEqual(create, [["gh", "release", "create", "v1", "a.zip", "--target", "abc", "--title", "T",
                                   "--notes-file", "n.md", "--latest", "--repo", "o/r"]])
        update = hc.publish_commands("v1", "T", "abc", Path("n.md"), [Path("a.zip")], update=True, repo=None)
        self.assertEqual(update, [["gh", "release", "upload", "v1", "a.zip", "--clobber"],
                                  ["gh", "release", "edit", "v1", "--notes-file", "n.md"]])


class TheDryRun(unittest.TestCase):
    def test_it_never_runs_gh_and_prints_the_notes(self) -> None:
        commands = []
        release = mock.Mock(NAME="P.zip", VERSION="v1.0.33", ASSET_LIMIT=1_900_000_000)
        manifests = [{"file": "P.zip", "size": 1, "sha256": "AB" * 32, "entries": []}]
        said = []
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(hc, "run", side_effect=lambda args, *a, **k: commands.append(args) or ""), \
                mock.patch.object(hc, "check_main", return_value="f" * 40), \
                mock.patch.object(hc, "build", return_value=(ROOT, manifests)), \
                mock.patch.object(hc, "load_build_release", return_value=release), \
                mock.patch.object(hc, "unzip", return_value=Path(tmp)), \
                mock.patch.object(hc, "smoke_patcher", return_value=[]), \
                mock.patch.object(hc, "check_sizes"):
            notes = hc.hard_check("HEAD", "origin/main", Path(tmp), dry_run=True, say=said.append)
        self.assertEqual([c for c in commands if c[0] == "gh"], [])
        self.assertIn("| `P.zip` | 1 |", notes)
        self.assertTrue(said[-1].startswith("5. (dry run) the notes:"))

    def test_the_first_failure_stops_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(hc, "run", return_value=""), \
                mock.patch.object(hc, "check_main", side_effect=hc.HardCheckFailed("main moved")), \
                mock.patch.object(hc, "build") as build:
            self.assertEqual(hc.main(["--head", "HEAD", "--dry-run", "--work", tmp]), 1)
            build.assert_not_called()

    def test_no_pc_paths(self) -> None:
        text = (ROOT / "scripts" / "release_hard_check.py").read_text(encoding="utf-8")
        for pattern in ("C:\\\\", "C:/", "Users", "/home/"):
            self.assertNotIn(pattern, text)


if __name__ == "__main__":
    unittest.main()
