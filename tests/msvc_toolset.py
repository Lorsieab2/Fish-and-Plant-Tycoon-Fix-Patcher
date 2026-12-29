"""The MSVC toolset each native project is pinned to: the one its own build script (scripts/build_*.ps1, its
$vsTools) uses. A rebuild test compiles with that toolset, so its bytes can match the committed DLL, and skips only
when that toolset is missing: the same rule as store_emulator.project_msvc, without needing Unicorn."""
from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MSVC_ROOT = Path(os.environ.get("FTFP_MSVC_ROOT")          # another folder that holds the toolsets
                 or r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC")
TOOLSETS = ("14.51.36231", "14.52.37025")


def cl(msvc: Path) -> Path:
    return msvc / "bin" / "Hostx64" / "x86" / "cl.exe"


def project_msvc(project: str) -> Path:
    """The toolset the build script of native/<project> pins (the script that names its folder)."""
    for script in sorted((ROOT / "scripts").glob("build_*.ps1")):
        text = script.read_text(encoding="utf-8", errors="replace")
        if re.search(rf"native\\{re.escape(project)}\b", text) or (
                "time_controls" in project and script.name == "build_ftfp_time_controls.ps1"):
            match = re.search(r"MSVC\\(\d+\.\d+\.\d+)", text)
            if match:
                return MSVC_ROOT / match.group(1)
    return MSVC_ROOT / TOOLSETS[0]


def required(project: str) -> Path:
    """project_msvc(project), or SkipTest when that toolset is not installed on this PC."""
    msvc = project_msvc(project)
    if not cl(msvc).is_file():
        raise unittest.SkipTest(f"{project} is pinned as MSVC {msvc.name} builds it, which is not installed")
    return msvc
