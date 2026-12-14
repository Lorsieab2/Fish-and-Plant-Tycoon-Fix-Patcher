"""The public translations/ folder's checks: what a pull request may change there, the validator, and the record
of scanned files (translations/manifest.json) that the release and Download from GitHub... trust.

The owner's rule: "PLEASE RUN EVERY SINGLE USER-SUBMITTED FILE THROUGH VIRUSTOTAL AND REJECT ANYTHING THAT IS
FLAGGED." A pull request's checks get no secrets (GitHub refuses pull_request_target on public repositories by
default, enforced from 2026-12-02), so the VirusTotal scan happens after the merge, in translation-record.yml, and
a file counts only once that record lists it clean. Ported from the Virtual Villagers patcher (its PR #1034).

Commands (each run by .github/workflows/translation-pr.yml or translation-record.yml):

  fetch-pr   the pull request's changed files under translations/, read as DATA through the GitHub API (blob by
             blob, by SHA; nothing of the pull request is checked out or run) into $WORK/files/<n>.bin, listed in
             $WORK/files.json.  Needs GH_TOKEN, REPO, PR_NUMBER, WORK.
  shape      every fetched file's accepted shape (src/translation_public.py precheck: translations/fish/ or
             translations/plant/, a .tsv or .txt name, UTF-8, at most MAX_BYTES), without VirusTotal.  Writes
             $WORK/shape.md; exit 1 unless every file is accepted.
  validate   every fetched file with the patcher's own validator (scripts/check_translation_pr.py validate, that
             is src/translation_public.py check_file and src/translation_format.py).  Writes $WORK/validate.md;
             exit 1 on a refusal.
  result     (always last) the checks' outcomes as $WORK/result/result.json, the run's
             "translation-check-result" download, which translation-pr-comment.yml reads as data
             (scripts/translation_pr_comment.py) to comment on the pull request.  Needs PR_NUMBER, PR_HEAD,
             FETCH, SHAPE, VALIDATE (the steps' outcomes), WORK.
  record     on the default branch's checkout: every translation file in translations/fish/ and
             translations/plant/ validated and, unless its SHA-256 is already recorded clean, scanned with
             VirusTotal (scripts/virustotal_scan.py; the key only from VT_API_KEY); translations/manifest.json
             rewritten with each clean, valid file's sha256, scan date, verdict, game, language, code and credit.
             A file that is not clean and valid is left out of it and named; exit 1 when any file was left out.
             Nothing is committed or pushed: the workflow compares the result with the committed file.

The repository's own files in the folder (README.md, the .gitkeep files, manifest.json) are not translations: in a
pull request by the owner (or a member or collaborator, as GitHub's API reports it) they are passed over unchecked;
from anyone else they are refused.
"""
from __future__ import annotations

import base64
import datetime as _dt
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(SCRIPTS))
import check_translation_pr as cpr  # noqa: E402
import translation_format as tfmt  # noqa: E402
import translation_public as tp  # noqa: E402
import virustotal_scan as vt  # noqa: E402

MAX_BYTES = tp.MAX_BYTES
FOLDER = tp.FOLDER
MANIFEST = tp.MANIFEST
MAINTAINER_FILES = set(tp.REPOSITORY_FILES)
TRUSTED_AUTHORS = cpr.TRUSTED_AUTHORS
SHA_RE = re.compile(r"[0-9a-f]{40}")
CLEAN = tp.CLEAN
ACCEPTED = ("translations/fish/ or translations/plant/<language code>.tsv files (or the older .txt names), UTF-8, "
            f"at most {MAX_BYTES // (1024 * 1024)} MB")


def mask_emails(text: str) -> str:
    return tfmt.EMAIL_RE.sub("(email address removed)", text)


def _shown(path: str) -> str:
    """A path from the pull request as one plain line of at most 160 characters."""
    return " ".join(str(path).replace("`", "'").split())[:160]


