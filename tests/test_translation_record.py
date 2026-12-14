"""scripts/translation_submissions.py: a translation pull request's files read as data (fetch-pr), their shape and
the patcher's validator (shape, validate), and the record of scanned files, translations/manifest.json (record),
which the release and Download from GitHub... trust. GitHub and VirusTotal are mocked."""

from __future__ import annotations

import base64
import datetime as dt
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import translation_format as tfmt  # noqa: E402
import translation_pr_comment as tpc  # noqa: E402
import translation_public as tp  # noqa: E402
import translation_submissions as ts  # noqa: E402
import virustotal_scan as vt  # noqa: E402

HEAD = "a" * 40
NEWER = "b" * 40
REPO = "o/r"
ENTRIES = [tfmt.Entry(tfmt.make_key("strings", "1", "Age: "), "Age: "),
           tfmt.Entry(tfmt.make_key("strings", "69", "You have sold %d fish!"), "You have sold %d fish!")]


def translation(game: str = "fish", language: str = "Français", code: str = "fr", translator: str = "Ann Lee",
                texts=("Âge : ", "")) -> bytes:
    f = tfmt.new_file(game, ENTRIES, language, code, translator)
    for row, text in zip(f.rows, texts):
        row.translation = text
    return tfmt.to_bytes(f)


GOOD = translation()
BAD = translation(language="Deutsch", code="de", texts=("x@example.com", ""))


class FakeApi:
    """The GitHub API as fetch-pr reads it: `files` are (listing item, bytes or None)."""

    def __init__(self, files, association="NONE", heads=(HEAD,)):
        self.files = list(files)
        self.association = association
        self.heads = list(heads)
        self.paths: list[str] = []
        self.blobs = {tp.blob_sha(data): data for _item, data in self.files if data is not None}

    def __call__(self, path, token):
        self.paths.append(path)
        assert token == "t"
        if path == f"/repos/{REPO}/pulls/7":
            head = self.heads.pop(0) if len(self.heads) > 1 else self.heads[0]
            return json.dumps({"head": {"sha": head}, "author_association": self.association}).encode()
        if path.startswith(f"/repos/{REPO}/pulls/7/files"):
            items = [item for item, _data in self.files] if "page=1" in path else []
            return json.dumps(items).encode()
        if path.startswith(f"/repos/{REPO}/git/blobs/"):
            data = self.blobs[path.rsplit("/", 1)[1]]
            size = len(data) if len(data) <= ts.MAX_BYTES else ts.MAX_BYTES + 1
            return json.dumps({"size": size, "content": base64.b64encode(data).decode()}).encode()
        raise AssertionError(path)


def item(name, data=None, status="added", previous=None):
    entry = {"filename": name, "status": status}
    if data is not None:
        entry["sha"] = tp.blob_sha(data)
    if previous is not None:
        entry["previous_filename"] = previous
    return entry, data


class Work(unittest.TestCase):
    def setUp(self) -> None:
        self.work = Path(tempfile.mkdtemp(prefix="ftfp-submission-"))
        self.addCleanup(shutil.rmtree, self.work, True)


