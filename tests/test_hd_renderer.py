"""The HD renderer in both "Sharp Picture.dll" (native/common/hd: the Virtual Villagers Fun Patcher's HD shadow renderer,
forked for Fish Tycoon and Plant Tycoon).

* The sources: VV's shared files byte for byte; the six entries each game's table names hold those bytes in the
  vanilla executables, as whole instructions with no relative branch (the trampolines copy them); the four SDL
  imports exist.
* The real DLLs in Unicorn (tests/test_every_patch.py's World: the patched executable, the game's SDL and every
  companion, started by the executable's own startup loader): with HDScale=4 and the HD art installed, HD starts after
  the filter -- the six entries jump into the DLL and the four import slots are its -- and says so in
  "Sharp Picture.log"; with one entry changed by someone else nothing of HD is written (all or none); without HDScale
  nothing of HD is written.
"""
from __future__ import annotations

import hashlib
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

HD = ROOT / "native" / "common" / "hd"
RENDER = HD / "hd_render.h"
EXES = {"fish": ("Fish Tycoon", "Fish Tycoon.exe"), "plant": ("Plant Tycoon", "Plant Tycoon.exe")}
SLOTS = {"fish": ("SDL.dll", ("SDL_UpperBlit", "SDL_FreeSurface", "SDL_CreateRGBSurface", "SDL_RWFromMem")),
         "plant": ("SDL2.dll", ("SDL_UpperBlit", "SDL_FreeSurface", "SDL_CreateRGBSurface", "SDL_ConvertSurface"))}


def sites(game: str) -> list[tuple[int, bytes]]:
    """The entries hd_render.h hooks for `game`: (va, first bytes)."""
    text = RENDER.read_text(encoding="utf-8")
    fish, plant = text.split("#ifdef HD_FISH", 1)[1].split("#else", 1)
    block = fish if game == "fish" else plant
    table = block.split("HD_GAME_SITES[HD_SITES] = {", 1)[1].split("};", 1)[0]
    out = []
    for va, n, data in re.findall(r"\{(0x[0-9A-F]+), (\d+), \{([^}]*)\}\}", table):
        b = bytes(int(x, 16) for x in data.split(","))
        assert len(b) == int(n)
        out.append((int(va, 16), b))
    return out


def vanilla(game: str) -> Path:
    from ldw_paths import VANILLA_GAMES
    folder, exe = EXES[game]
    return VANILLA_GAMES / folder / exe


class TheSources(unittest.TestCase):
    def test_vv_files_are_byte_for_byte(self) -> None:
        for name, vv in VV_BLOB_IDS.items():
            data = (HD / name).read_bytes().replace(b"\r\n", b"\n")
            blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            self.assertEqual(blob, vv, f"{name} is not VV's (copy it again from VV's 94ebfaa, never edit it here)")

    def test_no_debug_code(self) -> None:
        for name in ("hd_render.h", "hd_art.h"):
            text = (HD / name).read_text(encoding="utf-8")
            for word in ("HD_DEBUG", "VVFP_TEST", "hd_dbg", "OutputDebugString", "VVFP_HD_TILE"):
                self.assertNotIn(word, text, name)

    @unittest.skipUnless(vanilla("fish").is_file() and vanilla("plant").is_file(), "needs the vanilla games")
    def test_the_entries_and_imports_in_the_vanilla_games(self) -> None:
        import pefile
        from capstone import CS_ARCH_X86, CS_MODE_32, Cs
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        for game in ("fish", "plant"):
            data = vanilla(game).read_bytes()
            pe = pefile.PE(data=data)
            found = sites(game)
            self.assertEqual(len(found), 6, game)
            for va, expect in found:
                off = pe.get_offset_from_rva(va - 0x400000)
                self.assertEqual(data[off:off + len(expect)], expect, f"{game} 0x{va:X}")
                ins = list(md.disasm(expect, va))
                self.assertEqual(sum(i.size for i in ins), len(expect), f"{game} 0x{va:X}: whole instructions")
                self.assertGreaterEqual(len(expect), 5)
                for i in ins:   # copied to a trampoline: nothing relative to where it was
                    self.assertFalse(i.mnemonic.startswith(("j", "call", "loop")), f"{game} 0x{va:X}")
                    self.assertNotIn("eip", i.op_str)
            lib, names = SLOTS[game]
            imports = {i.name.decode() for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll.decode().lower() == lib.lower()
                       for i in d.imports}
            for name in names:
                self.assertIn(name, imports, f"{game} {name}")


# VV's files at feat/hd-shadow-renderer-vv1 94ebfaa: their git blob ids (git rev-parse 94ebfaa:native/vvfp_sharp_picture/
# <name>; install_sites.h is native/shared/'s)
VV_BLOB_IDS = {
    "hd_math.h": "8114569500fe69363f8cac91b63fc973a8a79e98",
    "hd_registry.h": "6e7c69d89a55f971d1a426e02627882e924a32e0",
    "hd_index.h": "4a33bd15f942da3bdb9a6c835f4ba8adf73ae80a",
    "hd_shaders.hlsl": "d0f427efeded8f5d06ca8272f4d2d1ef50f5d455",
    "install_sites.h": "cf98d39b17719c3d54d298a8e9ce2f122a93c8d3",
}


