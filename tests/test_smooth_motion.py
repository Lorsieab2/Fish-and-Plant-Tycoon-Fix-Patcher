"""Smooth Motion.dll in both games (native/ftfp_fish_smooth_motion, native/ftfp_plant_smooth_motion; the
in-between frame is native/common/smooth_motion.h).

* The DLLs: one export (FtfpStartup), only KERNEL32 imported, no debug output, no message box, no log.
* The vanilla executables (when present): the blitter's entry holds the bytes the DLLs check; every thunk is
  jmp [slot] and each slot the import the DLLs expect; the frame's end calls SDL_Delay and SDL_GetTicks at the
  return addresses the DLLs look for, with the graphics in esi, then shows the graphics' +0x30 (Fish: SDL_Flip;
  Plant: the frame routine, whose texture and renderer the DLL shows the in-between frame with).
* The setting: off by default, not in Default Patches or Owner's Defaults, a loader tail started after
  Sharp Picture.dll (which starts Upscaled Art.dll, whose hooks it chains), its files pinned.
* The harness (MSVC, the very header the DLLs compile): a made-up game's ticks give the in-between frame they must
  (movers halfway, in tick N's picture, alpha and scale halfway; nothing for still screens, jumps, ambiguous
  partners, torn parts, pixels no draw explains next to a mover, too many draws), and the game's frame is always
  put back exactly.
"""
from __future__ import annotations

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from ldw_paths import VANILLA_GAMES  # noqa: E402

try:
    import pefile
except ImportError:
    pefile = None