class FetchPr(Work):
    def test_files_are_read_as_data_by_sha_under_numbered_names(self) -> None:
        api = FakeApi([item("translations/fish/fr.tsv", GOOD),
                       item("translations/plant/de.tsv", status="removed"),
                       item("translations/fish/fr-ann-lee.tsv", GOOD, status="renamed",
                            previous="translations/fish/fr.txt")])
        listed = ts.fetch_pr(REPO, 7, "t", self.work, api)
        self.assertEqual([(e["path"], e["status"]) for e in listed],
                         [("translations/fish/fr.tsv", "added"), ("translations/plant/de.tsv", "removed"),
                          ("translations/fish/fr-ann-lee.tsv", "renamed")])
        self.assertEqual(Path(listed[0]["local"]).name, "0.bin")
        self.assertEqual(Path(listed[0]["local"]).read_bytes(), GOOD)
        self.assertEqual(listed[1]["local"], "")
        self.assertEqual(listed[2]["previous"], "translations/fish/fr.txt")
        self.assertEqual((self.work / "head.txt").read_text(encoding="utf-8"), HEAD)
        self.assertEqual(json.loads((self.work / "files.json").read_text(encoding="utf-8")), listed)
        self.assertIn(f"/repos/{REPO}/git/blobs/{tp.blob_sha(GOOD)}", api.paths)
        self.assertFalse(any("/contents/" in p for p in api.paths))      # never by name or ref
        self.assertEqual(sorted(p.name for p in (self.work / "files").iterdir()), ["0.bin", "2.bin"])

    def test_anything_else_is_refused_unread(self) -> None:
        api = FakeApi([item("src/other.py", b"print(1)"),
                       item("translations/fish/evil.exe", b"MZ"),
                       item("translations/fish/sub/fr.tsv", GOOD),
                       item("translations/README.md", b"# hi"),
                       item("translations/manifest.json", b"{}"),
                       item("translations/fish/fr.tsv", GOOD, status="renamed", previous="src/x.py"),
                       item("translations/plant/big.tsv", b"x" * (ts.MAX_BYTES + 1))])
        listed = ts.fetch_pr(REPO, 7, "t", self.work, api)
        self.assertEqual(listed[0]["path"], "(outside translations/)")             # its name is not even kept
        for entry in listed:
            self.assertTrue(entry.get("error"), entry)
            self.assertEqual(entry["local"], "")
        blobs = [p for p in api.paths if "/git/blobs/" in p]
        self.assertEqual(blobs, [f"/repos/{REPO}/git/blobs/{tp.blob_sha(b'x' * (ts.MAX_BYTES + 1))}"])
        self.assertNotIn("src/x.py", json.dumps(listed))                           # a refused old name is not echoed

    def test_the_owners_repository_files_are_passed_over(self) -> None:
        for association in ("OWNER", "MEMBER", "COLLABORATOR"):
            with self.subTest(association=association):
                api = FakeApi([item("translations/README.md", b"# hi"), item("translations/manifest.json", b"{}"),
                               item("translations/fish/fr.tsv", GOOD)], association=association)
                listed = ts.fetch_pr(REPO, 7, "t", self.work, api)
                self.assertEqual([e["status"] for e in listed], ["repository", "repository", "added"])
                ok, _text = ts.shape(listed)
                self.assertTrue(ok)
                ok, text = ts.validate(listed, HEAD)
                self.assertTrue(ok, text)
                self.assertIn("a repository file changed by the owner", text)

    def test_a_new_commit_meanwhile_checks_nothing(self) -> None:
        api = FakeApi([item("translations/fish/fr.tsv", GOOD)], heads=(HEAD, NEWER))
        with self.assertRaises(ts.HeadMoved):
            ts.fetch_pr(REPO, 7, "t", self.work, api)
        self.assertFalse((self.work / "files.json").exists())
        self.assertFalse((self.work / "head.txt").exists())

    def test_the_command_needs_its_environment(self) -> None:
        with mock.patch.dict(os.environ, {"WORK": str(self.work), "PR_NUMBER": "7; x", "REPO": REPO,
                                          "GH_TOKEN": "t"}):
            self.assertEqual(ts.main(["fetch-pr"]), 2)
        with mock.patch.dict(os.environ, {"WORK": str(self.work), "PR_NUMBER": "7", "REPO": REPO, "GH_TOKEN": "t"}), \
                mock.patch.object(ts, "fetch_pr", side_effect=ts.HeadMoved("moved")), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(ts.main(["fetch-pr"]), 1)
        self.assertIn("refused: moved", out.getvalue())

    def test_api_requests_stay_on_api_github_com(self) -> None:
        with self.assertRaises(ValueError):
            ts._api("https://evil.example/x", "t")
        with self.assertRaises(urllib.error.URLError):
            ts._NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.example/")
        with self.assertRaises(urllib.error.URLError):
            tpc._SameHost().redirect_request(None, None, 302, "", {}, "https://evil.example/")


