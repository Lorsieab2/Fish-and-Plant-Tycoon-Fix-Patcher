"""Sharp Full Screen Picture (AI 4K Filter): "Sharp Picture.dll" in both games (native/ftfp_fish_sharp_picture,
native/ftfp_plant_sharp_picture; the filter is native/common/sharp_picture.h, after the Virtual Villagers and
Virtual Families patchers).

* The rows: off by default and in Owner's Defaults (tests/test_patch_presets.py), loader tails pinned by size and
  SHA-256, Fish Tycoon's needs Maximizable window; Plant Tycoon's Settings window writes "Sharp Picture.ini".
* The DLLs: two exports, no Direct3D import (d3d9.dll is found at run time), no debug output, the sites they write.
* The vanilla executables (when present): every site holds the bytes the DLLs check.
* The fit (MSVC): the Fish filter's rectangle is Maximizable Window's, so every click lands where it did.
* The picture (MSVC, Direct3D 9Ex, Unicorn and the games): a stock 800x600 frame drawn by the games' own code in
  the screen emulator (tests/test_picture_screen_draws.py) goes through the filter code the DLLs compile and equals
  the research prototype's CPU reference of the filter.

    python -I tests/test_sharp_picture.py previews    (writes the before/after PNGs to Downloads)
"""
from __future__ import annotations

import os
import hashlib
import json
import re
import shutil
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
    import pefile  # noqa: F401  (not on CI: the DLL checks skip there)
except ImportError:
    pefile = None
NEEDS_PEFILE = unittest.skipIf(pefile is None, "pefile is not installed")

