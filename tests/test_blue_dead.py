"""Dead fish and brown/dead plant parts are colored blue ("Blue Dead Fish.dll", "Blue Dead Plants.dll").

Each DLL hooks one call in its game's image loader (the conversion of a loaded sheet to the drawing
format) and gives the surfaces of the dead sheets -- Fish Tycoon's *dead_Grid.png, Plant Tycoon's
*_dead.png -- a bright blue overlay (native/common/blue_dead.h). Run in Unicorn on the vanilla
executables: the loader's real last steps run with the DLL's hook in place, on real pixels of the
vanilla art, and the game's own fish draw (tests/fish_draw_emulator.py) shows a dead fish is drawn from
a dead sheet and a live one never. Skipped without Unicorn, the pinned MSVC toolset or the vanilla games.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

try:
    import store_emulator as E
    from unicorn import x86_const as X
except ImportError:          # Unicorn is not installed
    E = None

import build_release  # noqa: E402
import picture_image as pi  # noqa: E402
from ldw_paths import VANILLA_GAMES  # noqa: E402

SETTING = "blue_dead"
NAME = "Dead fish and brown/dead plant parts are colored blue"
GAMES = {
    "fish": dict(
        exe=VANILLA_GAMES / "Fish Tycoon" / "Fish Tycoon.exe", project="ftfp_blue_dead_fish",
        dll=ROOT / "assets" / "fish_tycoon_blue_dead" / "Blue Dead Fish.dll", name="Blue Dead Fish.dll",
        site=0x409CB6, stock=bytes.fromhex("e881090200"), convert=0x42A63C, free_surface=0x42A5E2,
        start=0x409CAB, stop=0x409CCD, dead=("FISH_adult_dead_Grid.png", "fish_teen_dead_grid.png",
                                            "FISH_DS_adult_dead_Grid.png"),
        live=("FISH_teen_Grid.png", "FISH_baby_Grid.png", "FISH_00_body_Grid.png", "dead_Grid"),
        sdl=1),
    "plant": dict(
        exe=VANILLA_GAMES / "Plant Tycoon" / "Plant Tycoon.exe", project="ftfp_blue_dead_plant",
        dll=ROOT / "assets" / "plant_tycoon_blue_dead" / "Blue Dead Plants.dll", name="Blue Dead Plants.dll",
        site=0x40A6E0, stock=bytes.fromhex("e85f400400"), convert=0x44E744, free_surface=0x44E66C,
        start=0x40A6D0, stop=0x40A6FE, dead=("Fern_dead.png", "oak tree_DEAD.PNG", "Test Plant Parts_dead.png"),
        live=("Fern.png", "Fern_mask.png", "dead.png", "Flowers56x56_Grid.png"), sdl=2),
}
ALLOC_FORMAT, FREE_FORMAT = 0x44E726, 0x44E720            # Plant's loader, around the conversion


def mix(c: int, blue: int) -> int:
    """native/common/blue_dead.h: two thirds of the way to the blue (170 of 256)."""
    return (c * 86 + blue * 170 + 128) >> 8


def tint_rgba(data: bytes) -> bytes:
    """The overlay on straight RGBA pixels: a pixel with alpha 0 stays, the rest move to blue."""
    out = bytearray(data)
    for i in range(0, len(out), 4):
        if out[i + 3]:
            out[i], out[i + 1], out[i + 2] = mix(out[i], 0), mix(out[i + 1], 110), mix(out[i + 2], 255)
    return bytes(out)


def argb(rgba: bytes) -> bytes:
    """RGBA bytes as the little-endian 0xAARRGGBB words of the games' drawing format."""
    out = bytearray()
    for i in range(0, len(rgba), 4):
        out += struct.pack("<I", (rgba[i + 3] << 24) | (rgba[i] << 16) | (rgba[i + 1] << 8) | rgba[i + 2])
    return bytes(out)


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