class ShapeAndValidate(Work):
    def entries(self, files) -> list[dict]:
        return ts.fetch_pr(REPO, 7, "t", self.work, FakeApi(files))

    def test_good_files_pass_both(self) -> None:
        listed = self.entries([item("translations/fish/fr.tsv", GOOD),
                               item("translations/plant/old.tsv", status="removed")])
        ok, text = ts.shape(listed)
        self.assertTrue(ok, text)
        self.assertIn("Every changed file is one of the", text)
        ok, text = ts.validate(listed, HEAD)
        self.assertTrue(ok, text)
        self.assertIn("`translations/fish/fr.tsv`: **passed**", text)
        self.assertIn("removed (nothing to check", text)
        self.assertIn(HEAD[:12], text)
        self.assertNotIn("<!--", text)                                     # the comment's marker is the commenter's

    def test_shape_refuses_before_the_validator(self) -> None:
        listed = self.entries([item("translations/fish/fr.tsv", b"\xff\xfe not utf-8"),
                               item("translations/README.md", status="removed")])
        ok, text = ts.shape(listed)
        self.assertFalse(ok)
        self.assertIn("not UTF-8", text)
        self.assertIn("kept by the maintainer", text)

    def test_the_validator_refuses_and_masks_email_addresses(self) -> None:
        listed = self.entries([item("translations/fish/de.tsv", BAD)])
        self.assertTrue(ts.shape(listed)[0])
        ok, text = ts.validate(listed, HEAD)
        self.assertFalse(ok)
        self.assertIn("**refused**", text)
        self.assertNotIn("x@example.com", text)

    def test_the_commands_write_their_reports(self) -> None:
        self.entries([item("translations/fish/de.tsv", BAD)])
        with mock.patch.dict(os.environ, {"WORK": str(self.work)}), \
                mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(ts.main(["shape"]), 0)
            self.assertEqual(ts.main(["validate"]), 1)
        self.assertIn("### File check", (self.work / "shape.md").read_text(encoding="utf-8"))
        self.assertIn("### Translation check", (self.work / "validate.md").read_text(encoding="utf-8"))


class FakeScanner:
    def __init__(self, flagged=()) -> None:
        self.flagged = set(flagged)
        self.calls: list[str] = []

    def __call__(self, path, data):
        self.calls.append(path)
        if path in self.flagged:
            return vt.Verdict(path, "flagged", tp.sha256(data), ["Engine A"], "1 of 70 engines")
        return vt.Verdict(path, "clean", tp.sha256(data), detail="0 of 70 engines flagged it")