NATIVE = ROOT / "native"
COMMON = NATIVE / "common"
DLL_NAME = "Smooth Motion.dll"
SETTING = "smooth_motion"
MSVC = Path(r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC")
SDK = Path(r"C:\Program Files (x86)\Windows Kits\10")
SDK_VERSION = "10.0.26100.0"
EXES = {"fish": VANILLA_GAMES / "Fish Tycoon" / "Fish Tycoon.exe",
        "plant": VANILLA_GAMES / "Plant Tycoon" / "Plant Tycoon.exe"}

ENTRIES = {"fish": (0x4041C0, bytes.fromhex("83EC4CD9EE")), "plant": (0x404610, bytes.fromhex("83EC5CD9EE"))}
SLOTS = {"fish": [(0x42A600, 0x44018C, "SDL_UpperBlit"), (0x42A5E2, 0x440178, "SDL_FreeSurface"),
                  (0x42A5BE, 0x440160, "SDL_GetTicks"), (0x42A5C4, 0x440164, "SDL_Delay"),
                  (0x42A62A, 0x4401C8, "SDL_Flip")],
         "plant": [(0x44E696, 0x46520C, "SDL_UpperBlit"), (0x44E66C, 0x46517C, "SDL_FreeSurface"),
                   (0x44E648, 0x465164, "SDL_GetTicks"), (0x44E64E, 0x465168, "SDL_Delay"),
                   (0x44E6B4, 0x4651F8, "SDL_UpdateTexture"), (0x44E6AE, 0x4651FC, "SDL_RenderClear"),
                   (0x44E6A8, 0x465200, "SDL_RenderCopy"), (0x44E6A2, 0x465204, "SDL_RenderPresent")]}
# The frame's end: its entry (mov esi, ecx there), the SDL_Delay call's return, the SDL_GetTicks call's return
# right before the frame is shown, and what shows it (Fish: SDL_Flip's thunk; Plant: the frame routine).
FRAME_END = {"fish": (0x408650, 0x408724, 0x40872C, 0x408736, 0x42A62A),
             "plant": (0x408C30, 0x408D04, 0x408D0C, 0x408D18, 0x404050)}


def vs_tools() -> Path | None:
    if not MSVC.is_dir():
        return None
    for folder in sorted(MSVC.iterdir(), reverse=True):
        if (folder / "bin" / "Hostx64" / "x86" / "cl.exe").is_file():
            return folder
    return None


VS_TOOLS = vs_tools()


def dll(game: str) -> Path:
    return ROOT / "assets" / f"{game}_tycoon_smooth_motion" / DLL_NAME


def source(game: str) -> str:
    return (NATIVE / f"ftfp_{game}_smooth_motion" / f"ftfp_{game}_smooth_motion.c").read_text(encoding="utf-8")


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


@unittest.skipIf(pefile is None, "pefile is not installed")
class TheDlls(unittest.TestCase):
    def test_exports_and_imports(self) -> None:
        for game in ("fish", "plant"):
            pe = pefile.PE(str(dll(game)))
            self.assertEqual([e.name.decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols], ["FtfpStartup"], game)
            libs = sorted(d.dll.decode().upper() for d in pe.DIRECTORY_ENTRY_IMPORT)
            self.assertEqual(libs, ["KERNEL32.DLL"], game)
            names = {i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
            self.assertFalse(names & {"OutputDebugStringA", "OutputDebugStringW", "MessageBoxA", "MessageBoxW",
                                      "VirtualAlloc"}, game)
            pe.close()

    def test_the_sites_in_the_sources(self) -> None:
        for game in ("fish", "plant"):
            text = source(game)
            va, stock = ENTRIES[game]
            self.assertIn(f"#define EX_VA 0x{va:08X}u", text)
            self.assertIn(", ".join(f"0x{b:02X}" for b in stock), text)
            for thunk, slot, _name in SLOTS[game]:
                self.assertIn(f"0x{slot:08X}u", text)
            for thunk, slot, name in SLOTS[game][:4]:
                self.assertIn(f"0x{thunk:08X}u", text)
            _entry, wait, show, _call, _shows = FRAME_END[game]
            self.assertIn(f"#define WAIT_RETURN 0x{wait:08X}u", text)
            self.assertIn(f"#define SHOW_RETURN 0x{show:08X}u", text)
            self.assertIn('inside("Upscaled Art.dll", to)', text)
            self.assertIn('inside("Upscaled Art.dll", *now)', text)
            self.assertNotIn(".log", text)

    def test_the_dll_is_the_source(self) -> None:
        """The pinned DLL was built from these sources (scripts/build_ftfp_smooth_motion.ps1 is byte-identical)."""
        for game in ("fish", "plant"):
            setting = next(s for s in manifest(game)["settings"] if s["id"] == SETTING)
            data = dll(game).read_bytes()
            files = setting["companion"]["files"]
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0]["size"], len(data))
            self.assertEqual(files[0]["sha256"], hashlib.sha256(data).hexdigest().upper())