def vanilla_sheet(game: str, name: str, rows: int = 40) -> pi.Image | None:
    """The top rows of a real sheet from the vanilla game (Fish Tycoon's are in Assets\\ft.dat)."""
    folder = VANILLA_GAMES / ("Fish Tycoon" if game == "fish" else "Plant Tycoon")
    path = folder / "Images" / name
    if path.is_file():
        data = path.read_bytes()
    else:
        archive = zipfile.ZipFile(folder / "Assets" / "ft.dat")
        names = {n.casefold(): n for n in archive.namelist()}
        data = archive.read(names[name.casefold()])
    image = pi.decode_png(data)
    return image.sub(0, 0, image.width, min(rows, image.height))


class SettingTests(unittest.TestCase):
    def test_the_setting_is_an_off_by_default_loader_tail_in_each_game(self) -> None:
        import fish_patcher
        import tycoon_fix_patcher_gui as gui
        for game, g in GAMES.items():
            with self.subTest(game=game):
                m = manifest(game)
                setting = next(s for s in m["settings"] if s["id"] == SETTING)
                self.assertEqual(setting["name"], NAME)
                self.assertEqual(setting["summary"], "Clearly denotes dead fish and plants with a bright blue overlay.")
                self.assertFalse(setting["default"])
                self.assertEqual(setting["companion"]["loader_tail"], g["name"])
                entry = setting["companion"]["files"][0]
                data = g["dll"].read_bytes()
                self.assertEqual(entry["size"], len(data))
                self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest().upper())
                self.assertIn(SETTING, fish_patcher.loader_tail_dlls(m, {SETTING}))
                self.assertNotIn(SETTING, fish_patcher.pin_settings(m, {SETTING, "fix_vanilla_bugs"}))
                self.assertNotIn(SETTING, gui.preset_selection("default_patches", game))
                self.assertIn(SETTING, gui.preset_selection("select_all", game))
                # Owner's Defaults ticks everything but OWNERS_DEFAULTS_OFF, which is left as it was
                self.assertNotIn(SETTING, gui.OWNERS_DEFAULTS_OFF)
                self.assertIn(SETTING, gui.preset_selection("owners_defaults", game))

    def test_the_release_includes_the_dlls(self) -> None:
        files = build_release.bundled_asset_files()
        self.assertIn("assets/fish_tycoon_blue_dead/Blue Dead Fish.dll", files)
        self.assertIn("assets/plant_tycoon_blue_dead/Blue Dead Plants.dll", files)


def needs(game: str):
    g = GAMES[game]
    ready = E is not None and E.toolchain_ready() and g["exe"].is_file()
    return unittest.skipUnless(ready, "needs Unicorn, the pinned MSVC toolset and the vanilla executable")


