"""The 4 GB memory limit (ds_fish_loader.use_4gb) in tests: a small program to patch, and a built executable without
the limit, which is what the manifests' pins hold (the patcher checks them before it adds the limit)."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import ds_fish_loader  # noqa: E402


def small_exe(flags: int = 0x0103, extra: bytes = b"") -> bytes:
    """The least use_4gb takes for a program: its headers, with nothing in it."""
    data = bytearray(0x200)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", data, 0x80 + 22, flags)
    return bytes(data) + extra


def without(built: bytes) -> bytes:
    """`built` before the 4 GB limit; AssertionError when it does not have it, or anything else would change."""
    out = bytearray(built)
    pe = struct.unpack_from("<I", out, 0x3C)[0]
    flags = struct.unpack_from("<H", out, pe + 22)[0]
    assert flags & ds_fish_loader.LARGE_ADDRESS_AWARE, "the executable does not have the 4 GB limit"
    struct.pack_into("<H", out, pe + 22, flags & ~ds_fish_loader.LARGE_ADDRESS_AWARE)
    struct.pack_into("<I", out, pe + 88, ds_fish_loader.pe_checksum(out))
    assert ds_fish_loader.use_4gb(bytes(out)) == bytes(built), "its checksum is not its own"
    return bytes(out)