@unittest.skipIf(pefile is None, "pefile is not installed")
class TheVanillaGames(unittest.TestCase):
    def test_entries_thunks_slots_and_the_frames_end(self) -> None:
        for game, exe in EXES.items():
            if not exe.is_file():
                self.skipTest("no vanilla games here")
            pe = pefile.PE(str(exe))
            base = pe.OPTIONAL_HEADER.ImageBase
            image = pe.get_memory_mapped_image()

            def at(va: int, n: int) -> bytes:
                return image[va - base:va - base + n]

            def calls(site: int, target: int) -> bool:
                return at(site, 1) == b"\xE8" and site + 5 + struct.unpack("<i", at(site + 1, 4))[0] == target

            va, stock = ENTRIES[game]
            self.assertEqual(at(va, len(stock)), stock, game)
            imports = {i.address: i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
            for thunk, slot, name in SLOTS[game]:
                self.assertEqual(at(thunk, 6), b"\xFF\x25" + struct.pack("<I", slot), (game, name))
                self.assertEqual(imports[slot], name, game)
            entry, wait, show, show_call, shows = FRAME_END[game]
            ticks, delay = SLOTS[game][2][0], SLOTS[game][3][0]
            self.assertEqual(at(entry + 8, 2), b"\x8B\xF1", game)                  # mov esi, ecx
            self.assertTrue(calls(wait - 5, delay), game)
            self.assertTrue(calls(show - 5, ticks), game)
            self.assertIn(b"\x8B\x4E\x30", at(show, show_call - show), game)       # mov ecx, [esi+0x30]
            self.assertTrue(calls(show_call, shows), game)
            if game == "plant":                                                    # the frame routine
                routine = at(0x404050, 0x40)
                self.assertIn(b"\x8B\x46\x3C", routine)                            # mov eax, [esi+0x3C]: texture
                self.assertIn(b"\x8B\x4E\x34", routine)                            # mov ecx, [esi+0x34]: renderer
                for thunk, _slot, _name in SLOTS["plant"][4:]:
                    self.assertTrue(any(calls(0x404050 + i, thunk) for i in range(0x40)), hex(thunk))
            pe.close()


class TheSetting(unittest.TestCase):
    def test_off_by_default_and_a_loader_tail_after_sharp_picture(self) -> None:
        import fish_patcher
        for game in ("fish", "plant"):
            m = manifest(game)
            setting = next(s for s in m["settings"] if s["id"] == SETTING)
            self.assertEqual(setting["name"], "Smooth Motion (60 fps)")
            self.assertIs(setting["default"], False)
            self.assertEqual(setting["companion"]["loader_tail"], DLL_NAME)
            self.assertNotIn("startup_loader", setting["companion"])
            self.assertFalse(setting.get("requires_settings"))
            tails = list(fish_patcher.loader_tail_dlls(m, {SETTING, "sharp_picture", "maximizable_window"}).values())
            self.assertLess(tails.index("Sharp Picture.dll"), tails.index(DLL_NAME), game)

    def test_not_in_default_patches_or_owners_defaults(self) -> None:
        import tycoon_fix_patcher_gui as gui
        self.assertIn(SETTING, gui.OWNERS_DEFAULTS_OFF)


@unittest.skipUnless(VS_TOOLS is not None, "needs MSVC")
class TheHarness(unittest.TestCase):
    SCENARIOS = ("still", "moves", "jumps", "ambiguous", "pairs", "appears and disappears",
                 "odd pixels at the mover", "odd pixels elsewhere", "parts together", "parts torn",
                 "flap keeps its pace", "picture changed after its draw", "freed picture", "alpha and scale",
                 "partial redraw", "other caller", "too many draws", "drawn through the hooks")

    def test_every_scenario(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            exe = work / "smooth_motion_harness.exe"
            um, ucrt = SDK / "Lib" / SDK_VERSION / "um" / "x86", SDK / "Lib" / SDK_VERSION / "ucrt" / "x86"
            args = [str(VS_TOOLS / "bin" / "Hostx64" / "x86" / "cl.exe"), "/nologo", "/O2", "/MT", "/W4", "/WX",
                    f"/Fo{work}\\", f"/Fe{exe}", f"/I{COMMON}", f"/I{VS_TOOLS / 'include'}",
                    f"/I{SDK / 'Include' / SDK_VERSION / 'um'}", f"/I{SDK / 'Include' / SDK_VERSION / 'shared'}",
                    f"/I{SDK / 'Include' / SDK_VERSION / 'ucrt'}", str(COMMON / "smooth_motion_harness.c"),
                    "/link", f"/LIBPATH:{VS_TOOLS / 'lib' / 'x86'}", f"/LIBPATH:{um}", f"/LIBPATH:{ucrt}",
                    "kernel32.lib"]
            built = subprocess.run(args, capture_output=True, text=True, cwd=work)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            ran = subprocess.run([str(exe)], capture_output=True, text=True, timeout=300)
            self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
            passed = {line[3:] for line in ran.stdout.splitlines() if line.startswith("ok ")}
            self.assertEqual(sorted(passed), sorted(self.SCENARIOS), ran.stdout)


if __name__ == "__main__":
    unittest.main()
