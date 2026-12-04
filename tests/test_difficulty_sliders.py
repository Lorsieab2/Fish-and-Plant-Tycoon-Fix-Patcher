"""The Difficulty Sliders (src/difficulty_sliders.py; "Difficulty Sliders.dll", native/ftfp_fish_sliders and
native/ftfp_plant_sliders).

  * the settings: one row per slider, a loader tail, off by default, ticked by Select All Patches and Owner's
    Defaults (at 1x), no executable pin; the release ships both DLLs;
  * the numbers: 0.1-10 in tenths, the -10..10 label, the track, the ini the patcher writes, the GUI's round trip;
  * in Unicorn, each hooked block of the game against the same block unpatched: at 1x exactly the stock result,
    at 0.1x, 2x and 10x the scaled one, clamped. Skipped without Unicorn, the MSVC toolset or the games.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

try:
    import store_emulator as E
    from unicorn import UC_HOOK_CODE
    from unicorn import x86_const as X
except ImportError:          # Unicorn is not installed
    E = None

from ldw_paths import VANILLA_GAMES  # noqa: E402

import build_release  # noqa: E402
import difficulty_sliders as sliders  # noqa: E402
import fish_patcher  # noqa: E402
import tycoon_fix_patcher as combined  # noqa: E402

DLLS = {"fish": ROOT / "assets" / "fish_tycoon_sliders" / "Difficulty Sliders.dll",
        "plant": ROOT / "assets" / "plant_tycoon_sliders" / "Difficulty Sliders.dll"}
EXES = {"fish": VANILLA_GAMES / "Fish Tycoon" / "Fish Tycoon.exe",
        "plant": VANILLA_GAMES / "Plant Tycoon" / "Plant Tycoon.exe"}
PROJECTS = {"fish": "ftfp_fish_sliders", "plant": "ftfp_plant_sliders"}
INSTALLED = {"fish": "_FtfpFishSlidersInstalled@0", "plant": "_FtfpPlantSlidersInstalled@0"}
INT_MAX = 0x7FFFFFFF


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


def s32(v: int) -> int:
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def store_price(price: int, tenths: int) -> int:
    """ds_store_price: rounded down, at least $1, $0 stays $0."""
    if tenths == 10 or price <= 0:
        return price
    return min(INT_MAX, max(1, price * tenths // 10))


class SettingTests(unittest.TestCase):
    def test_each_slider_is_a_loader_tail_row_off_by_default(self) -> None:
        import tycoon_fix_patcher_gui as gui
        for game in ("fish", "plant"):
            m = manifest(game)
            settings = {s["id"]: s for s in m["settings"]}
            data = DLLS[game].read_bytes()
            for slider in sliders.game_sliders(game):
                with self.subTest(slider=slider.setting_id):
                    s = settings[slider.setting_id]
                    self.assertEqual(s["name"], slider.name)
                    self.assertFalse(s["default"])
                    self.assertEqual(s["companion"]["loader_tail"], "Difficulty Sliders.dll")
                    entry = s["companion"]["files"][0]
                    self.assertEqual(entry["size"], len(data))
                    self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest().upper())
                    self.assertNotIn(slider.setting_id, fish_patcher.pin_settings(m, {slider.setting_id}))
                    for preset in ("select_all", "owners_defaults"):
                        self.assertIn(slider.setting_id, gui.preset_selection(preset, game))
                    self.assertNotIn(slider.setting_id, gui.preset_selection("default_patches", game))
                    self.assertIn("slider:" + slider.setting_id, gui.PATCH_HELP)

    def test_the_release_includes_the_dlls(self) -> None:
        files = build_release.bundled_asset_files()
        self.assertIn("assets/fish_tycoon_sliders/Difficulty Sliders.dll", files)
        self.assertIn("assets/plant_tycoon_sliders/Difficulty Sliders.dll", files)


class NumberTests(unittest.TestCase):
    def test_range_and_labels(self) -> None:
        self.assertEqual(sliders.clamp(0), 0.1)
        self.assertEqual(sliders.clamp(500), 10)
        self.assertEqual(sliders.clamp(1.25), 1.2)
        self.assertEqual(sliders.saved_value("x"), 1)
        self.assertEqual(sliders.multiplier_label(0.5), "-2")
        self.assertEqual(sliders.multiplier_label(0.1), "-10")
        self.assertEqual(sliders.multiplier_label(2), "2")
        self.assertEqual(sliders.typed_value("-2"), 0.5)
        self.assertEqual(sliders.typed_value("0.5"), 0.5)
        self.assertEqual(sliders.typed_value("99"), 10)
        self.assertIsNone(sliders.typed_value("abc"))
        self.assertEqual(sliders.slider_position(1), sliders.SLIDER_STEPS // 2)
        self.assertEqual(sliders.slider_value(0), 0.1)
        self.assertEqual(sliders.slider_value(sliders.SLIDER_STEPS), 10)
        for tenths in range(1, 101):
            value = sliders.multiplier_number(tenths)
            self.assertEqual(sliders.slider_value(sliders.slider_position(value)), value)

    def test_the_ini_holds_only_the_ticked_sliders(self) -> None:
        text = sliders.ini_text("fish", {"slider_fish_sickness", "slider_fish_hunger", "ds_fish"},
                                {"slider_fish_sickness": 0.5, "slider_fish_hunger": 20})
        self.assertIn("[Sliders]\r\nSickness=0.5\r\nHunger=10\r\n", text)
        self.assertNotIn("SalePrices", text)
        self.assertIsNone(sliders.ini_text("plant", {"slider_fish_sickness"}, {}))
        self.assertIn("Thirst=1\r\n", sliders.ini_text("plant", {"slider_plant_thirst"}, None))

    def test_the_command_line(self) -> None:
        self.assertEqual(combined.slider_arguments(["slider_plant_thirst=2.5"]), {"slider_plant_thirst": 2.5})
        for bad in ("slider_plant_thirst=11", "nope=2", "slider_plant_thirst=0.05"):
            with self.assertRaises(SystemExit):
                combined.slider_arguments([bad])


class GuiTests(unittest.TestCase):
    def test_settings_window_round_trip(self) -> None:
        import tkinter
        import tycoon_fix_patcher_gui as gui
        try:
            tkinter.Tk().destroy()
        except tkinter.TclError as exc:
            self.skipTest(f"no display for Tk: {exc}")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(gui, "SETTINGS_PATH", Path(tmp) / "s.json"):
            app = gui.App()
            try:
                app.withdraw()
                window = app.open_slider_settings("slider_fish_sickness")
                window.box.delete(0, "end")
                window.box.insert(0, "-2")
                window.commit()
                self.assertEqual(app.slider_number("slider_fish_sickness"), 0.5)
                self.assertEqual(window.box.get(), "-2")
                window.scale.set(sliders.SLIDER_STEPS)
                window.scale.update()
                app.slider_values["slider_plant_thirst"] = 3
                app._save_settings()
                saved = json.loads(gui.SETTINGS_PATH.read_text(encoding="utf-8"))["difficulty_sliders"]
                self.assertEqual(saved["slider_plant_thirst"], 3)
                app._apply_preset("owners_defaults")
                self.assertEqual(app.slider_number("slider_plant_thirst"), 1)
                self.assertTrue(app.patch_vars["plant"]["slider_plant_thirst"].get())
            finally:
                app.destroy()
            app = gui.App()
            try:
                app.withdraw()
                app.slider_values["slider_fish_hunger"] = 0.3
                app._save_settings()
            finally:
                app.destroy()
            app = gui.App()
            try:
                app.withdraw()
                self.assertEqual(app.slider_number("slider_fish_hunger"), 0.3)
                for game in ("fish", "plant"):
                    app.path_vars[game]["vanilla"].set("C:\\game")
                    app.path_vars[game]["output"].set("C:\\out")
                configs = app._configs(True)
                self.assertEqual(configs["fish"]["sliders"]["slider_fish_hunger"], 0.3)
                self.assertNotIn("slider_fish_hunger", configs["plant"]["sliders"])
            finally:
                app.destroy()


def needs(game: str):
    ready = E is not None and E.toolchain_ready() and EXES[game].is_file()
    return unittest.skipUnless(ready, "needs Unicorn, the pinned MSVC toolset and the vanilla game")


class SliderEmulation:
    game = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dll, cls.symbols = E.build_with_map(PROJECTS[cls.game], DLLS[cls.game], Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def emulator(self, ini: str | None, stock: dict[int, bytes] | None = None):
        """The game with the DLL mapped; FtfpStartup run with `ini` as "Difficulty Sliders.ini" (None: no DLL
        started, the stock game)."""
        emu = E.Emulator(EXES[self.game], self.dll, self.symbols)
        emu.uc.mem_map(0, 0x1000)             # fs:[0] for __try's SEH frame
        emu.logs, emu.protects = [], []
        handles = {}

        def protect(e) -> int:
            emu.protects.append((e.arg(0), e.arg(1)))
            e.write32(e.arg(3), 0x20)
            return 1

        def module_name(e) -> int:
            path = "C:\\Game\\Patcher DLLs\\Difficulty Sliders.dll"
            e.uc.mem_write(e.arg(1), path.encode("utf-16-le") + b"\0\0")
            return len(path)

        def create(e) -> int:
            name = e.wstring(e.arg(0))
            if name.endswith(".ini"):
                if ini is None:
                    return 0xFFFFFFFF
                handles[7] = ini.encode("ascii")
                return 7
            return 5

        def read(e) -> int:
            data = handles.get(e.arg(0), b"")[: e.arg(2)]
            e.uc.mem_write(e.arg(1), data)
            e.write32(e.arg(3), len(data))
            return 1

        def write(e) -> int:
            emu.logs.append(bytes(e.uc.mem_read(e.arg(1), e.arg(2))).decode("latin-1"))
            return 1

        emu.hook_import("VirtualProtect", protect, 16)
        emu.hook_import("FlushInstructionCache", lambda e: 1, 12)
        emu.hook_import("GetCurrentProcess", lambda e: 0xFFFFFFFF, 0)
        emu.hook_import("GetTickCount", lambda e: 0, 0)
        emu.hook_import("GetModuleFileNameW", module_name, 12)
        emu.hook_import("CreateFileW", create, 28)
        emu.hook_import("ReadFile", read, 20)
        emu.hook_import("WriteFile", write, 20)
        emu.hook_import("CloseHandle", lambda e: 1, 4)
        for va, data in (stock or {}).items():
            emu.uc.mem_write(va, data)
        if ini is not None:
            emu.installed = emu.call(emu.sym("_FtfpStartup@0"))
        return emu

    def state(self, emu, size: int):
        """One game state per emulator, cleared each time (the emulator's heap is small)."""
        if getattr(emu, "state_block", None) is None:
            emu.state_block = emu.alloc(size)
        emu.uc.mem_write(emu.state_block, bytes(size))
        return emu.state_block

    def slider_emulator(self, key: str, value: str):
        emu = self.emulator(f"[Sliders]\r\n{key}={value}\r\n")
        self.assertEqual(emu.installed, 1, emu.logs)
        return emu

    def run_block(self, emu, start: int, stops, **regs) -> int:
        """Run the game's code from `start` until it reaches one of `stops`; returns where it stopped."""
        stops = set(stops)
        reached = []

        def stop(uc, address, _size, _data) -> None:
            if address in stops:
                reached.append(address)
                uc.emu_stop()

        handle = emu.uc.hook_add(UC_HOOK_CODE, stop)
        try:
            esp = E.STACK + E.STACK_SIZE - 0x1000
            emu.uc.reg_write(X.UC_X86_REG_ESP, regs.pop("esp", esp))
            for name, value in regs.items():
                emu.uc.reg_write(getattr(X, f"UC_X86_REG_{name.upper()}"), value & 0xFFFFFFFF)
            emu.uc.emu_start(start, 0, count=20000)
        finally:
            emu.uc.hook_del(handle)
        self.assertEqual(len(reached), 1, f"from 0x{start:X}: never reached {sorted(map(hex, stops))}")
        return reached[0]

    def reg(self, emu, name: str) -> int:
        return emu.uc.reg_read(getattr(X, f"UC_X86_REG_{name.upper()}"))

    def next_roll(self, emu) -> int:
        """The DLL's next own roll of 0-9 (its LCG, read from its memory)."""
        seed = emu.read32(emu.sym("_ds_seed"))
        return (((seed * 1664525 + 1013904223) & 0xFFFFFFFF) >> 16) % 10

    def spread(self, emu, amount: int, tenths: int) -> int:
        """ds_scale_spread for the DLL's next roll."""
        if tenths == 10:
            return amount
        m = abs(amount) * tenths
        whole = m // 10 + (1 if m % 10 and self.next_roll(emu) < m % 10 else 0)
        return -whole if amount < 0 else whole

    def chance(self, emu, roll: int, x: int, tenths: int) -> bool:
        if tenths == 10:
            return roll < x
        return roll * 10 + self.next_roll(emu) < x * tenths


TENTHS = {"0.1": 1, "1": 10, "2": 20, "10": 100, "0.5": 5, "1.5": 15}


@needs("fish")
class FishSliderTests(SliderEmulation, unittest.TestCase):
    game = "fish"

    def test_install_log_and_refusal(self) -> None:
        emu = self.slider_emulator("SalePrices", "2")
        self.assertEqual(emu.logs, ["Difficulty Sliders: installed (Sale Prices 2x)\r\n"])
        self.assertEqual(emu.call(emu.sym(INSTALLED["fish"])), 1)
        emu = self.emulator("[Sliders]\r\nSalePrices=2\r\nGrowthSpeed=0.5\r\nSickness=10\r\nHunger=1\r\n")
        self.assertEqual(emu.installed, 1)
        self.assertEqual(emu.logs, ["Difficulty Sliders: installed (Sale Prices 2x, Growth Speed 0.5x, "
                                    "Sickness 10x, Hunger 1x)\r\n"])
        self.assertEqual(len(emu.protects), 16)               # 8 sites, unlocked and locked again
        emu = self.emulator("[Sliders]\r\nSickness=11\r\nHunger=abc\r\n")
        self.assertEqual(emu.installed, 0)
        self.assertEqual(emu.logs, ["Difficulty Sliders: nothing to install (no slider is ticked)\r\n"])
        other = bytearray(E.Emulator(EXES["fish"], None, {}).uc.mem_read(0x41E2A8, 6))
        other[0] ^= 1
        emu = self.emulator("[Sliders]\r\nSalePrices=2\r\nSickness=2\r\n", stock={0x41E2A8: bytes(other)})
        self.assertEqual(emu.installed, 0)
        self.assertEqual(emu.protects, [])
        self.assertEqual(emu.logs, ["Difficulty Sliders: not installed (0x0041E2A8 is not the stock code)\r\n"])
        self.assertNotEqual(bytes(emu.uc.mem_read(0x424044, 10))[0], 0xE9)

    def sale(self, emu, money: int, price: int, earned: int) -> tuple[int, int]:
        state = self.state(emu, 0x20000)
        emu.write32(state + 0x14B60, price)
        emu.write32(state + 0x20, money)
        self.run_block(emu, 0x424044, {0x42404E}, edx=state, ecx=0)
        emu.write32(state + 0x38C, earned)
        self.run_block(emu, 0x42406D, {0x42407A}, edx=state, eax=0)
        return s32(emu.read32(state + 0x20)), s32(emu.read32(state + 0x38C))

    def test_sale_prices(self) -> None:
        stock = self.emulator(None)
        cases = [(100, 47, 1000), (0, 379, 0), (INT_MAX - 10, 379, INT_MAX - 5), (5, 0, 5), (12345, 1, 9)]
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("SalePrices", text)
            for money, price, earned in cases:
                with self.subTest(n=text, money=money, price=price):
                    got = self.sale(emu, money, price, earned)
                    if tenths == 10:
                        self.assertEqual(got, self.sale(stock, money, price, earned))
                    else:
                        scaled = price * tenths // 10
                        self.assertEqual(got, (min(INT_MAX, money + scaled), min(INT_MAX, earned + scaled)))

    def growth(self, emu, banked: int, speed: int) -> tuple[int, int]:
        state = self.state(emu, 0x20000)
        scene = emu.alloc(0x100)
        emu.write32(scene + 0x34, state)
        emu.write32(state + 0x1E168, speed)
        edi = 0x288 * 3
        emu.write32(state + edi + 0x394, banked)
        self.run_block(emu, 0x41FFE9, {0x420005}, esi=scene, edi=edi)
        steps = self.reg(emu, "eax")
        self.run_block(emu, 0x42006C, {0x420082}, ecx=state, ebx=steps, edi=edi)
        return steps, s32(self.reg(emu, "edx"))

    def test_growth_speed(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("GrowthSpeed", text)
            for banked in (0, 299, 300, 601, 25200, 259200, 14400):
                for speed in (5, 10, 15, 9999):
                    with self.subTest(n=text, banked=banked, speed=speed):
                        got = self.growth(emu, banked, speed)
                        if tenths == 10:
                            self.assertEqual(got, self.growth(stock, banked, speed))
                        else:
                            step = speed * 600 // tenths
                            self.assertEqual(got, (banked // step, -(banked // step) * step))

    def sick(self, emu, roll: int, x: int) -> bool:
        esp = E.STACK + E.STACK_SIZE - 0x1000
        emu.write32(esp + 0x10, roll)
        return self.run_block(emu, 0x41E2A8, {0x41E2AE, 0x41E2BE}, esp=esp, esi=x) == 0x41E2AE

    def test_sickness(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("Sickness", text)
            for x in (0, 1, 3, 30, 45, 2000, 9999):
                for roll in (0, 1, 2, 5, 29, 30, 59, 89, 450, 9998, 9999):
                    with self.subTest(n=text, x=x, roll=roll):
                        expect = self.chance(emu, roll, x, tenths) if tenths != 10 else self.sick(stock, roll, x)
                        self.assertEqual(self.sick(emu, roll, x), expect)

    def hunger(self, emu, site: int, food: int) -> int:
        state = self.state(emu, 0x20000)
        scene = emu.alloc(0x100)
        emu.write32(scene + 0x34, state)
        edi = 0x288 * 2
        emu.write32(state + edi + 0x3D4, food)
        stop = self.run_block(emu, site, {0x42055B}, esi=scene, edi=edi)
        self.assertEqual(stop, 0x42055B)
        return s32(emu.read32(state + edi + 0x3D4))

    def test_hunger(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("Hunger", text)
            for site in (0x420527, 0x420542, 0x42054E):
                for food in (100, 50, 3, 0):
                    with self.subTest(n=text, site=hex(site), food=food):
                        if tenths == 10:
                            expect = self.hunger(stock, site, food)
                        else:
                            expect = food - self.spread(emu, 1, tenths)
                        self.assertEqual(self.hunger(emu, site, food), expect)

    def test_hunger_on_average(self) -> None:
        emu = self.slider_emulator("Hunger", "0.3")
        lost = sum(100 - self.hunger(emu, 0x42054E, 100) for _ in range(1000))
        self.assertTrue(250 <= lost <= 350, lost)

    # ------------------------------------------------------------ store prices
    STORE_SITES = (  # (site, stop, price register, base register, field changed, sign; None: no field)
        (0x427557, 0x42755D, "edx", "ecx", 0x38C, -1), (0x427564, 0x42756B, "eax", "ecx", 0x24, +1),
        (0x427B87, 0x427B8D, "edx", "eax", 0x38C, -1), (0x427B94, 0x427B9A, "edx", "eax", 0x24, +1),
        (0x427EA6, 0x427EAC, "edx", "eax", 0x38C, +1), (0x427EB3, 0x427EB9, "ecx", "eax", 0x24, -1),
        *((va, va + 6, "edx", "eax", 0x38C, -1) for va in (0x427654, 0x42768A, 0x4276D2, 0x427708, 0x427749, 0x427773)),
        *((va, va + 6, "edx", "eax", 0x24, +1) for va in (0x427663, 0x427699, 0x4276E1, 0x427717, 0x427758, 0x427782)),
    )

    def store_block(self, emu, site, stop, reg, base, field, price) -> tuple[int, int]:
        state = self.state(emu, 0x20000)
        scene = emu.alloc(0x40)
        emu.write32(scene + 0x10, state)
        emu.write32(state + field, 100000)
        esp = E.STACK + E.STACK_SIZE - 0x1000
        emu.write32(esp + 0x10, 7)
        self.run_block(emu, site, {stop}, esp=esp, esi=scene, **{reg: price, base: state})
        return s32(emu.read32(state + field)), self.reg(emu, reg)

    def test_store_prices(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("StorePrices", text)
            self.assertEqual(emu.call(emu.sym("_FtfpStorePrice@4"), 1200), store_price(1200, tenths))
            for price in (0, 1, 5, 30, 1200, 5000):
                want = store_price(price, tenths)
                for site, stop, reg, base, field, sign in self.STORE_SITES:
                    with self.subTest(n=text, site=hex(site), price=price):
                        got = self.store_block(emu, site, stop, reg, base, field, price)
                        if tenths == 10:
                            self.assertEqual(got, self.store_block(stock, site, stop, reg, base, field, price))
                        self.assertEqual(got[0], 100000 + sign * want)
                with self.subTest(n=text, line=price):                  # the price line's push
                    esp = E.STACK + E.STACK_SIZE - 0x1000
                    self.run_block(emu, 0x4274B1, {0x4274B7}, esp=esp, eax=price)
                    self.assertEqual(emu.read32(esp - 4), want)
                    self.assertEqual(emu.read32(esp - 8), 0xAD)
                for money in (0, want - 1, want, want + 1):
                    with self.subTest(n=text, test=price, money=money):  # the Buy click: price > money?
                        state = self.state(emu, 0x1000)
                        emu.write32(state + 0x38C, money)
                        stop = self.run_block(emu, 0x42811C, {0x428124, 0x428133}, ebx=price, edx=state)
                        self.assertEqual(stop == 0x428124, want > s32(money & 0xFFFFFFFF))

    def test_store_prices_off_or_free(self) -> None:
        emu = self.slider_emulator("Hunger", "2")
        self.assertEqual(emu.call(emu.sym("_FtfpStorePrice@4"), 1200), 1200)   # the slider is off
        emu = self.slider_emulator("StorePrices", "10")
        self.assertEqual(emu.call(emu.sym("_FtfpStorePrice@4"), 0), 0)         # free stays free
        self.assertEqual(emu.call(emu.sym("_FtfpStorePrice@4"), 0x7FFFFFF0), INT_MAX)


@needs("plant")
class PlantSliderTests(SliderEmulation, unittest.TestCase):
    game = "plant"

    def test_install_log_and_refusal(self) -> None:
        emu = self.emulator("[Sliders]\r\nSalePrices=2\r\nGrowthSpeed=10\r\nInfestation=0.1\r\nThirst=1.5\r\n")
        self.assertEqual(emu.installed, 1)
        self.assertEqual(emu.logs, ["Difficulty Sliders: installed (Sale Prices 2x, Growth Speed 10x, "
                                    "Infestation 0.1x, Thirst 1.5x)\r\n"])
        self.assertEqual(emu.call(emu.sym(INSTALLED["plant"])), 1)
        emu = self.emulator("[Sliders]\r\nThirst=2\r\n", stock={0x42E1DC: b"\x90" * 5})
        self.assertEqual(emu.installed, 0)
        self.assertEqual(emu.logs, ["Difficulty Sliders: not installed (0x0042E1DC is not the stock code)\r\n"])

    def sale(self, emu, cash: int, earned: int, paid: int) -> tuple[int, int]:
        state = self.state(emu, 0x60000)
        scene = emu.alloc(0x1000)
        emu.write32(scene + 0xA3C, state)
        emu.write32(state + 0x34, earned)
        emu.write32(state + 0x217C, cash)
        self.run_block(emu, 0x435CD8, {0x435CDE}, esi=scene)
        self.assertEqual(self.reg(emu, "eax"), state)
        # the sale's own reads: Money Earned and the cash get the price paid
        emu.write32(state + 0x34, earned + paid)
        emu.call(0x41ED70, paid, ecx=state)
        self.run_block(emu, 0x435D1B, {0x435D21}, esi=scene)
        return emu.read32(state + 0x217C), s32(emu.read32(state + 0x34))

    def test_sale_prices(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("SalePrices", text)
            for cash, earned, paid in ((250, 0, 199), (0, 1000, 1186), (5, 5, 1), (INT_MAX - 100, INT_MAX - 50, 999)):
                with self.subTest(n=text, cash=cash, paid=paid):
                    got = self.sale(emu, cash, earned, paid)
                    if tenths == 10:
                        self.assertEqual(got, self.sale(stock, cash, earned, paid))
                    else:
                        scaled = paid * tenths // 10
                        base_cash, _ = self.sale(stock, cash, earned, scaled)
                        self.assertEqual(got, (base_cash, min(INT_MAX, earned + scaled)))

    def growth(self, emu, last: int, now: int, banked: int) -> int:
        pot = emu.alloc(0x100)
        emu.write32(pot + 4, last)
        emu.write32(pot + 8, banked)
        self.run_block(emu, 0x42DFC2, {0x42DFC8}, eax=pot, edx=now, ecx=now)
        return emu.read32(pot + 8)

    def test_growth_speed(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("GrowthSpeed", text)
            for last, now, banked in ((1000, 1061, 0), (5, 5, 7), (0, 259200, 3), (100, 160, 0xFFFFFFF0)):
                with self.subTest(n=text, elapsed=now - last):
                    if tenths == 10:
                        expect = self.growth(stock, last, now, banked)
                    else:
                        expect = (banked + self.spread(emu, now - last, tenths)) & 0xFFFFFFFF
                    self.assertEqual(self.growth(emu, last, now, banked), expect)

    def infest(self, emu, roll: int, x: int) -> bool:
        obj = emu.alloc(0x40)
        emu.write32(obj + 8, 0x1234)
        stop = self.run_block(emu, 0x42CBC3, {0x42CBCA, 0x42CBD8}, ebp=roll, ecx=x, ebx=obj)
        if stop == 0x42CBCA:
            self.assertEqual(self.reg(emu, "ecx"), 0x1234)
        return stop == 0x42CBCA

    def test_infestation(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("Infestation", text)
            for x in (0, 1, 3, 10, 200, 600, 9000):
                for roll in (0, 1, 2, 9, 10, 199, 599, 1999, 8191, 9999):
                    with self.subTest(n=text, x=x, roll=roll):
                        expect = self.chance(emu, roll, x, tenths) if tenths != 10 else self.infest(stock, roll, x)
                        self.assertEqual(self.infest(emu, roll, x), expect)

    def thirst(self, emu, water: int, level: int, loss: int) -> int:
        plant = emu.alloc(0x100)
        emu.write32(plant + 0x20, water)
        self.run_block(emu, 0x42E1DC, {0x42E1E1}, eax=level, edx=loss, edi=plant)
        return s32(emu.read32(plant + 0x20))

    def test_thirst(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("Thirst", text)
            for water, level, loss in ((400, 0, -7), (1000, 2, -8), (3, 1, -4), (0, 2, -3)):
                with self.subTest(n=text, water=water, level=level, loss=loss):
                    if tenths == 10:
                        expect = self.thirst(stock, water, level, loss)
                    else:
                        expect = water + self.spread(emu, level + loss, tenths)
                    self.assertEqual(self.thirst(emu, water, level, loss), expect)

    # ------------------------------------------------------------ store prices
    SEED_SITES = (0x430A3E, 0x430B99, 0x430CB2, 0x430EFA, 0x430F9E, 0x43101F, 0x43123B, 0x4312DE, 0x431378)

    def test_store_prices(self) -> None:
        stock = self.emulator(None)
        for text, tenths in TENTHS.items():
            emu = self.slider_emulator("StorePrices", text)
            for e in (emu, stock):
                e.hook(0x44E894, lambda x: x.alloc(0x40))          # operator new
            for price in (0, 1, 5, 50, 200, 2000, 5000):
                want = store_price(price, tenths)
                for site in self.SEED_SITES:
                    with self.subTest(n=text, site=hex(site), price=price):
                        dialog = emu.alloc(0x100)
                        emu.write32(dialog + 0x84, price)
                        esp = E.STACK + E.STACK_SIZE - 0x1000
                        emu.write32(esp, 0x14)                      # new's argument
                        self.run_block(emu, site, {site + 5}, esp=esp, esi=dialog)
                        self.assertEqual(emu.read32(dialog + 0x84), want)
                for site, stop, field, base in ((0x431551, 0x43155D, 0x6E8, "ecx"), (0x432155, 0x432161, 0x9E8, "eax"),
                                                (0x432721, 0x432727, None, None)):
                    with self.subTest(n=text, site=hex(site), price=price):
                        results = []
                        for e in (emu, stock):
                            dialog, obj = e.alloc(0x100), e.alloc(0x1000)
                            regs = {"esi": dialog}
                            if field is None:
                                regs["edx"] = price
                            else:
                                e.write32(obj + field, price)
                                regs[base] = obj
                            self.run_block(e, site, {stop}, **regs)
                            results.append((e.read32(dialog + 0x84), self.reg(e, "edx")))
                        self.assertEqual(results[0], (want, want))
                        if tenths == 10:
                            self.assertEqual(results[0], results[1])
            self.assertEqual(emu.call(emu.sym("_FtfpStorePrice@4"), 500), store_price(500, tenths))


if __name__ == "__main__":
    unittest.main()
