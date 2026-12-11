"""Upscaled Art.dll in both games (native/ftfp_fish_upscaled_art, native/ftfp_plant_upscaled_art;
the drawing, checking and showing is native/common/upscaled_art.h).

* The DLLs: one export, no Direct3D import (d3d9.dll is found at run time), no debug output, no log; active only
  for Style=upscaled-art; the sites they check.
* The vanilla executables (when present): every entry and thunk holds the bytes the DLLs check, every slot is the
  import the DLLs expect.
* The games' own scaled and faded blitter (Unicorn): the rectangle it draws in is the one the DLLs mirror and
  check, its blend is the one they assume, and its alpha and scale arguments are in the order the DLLs read them.
* The harness (MSVC, the very code the DLLs compile): a made-up game's frames (art, clipping, scaled and faded
  draws, fills and pixel writes the hooks never see, pictures changed after loading) leave no block of the 4x
  picture off its real pixel; the art check; the Direct3D fit against a CPU reference.
"""
from __future__ import annotations

import os
import random
import re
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
try:
    import unicorn  # noqa: F401
    from store_emulator import Emulator
except ImportError:
    Emulator = None

NATIVE = ROOT / "native"
COMMON = NATIVE / "common"
DLL_NAME = "Upscaled Art.dll"
MSVC = Path(r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC")
SDK = Path(r"C:\Program Files (x86)\Windows Kits\10")
SDK_VERSION = "10.0.26100.0"
FXC = SDK / "bin" / SDK_VERSION / "x86" / "fxc.exe"


def vs_tools() -> Path | None:
    """The newest MSVC that has cl.exe (as scripts/build_ftfp_upscaled_art.ps1 picks it)."""
    if not MSVC.is_dir():
        return None
    for folder in sorted(MSVC.iterdir(), reverse=True):
        if (folder / "bin" / "Hostx64" / "x86" / "cl.exe").is_file():
            return folder
    return None


VS_TOOLS = vs_tools()
TOOLS = VS_TOOLS is not None and FXC.is_file()
EXES = {"fish": VANILLA_GAMES / "Fish Tycoon" / "Fish Tycoon.exe",
        "plant": VANILLA_GAMES / "Plant Tycoon" / "Plant Tycoon.exe"}

# What each DLL writes: the entries (stock bytes) and the import slots (thunk, slot, SDL name).
ENTRIES = {"fish": {0x409AB0: bytes.fromhex("81EC40010000"), 0x4041C0: bytes.fromhex("83EC4CD9EE"),
                    0x403610: bytes.fromhex("83EC0C5556")},
           "plant": {0x40A4D0: bytes.fromhex("81EC40010000"), 0x404610: bytes.fromhex("83EC5CD9EE")}}
SLOTS = {"fish": [(0x42A600, 0x44018C, "SDL_UpperBlit"), (0x42A5E2, 0x440178, "SDL_FreeSurface"),
                  (0x42A62A, 0x4401C8, "SDL_Flip")],
         "plant": [(0x44E696, 0x46520C, "SDL_UpperBlit"), (0x44E66C, 0x46517C, "SDL_FreeSurface"),
                   (0x44E714, 0x4651B8, "SDL_CreateWindow"), (0x44E6B4, 0x4651F8, "SDL_UpdateTexture"),
                   (0x44E6AE, 0x4651FC, "SDL_RenderClear"), (0x44E6A8, 0x465200, "SDL_RenderCopy"),
                   (0x44E6A2, 0x465204, "SDL_RenderPresent")]}
# The blitter with alpha and scale, its Lock / Unlock / UpperBlit thunks.
BLITTER = {"fish": (0x4041C0, 0x42A5D6, 0x42A5CA, 0x42A600), "plant": (0x404610, 0x44E660, 0x44E654, 0x44E696)}


def dll(game: str) -> Path:
    return ROOT / "assets" / f"{game}_tycoon_sharp_picture" / DLL_NAME


def source(game: str) -> str:
    return (NATIVE / f"ftfp_{game}_upscaled_art" / f"ftfp_{game}_upscaled_art.c").read_text(encoding="utf-8")


@unittest.skipIf(pefile is None, "pefile is not installed")
class TheDlls(unittest.TestCase):
    def test_exports_and_imports(self) -> None:
        for game in ("fish", "plant"):
            pe = pefile.PE(str(dll(game)))
            self.assertEqual([e.name.decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols], ["FtfpStartup"], game)
            libs = sorted(d.dll.decode().upper() for d in pe.DIRECTORY_ENTRY_IMPORT)
            self.assertEqual(libs, ["KERNEL32.DLL", "USER32.DLL"], game)
            names = {i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
            self.assertFalse(names & {"OutputDebugStringA", "OutputDebugStringW", "MessageBoxA", "MessageBoxW"}, game)
            pe.close()

    def test_only_for_the_upscaled_art_style(self) -> None:
        header = (COMMON / "upscaled_art.h").read_text(encoding="utf-8")
        self.assertIn('GetPrivateProfileStringW(L"Sharp Picture", L"Style", L"", style, 32, ini);', header)
        self.assertIn('_wcsicmp(style, L"upscaled-art") != 0', header)
        self.assertIn('L"Upscaled Art\\\\"', header)
        for game in ("fish", "plant"):
            self.assertIn("installed = ua_chosen((HMODULE)&__ImageBase) && install();", source(game))
            self.assertNotIn(".log", source(game))

    def test_the_sites_in_the_sources(self) -> None:
        for game in ("fish", "plant"):
            text = source(game)
            for va, stock in ENTRIES[game].items():
                self.assertIn(f"0x{va:08X}u", text)
                self.assertIn(", ".join(f"0x{b:02X}" for b in stock), text)
            for thunk, slot, name in SLOTS[game]:
                self.assertIn(f"0x{slot:08X}u", text)
                self.assertIn(f"0x{thunk:08X}u", text)
        self.assertIn('inside("Maximizable Window.dll", *now) || inside("Sharp Picture.dll", *now)', source("fish"))
        self.assertIn('inside("Sharp Picture.dll", now)', source("plant"))


@unittest.skipIf(pefile is None, "pefile is not installed")
class TheVanillaGames(unittest.TestCase):
    def test_entries_thunks_and_slots(self) -> None:
        for game, exe in EXES.items():
            if not exe.is_file():
                self.skipTest("no vanilla games here")
            pe = pefile.PE(str(exe))
            base = pe.OPTIONAL_HEADER.ImageBase
            image = pe.get_memory_mapped_image()
            for va, stock in ENTRIES[game].items():
                self.assertEqual(image[va - base:va - base + len(stock)], stock, (game, hex(va)))
            imports = {i.address: i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
            for thunk, slot, name in SLOTS[game]:
                self.assertEqual(image[thunk - base:thunk - base + 6], b"\xFF\x25" + struct.pack("<I", slot))
                self.assertEqual(imports[slot], name, game)
            pe.close()


# ---------------------------------------------------------------- the games' blitter with alpha and scale

def _surface(emu, w: int, h: int, alpha: bool, sdl2: bool, pixels: bytes) -> tuple[int, int]:
    fmt = emu.alloc(0x40)
    masks = (0xFF0000, 0xFF00, 0xFF, 0xFF000000 if alpha else 0)
    if sdl2:
        emu.write32(fmt, 0x16362004 if alpha else 0x16161804)
        emu.write8(fmt + 8, 32)
        emu.write8(fmt + 9, 4)
        for i, m in enumerate(masks):
            emu.write32(fmt + 0xC + 4 * i, m)
    else:
        emu.write8(fmt + 4, 32)
        emu.write8(fmt + 5, 4)
        for i, m in enumerate(masks):
            emu.write32(fmt + 0x10 + 4 * i, m)
        for i, shift in enumerate((16, 8, 0, 24 if alpha else 0)):
            emu.write8(fmt + 0xA + i, shift)
        emu.write8(fmt + 0x24, 255)
    s, px = emu.alloc(0x40), emu.alloc(w * h * 4)
    emu.write32(s, 0x10000 if alpha and not sdl2 else 0)
    emu.write32(s + 4, fmt)
    emu.write32(s + 8, w)
    emu.write32(s + 12, h)
    if sdl2:
        emu.write32(s + 0x10, w * 4)
        emu.uc.mem_write(s + 0x24, struct.pack("<4i", 0, 0, w, h))
    else:
        emu.uc.mem_write(s + 0x10, struct.pack("<H", w * 4))
        emu.uc.mem_write(s + 0x20, struct.pack("<hhHH", 0, 0, w, h))
    emu.write32(s + 0x14, px)
    emu.uc.mem_write(px, pixels)
    return s, px


def ex_rect(x: int, y: int, sw: int, sh: int, scale: float, centred: int) -> tuple:
    """upscaled_art.h's ua_ex_rect: the scaled size truncated (16-bit), centred on the unscaled one when asked."""
    f = struct.unpack("<f", struct.pack("<f", scale))[0]
    w = ((int(sw * f) + 0x8000) & 0xFFFF) - 0x8000
    h = ((int(sh * f) + 0x8000) & 0xFFFF) - 0x8000
    if centred:
        x -= int((w - sw) / 2)
        y -= int((h - sh) / 2)
    return x, y, w, h


@unittest.skipIf(Emulator is None, "needs Unicorn and capstone")
class TheGamesBlitter(unittest.TestCase):
    def draw(self, game: str, seed: int) -> None:
        exe = EXES[game]
        if not exe.is_file():
            self.skipTest("no vanilla games here")
        entry, lock, unlock, blit = BLITTER[game]
        rnd = random.Random(seed)
        emu = Emulator(exe, None, {})
        for thunk in (lock, unlock, blit):
            emu.hook(thunk, lambda e: 0, 0)
        w, h = 800, 600
        dst = bytes(rnd.getrandbits(8) if i % 4 != 3 else 255 for i in range(w * h * 4))
        sw, sh = rnd.randint(6, 40), rnd.randint(6, 30)
        has_alpha = rnd.random() < 0.7
        src = bytearray()
        for _ in range(sw * sh):
            a = rnd.choice((0, 255, rnd.randint(0, 255))) if has_alpha else 255
            src += bytes((rnd.getrandbits(8), rnd.getrandbits(8), rnd.getrandbits(8), a))
        sdl2 = game == "plant"
        s, _ = _surface(emu, sw, sh, has_alpha, sdl2, bytes(src))
        d, dpx = _surface(emu, w, h, False, sdl2, dst)
        graphics = emu.alloc(0x100)
        emu.write32(graphics + 8, w)
        emu.write32(graphics + 12, h)
        emu.write32(graphics + 0x30, d)
        scale = rnd.choice((1.0, 0.5, 0.85, 1.3, 2.0, rnd.uniform(0.3, 2.5)))
        alpha = rnd.choice((1.0, 0.5, rnd.uniform(0.05, 1.0)))
        if scale == 1.0 and alpha == 1.0:
            alpha = 0.6
        centred = rnd.randint(0, 1)
        x, y = rnd.randint(0, 700), rnd.randint(0, 520)
        sx1, sy1 = rnd.randint(0, sw // 3), rnd.randint(0, sh // 3)
        sx2, sy2 = rnd.randint(sx1 + 1, sw), rnd.randint(sy1 + 1, sh)
        bits = lambda v: struct.unpack("<I", struct.pack("<f", v))[0]  # noqa: E731
        # (surface, x, y, x1, y1, x2, y2, ALPHA, SCALE, centred): the order the DLLs read them in
        emu.call(entry, s, x, y, sx1, sy1, sx2, sy2, bits(alpha), bits(scale), centred, ecx=graphics,
                 count=50_000_000)
        after = bytes(emu.uc.mem_read(dpx, w * h * 4))
        rx, ry, rw, rh = ex_rect(x, y, sx2 - sx1, sy2 - sy1, scale, centred)
        ga = int(alpha * 255 + 0.5)
        changed = 0
        for k in range(w * h):
            if dst[4 * k:4 * k + 3] == after[4 * k:4 * k + 3]:
                continue
            changed += 1
            px, py = k % w, k // w
            self.assertTrue(rx <= px < rx + rw and ry <= py < ry + rh, (game, seed, px, py, (rx, ry, rw, rh)))
            if scale == 1.0:
                p = src[4 * ((sy1 + py - ry) * sw + sx1 + px - rx):][:4]
                a = ((p[3] * ga + 127) >> 8) if has_alpha else ga
                for c in range(3):
                    want = (p[c] * a + dst[4 * k + c] * (255 - a) + 127) // 255
                    self.assertLessEqual(abs(want - after[4 * k + c]), 1, (game, seed, px, py))
        self.assertGreater(changed, 0, (game, seed, scale, alpha))

    def test_fish(self) -> None:
        for seed in (3, 5, 6, 11):
            self.draw("fish", seed)

    def test_plant(self) -> None:
        for seed in (3, 5, 6, 11):
            self.draw("plant", seed)

    def test_fish_fill(self) -> None:
        # Fish's color fill 0x403610 as ftfp_fish_upscaled_art.c's fill() reads it: thiscall (rectangle x1, y1, x2,
        # y2; red, green, blue, alpha 0..1), clipped to the graphics' +0x38; SDL_FillRect at alpha 1, else blended.
        exe = EXES["fish"]
        if not exe.is_file():
            self.skipTest("no vanilla games here")
        fill, map_rgb, map_rgba, lock, unlock, fill_rect = 0x403610, 0x42A5E8, 0x42A5D0, 0x42A5D6, 0x42A5CA, 0x42A5EE
        bits = lambda v: struct.unpack("<I", struct.pack("<f", v))[0]  # noqa: E731
        w, h = 200, 150
        for seed, alpha in ((1, 0.4), (2, 0.75), (3, 1.0)):
            rnd = random.Random(seed)
            emu = Emulator(exe, None, {})
            filled = []
            emu.hook(map_rgb, lambda e: (e.arg(1) & 0xFF) << 16 | (e.arg(2) & 0xFF) << 8 | (e.arg(3) & 0xFF), 0)
            emu.hook(map_rgba, lambda e: 0x00FFFFFF, 0)
            emu.hook(lock, lambda e: 0, 0)
            emu.hook(unlock, lambda e: 0, 0)
            emu.hook(fill_rect, lambda e: filled.append(
                (struct.unpack("<hhHH", bytes(e.uc.mem_read(e.arg(1), 8))), e.arg(2))) or 0, 0)
            dst = bytes(rnd.getrandbits(8) if i % 4 != 3 else 255 for i in range(w * h * 4))
            d, dpx = _surface(emu, w, h, False, False, dst)
            graphics = emu.alloc(0x100)
            emu.write32(graphics + 0x30, d)
            emu.uc.mem_write(graphics + 0x38, struct.pack("<4i", 0, 0, w, h))
            rect = emu.alloc(0x10)
            x1, y1 = rnd.randint(-20, 100), rnd.randint(-20, 70)
            x2, y2 = x1 + rnd.randint(30, 150), y1 + rnd.randint(30, 120)
            emu.uc.mem_write(rect, struct.pack("<4i", x1, y1, x2, y2))
            red, green, blue = 0.2, 0.5, 0.9
            emu.call(fill, rect, bits(red), bits(green), bits(blue), bits(alpha), ecx=graphics, count=50_000_000)
            cx1, cy1, cx2, cy2 = max(x1, 0), max(y1, 0), min(x2, w), min(y2, h)
            color = [int(struct.unpack("<f", struct.pack("<f", v))[0] * 255.0) for v in (blue, green, red)]
            if alpha == 1.0:
                self.assertEqual(filled, [((cx1, cy1, cx2 - cx1, cy2 - cy1), color[2] << 16 | color[1] << 8 | color[0])])
                continue
            after = bytes(emu.uc.mem_read(dpx, w * h * 4))
            a = int(struct.unpack("<f", struct.pack("<f", alpha))[0] * 255.0 + 0.5)
            for k in range(w * h):
                px, py = k % w, k // w
                inside = cx1 <= px < cx2 and cy1 <= py < cy2
                for c in range(3):
                    want = (color[c] * a + dst[4 * k + c] * (255 - a)) / 255 if inside else dst[4 * k + c]
                    self.assertLessEqual(abs(want - after[4 * k + c]), 3, (seed, px, py, c))   # (its >> 8s)


# ---------------------------------------------------------------- the harness (MSVC)

# The shaders the DLLs include (scripts/build_ftfp_upscaled_art.ps1): entry, profile, header, file.
SHADERS = (("vs_quad", "vs_3_0", "vs", "upscaled_art"), ("fit_rows", "ps_3_0", "rows", "upscaled_art"),
           ("fit_columns", "ps_3_0", "columns", "upscaled_art"), ("vs_draw", "vs_3_0", "vs_draw", "upscaled_art"),
           ("draw_blend", "ps_3_0", "draw_blend", "upscaled_art"), ("draw_copy", "ps_3_0", "draw_copy", "upscaled_art"),
           ("center", "ps_3_0", "center", "upscaled_art"), ("decide", "ps_3_0", "decide", "upscaled_art"),
           ("apply", "ps_3_0", "apply", "upscaled_art"), ("ed_step1", "ps_3_0", "ed_step1", "sharp_picture"),
           ("ed_step2", "ps_3_0", "ed_step2", "sharp_picture"))


def build_harness(work: Path) -> Path:
    for entry, profile, header, source_file in SHADERS:
        result = subprocess.run([str(FXC), "/nologo", "/T", profile, "/E", entry, "/O3", "/Vn", f"g_ua_{entry}",
                                 "/Fh", str(work / f"upscaled_art_{header}.h"), str(COMMON / f"{source_file}.hlsl")],
                                capture_output=True, text=True)
        if result.returncode != 0:
            raise AssertionError(result.stdout + result.stderr)
    exe = work / "upscaled_art_harness.exe"
    um, ucrt = SDK / "Lib" / SDK_VERSION / "um" / "x86", SDK / "Lib" / SDK_VERSION / "ucrt" / "x86"
    args = [str(VS_TOOLS / "bin" / "Hostx64" / "x86" / "cl.exe"), "/nologo", "/O2", "/MT", "/W4", "/WX",
            "/D_CRT_SECURE_NO_WARNINGS", f"/Fo{work}\\", f"/Fe{exe}", f"/I{work}", f"/I{COMMON}",
            f"/I{VS_TOOLS / 'include'}", f"/I{SDK / 'Include' / SDK_VERSION / 'um'}",
            f"/I{SDK / 'Include' / SDK_VERSION / 'shared'}", f"/I{SDK / 'Include' / SDK_VERSION / 'ucrt'}",
            str(COMMON / "upscaled_art_harness.c"),
            "/link", f"/LIBPATH:{VS_TOOLS / 'lib' / 'x86'}", f"/LIBPATH:{um}", f"/LIBPATH:{ucrt}",
            "kernel32.lib", "user32.lib"]
    result = subprocess.run(args, capture_output=True, text=True, cwd=work)
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return exe


@unittest.skipUnless(TOOLS, "needs MSVC and the Windows SDK's fxc")
class TheHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.exe = build_harness(cls.work)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def run_harness(self, *args) -> str:
        result = subprocess.run([str(self.exe), *map(str, args)], capture_output=True, text=True, timeout=900)
        if result.returncode == 3:
            raise unittest.SkipTest("no Direct3D 9Ex device here: " + result.stdout.strip())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_no_block_is_ever_off_its_pixel(self) -> None:
        for seed in (1, 2, 3):
            out = self.run_harness("scenario", seed, 6)
            m = re.search(r"frames (\d+) off (\d+) art (\d+) of (\d+)", out)
            self.assertEqual(int(m.group(2)), 0, out)
            self.assertGreater(int(m.group(3)), int(m.group(4)) * 9 // 10, out)   # and most of it upscaled

    def test_many_scene_changes(self) -> None:
        # New pictures every frame: 60 frames is far past where the harness used to run out of memory (about 50).
        out = self.run_harness("scenario", 7, 60, "change")
        m = re.search(r"frames (\d+) off (\d+)", out)
        self.assertIsNotNone(m, out)
        self.assertEqual(int(m.group(2)), 0, out)

    def test_mirrored_draws_are_the_art_read_mirrored(self) -> None:
        # ua_drew (kit v8): each 4x pixel of a mirrored draw is its art's pixel, read the mirrored way.
        for flags in (0, 2, 4, 6):   # none, left-right, top-bottom, both
            out = self.run_harness("mirrored", flags)
            self.assertIn(f"mirrored {flags}: 0 of ", out)

    def test_art_stays_upscaled_under_a_tinting_fill(self) -> None:
        # ua_filled (kit v8): a night/haze fill over the whole screen is mirrored on the GPU; the art under it is the
        # art blended with the fill's color, not remade from the screen.
        for argb in ("66102040", "C0000000", "FF3060A0"):
            out = self.run_harness("filled", argb)
            self.assertIn(f"filled {argb.lower()}: 0 of ", out)

    def test_a_1024x768_game(self) -> None:
        # VV5 and VF2: a 4096x3072 picture, 32x32 tiles (ua_size).
        env = dict(os.environ, UA_SCREEN_1024="1")
        for kind in ("busy", "change"):
            result = subprocess.run([str(self.exe), "scenario", "3", "8", kind], capture_output=True, text=True,
                                    timeout=900, env=env)
            if result.returncode == 3:
                raise unittest.SkipTest("no Direct3D 9Ex device here: " + result.stdout.strip())
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            m = re.search(r"frames (\d+) off (\d+) art (\d+) of (\d+)", result.stdout)
            self.assertEqual(int(m.group(2)), 0, result.stdout)
            self.assertEqual(int(m.group(4)), 8 * 1024 * 768, result.stdout)

    def test_toned_skin_art(self) -> None:
        # Skin tones (kit v8): a sheet's art toned with its mask and tone table is accepted against the game's toned
        # picture, whole (VV's toned sheets) and a part (VF's toned copies, ua_toned), and refused against the untoned.
        out = self.run_harness("toned")
        self.assertIn("toned: whole 1 part 1 untoned 0", out)

    def test_compressed_art_is_never_wrong(self) -> None:
        # HDCompressed=1 (kit v8): art kept as DXT5/DXT1.  Not exact, but the GPU block check keeps every block right,
        # and nearly all of the picture is still art.
        env = dict(os.environ, UA_COMPRESSED="1")
        for args in (("scenario", "1", "6"), ("scenario", "7", "30", "change")):
            result = subprocess.run([str(self.exe), *args], capture_output=True, text=True, timeout=900, env=env)
            if result.returncode == 3:
                raise unittest.SkipTest("no Direct3D 9Ex device here: " + result.stdout.strip())
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            m = re.search(r"frames (\d+) off (\d+) art (\d+) of (\d+)", result.stdout)
            self.assertEqual(int(m.group(2)), 0, result.stdout)
            self.assertGreater(int(m.group(3)), int(m.group(4)) * 0.75, result.stdout)

    def test_the_art_check(self) -> None:
        w, h = 30, 20
        rnd = random.Random(4)
        orig = [0xFF000000 | rnd.getrandbits(24) for _ in range(w * h)]
        good = [orig[(y // 4) * w + x // 4] for y in range(4 * h) for x in range(4 * w)]
        tinted = [(p & 0xFF000000) | 0x0000FF for p in good]   # Blue Dead's sheet, say: another picture
        (self.work / "o.argb").write_bytes(struct.pack(f"<{w * h}I", *orig))
        for art, accepted in ((good, 1), (tinted, 0)):
            (self.work / "a.argb").write_bytes(struct.pack(f"<{16 * w * h}I", *art))
            out = self.run_harness("check", self.work / "o.argb", self.work / "a.argb", w, h)
            self.assertIn(f"accepted {accepted}", out)

    def test_the_fit_is_the_cpu_reference(self) -> None:
        for cw, ch, x, y, pw, ph in ((1024, 768, 0, 0, 1024, 768), (1920, 1080, 240, 0, 1440, 1080),
                                     (3840, 2880, 0, 0, 3840, 2880)):
            out = self.run_harness("show", cw, ch, x, y, pw, ph, self.work / "show.argb")
            m = re.search(r"worst (\d+) over (\d+)", out)
            self.assertLessEqual(int(m.group(1)), 2, out)


if __name__ == "__main__":
    unittest.main()