# ---------------------------------------------------------------- the real DLLs, in Unicorn

def _format(w, fmt: str, args: list, wide: bool) -> str:
    """wsprintf's formats as these DLLs use them: %s (wide in the W calls) %d %u %x %X %c, flags 0 and width."""
    out, i, n = [], 0, 0
    while i < len(fmt):
        c = fmt[i]
        if c != "%":
            out.append(c)
            i += 1
            continue
        m = re.match(r"%(0?)(\d*)(l?)([sduxXc%])", fmt[i:])
        if m is None:
            raise AssertionError(f"format {fmt[i:]!r}")
        zero, width, _l, kind = m.groups()
        i += m.end()
        if kind == "%":
            out.append("%")
            continue
        value = args(n)
        n += 1
        if kind == "s":
            text = w.emu.wstring(value) if wide else w.emu.cstring(value).decode("latin-1")
        elif kind == "c":
            text = chr(value & 0xFFFF)
        elif kind == "d":
            text = str(struct.unpack("<i", struct.pack("<I", value))[0])
        elif kind == "u":
            text = str(value)
        else:
            text = format(value, kind)
        out.append(text.rjust(int(width), "0" if zero else " ") if width else text)
    return "".join(out)


def give_windows(w) -> None:
    """The Windows functions HD calls at its start that the every-patch World does not answer."""
    emu = w.emu

    def hook(lib: str, name: str, handler, pop: int) -> None:
        key = (lib.lower(), name)
        if key in w.thunks:
            emu.hook(w.thunks[key], handler, pop)

    def printf(wide: bool, valist: bool):
        def handler(e) -> int:
            target = e.arg(0)
            fmt = e.wstring(e.arg(1)) if wide else e.cstring(e.arg(1)).decode("latin-1")
            if valist:
                base = e.arg(2)
                args = lambda k: e.read32(base + 4 * k)                    # noqa: E731
            else:
                args = lambda k: e.arg(2 + k)                              # noqa: E731
            text = _format(w, fmt, args, wide)
            e.uc.mem_write(target, text.encode("utf-16-le") + b"\0\0" if wide else text.encode("latin-1") + b"\0")
            return len(text)
        return handler

    def virtual_alloc(e) -> int:
        size = (e.arg(1) + 0xFFF) & ~0xFFF
        at = emu.alloc(size + 0x1000)
        at = (at + 0xFFF) & ~0xFFF
        e.uc.mem_write(at, bytes(size))
        return at

    def local_time(e) -> int:
        e.uc.mem_write(e.arg(0), struct.pack("<8H", 2026, 12, 6, 12, 12, 0, 0, 0))
        return 0

    def file_pointer(e) -> int:
        h = w.handles[e.arg(0)]
        h["at"] = {0: 0, 1: h["at"], 2: len(h["data"])}[e.arg(3)] + struct.unpack("<i", struct.pack("<I", e.arg(1)))[0]
        return h["at"]

    def file_size(e) -> int:
        return len(w.handles[e.arg(0)]["data"])

    # SDL 1.2's C runtime (msvcrt): Fish's HD makes one 1x1 surface at its start (the format its art converts to)
    hook("msvcrt.dll", "malloc", lambda e: w._alloc(e.arg(0)), 0)
    hook("msvcrt.dll", "calloc", lambda e: w._alloc(e.arg(0) * e.arg(1)), 0)
    hook("msvcrt.dll", "free", lambda e: 0, 0)
    hook("msvcrt.dll", "memset", lambda e: (e.uc.mem_write(e.arg(0), bytes([e.arg(1) & 0xFF]) * e.arg(2)),
                                            e.arg(0))[1], 0)
    hook("msvcrt.dll", "memcpy", lambda e: (e.uc.mem_write(e.arg(0), bytes(e.uc.mem_read(e.arg(1), e.arg(2)))),
                                            e.arg(0))[1], 0)
    for lib in ("USER32.dll", "user32.dll"):
        hook(lib, "wsprintfW", printf(True, False), 0)
        hook(lib, "wsprintfA", printf(False, False), 0)
        hook(lib, "wvsprintfA", printf(False, True), 12)
    for lib in ("KERNEL32.dll", "kernel32.dll"):
        hook(lib, "VirtualAlloc", virtual_alloc, 16)
        hook(lib, "GetLocalTime", local_time, 4)
        hook(lib, "SetFilePointer", file_pointer, 16)
        hook(lib, "GetFileSize", file_size, 8)
        hook(lib, "lstrcpyW", lambda e: (e.uc.mem_write(e.arg(0), e.wstring(e.arg(1)).encode("utf-16-le") + b"\0\0"),
                                         e.arg(0))[1], 8)
        hook(lib, "lstrlenW", lambda e: len(e.wstring(e.arg(0))) if e.arg(0) else 0, 4)
        hook(lib, "lstrlenA", lambda e: len(e.cstring(e.arg(0))) if e.arg(0) else 0, 4)
        hook(lib, "lstrcpynA", lambda e: (e.uc.mem_write(e.arg(0), e.cstring(e.arg(1))[:e.arg(2) - 1] + b"\0"),
                                          e.arg(0))[1], 12)


