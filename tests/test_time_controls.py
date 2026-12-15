"""Time Controls ("Time Controls.dll", Fish and Plant Tycoon): more speeds and a pause.

The setting tests read the manifests. The emulated tests run the patched executable in Unicorn
(tests/test_every_patch.py's World: the real startup loader loads the real DLLs), then call the
game's own table slots and call site, as the game calls them, with the stock functions behind them
answered in Python (they record the speed the game would write or read). Each runs twice: Time
Controls alone, and with every other DLL that chains the same places (DS Store Items, Extra Tanks,
Extra Supply Slots for Fish; Extra Greenhouses and Prune Zoom for Plant), whose wrappers then run
for real between Time Controls' and the stock code.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fake_dialog  # noqa: E402
import fish_patcher  # noqa: E402
import test_every_patch as T  # noqa: E402

SETTING = "time_controls"
DLL = "Time Controls.dll"

try:
    from unicorn import x86_const as X
except ImportError:                       # Unicorn is not installed: the emulated tests skip
    X = None


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


class SettingTests(unittest.TestCase):
    def test_a_default_main_loader_tail_pinned_by_size_and_hash(self) -> None:
        for game in ("fish", "plant"):
            m = manifest(game)
            setting = next(s for s in m["settings"] if s["id"] == SETTING)
            self.assertEqual((setting["name"], setting["category"], setting["default"]), ("Time Controls", "main", True))
            self.assertEqual(setting["companion"]["loader_tail"], DLL)
            entry = setting["companion"]["files"][0]
            data = (ROOT / setting["companion"]["source"] / DLL).read_bytes()
            self.assertEqual(entry["destination"], f"{game.title()} Tycoon Fix Patcher DLLs/{DLL}")
            self.assertEqual((entry["size"], entry["sha256"]), (len(data), hashlib.sha256(data).hexdigest().upper()))
            self.assertNotIn(SETTING, fish_patcher.pin_settings(m, {SETTING}), "no executable pin changes")


# ------------------------------------------------------------------ Fish Tycoon

FISH_STATE, FISH_SPEED = 0x0045ABDC, 0x1E168
FISH_TICK, FISH_SAVE, FISH_LOAD, FISH_COMMAND, FISH_MOUSE, FISH_OVERLAY = (0x443A74, 0x4424D4, 0x4424D0, 0x443AC4,
                                                                         0x443ABC, 0x443AD4)
FISH_STOCK = {FISH_TICK: 0x422180, FISH_SAVE: 0x419100, FISH_LOAD: 0x41AE70, FISH_COMMAND: 0x422F10,
              FISH_MOUSE: 0x401040, FISH_OVERLAY: 0x41B5F0}
QUIT_SAVE = 0x41A663
FISH_SIZES = {0x422578: 402, 0x422625: 402, 0x422CE6: 282, 0x422D39: 308, 0x422D95: 308, 0x422E2F: 308,
              0x422E3E: 308}
FISH_CHAINED = {"ds_store", "extra_tanks", "extra_supply_slots"}
CHAINED_DLLS = {"DS Store Items.dll", "Extra Tanks.dll", "Extra Supply Slots.dll", "Extra Greenhouses.dll",
                "Prune Zoom.dll"}


class Game:
    """One built game, its loader run, a zeroed game state behind the state global."""

    def __init__(self, game: str, settings: set[str], state_global: int, state_size: int, before=None) -> None:
        self.build = T.build(game, T.with_requirements(manifest(game), settings))
        w = self.world = T.World(self.build)
        if before is not None:
            before(w)
        w.run_loader()
        self.emu, self.uc = w.emu, w.uc
        self.state = T.alloc_zero(w, state_size)
        self.emu.write32(state_global, self.state)
        self.exports = w.companions[DLL].exports
        self.seen: list[tuple[str, int]] = []
        # Windows' and SDL's few functions the chained wrappers and the dialog reach, answered here:
        # the save folder is a made-up one (the World keeps what is written in memory), no window,
        # and SDL_SetHint does nothing.
        def documents(e) -> int:
            self.uc.mem_write(e.arg(1), "C:\\Time Controls Test\0".encode("utf-16-le"))
            return 1
        stubs = {"SHGetSpecialFolderPathW": (documents, 16), "GetActiveWindow": (lambda e: 0, 0),
                 "GetForegroundWindow": (lambda e: 0, 0)}
        w.api.update(stubs)                       # for those resolved later (GetProcAddress)
        for (_lib, name), thunk in w.thunks.items():
            if name in stubs:
                self.emu.hook(thunk, *stubs[name])
        sdl = next((m for m in w.modules if m.name.lower() == "sdl2.dll"), None)
        if sdl is not None and "SDL_SetHint" in sdl.exports:
            self.emu.hook(sdl.exports["SDL_SetHint"], lambda e: 1, 0)

    def speed(self, offset: int) -> int:
        return self.emu.read32(self.state + offset, signed=True)

    def set_speed(self, offset: int, value: int) -> None:
        self.emu.write32(self.state + offset, value)

    def slot(self, va: int) -> int:
        return self.emu.read32(va)

    def ecx(self) -> int:
        return self.uc.reg_read(X.UC_X86_REG_ECX)

    def stock(self, address: int, name: str, offset: int, pop: int, result=1, write=None) -> None:
        """The stock function at `address`, in Python: it records the speed it sees and may write one."""
        def handler(e) -> int:
            self.seen.append((name, self.speed(offset)))
            if write is not None:
                self.set_speed(offset, write)
            return result
        self.emu.hook(address, handler, pop)

    def others_ran(self, case: unittest.TestCase, others=None) -> None:
        """The other DLLs of a chained build installed before Time Controls and ran their wrappers."""
        w = self.world
        if others is None:
            others = [d for d in self.build.dlls if d != DLL and d in w.companions and d in CHAINED_DLLS]
        case.assertTrue(others)
        for dll in others:                       # a loader tail: after every companion that is not one
            case.assertLess(w.load_order.index(dll), w.load_order.index(DLL), f"{dll} installs first")
        for dll in others:
            case.assertGreater(w.instructions_run(dll), 0, f"{dll}'s wrapper ran in the chain")

    def in_dll(self, value: int) -> bool:
        module = self.world.module_at(value)
        return module is not None and module.name == DLL


def dialog_scrolls(case: unittest.TestCase, g: Game, template: int, proc: int, param: int) -> None:
    """The Time Controls dialog the button asked for: both scroll bars, always shown, and resizable
    (scroll_both.h, run for real in the DLL against tests/fake_dialog.py's user32)."""
    w = g.world

    def install(name, handler, pop) -> None:
        if ("user32.dll", name) in w.thunks:
            g.emu.hook(w.thunks[("user32.dll", name)], handler, pop)
    d = fake_dialog.check_scroll_both(case, g.emu, w.call, install, template, proc, param)
    case.assertEqual(d.title, "Time Controls")
    # Pause / Resume pressed with the keyboard disable themselves: the focus goes to the other one
    # (WM_NEXTDLGCTL), so Tab, Esc and Enter keep working
    first = TC_PAUSE if d.child(TC_PAUSE).enabled else TC_RESUME           # whichever the state allows
    for pressed in (first, TC_PAUSE + TC_RESUME - first):
        other = TC_PAUSE + TC_RESUME - pressed
        button, target = d.child(pressed), d.child(other)
        case.assertTrue(button.enabled)
        d.focus = button.hwnd
        w.call(proc, fake_dialog.DIALOG, fake_dialog.WM_COMMAND, fake_dialog.BN_CLICKED << 16 | pressed, button.hwnd)
        case.assertFalse(button.enabled, f"{pressed} disabled")
        case.assertEqual(d.focus, target.hwnd, f"{pressed}: the focus is on {other}")
        case.assertTrue(target.enabled and target.style & fake_dialog.WS_VISIBLE)
        case.assertIn(("SendMessage", fake_dialog.WM_NEXTDLGCTL, target.hwnd, 1), d.calls)


TC_PAUSE, TC_RESUME = 201, 202


@T._needs("fish")
class FishTests(unittest.TestCase):
    def game(self, chained: bool) -> Game:
        g = Game("fish", {SETTING} | (FISH_CHAINED if chained else set()), FISH_STATE, 0x80000)
        self.assertTrue((T.World.log(g.world, DLL) or "").startswith("Time Controls: installed"))
        self.assertEqual(g.world.call(g.exports["FtfpTimeControlsInstalled"]), 1)
        return g

    def test_installed_alone_every_site_written(self) -> None:
        g = self.game(False)
        for va, stock in FISH_STOCK.items():
            self.assertTrue(g.in_dll(g.slot(va)), f"0x{va:X} holds Time Controls' wrapper (was 0x{stock:X})")
        code = bytes(g.uc.mem_read(QUIT_SAVE, 5))
        self.assertEqual(code[0], 0xE8)
        self.assertTrue(g.in_dll(QUIT_SAVE + 5 + struct.unpack("<i", code[1:])[0]))
        for va, value in FISH_SIZES.items():
            self.assertEqual(g.emu.read32(va + 1), value, f"0x{va:X}")

    def test_all_or_nothing(self) -> None:
        """One place that is neither the stock code nor a companion's: nothing is written, and the log says where."""
        g = Game("fish", {SETTING}, FISH_STATE, 0x80000, before=lambda w: w.emu.write32(FISH_OVERLAY, 0x00401000))
        self.assertEqual(g.world.log(DLL), "Time Controls: NOT installed; the code at 0x00443AD4 is not the stock code "
                                           "or another companion's wrapper\r\n")
        self.assertEqual(g.world.call(g.exports["FtfpTimeControlsInstalled"]), 0)
        for va, stock in FISH_STOCK.items():
            self.assertEqual(g.slot(va), 0x00401000 if va == FISH_OVERLAY else stock)
        for va in FISH_SIZES:
            self.assertIn(g.emu.read32(va + 1), (350, 230, 256), f"0x{va:X} is stock")

    def check_save(self, g: Game, call) -> None:
        """A game slot saved at 10x and 5x is written holding Normal and keeps its live speed; the
        settings (0) and slot 11 are left alone, as is a stock speed."""
        g.stock(FISH_STOCK[FISH_SAVE], "save", FISH_SPEED, 4)
        for live, slot, written in ((1, 1, 10), (2, 3, 10), (5, 1, 5), (15, 1, 15), (9999, 1, 9999), (1, 0, 1),
                                    (1, 11, 1)):
            g.seen.clear()
            g.set_speed(FISH_SPEED, live)
            call(slot)
            self.assertEqual(g.seen, [("save", written)], f"speed {live}, slot {slot}")
            self.assertEqual(g.speed(FISH_SPEED), live, "the live speed is put back")

    def save_slot(self, chained: bool) -> None:
        g = self.game(chained)
        g.world.ran = [0] * 16
        self.check_save(g, lambda slot: g.world.call(g.slot(FISH_SAVE), slot, ecx=g.state))
        if chained:
            g.others_ran(self)

    def test_save_slot_holds_normal(self) -> None:
        self.save_slot(False)

    def test_save_slot_holds_normal_chained(self) -> None:
        self.save_slot(True)

    def quit_save(self, chained: bool) -> None:
        g = self.game(chained)
        code = bytes(g.uc.mem_read(QUIT_SAVE, 5))
        target = QUIT_SAVE + 5 + struct.unpack("<i", code[1:])[0]
        g.world.ran = [0] * 16
        self.check_save(g, lambda slot: g.world.call(target, slot, ecx=g.state))
        if chained:
            g.others_ran(self)

    def test_quit_save_holds_normal(self) -> None:
        self.quit_save(False)

    def test_quit_save_holds_normal_chained(self) -> None:
        self.quit_save(True)

    def load(self, chained: bool) -> None:
        g = self.game(chained)
        g.world.ran = [0] * 16
        for saved, slot, ok, after in ((1, 1, 1, 10), (2, 2, 1, 10), (7, 1, 1, 10), (5, 1, 1, 5), (15, 1, 1, 15),
                                       (9999, 1, 1, 9999), (1, 0, 1, 1), (1, 11, 1, 1), (1, 1, 0, 1)):
            g.seen.clear()
            g.set_speed(FISH_SPEED, 10)
            g.stock(FISH_STOCK[FISH_LOAD], "load", FISH_SPEED, 4, result=ok, write=saved)
            result = g.world.call(g.slot(FISH_LOAD), slot, ecx=g.state) & 0xFF
            self.assertEqual(result, ok)
            self.assertEqual(g.speed(FISH_SPEED), after, f"loaded {saved}, slot {slot}, loaded={ok}")
        if chained:
            g.others_ran(self)

    def test_load_normalizes(self) -> None:
        self.load(False)

    def test_load_normalizes_chained(self) -> None:
        self.load(True)

    def test_tick_adopts_and_pause_resume(self) -> None:
        g = self.game(False)
        g.stock(FISH_STOCK[FISH_TICK], "tick", FISH_SPEED, 0)
        tick = lambda: g.world.call(g.slot(FISH_TICK), ecx=g.alloc_scene)  # noqa: E731
        g.alloc_scene = T.alloc_zero(g.world, 0x100)
        put = lambda request: g.world.call(g.exports["FtfpTimeControlsSet"], request) & 0xFFFFFFFF  # noqa: E731
        g.set_speed(FISH_SPEED, 10)
        tick()
        self.assertEqual(put(1), 1, "10x")
        self.assertEqual(put(0), 9999, "pause")
        self.assertEqual(put(-1), 1, "resume goes back to 10x")
        # the game writes 2x (Options, the tutorial): the tick adopts it, and Resume goes back to it
        g.set_speed(FISH_SPEED, 5)
        tick()
        self.assertEqual(g.seen[-1], ("tick", 5))
        self.assertEqual(put(0), 9999)
        # banked time in a fish record is cleared on resume, as Options' OK does from stopped
        rec = g.state + 0x51EC + 3 * 0x288
        g.emu.write32(rec + 0x394, 12345)
        g.emu.write32(rec + 0x39C, 777)
        self.assertEqual(put(-1), 5)
        self.assertEqual((g.emu.read32(rec + 0x394), g.emu.read32(rec + 0x398)), (0, 777))
        # a stray running value becomes Normal at the next tick
        g.set_speed(FISH_SPEED, 7)
        tick()
        self.assertEqual(g.speed(FISH_SPEED), 10)
        # the game stops time itself (Options' Stop Time): Resume goes back to the last speed
        g.set_speed(FISH_SPEED, 9999)
        tick()
        self.assertEqual(put(-1), 10)

    def test_options_ok_keeps_10x(self) -> None:
        """At 5x or 10x none of Options' speed radios is checked and its OK writes the stray 8: undone."""
        g = self.game(False)
        radios = {}

        def control(e) -> int:
            radios.setdefault(e.arg(0), T.alloc_zero(g.world, 0x40))
            return radios[e.arg(0)]
        g.emu.hook(0x40AA30, control, 4)
        checked = {"id": None}
        g.emu.hook(0x40A360, lambda e: 1 if checked["id"] is not None and radios.get(checked["id"]) == g.ecx() else 0, 0)
        popup = T.alloc_zero(g.world, 0x100)
        for live, radio, stock_writes, after in ((1, None, 8, 1), (2, None, 8, 2), (1, 10, 10, 10), (10, 11, 5, 5),
                                                 (5, 9, 15, 15)):
            g.set_speed(FISH_SPEED, live)
            checked["id"] = radio
            g.stock(FISH_STOCK[FISH_COMMAND], "command", FISH_SPEED, 8, write=stock_writes)
            g.world.call(g.slot(FISH_COMMAND), 8, 1, ecx=popup)
            self.assertEqual(g.speed(FISH_SPEED), after, f"live {live}, radio {radio}")
        # Cancel and other commands pass through unchanged
        g.set_speed(FISH_SPEED, 1)
        g.stock(FISH_STOCK[FISH_COMMAND], "command", FISH_SPEED, 8)
        g.world.call(g.slot(FISH_COMMAND), 8, 2, ecx=popup)
        self.assertEqual(g.speed(FISH_SPEED), 1)

    def test_button_opens_the_dialog(self) -> None:
        g = self.game(False)
        opened = []
        thunk = g.world.thunks[("user32.dll", "DialogBoxIndirectParamW")]
        g.emu.hook(thunk, lambda e: opened.append((e.arg(1), e.arg(3), e.arg(4))) or 2, 20)
        for name in ("GetActiveWindow", "GetForegroundWindow"):
            key = ("user32.dll", name)
            if key in g.world.thunks:
                g.emu.hook(g.world.thunks[key], lambda e: 0, 0)
        g.stock(FISH_STOCK[FISH_MOUSE], "mouse", FISH_SPEED, 12, result=0)
        popup = T.alloc_zero(g.world, 0x100)
        data = T.alloc_zero(g.world, 0x40)
        g.emu.write32(popup + 4, data)
        g.uc.mem_write(data + 4, struct.pack("<4i", 265, 99, 535, 501))       # the grown popup, centred
        mouse = lambda kind, x, y: g.world.call(g.slot(FISH_MOUSE), kind, x, y, ecx=popup) & 0xFF  # noqa: E731
        inside = (265 + 60 + 75, 99 + 222 + 20)
        g.seen.clear()
        self.assertEqual(mouse(2, 300, 150), 0, "a press elsewhere goes to the stock popup")
        self.assertEqual(mouse(3, 300, 150), 0)
        self.assertEqual([n for n, _ in g.seen], ["mouse", "mouse"])
        g.seen.clear()
        self.assertEqual(mouse(1, *inside), 0, "a move passes through")
        self.assertEqual(mouse(2, *inside), 1, "the press is the button's")
        self.assertEqual(mouse(3, *inside), 1)
        self.assertEqual(len(opened), 1, "the release opens the dialog")
        self.assertEqual([n for n, _ in g.seen], ["mouse"])
        dialog_scrolls(self, g, *opened[0])


# ------------------------------------------------------------------ Plant Tycoon

PLANT_STATE, PLANT_SPEED = 0x0049333C, 0x534
PLANT_TICK, PLANT_SAVE, PLANT_LOAD, PLANT_DRAW, PLANT_CLICK = 0x469240, 0x467D6C, 0x467D68, 0x469418, 0x4693EC
PLANT_STOCK = {PLANT_TICK: 0x428810, PLANT_SAVE: 0x41D120, PLANT_LOAD: 0x41EE00, PLANT_DRAW: 0x42B710,
               PLANT_CLICK: 0x42BF70}
UPDATE_PLANTS = 0x41D810


@T._needs("plant")
class PlantTests(unittest.TestCase):
    def game(self, chained: bool) -> Game:
        g = Game("plant", {SETTING} | ({"extra_greenhouses", "prune_zoom"} if chained else set()), PLANT_STATE,
                 0x63E70)
        self.assertTrue((T.World.log(g.world, DLL) or "").startswith("Time Controls: installed"))
        self.assertEqual(g.world.call(g.exports["FtfpTimeControlsInstalled"]), 1)
        g.settled = []
        g.emu.hook(UPDATE_PLANTS, lambda e: g.settled.append(g.speed(PLANT_SPEED)) or 0, 0)
        return g

    def test_installed_alone_every_slot_written(self) -> None:
        g = self.game(False)
        for va, stock in PLANT_STOCK.items():
            self.assertTrue(g.in_dll(g.slot(va)), f"0x{va:X} holds Time Controls' wrapper (was 0x{stock:X})")

    def save(self, chained: bool) -> None:
        g = self.game(chained)
        g.stock(PLANT_STOCK[PLANT_SAVE], "save", PLANT_SPEED, 4)
        g.world.ran = [0] * 16
        for live, slot, written in ((1, 1, 10), (10000, 2, 10009), (2, 1, 2), (15, 1, 15), (10009, 1, 10009),
                                    (1, 0, 1)):
            g.seen.clear()
            g.set_speed(PLANT_SPEED, live)
            g.world.call(g.slot(PLANT_SAVE), slot, ecx=g.state)
            self.assertEqual(g.seen[-1:], [("save", written)], f"speed {live}, slot {slot}")
            self.assertEqual(g.speed(PLANT_SPEED), live, "the live speed is put back")
        if chained:
            g.others_ran(self, ["Prune Zoom.dll"])

    def test_save_holds_normal(self) -> None:
        self.save(False)

    def test_save_holds_normal_chained(self) -> None:
        self.save(True)

    def test_load_normalizes(self) -> None:
        g = self.game(False)
        for saved, slot, ok, after in ((1, 1, 1, 10), (10000, 1, 1, 10009), (2, 1, 1, 2), (10001, 1, 1, 10001),
                                       (1, 0, 1, 1), (1, 1, 0, 1)):
            g.set_speed(PLANT_SPEED, 10)
            g.stock(PLANT_STOCK[PLANT_LOAD], "load", PLANT_SPEED, 4, result=ok, write=saved)
            self.assertEqual(g.world.call(g.slot(PLANT_LOAD), slot, ecx=g.state) & 0xFF, ok)
            self.assertEqual(g.speed(PLANT_SPEED), after, f"loaded {saved}, slot {slot}, loaded={ok}")

    def tick(self, chained: bool) -> None:
        g = self.game(chained)
        scene = T.alloc_zero(g.world, 0x200)
        g.emu.write32(scene + 0x68, g.state)
        g.stock(PLANT_STOCK[PLANT_TICK], "tick", PLANT_SPEED, g.world.pops(PLANT_STOCK[PLANT_TICK]))
        g.world.ran = [0] * 16
        for before, after in ((0, 10), (-5, 10), (1, 1), (2, 2), (10002, 10002)):
            g.seen.clear()
            g.set_speed(PLANT_SPEED, before)
            g.world.call(g.slot(PLANT_TICK), ecx=scene)
            self.assertEqual(g.seen, [("tick", after)])
        if chained:
            g.others_ran(self, ["Extra Greenhouses.dll"])

    def test_tick(self) -> None:
        self.tick(False)

    def test_tick_chained(self) -> None:
        self.tick(True)

    def test_speeds_pause_resume_settle_first(self) -> None:
        g = self.game(False)
        put = lambda request: g.world.call(g.exports["FtfpTimeControlsSet"], request)  # noqa: E731
        g.set_speed(PLANT_SPEED, 10)
        g.emu.write32(g.state + 0x30, 1)                                       # a game is running
        self.assertEqual(put(1), 1)
        self.assertEqual(put(0), 10000)
        self.assertEqual(put(-1), 1)
        self.assertEqual(put(7), 1, "a value that is no speed is refused")
        self.assertEqual(g.settled, [10, 1, 10000], "each change settles the time so far at the old speed")
        g.set_speed(PLANT_SPEED, 9999)                                         # stopped from 0: resumes at Normal
        self.assertEqual(put(-1), 10)

    def test_button_and_radios(self) -> None:
        g = self.game(False)
        w = g.world
        dialog = T.alloc_zero(w, 0x100)
        g.emu.write32(dialog + 0x78, g.state)
        graphics = T.alloc_zero(w, 0x10)
        g.emu.write32(graphics, T.alloc_zero(w, 0x100))
        g.emu.write32(dialog + 0xA0, graphics)
        g.emu.write32(dialog + 0xB0, T.alloc_zero(w, 0x10))
        g.emu.write32(dialog + 0x7C, 80)
        g.emu.write32(dialog + 0x84, 46)
        done, table = T.alloc_zero(w, 0x10), T.alloc_zero(w, 0x40)
        rect = g.emu.thunk()
        g.emu.hook(rect, lambda e: g.uc.mem_write(e.arg(0), struct.pack("<4i", 319, 492, 482, 531)) or 0, 4)
        g.emu.write32(table + 8, rect)
        g.emu.write32(done, table)
        g.emu.write32(dialog + 0xD0, done)
        drawn = []
        g.emu.hook(0x409080, lambda e: drawn.append(("radio", e.arg(1), e.arg(2))) or 0, 12)
        g.emu.hook(0x4208F0, lambda e: drawn.append(("button", e.arg(0), e.arg(1), e.arg(2), e.arg(3))) or 0, 0x1C)
        g.emu.hook(0x4092A0, lambda e: drawn.append(("text", g.emu.cstring(e.arg(0)).decode())) or 0, 0x14)
        g.emu.hook(0x402380, lambda e: 120, 8)
        g.stock(PLANT_STOCK[PLANT_DRAW], "draw", PLANT_SPEED, 0)
        for speed, radios in ((1, 4), (10, 0), (10001, 0)):
            drawn.clear()
            g.set_speed(PLANT_SPEED, speed)
            w.call(g.slot(PLANT_DRAW), ecx=dialog)
            self.assertEqual(len([d for d in drawn if d[0] == "radio"]), radios, f"speed {speed}")
            self.assertIn(("button", 0xB6, 0, 505, 492), drawn)
            self.assertIn(("text", "Time Controls..."), drawn)
        opened = []
        g.emu.hook(w.thunks[("user32.dll", "DialogBoxIndirectParamW")],
                   lambda e: opened.append((e.arg(1), e.arg(3), e.arg(4))) or 2, 20)
        for name in ("GetActiveWindow", "GetForegroundWindow"):
            if ("user32.dll", name) in w.thunks:
                g.emu.hook(w.thunks[("user32.dll", name)], lambda e: 0, 0)
        g.stock(PLANT_STOCK[PLANT_CLICK], "click", PLANT_SPEED, 0xC, result=0)
        g.seen.clear()
        w.call(g.slot(PLANT_CLICK), 1, 560, 510, ecx=dialog)
        w.call(g.slot(PLANT_CLICK), 2, 560, 510, ecx=dialog)
        self.assertEqual([n for n, _ in g.seen], ["click"], "the press on the button stays with it")
        drawn.clear()
        w.call(g.slot(PLANT_DRAW), ecx=dialog)
        self.assertIn(("button", 0xB6, 2, 505, 492), drawn, "pressed")
        w.call(g.slot(PLANT_CLICK), 3, 560, 510, ecx=dialog)
        self.assertEqual(len(opened), 1)
        w.call(g.slot(PLANT_CLICK), 2, 400, 510, ecx=dialog)
        w.call(g.slot(PLANT_CLICK), 3, 400, 510, ecx=dialog)
        self.assertEqual(len(opened), 1, "Done's own clicks open nothing")
        dialog_scrolls(self, g, *opened[0])
        self.assertEqual([n for n, _ in g.seen if n == "click"], ["click"] * 4)



# ------------------------------------------------------------------ Time Warp at a new speed

# The committed store DLLs' own code, run in Unicorn without MSVC: the addresses of the few functions
# and variables the store tests drive, read from the map of a byte-identical rebuild (they hold only
# for these exact DLLs; WarpSymbolTests checks them against a fresh map when the toolset is installed).
WARP_DLLS = {
    "fish": ("ftfp_ds_store", ROOT / "assets" / "fish_tycoon_ds_store" / "DS Store Items.dll",
             "12D26B6A8585FDC51363443AA8F2CB0C1F87710D329057FAFE40B592857C610E",
             {"@on_mouse@20": 0x10001380, "_buy": 0x10002220, "_tank_scene": 0x1003067C, "_free_on": 0x10030670,
              "_money_on": 0x1003066C, "_warp_on": 0x10030668, "_page_upgrades": 0x10030674,
              "___stdio_common_vswprintf_s": 0x10010122}),
    "plant": ("ftfp_plant_upgrades", ROOT / "assets" / "plant_tycoon_upgrades" / "Store Upgrades and Items.dll",
              "354392E48A374FEFF651294C6CE02E4D3F19530B7F3178337DFE0E598126F0A6",
              {"_on_click": 0x10004740, "_upgrades_view": 0x1002B258, "_boxes": 0x1002B254,
               "_free_upgrades": 0x1002B150, "_money_on": 0x1002B4C8, "_warp_on": 0x1002B480,
               "___stdio_common_vsprintf_s": 0x10010871, "___stdio_common_vswprintf_s": 0x100108B2}),
}
WARP_STALE = ("the committed {name} changed: put its new SHA-256 and the symbols tests/store_emulator.py's "
              "build_with_map gives into WARP_DLLS")

try:
    import test_store_extras as SX
except ImportError:                       # Unicorn is not installed
    SX = None


def _warp_ready(game: str) -> bool:
    exe = None if SX is None else (SX.FISH_EXE if game == "fish" else SX.PLANT_EXE)
    return exe is not None and exe.is_file()


def _store(cls, game: str):
    """test_store_extras' store helper on the committed DLL (its own tests rebuild it with MSVC)."""
    _project, dll, sha, symbols = WARP_DLLS[game]
    if hashlib.sha256(dll.read_bytes()).hexdigest().upper() != sha:
        raise AssertionError(WARP_STALE.format(name=dll.name))
    helper = cls.__new__(cls)
    helper.dll, helper.symbols = dll, symbols
    return helper


def warp_dialog_scrolls(case: unittest.TestCase, emu) -> None:
    """Time Warp's hours dialog (time_warp_popup.h), as the store DLL asked for it: both scroll bars,
    always shown, and resizable (scroll_both.h against tests/fake_dialog.py's user32)."""
    template, proc, data = emu.dialogs[0]
    d = fake_dialog.check_scroll_both(case, emu, emu.call, emu.hook_import, template, proc, data)
    case.assertEqual(d.title, "Time Warp")
    case.assertIn(("SetDlgItemInt",), d.calls, "its own WM_INITDIALOG ran too")


@unittest.skipUnless(_warp_ready("fish"), "needs Unicorn and the vanilla Fish Tycoon")
class FishWarpTests(unittest.TestCase):
    def warp(self, speed: int, hours: int = 2):
        h = _store(SX.FishStoreTests, "fish")
        emu = h.store(5000, free=False)
        emu.write32(emu.state + FISH_SPEED, speed)
        emu.write32(emu.sym("_tank_scene"), emu.alloc(0x40))
        updates, messages = [], []

        def message(e):
            messages.append(e.wstring(e.arg(1)))
            return 6                                                              # IDYES

        def ask_hours(e):
            e.dialogs = [(e.arg(1), e.arg(3), e.arg(4))]                          # template, procedure, data
            e.write32(e.arg(4) + 4, hours)
            return 1
        emu.hook_import("MessageBoxW", message, 16)
        emu.hook_import("DialogBoxIndirectParamW", ask_hours, 20)
        emu.hook(0x0041FE70, lambda e: updates.append(e.read32(emu.state + FISH_SPEED, signed=True)) or 0, 0)
        h.buy(emu, "warp")
        return emu, updates, messages

    def test_a_warp_at_10x_plays_at_normal_and_keeps_10x(self) -> None:
        for speed in (1, 2):
            emu, updates, messages = self.warp(speed)
            self.assertEqual(updates, [speed, 10], f"the time so far at {speed}, the 2 hours (one chunk) at Normal")
            self.assertEqual(emu.read32(emu.state + FISH_SPEED, signed=True), speed, "the chosen speed goes on")
            self.assertEqual(messages[-1], "Time Warp done: 2 hours played (12 age steps). $500 paid.")

    def test_a_warp_at_a_stock_speed_is_unchanged(self) -> None:
        for speed, steps in ((5, 24), (10, 12), (15, 8)):
            emu, updates, messages = self.warp(speed)
            self.assertEqual(updates, [speed, speed])
            self.assertEqual(emu.read32(emu.state + FISH_SPEED, signed=True), speed)
            self.assertEqual(messages[-1], f"Time Warp done: 2 hours played ({steps} age steps). $500 paid.")

    def test_the_hours_dialog_scrolls(self) -> None:
        emu, _updates, _messages = self.warp(10)
        warp_dialog_scrolls(self, emu)

    def test_paused_is_refused_naming_resume(self) -> None:
        emu, updates, messages = self.warp(9999)
        self.assertEqual(updates, [])
        self.assertEqual(messages, ["Time is stopped. Resume it in Time Controls or Options, then warp."])


@unittest.skipUnless(_warp_ready("plant"), "needs Unicorn and the vanilla Plant Tycoon")
class PlantWarpTests(unittest.TestCase):
    def warp(self, speed: int, hours: int = 2):
        h = _store(SX.PlantStoreTests, "plant")
        emu = h.store(5000, free=False)
        emu.write32(emu.state + PLANT_SPEED, speed)
        emu.write32(emu.state + 0x30, 100)                                          # a game is running
        updates, messages = [], []

        def message(e):
            messages.append(e.wstring(e.arg(1)))
            return 6

        def ask_hours(e):
            e.dialogs = [(e.arg(1), e.arg(3), e.arg(4))]                          # template, procedure, data
            e.write32(e.arg(4) + 4, hours)
            return 1
        emu.hook_import("MessageBoxW", message, 16)
        emu.hook_import("DialogBoxIndirectParamW", ask_hours, 20)
        emu.hook(0x00403430, lambda e: 1_000_000, 0)                               # the game's clock
        emu.hook(UPDATE_PLANTS, lambda e: updates.append(e.read32(emu.state + PLANT_SPEED, signed=True)) or 0, 0)
        h.click(emu, 310, 310)
        return emu, updates, messages

    def test_a_warp_at_10x_plays_at_normal_and_keeps_10x(self) -> None:
        emu, updates, messages = self.warp(1)
        self.assertEqual(updates, [1, 10], "the time so far settled at 10x, then the 2 hours at Normal")
        self.assertEqual(emu.read32(emu.state + PLANT_SPEED, signed=True), 1, "10x goes on")
        self.assertEqual(messages[-1], "Time Warp done: 2 hours played (12 age units). $500 paid.")

    def test_a_warp_at_a_stock_speed_is_unchanged(self) -> None:
        for speed, units in ((2, 60), (10, 12), (15, 8)):
            emu, updates, messages = self.warp(speed)
            self.assertEqual(updates, [speed], "no extra settling")
            self.assertEqual(emu.read32(emu.state + PLANT_SPEED, signed=True), speed)
            self.assertEqual(messages[-1], f"Time Warp done: 2 hours played ({units} age units). $500 paid.")

    def test_the_hours_dialog_scrolls(self) -> None:
        emu, _updates, _messages = self.warp(10)
        warp_dialog_scrolls(self, emu)

    def test_paused_is_refused_naming_resume(self) -> None:
        emu, updates, messages = self.warp(10009)
        self.assertEqual(updates, [])
        self.assertEqual(messages, ["Time is stopped. Resume it in Time Controls or Options, then warp."])


class WarpSymbolTests(unittest.TestCase):
    def test_the_symbols_are_the_maps(self) -> None:
        """With the DLLs' toolset installed: a fresh map gives exactly WARP_DLLS' addresses."""
        if SX is None or SX.E is None:                   # test_store_extras imports without Unicorn (E is None)
            self.skipTest("needs Unicorn")
        import tempfile
        for game, (project, dll, _sha, symbols) in WARP_DLLS.items():
            with tempfile.TemporaryDirectory() as tmp:
                _built, found = SX.E.build_with_map(project, dll, Path(tmp))      # skips without the toolset
            self.assertEqual({n: found[n] for n in symbols}, symbols, game)


if __name__ == "__main__":
    unittest.main()
