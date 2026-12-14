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
        release = mock.Mock(NAME="P.zip", VERSION="v1.0.34", ASSET_LIMIT=1_900_000_000)
        manifests = [{"file": "P.zip", "size": 1, "sha256": "AB" * 32, "entries": []}]
        said = []
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(hc, "run", side_effect=lambda args, *a, **k: commands.append(args) or ""), \
                mock.patch.object(hc, "check_main", return_value="f" * 40), \
                mock.patch.object(hc, "version_at", return_value="v1.0.34"), \
                mock.patch.object(hc, "read_at", return_value="## Unreleased\n\n## v1.0.34\n\n- new\n"), \
                mock.patch.object(hc, "tag_exists", return_value=False), \
                mock.patch.object(hc, "build", return_value=(ROOT, manifests)), \
                mock.patch.object(hc, "load_build_release", return_value=release), \
                mock.patch.object(hc, "unzip", return_value=Path(tmp)), \
                mock.patch.object(hc, "smoke_patcher", return_value=[]), \
                mock.patch.object(hc, "check_sizes"):
            notes = hc.hard_check("HEAD", "origin/main", Path(tmp), dry_run=True, say=said.append)
        self.assertEqual([c for c in commands if c[0] == "gh"], [])
        self.assertIn("| `P.zip` | 1 |", notes)
        self.assertTrue(notes.startswith("- new\n"))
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


class TheGuardsBeforeBuilding(unittest.TestCase):
    """The main PC, 2026-12-13: refuse while CHANGELOG's Unreleased has entries, refuse a new release whose tag
    exists and an update whose tag does not, all before anything is built."""

    TEXT = "# Changelog\n\n## Unreleased\n\n## v1.0.34\n\n- new\n\n## v1.0.33\n\n- old\n"

    def test_an_empty_unreleased_passes_and_gives_the_section(self) -> None:
        self.assertEqual(hc.check_changelog(self.TEXT, "v1.0.34"), "- new")
        self.assertEqual(hc.check_changelog(self.TEXT.replace("## Unreleased\n\n", ""), "v1.0.34"), "- new")
        self.assertEqual(hc.check_changelog(self.TEXT.replace("\n", "\r\n"), "v1.0.34"), "- new")

    def test_entries_under_unreleased_are_refused(self) -> None:
        text = self.TEXT.replace("## Unreleased\n\n", "## Unreleased\n\n- forgotten\n\n")
        with self.assertRaisesRegex(hc.HardCheckFailed, "entries under \"## Unreleased\""):
            hc.check_changelog(text, "v1.0.34")
        with self.assertRaisesRegex(hc.HardCheckFailed, "no \"## v1.0.35\""):
            hc.check_changelog(self.TEXT, "v1.0.35")

    def test_the_tag_rules(self) -> None:
        hc.check_tag("v1.0.34", update=False, exists=False)
        hc.check_tag("v1.0.34", update=True, exists=True)
        with self.assertRaisesRegex(hc.HardCheckFailed, "tag v1.0.33 already exists"):
            hc.check_tag("v1.0.33", update=False, exists=True)
        with self.assertRaisesRegex(hc.HardCheckFailed, "--update: there is no tag v1.0.35"):
            hc.check_tag("v1.0.35", update=True, exists=False)

    def test_the_version_and_the_tag_are_read_without_building(self) -> None:
        seen = []

        def run(args, *a, **k):
            seen.append(args)
            if args[:2] == ["git", "show"]:
                return 'X = 1\nVERSION = "v1.0.34"\n'
            return "abc\trefs/tags/v1.0.34" if args[:2] == ["git", "ls-remote"] else ""

        with mock.patch.object(hc, "run", side_effect=run):
            self.assertEqual(hc.version_at(ROOT, "f" * 40), "v1.0.34")
            self.assertTrue(hc.tag_exists("v1.0.34", "o/r", ROOT))
            self.assertTrue(hc.tag_exists("v1.0.34", None, ROOT))
        self.assertIn(["git", "show", f"{'f' * 40}:scripts/build_release.py"], seen)
        self.assertIn(["git", "ls-remote", "--tags", "https://github.com/o/r.git", "refs/tags/v1.0.34"], seen)
        self.assertIn(["git", "ls-remote", "--tags", "origin", "refs/tags/v1.0.34"], seen)
        with mock.patch.object(hc, "run", return_value=""):
            self.assertFalse(hc.tag_exists("v1.0.34", None, ROOT))
            with self.assertRaisesRegex(hc.HardCheckFailed, "no VERSION line"):
                hc.version_at(ROOT, "f" * 40)

    def check(self, text: str, tag: bool, update: bool = False):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(hc, "run", return_value=""), \
                mock.patch.object(hc, "check_main", return_value="f" * 40), \
                mock.patch.object(hc, "version_at", return_value="v1.0.34"), \
                mock.patch.object(hc, "read_at", return_value=text), \
                mock.patch.object(hc, "tag_exists", return_value=tag), \
                mock.patch.object(hc, "build") as build:
            with self.assertRaises(hc.HardCheckFailed) as caught:
                hc.hard_check("HEAD", "origin/main", Path(tmp), dry_run=True, update=update, say=lambda line: None)
            build.assert_not_called()
        return str(caught.exception)

    def test_each_guard_stops_before_the_build(self) -> None:
        self.assertIn("Unreleased", self.check(self.TEXT.replace("## v1.0.34\n\n- new\n\n", "")
                                               .replace("## Unreleased\n\n", "## Unreleased\n\n- x\n\n"), False))
        self.assertIn("already exists", self.check(self.TEXT, tag=True))
        self.assertIn("--update", self.check(self.TEXT, tag=False, update=True))

    def test_the_main_branchs_changelog_and_version_agree(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import build_release
        finally:
            sys.path.remove(str(ROOT / "scripts"))
        self.assertTrue(hc.check_changelog(text, build_release.VERSION))
        self.assertIn(f"Current release: **{build_release.VERSION}**", (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
