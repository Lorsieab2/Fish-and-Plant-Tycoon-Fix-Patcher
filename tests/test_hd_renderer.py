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
* Drawing, with the real hooks and a Direct3D 9Ex answered in Python (FakeD3D: every call recorded): the game's
  loader loads a picture index.txt lists and one it does not, the game's Ex blitter draws both (alpha 0.5) and the
  frame ends (Fish: SDL_Flip; Plant: SDL_UpdateTexture ... SDL_RenderPresent).  The first frame starts HD (the
  filter shows it); the second is HD's: the listed picture from its 4x BC3 art, the unlisted one from its own
  pixels, each at 4x its place in the 4x screen target, shown through the AI 4K Filter's fit with Strength 50 (HD
  and the filter together), or Pixel-Sharp (Style=pixel-sharp, the patcher's line with the filter off).  The
  game's own CPU drawing is not run (each body returns at once): what is checked is what HD records and draws.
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
            self.assertEqual(blob, vv, f"{name} is not VV's (copy it again from VV's 2705a5d1, never edit it here)")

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


# VV's files at 2705a5d1 (the fork's 94ebfaa brought up to date): their git blob ids (git rev-parse 2705a5d1:native/vvfp_sharp_picture/
# <name>; install_sites.h is native/shared/'s)
VV_BLOB_IDS = {
    "hd_math.h": "22284dfa62e72689c83fc11d26c219f2f1f88d09",
    "hd_registry.h": "ff1a9f67db6331cbb4e0b8898fe4662584b4960e",
    "hd_index.h": "5148f2aa0d081b783fbf61445a14038b7e621cb6",
    "hd_shaders.hlsl": "eb9155c7db6205cb6871022695fd4ff08fd4cbee",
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

    def memory_status(e) -> int:   # GlobalMemoryStatusEx: a 4 GB address space, 3.5 GB of it free
        e.uc.mem_write(e.arg(0) + 40, struct.pack("<QQ", 4096 << 20, 3584 << 20))   # ullTotalVirtual, ullAvailVirtual
        return 1

    def counter(e) -> int:         # QueryPerformanceCounter: 1 us a call (the upload's per-frame time stays tiny)
        w.tick += 1
        e.uc.mem_write(e.arg(0), struct.pack("<Q", w.tick))
        return 1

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
        # the art's loading thread: none here (CreateThread fails), so each load runs in the frame that asks
        hook(lib, "InitializeCriticalSection", lambda e: 0, 4)
        hook(lib, "CreateEventW", lambda e: 0x4E4E, 16)
        hook(lib, "CreateThread", lambda e: 0, 24)
        hook(lib, "SetEvent", lambda e: 1, 4)
        hook(lib, "GlobalMemoryStatusEx", memory_status, 4)
        hook(lib, "QueryPerformanceCounter", counter, 4)
        hook(lib, "lstrcpyW", lambda e: (e.uc.mem_write(e.arg(0), e.wstring(e.arg(1)).encode("utf-16-le") + b"\0\0"),
                                         e.arg(0))[1], 8)
        hook(lib, "lstrcpynW", lambda e: (e.uc.mem_write(e.arg(0), e.wstring(e.arg(1))[:e.arg(2) - 1]
                                                         .encode("utf-16-le") + b"\0\0"), e.arg(0))[1], 12)
        hook(lib, "lstrcmpiW", lambda e: 0 if e.wstring(e.arg(0)).lower() == e.wstring(e.arg(1)).lower() else 1, 8)
        hook(lib, "lstrlenW", lambda e: len(e.wstring(e.arg(0))) if e.arg(0) else 0, 4)
        hook(lib, "lstrlenA", lambda e: len(e.cstring(e.arg(0))) if e.arg(0) else 0, 4)
        hook(lib, "lstrcpynA", lambda e: (e.uc.mem_write(e.arg(0), e.cstring(e.arg(1))[:e.arg(2) - 1] + b"\0"),
                                          e.arg(0))[1], 12)


class HdBuild:
    """A built copy with the filter (and, in Fish Tycoon, Maximizable Window), its "Sharp Picture.ini" saying
    HDScale=4 and the 4x HD art installed by the packager, as the patcher writes them."""
    _made: dict = {}

    @classmethod
    def get(cls, game: str, hd: bool, variant: str = ""):
        key = (game, hd, variant)
        if key not in cls._made:
            import fp_hd_art
            import test_every_patch as T
            m = T.manifest(game)
            enabled = T.with_requirements(m, {"sharp_picture"})
            tag = frozenset(enabled | {f"__hd_renderer_{int(hd)}{variant}__"})
            if (game, tag) not in T._BUILDS:
                T._BUILDS[(game, tag)] = T.Build(game, enabled)
            b = T._BUILDS[(game, tag)]
            ini = b.dll_folder / "Sharp Picture.ini"
            text = ini.read_text(encoding="latin-1") if ini.is_file() else "[Sharp Picture]\r\n"
            if hd and "HDScale=" not in text:
                ini.write_text(text.rstrip("\r\n") + "\r\nHDScale=4\r\n", encoding="latin-1", newline="")
                fp_hd_art.install(game, 4, b.folder)
            if variant.startswith("draw"):
                draw_art(b)
            if variant == "draw-pixel-sharp":   # the filter off (or Pixel-Sharp chosen): the patcher's Style line
                text = ini.read_text(encoding="latin-1")
                text = re.sub(r"Style=[^\r\n]*", "Style=pixel-sharp", text)
                ini.write_text(text, encoding="latin-1", newline="")
            if variant == "draw-stretch":   # Stretch to Screen
                text = ini.read_text(encoding="latin-1")
                text = re.sub(r"Stretch=[^\r\n]*\r\n", "", text).rstrip("\r\n") + "\r\nStretch=1\r\n"
                ini.write_text(text, encoding="latin-1", newline="")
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


# ---------------------------------------------------------------- drawing: a listed picture, an unlisted one, the filter

D3D9_H = Path(r"C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0\shared\d3d9.h")
DXT5, A8R8G8B8, X8R8G8B8 = 0x35545844, 21, 22
SWAPEFFECT_DISCARD, SWAPEFFECT_FLIPEX = 1, 5
POOL_DEFAULT, POOL_SYSTEMMEM = 0, 2
USAGE_RENDERTARGET, USAGE_DYNAMIC = 1, 0x200
LISTED, UNLISTED = "hdtest.png", "notlisted.png"
GAME_BYTES = b"the game's own hdtest.png, as the art was made from it"


def draw_art(b) -> None:
    """The 4x art folder holds one picture of our own: hdtest.png, 8x8, its 32x32 art a BC3 .dds (every block the
    same), made from the game's loose file of that name (its FNV in index.txt)."""
    folder = b.dll_folder / "HD Art" / "4x"
    blocks = bytes.fromhex("ffff0000000000000000ff00ff00ff00") * 64
    header = bytearray(128)
    header[0:4] = b"DDS "
    struct.pack_into("<7I", header, 4, 124, 0x81007, 32, 32, len(blocks), 0, 1)
    struct.pack_into("<2I4s", header, 76, 32, 4, b"DXT5")
    (folder / "hdtest.dds").write_bytes(bytes(header) + blocks)
    fnv = 2166136261
    for byte in GAME_BYTES:
        fnv = ((fnv ^ byte) * 16777619) & 0xFFFFFFFF
    (b.folder / LISTED).write_bytes(GAME_BYTES)
    (folder / "index.txt").write_text(
        "\t".join(["P", LISTED, "hdtest.dds", "0", "8", "8", "32", "32", "8", "8", "1", "1", "0", f"{fnv:08x}"])
        + "\n", encoding="ascii", newline="")


def d3d_interfaces() -> dict[str, list[tuple[str, int]]]:
    """Each interface's methods in vtable order, with their argument count (after `this`), from the SDK's d3d9.h."""
    text = D3D9_H.read_text(encoding="latin-1")
    out = {}
    for m in re.finditer(r"DECLARE_INTERFACE_\((\w+),\s*\w+\)\s*\{(.*?)\n\};", text, re.S):
        methods = []
        for name, params in re.findall(r"STDMETHOD_?\((?:[^,()]+,\s*)?(\w+)\)\((THIS_?[^)]*)\)", m.group(2)):
            n = 0 if params.strip() == "THIS" else params.count(",") + 1
            methods.append((name, n))
        out[m.group(1)] = methods
    return out


def shader_code(e, at: int) -> bytes:
    """A shader's bytes to its end token, comments (which may hold anything) stepped over by their length."""
    code, i = bytes(e.uc.mem_read(at, 0x4000)), 4
    while True:
        token = struct.unpack_from("<I", code, i)[0]
        i += 4
        if token == 0x0000FFFF:
            return code[:i]
        if token & 0xFFFF == 0xFFFE:
            i += 4 * (token >> 16)


def texel_reads(code: bytes) -> int:
    """How many texture reads (tex 0x42, texldl 0x5F) a shader model 3 shader holds."""
    i, n = 4, 0
    while True:
        token = struct.unpack_from("<I", code, i)[0]
        op = token & 0xFFFF
        if op == 0xFFFF:
            return n
        n += op in (0x42, 0x5F)
        i += 4 + 4 * (token >> 16 if op == 0xFFFE else token >> 24 & 0xF)


class FakeD3D:
    """Direct3D 9Ex as the two devices (the filter's, HD's) see it: every object a vtable of thunks answered here;
    each device call recorded (device, method, arguments)."""

    def __init__(self, w) -> None:
        self.w, self.emu = w, w.emu
        self.ifaces = d3d_interfaces()
        self.vtables: dict[str, int] = {}
        self.objects: dict[int, dict] = {}
        self.calls: list[tuple[int, str, list[int]]] = []
        self.devices: list[int] = []
        handle = 0x7E000000
        w.system["d3d9.dll"] = handle
        self.emu.hook(w.thunk("d3d9.dll", "Direct3DCreate9Ex"), self.create9ex, 8)

    def make(self, iface: str, **info) -> int:
        if iface not in self.vtables:
            methods = self.ifaces[iface]
            table = self.emu.alloc(4 * len(methods))
            for i, (name, n) in enumerate(methods):
                thunk = self.emu.thunk()
                self.emu.hook(thunk, lambda e, iface=iface, name=name, n=n: self.method(e, iface, name, n),
                              4 * (n + 1))
                self.emu.write32(table + 4 * i, thunk)
            self.vtables[iface] = table
        obj = self.emu.alloc(16)
        self.emu.write32(obj, self.vtables[iface])
        self.objects[obj] = dict(info, iface=iface)
        return obj

    def create9ex(self, e) -> int:
        e.write32(e.arg(1), self.make("IDirect3D9Ex"))
        return 0

    def shader(self, e, at: int) -> str:
        code = bytes(e.uc.mem_read(at, 0x4000))
        for tag, words in (("ps_box", (b"hd_spans",)), ("fit_columns", (b"strength", b"fitKernel")),
                           ("fit_rows", (b"fitKernel",)), ("pixel_sharp", (b"fitMap",))):
            if all(word in code[:code.find(b"\xff\xff\x00\x00") + 4] for word in words):
                return tag
        return "other"

    def method(self, e, iface: str, name: str, n: int) -> int:
        this = e.arg(0)
        args = [e.arg(1 + i) for i in range(n)]
        out = 0
        if iface.startswith("IDirect3DDevice9"):
            self.calls.append((this, name, args))
        if name == "Release" or name == "AddRef":
            return 0
        if iface == "IDirect3D9Ex":
            if name == "GetDeviceCaps":
                e.uc.mem_write(args[2], struct.pack("<I", 0xFFFF0300) * 76)
            elif name == "CreateDeviceEx":
                dev = self.make("IDirect3DDevice9Ex", pp=bytes(e.uc.mem_read(args[4], 56)))
                self.devices.append(dev)
                e.write32(args[6], dev)
            return 0
        if name == "CreateTexture":
            w_, h_, _levels, usage, fmt, pool, out_at = args[:7]
            tex = self.make("IDirect3DTexture9", w=w_, h=h_, usage=usage, fmt=fmt, pool=pool, device=this)
            e.write32(out_at, tex)
        elif name in ("CreatePixelShader", "CreateVertexShader"):
            e.write32(args[1], self.make("IDirect3DPixelShader9", tag=self.shader(e, args[0]),
                                             code=shader_code(e, args[0])))
        elif name == "CreateVertexDeclaration":
            e.write32(args[1], self.make("IDirect3DVertexDeclaration9"))
        elif name == "CreateQuery":
            return 0x80004005                                             # no timing queries: no step-down
        elif name == "GetBackBuffer":
            e.write32(args[3], self.make("IDirect3DSurface9", back=True))
        elif name == "GetSurfaceLevel":
            e.write32(args[1], self.make("IDirect3DSurface9", texture=this))
        elif name == "CreateOffscreenPlainSurface":
            w_, h_, fmt, pool, out_at = args[:5]
            if fmt == DXT5:
                return 0x8876086C       # D3DERR_INVALIDCALL: Intel's driver makes no compressed plain surface
            e.write32(out_at, self.make("IDirect3DSurface9", w=w_, h=h_, fmt=fmt, pool=pool, device=this))
        elif name == "LockRect":
            info = self.objects[this]
            locked = args[0] if iface == "IDirect3DSurface9" else args[1]   # a texture's has its level first
            if "bits" not in info:
                info["bits"] = self.w._alloc(info["w"] * info["h"] * 4 + 64)
            e.write32(locked, info["w"] * 4)
            e.write32(locked + 4, info["bits"])
        elif name == "DrawPrimitiveUP":
            kind, count, data, stride = args
            size = (count * 3 if kind == 4 else count + 2) * stride
            self.calls[-1] = (this, name, args + [bytes(e.uc.mem_read(data, size))])
        elif name == "ResetEx":
            self.calls[-1] = (this, name, args + [bytes(e.uc.mem_read(args[0], 56))])
        elif name == "SetPixelShaderConstantF":
            self.calls[-1] = (this, name, args + [struct.unpack(f"<{4 * args[2]}f",
                                                                bytes(e.uc.mem_read(args[1], 16 * args[2])))])
        return out

    def on(self, device: int, name: str) -> list[list]:
        return [a for d, n, a in self.calls if d == device and n == name]


class Picture:
    """An SDL surface of the game in emulator memory: SDL 1.2's (Fish) or SDL 2.0.3's (Plant)."""

    def __init__(self, w, game: str, width: int, height: int, alpha: bool, flags: int = 0) -> None:
        emu = w.emu
        self.pixels = w._alloc(width * height * 4)
        self.address = s = w._alloc(0x60)
        fmt = w._alloc(0x40)
        if game == "fish":
            emu.write32(s, flags)
            emu.uc.mem_write(fmt + 4, bytes([32, 4]))
            emu.uc.mem_write(fmt + 0x10, struct.pack("<4I", 0xFF0000, 0xFF00, 0xFF, 0xFF000000 if alpha else 0))
            emu.uc.mem_write(fmt + 0x24, b"\xff")
            emu.uc.mem_write(s + 0x10, struct.pack("<H", width * 4))
            emu.uc.mem_write(s + 0x20, struct.pack("<hhHH", 0, 0, width, height))
        else:
            emu.write32(fmt, 0x16362004 if alpha else 0x16161804)
            emu.write32(s + 16, width * 4)
            emu.uc.mem_write(s + 36, struct.pack("<4i", 0, 0, width, height))
        emu.write32(s + 4, fmt)
        emu.write32(s + 8, width)
        emu.write32(s + 12, height)
        emu.write32(s + 20, self.pixels)


GAME = {   # the loader's and the Ex blitter's bodies (after the copied entry), the gfx clip, the frame
    "fish": {"loader": 0x409AB0, "loader_frame": 0x140, "ex": 0x4041C0, "ex_frame": 0x4C, "clip": 0x38},
    "plant": {"loader": 0x40A4D0, "loader_frame": 0x140, "ex": 0x404610, "ex_frame": 0x5C, "clip": 0x60},
}


@unittest.skipUnless(_vanilla_needed() and D3D9_H.is_file(), "needs the vanilla games and the Windows SDK's d3d9.h")
class Drawing(unittest.TestCase):
    """Two frames of each game, with the real hooks: the first starts HD (the filter shows it), the second draws a
    listed picture and an unlisted one with the game's Ex blitter (alpha 0.5) and is shown by HD through the filter."""

    def run_game(self, game: str, variant: str = "draw", client: tuple[int, int] = (1600, 1200)):
        import test_every_patch as T
        w = T.World(HdBuild.get(game, True, variant))
        give_windows(w)
        d3d = FakeD3D(w)
        emu, g = w.emu, GAME[game]
        hwnd = 0x00C0FFEE
        sdl = next(m for m in w.modules if m.name.lower() == ("sdl.dll" if game == "fish" else "sdl2.dll"))

        def at_export(name: str, handler) -> None:
            emu.hook(sdl.exports[name], handler, 0)

        def user32(name: str, handler, pop: int) -> None:
            key = ("user32.dll", name)
            if key in w.thunks:
                emu.hook(w.thunks[key], handler, pop)

        user32("IsIconic", lambda e: 0, 4)
        user32("GetClientRect", lambda e: (e.uc.mem_write(e.arg(1), struct.pack("<4i", 0, 0, *client)), 1)[1], 8)
        user32("SetWindowLongA", lambda e: 0x1234, 12)
        w.run_loader()
        self.assertIn("HD Graphics: on\r\n", w.log("Sharp Picture.dll") or "")

        screen = self.screen = Picture(w, game, 800, 600, alpha=game == "plant")
        listed = Picture(w, game, 8, 8, alpha=True, flags=0x10000)
        unlisted = Picture(w, game, 8, 8, alpha=True, flags=0x10000)
        # the game's own CPU drawing is not run here: each body returns at once (the loader with its picture)
        loader_body = g["loader"] + 6
        ex_body = g["ex"] + 5
        emu.uc.mem_write(ex_body, b"\x83\xC4" + bytes([g["ex_frame"]]) + b"\xC2\x28\x00")
        images, cell = {}, w._alloc(4)
        # mov eax, [cell]; mov [ecx], eax; add esp, frame; mov al, 1; ret 4 (code written once: Unicorn keeps
        # translated code, so the picture is read from a cell)
        emu.uc.mem_write(loader_body, b"\xA1" + struct.pack("<I", cell) + b"\x89\x01\x81\xC4"
                         + struct.pack("<I", g["loader_frame"]) + b"\xB0\x01\xC2\x04\x00")
        for name, pic in ((LISTED, listed), (UNLISTED, unlisted)):
            emu.write32(cell, pic.address)
            image = w._alloc(16)
            w.call(g["loader"], emu.text(name), ecx=image, what=f"the loader ({name})")
            images[name] = image
        gfx = w._alloc(0x100)
        emu.write32(gfx + 8, 800)
        emu.write32(gfx + 0xC, 600)
        emu.write32(gfx + 0x30, screen.address)
        emu.uc.mem_write(gfx + g["clip"], struct.pack("<4i", 0, 0, 800, 600))

        if game == "fish":
            at_export("SDL_GetVideoSurface", lambda e: screen.address)
            at_export("SDL_GetWMInfo", lambda e: (e.write32(e.arg(0) + 4, hwnd), 1)[1])
            at_export("SDL_LockSurface", lambda e: 0)
            at_export("SDL_UnlockSurface", lambda e: 0)
            flip = emu.read32(0x4401C8)

            def frame() -> None:
                w.call(flip, screen.address, what="SDL_Flip")
        else:
            at_export("SDL_CreateWindow", lambda e: 0x5000)
            at_export("SDL_GetWindowWMInfo", lambda e: (e.write32(e.arg(1) + 8, hwnd), 1)[1])
            for name in ("SDL_UpdateTexture", "SDL_RenderClear", "SDL_RenderCopy", "SDL_RenderPresent"):
                at_export(name, lambda e: 0)
            w.call(emu.read32(0x4651B8), emu.text("Plant Tycoon"), 0, 0, 800, 600, 0, what="SDL_CreateWindow")

            def frame() -> None:
                w.call(emu.read32(0x4651F8), 0x6000, 0, screen.pixels, 3200, what="SDL_UpdateTexture")
                w.call(emu.read32(0x4651FC), 0x7000, what="SDL_RenderClear")
                w.call(emu.read32(0x465200), 0x7000, 0x6000, 0, 0, what="SDL_RenderCopy")
                w.call(emu.read32(0x465204), 0x7000, what="SDL_RenderPresent")

        half = struct.unpack("<I", struct.pack("<f", 0.5))[0]
        one = struct.unpack("<I", struct.pack("<f", 1.0))[0]

        def draws() -> None:
            w.call(g["ex"], emu.read32(images[LISTED]), 100, 100, 0, 0, 8, 8, half, one, 0, ecx=gfx, what="Ex")
            w.call(g["ex"], emu.read32(images[UNLISTED]), 200, 100, 0, 0, 8, 8, half, one, 0, ecx=gfx, what="Ex")

        draws()
        frame()                                                        # HD starts: the filter shows this frame
        first = list(d3d.calls)
        draws()
        frame()                                                        # HD's frame
        return w, d3d, first

    def check(self, game: str) -> None:
        w, d3d, first = self.run_game(game)
        self.assertEqual(len(d3d.devices), 2, "the filter's device, then HD's")
        sp, hd = d3d.devices
        self.assertTrue(any(d == sp and n == "PresentEx" for d, n, _a in first), "frame 1: the filter")
        self.assertFalse(any(d == hd for d, _n, _a in first), "frame 1: HD only starts")
        later = d3d.calls[len(first):]
        self.assertFalse(any(d == sp and n == "PresentEx" for d, n, _a in later), "frame 2 is not the filter's")
        self.assertTrue(any(d == hd and n == "PresentEx" for d, n, _a in later), "frame 2 is HD's")
        textures = {o: i for o, i in d3d.objects.items() if i["iface"] == "IDirect3DTexture9" and i["device"] == hd}
        # the listed picture: its 4x art, a BC3 texture of 32x32, uploaded once (its rows in one band, the art is
        # small) through a staging texture (a compressed offscreen plain surface is refused by Intel's driver)
        art = [o for o, i in textures.items() if (i["w"], i["h"], i["fmt"], i["pool"]) == (32, 32, DXT5, POOL_DEFAULT)]
        self.assertEqual(len(art), 1)
        staging = [o for o, i in textures.items() if (i["fmt"], i["pool"]) == (DXT5, POOL_SYSTEMMEM)]
        self.assertEqual(len(staging), 1)
        copies = d3d.on(hd, "UpdateSurface")
        self.assertEqual(len(copies), 1)
        self.assertEqual([d3d.objects[copies[0][i]]["texture"] for i in (0, 2)], [staging[0], art[0]])
        # the unlisted one: its own 8x8 pixels (the stock picture), smoothed up
        own = [o for o, i in textures.items() if (i["w"], i["h"], i["usage"]) == (8, 8, USAGE_DYNAMIC)]
        self.assertEqual(len(own), 1)
        target = [o for o, i in textures.items() if (i["w"], i["h"], i["usage"]) == (3200, 2400, USAGE_RENDERTARGET)]
        self.assertEqual(len(target), 1, "the screen at 4x")
        # each drawn at 4x its place: (100, 100) and (200, 100), 8x8, into the screen target
        bound, quads = None, {}
        for d, n, a in later:
            if d != hd:
                continue
            if n == "SetTexture" and a[0] == 0:
                bound = a[1]
            elif n == "DrawPrimitiveUP" and a[0] == 4:                  # triangle lists: the replay's quads
                for q in range(0, len(a[4]), 6 * 56):
                    x0, y0 = struct.unpack_from("<2f", a[4], q)
                    x1, y1 = struct.unpack_from("<2f", a[4], q + 5 * 56)   # the quad's far corner
                    quads.setdefault(bound, []).append((x0, y0, x1, y1))
        self.assertIn((400.0, 400.0, 432.0, 432.0), quads.get(art[0], []))
        self.assertIn((800.0, 400.0, 832.0, 432.0), quads.get(own[0], []))
        self.check_enlarged(d3d, hd, later, own[0])
        # the filter on the HD picture: the AI 4K Filter's fit (rows, then columns with Strength 50) from the target
        shaders = {o: i.get("tag") for o, i in d3d.objects.items() if i["iface"] == "IDirect3DPixelShader9"}
        set_ps = [shaders.get(a[0]) for d, n, a in later if d == hd and n == "SetPixelShader"]
        self.assertIn("fit_rows", set_ps)
        self.assertEqual(set_ps[-1], "fit_columns")
        consts = [a for d, n, a in later if d == hd and n == "SetPixelShaderConstantF"]
        fit = next(a[3] for a in consts if a[0] == 1 and a[2] == 3)
        self.assertEqual(fit[4:8], (3200.0, 2400.0, 1.0, 0.0))            # fitMap: the 4x target, prescale 1
        self.assertEqual(fit[0:4], (0.0, 0.0, 1600.0, 1200.0))            # 1600x1200: no bars
        strength = next(a[3] for a in consts if a[0] == 4)
        self.assertAlmostEqual(strength[0], 0.5)
        self.assertAlmostEqual(strength[1], 1 / 3200)

    def check_enlarged(self, d3d, hd: int, calls: list, texture: int) -> None:
        """A picture without HD art is enlarged by hd_fp_shaders.hlsl, told its own rectangle: the card's bilinear
        filter read the next cell of a sheet (thin lines) and the black of alpha-0 texels (gray outlines)."""
        bound, shader, sampling, seen = None, None, {}, 0
        for d, n, a in calls:
            if d != hd:
                continue
            if n == "SetTexture" and a[0] == 0:
                bound = a[1]
            elif n == "SetPixelShader":
                shader = a[0]
            elif n == "SetSamplerState" and a[0] == 0:
                sampling[a[1]] = a[2]
            elif n == "DrawPrimitiveUP" and a[0] == 4 and bound == texture:
                seen += 1
                self.assertEqual(texel_reads(d3d.objects[shader]["code"]), 4, "four texels, weighed by the shader")
                self.assertEqual((sampling[5], sampling[6]), (1, 1), "the shader reads whole texels: POINT")
                for v in range(0, len(a[4]), 56):
                    self.assertEqual(struct.unpack_from("<8f", a[4], v + 24), (0, 0, 8, 8, 8, 8, 1, 0))
        self.assertGreater(seen, 0)

    def test_fish(self) -> None:
        self.check("fish")

    def test_plant(self) -> None:
        self.check("plant")

    def test_fish_colored_text_keeps_its_color(self) -> None:
        """The game's own colored font copy (0x402730), blitted by SDL_UpperBlit as its text draw does: a black
        shadow, then yellow.  HD draws each times its color (the shader for plain blits takes none, so all colored
        text was white), white text with that exact shader as before."""
        w, d3d, _first = self.run_game("fish")
        emu, hd = w.emu, d3d.devices[1]
        own = Picture(w, "fish", 8, 8, alpha=True, flags=0x10000)
        screen = self.screen.address
        image, font = w._alloc(16), w._alloc(0x440)
        emu.write32(image, own.address)
        emu.write32(font + 0xC, image)
        emu.hook(0x42A793, lambda e: w._alloc(e.arg(0)), 0)             # operator new: the CRT's heap is not started
        sdl = next(m for m in w.modules if m.name.lower() == "sdl.dll")
        emu.hook(sdl.exports["SDL_UpperBlit"], lambda e: 0, 0)        # the CPU's own copy is not needed here
        rect, at = w._alloc(8), w._alloc(8)
        for color in (0xFF000000, 0xFF40D0FF, 0xFFFFFFFF):
            copy = w.call(0x402730, color, ecx=font, what="the colored font copy")
            emu.uc.mem_write(rect, struct.pack("<4h", 0, 0, 8, 8))
            emu.uc.mem_write(at, struct.pack("<4h", 300, 100, 8, 8))
            w.call(emu.read32(0x44018C), copy, rect, screen, at, what="SDL_UpperBlit")
        start = len(d3d.calls)
        w.call(emu.read32(0x4401C8), screen, what="SDL_Flip")
        shader, drawn = None, []
        for d, n, a in d3d.calls[start:]:
            if d == hd and n == "SetPixelShader":
                shader = a[0]
            elif d == hd and n == "DrawPrimitiveUP" and a[0] == 4:
                for q in range(0, len(a[4]), 6 * 56):
                    if struct.unpack_from("<2f", a[4], q) == (1200.0, 400.0):
                        drawn.append((struct.unpack_from("<I", a[4], q + 16)[0], shader))
        self.assertEqual([c for c, _s in drawn], [0xFF000000, 0xFFFFD040, 0xFFFFFFFF])
        self.assertEqual(drawn[0][1], drawn[1][1])
        self.assertNotEqual(drawn[1][1], drawn[2][1], "colored text not with the shader that takes no color")

    def test_odd_width_stretch_covers_every_column(self) -> None:
        """Stretch to Screen in a maximised window at 150% (client 1707x996): both of Fish's devices present with
        the flip model (FLIPEX, two back buffers) the client's size -- a blt-model present on SDL 1.2's own-DC window
        is clipped to the part on the monitor, and the last column, only partly on it, stayed black -- and HD's fit
        covers columns 0..1706 (and rows 0..995).  Plant's SDL 2 window has no own DC: DISCARD, one back buffer."""
        for game, effect, count in (("fish", SWAPEFFECT_FLIPEX, 2), ("plant", SWAPEFFECT_DISCARD, 1)):
            with self.subTest(game=game):
                w, d3d, first = self.run_game(game, "draw-stretch", (1707, 996))
                self.assertEqual(len(d3d.devices), 2)
                for dev in d3d.devices:
                    width, height, _fmt, buffers, _ms, _q, swap = struct.unpack_from("<7I", d3d.objects[dev]["pp"])
                    self.assertEqual((width, height, buffers, swap), (1707, 996, count, effect))
                sp, hd = d3d.devices
                later = d3d.calls[len(first):]
                self.assertTrue(any(d == hd and n == "PresentEx" for d, n, _a in later))
                consts = [a for d, n, a in later if d == hd and n == "SetPixelShaderConstantF"]
                fit = next(a[3] for a in consts if a[0] == 1 and a[2] == 3)
                self.assertEqual(fit[0:4], (0.0, 0.0, 1707.0, 996.0))        # the whole client, its last column too
                if game == "fish":   # one flip-model swap chain a window: the filter's device goes before HD's
                    at = next(i for i, (d, _n, _a) in enumerate(d3d.calls) if d == hd)
                    self.assertEqual([n for d, n, _a in d3d.calls[:at] if d == sp][-1], "Release")
                    self.assertFalse(any(d == sp for d, _n, _a in d3d.calls[at:]))

    def test_pixel_sharp_on_the_hd_picture(self) -> None:
        """Style=pixel-sharp (the patcher's line with the filter off): at least the target's size the kit's
        pixel_sharp from the 4x target; smaller, the fit alone (Strength 100), which does not alias."""
        for game in ("fish", "plant"):
            for client, last, strength in (((3200, 2400), "pixel_sharp", None), ((1600, 1200), "fit_columns", 1.0)):
                with self.subTest(game=game, client=client):
                    w, d3d, first = self.run_game(game, "draw-pixel-sharp", client)
                    hd = d3d.devices[1]
                    later = d3d.calls[len(first):]
                    self.assertTrue(any(d == hd and n == "PresentEx" for d, n, _a in later))
                    shaders = {o: i.get("tag") for o, i in d3d.objects.items()
                               if i["iface"] == "IDirect3DPixelShader9"}
                    set_ps = [shaders.get(a[0]) for d, n, a in later if d == hd and n == "SetPixelShader"]
                    self.assertEqual(set_ps[-1], last)
                    consts = [a for d, n, a in later if d == hd and n == "SetPixelShaderConstantF"]
                    fit = [a[3] for a in consts if a[0] == 1 and a[2] >= 2][-1]   # the show's (not the spans')
                    self.assertEqual(fit[4:8], (3200.0, 2400.0, 1.0, 0.0))
                    if strength is not None:
                        self.assertEqual(next(a[3] for a in consts if a[0] == 4)[0], strength)


if __name__ == "__main__":
    unittest.main()