def check_shape(relative: str, data: bytes | None) -> list[str]:
    """Why a submitted file is refused before anything reads it ([] = its shape is accepted)."""
    relative = relative.replace("\\", "/")
    if relative in MAINTAINER_FILES:
        return [f"{relative} is kept by the maintainer and the workflows; a submission cannot change it"]
    if not relative.startswith(FOLDER + "/"):
        return []                                        # outside the folder: not a submission
    try:
        if data is None:
            tp.game_of_path(relative)                    # a removed file: its path only
        else:
            tp.precheck(relative, data)
    except tp.NotATranslation as why:
        return [str(why)]
    return []


# ---- the pull request's files, as data -------------------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).hostname != "api.github.com":
            raise urllib.error.URLError("GitHub answered with a redirect to another host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _api(path: str, token: str) -> bytes:
    if not path.startswith("/repos/"):
        raise ValueError("GitHub API path expected")
    request = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "ftfp-translation-check"})
    with urllib.request.build_opener(_NoRedirect()).open(request, timeout=60) as response:  # noqa: S310
        return response.read(16 * 1024 * 1024)


class HeadMoved(Exception):
    """The pull request got a new commit while its files were being read."""


def pull(repo: str, number: int, token: str, api=_api) -> tuple[str, str]:
    """(head commit, author association) of the pull request, from the API."""
    reply = json.loads(api(f"/repos/{repo}/pulls/{number}", token))
    sha = str(((reply or {}).get("head") or {}).get("sha", "")) if isinstance(reply, dict) else ""
    if not SHA_RE.fullmatch(sha):
        raise HeadMoved("the pull request's head commit could not be read")
    return sha, str(reply.get("author_association") or "")


def fetch_pr(repo: str, number: int, token: str, work: Path, api=_api) -> list[dict]:
    """Every file the pull request adds, changes or removes under translations/, the added and changed ones
    written to work/files/<n>.bin (never under their own names: a name is data too), listed in work/files.json.
    The head commit is read before and after; when it moved in between, HeadMoved (nothing is checked: the new
    commit's own run checks it).  The head the files belong to is written to work/head.txt."""
    before, association = pull(repo, number, token, api)
    trusted = association in TRUSTED_AUTHORS
    files = []
    for page in range(1, 31):                            # GitHub lists at most 3,000 files
        batch = json.loads(api(f"/repos/{repo}/pulls/{number}/files?per_page=100&page={page}", token))
        if not isinstance(batch, list):
            raise HeadMoved("GitHub's file list could not be read")
        files += [item for item in batch if isinstance(item, dict)]
        if len(batch) < 100:
            break
    out = Path(work) / "files"
    out.mkdir(parents=True, exist_ok=True)
    listed = []
    for n, item in enumerate(files):
        name = str(item.get("filename", ""))
        status = str(item.get("status", ""))
        if not name.startswith(FOLDER + "/"):
            # A translation pull request changes translations/ only: merging it must never bring code or workflow
            # changes along (and GitHub runs translation-pr.yml as the pull request has it, so any other change
            # makes its results untrustworthy; translation_pr_comment.py checks this itself).
            listed.append({"path": "(outside translations/)", "status": "refused", "local": "",
                           "error": "this pull request also changes files outside translations/; a translation "
                                    "pull request may change only translation files"})
            continue
        entry = {"path": name, "status": status, "local": ""}
        if status == "renamed":
            # A rename also takes the old path away; the old path is data as well and must be a translation's.
            previous = str(item.get("previous_filename", ""))
            if check_shape(previous, None) or not previous.startswith(FOLDER + "/") or previous in MAINTAINER_FILES:
                listed.append({"path": name, "status": "refused", "local": "",
                               # The old path is not echoed: it is pull-request text that failed the check.
                               "error": f"{_shown(name)}: renamed from a file that is not a translation file"})
                continue
            entry["previous"] = previous
        if name in MAINTAINER_FILES:
            if trusted:
                entry["status"] = "repository"
                entry["note"] = "a repository file changed by the owner (not a translation; not checked)"
            else:
                entry["error"] = check_shape(name, None)[0]
        elif status != "removed" and check_shape(name, None):
            entry["error"] = check_shape(name, None)[0]
        elif status != "removed":
            sha = str(item.get("sha", ""))
            if not SHA_RE.fullmatch(sha):
                entry["error"] = f"{_shown(name)}: the file's contents could not be identified"
            else:
                blob = json.loads(api(f"/repos/{repo}/git/blobs/{sha}", token))
                size = int(blob.get("size", 0) or 0) if isinstance(blob, dict) else -1
                if not 0 <= size <= MAX_BYTES:
                    entry["error"] = (f"{_shown(name)}: the file is larger than {MAX_BYTES // (1024 * 1024)} MB; a "
                                      "translation is much smaller.")
                else:
                    data = base64.b64decode(blob.get("content", "") or "")
                    local = out / f"{n}.bin"
                    local.write_bytes(data)
                    entry["local"] = str(local)
        listed.append(entry)
    if pull(repo, number, token, api)[0] != before:
        raise HeadMoved("the pull request got a new commit while its files were being read; that commit's own "
                        "run checks it")
    (Path(work) / "files.json").write_text(json.dumps(listed, indent=1), encoding="utf-8")
    (Path(work) / "head.txt").write_text(before, encoding="utf-8")
    return listed


