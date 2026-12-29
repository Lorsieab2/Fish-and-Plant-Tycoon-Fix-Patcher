"""Big Window (1024x768): "Big Window.dll" in both games (native/ftfp_fish_big_window, native/ftfp_plant_big_window;
the sizing is native/common/big_window.h).  The owner (2026-12-05): "I want that for all games", "Always big".

* The rows: on by default (and in Owner's Defaults: tests/test_patch_presets.py), loader tails pinned by size and
  SHA-256, no executable pin names them; Fish Tycoon's needs Maximizable window.
* The DLLs: two exports, KERNEL32 and USER32 only, no debug output.
* The vanilla executables (when present): every thunk and call the DLLs check holds those bytes, and Plant Tycoon's
  SDL2.dll holds the event watch bytes the mouse conversion is pinned to.
* The harness (MSVC; native/common/big_window_harness.c, hidden windows only): the size and place rules; the Fish
  hook makes a windowed 800x600 window 1024x768 and leaves full screen alone; with Plant Tycoon's own SDL2.dll the
  window setup's hook makes the window 1024x768 and sets the "linear" hint, and the mouse conversion gives exactly
  what SDL's own event watch gives, at every window pixel along the middle row and column, for six window sizes,
  and back again for every game pixel.

The emulator run of both DLLs with every other companion is tests/test_every_patch.py (PROJECTS, SOURCE_SITES,
CHAINS, EVIDENCE).
"""
from __future__ import annotations

import os
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fish_patcher  # noqa: E402
from ldw_paths import VANILLA_GAMES  # noqa: E402

try:
    import pefile
except ImportError:
    pefile = None

