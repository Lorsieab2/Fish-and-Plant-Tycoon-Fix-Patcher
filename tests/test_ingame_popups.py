"""The store DLLs' popups are the games' own boxes, in the games' own fonts (the owner, 2026-12:
"all island events use the INGAME FONTS").

native/common/time_warp_popup.h runs here as its real machine code in Unicorn, in the committed
"DS Store Items.dll" (Fish Tycoon) and "Store Upgrades and Items.dll" (Plant Tycoon), against the
vanilla executables; the game functions it calls are stand-ins that record what they were given:

  * gp_show builds the game's box (Fish Tycoon's rope box 0x4221A0 from string 0xEC while that
    line is our text, then put back; Plant Tycoon's question box 0x42A700 from the text itself,
    its buttons the game's own Yes and No), runs it over the parent screen and frees it; the text
    is the caption, a blank line, then the text, in Windows-1252 (UTF-8 once Unicode Text.dll
    draws), wrapped to 560 pixels in the box's font (one word too wide: between letters);
  * tw_ask_hours adds the game's text field under the question (Fish: digits only, as the
    player-name dialog makes its field; Plant: as the Set Price of Plant popup makes its own, with
    its up / down arrows, whose clicks step the hours within 1-72), reads the hours on OK, says
    "Please type ..." and asks again when they are not 1-72, and is 0 when cancelled;
  * no Windows window, dialog or message box is used (the DLLs import none).
"""

from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

try:
    import store_emulator as E
except ImportError:          # Unicorn is not installed
    E = None

if E is not None:
    from test_ds_fish_environment import thread_block

FISH_EXE = (E.VANILLA / "Fish Tycoon" / "Fish Tycoon.exe") if E else None
PLANT_EXE = (E.VANILLA / "Plant Tycoon" / "Plant Tycoon.exe") if E else None
FISH_DLL = ROOT / "assets" / "fish_tycoon_ds_store" / "DS Store Items.dll"
PLANT_DLL = ROOT / "assets" / "plant_tycoon_upgrades" / "Store Upgrades and Items.dll"
PX = 10                      # the stand-in font: every byte 10 pixels wide, so 56 bytes a line at most
UNICODE = 0x7E580000         # a module handle for "Unicode Text.dll"


def _needs(exe):
    ready = E is not None and E.toolchain_ready() and exe is not None and exe.is_file()
    return unittest.skipUnless(ready, "needs Unicorn, the pinned MSVC toolset and the vanilla executable")


