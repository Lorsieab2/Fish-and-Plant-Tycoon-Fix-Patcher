"""When the HD art may load one more picture (native/common/hd/hd_room.h, compiled alone)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_sharp_picture import CL, SDK, SDK_VERSION, VS_TOOLS  # noqa: E402

HD = ROOT / "native" / "common" / "hd"
MAIN = r"""
#include <stdio.h>
#include "hd_room.h"
int main(void) {
    unsigned long long f, t, w, h;
    while (scanf("%llu %llu %llu %llu", &f, &t, &w, &h) == 4)
        printf("%d %u\n", hd_has_room(f << 20, t << 20, w << 20, h << 20), hd_reserve_mb(t << 20));
    return 0;
}
"""
# free, total, waiting, this picture (MB): may it start, and the MB kept free
CASES = (
    ((600, 2048, 0, 40), 1, 512), ((591, 2048, 0, 40), 0, 512),          # 2 GB: 512 MB stay free
    ((1200, 4096, 0, 64), 1, 1024), ((1100, 4096, 0, 64), 0, 1024),      # 4 GB: 1 GB
    ((2000, 4096, 400, 64), 1, 1024), ((2000, 4096, 500, 64), 0, 1024),  # the waiting pictures count, twice
    ((0, 0, 0, 1), 0, 512),                                              # Windows did not say: nothing starts
)


class Room(unittest.TestCase):
    @unittest.skipUnless(CL.is_file() and SDK.is_dir(), "needs MSVC and the Windows SDK")
    def test_cases(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            (work / "room.c").write_text(MAIN, encoding="ascii")
            inc, lib = SDK / "Include" / SDK_VERSION, SDK / "Lib" / SDK_VERSION
            made = subprocess.run(
                [str(CL), "/nologo", "/O2", "/MT", "/W4", "/WX", "/D_CRT_SECURE_NO_WARNINGS", f"/Fo{work}\\",
                 f"/Fe{work / 'room.exe'}", f"/I{HD}", f"/I{VS_TOOLS / 'include'}", f"/I{inc / 'ucrt'}",
                 str(work / "room.c"), "/link", f"/LIBPATH:{VS_TOOLS / 'lib' / 'x86'}",
                 f"/LIBPATH:{lib / 'um' / 'x86'}", f"/LIBPATH:{lib / 'ucrt' / 'x86'}"],
                capture_output=True, text=True, cwd=work)
            self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            asked = "\n".join(" ".join(map(str, case[0])) for case in CASES)
            said = subprocess.run([str(work / "room.exe")], input=asked, capture_output=True, text=True).stdout
        self.assertEqual([tuple(map(int, line.split())) for line in said.splitlines()],
                         [(ok, reserve) for _case, ok, reserve in CASES])

    def test_the_loader_asks_with_every_waiting_picture(self) -> None:
        text = (HD / "hd_art.h").read_text(encoding="utf-8")
        self.assertIn("if (!hd_has_room(room, hd_address_total, hd_jobs_held, held))", text)


if __name__ == "__main__":
    unittest.main()