def _listed(work: Path) -> list[dict]:
    return json.loads((Path(work) / "files.json").read_text(encoding="utf-8"))


def _data(entry: dict) -> bytes | None:
    return Path(entry["local"]).read_bytes() if entry.get("local") else None


# ---- shape and validate --------------------------------------------------------------------------------------------

def _shape_problems(entry: dict) -> list[str]:
    """Why a fetched entry is refused before anything reads it ([] = accepted)."""
    if entry.get("error"):
        return [str(entry["error"])]
    if entry.get("status") == "repository":
        return []
    data = None if entry.get("status") == "removed" else _data(entry)
    if data is None and entry.get("status") != "removed":
        return [f"{_shown(entry.get('path', ''))}: the file could not be read"]
    return check_shape(str(entry.get("path", "")), data)


def shape(entries: list[dict]) -> tuple[bool, str]:
    """(every file's shape accepted, the report): the pre-check alone, without VirusTotal (a pull request's run
    has no key; the scan happens after the merge, in translation-record.yml)."""
    problems = [problem for entry in entries for problem in _shape_problems(entry)]
    text = ["### File check", ""]
    if problems:
        text += [f"- {mask_emails(p)}" for p in problems]
    elif entries:
        text.append(f"Every changed file is one of the {ACCEPTED}.")
    else:
        text.append("No translation file changed.")
    return not problems, "\n".join(text) + "\n"


def validate(entries: list[dict], head: str = "") -> tuple[bool, str]:
    """The patcher's own validator on every fetched file (check_translation_pr.validate, as before)."""
    files: list[tuple[str, bytes | None, str]] = []
    ok = True
    for entry in entries:
        path = str(entry.get("path", ""))
        if entry.get("error"):
            ok = False
            files.append((path, None, "refused: " + str(entry["error"])))
        elif entry.get("status") == "removed":
            files.append((path, None, "removed (nothing to check; the owner decides)"))
        elif entry.get("status") == "repository":
            files.append((path, None, str(entry.get("note", ""))))
        else:
            data = _data(entry)
            if data is None:
                ok = False
                files.append((path, None, "refused: the file could not be read"))
            else:
                files.append((path, data, ""))
    passed, text = cpr.validate(files, head)
    text = text.replace(cpr.MARKER + "\n", "", 1).replace("## Translation check", "### Translation check", 1)
    return ok and passed, mask_emails(text) + "\n"