class _Popups:
    """What both games' tests share: the emulator with Windows' few calls answered."""
    project = ""
    dll = Path()
    exe: Path | None = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.built, cls.symbols = E.build_with_map(cls.project, cls.dll, Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def emulator(self, utf8: bool = False):
        emu = E.Emulator(self.exe, self.built, self.symbols)
        thread_block(emu)                  # fs: a TEB, for gp_show's __try
        active = emu.thunk()
        emu.hook(active, lambda e: 1, 0)

        def module(e):
            name = e.wstring(e.arg(0)) if e.arg(0) else ""
            return UNICODE if utf8 and name == "Unicode Text.dll" else 0
        emu.hook_import("GetModuleHandleW", module, 4)
        emu.hook_import("GetProcAddress", lambda e: active if e.arg(0) == UNICODE else 0, 8)

        def narrow(e):
            page, text, out, cap = e.arg(0), e.wstring(e.arg(2)), e.arg(4), e.arg(5)
            data = text.encode("utf-8" if page == 65001 else "cp1252", errors="replace") + b"\0"
            if len(data) > cap:
                return 0
            e.uc.mem_write(out, data)
            return len(data)
        emu.hook_import("WideCharToMultiByte", narrow, 32)
        return emu

    @staticmethod
    def wide(emu, text: str) -> int:
        data = text.encode("utf-16-le") + b"\0\0"
        address = emu.alloc(len(data))
        emu.uc.mem_write(address, data)
        return address

    def show(self, emu, kind: int, caption: str, text: str, parent: int = 0x5CE0E000) -> int:
        return emu.call(emu.sym("_gp_show"), parent, kind, self.wide(emu, caption), self.wide(emu, text))

    def check_wrapped(self, shown: str) -> None:
        for line in shown.split("\n"):
            self.assertLessEqual(len(line.encode("utf-8")) * PX, 560, line)

    def test_no_windows_popups(self) -> None:
        data = self.dll.read_bytes()
        for name in (b"MessageBoxW", b"DialogBoxIndirectParamW", b"CreateWindowExW", b"SetDlgItemTextW"):
            self.assertNotIn(name, data)


@_needs(FISH_EXE)
class FishPopupTests(_Popups, unittest.TestCase):
    project, dll, exe = "ftfp_ds_store", FISH_DLL, FISH_EXE
    ENTRY = 0x00457340 + 0xEC * 12

    def box(self, answers=(0,), typed=("",)):
        emu = self.emulator()
        emu.answers, emu.typed, emu.boxes = list(answers), list(typed), []
        fonts, font = emu.alloc(16), emu.alloc(16)

        def init(e):
            self.assertEqual(e.arg(0), 0xEC)
            raw = e.cstring(e.read32(self.ENTRY + 4))
            e.boxes.append({"raw": raw, "text": raw.decode("cp1252", errors="replace"),
                            "german": e.cstring(e.read32(self.ENTRY + 8)).decode("cp1252", errors="replace"),
                            "cancel": e.arg(1)})
            return 0
        emu.hook(0x004221A0, init, 8)
        emu.hook(0x00401D00, lambda e: (e.boxes[-1].update(parent=e.arg(0)), e.answers.pop(0))[1], 8)
        emu.hook(0x00422440, lambda e: (e.boxes[-1].update(freed=True), 0)[1], 0)
        emu.hook(0x00418210, lambda e: fonts, 0)
        emu.hook(0x004181F0, lambda e: font if e.arg(0) == 0 else 0, 4)
        emu.hook(0x004023D0, lambda e: len(e.cstring(e.arg(0))) * PX, 8)
        emu.hook(0x004024A0, lambda e: 20, 4)
        # the field and its box
        emu.hook(0x0042A793, lambda e: e.alloc(e.arg(0)), 0)

        def field(e):
            this = e.uc.reg_read(E.X.UC_X86_REG_ECX)
            e.write32(this + 0x10, e.alloc(0x60))
            e.boxes[-1].update(field=this, field_args=tuple(e.arg(i) for i in range(8)))
            return this
        emu.hook(0x0040C1E0, field, 0x24)
        emu.hook(0x0040A960, lambda e: (e.uc.mem_write(e.arg(0), struct.pack("<4i", 200, 150, 600, 350)), 0)[1], 4)
        emu.hook(0x0040BAD0, lambda e: (e.boxes[-1].update(rect=struct.unpack("<4i", e.uc.mem_read(e.arg(0), 16))), 0)[1], 4)
        emu.hook(0x0040BC30, lambda e: (e.boxes[-1].update(limit=(e.arg(0), e.arg(1))), 0)[1], 8)
        emu.hook(0x0040BCC0, lambda e: (e.boxes[-1].update(focus=True), 0)[1], 0)
        emu.hook(0x0040BC50, lambda e: 0, 4)
        emu.hook(0x0040A9E0, lambda e: (e.boxes[-1].update(added=e.arg(0)), 0)[1], 4)

        def get(e):
            e.uc.mem_write(e.arg(0), e.typed.pop(0).encode("ascii") + b"\0")
            return 0
        emu.hook(0x0040BC90, get, 8)
        return emu

    def test_a_message_is_the_rope_box_with_its_text(self) -> None:
        emu = self.box()
        before = (emu.read32(self.ENTRY + 4), emu.read32(self.ENTRY + 8))
        self.assertEqual(self.show(emu, 0, "Time Warp", "Time is stopped. Turn time on in Options, then warp."), 1)
        box, = emu.boxes
        self.assertEqual(box["text"], "Time Warp\n\nTime is stopped. Turn time on in Options, then warp.")
        self.assertEqual(box["german"], box["text"])
        self.assertEqual((box["cancel"], box["parent"], box.get("freed")), (0, 0x5CE0E000, True))
        self.assertEqual((emu.read32(self.ENTRY + 4), emu.read32(self.ENTRY + 8)), before)     # the line is the game's again

    def test_a_question_is_ok_and_cancel(self) -> None:
        emu = self.box(answers=(0, 1))
        self.assertEqual(self.show(emu, 1, "Auto-Feeder", "Unpurchase Auto-Feeder?"), 1)
        self.assertEqual(self.show(emu, 1, "Auto-Feeder", "Unpurchase Auto-Feeder?"), 0)
        self.assertEqual([b["cancel"] for b in emu.boxes], [1, 1])

    def test_long_text_wraps_to_the_screen(self) -> None:
        emu = self.box()
        text = " ".join(["warp"] * 60) + " " + "x" * 130
        self.show(emu, 0, "Time Warp", text)
        shown = emu.boxes[0]["text"]
        self.check_wrapped(shown)
        self.assertEqual(shown.replace("\n", "").replace(" ", ""), ("Time Warp" + text).replace(" ", ""))

    def test_letters_in_the_games_encoding(self) -> None:
        emu = self.box()
        self.show(emu, 0, "Voyage", "Payé 500 $.")
        self.assertEqual(emu.boxes[0]["text"], "Voyage\n\nPayé 500 $.")
        emu = self.box()
        emu.hook_import("GetModuleHandleW", lambda e: UNICODE if e.wstring(e.arg(0)) == "Unicode Text.dll" else 0, 4)
        self.show(emu, 0, "Reise", "日本 é")
        self.assertEqual(emu.boxes[0]["raw"].decode("utf-8"), "Reise\n\n日本 é")

    def test_no_parent_no_box(self) -> None:
        emu = self.box()
        self.assertEqual(self.show(emu, 1, "Time Warp", "Warp?", parent=0), 0)
        self.assertFalse(emu.boxes)

    def ask(self, emu) -> int:
        return emu.call(emu.sym("_tw_ask_hours"), 0x5CE0E000, self.wide(emu, "Costs $500."))

    def test_hours_are_typed_in_the_games_field(self) -> None:
        emu = self.box(typed=("24",))
        self.assertEqual(self.ask(emu), 24)
        box, = emu.boxes
        self.assertTrue(box["text"].startswith("Time Warp\n\nHow many hours should pass? (1-72)\nCosts $500.\n"), box["text"])
        self.assertEqual(box["cancel"], 1)
        self.assertEqual(box["field_args"][:2], (box["field_args"][0], 0x7A1))
        self.assertEqual(box["limit"], (1, 2))
        self.assertTrue(box["focus"])
        self.assertEqual(box["added"], box["field"])
        self.assertEqual(emu.uc.mem_read(emu.read32(box["field"] + 0x10) + 0x2D, 1), b"\x01")     # digits only
        left, top, right, bottom = box["rect"]
        self.assertEqual((left, right - left, bottom - top), ((400 - 60) // 2, 60, 20))
        self.assertGreaterEqual(top, 20 + 4 * 20)                  # under the four lines of text

    def test_empty_is_one_hour_and_out_of_range_asks_again(self) -> None:
        emu = self.box(typed=("",))
        self.assertEqual(self.ask(emu), 1)
        emu = self.box(answers=(0, 0, 0), typed=("99", "5"))
        self.assertEqual(self.ask(emu), 5)
        self.assertEqual(emu.boxes[1]["text"], "Time Warp\n\nPlease type a whole number of hours from 1 to 72.")
        emu = self.box(answers=(1,))
        self.assertEqual(self.ask(emu), 0)                         # Cancel


@_needs(PLANT_EXE)
class PlantPopupTests(_Popups, unittest.TestCase):
    project, dll, exe = "ftfp_plant_upgrades", PLANT_DLL, PLANT_EXE

    def box(self, answers=(0,), values=(1,)):
        emu = self.emulator()
        emu.answers, emu.values, emu.boxes, emu.numbers = list(answers), list(values), [], []
        strings, graphics, font, sprites = (emu.alloc(16) for _ in range(4))
        yes, no = emu.text("Yes"), emu.text("No")
        emu.hook(0x0040D040, lambda e: 0, 4)

        def build(e):
            this = e.uc.reg_read(E.X.UC_X86_REG_ECX)
            e.boxes.append({"this": this, "text": e.cstring(e.arg(0)).decode("cp1252"), "a": e.arg(1),
                            "cancel": e.arg(2), "labels": (e.arg(3), e.arg(4)), "vtable": e.read32(this),
                            "arrows": []})
            e.uc.mem_write(this + 0x14, struct.pack("<4i", 0, 0, 400, 200))
            return 0
        emu.hook(0x0042A700, build, 0x14)

        def run(e):
            box = e.boxes[-1]
            box.update(parent=e.arg(0), table=[e.read32(e.read32(box["this"]) + 4 * k) for k in range(13)])
            return e.answers.pop(0)
        emu.hook(0x00401C90, run, 8)
        emu.hook(0x0042AAA0, lambda e: (e.boxes[-1].update(freed=True), 0)[1], 0)
        emu.hook(0x0044D0B0, lambda e: strings, 0)
        emu.hook(0x0044CA70, lambda e: {0x10: yes, 0x11: no}[e.arg(0)], 4)
        emu.hook(0x00407A90, lambda e: graphics, 0)
        emu.hook(0x00407D60, lambda e: font, 0)
        emu.hook(0x00402380, lambda e: len(e.cstring(e.arg(0))) * PX, 8)
        emu.hook(0x00402450, lambda e: 20, 4)
        # the field, the arrows
        emu.hook(0x0044E894, lambda e: e.alloc(e.arg(0)), 0)
        emu.hook(0x0040CCB0, lambda e: (e.boxes[-1].update(field=e.uc.reg_read(E.X.UC_X86_REG_ECX),
                                                           field_id=e.arg(1)), 0)[1], 0x24)
        emu.hook(0x0040C580, lambda e: (e.boxes[-1].update(rect=struct.unpack("<4i", e.uc.mem_read(e.arg(0), 16))), 0)[1], 4)
        emu.hook(0x0040C6E0, lambda e: (e.boxes[-1].update(limit=(e.arg(0), e.arg(1))), 0)[1], 8)
        emu.hook(0x0040C700, lambda e: (e.numbers.append((e.arg(0), e.arg(1))), 0)[1], 8)
        emu.hook(0x0040C770, lambda e: e.values.pop(0), 0)
        emu.hook(0x0040C790, lambda e: (e.boxes[-1].update(focus=True), 0)[1], 0)
        emu.hook(0x0040B400, lambda e: 0, 4)
        emu.hook(0x00420670, lambda e: sprites, 0)
        emu.hook(0x00420460, lambda e: 0x1000 + e.arg(0), 0x14)
        move = emu.thunk()
        table = emu.alloc(8)
        emu.write32(table + 4, move)

        def button(e):
            this = e.uc.reg_read(E.X.UC_X86_REG_ECX)
            e.write32(this, table)
            e.boxes[-1]["arrows"].append([e.arg(0), e.arg(1) - 0x1000])
            return this
        emu.hook(0x00401B60, button, 8)
        emu.hook(move, lambda e: (e.boxes[-1]["arrows"][-1].extend((e.arg(0), e.arg(1))), 0)[1], 8)
        emu.hook(0x0042AB20, lambda e: (e.calls.append(("stock command", e.arg(0), e.arg(1))), 1)[1], 8)
        return emu

    def test_a_message_is_the_question_box_with_ok(self) -> None:
        emu = self.box()
        self.assertEqual(self.show(emu, 0, "Extra Seed Box", "You already have all six extra seed boxes!"), 1)
        box, = emu.boxes
        self.assertEqual(box["text"], "Extra Seed Box\n\nYou already have all six extra seed boxes!")
        self.assertEqual((box["a"], box["cancel"], box["labels"]), (0, 0, (0, 0)))     # OK, the game's own label
        self.assertEqual((box["vtable"], box["parent"], box.get("freed")), (0x004692F0, 0x5CE0E000, True))

    def test_a_question_has_the_games_yes_and_no(self) -> None:
        emu = self.box(answers=(0, 1))
        self.assertEqual(self.show(emu, 1, "Add $1,000", "Buy +$1,000 for $950?"), 1)
        self.assertEqual(self.show(emu, 1, "Add $1,000", "Buy +$1,000 for $950?"), 0)
        box = emu.boxes[0]
        self.assertEqual((box["a"], box["cancel"]), (1, 1))
        self.assertEqual([emu.cstring(p) for p in box["labels"]], [b"No", b"Yes"])

    def test_long_text_wraps_to_the_screen(self) -> None:
        emu = self.box()
        text = "This plant was for sale when it died, but your nursery is full: only 15 plants can be " * 3
        self.show(emu, 0, "Revival Potion", text.strip())
        self.check_wrapped(emu.boxes[0]["text"])

    def ask(self, emu) -> int:
        return emu.call(emu.sym("_tw_ask_hours"), 0x5CE0E000, self.wide(emu, "Costs $500."))

    def test_hours_field_with_the_price_popups_arrows(self) -> None:
        emu = self.box(values=(12,))
        self.assertEqual(self.ask(emu), 12)
        box, = emu.boxes
        self.assertEqual((box["field_id"], box["limit"], box.get("focus")), (0x7A1, (1, 2), True))
        self.assertEqual(emu.numbers, [(1, 1)])                    # it shows 1 at first
        self.assertEqual([a[:2] for a in box["arrows"]], [[3, 0xDC], [4, 0xDD]])
        command = emu.sym("@gp_command@16")
        self.assertEqual(box["table"][3], command)                 # the arrows' clicks come to the DLL
        stock = struct.unpack("<13I", emu.uc.mem_read(0x004692F0, 52))
        self.assertEqual(tuple(box["table"][:3] + box["table"][4:]), stock[:3] + stock[4:])
        left, top, right, bottom = box["rect"]
        up_x, up_y = box["arrows"][0][2:]
        self.assertEqual((right - left, up_x, box["arrows"][1][2]), (60, right + 8, right + 8 + 54))
        self.assertGreaterEqual(up_y, 20 + 4 * 20)                 # under the four lines of text
        self.assertLessEqual(up_x + 104, 400)

    def test_the_arrows_step_within_1_to_72(self) -> None:
        emu = self.box()
        field = emu.alloc(0x14)
        emu.write32(emu.sym("_gp_hours_field"), field)
        command = emu.sym("@gp_command@16")
        for value, button, shown in ((1, 3, 2), (71, 3, 72), (72, 3, 72), (2, 4, 1), (1, 4, 1)):
            emu.values, emu.numbers = [value], []
            self.assertEqual(emu.call(command, 8, button, ecx=0x5D1A0000) & 0xFF, 1)
            self.assertEqual(emu.numbers, [(1, shown)])
        emu.call(command, 8, 1, ecx=0x5D1A0000)                     # OK, Cancel: the box's own
        self.assertEqual(emu.calls[-1], ("stock command", 8, 1))

    def test_out_of_range_asks_again_and_cancel_is_0(self) -> None:
        emu = self.box(answers=(0, 0, 0), values=(0, 7))
        self.assertEqual(self.ask(emu), 7)
        self.assertEqual(emu.boxes[1]["text"], "Time Warp\n\nPlease type a whole number of hours from 1 to 72.")
        self.assertEqual(emu.read32(emu.sym("_gp_hours_field")), 0)
        emu = self.box(answers=(1,))
        self.assertEqual(self.ask(emu), 0)


if __name__ == "__main__":
    unittest.main()
