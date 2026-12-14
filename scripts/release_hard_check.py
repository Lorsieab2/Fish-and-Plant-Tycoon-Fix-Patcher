"""The release hard check: build, check and publish a release of the patcher, stopping at the first failure.

    python -I scripts/release_hard_check.py --head <tested commit> [--dry-run] [--update] [--main origin/main]
                                            [--repo OWNER/NAME] [--work FOLDER]

1. The tip of main contains the tested release head, and their trees are equal (nothing landed untested). Then,
   still before building, from that commit: CHANGELOG.md's "## Unreleased" section must be empty and the version's
   section there (a forgotten version raise stops here), and the version's tag must not exist yet, or, with
   --update, must exist (git ls-remote, so the dry run checks it too).
2. The release is built from a clean, detached worktree of that main commit (scripts/build_release.py).
3. Every ZIP is unzipped into an EMPTY folder. The patcher's: `python -I` imports every module in its src folder,
   failing on any that cannot be imported or is loaded from outside the unzipped folder. Each HD art ZIP: its files
   are exactly its .manifest.json's entries and its listing.json's shipped files.
4. The size gate: every asset under build_release.ASSET_LIMIT (GitHub refuses 2 GiB or more).
5. The release notes: the CHANGELOG section of the version, then every asset's real SHA-256, size and the commit.
6. `gh release create <version> --target <main commit>`; with --update, `gh release upload --clobber` and the notes
   edited, the assets the release did not have yet listed under "Added after first upload".
7. Every asset downloaded again (into an empty folder) and its SHA-256 compared with the built one.
8. The release is GitHub's latest.

--dry-run does 1-4 and prints the notes; it never runs gh. Every path is the repository's or --work's: nothing here
names a folder on any PC. --work defaults to outputs/hard-check (git-ignored), and must not hold an earlier run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ADDED_HEADING = "## Added after first upload"


class HardCheckFailed(RuntimeError):
    """One step failed; the check stops there."""


def run(args: list[str], cwd: Path | None = None, capture: bool = True) -> str:
    """A command's stdout; a non-zero exit is a failure."""
    done = subprocess.run(args, cwd=cwd, capture_output=capture, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        detail = (done.stderr or done.stdout or "").strip() if capture else ""
        raise HardCheckFailed(f"{' '.join(args)} exited {done.returncode}: {detail}")
    return (done.stdout or "").strip() if capture else ""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest().upper()


def empty_folder(path: Path) -> Path:
    """A new, empty folder: an existing one that holds anything is refused, never cleared."""
    if path.exists() and any(path.iterdir()):
        raise HardCheckFailed(f"{path} is not empty (an earlier run?): give another --work")
    path.mkdir(parents=True, exist_ok=True)
    return path


# ---- 1. main holds the tested head ---------------------------------------------------------------------------------

def check_main(repo: Path, head: str, main: str) -> str:
    """The main commit to build: it must contain `head`, and its tree must equal head's."""
    main_sha = run(["git", "rev-parse", "--verify", f"{main}^{{commit}}"], repo)
    head_sha = run(["git", "rev-parse", "--verify", f"{head}^{{commit}}"], repo)
    if subprocess.run(["git", "merge-base", "--is-ancestor", head_sha, main_sha], cwd=repo).returncode != 0:
        raise HardCheckFailed(f"{main} ({main_sha[:10]}) does not contain the tested head {head_sha[:10]}")
    trees = [run(["git", "rev-parse", f"{sha}^{{tree}}"], repo) for sha in (head_sha, main_sha)]
    if trees[0] != trees[1]:
        raise HardCheckFailed(f"{main} ({main_sha[:10]}) has changes the tested head {head_sha[:10]} does not: "
                              f"test main's tip, then check again")
    return main_sha


# ---- 2. a clean build ---------------------------------------------------------------------------------------------

def build(repo: Path, main_sha: str, work: Path) -> tuple[Path, list[dict]]:
    """Build from a clean detached worktree of main; returns (the worktree, each asset's manifest)."""
    tree = work / "build"
    if tree.exists():
        raise HardCheckFailed(f"{tree} exists (an earlier run?): give another --work")
    run(["git", "worktree", "add", "--detach", str(tree), main_sha], repo)
    if run(["git", "status", "--porcelain"], tree):
        raise HardCheckFailed("the build worktree is not clean")
    run([sys.executable, "-I", "scripts/build_release.py"], tree, capture=False)
    release = load_build_release(tree)
    manifests = []
    for name, _files in release.release_plan(make=False):
        manifest = tree / "outputs" / f"{Path(name).stem}.manifest.json"
        if not manifest.is_file():
            raise HardCheckFailed(f"the build made no {manifest.name}")
        manifests.append(json.loads(manifest.read_text(encoding="utf-8")))
    return tree, manifests


def load_build_release(tree: Path):
    """The build_release module of the built tree (its version, its plan, its limit)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("built_build_release", tree / "scripts" / "build_release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- 3. every ZIP as a player gets it --------------------------------------------------------------------------------

SMOKE = r'''
import importlib, json, os, sys, sysconfig
from pathlib import Path
root = Path(sys.argv[1]).resolve()
src = root / "src"
sys.path[:0] = [str(src)]
problems = []
for name in sorted(p.stem for p in src.glob("*.py")):
    try:
        importlib.import_module(name)
    except BaseException as exc:
        problems.append(f"{name}: cannot be imported: {type(exc).__name__}: {exc}")
allowed = [root] + [Path(p).resolve() for p in {sys.base_prefix, sys.prefix, sys.exec_prefix,
                                                 sysconfig.get_paths()["purelib"], sysconfig.get_paths()["platlib"]}]
for name, module in sorted(sys.modules.items()):
    where = getattr(module, "__file__", None)
    if where:
        path = Path(where).resolve()
        if not any(path.is_relative_to(a) for a in allowed):
            problems.append(f"{name}: loaded from outside the unzipped release: {path}")
print(json.dumps(problems))
'''


def unzip(zip_path: Path, into: Path) -> Path:
    folder = empty_folder(into)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(folder)
    return folder


def smoke_patcher(folder: Path) -> list[str]:
    """Every src module of the unzipped patcher imports with `python -I`, each from the unzipped folder."""
    done = subprocess.run([sys.executable, "-I", "-c", SMOKE, str(folder)], cwd=folder, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    lines = done.stdout.strip().splitlines()
    try:
        problems = json.loads(lines[-1]) if lines else None
    except ValueError:
        problems = None
    if done.returncode != 0 or problems is None:
        return [f"the import check stopped: {(done.stderr or done.stdout).strip()[-2000:]}"]
    return problems


def check_art(folder: Path, manifest: dict, shipped_files) -> list[str]:
    """An unzipped HD art ZIP holds exactly its manifest's entries, which are exactly its listing's shipped files."""
    found = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
    problems = []
    if found != sorted(manifest["entries"]):
        problems.append(f"{manifest['file']}: the files differ from its manifest "
                        f"(extra {sorted(set(found) - set(manifest['entries']))[:5]}, "
                        f"missing {sorted(set(manifest['entries']) - set(found))[:5]})")
    listings = sorted({p.parent for p in folder.rglob("listing.json")})
    if len(listings) != 1:
        return problems + [f"{manifest['file']}: {len(listings)} listing.json files, not 1"]
    expected = sorted(p.relative_to(folder).as_posix() for p in shipped_files(listings[0]))
    if found != expected:
        problems.append(f"{manifest['file']}: the files differ from its listing's shipped files")
    return problems


# ---- 4. the size gate ----------------------------------------------------------------------------------------------

def check_sizes(outputs: Path, manifests: list[dict], limit: int) -> None:
    for m in manifests:
        size = (outputs / m["file"]).stat().st_size
        if size != m["size"]:
            raise HardCheckFailed(f"{m['file']}: {size:,} bytes on disk, {m['size']:,} in its manifest")
        if size >= limit:
            raise HardCheckFailed(f"{m['file']}: {size:,} bytes; every asset must stay under {limit:,}")


# ---- 5. the notes ---------------------------------------------------------------------------------------------------

def changelog_section(text: str, version: str) -> str:
    """The CHANGELOG's "## <version>" section, without its heading."""
    match = re.search(rf"^## {re.escape(version)}[ \t]*\r?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not match or not match.group(1).strip():
        raise HardCheckFailed(f"CHANGELOG.md has no \"## {version}\" section")
    return match.group(1).strip()


def release_notes(section: str, manifests: list[dict], commit: str, added: list[str] | None = None) -> str:
    """The changelog section, then each asset's size, SHA-256 and the commit; `added` (an update in place): the
    assets the release did not have before, under "Added after first upload"."""
    lines = [section, "", "## Downloads", "",
             "Download the patcher's ZIP. For HD art, also download the HD art ZIP of each game and scale you want and "
             "extract it into the patcher's folder.", "",
             "| File | Size (bytes) | SHA-256 |", "| --- | ---: | --- |"]
    lines += [f"| `{m['file']}` | {m['size']:,} | `{m['sha256']}` |" for m in manifests]
    lines += ["", f"Built from commit `{commit}`."]
    if added:
        lines += ["", ADDED_HEADING, ""] + [f"- `{name}`" for name in added]
    return "\n".join(lines) + "\n"


def release_title(version: str) -> str:
    """A new release's title (the main PC, 2026-12-13): "Fish & Plant Tycoon Fix Patcher v1.0.34"."""
    return f"Fish & Plant Tycoon Fix Patcher {version}"


def read_at(root: Path, commit: str, path: str) -> str:
    """A file of `commit`, as text."""
    return run(["git", "show", f"{commit}:{path}"], root)


def version_at(root: Path, commit: str) -> str:
    """build_release.VERSION at `commit`, read without building."""
    match = re.search(r'^VERSION = "([^"]+)"', read_at(root, commit, "scripts/build_release.py"), re.M)
    if not match:
        raise HardCheckFailed("scripts/build_release.py has no VERSION line")
    return match.group(1)


def check_changelog(text: str, version: str) -> str:
    """The version's CHANGELOG section; HardCheckFailed while "## Unreleased" still holds entries (they would be
    left out of the notes: the version was not raised and the entries not moved)."""
    unreleased = re.search(r"^## Unreleased[ \t]*\r?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if unreleased and unreleased.group(1).strip():
        raise HardCheckFailed(f"CHANGELOG.md has entries under \"## Unreleased\": raise build_release.VERSION past "
                              f"{version} and move them under that version's heading before releasing")
    return changelog_section(text, version)


def tag_exists(version: str, repo: str | None, root: Path) -> bool:
    """Whether the remote has the tag `version` (a release's tag)."""
    remote = f"https://github.com/{repo}.git" if repo else "origin"
    return bool(run(["git", "ls-remote", "--tags", remote, f"refs/tags/{version}"], root))


def check_tag(version: str, update: bool, exists: bool) -> None:
    """A new release needs a new tag; an update in place needs the release's tag."""
    if update and not exists:
        raise HardCheckFailed(f"--update: there is no tag {version}, so no release to update (leave out --update "
                              "to create it)")
    if not update and exists:
        raise HardCheckFailed(f"the tag {version} already exists: raise build_release.VERSION for a new release, or "
                              f"pass --update to upload {version}'s assets again")


# ---- 6-8. GitHub ----------------------------------------------------------------------------------------------------

def publish_commands(version: str, title: str, main_sha: str, notes: Path, assets: list[Path], update: bool,
                     repo: str | None) -> list[list[str]]:
    """The gh commands of step 6."""
    where = ["--repo", repo] if repo else []
    files = [str(a) for a in assets]
    if update:
        return [["gh", "release", "upload", version, *files, "--clobber", *where],
                ["gh", "release", "edit", version, "--notes-file", str(notes), *where]]
    return [["gh", "release", "create", version, *files, "--target", main_sha, "--title", title,
             "--notes-file", str(notes), "--latest", *where]]


def existing_assets(version: str, repo: str | None) -> list[str]:
    where = ["--repo", repo] if repo else []
    data = json.loads(run(["gh", "release", "view", version, "--json", "assets", *where]))
    return [a["name"] for a in data.get("assets", [])]


def check_downloads(version: str, manifests: list[dict], into: Path, repo: str | None) -> None:
    where = ["--repo", repo] if repo else []
    folder = empty_folder(into)
    for m in manifests:
        run(["gh", "release", "download", version, "--pattern", m["file"], "--dir", str(folder), *where])
        got = folder / m["file"]
        if not got.is_file() or sha256(got) != m["sha256"]:
            raise HardCheckFailed(f"{m['file']}: the downloaded copy is not the built one")


def check_latest(version: str, repo: str | None) -> None:
    where = ["--repo", repo] if repo else []
    latest = json.loads(run(["gh", "release", "view", "--json", "tagName", *where]))["tagName"]
    if latest != version:
        raise HardCheckFailed(f"the latest release is {latest}, not {version}")


# ---- the steps ------------------------------------------------------------------------------------------------------

def hard_check(head: str, main: str = "origin/main", work: Path | None = None, dry_run: bool = False,
               update: bool = False, repo: str | None = None, title: str | None = None, fetch: bool = True,
               say=print) -> str:
    """Steps 1-8 (1-4 and the notes with dry_run); returns the notes. Raises HardCheckFailed at the first failure."""
    work = Path(work) if work else ROOT / "outputs" / "hard-check"
    work.mkdir(parents=True, exist_ok=True)
    if fetch and main.startswith("origin/"):
        run(["git", "fetch", "origin", main.split("/", 1)[1]], ROOT)
    main_sha = check_main(ROOT, head, main)
    say(f"1. {main} {main_sha[:10]} contains {head} and has the same tree")
    version = version_at(ROOT, main_sha)
    section = check_changelog(read_at(ROOT, main_sha, "CHANGELOG.md"), version)
    check_tag(version, update, tag_exists(version, repo, ROOT))
    say(f"1. {version}: CHANGELOG's Unreleased is empty and {version} has its section; the tag "
        + (f"{version} exists (update in place)" if update else f"{version} is new"))
    tree, manifests = build(ROOT, main_sha, work)
    release = load_build_release(tree)
    if release.VERSION != version:
        raise HardCheckFailed(f"the build says {release.VERSION}, the commit {version}")
    outputs = tree / "outputs"
    say(f"2. built {len(manifests)} assets from a clean worktree of {main_sha[:10]}")
    sys.path.insert(0, str(tree / "src"))
    try:
        import package_hd_art
    finally:
        sys.path.remove(str(tree / "src"))
    for m in manifests:
        folder = unzip(outputs / m["file"], work / "unzipped" / Path(m["file"]).stem)
        problems = smoke_patcher(folder) if m["file"] == release.NAME else check_art(folder, m,
                                                                                      package_hd_art.shipped_files)
        if problems:
            raise HardCheckFailed(f"{m['file']}:\n  " + "\n  ".join(problems))
    say("3. every ZIP checked as unzipped: the patcher's modules import from it; each art ZIP matches its manifest")
    check_sizes(outputs, manifests, release.ASSET_LIMIT)
    say(f"4. every asset is under {release.ASSET_LIMIT:,} bytes")
    if dry_run:
        notes = release_notes(section, manifests, main_sha)
        say(f"5. (dry run) the title: {title or release_title(release.VERSION)}")
        say("5. (dry run) the notes:\n" + notes)
        return notes
    added = None
    if update:
        before = set(existing_assets(release.VERSION, repo))
        added = [m["file"] for m in manifests if m["file"] not in before]
    notes = release_notes(section, manifests, main_sha, added)
    notes_file = work / "notes.md"
    notes_file.write_text(notes, encoding="utf-8")
    say(f"5. notes written: {notes_file}")
    for command in publish_commands(release.VERSION, title or release_title(release.VERSION),
                                    main_sha, notes_file, [outputs / m["file"] for m in manifests], update, repo):
        run(command, ROOT, capture=False)
    say(f"6. release {release.VERSION} {'updated' if update else 'created'} at {main_sha[:10]}")
    check_downloads(release.VERSION, manifests, work / "downloaded", repo)
    say("7. every asset downloaded again matches the built one")
    check_latest(release.VERSION, repo)
    say(f"8. {release.VERSION} is the latest release")
    return notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--head", required=True, help="the tested release head (a commit or ref)")
    parser.add_argument("--main", default="origin/main", help="the branch to release from (default origin/main)")
    parser.add_argument("--work", type=Path, help="an empty work folder (default outputs/hard-check)")
    parser.add_argument("--dry-run", action="store_true", help="steps 1-4 and print the notes; never runs gh")
    parser.add_argument("--update", action="store_true", help="update the release in place (upload --clobber)")
    parser.add_argument("--repo", help="OWNER/NAME for gh (default: this checkout's)")
    parser.add_argument("--title", help="the release title (default: Fish & Plant Tycoon Fix Patcher <version>)")
    args = parser.parse_args(argv)
    try:
        hard_check(args.head, args.main, args.work, args.dry_run, args.update, args.repo, args.title)
    except HardCheckFailed as exc:
        print(f"HARD CHECK FAILED: {exc}", file=sys.stderr)
        return 1
    print("HARD CHECK PASSED" + (" (dry run: nothing published)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
