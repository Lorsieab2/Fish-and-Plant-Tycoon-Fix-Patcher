"""The executable's stem: the save folder name, cut at the FIRST dot of the file name as both games cut it
(strchr; Fish Tycoon 0x402C21, Plant Tycoon 0x402D01).

Every companion that builds a path under Documents\\LDW\\<stem> uses native/common/exe_stem.h, never a last-dot cut,
and the header agrees with the patcher's own src/save_folder.py exe_stem, checked by compiling it.
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import save_folder as sf  # noqa: E402

try:
    import store_emulator as E
except ImportError:          # Unicorn is not installed
    E = None

NATIVE = ROOT / "native"
HEADER = NATIVE / "common" / "exe_stem.h"

CASES = [
    r"C:\Games\Fish Tycoon\Fish Tycoon.exe",
    r"C:\Games\Fish Tycoon - Modded\Fish Tycoon - Modded.exe",
    r"C:\Games\Fish Tycoon\Fish Tycoon v1.2.exe",
    r"C:\My.Games\v1.6\Plant Tycoon.copy.exe",          # dots in the folders never count
    r"C:\Games\a.b.c.exe",
    r"C:\Games\NoDot",
    r"C:/Games/Mixed.slashes/Fish Tycoon 2.exe",
    "Fish Tycoon.exe",
    r"C:\Games\.hidden.exe",
]


class SourceTests(unittest.TestCase):
    def test_no_companion_cuts_at_the_last_dot(self) -> None:
        for path in NATIVE.rglob("*.[ch]"):
            text = path.read_text(encoding="utf-8", errors="replace")
            self.assertNotIn("wcsrchr(name, L'.')", text, path)
            self.assertNotIn("strrchr(name, '.')", text, path)

    def test_every_ldw_path_builder_uses_the_shared_cut(self) -> None:
        builders = []
        for path in NATIVE.rglob("*.[ch]"):
            if "vvfp_save_folder" in path.parts:          # patcher-neutral, its own first-dot cut
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if re.search(r'L"\\\\LDW', text) and "GetModuleFileNameW(NULL" in text:
                builders.append(path)
                self.assertIn("ftfp_exe_stem_w(exe)", text, path)
        self.assertGreaterEqual(len(builders), 12)

    def test_the_patcher_cuts_at_the_first_dot(self) -> None:
        self.assertEqual(sf.exe_stem(r"C:\Games\Fish Tycoon\Fish Tycoon v1.2.exe"), "Fish Tycoon v1")
        self.assertEqual(sf.exe_stem(r"C:\My.Games\v1.6\Plant Tycoon.copy.exe"), "Plant Tycoon")


HARNESS = r"""
#include <stdio.h>
#include <string.h>
#include "exe_stem.h"
int wmain(int argc, wchar_t **argv) {
    int i;
    for (i = 1; i < argc; ++i) {
        wchar_t buffer[MAX_PATH];
        wcscpy_s(buffer, MAX_PATH, argv[i]);
        wprintf(L"[%ls]\n", ftfp_exe_stem_w(buffer));
    }
    return 0;
}
"""


@unittest.skipUnless(E is not None and E.toolchain_ready(), "needs MSVC")
class CompiledTests(unittest.TestCase):
    def test_the_header_agrees_with_the_patcher(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "stem.c").write_text(HARNESS, encoding="utf-8")
            exe = work / "stem.exe"
            sdk = E.SDK / "Include" / E.SDK_VERSION
            lib = E.SDK / "Lib" / E.SDK_VERSION
            result = subprocess.run(
                [str(E.MSVC / "bin" / "Hostx64" / "x86" / "cl.exe"), "/nologo", "/W4", "/WX", "/MT", f"/Fe{exe}",
                 f"/Fo{work}\\", f"/I{HEADER.parent}", f"/I{E.MSVC / 'include'}", f"/I{sdk / 'um'}",
                 f"/I{sdk / 'shared'}", f"/I{sdk / 'ucrt'}", str(work / "stem.c"), "/link",
                 f"/LIBPATH:{E.MSVC / 'lib' / 'x86'}", f"/LIBPATH:{lib / 'um' / 'x86'}",
                 f"/LIBPATH:{lib / 'ucrt' / 'x86'}"],
                capture_output=True, text=True, cwd=work)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            out = subprocess.run([str(exe), *CASES], capture_output=True, text=True, check=True).stdout
        got = re.findall(r"\[(.*)\]", out)
        self.assertEqual(got, [sf.exe_stem(case.replace("/", "\\")) for case in CASES])
        self.assertIn("Fish Tycoon v1", got)


if __name__ == "__main__":
    unittest.main()