class Harness:
    """The loader's last steps, run for real: from the point that converts the loaded surface (esi/edi
    hold it) to the point after the game stored the result and freed the loaded one."""

    def __init__(self, game: str, tmp: Path) -> None:
        self.game, self.g = game, GAMES[game]
        self.exe = self.g["exe"]
        self.dll, self.symbols = E.build_with_map(self.g["project"], self.g["dll"], tmp)

    def emulator(self, stock: bytes | None = None):
        emu = E.Emulator(self.exe, self.dll, self.symbols)
        emu.uc.mem_map(0, 0x1000)             # fs:[0] for __try's SEH frame
        emu.protects, emu.logs = [], []

        def protect(e) -> int:
            emu.protects.append((e.arg(0), e.arg(1), e.arg(2)))
            e.write32(e.arg(3), 0x20)
            return 1

        def module_name(e) -> int:
            path = f"C:\\Game\\{self.game} Fix Patcher DLLs\\{self.g['name']}"
            e.uc.mem_write(e.arg(1), path.encode("utf-16-le") + b"\0\0")
            return len(path)

        def write_file(e) -> int:
            emu.logs.append(bytes(e.uc.mem_read(e.arg(1), e.arg(2))).decode("latin-1"))
            return 1

        emu.hook_import("VirtualProtect", protect, 16)
        emu.hook_import("FlushInstructionCache", lambda e: 1, 12)
        emu.hook_import("GetCurrentProcess", lambda e: 0xFFFFFFFF, 0)
        emu.hook_import("GetModuleFileNameW", module_name, 12)
        emu.hook_import("CreateFileW", lambda e: 5, 28)
        emu.hook_import("WriteFile", write_file, 20)
        emu.hook_import("CloseHandle", lambda e: 1, 4)
        if stock is not None:
            emu.uc.mem_write(self.g["site"], stock)
        return emu

    def install(self, emu) -> int:
        return emu.call(emu.sym("_FtfpStartup@0"))

    def surface(self, emu, rgba: bytes, width: int, height: int, *, flags: int = 0, bpp: int = 32) -> int:
        """An SDL surface (SDL 1.2's for Fish Tycoon, SDL 2's for Plant Tycoon) of 0xAARRGGBB pixels."""
        pixels = emu.alloc(len(rgba))
        emu.uc.mem_write(pixels, argb(rgba))
        fmt, surface = emu.alloc(0x40), emu.alloc(0x40)
        masks = struct.pack("<4I", 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
        if self.g["sdl"] == 1:
            emu.uc.mem_write(fmt + 4, bytes([bpp, bpp // 8]))
            emu.uc.mem_write(fmt + 0x10, masks)
        else:
            emu.uc.mem_write(fmt + 8, bytes([bpp, bpp // 8]))
            emu.uc.mem_write(fmt + 0x0C, masks)
        emu.write32(surface, flags)
        emu.write32(surface + 4, fmt)
        emu.write32(surface + 8, width)
        emu.write32(surface + 12, height)
        emu.write32(surface + 0x10, width * 4)
        emu.write32(surface + 0x14, pixels)
        return surface

    def load(self, emu, name: str, rgba: bytes, width: int, height: int, **options) -> tuple[bytes, int, list]:
        """Run the loader's tail for a sheet called `name`: (the pixels of the surface the game kept,
        that surface, the surfaces the game freed)."""
        g = self.g
        loaded = self.surface(emu, rgba, width, height)
        converted = self.surface(emu, rgba, width, height, **options)
        owner = emu.alloc(16)
        emu.uc.mem_write(owner + 4, b"\x01")                   # a PNG
        freed = []
        emu.hook(g["convert"], lambda e: converted if e.arg(0) == loaded else 0, 0)
        emu.hook(g["free_surface"], lambda e: freed.append(e.arg(0)) or 0, 0)
        emu.hook(ALLOC_FORMAT, lambda e: emu.alloc(0x40), 0)
        emu.hook(FREE_FORMAT, lambda e: 0, 0)
        esp = E.STACK + E.STACK_SIZE - 0x1000
        emu.write32(esp + 0x10, emu.text(name))
        emu.write32(esp + 0x14, owner)
        emu.uc.reg_write(X.UC_X86_REG_ESP, esp)
        emu.uc.reg_write(X.UC_X86_REG_EDI, loaded)
        emu.uc.reg_write(X.UC_X86_REG_ESI, loaded)
        emu.uc.emu_start(g["start"], g["stop"], count=20_000_000)
        self.test_owner = owner
        pixels = bytes(emu.uc.mem_read(emu.read32(converted + 0x14), width * height * 4))
        return pixels, converted, freed


class LoaderTests:
    game = ""
    harness: Harness

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.harness = Harness(cls.game, Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    @property
    def g(self) -> dict:
        return GAMES[self.game]

    def sheet(self, name: str) -> pi.Image:
        return vanilla_sheet(self.game, name)

    def test_the_vanilla_executable_holds_the_stock_call(self) -> None:
        data = self.g["exe"].read_bytes()
        base, _size, sections, _imports = E.pe_image(data)
        rva, raw, _raw_size = sections[0]
        at = raw + self.g["site"] - base - rva
        self.assertEqual(data[at:at + 5], self.g["stock"])
        # the call goes to the game's conversion thunk (a jmp through the import table)
        target = (self.g["site"] + 5 + struct.unpack("<i", self.g["stock"][1:])[0])
        self.assertEqual(target, self.g["convert"])
        t = raw + target - base - rva
        self.assertEqual(data[t:t + 2], b"\xff\x25")

    def test_it_installs_and_logs_installed(self) -> None:
        h = self.harness
        emu = h.emulator()
        self.assertEqual(h.install(emu), 1)
        self.assertEqual(emu.call(emu.sym("_FtfpBlueDeadInstalled@0")), 1)
        self.assertEqual(emu.logs, ["Blue Dead: installed\r\n"])
        site = self.g["site"]
        self.assertEqual(emu.protects, [(site, 5, 0x40), (site, 5, 0x20)])
        self.assertNotEqual(bytes(emu.uc.mem_read(site, 5)), self.g["stock"])

    def test_it_writes_nothing_when_the_code_is_not_stock(self) -> None:
        h = self.harness
        other = bytearray(self.g["stock"])
        other[2] ^= 1
        emu = h.emulator(bytes(other))
        self.assertEqual(h.install(emu), 0)
        self.assertEqual(bytes(emu.uc.mem_read(self.g["site"], 5)), bytes(other))
        self.assertEqual(emu.protects, [])
        self.assertTrue(emu.logs[0].startswith("Blue Dead: not installed ("), emu.logs)

    def test_dead_sheets_get_the_overlay_and_keep_their_shape(self) -> None:
        h = self.harness
        for name in self.g["dead"]:
            with self.subTest(name=name):
                real = {"fish": "FISH_adult_dead_Grid.png", "plant": "Fern_dead.png"}[self.game]
                image = self.sheet(real)
                emu = h.emulator()
                self.assertEqual(h.install(emu), 1)
                pixels, converted, freed = h.load(emu, name, bytes(image.data), image.width, image.height)
                want = argb(tint_rgba(bytes(image.data)))
                self.assertEqual(pixels, want)
                # alpha follows the sprite: every pixel's alpha is the sheet's own, transparent ones untouched
                stock = argb(bytes(image.data))
                self.assertTrue(any(p != s for p, s in zip(pixels, stock)))
                for i in range(0, len(pixels), 4):
                    self.assertEqual(pixels[i + 3], stock[i + 3])
                    if stock[i + 3] == 0:
                        self.assertEqual(pixels[i:i + 4], stock[i:i + 4])
                # the game's own steps still ran: it kept the converted surface and freed the loaded one
                self.assertEqual(emu.read32(h.test_owner), converted)
                self.assertEqual(len(freed), 1)

    def test_a_pixel_is_blue_and_keeps_some_of_its_colour(self) -> None:
        """A brown leaf pixel and a grey fish pixel, opaque: bright blue, still shaded by the original."""
        h = self.harness
        emu = h.emulator()
        self.assertEqual(h.install(emu), 1)
        rgba = bytes([120, 80, 40, 255, 140, 140, 140, 255, 10, 20, 30, 0, 200, 200, 200, 128])
        name = self.g["dead"][0]
        pixels, _c, _f = h.load(emu, name, rgba, 4, 1)
        self.assertEqual(pixels, argb(tint_rgba(rgba)))
        px = [struct.unpack_from("<I", pixels, 4 * i)[0] for i in range(4)]
        for p in (px[0], px[1], px[3]):
            r, g, b = (p >> 16) & 255, (p >> 8) & 255, p & 255
            self.assertGreater(b, 150)
            self.assertGreater(b, g + 40)
            self.assertGreater(g, r)
        self.assertEqual(px[3] >> 24, 128)
        self.assertEqual(px[2], struct.unpack_from("<I", argb(rgba), 8)[0], "alpha 0 stays as it was")

    def test_other_sheets_are_byte_identical_to_stock(self) -> None:
        h = self.harness
        real = {"fish": "FISH_teen_Grid.png", "plant": "Fern.png"}[self.game]
        image = self.sheet(real)
        for name in self.g["live"]:
            with self.subTest(name=name):
                emu = h.emulator()
                self.assertEqual(h.install(emu), 1)
                pixels, _c, freed = h.load(emu, name, bytes(image.data), image.width, image.height)
                self.assertEqual(pixels, argb(bytes(image.data)))
                self.assertEqual(len(freed), 1)

    def test_setting_off_is_the_stock_code(self) -> None:
        """Without the DLL's hook the stock call runs and a dead sheet is not touched."""
        h = self.harness
        image = self.sheet({"fish": "FISH_adult_dead_Grid.png", "plant": "Fern_dead.png"}[self.game])
        emu = h.emulator()
        pixels, _c, _f = h.load(emu, self.g["dead"][0], bytes(image.data), image.width, image.height)
        self.assertEqual(pixels, argb(bytes(image.data)))

    def test_odd_surfaces_are_left_alone(self) -> None:
        h = self.harness
        image = self.sheet({"fish": "FISH_adult_dead_Grid.png", "plant": "Fern_dead.png"}[self.game])
        emu = h.emulator()
        self.assertEqual(h.install(emu), 1)
        rle = 0x4000 if self.game == "fish" else 0x2
        pixels, _c, _f = h.load(emu, self.g["dead"][0], bytes(image.data), image.width, image.height, flags=rle)
        self.assertEqual(pixels, argb(bytes(image.data)))
        pixels, _c, _f = h.load(emu, self.g["dead"][0], bytes(image.data), image.width, image.height, bpp=16)
        self.assertEqual(pixels, argb(bytes(image.data)))


@needs("fish")
class FishLoaderTests(LoaderTests, unittest.TestCase):
    game = "fish"

    def test_the_dead_sheets_of_the_vanilla_game_are_the_ones_matched(self) -> None:
        archive = zipfile.ZipFile(VANILLA_GAMES / "Fish Tycoon" / "Assets" / "ft.dat")
        names = [n for n in archive.namelist() if n.lower().endswith(".png") and "/" not in n and not n.startswith("._")]
        dead = sorted(n for n in names if n.lower().endswith("dead_grid.png"))
        self.assertEqual(dead, ["fish_adult_dead_grid.png", "fish_teen_dead_grid.png"])

    def test_a_dead_fish_is_drawn_from_a_dead_sheet_and_a_live_one_never(self) -> None:
        """The game's own fish draw (0x4145F0) in Unicorn: which sheets each fish is drawn from."""
        import fish_draw_emulator as fde
        if not fde.available():
            self.skipTest("needs the vanilla Fish Tycoon")
        from test_pictures_fish import ArtSizes
        emu = fde.FishDrawEmulator({})
        emu.sizes = ArtSizes(emu)

        def sheets(rec, stage, mode=1) -> list[str]:
            return [emu.table_entry(b.sprite)[0] for b in emu.draw(rec, 1000, 1000, mode, 0, 0, stage)]

        for body in (0, 5, 12, 20):
            for stage, age in ((0, 30), (1, 12), (2, 3)):
                dead = sheets(emu.fish_record(body=body, fin=3, age=age, health=0), stage)
                live = sheets(emu.fish_record(body=body, fin=3, age=age, health=60), stage)
                self.assertTrue(dead, (body, stage))
                self.assertTrue(all(n.lower().endswith("dead_grid.png") for n in dead), dead)
                self.assertTrue(live)
                self.assertFalse(any(n.lower().endswith("dead_grid.png") for n in live), live)


@needs("plant")
class PlantLoaderTests(LoaderTests, unittest.TestCase):
    game = "plant"

    def test_the_dead_sheets_of_the_vanilla_game_are_the_foliages_brown_pictures(self) -> None:
        images = sorted(p.name for p in (VANILLA_GAMES / "Plant Tycoon" / "Images").iterdir())
        dead = [n for n in images if n.lower().endswith("_dead.png")]
        self.assertGreaterEqual(len(dead), 20)
        for n in dead:      # each is the brown version of a living foliage sheet, which is never matched
            self.assertIn(n[:-len("_dead.png")] + ".png", images)
            self.assertIn(n[:-len("_dead.png")] + "_mask.png", images)
        living = [n for n in images if not n.lower().endswith("_dead.png")]
        self.assertFalse(any(n.lower().endswith("_dead.png") for n in living))


if __name__ == "__main__":
    unittest.main()