class Record(unittest.TestCase):
    T1 = dt.datetime(2026, 12, 14, 1, 2, 3, tzinfo=dt.timezone.utc)
    T2 = dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc)

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="ftfp-record-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        for game in tp.GAMES:
            (self.root / "translations" / game).mkdir(parents=True)
            (self.root / "translations" / game / ".gitkeep").write_bytes(b"")
        (self.root / "translations" / "README.md").write_text("# x\n", encoding="utf-8")
        self.write("translations/fish/fr.tsv", GOOD)
        self.write("translations/plant/fr.tsv", translation(game="plant", translator="(TEST) Bot"))
        self.write("translations/fish/de.tsv", BAD)

    def write(self, path: str, data: bytes) -> None:
        (self.root / path).write_bytes(data)

    def manifest_text(self) -> str:
        return (self.root / tp.MANIFEST).read_text(encoding="utf-8")

    def test_valid_files_are_scanned_and_recorded_with_what_the_release_needs(self) -> None:
        scanner = FakeScanner()
        manifest, problems = ts.record(self.root, scanner, self.T1)
        self.assertEqual(sorted(scanner.calls), ["translations/fish/fr.tsv", "translations/plant/fr.tsv"])
        self.assertEqual(sorted(manifest["files"]), ["translations/fish/fr.tsv", "translations/plant/fr.tsv"])
        self.assertEqual(manifest["files"]["translations/fish/fr.tsv"], {
            "sha256": tp.sha256(GOOD), "scanned": "2026-12-14T01:02:03Z", "verdict": "clean",
            "detail": "0 of 70 engines flagged it", "game": "fish", "language": "Français", "code": "fr",
            "credit": "Ann Lee", "test": False})
        self.assertIs(manifest["files"]["translations/plant/fr.tsv"]["test"], True)
        [problem] = problems
        self.assertIn("translations/fish/de.tsv: refused by the validator", problem)
        self.assertNotIn("x@example.com", problem)
        self.assertEqual(json.loads(self.manifest_text()), manifest)
        self.assertTrue(self.manifest_text().endswith("}\n"))
        self.assertEqual(tp.manifest_files(self.manifest_text()), manifest["files"])

    def test_a_file_recorded_clean_is_not_scanned_again_and_the_record_does_not_change(self) -> None:
        ts.record(self.root, FakeScanner(), self.T1)
        first = self.manifest_text()
        scanner = FakeScanner()
        ts.record(self.root, scanner, self.T2)
        self.assertEqual(scanner.calls, [])
        self.assertEqual(self.manifest_text(), first)                      # the workflow's comparison passes
        changed = translation(texts=("Âge :", "Vous avez vendu %d poissons !"))
        self.write("translations/fish/fr.tsv", changed)
        manifest, _problems = ts.record(self.root, scanner, self.T2)
        self.assertEqual(scanner.calls, ["translations/fish/fr.tsv"])
        entry = manifest["files"]["translations/fish/fr.tsv"]
        self.assertEqual((entry["sha256"], entry["scanned"]), (tp.sha256(changed), "2026-12-20T00:00:00Z"))

    def test_flagged_and_unscanned_files_are_left_out(self) -> None:
        manifest, problems = ts.record(self.root, FakeScanner(flagged={"translations/fish/fr.tsv"}), self.T1)
        self.assertNotIn("translations/fish/fr.tsv", manifest["files"])
        self.assertTrue(any("translations/fish/fr.tsv: flagged (Engine A)" in p for p in problems), problems)
        # No VirusTotal key: nothing new is recorded (never "clean" by default), and the run says why.
        (self.root / tp.MANIFEST).unlink()
        manifest, problems = ts.record(self.root, ts.vt_scanner(""), self.T1)
        self.assertEqual(manifest["files"], {})
        self.assertTrue(any("not scanned" in p and vt.NO_KEY in p for p in problems), problems)

    def test_a_flagged_record_is_scanned_again(self) -> None:
        entry = {"sha256": tp.sha256(GOOD), "scanned": "x", "verdict": "flagged"}
        (self.root / tp.MANIFEST).write_text(json.dumps({"files": {"translations/fish/fr.tsv": entry}}),
                                             encoding="utf-8")
        scanner = FakeScanner()
        ts.record(self.root, scanner, self.T1)
        self.assertIn("translations/fish/fr.tsv", scanner.calls)

    def test_the_command_fails_when_a_file_is_left_out_and_says_the_manifest_was_written(self) -> None:
        work = self.root / "work"
        output = self.root / "output.txt"
        env = {"WORK": str(work), "GITHUB_OUTPUT": str(output), "VT_API_KEY": ""}
        manifest = {"files": {"translations/fish/fr.tsv": {}}}
        with mock.patch.dict(os.environ, env), mock.patch("sys.stdout", new_callable=io.StringIO) as out, \
                mock.patch.object(ts, "record", return_value=(manifest, ["translations/fish/de.tsv: refused"])):
            self.assertEqual(ts.main(["record"]), 1)
        self.assertIn("written=true", output.read_text(encoding="utf-8"))
        self.assertIn("::error::translations/fish/de.tsv: refused", out.getvalue())
        self.assertIn("1 translation file(s) recorded clean", (work / "record.md").read_text(encoding="utf-8"))
        with mock.patch.dict(os.environ, env), mock.patch("sys.stdout", new_callable=io.StringIO), \
                mock.patch.object(ts, "record", return_value=(manifest, [])):
            self.assertEqual(ts.main(["record"]), 0)

    def test_the_key_is_masked_and_never_printed(self) -> None:
        work = self.root / "work"
        with mock.patch.dict(os.environ, {"WORK": str(work), "VT_API_KEY": "sekrit-key", "GITHUB_ACTIONS": "true"}), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out, \
                mock.patch.object(ts, "record", return_value=({"files": {}}, ["x: not scanned: sekrit-key refused"])):
            ts.main(["record"])
        printed = out.getvalue()
        self.assertTrue(printed.startswith("::add-mask::sekrit-key\n"))
        self.assertEqual(printed.count("sekrit-key"), 1)
        self.assertNotIn("sekrit-key", (work / "record.md").read_text(encoding="utf-8"))

    def test_the_committed_record_matches_the_folder_when_there_is_one(self) -> None:
        """Once translations/manifest.json is committed, every entry names a file that is there, with its
        bytes: a stale record fails translation-record.yml on main."""
        path = ROOT / tp.MANIFEST
        if not path.is_file():
            self.skipTest("no translations/manifest.json committed yet (run translation-record and commit it)")
        for relative, entry in tp.manifest_files(path.read_bytes()).items():
            with self.subTest(path=relative):
                self.assertEqual(entry.get("verdict"), "clean")
                self.assertTrue(tp.recorded_clean(tp.manifest_files(path.read_bytes()), relative,
                                                  (ROOT / relative).read_bytes()))


if __name__ == "__main__":
    unittest.main()
