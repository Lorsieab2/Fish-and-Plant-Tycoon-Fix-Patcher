"""The translation pull request checks after GitHub stopped running pull_request_target workflows on public
repositories: translation-pr.yml (plain pull_request: read-only, no secrets) and translation-pr-comment.yml
(workflow_run: comments the first run's result, read as data by scripts/translation_pr_comment.py).

The workflows cannot run here; these tests pin their safety properties as text and, when PyYAML is installed, as
parsed YAML too. GitHub is mocked for the comment script. Ported from the Virtual Villagers patcher (its PR #1034).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
sys.path.insert(0, str(ROOT / "scripts"))

import translation_pr_comment as tpc  # noqa: E402

try:
    import yaml
except ImportError:                                       # not a project dependency: the text checks still run
    yaml = None

HEAD = "a" * 40
NEWER = "b" * 40
REPO = "o/r"


def _without_comments(text: str) -> str:
    """The workflow without its comment lines and trailing comments (none of ours has a # inside a value)."""
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        lines.append(re.sub(r"\s+#\s.*$", "", line))
    return "\n".join(lines)


def _body(name: str) -> str:
    return _without_comments((WORKFLOWS / name).read_text(encoding="utf-8"))


def _run_blocks(text: str) -> list[str]:
    """The body of every run: script (block or one-line)."""
    blocks, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", lines[i])
        if m:
            indent, rest = len(m.group(1)), m.group(2)
            if rest.startswith(("|", ">")):
                body = []
                i += 1
                while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
                    body.append(lines[i])
                    i += 1
                blocks.append("\n".join(body))
                continue
            blocks.append(rest)
        i += 1
    return blocks


def _top_permissions(body: str) -> dict:
    m = re.search(r"^permissions:\n((?:  \S.*\n?)+)", body, re.M)
    return dict(line.strip().split(": ") for line in m.group(1).splitlines()) if m else {}


def _load(name: str) -> dict:
    flow = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    flow["on"] = flow.pop("on", flow.pop(True, None))     # PyYAML reads the key `on` as True
    return flow


# ---- every workflow --------------------------------------------------------------------------------------------------

class NoPullRequestTargetTests(unittest.TestCase):
    """GitHub refuses pull_request_target on public repositories by default; it also ran with secrets and write
    access on code anyone can send. No workflow here may use it again."""

    def test_no_workflow_uses_pull_request_target(self) -> None:
        files = sorted(WORKFLOWS.glob("*.y*ml"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(workflow=path.name):
                self.assertNotIn("pull_request_target", _without_comments(path.read_text(encoding="utf-8")))

    @unittest.skipUnless(yaml, "PyYAML is not installed")
    def test_no_workflow_triggers_on_pull_request_target_parsed(self) -> None:
        for path in sorted(WORKFLOWS.glob("*.y*ml")):
            with self.subTest(workflow=path.name):
                on = _load(path.name)["on"]
                triggers = [on] if isinstance(on, str) else list(on)
                self.assertNotIn("pull_request_target", triggers)


# ---- translation-pr.yml: read-only, no secrets -------------------------------------------------------------------------

class PullRequestWorkflowTests(unittest.TestCase):
    NAME = "translation-pr.yml"

    def test_plain_pull_request_read_only_and_no_secrets(self) -> None:
        body = _body(self.NAME)
        on = re.search(r"^on:\n((?:  .*\n)+)", body + "\n", re.M).group(1)
        self.assertRegex(on, r"^  pull_request:\n")
        self.assertEqual(re.findall(r"^  (\w[\w-]*):", on, re.M), ["pull_request"])
        self.assertNotIn("labeled", on)                       # no label path: merging accepts
        self.assertEqual(_top_permissions(body), {"contents": "read", "pull-requests": "read"})
        self.assertEqual(len(re.findall(r"^\s*permissions:", body, re.M)), 1)   # no job widens them
        self.assertNotRegex(body, r":\s*write\b")
        self.assertNotIn("secrets.", body)
        self.assertNotIn("VT_API_KEY", body)
        for forbidden in ("gh pr", "gh api", "gh issue", "git push", "git commit", "accept-translation"):
            self.assertNotIn(forbidden, body)

    def test_reads_the_files_as_data_from_the_default_branchs_scripts(self) -> None:
        body = _body(self.NAME)
        self.assertNotIn("github.head_ref", body)
        for ref in re.findall(r"\bref: (.+)", body):
            self.assertEqual(ref.strip(), "${{ github.event.repository.default_branch }}")
        self.assertEqual(len(re.findall(r"uses: actions/checkout@", body)), body.count("persist-credentials: false"))
        for block in _run_blocks(body):
            self.assertNotIn("${{", block)
        commands = re.findall(r"run: python -I scripts/translation_submissions\.py (\S+)", body)
        self.assertEqual(commands, ["fetch-pr", "shape", "validate", "result"])
        # The validator runs exactly as before: after the files are fetched, on $WORK, by the same command.
        self.assertIn("run: python -I scripts/translation_submissions.py validate", body)

    def test_keeps_the_result_for_the_comment_workflow(self) -> None:
        body = _body(self.NAME)
        result = body[body.index("name: Write the result"):]
        self.assertIn("if: always()", result)
        for name in ("FETCH: ${{ steps.fetch.outcome }}", "SHAPE: ${{ steps.shape.outcome }}",
                     "VALIDATE: ${{ steps.validate.outcome }}", "PR_HEAD: ${{ github.event.pull_request.head.sha }}"):
            self.assertIn(name, result)
        self.assertIn("name: translation-check-result", body)
        self.assertIn("path: ${{ runner.temp }}/submission/result/result.json", body)

    @unittest.skipUnless(yaml, "PyYAML is not installed")
    def test_parsed(self) -> None:
        flow = _load(self.NAME)
        self.assertEqual(list(flow["on"]), ["pull_request"])
        self.assertEqual(flow["permissions"], {"contents": "read", "pull-requests": "read"})
        for job in flow["jobs"].values():
            self.assertNotIn("permissions", job)
            for step in job["steps"]:
                for value in list((step.get("env") or {}).values()) + list((step.get("with") or {}).values()):
                    self.assertNotIn("secrets.", str(value))
                if step.get("uses", "").startswith("actions/checkout"):
                    self.assertIs(step["with"]["persist-credentials"], False)
                    self.assertEqual(step["with"]["ref"], "${{ github.event.repository.default_branch }}")


# ---- translation-pr-comment.yml: workflow_run, never the pull request's code ------------------------------------------

class CommentWorkflowTests(unittest.TestCase):
    NAME = "translation-pr-comment.yml"

    def test_runs_after_translation_pr_and_writes_only_comments(self) -> None:
        body = _body(self.NAME)
        on = re.search(r"^on:\n((?:  .*\n)+)", body + "\n", re.M).group(1)
        self.assertEqual(on, "  workflow_run:\n    workflows: [translation-pr]\n    types: [completed]\n")
        self.assertIn("name: translation-pr\n", (WORKFLOWS / "translation-pr.yml").read_text(encoding="utf-8"))
        permissions = _top_permissions(body)
        self.assertEqual({k for k, v in permissions.items() if v == "write"}, {"pull-requests"})
        self.assertEqual(permissions, {"actions": "read", "contents": "read", "pull-requests": "write"})
        self.assertEqual(len(re.findall(r"^\s*permissions:", body, re.M)), 1)
        self.assertEqual(set(re.findall(r"secrets\.(\w+)", body)), set())
        self.assertIn("if: github.event.workflow_run.event == 'pull_request'", body)

    def test_never_checks_out_or_runs_the_pull_requests_code(self) -> None:
        body = _body(self.NAME)
        self.assertEqual(len(re.findall(r"uses: actions/checkout@", body)), 1)
        self.assertEqual(re.findall(r"\bref: (.+)", body), ["${{ github.event.repository.default_branch }}"])
        self.assertIn("persist-credentials: false", body)
        for forbidden in ("head_branch", "head_repository", "github.head_ref", "pull_request.head", "git fetch",
                          "git checkout", "gh pr checkout", "pip install", "npm ", "git clone"):
            self.assertNotIn(forbidden, body)
        # workflow_run.head_sha only reaches the script as data, to compare with the API.
        self.assertEqual(body.count("workflow_run.head_sha"), 2)                     # concurrency + RUN_HEAD
        self.assertIn("RUN_HEAD: ${{ github.event.workflow_run.head_sha }}", body)
        blocks = _run_blocks(body)
        self.assertEqual(blocks, ["python -I scripts/translation_pr_comment.py"])

    def test_the_download_is_data_outside_the_checkout(self) -> None:
        body = _body(self.NAME)
        download = body[body.index("uses: actions/download-artifact@"):]
        self.assertIn("name: translation-check-result", download)
        self.assertIn("path: ${{ runner.temp }}/translation-check-result", download)
        self.assertIn("run-id: ${{ github.event.workflow_run.id }}", download)
        self.assertIn("RESULT: ${{ runner.temp }}/translation-check-result/result.json", body)
        self.assertLess(body.index("uses: actions/checkout@"), body.index("uses: actions/download-artifact@"))

    def test_actions_match_the_other_workflows(self) -> None:
        text = (WORKFLOWS / self.NAME).read_text(encoding="utf-8")
        tests_yml = (WORKFLOWS / "tests.yml").read_text(encoding="utf-8")
        for action in ("actions/checkout", "actions/setup-python"):
            self.assertEqual(re.search(re.escape(action) + r"@(\S+)", text).group(1),
                             re.search(re.escape(action) + r"@(\S+)", tests_yml).group(1))
        upload = (WORKFLOWS / "translation-pr.yml").read_text(encoding="utf-8")
        self.assertEqual(re.search(r"actions/download-artifact@(\S+)", text).group(1),
                         re.search(r"actions/upload-artifact@(\S+)", upload).group(1))

    @unittest.skipUnless(yaml, "PyYAML is not installed")
    def test_parsed(self) -> None:
        flow = _load(self.NAME)
        self.assertEqual(flow["on"], {"workflow_run": {"workflows": ["translation-pr"], "types": ["completed"]}})
        self.assertEqual(flow["permissions"], {"actions": "read", "contents": "read", "pull-requests": "write"})
        for job in flow["jobs"].values():
            self.assertNotIn("permissions", job)
            for step in job["steps"]:
                uses = step.get("uses", "")
                if uses:
                    self.assertIn(uses.split("@")[0], ("actions/checkout", "actions/setup-python",
                                                       "actions/download-artifact"))
                if uses.startswith("actions/checkout"):
                    self.assertEqual(step["with"], {"ref": "${{ github.event.repository.default_branch }}",
                                                    "persist-credentials": False})
                if uses.startswith("actions/download-artifact"):
                    self.assertTrue(step["with"]["path"].startswith("${{ runner.temp }}/"))
                self.assertNotIn("${{", step.get("run", ""))


# ---- the comment script (GitHub mocked) ----------------------------------------------------------------------------------

class FakeGitHub:
    def __init__(self, *, head=HEAD, files=("translations/fish/fr.tsv",), comments=(), exists=True):
        self.head, self.files, self.comments, self.exists = head, list(files), list(comments), exists
        self.calls = []

    def __call__(self, method, path, body=None):
        self.calls.append((method, path, body))
        if method == "GET" and path == f"/repos/{REPO}/pulls/7":
            return {"head": {"sha": self.head}} if self.exists else None
        if method == "GET" and path.startswith(f"/repos/{REPO}/pulls/7/files"):
            return [{"filename": name} for name in self.files] if "page=1" in path else []
        if method == "GET" and path.startswith(f"/repos/{REPO}/issues/7/comments"):
            return self.comments if "page=1" in path else []
        if method in ("POST", "PATCH"):
            return {}
        raise AssertionError((method, path))

    def written(self):
        return [(m, p, b["body"]) for m, p, b in self.calls if m in ("POST", "PATCH")]


class CommentScriptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Path(tempfile.mkdtemp(prefix="ftfp-comment-"))
        self.addCleanup(shutil.rmtree, self.temp, True)
        self.path = self.temp / "result.json"

    def env(self, **over):
        env = {"REPO": REPO, "RUN_HEAD": HEAD, "RUN_ID": "123", "SERVER_URL": "https://github.com",
               "RESULT": str(self.path), "RUN_PRS": "[]", "RUN_CONCLUSION": "success"}
        env.update(over)
        return env

    def write(self, **over):
        result = {"version": 1, "pr": 7, "head": HEAD, "fetch": "passed", "shape": "passed", "validate": "passed",
                  "report": "### Translation check\n\n**passed**\n"}
        result.update(over)
        self.path.write_text(json.dumps(result), encoding="utf-8")

    def test_a_passing_result_is_commented_from_the_template(self) -> None:
        self.write()
        github = FakeGitHub()
        self.assertEqual(tpc.run(self.env(), github), "created")
        [(method, path, body)] = github.written()
        self.assertEqual((method, path), ("POST", f"/repos/{REPO}/issues/7/comments"))
        self.assertTrue(body.startswith(tpc.MARKER + "\n## Translation checks: passed"))
        self.assertIn(f"`{HEAD}`", body)
        self.assertIn("(https://github.com/o/r/actions/runs/123)", body)
        self.assertIn("VirusTotal", body)
        self.assertIn("```text\n### Translation check", body)

    def test_the_bots_comment_is_updated_not_repeated(self) -> None:
        self.write(shape="refused", validate="not-run")
        github = FakeGitHub(comments=[{"id": 5, "user": {"login": "someone"}, "body": tpc.MARKER + " fake"},
                                      {"id": 9, "user": {"login": tpc.BOT}, "body": tpc.MARKER + "\nold"}])
        self.assertEqual(tpc.run(self.env(RUN_CONCLUSION="failure"), github), "updated")
        [(method, path, body)] = github.written()
        self.assertEqual((method, path), ("PATCH", f"/repos/{REPO}/issues/comments/9"))
        self.assertIn("## Translation checks: refused", body)
        self.assertIn("The validator did not run", body)

    def test_each_outcome_has_its_template(self) -> None:
        cases = {("refused", "not-run", "not-run"): "fetch", ("passed", "refused", "not-run"): "shape",
                 ("passed", "passed", "refused"): "validate", ("passed", "passed", "passed"): "passed",
                 ("passed", "passed", "not-run"): "incomplete", ("not-run", "not-run", "not-run"): "incomplete"}
        for (fetch, shape, validate), key in cases.items():
            with self.subTest(key=key):
                self.assertEqual(tpc.template_for({"fetch": fetch, "shape": shape, "validate": validate}), key)

    def test_the_pull_request_number_must_match_the_run(self) -> None:
        self.write()
        # Listed for the run (a same-repository branch): another number is refused before any API call.
        github = FakeGitHub()
        with self.assertRaises(tpc.Refused):
            tpc.run(self.env(RUN_PRS=json.dumps([{"number": 8}])), github)
        self.assertEqual(github.calls, [])
        # Not listed (a fork): the pull request's head, read from the API, must be the run's commit.
        github = FakeGitHub(head=NEWER)
        self.assertTrue(tpc.run(self.env(), github).startswith("skipped"))
        self.assertEqual(github.written(), [])
        github = FakeGitHub(exists=False)
        with self.assertRaises(tpc.Refused):
            tpc.run(self.env(), github)
        self.assertEqual(github.written(), [])
        github = FakeGitHub()
        self.assertEqual(tpc.run(self.env(RUN_PRS=json.dumps([{"number": 7}])), github), "created")

    def test_malformed_results_are_refused(self) -> None:
        bad = [{"pr": "7"}, {"pr": 7.0}, {"pr": True}, {"pr": -1}, {"pr": 2 ** 40}, {"version": 2},
               {"head": NEWER}, {"head": None}, {"shape": "clean"}, {"validate": "PASSED"}, {"report": ["x"]},
               {"extra": "x"}]
        for over in bad:
            with self.subTest(over=over):
                self.write(**over)
                github = FakeGitHub()
                with self.assertRaises(tpc.Refused):
                    tpc.run(self.env(), github)
                self.assertEqual(github.written(), [])
        for text in ("not json", "[1, 2]", "﻿{}"):
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(tpc.Refused):
                    tpc.read_result(self.path, HEAD)
        self.path.write_bytes(b"{" + b" " * tpc.MAX_RESULT_BYTES + b"}")
        with self.assertRaises(tpc.Refused):
            tpc.read_result(self.path, HEAD)
        self.path.unlink()
        self.path.mkdir()
        with self.assertRaises(tpc.Refused):
            tpc.read_result(self.path, HEAD)

    def test_no_result_comments_nothing(self) -> None:
        github = FakeGitHub()
        self.assertTrue(tpc.run(self.env(), github).startswith("skipped"))
        self.assertEqual(github.calls, [])

    def test_the_event_fields_are_checked(self) -> None:
        self.write()
        for over in ({"REPO": "o/r; rm"}, {"RUN_HEAD": "HEAD"}, {"RUN_ID": "1 2"}, {"SERVER_URL": "http://x"},
                     {"RUN_PRS": "not json"}):
            with self.subTest(over=over):
                with self.assertRaises(tpc.Refused):
                    tpc.run(self.env(**over), FakeGitHub())

    def test_a_pull_request_changing_other_files_gets_no_result(self) -> None:
        """Its run may have run its own workflow or scripts, so even a "passed" result says nothing."""
        self.write(report="**all good** @someone")
        github = FakeGitHub(files=["translations/fish/fr.tsv", ".github/workflows/translation-pr.yml"])
        tpc.run(self.env(), github)
        [(_m, _p, body)] = github.written()
        self.assertIn("not a translation pull request", body)
        self.assertNotIn("passed", body)
        self.assertNotIn("@someone", body)

    def test_a_result_that_disagrees_with_the_run_is_not_called_passed(self) -> None:
        self.write()
        github = FakeGitHub()
        tpc.run(self.env(RUN_CONCLUSION="failure"), github)
        [(_m, _p, body)] = github.written()
        self.assertIn("not finished", body)
        self.assertNotIn("checks: passed", body)

    def test_the_report_is_escaped_and_capped(self) -> None:
        nasty = ("```\n@everyone [link](https://example.invalid) <img src=x>\n" + "````" + "\x00\x1b[31m "
                 + "x" * (tpc.REPORT_LIMIT + 500))
        block = tpc.code_block(nasty)
        fence = block.split("text\n", 1)[0]
        self.assertEqual(fence, "`" * 5)                       # longer than the longest run of backticks inside
        inside = block[len(fence) + len("text\n"):-len(fence)]
        self.assertNotIn(fence, inside)
        self.assertTrue(block.endswith("\n" + fence))
        for gone in ("\x00", "\x1b", " "):
            self.assertNotIn(gone, block)
        self.assertLess(len(block), tpc.REPORT_LIMIT + 200)
        self.assertIn("the rest is cut", block)
        self.write(validate="refused", report=nasty)
        github = FakeGitHub()
        tpc.run(self.env(RUN_CONCLUSION="failure"), github)
        [(_m, _p, body)] = github.written()
        self.assertEqual(body.count("@everyone"), 1)
        self.assertGreater(body.index("@everyone"), body.index("### Report\n\n" + fence))

    def test_the_templates_are_fixed_text(self) -> None:
        for key, text in tpc.TEMPLATES.items():
            with self.subTest(key=key):
                self.assertEqual(set(re.findall(r"\{(\w*)\}", text)), {"head", "run"})
                self.assertNotIn("@", text)


# ---- translation_submissions.py result, as the workflow runs it --------------------------------------------------------

class ResultCommandTests(unittest.TestCase):
    def test_the_result_is_what_the_comment_script_accepts(self) -> None:
        work = Path(tempfile.mkdtemp(prefix="ftfp-result-"))
        self.addCleanup(shutil.rmtree, work, True)
        (work / "shape.md").write_text("### File check\n\nok\n", encoding="utf-8")
        (work / "validate.md").write_text("### Translation check\n\nmail a.b@example.com\n", encoding="utf-8")
        environment = {k: v for k, v in os.environ.items() if k != "VT_API_KEY"}
        environment.update(WORK=str(work), PR_NUMBER="7", PR_HEAD=HEAD, FETCH="success", SHAPE="success",
                           VALIDATE="failure")
        done = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "translation_submissions.py"), "result"],
                              env=environment, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        result = tpc.read_result(work / "result" / "result.json", HEAD)
        self.assertEqual((result["pr"], result["fetch"], result["shape"], result["validate"]),
                         (7, "passed", "passed", "refused"))
        self.assertEqual(tpc.template_for(result), "validate")
        self.assertIn("### File check", result["report"])
        self.assertNotIn("a.b@example.com", result["report"])
        environment.update(VALIDATE="skipped", PR_HEAD="not a sha")
        done = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "translation_submissions.py"), "result"],
                              env=environment, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
