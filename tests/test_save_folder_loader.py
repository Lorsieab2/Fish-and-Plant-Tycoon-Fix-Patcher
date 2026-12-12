"""Custom save folder: the setting, and the startup loader that loads "FTFP Save Folder.dll" first.

The DLL is the Virtual Villagers Fun Patcher's native/vvfp_save_folder/ byte for byte; its export is
VvfpStartup(int, unsigned), __stdcall, so the loader pushes two zeros before calling it (every other
companion's FtfpStartup takes none). The stub itself runs here in Unicorn with fake kernel32 functions:
the DLLs are loaded in order, each startup export is called with its own arguments, and WinMain is
reached with the stack exactly as the C runtime left it. Skipped without Unicorn.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import ds_fish_loader as L  # noqa: E402
import fish_patcher  # noqa: E402

try:
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
except ImportError:          # Unicorn is not installed
    Uc = None

DLL = ROOT / "assets" / "save_folder" / L.SAVE_FOLDER_DLL
NATIVE = ROOT / "native" / "vvfp_save_folder"


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


class SettingTests(unittest.TestCase):
    def test_a_default_loader_tail_pinned_by_size_and_hash(self) -> None:
        data = DLL.read_bytes()
        for game in ("fish", "plant"):
            m = manifest(game)
            setting = next(s for s in m["settings"] if s["id"] == L.SAVE_FOLDER_SETTING)
            self.assertTrue(setting["default"])
            self.assertEqual(setting["companion"]["loader_tail"], L.SAVE_FOLDER_DLL)
            entry = setting["companion"]["files"][0]
            self.assertEqual(entry["destination"], f"{game.title()} Tycoon Fix Patcher DLLs/{L.SAVE_FOLDER_DLL}")
            self.assertEqual(entry["size"], len(data))
            self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest().upper())
            self.assertNotIn(L.SAVE_FOLDER_SETTING, fish_patcher.pin_settings(m, {L.SAVE_FOLDER_SETTING}))

    def test_the_source_names_no_game_and_exports_vvfpstartup(self) -> None:
        source = (NATIVE / "vvfp_save_folder.c").read_text(encoding="utf-8")
        self.assertIn("void __stdcall VvfpStartup(int game, unsigned int shipped)", source)
        self.assertIn("VvfpStartup=_VvfpStartup@8", (NATIVE / "vvfp_save_folder.def").read_text(encoding="utf-8"))
        for word in ("Fish", "Plant", "FTFP"):
            self.assertNotIn(word, source)


class OrderTests(unittest.TestCase):
    def test_it_goes_before_every_other_companion(self) -> None:
        p = L.with_tails("fish", L.fish_profile({"extra_tanks", "ds_fish"}),
                         [L.TRANSLATIONS_DLL, L.SAVE_FOLDER_DLL, L.UNICODE_DLL])
        self.assertEqual(p.dll_names, (L.SAVE_FOLDER_DLL, "Extra Tanks.dll", L.UNICODE_DLL, L.TRANSLATIONS_DLL))
        alone = L.with_tails("plant", None, [L.SAVE_FOLDER_DLL])
        self.assertEqual(alone.dll_names, (L.SAVE_FOLDER_DLL,))

    def test_loaders_without_it_keep_their_bytes(self) -> None:
        # no new export string, no pushes: every existing pin stays valid
        for profile in (L.FISH, L.with_tails("plant", L.plant_profile({"new_flowers"}), [L.TRANSLATIONS_DLL])):
            block = L._block(0x00460000, profile)
            self.assertNotIn(b"VvfpStartup", block)
            self.assertNotIn(b"\x6A\x00\x6A\x00\xFF\xD0", block)


BASE_ESP = 0x0010F000
FAKES = 0x70000000


@unittest.skipUnless(Uc is not None, "needs Unicorn")
class StubTests(unittest.TestCase):
    def run_stub(self, game: str, dll_names: list[str], base=None, refuse: str | None = None):
        profile = L.with_tails(game, base, dll_names)
        block_va = {"fish": 0x00460000, "plant": 0x004AE000}[game]
        block = L._block(block_va, profile)
        _, code_offset = L._layout(profile)
        emu = Uc(UC_ARCH_X86, UC_MODE_32)
        emu.mem_map(0x00400000, 0x00200000)            # the image: IAT, the block, WinMain
        emu.mem_map(0x00100000, 0x00010000)            # the stack
        emu.mem_map(FAKES, 0x1000)
        emu.mem_write(block_va, block)
        # each fake: the hook does the work, then "ret n" pops its stdcall arguments
        fakes = {"GetModuleHandleA": 4, "GetProcAddress": 8, "GetModuleFileNameW": 12, "LoadLibraryExW": 12,
                 "FtfpStartup": 0, "VvfpStartup": 8}
        address = {}
        for index, (name, pops) in enumerate(fakes.items()):
            at = FAKES + index * 0x10
            address[name] = at
            emu.mem_write(at, b"\xC2" + struct.pack("<H", pops) if pops else b"\xC3")
        emu.mem_write(profile.get_module_handle_a_iat, struct.pack("<I", address["GetModuleHandleA"]))
        emu.mem_write(profile.get_proc_address_iat, struct.pack("<I", address["GetProcAddress"]))
        calls: list[tuple] = []
        loaded: dict[int, str] = {}

        def arg(n: int) -> int:
            esp = emu.reg_read(X.UC_X86_REG_ESP)
            return struct.unpack("<I", emu.mem_read(esp + 4 + 4 * n, 4))[0]

        def cstring(va: int) -> str:
            return bytes(emu.mem_read(va, 64)).split(b"\0")[0].decode("ascii")

        def wstring(va: int) -> str:
            raw = bytes(emu.mem_read(va, 0x410))
            return raw[: raw.index(b"\0\0") + (raw.index(b"\0\0") % 2)].decode("utf-16-le")

        def hook(uc, at, size, user):
            if at == address["GetModuleHandleA"]:
                uc.reg_write(X.UC_X86_REG_EAX, 0x7C000000)
            elif at == address["GetProcAddress"]:
                name = cstring(arg(1))
                handle = arg(0)
                calls.append(("GetProcAddress", loaded.get(handle, "kernel32"), name))
                uc.reg_write(X.UC_X86_REG_EAX, address.get(name, 0))
            elif at == address["GetModuleFileNameW"]:
                path = "C:\\Games\\Fish Tycoon\\Fish Tycoon.exe".encode("utf-16-le") + b"\0\0"
                uc.mem_write(arg(1), path)
                uc.reg_write(X.UC_X86_REG_EAX, len(path) // 2 - 1)
            elif at == address["LoadLibraryExW"]:
                path = wstring(arg(0))
                name = path.rsplit("\\", 1)[1]
                calls.append(("LoadLibraryExW", path))
                handle = 0 if name == refuse else 0x7D000000 + len(loaded) * 0x10000
                if handle:
                    loaded[handle] = name
                uc.reg_write(X.UC_X86_REG_EAX, handle)
            elif at == address["FtfpStartup"]:
                calls.append(("FtfpStartup",))
            elif at == address["VvfpStartup"]:
                calls.append(("VvfpStartup", arg(0), arg(1)))

        emu.hook_add(UC_HOOK_CODE, hook, begin=FAKES, end=FAKES + 0xFFF)
        esp = BASE_ESP
        for reg, value in ((X.UC_X86_REG_EBX, 0x1111), (X.UC_X86_REG_ESI, 0x2222), (X.UC_X86_REG_EDI, 0x3333),
                           (X.UC_X86_REG_EBP, 0x4444)):
            emu.reg_write(reg, value)
        emu.reg_write(X.UC_X86_REG_ESP, esp)
        emu.emu_start(block_va + code_offset, profile.winmain_va, count=100000)
        self.assertEqual(emu.reg_read(X.UC_X86_REG_EIP), profile.winmain_va)
        self.assertEqual(emu.reg_read(X.UC_X86_REG_ESP), esp, "the stack is exactly as the C runtime left it")
        for reg, value in ((X.UC_X86_REG_EBX, 0x1111), (X.UC_X86_REG_ESI, 0x2222), (X.UC_X86_REG_EDI, 0x3333),
                           (X.UC_X86_REG_EBP, 0x4444)):
            self.assertEqual(emu.reg_read(reg), value)
        return calls

    def test_alone_it_is_loaded_and_called_with_two_zeros(self) -> None:
        calls = self.run_stub("plant", [L.SAVE_FOLDER_DLL])
        self.assertIn(("LoadLibraryExW", "C:\\Games\\Fish Tycoon\\Plant Tycoon Fix Patcher DLLs\\" + L.SAVE_FOLDER_DLL),
                      calls)
        self.assertIn(("VvfpStartup", 0, 0), calls)
        self.assertNotIn(("FtfpStartup",), calls)

    def test_first_then_every_other_companion_with_its_own_export(self) -> None:
        calls = self.run_stub("fish", [L.SAVE_FOLDER_DLL, L.TRANSLATIONS_DLL], base=L.FISH)
        startups = [c for c in calls if c[0] in ("LoadLibraryExW", "VvfpStartup", "FtfpStartup")]
        folder = "C:\\Games\\Fish Tycoon\\Fish Tycoon Fix Patcher DLLs\\"
        self.assertEqual(startups, [
            ("LoadLibraryExW", folder + L.SAVE_FOLDER_DLL), ("VvfpStartup", 0, 0),
            ("LoadLibraryExW", folder + "DS Exclusive Fish.dll"), ("FtfpStartup",),
            ("LoadLibraryExW", folder + L.TRANSLATIONS_DLL), ("FtfpStartup",),
        ])
        self.assertIn(("GetProcAddress", L.SAVE_FOLDER_DLL, "VvfpStartup"), calls)
        self.assertIn(("GetProcAddress", "DS Exclusive Fish.dll", "FtfpStartup"), calls)

    def test_a_missing_save_folder_dll_still_starts_the_others(self) -> None:
        calls = self.run_stub("fish", [L.SAVE_FOLDER_DLL], base=L.FISH, refuse=L.SAVE_FOLDER_DLL)
        self.assertNotIn(("VvfpStartup", 0, 0), calls)
        self.assertIn(("FtfpStartup",), calls)


if __name__ == "__main__":
    unittest.main()