SETTING = "sharp_picture"
DLL_NAME = "Sharp Picture.dll"
NATIVE = ROOT / "native"
COMMON = NATIVE / "common"
VS_TOOLS = Path(os.environ.get("FTFP_MSVC_ROOT") or r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC") / "14.52.37025"
if not (VS_TOOLS / "bin" / "Hostx64" / "x86" / "cl.exe").is_file() and VS_TOOLS.parent.is_dir():
    # a newer MSVC replaced it (as scripts/build_ftfp_sharp_picture.ps1): the newest with the x86 compiler
    _found = sorted((p for p in VS_TOOLS.parent.iterdir() if (p / "bin" / "Hostx64" / "x86" / "cl.exe").is_file()),
                    key=lambda p: p.name)
    VS_TOOLS = _found[-1] if _found else VS_TOOLS
CL = VS_TOOLS / "bin" / "Hostx64" / "x86" / "cl.exe"
SDK = Path(r"C:\Program Files (x86)\Windows Kits\10")
SDK_VERSION = "10.0.26100.0"
FXC = SDK / "bin" / SDK_VERSION / "x86" / "fxc.exe"
TOOLS = CL.is_file() and FXC.is_file()
EXES = {"fish": VANILLA_GAMES / "Fish Tycoon" / "Fish Tycoon.exe",
        "plant": VANILLA_GAMES / "Plant Tycoon" / "Plant Tycoon.exe"}


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


def setting(game: str) -> dict:
    return next(s for s in manifest(game)["settings"] if s["id"] == SETTING)


def dll(game: str) -> Path:
    return ROOT / "assets" / f"{game}_tycoon_sharp_picture" / DLL_NAME


def source(game: str) -> str:
    return (NATIVE / f"ftfp_{game}_sharp_picture" / f"ftfp_{game}_sharp_picture.c").read_text(encoding="utf-8")


class TheRows(unittest.TestCase):
    def test_off_by_default_and_a_pinned_loader_tail(self) -> None:
        for game in ("fish", "plant"):
            s = setting(game)
            self.assertEqual(s["name"], "Sharp Full Screen Picture (AI 4K Filter)")
            self.assertIs(s["default"], False)
            data = dll(game).read_bytes()
            folder = "Fish Tycoon Fix Patcher DLLs" if game == "fish" else "Plant Tycoon Fix Patcher DLLs"
            self.assertEqual(s["companion"], {
                "source": f"assets/{game}_tycoon_sharp_picture", "loader_tail": DLL_NAME,
                "files": [{"path": name, "destination": f"{folder}/{name}", "size": len(blob),
                           "sha256": hashlib.sha256(blob).hexdigest().upper()}
                          for name, blob in ((DLL_NAME, data),)]})
            # the old Upscaled Art is retired (the owner, 2026-12-12): no "Upscaled Art.dll" ships or starts
            self.assertFalse((dll(game).parent / "Upscaled Art.dll").exists())
            self.assertNotIn("sp_start_upscaled_art(", source(game))
            # a loader tail: no executable pin names it
            self.assertFalse(any(SETTING in key.split(",") for key in manifest(game)["patched_sha256_by_settings"]))
        self.assertEqual(setting("fish")["requires_settings"], ["maximizable_window"])
        self.assertNotIn("requires_settings", setting("plant"))

    def test_the_ini_holds_the_settings_windows_choice(self) -> None:
        m = manifest("plant")
        self.assertIsNone(fish_patcher.sharp_picture_ini(m, {"fix_vanilla_bugs"}, "stretch"))
        for fit, value in (("bars", 0), (None, 0), ("stretch", 1), ("anything", 0)):
            path, data = fish_patcher.sharp_picture_ini(m, {SETTING}, fit)
            self.assertEqual(path, "Plant Tycoon Fix Patcher DLLs/Sharp Picture.ini")
            self.assertIn(f"\r\nStretch={value}\r\n".encode(), data)
            self.assertIn(b"[Sharp Picture]\r\nStyle=ai-4k\r\n", data)
        with tempfile.TemporaryDirectory() as tmp:
            done = fish_patcher.install_sharp_picture_ini(m, {SETTING}, Path(tmp), "stretch")
            self.assertEqual(done[0]["path"], "Plant Tycoon Fix Patcher DLLs/Sharp Picture.ini")
            self.assertIn(b"Stretch=1", (Path(tmp) / done[0]["path"]).read_bytes())
        # the Picture tab's style, for either game (an unknown one is the AI 4K Filter)
        for game in ("fish", "plant"):
            # a saved "upscaled-art" (the retired Upscaled Art) loads and is the AI 4K Filter
            for style, written in (("pixel-sharp", "pixel-sharp"), ("upscaled-art", "ai-4k"),
                                   (None, "ai-4k"), ("odd", "ai-4k")):
                _, data = fish_patcher.sharp_picture_ini(manifest(game), {SETTING}, "bars", style)
                self.assertIn(f"Style={written}\r\n".encode(), data)
            self.assertIn("sp_read_style(ini)", source(game))
        # Fish's ini holds it too (Stretch to Screen for Fish, 2026-12-13)
        for fit, value in (("bars", 0), (None, 0), ("stretch", 1)):
            path, data = fish_patcher.sharp_picture_ini(manifest("fish"), {SETTING}, fit)
            self.assertEqual(path, "Fish Tycoon Fix Patcher DLLs/Sharp Picture.ini")
            self.assertIn(f"\r\nStretch={value}\r\n".encode(), data)
        # every DLL that draws or maps the picture reads exactly that key with the same "== 1" rule: Plant's and
        # Fish's Sharp Picture.dll (the filter and the HD renderer, both through sp_fit) and Fish's Maximizable
        # Window (its rectangle and mouse mapping), so they can never disagree
        rule = 'GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1'
        window = (ROOT / "native" / "ftfp_fish_window" / "ftfp_fish_window.c").read_text(encoding="utf-8")
        for text in (source("plant"), source("fish"), window):
            self.assertIn(rule, text)
        self.assertNotIn("sp_stretch = 0;   /* Maximizable Window's bars, always */", source("fish"))
        self.assertIn("fit_picture(client->right, client->bottom, screen->w, screen->h, stretch)", window)
        # the HD renderer draws in the filter's own rectangle, so it stretches as the filter does
        self.assertIn("sp_fit(cw, ch, &x, &y, &w, &h);",
                      (COMMON / "hd" / "hd_render.h").read_text(encoding="utf-8"))

    def test_the_upscaling_tabs_picture_size(self) -> None:
        """The owner (2026-12-12): Picture size is Off or Stretch to Screen, Off in every preset; the filter's row is
        ticked on the Upscaling tab, not the Patches tab, and has no Settings window. Fish Tycoon stretches only with
        Maximizable window (greyed out otherwise, built as Off, never ticked for the player)."""
        import tycoon_fix_patcher_gui as gui
        self.assertEqual(gui.UPSCALING_FIT_KEYS, ("off", "stretch"))
        self.assertEqual(gui.UPSCALING_STRETCH_GAMES, {"fish", "plant"})
        self.assertEqual(gui.UPSCALING_STRETCH_NEEDS, {"fish": fish_patcher.MAXIMIZABLE_WINDOW_SETTING})
        self.assertEqual(gui.SETTING_HELP["sharp_picture_fit"][0], "Picture size")
        self.assertFalse(gui.has_patch_settings("plant", SETTING))
        self.assertIn(SETTING, gui.UPSCALING_TAB_ROWS)

        class Var:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value

        class Fake:
            pass
        app = Fake()
        self.assertEqual(gui.chosen_upscaling_fit(app, "plant"), "off")          # unset
        app.upscaling_fits = {"fish": Var("stretch"), "plant": Var("stretch")}
        self.assertEqual(gui.chosen_upscaling_fit(app, "plant"), "stretch")
        self.assertEqual(gui.chosen_upscaling_fit(app, "fish"), "off")           # Fish without Maximizable window
        self.assertEqual(gui.picked_upscaling_fit(app, "fish"), "stretch")       # ... the choice is kept
        self.assertFalse(gui.upscaling_stretch_allowed(app, "fish"))
        app.patch_vars = {"fish": {"maximizable_window": Var(False)}, "plant": {}}
        self.assertEqual(gui.chosen_upscaling_fit(app, "fish"), "off")
        app.patch_vars["fish"]["maximizable_window"] = Var(True)
        self.assertTrue(gui.upscaling_stretch_allowed(app, "fish"))
        self.assertEqual(gui.chosen_upscaling_fit(app, "fish"), "stretch")       # Fish with it
        app.upscaling_fits["plant"] = Var("bars")
        self.assertEqual(gui.chosen_upscaling_fit(app, "plant"), "off")          # an old or bad value
        # what ships: filter, stretch or HD art; the plain Pixel-Sharp style without the filter
        self.assertFalse(gui.upscaling_companion_needed(False, "off", 0))
        self.assertTrue(gui.upscaling_companion_needed(False, "stretch", 0))
        self.assertTrue(gui.upscaling_companion_needed(False, "off", 4))
        self.assertTrue(gui.upscaling_companion_needed(True, "off", 0))
        self.assertEqual(gui.upscaling_style(False, "ai-4k"), "pixel-sharp")
        self.assertEqual(gui.upscaling_style(True, "ai-4k"), "ai-4k")
        self.assertEqual(gui.sharp_picture_fit_for("off"), "bars")
        self.assertEqual(gui.sharp_picture_fit_for("stretch"), "stretch")
        # settings: the new key; an older file's one fit follows Plant's filter tick; "bars" is Off
        self.assertEqual(gui.saved_upscaling_fits({"upscaling_fits": {"plant": "stretch", "fish": "stretch"}}, {}),
                         {"fish": "stretch", "plant": "stretch"})
        self.assertEqual(gui.saved_upscaling_fits({"upscaling_fits": {"plant": "bars"}}, {}),
                         {"fish": "off", "plant": "off"})
        self.assertEqual(gui.saved_upscaling_fits({"sharp_picture_fit": "stretch"}, {"plant": True, "fish": True}),
                         {"fish": "off", "plant": "stretch"})
        self.assertEqual(gui.saved_upscaling_fits({"sharp_picture_fit": "stretch"}, {"plant": False}),
                         {"fish": "off", "plant": "off"})


@NEEDS_PEFILE
class TheDlls(unittest.TestCase):
    def test_exports_and_imports(self) -> None:
        import pefile
        for game in ("fish", "plant"):
            pe = pefile.PE(str(dll(game)))
            exports = sorted(e.name.decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols)
            # Plant's also says where it draws the picture, for Big Window.dll's mouse (tests/test_big_window.py)
            extra = ["FtfpSharpPictureRect"] if game == "plant" else []
            # VvfpHdOffscreen: the HD renderer's (VV's name), for a companion that draws offscreen with SDL directly
            self.assertEqual(exports, sorted(["FtfpSharpPictureInstalled", "FtfpStartup", "VvfpHdOffscreen", *extra]),
                             game)
            libs = sorted(d.dll.decode().upper() for d in pe.DIRECTORY_ENTRY_IMPORT)
            self.assertEqual(libs, ["KERNEL32.DLL", "USER32.DLL"], game)
            names = {i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
            self.assertFalse(names & {"OutputDebugStringA", "OutputDebugStringW", "MessageBoxA", "MessageBoxW"})
            pe.close()

    def test_the_shaders_are_the_references(self) -> None:
        # sharp_picture.hlsl and vv4k_filters.c / .h are the Virtual Villagers Fun Patcher's, byte for byte.
        hlsl = (COMMON / "sharp_picture.hlsl").read_text(encoding="utf-8")
        self.assertIn("static const float W1 = -0.129633, W2 = 0.629633;", hlsl)
        self.assertIn("static const float W3 = -0.175068, W4 = 0.675068;", hlsl)
        for name in ("vs_quad", "ed_step1", "ed_step2", "fit_rows", "fit_columns"):
            self.assertRegex(hlsl, rf"\b{name}\s*\(")

    def test_the_sites(self) -> None:
        fish = source("fish")
        self.assertIn("#define FLIP_SLOT 0x004401C8u", fish)
        self.assertIn('!inside("Maximizable Window.dll", now)', fish)
        self.assertNotIn("SetProcessDpi", fish + source("plant"))
        plant = source("plant")
        for name, va in (("CREATE_WINDOW_SLOT", 0x4651B8), ("UPDATE_TEXTURE_SLOT", 0x4651F8),
                         ("RENDER_CLEAR_SLOT", 0x4651FC), ("RENDER_COPY_SLOT", 0x465200),
                         ("RENDER_PRESENT_SLOT", 0x465204)):
            self.assertIn(f"#define {name} 0x{va:08X}u", plant)
        for text in (fish, plant, (COMMON / "sharp_picture.h").read_text(encoding="utf-8")):
            self.assertNotIn("OutputDebugString", text)
            self.assertNotIn("#ifdef", text.replace("#ifndef FTFP_SHARP_PICTURE_H", ""))


def _thunk_target(exe: bytes, pe, va: int) -> tuple[bytes, int]:
    off = pe.get_offset_from_rva(va - 0x400000)
    return exe[off:off + 6], off


@unittest.skipUnless(EXES["fish"].is_file() and EXES["plant"].is_file(), "needs the vanilla games")
class TheVanillaGames(unittest.TestCase):
    """The bytes each DLL checks before it installs, read from the vanilla executables."""

    def test_plant_frame_routine_and_window_setup(self) -> None:
        import pefile
        import struct
        data = EXES["plant"].read_bytes()
        pe = pefile.PE(data=data)
        imports = {i.name.decode(): i.address for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll == b"SDL2.dll"
                   for i in d.imports}
        text = source("plant")
        rows = re.findall(r"\{(\w+_SLOT), (0x[0-9A-F]+)u, \{(0x[0-9A-F]+)u, 0\}, \"(\w+)\"\}", text)
        self.assertEqual(len(rows), 5)
        for slot_name, thunk, call, name in rows:
            slot = int(re.search(rf"#define {slot_name} (0x[0-9A-F]+)u", text).group(1), 16)
            self.assertEqual(imports[name], slot, name)
            off = pe.get_offset_from_rva(int(thunk, 16) - 0x400000)
            self.assertEqual(data[off:off + 6], b"\xFF\x25" + struct.pack("<I", slot), name)
            off = pe.get_offset_from_rva(int(call, 16) - 0x400000)
            self.assertEqual(data[off], 0xE8)
            self.assertEqual(int(call, 16) + 5 + struct.unpack("<i", data[off + 1:off + 5])[0], int(thunk, 16), name)

    def test_fish_flip(self) -> None:
        import pefile
        data = EXES["fish"].read_bytes()
        pe = pefile.PE(data=data)
        imports = {i.name.decode(): i.address for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll == b"SDL.dll"
                   for i in d.imports}
        self.assertEqual(imports["SDL_Flip"], 0x4401C8)
        off = pe.get_offset_from_rva(0x42A62A - 0x400000)
        self.assertEqual(data[off:off + 6], bytes.fromhex("FF25C8014400"))


# ---------------------------------------------------------------- the harness (MSVC, Direct3D 9Ex)

def _fish_fit_header() -> str:
    """Maximizable Window's own fit and mouse mapping, copied from its source."""
    text = (NATIVE / "ftfp_fish_window" / "ftfp_fish_window.c").read_text(encoding="utf-8")
    struct = re.search(r"typedef struct fit \{.*?\} fit;", text, re.S).group(0)
    fit = re.search(r"static fit fit_picture\(.*?\n\}", text, re.S).group(0)
    to = re.search(r"static int to_picture\(.*?\n\}", text, re.S).group(0)
    return "\n\n".join((struct, fit, to)) + "\n"


def build_harness(work: Path) -> Path:
    """Compiles the shaders and native/common/sharp_picture_harness.c into `work`."""
    for entry, profile in (("vs_quad", "vs_3_0"), ("ed_step1", "ps_3_0"), ("ed_step2", "ps_3_0"),
                           ("fit_rows", "ps_3_0"), ("fit_columns", "ps_3_0"), ("pixel_sharp", "ps_3_0")):
        subprocess.run([str(FXC), "/nologo", "/T", profile, "/E", entry, "/O3", "/Vn", f"g_sp_{entry}",
                        "/Fh", str(work / f"sharp_picture_{entry}.h"), str(COMMON / "sharp_picture.hlsl")],
                       check=True, capture_output=True)
    (work / "fish_fit.h").write_text(_fish_fit_header(), encoding="utf-8")
    exe = work / "sharp_picture_harness.exe"
    um, ucrt = SDK / "Lib" / SDK_VERSION / "um" / "x86", SDK / "Lib" / SDK_VERSION / "ucrt" / "x86"
    args = [str(CL), "/nologo", "/O2", "/MT", "/W3", "/DFISH_FIT", "/D_CRT_SECURE_NO_WARNINGS", f"/Fo{work}\\",
            f"/Fe{exe}", f"/I{work}", f"/I{COMMON}", f"/I{VS_TOOLS / 'include'}",
            f"/I{SDK / 'Include' / SDK_VERSION / 'um'}", f"/I{SDK / 'Include' / SDK_VERSION / 'shared'}",
            f"/I{SDK / 'Include' / SDK_VERSION / 'ucrt'}",
            str(COMMON / "sharp_picture_harness.c"), str(COMMON / "vv4k_filters.c"),
            "/link", f"/LIBPATH:{VS_TOOLS / 'lib' / 'x86'}", f"/LIBPATH:{um}", f"/LIBPATH:{ucrt}",
            "kernel32.lib", "user32.lib"]
    result = subprocess.run(args, capture_output=True, text=True, cwd=work)
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return exe


def stock_frame(game: str):
    """An 800x600 frame of the game's own drawing in the screen emulator: Fish Tycoon's Tank 1, Plant Tycoon's
    greenhouse (their constructors and draws run in Unicorn; tests/test_picture_screen_draws.py checks every draw
    call is one of the picture's pieces), composed from the game's own art. None without Unicorn or the games."""
    try:
        import test_picture_screen_draws as D
    except ImportError:
        return None
    if not D.READY:
        return None
    import pictures_screens as S
    if game == "fish":
        class Fish(D.FishDraws):
            def runTest(self) -> None:
                pass
        Fish.setUpClass()
        t = Fish()
        got = t.drawn(0x41EB00, tank=True)
        if sorted(got) != sorted(t.want("screen:tank1")):
            raise AssertionError("the emulator's Tank 1 is not the picture's")
        return t.composer.render(S.by_key("fish")["screen:tank1"])

    class Plant(D.PlantDraws):
        def runTest(self) -> None:
            pass
    Plant.setUpClass()
    t = Plant()
    got = t.screen(0x424BB0)
    want = D.composed(t.composer, t.composer.pieces(S.by_key("plant")["screen:greenhouse"]))
    if sorted(got) != sorted(want):
        raise AssertionError("the emulator's greenhouse is not the picture's")
    return t.composer.render(S.by_key("plant")["screen:greenhouse"])


def argb(image) -> bytes:
    """picture_image RGBA -> 0xAARRGGBB little endian (B, G, R, A), as SDL's ARGB8888 surface holds it."""
    data = bytes(image.data)
    out = bytearray(len(data))
    out[0::4], out[1::4], out[2::4], out[3::4] = data[2::4], data[1::4], data[0::4], b"\xFF" * (len(data) // 4)
    return bytes(out)


def run_image(exe: Path, frame: bytes, w: int, h: int, stretch: int, round_bars: int, prefix: Path,
              strength: int = 100, style: int = 0) -> dict:
    path = prefix.with_suffix(".frame.argb")
    path.write_bytes(frame)
    result = subprocess.run([str(exe), "image", str(path), str(w), str(h), str(stretch), str(round_bars), str(prefix),
                             str(strength), str(style)], capture_output=True, text=True, timeout=600)
    if result.returncode == 3:
        raise unittest.SkipTest("no Direct3D 9Ex device here: " + result.stdout.strip())
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    m = re.search(r"stages (\d) worst (\d+) over (\d+) of (\d+) rect (-?\d+) (-?\d+) (\d+) (\d+)", result.stdout)
    return {"stages": int(m.group(1)), "worst": int(m.group(2)), "over": int(m.group(3)), "of": int(m.group(4)),
            "rect": tuple(int(m.group(k)) for k in range(5, 9)),
            "gpu": Path(f"{prefix}.gpu.argb").read_bytes(), "cpu": Path(f"{prefix}.cpu.argb").read_bytes()}


@unittest.skipUnless(TOOLS, "needs MSVC and the Windows SDK's fxc")
class TheFilter(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.exe = build_harness(cls.work)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_fish_draws_in_maximizable_windows_rectangle(self) -> None:
        """Every client size: the Fish filter's picture is exactly where Maximizable Window maps the mouse."""
        result = subprocess.run([str(self.exe), "fit"], capture_output=True, text=True, timeout=600)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertRegex(result.stdout, r"^fit ok \d+ sizes")

    def check_frame(self, game: str, frame: bytes) -> None:
        cases = ((1920, 1080, 0), (2560, 1440, 0), (1024, 768, 0), (1920, 1080, 1), (1707, 1067, 1)) \
            if game == "fish" else \
            ((1920, 1080, 0), (1920, 1080, 1), (3840, 2160, 0), (1200, 900, 0))
        for w, h, stretch in cases:
            with self.subTest(game=game, size=(w, h), stretch=stretch):
                r = run_image(self.exe, frame, w, h, stretch, 0 if game == "fish" else 1, self.work / f"{game}{w}{stretch}")
                # the Virtual Villagers patcher's bar: within 8/255, at most 0.1% of pixels over 2
                self.assertLessEqual(r["worst"], 8)
                self.assertLess(r["over"] * 1000, r["of"])
                self.assertEqual(r["stages"], 2 if w > 1600 and h > 1200 else 1)
                if stretch:
                    self.assertEqual(r["rect"], (0, 0, w, h))
                else:
                    x, y, fw, fh = r["rect"]
                    self.assertTrue(fw == w or fh == h)
                    self.assertAlmostEqual(fw / fh, 4 / 3, delta=0.01)

    def test_a_synthetic_frame(self) -> None:
        """Runs anywhere with MSVC: a frame of edges, gradients and text-like strokes."""
        frame = bytearray(800 * 600 * 4)
        for y in range(600):
            for x in range(800):
                i = 4 * (y * 800 + x)
                v = ((x // 16 + y // 16) % 2) * 200 + (x * 55) // 800
                frame[i:i + 4] = bytes((v, (x * 255) // 800, (y * 255) // 600, 255))
        self.check_frame("plant", bytes(frame))

    def test_the_games_stock_frames(self) -> None:
        for game in ("fish", "plant"):
            image = stock_frame(game)
            if image is None:
                self.skipTest("needs Unicorn, capstone, keystone and the vanilla games")
            self.assertEqual((image.width, image.height), (800, 600))
            self.check_frame(game, argb(image))


# ---------------------------------------------------------------- the previews

def previews(out_dir: Path) -> list[Path]:
    """Before/after PNGs: the game's stock frame at 1920x1080 as it looks today (Fish: Maximizable Window's GDI
    smoothing, about bilinear; Plant: SDL's nearest pixel at 1.8x) beside the Sharp Picture, with a detail below."""
    from PIL import Image, ImageDraw
    written = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        exe = build_harness(work)
        for game, title in (("fish", "Fish"), ("plant", "Plant")):
            image = stock_frame(game)
            if image is None:
                raise SystemExit("needs Unicorn, capstone, keystone and the vanilla games")
            frame = argb(image)
            r = run_image(exe, frame, 1920, 1080, 0, 0 if game == "fish" else 1, work / game)
            after = Image.frombuffer("RGBA", (1920, 1080), r["gpu"], "raw", "BGRA", 0, 1).convert("RGB")
            src = Image.frombuffer("RGBA", (800, 600), frame, "raw", "BGRA", 0, 1).convert("RGB")
            x, y, w, h = r["rect"]
            before = Image.new("RGB", (1920, 1080))
            before.paste(src.resize((w, h), Image.BILINEAR if game == "fish" else Image.NEAREST), (x, y))
            crop = (x + w // 3, y + h // 3, x + w // 3 + 480, y + h // 3 + 270)
            sheet = Image.new("RGB", (3840 + 30, 1080 + 30 + 1080), (40, 40, 40))
            sheet.paste(before, (0, 30))
            sheet.paste(after, (1920 + 30, 30))
            sheet.paste(before.crop(crop).resize((1920, 1080), Image.NEAREST), (0, 1110))
            sheet.paste(after.crop(crop).resize((1920, 1080), Image.NEAREST), (1920 + 30, 1110))
            draw = ImageDraw.Draw(sheet)
            stock = "Maximizable window today (smoothing)" if game == "fish" else "Today (SDL, nearest pixel)"
            draw.text((10, 8), f"{title} Tycoon at 1920x1080 - {stock}", fill=(255, 255, 255))
            draw.text((1960, 8), f"Sharp Full Screen Picture (AI 4K Filter), {'4x' if r['stages'] == 2 else '2x'}",
                      fill=(255, 255, 255))
            draw.text((10, 1086), "Detail, 4x enlarged", fill=(255, 255, 255))
            path = out_dir / f"Sharp Picture preview - {title}.png"
            sheet.save(path)
            written.append(path)
    return written


if __name__ == "__main__":
    if sys.argv[1:] == ["previews"]:
        for p in previews(Path.home() / "Downloads"):
            print(p)
    else:
        unittest.main()