class HdBuild:
    """A built copy with the filter (and, in Fish Tycoon, Maximizable Window), its "Sharp Picture.ini" saying
    HDScale=4 and the 4x HD art installed by the packager, as the patcher writes them."""
    _made: dict = {}

    @classmethod
    def get(cls, game: str, hd: bool):
        key = (game, hd)
        if key not in cls._made:
            import fp_hd_art
            import test_every_patch as T
            m = T.manifest(game)
            enabled = T.with_requirements(m, {"sharp_picture"})
            tag = frozenset(enabled | {f"__hd_renderer_{int(hd)}__"})
            if (game, tag) not in T._BUILDS:
                T._BUILDS[(game, tag)] = T.Build(game, enabled)
            b = T._BUILDS[(game, tag)]
            ini = b.dll_folder / "Sharp Picture.ini"
            text = ini.read_text(encoding="latin-1") if ini.is_file() else "[Sharp Picture]\r\n"
            if hd and "HDScale=" not in text:
                ini.write_text(text.rstrip("\r\n") + "\r\nHDScale=4\r\n", encoding="latin-1", newline="")
                fp_hd_art.install(game, 4, b.folder)
            cls._made[key] = b
        return cls._made[key]


def _vanilla_needed():
    try:
        import test_every_patch as T
    except Exception:                                                     # noqa: BLE001
        return False
    return all(d.is_dir() for d in T.VANILLA_DIRS.values())


@unittest.skipUnless(_vanilla_needed(), "needs the vanilla games")
class TheRealDlls(unittest.TestCase):
    def world(self, game: str, hd: bool, change=None):
        import test_every_patch as T
        w = T.World(HdBuild.get(game, hd))
        give_windows(w)
        if change is not None:
            change(w)
        w.run_loader()
        return w

    def log(self, w) -> str:
        return w.log("Sharp Picture.dll") or ""

    def state(self, w, game: str):
        """(each entry's first 5 bytes, each of the four slots' value) now."""
        lib, names = SLOTS[game]
        slots = [w.emu.read32(self.slot(w, lib, name)) for name in names]
        return [bytes(w.uc.mem_read(va, 5)) for va, _b in sites(game)], slots

    def slot(self, w, lib: str, name: str) -> int:
        import pefile
        pe = pefile.PE(data=w.exe_data, fast_load=False)
        for d in pe.DIRECTORY_ENTRY_IMPORT:
            if d.dll.decode().lower() == lib.lower():
                for i in d.imports:
                    if i.name and i.name.decode() == name:
                        return i.address
        raise AssertionError(name)

    def test_hd_starts_after_the_filter_all_hooks(self) -> None:
        for game in ("fish", "plant"):
            with self.subTest(game=game):
                w = self.world(game, True)
                dll = w.companions["Sharp Picture.dll"]
                self.assertIn("Sharp Picture: installed", self.log(w))
                self.assertIn("HD Graphics: on\r\n", self.log(w))
                entries, slots = self.state(w, game)
                for (va, _b), now in zip(sites(game), entries):
                    self.assertEqual(now[0], 0xE9, f"0x{va:X}")
                    target = va + 5 + struct.unpack("<i", now[1:5])[0]
                    self.assertTrue(dll.contains(target), f"0x{va:X} jumps to 0x{target:X}")
                for value in slots:
                    self.assertTrue(dll.contains(value), hex(value))
                log = bytes(w.files[str(w.build.dll_folder / "HD Graphics Log.txt").lower()][1]).decode("latin-1")
                self.assertRegex(log, r"HD Graphics 4x started: \d+ HD pictures installed")

    def test_all_or_none(self) -> None:
        for game in ("fish", "plant"):
            with self.subTest(game=game):
                va = sites(game)[3][0]                                    # the rectangle fill's entry

                def change(w, va=va):
                    w.uc.mem_write(va + 4, b"\x57")                       # another patch's byte there
                w = self.world(game, True, change)
                self.assertIn("Sharp Picture: installed", self.log(w))
                self.assertIn("HD Graphics: not started", self.log(w))
                entries, slots = self.state(w, game)
                for (site_va, expect), now in zip(sites(game), entries):
                    self.assertEqual(now, (expect if site_va != va else expect[:4] + b"\x57")[:5], hex(site_va))
                dll = w.companions["Sharp Picture.dll"]
                for value in slots:
                    self.assertFalse(dll.contains(value), hex(value))

    def test_off_without_hdscale(self) -> None:
        for game in ("fish", "plant"):
            with self.subTest(game=game):
                w = self.world(game, False)
                self.assertIn("Sharp Picture: installed", self.log(w))
                self.assertIn("HD Graphics: off", self.log(w))
                entries, slots = self.state(w, game)
                self.assertEqual(entries, [b[:5] for _va, b in sites(game)])
                dll = w.companions["Sharp Picture.dll"]
                for value in slots:
                    self.assertFalse(dll.contains(value), hex(value))


if __name__ == "__main__":
    unittest.main()