SETTING = "big_window"
DLL_NAME = "Big Window.dll"
NATIVE = ROOT / "native"
COMMON = NATIVE / "common"
VS_TOOLS = Path(os.environ.get("FTFP_MSVC_ROOT") or r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC") / "14.52.37025"
CL = VS_TOOLS / "bin" / "Hostx64" / "x86" / "cl.exe"
SDK = Path(r"C:\Program Files (x86)\Windows Kits\10")
SDK_VERSION = "10.0.26100.0"
EXES = {"fish": VANILLA_GAMES / "Fish Tycoon" / "Fish Tycoon.exe",
        "plant": VANILLA_GAMES / "Plant Tycoon" / "Plant Tycoon.exe"}
PLANT_SDL = VANILLA_GAMES / "Plant Tycoon" / "SDL2.dll"


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


def setting(game: str) -> dict:
    return next(s for s in manifest(game)["settings"] if s["id"] == SETTING)


def dll(game: str) -> Path:
    return ROOT / "assets" / f"{game}_tycoon_big_window" / DLL_NAME


def source(game: str) -> str:
    return (NATIVE / f"ftfp_{game}_big_window" / f"ftfp_{game}_big_window.c").read_text(encoding="utf-8")


class TheRows(unittest.TestCase):
    def test_on_by_default_and_a_pinned_loader_tail(self) -> None:
        for game in ("fish", "plant"):
            s = setting(game)
            self.assertEqual(s["name"], "Big Window (1024x768)")
            self.assertIs(s["default"], True)
            self.assertNotIn("separate_output", s)
            data = dll(game).read_bytes()
            folder = "Fish Tycoon Fix Patcher DLLs" if game == "fish" else "Plant Tycoon Fix Patcher DLLs"
            self.assertEqual(s["companion"], {
                "source": f"assets/{game}_tycoon_big_window", "loader_tail": DLL_NAME,
                "files": [{"path": DLL_NAME, "destination": f"{folder}/{DLL_NAME}", "size": len(data),
                           "sha256": hashlib.sha256(data).hexdigest().upper()}]})
            self.assertFalse(any(SETTING in key.split(",") for key in manifest(game)["patched_sha256_by_settings"]))
            self.assertEqual(fish_patcher.pin_settings(manifest(game), {SETTING, "fix_vanilla_bugs"}),
                             {"fix_vanilla_bugs"})
        self.assertEqual(setting("fish")["requires_settings"], ["maximizable_window"])
        self.assertNotIn("requires_settings", setting("plant"))

    def test_owners_defaults_tick_it(self) -> None:
        import tycoon_fix_patcher_gui as gui
        self.assertNotIn(SETTING, gui.OWNERS_DEFAULTS_OFF)


@unittest.skipIf(pefile is None, "pefile is not installed")
class TheDlls(unittest.TestCase):
    def test_exports_and_imports(self) -> None:
        for game in ("fish", "plant"):
            pe = pefile.PE(str(dll(game)))
            exports = sorted(e.name.decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols)
            self.assertEqual(exports, ["FtfpBigWindowInstalled", "FtfpStartup"], game)
            libs = sorted(d.dll.decode().upper() for d in pe.DIRECTORY_ENTRY_IMPORT)
            self.assertEqual(libs, ["KERNEL32.DLL", "USER32.DLL"], game)
            names = {i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
            self.assertFalse(names & {"OutputDebugStringA", "OutputDebugStringW", "MessageBoxA", "MessageBoxW"})
            pe.close()

    def test_plant_sharp_picture_says_where_it_draws(self) -> None:
        pe = pefile.PE(str(ROOT / "assets" / "plant_tycoon_sharp_picture" / "Sharp Picture.dll"))
        self.assertIn(b"FtfpSharpPictureRect", [e.name for e in pe.DIRECTORY_ENTRY_EXPORT.symbols])
        pe.close()
        self.assertIn('GetProcAddress(sharp, "FtfpSharpPictureRect")', source("plant"))


@unittest.skipUnless(pefile is not None and EXES["fish"].is_file() and EXES["plant"].is_file(),
                     "needs pefile and the vanilla games")
class TheVanillaGames(unittest.TestCase):
    def test_plant_thunks_and_calls(self) -> None:
        data = EXES["plant"].read_bytes()
        pe = pefile.PE(data=data)
        imports = {i.name.decode(): i.address for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll == b"SDL2.dll"
                   for i in d.imports}
        text = source("plant")
        rows = re.findall(r"\{(\w+_SLOT), (0x[0-9A-F]+)u, \{([^}]*)\}, \"(\w+)\"\}", text)
        self.assertEqual([r[3] for r in rows], ["SDL_SetWindowMinimumSize", "SDL_GetMouseState",
                                                "SDL_WarpMouseInWindow"])
        for slot_name, thunk, calls, name in rows:
            slot = int(re.search(rf"#define {slot_name} (0x[0-9A-F]+)u", text).group(1), 16)
            self.assertEqual(imports[name], slot, name)
            off = pe.get_offset_from_rva(int(thunk, 16) - 0x400000)
            self.assertEqual(data[off:off + 6], b"\xFF\x25" + struct.pack("<I", slot), name)
            for call in (int(c.strip().rstrip("u"), 16) for c in calls.split(",")):
                if call == 0:
                    continue
                off = pe.get_offset_from_rva(call - 0x400000)
                self.assertEqual(data[off], 0xE8)
                self.assertEqual(call + 5 + struct.unpack("<i", data[off + 1:off + 5])[0], int(thunk, 16), name)
        pe.close()

    def test_plant_sdl_event_watch(self) -> None:
        sdl = PLANT_SDL.read_bytes()
        pe = pefile.PE(data=sdl)
        text = source("plant")
        for array, rva in (("WATCH", "WATCH_RVA"), ("WATCH_Y", "WATCH_Y_RVA")):
            body = re.search(rf"static const unsigned char {array}\[\] = \{{(.*?)\}};", text, re.S).group(1)
            want = bytes(int(b, 16) for b in re.findall(r"0x([0-9A-F]{2})", body))
            at = int(re.search(rf"#define {rva} (0x[0-9A-F]+)u", text).group(1), 16)
            off = pe.get_offset_from_rva(at)
            self.assertEqual(sdl[off:off + len(want)], want, array)
        pe.close()

    def test_fish_set_video_mode(self) -> None:
        data = EXES["fish"].read_bytes()
        pe = pefile.PE(data=data)
        imports = {i.name.decode(): i.address for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll == b"SDL.dll"
                   for i in d.imports}
        self.assertEqual(imports["SDL_SetVideoMode"], 0x440190)
        off = pe.get_offset_from_rva(0x42A606 - 0x400000)
        self.assertEqual(data[off:off + 6], bytes.fromhex("FF2590014400"))
        pe.close()


def build_harness(work: Path, game: str) -> Path:
    exe = work / f"big_window_harness_{game}.exe"
    um, ucrt = SDK / "Lib" / SDK_VERSION / "um" / "x86", SDK / "Lib" / SDK_VERSION / "ucrt" / "x86"
    args = [str(CL), "/nologo", "/O2", "/MT", "/W3", "/D_CRT_SECURE_NO_WARNINGS", f"/Fo{work}\\", f"/Fe{exe}",
            *(["/DPLANT"] if game == "plant" else []), f"/I{COMMON}", f"/I{VS_TOOLS / 'include'}",
            f"/I{SDK / 'Include' / SDK_VERSION / 'um'}", f"/I{SDK / 'Include' / SDK_VERSION / 'shared'}",
            f"/I{SDK / 'Include' / SDK_VERSION / 'ucrt'}", str(COMMON / "big_window_harness.c"),
            "/link", f"/LIBPATH:{VS_TOOLS / 'lib' / 'x86'}", f"/LIBPATH:{um}", f"/LIBPATH:{ucrt}",
            "kernel32.lib", "user32.lib"]
    result = subprocess.run(args, capture_output=True, text=True, cwd=work)
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return exe


@unittest.skipUnless(CL.is_file(), "needs MSVC")
class TheHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.fish = build_harness(cls.work, "fish")
        cls.plant = build_harness(cls.work, "plant")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def run_exe(self, exe: Path, *args) -> str:
        result = subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True, timeout=600)
        if result.returncode == 3:
            raise unittest.SkipTest("no window here: " + result.stdout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_the_size(self) -> None:
        for room, want in (((3000, 2000), (1024, 768)), ((1024, 768), (1024, 768)), ((1350, 700), (932, 699)),
                           ((900, 1000), (900, 675)), ((1000, 650), (864, 648)), ((850, 600), (800, 600)),
                           ((799, 600), None), ((1200, 599), None)):
            out = self.run_exe(self.fish, "size", *room, 800, 600).split()
            got = (int(out[2]), int(out[3])) if out[1] == "1" else None
            self.assertEqual(got, want, room)
            if got:
                self.assertEqual(got[0] * 3, got[1] * 4)

    def test_the_place(self) -> None:
        # the same middle; moved inside the work area when it would stick out
        self.assertEqual(self.run_exe(self.fish, "place", 0, 0, 1920, 1040, 960, 520, 1040, 806).split(),
                         ["place", "440", "117"])
        self.assertEqual(self.run_exe(self.fish, "place", 0, 0, 1920, 1040, 100, 100, 1040, 806).split(),
                         ["place", "0", "0"])
        self.assertEqual(self.run_exe(self.fish, "place", 0, 0, 1920, 1040, 1900, 1000, 1040, 806).split(),
                         ["place", "880", "234"])
        self.assertEqual(self.run_exe(self.fish, "place", -1920, 0, 0, 1040, -960, 520, 1040, 806).split(),
                         ["place", "-1480", "117"])

    def test_fish_windowed_is_big_and_full_screen_is_left_alone(self) -> None:
        lines = self.run_exe(self.fish, "fish").splitlines()
        w, h = (int(v) for v in lines[0].split()[2:])
        self.assertEqual(lines[0].split()[:2], ["fish", "windowed"])
        self.assertTrue((w, h) == (1024, 768) or (w * 3 == h * 4 and w >= 800), (w, h))
        self.assertEqual(lines[1], "fish fullscreen 800 600")

    @unittest.skipUnless(PLANT_SDL.is_file(), "needs the vanilla Plant Tycoon")
    def test_plant_window_and_mouse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdl = Path(tmp) / "SDL2.dll"
            shutil.copyfile(PLANT_SDL, sdl)
            out = self.run_exe(self.plant, "plant", sdl)
        self.assertNotIn("FAIL", out)
        first = out.splitlines()[0].split()
        w, h = int(first[2]), int(first[3])
        self.assertTrue((w, h) == (1024, 768) or (w * 3 == h * 4 and w >= 800), out)
        self.assertEqual(first[4], "linear")
        self.assertEqual(len(re.findall(r"^plant \d+x\d+ ok \d+$", out, re.M)), 6, out)


if __name__ == "__main__":
    unittest.main()