# ---- record: the manifest on the default branch --------------------------------------------------------------------

def vt_scanner(key: str | None = None):
    """scanner(path, data) -> virustotal_scan.Verdict, with one paced client; no key: "not scanned"."""
    key = (os.environ.get("VT_API_KEY", "") if key is None else key).strip()
    client = vt.Client(key) if key else None

    def scanner(path: str, data: bytes):
        return vt.scan_all([(path, data)], key, client)[0]
    return scanner


def translation_files(root: Path) -> list[Path]:
    """Every file in translations/fish/ and translations/plant/ but the repository's own."""
    found = []
    for game in tp.GAMES:
        folder = Path(root) / FOLDER / game
        if folder.is_dir():
            found += [p for p in folder.iterdir() if p.is_file() and not p.is_symlink()
                      and f"{FOLDER}/{game}/{p.name}" not in MAINTAINER_FILES]
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def load_manifest(root: Path) -> dict:
    """The recorded files ({path: entry}) of translations/manifest.json; {} when there is none."""
    try:
        return tp.manifest_files((Path(root) / MANIFEST).read_bytes())
    except OSError:
        return {}


def record(root: Path = ROOT, scanner=None, now=None) -> tuple[dict, list[str]]:
    """translations/manifest.json brought up to date: (the manifest, problems).  A file already recorded clean
    with the same SHA-256 keeps its entry (no new scan); every other file is validated, then scanned, and
    recorded only when both pass."""
    root = Path(root)
    path = root / MANIFEST
    old = load_manifest(root)
    stamp = (now or _dt.datetime.now(_dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    files, problems = {}, []
    for file in translation_files(root):
        relative = file.relative_to(root).as_posix()
        data = file.read_bytes()[: MAX_BYTES + 1]
        result = tp.check_file(relative, data)
        if not result.ok:
            problems.append(f"{relative}: refused by the validator: " + "; ".join(result.problems[:5]))
            continue
        if tp.recorded_clean(old, relative, data):
            entry = {k: old[relative][k] for k in ("sha256", "scanned", "verdict", "detail") if k in old[relative]}
        else:
            scanner = scanner or vt_scanner()
            verdict = scanner(relative, data)
            if not verdict.passed:
                engines = f" ({', '.join(verdict.engines)})" if verdict.engines else ""
                problems.append(f"{relative}: {verdict.status}{engines}: {verdict.detail}")
                continue
            entry = {"sha256": tp.sha256(data), "scanned": stamp, "verdict": CLEAN, "detail": verdict.detail}
        entry.update({"game": relative.split("/")[1], "language": result.language, "code": result.code,
                      "credit": result.translator, "test": tp.is_test_translation(file.name, data)})
        files[relative] = entry
    manifest = {
        "about": "Written by .github/workflows/translation-record.yml (scripts/translation_submissions.py record): "
                 "every translation file here that passed the VirusTotal scan and the patcher's validator. The "
                 "release ships, and Download from GitHub... offers, only files whose SHA-256 is listed clean here.",
        "files": files,
    }
    text = json.dumps(manifest, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return manifest, problems


# ---- result: what translation-pr-comment.yml reads -------------------------------------------------------------------

RESULT_NAME = "result.json"
REPORT_LIMIT = 20000          # characters of report kept; translation_pr_comment.py caps it again


def _outcome(step: str) -> str:
    """A step's outcome (success, failure, cancelled, skipped) as the result's word."""
    return {"success": "passed", "failure": "refused"}.get(step, "not-run")


def write_result(work: Path, number: int, head: str, fetch: str, shape_: str, validate_: str) -> Path:
    """$WORK/result/result.json: the pull request's number, the commit the checks read, each check's result and
    the reports (shape.md, validate.md, emails masked, cut at REPORT_LIMIT).  Small, flat and plain data: the
    commenter checks every field and never trusts it further."""
    reports = []
    for name in ("shape.md", "validate.md"):
        path = Path(work) / name
        if path.is_file():
            reports.append(path.read_text(encoding="utf-8", errors="replace"))
    report = mask_emails("\n".join(reports))[:REPORT_LIMIT]
    result = {"version": 1, "pr": number, "head": head, "fetch": _outcome(fetch), "shape": _outcome(shape_),
              "validate": _outcome(validate_), "report": report}
    out = Path(work) / "result"
    out.mkdir(parents=True, exist_ok=True)
    (out / RESULT_NAME).write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    return out / RESULT_NAME


# ---- the command line ----------------------------------------------------------------------------------------------

def _output(name: str, value: str) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")


def _summary(text: str) -> None:
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    command = argv[0] if argv else ""
    work = Path(os.environ.get("WORK", "") or ".")
    if command == "fetch-pr":
        number = os.environ.get("PR_NUMBER", "")
        repo = os.environ.get("REPO", "")
        token = os.environ.get("GH_TOKEN", "")
        if not number.isdigit() or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not token:
            print("PR_NUMBER, REPO and GH_TOKEN must be set", file=sys.stderr)
            return 2
        work.mkdir(parents=True, exist_ok=True)
        try:
            listed = fetch_pr(repo, int(number), token, work)
        except HeadMoved as moved:
            print(f"refused: {moved}")
            return 1
        head = (work / "head.txt").read_text(encoding="utf-8")
        _output("head", head)
        print(f"{len(listed)} file(s) under translations/ at {head}")
        return 0
    if command == "shape":
        ok, text = shape(_listed(work))
        (work / "shape.md").write_text(text, encoding="utf-8")
        print("shape:", "accepted" if ok else "refused")
        return 0 if ok else 1
    if command == "validate":
        head_file = work / "head.txt"
        head = head_file.read_text(encoding="utf-8").strip() if head_file.is_file() else ""
        ok, text = validate(_listed(work), head)
        (work / "validate.md").write_text(text, encoding="utf-8")
        print("validate:", "accepted" if ok else "refused")
        return 0 if ok else 1
    if command == "result":
        number = os.environ.get("PR_NUMBER", "")
        head = os.environ.get("PR_HEAD", "")
        if not number.isdigit() or not SHA_RE.fullmatch(head):
            print("PR_NUMBER and PR_HEAD must be set", file=sys.stderr)
            return 2
        work.mkdir(parents=True, exist_ok=True)
        path = write_result(work, int(number), head, os.environ.get("FETCH", ""), os.environ.get("SHAPE", ""),
                            os.environ.get("VALIDATE", ""))
        written = json.loads(path.read_text(encoding="utf-8"))
        print("result: " + ", ".join(f"{k}={written[k]}" for k in ("pr", "head", "fetch", "shape", "validate")))
        return 0
    if command == "record":
        key = os.environ.get("VT_API_KEY", "").strip()
        if key and os.environ.get("GITHUB_ACTIONS"):
            print(f"::add-mask::{key}")
        manifest, problems = record(ROOT, vt_scanner(key))
        work.mkdir(parents=True, exist_ok=True)
        report = [f"{len(manifest['files'])} translation file(s) recorded clean in {MANIFEST}."]
        if problems:
            report += ["", "Left out of the record (not shipped, not offered by Download from GitHub...):", ""]
            report += [f"- {mask_emails(p).replace(key, '***') if key else mask_emails(p)}" for p in problems]
        text = "\n".join(report) + "\n"
        (work / "record.md").write_text(text, encoding="utf-8")
        _summary("### Translation record\n\n" + text)
        _output("written", "true")
        print(text)
        for problem in problems:
            print("::error::" + (mask_emails(problem).replace(key, "***") if key else mask_emails(problem)))
        return 1 if problems else 0
    print("usage: translation_submissions.py fetch-pr|shape|validate|result|record", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
