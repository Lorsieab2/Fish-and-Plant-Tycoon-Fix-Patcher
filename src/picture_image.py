"""Picture Studio's shared pieces: an RGBA image, a PNG reader and writer, the export sizes,
and the Studio's own picture cache. Pure Python (zlib and struct only): the patcher ships no
Pillow, and Tk cannot write PNGs with alpha reliably.

Both renderers (src/pictures_fish.py, src/pictures_plant.py) draw with Image.draw, cutting
cells from the player's own game art (see docs/picture-studio-interface.md).
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import struct
import threading
import uuid
import zlib

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MARGIN = 4
SIZES = (("1x", 1), ("2x", 2), ("4x", 4))
MAX_SIDE = 8192                 # the largest picture the Studio writes (a custom size is capped)


from picture_kit import PictureError  # noqa: E402  (the kit's: a picture that cannot be drawn or read)
from picture_kit import studio as kit_studio  # noqa: E402
from picture_kit import hd_art as kit_hd_art  # noqa: E402


# ------------------------------------------------------------------ the image


class Image:
    """Straight (not premultiplied) 8-bit RGBA, rows top to bottom."""

    __slots__ = ("width", "height", "data")

    def __init__(self, width: int, height: int, data: bytearray | None = None) -> None:
        if width < 0 or height < 0:
            raise ValueError("an image cannot have a negative size")
        self.width, self.height = int(width), int(height)
        self.data = bytearray(self.width * self.height * 4) if data is None else bytearray(data)
        if len(self.data) != self.width * self.height * 4:
            raise ValueError("the pixel data does not fit the size")

    @classmethod
    def new(cls, width: int, height: int) -> "Image":
        return cls(width, height)

    @classmethod
    def from_png(cls, data: bytes) -> "Image":
        return decode_png(data)

    def to_png(self) -> bytes:
        return encode_png(self)

    def copy(self) -> "Image":
        return Image(self.width, self.height, self.data)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Image) and (self.width, self.height) == (other.width, other.height) \
            and self.data == other.data

    def __repr__(self) -> str:
        return f"Image({self.width}x{self.height})"

    def pixel(self, x: int, y: int) -> tuple[int, int, int, int]:
        at = (y * self.width + x) * 4
        return tuple(self.data[at:at + 4])

    def sub(self, x: int, y: int, w: int, h: int) -> "Image":
        """The w x h piece at (x, y); any part outside the image is transparent."""
        out = Image(w, h)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.width, x + w), min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return out
        row = (x1 - x0) * 4
        for yy in range(y0, y1):
            src = (yy * self.width + x0) * 4
            dst = ((yy - y) * w + (x0 - x)) * 4
            out.data[dst:dst + row] = self.data[src:src + row]
        return out

    def cell(self, cols: int, rows: int, index: int) -> "Image":
        """Cell `index` of a cols x rows grid (cells numbered across, then down; see cell_rect)."""
        left, top, right, bottom = cell_rect(self.width, self.height, cols, rows, index)
        return self.sub(left, top, right - left, bottom - top)

    def flipped(self) -> "Image":
        out = Image(self.width, self.height)
        stride = self.width * 4
        for y in range(self.height):
            row = self.data[y * stride:(y + 1) * stride]
            pixels = [row[i:i + 4] for i in range(0, stride, 4)]
            out.data[y * stride:(y + 1) * stride] = b"".join(reversed(pixels))
        return out

    def draw(self, src: "Image", x: int, y: int, alpha: int = 255, tint=None) -> None:
        """src over this image at (x, y), clipped. `alpha` multiplies src's alpha (SDL's
        per-surface alpha); `tint` (r, g, b) multiplies its colour (a colour mod)."""
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.width, x + src.width), min(self.height, y + src.height)
        if x1 <= x0 or y1 <= y0 or alpha <= 0:
            return
        alpha = min(255, int(alpha))
        # The games' blitter (Fish Tycoon 0x4041C0, 0x404D5E): each pixel's alpha a becomes
        # (a * A + 127) >> 8 under a surface alpha A below 255.
        weights = None if alpha == 255 else bytes((a * alpha + 127) >> 8 for a in range(256))
        sd, dd = src.data, self.data
        tr, tg, tb = tint if tint is not None else (255, 255, 255)
        for yy in range(y0, y1):
            s = ((yy - y) * src.width + (x0 - x)) * 4
            d = (yy * self.width + x0) * 4
            for _ in range(x1 - x0):
                sa = sd[s + 3]
                if sa:
                    if weights is not None:
                        sa = weights[sa]
                    r, g, b = sd[s], sd[s + 1], sd[s + 2]
                    if tint is not None:
                        r, g, b = r * tr // 255, g * tg // 255, b * tb // 255
                    if sa == 255:
                        dd[d], dd[d + 1], dd[d + 2], dd[d + 3] = r, g, b, 255
                    elif sa:
                        da = dd[d + 3]
                        if da == 0:
                            dd[d], dd[d + 1], dd[d + 2], dd[d + 3] = r, g, b, sa
                        else:
                            # straight-alpha "over": out = src + dst * (1 - src_a)
                            keep = da * (255 - sa)            # dst weight, x 255
                            oa255 = sa * 255 + keep           # out alpha, x 255
                            dd[d] = (r * sa * 255 + dd[d] * keep + oa255 // 2) // oa255
                            dd[d + 1] = (g * sa * 255 + dd[d + 1] * keep + oa255 // 2) // oa255
                            dd[d + 2] = (b * sa * 255 + dd[d + 2] * keep + oa255 // 2) // oa255
                            dd[d + 3] = (oa255 + 127) // 255
                s += 4
                d += 4

    def bbox(self) -> tuple[int, int, int, int] | None:
        """(left, top, right, bottom), right and bottom exclusive, of the pixels with any alpha."""
        w, h, data = self.width, self.height, self.data
        alphas = data[3::4]
        top = bottom = None
        left, right = w, 0
        for y in range(h):
            row = alphas[y * w:(y + 1) * w]
            if any(row):
                if top is None:
                    top = y
                bottom = y + 1
                first = next(i for i, a in enumerate(row) if a)
                last = w - next(i for i, a in enumerate(reversed(row)) if a)
                left, right = min(left, first), max(right, last)
        if top is None:
            return None
        return left, top, right, bottom

    def cropped(self, margin: int = MARGIN) -> "Image":
        """Cut to the drawn pixels plus `margin` transparent pixels each side; an image with
        nothing drawn is 1 x 1 transparent (plus the margin)."""
        box = self.bbox()
        if box is None:
            return Image(1 + 2 * margin, 1 + 2 * margin)
        left, top, right, bottom = box
        return self.sub(left - margin, top - margin, right - left + 2 * margin, bottom - top + 2 * margin)

    def scaled(self, factor: int) -> "Image":
        """Nearest neighbour, crisp: every pixel becomes factor x factor."""
        factor = int(factor)
        if factor < 1:
            raise ValueError("the scale must be 1 or more")
        if factor == 1:
            return self.copy()
        out = Image(self.width * factor, self.height * factor)
        stride = self.width * 4
        out_stride = stride * factor
        for y in range(self.height):
            row = self.data[y * stride:(y + 1) * stride]
            wide = b"".join(bytes(row[i:i + 4]) * factor for i in range(0, stride, 4))
            for k in range(factor):
                at = (y * factor + k) * out_stride
                out.data[at:at + out_stride] = wide
        return out

    def resized(self, width: int, height: int) -> "Image":
        """Smooth scaling to width x height: a linear (triangle) filter, widened when shrinking
        so every source pixel counts, on premultiplied colour so transparent edges stay clean."""
        width, height = int(width), int(height)
        if width < 1 or height < 1:
            raise ValueError("a picture must be at least 1 x 1")
        if (width, height) == (self.width, self.height):
            return self.copy()
        # premultiply into floats per channel
        n = self.width * self.height
        src = self.data
        pre = [0.0] * (n * 4)
        for i in range(n):
            a = src[i * 4 + 3]
            if a:
                f = a / 255.0
                pre[i * 4] = src[i * 4] * f
                pre[i * 4 + 1] = src[i * 4 + 1] * f
                pre[i * 4 + 2] = src[i * 4 + 2] * f
                pre[i * 4 + 3] = float(a)
        horizontal = _resample_weights(self.width, width)
        vertical = _resample_weights(self.height, height)
        # pass 1: rows
        mid = [0.0] * (width * self.height * 4)
        for y in range(self.height):
            base = y * self.width * 4
            out = y * width * 4
            for x, (first, weights) in enumerate(horizontal):
                r = g = b = a = 0.0
                at = base + first * 4
                for wgt in weights:
                    r += pre[at] * wgt
                    g += pre[at + 1] * wgt
                    b += pre[at + 2] * wgt
                    a += pre[at + 3] * wgt
                    at += 4
                o = out + x * 4
                mid[o], mid[o + 1], mid[o + 2], mid[o + 3] = r, g, b, a
        # pass 2: columns, then un-premultiply
        result = Image(width, height)
        dd = result.data
        row4 = width * 4
        for y, (first, weights) in enumerate(vertical):
            for x in range(width):
                r = g = b = a = 0.0
                at = first * row4 + x * 4
                for wgt in weights:
                    r += mid[at] * wgt
                    g += mid[at + 1] * wgt
                    b += mid[at + 2] * wgt
                    a += mid[at + 3] * wgt
                    at += row4
                o = (y * width + x) * 4
                alpha = int(a + 0.5)
                if alpha <= 0:
                    continue
                dd[o] = max(0, min(255, int(r / a * 255.0 + 0.5)))
                dd[o + 1] = max(0, min(255, int(g / a * 255.0 + 0.5)))
                dd[o + 2] = max(0, min(255, int(b / a * 255.0 + 0.5)))
                dd[o + 3] = min(255, alpha)
        return result

    def photo(self, tk_mod, master, max_side: int | None = None):
        """A Tk PhotoImage of this image (Tk reads PNG alpha), shrunk by whole steps to fit
        `max_side`, or blown up crisply when small."""
        image = self
        if max_side:
            biggest = max(1, image.width, image.height)
            if biggest > max_side:
                factor = -(-biggest // max_side)
                image = image.resized(max(1, image.width // factor), max(1, image.height // factor))
        return tk_mod.PhotoImage(master=master, data=base64.b64encode(image.to_png()))


def _resample_weights(src: int, dst: int) -> list[tuple[int, list[float]]]:
    """For each output position, (first source index, weights) of a triangle filter."""
    scale = dst / src
    support = max(1.0, 1.0 / scale)
    out = []
    for i in range(dst):
        centre = (i + 0.5) / scale
        lo = max(0, int(centre - support))
        hi = min(src, int(centre + support) + 1)
        weights = []
        for j in range(lo, hi):
            wgt = 1.0 - abs((j + 0.5 - centre) / support)
            weights.append(max(0.0, wgt))
        total = sum(weights)
        if total <= 0:
            nearest = min(src - 1, max(0, int(centre)))
            out.append((nearest, [1.0]))
            continue
        # trim zero weights at the ends
        while weights and weights[0] == 0.0:
            weights.pop(0)
            lo += 1
        while weights and weights[-1] == 0.0:
            weights.pop()
        out.append((lo, [w / total for w in weights]))
    return out


# ------------------------------------------------------------------ PNG


def _chunks(data: bytes):
    if not data.startswith(PNG_MAGIC):
        raise PictureError("not a PNG file")
    at = 8
    while at + 8 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + length]
        if len(body) != length:
            raise PictureError("the PNG file is cut short")
        yield kind, body
        at += 12 + length
        if kind == b"IEND":
            return


def _unfilter(raw: bytes, width: int, height: int, bpp: int, row_bytes: int) -> bytearray:
    """Undo the PNG row filters (None, Sub, Up, Average, Paeth)."""
    out = bytearray(height * row_bytes)
    prev = bytearray(row_bytes)
    at = 0
    for y in range(height):
        kind = raw[at]
        line = bytearray(raw[at + 1:at + 1 + row_bytes])
        at += 1 + row_bytes
        if len(line) != row_bytes:
            raise PictureError("the PNG image data is cut short")
        if kind == 0:
            pass
        elif kind == 1:
            for i in range(bpp, row_bytes):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif kind == 2:
            line = bytearray((a + b) & 0xFF for a, b in zip(line, prev))
        elif kind == 3:
            for i in range(row_bytes):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif kind == 4:
            for i in range(row_bytes):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                if pa <= pb and pa <= pc:
                    pred = a
                elif pb <= pc:
                    pred = b
                else:
                    pred = c
                line[i] = (line[i] + pred) & 0xFF
        else:
            raise PictureError(f"the PNG uses an unknown row filter ({kind})")
        out[y * row_bytes:(y + 1) * row_bytes] = line
        prev = line
    return out


def decode_png(data: bytes) -> Image:
    """Any non-interlaced PNG: grey, grey+alpha, RGB, RGBA (8 or 16 bits) or palette (1-8
    bits), with tRNS transparency. Returns straight RGBA."""
    header = None
    palette = b""
    trns = None
    idat = []
    for kind, body in _chunks(bytes(data)):
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            palette = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat.append(body)
    if header is None:
        raise PictureError("the PNG has no header")
    width, height, depth, colour, _comp, _filter, interlace = header
    if interlace:
        raise PictureError("interlaced PNGs are not read")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(colour)
    if channels is None or depth not in (1, 2, 4, 8, 16):
        raise PictureError("the PNG's colour format is not one the games use")
    try:
        raw = zlib.decompress(b"".join(idat))
    except zlib.error as exc:
        raise PictureError(f"the PNG image data could not be unpacked ({exc})") from None
    bits = depth * channels
    row_bytes = (width * bits + 7) // 8
    bpp = max(1, bits // 8)
    rows = _unfilter(raw, width, height, bpp, row_bytes)
    image = Image(width, height)
    out = image.data
    if depth == 16:                      # keep the high byte of each sample
        rows = rows[0::2]
        row_bytes //= 2
        depth = 8
    if colour == 6 and depth == 8:
        out[:] = rows
    elif colour == 2 and depth == 8:
        key = struct.unpack(">HHH", trns) if trns and len(trns) >= 6 else None
        out[0::4] = rows[0::3]
        out[1::4] = rows[1::3]
        out[2::4] = rows[2::3]
        out[3::4] = b"\xff" * (width * height)
        if key is not None:
            key = bytes(k & 0xFF for k in key)
            for i in range(width * height):
                if out[i * 4:i * 4 + 3] == key:
                    out[i * 4 + 3] = 0
    elif colour == 4 and depth == 8:
        out[0::4] = rows[0::2]
        out[1::4] = rows[0::2]
        out[2::4] = rows[0::2]
        out[3::4] = rows[1::2]
    elif colour in (0, 3):
        if colour == 3:
            entries = len(palette) // 3
            alpha = list(trns or b"") + [255] * 256
            table = [bytes(palette[i * 3:i * 3 + 3]) + bytes([alpha[i]]) for i in range(entries)]
            table += [b"\0\0\0\xff"] * (256 - entries)
        else:
            levels = (1 << depth) - 1
            key = struct.unpack(">H", trns[:2])[0] if trns and len(trns) >= 2 else None
            table = []
            for v in range(256):
                grey = v * 255 // levels if v <= levels else 0
                table.append(bytes((grey, grey, grey, 0 if key == v else 255)))
        per_byte = 8 // depth
        mask = (1 << depth) - 1
        pixels = bytearray()
        for y in range(height):
            line = rows[y * row_bytes:(y + 1) * row_bytes]
            if depth == 8:
                values = line[:width]
            else:
                values = [(b >> (8 - depth * (k + 1))) & mask for b in line for k in range(per_byte)][:width]
            pixels += b"".join(table[v] for v in values)
        out[:] = pixels
    else:
        raise PictureError("the PNG's colour format is not one the games use")
    return image


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def encode_png(image: Image) -> bytes:
    """An 8-bit RGBA PNG (colour type 6), every row filtered None or Sub, whichever packs
    smaller (Up for rows that repeat)."""
    stride = image.width * 4
    raw = bytearray()
    prev = bytes(stride)
    for y in range(image.height):
        row = bytes(image.data[y * stride:(y + 1) * stride])
        if row == prev and y:
            raw += b"\x02" + bytes(stride)
        else:
            raw += b"\x00" + row
        prev = row
    header = struct.pack(">IIBBBBB", image.width, image.height, 8, 6, 0, 0, 0)
    return PNG_MAGIC + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) \
        + _chunk(b"IEND", b"")


# ------------------------------------------------------------------ export


def export(image: Image, *, scale: int = 1, size: tuple[int, int] | None = None, margin: int = MARGIN,
           waifu2x: int = 0) -> Image:
    """Crop to the drawn pixels plus `margin` (0: none), then scale: `scale` crisply
    (nearest neighbour), `size=(w, h)` smoothly (a 0 keeps the aspect ratio), or `waifu2x` 2 or 4 times
    with waifu2x (src/waifu2x_upscale.py, transparency kept)."""
    out = image.cropped(max(0, int(margin)))
    if waifu2x:
        import waifu2x_upscale
        return waifu2x_upscale.upscale(out, int(waifu2x))
    if size is not None:
        w, h = (int(v or 0) for v in size)
        if w <= 0 and h <= 0:
            raise PictureError("Give a width, a height or both.")
        if w <= 0:
            w = max(1, round(out.width * h / out.height))
        if h <= 0:
            h = max(1, round(out.height * w / out.width))
        if w > MAX_SIDE or h > MAX_SIDE:
            raise PictureError(f"A picture can be at most {MAX_SIDE} pixels wide or high.")
        return out.resized(w, h)
    scale = int(scale)
    if scale < 1 or out.width * scale > MAX_SIDE or out.height * scale > MAX_SIDE:
        raise PictureError(f"A picture can be at most {MAX_SIDE} pixels wide or high.")
    return out.scaled(scale)


def save_png(image: Image, path, **options) -> Path:
    """Export (see `export`) and write the PNG through a temporary file beside it, so a
    failed write never leaves half a file."""
    path = Path(path)
    data = export(image, **options).to_png()
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        temp.write_bytes(data)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()
    return path


_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def safe_file_name(text: str, limit: int = 80) -> str:
    """A label as a Windows file name (no extension): forbidden characters become "-", no
    trailing dot or space, never a reserved device name, never empty."""
    name = _BAD.sub("-", str(text)).strip().rstrip(". ")[:limit].rstrip(". ")
    if not name:
        name = "picture"
    if name.split(".")[0].upper() in _RESERVED:
        name = "_" + name
    return name


def unique_path(folder: Path, stem: str, suffix: str = ".png") -> Path:
    """folder/stem.png, or "stem (2).png" and so on when that name is taken."""
    path = Path(folder) / f"{stem}{suffix}"
    n = 2
    while path.exists():
        path = Path(folder) / f"{stem} ({n}){suffix}"
        n += 1
    return path


# ------------------------------------------------------------------ what renderers return


@dataclass(frozen=True)
class SavedItem:
    id: str
    label: str
    location: str
    kind: str
    detail: str = ""


@dataclass(frozen=True)
class Option:
    key: object
    label: str
    patcher: bool = False
    unused: bool = False           # art the game has but never draws (shown "(unused)")


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    options: tuple
    default: object = None


@dataclass(frozen=True)
class Subject:
    key: str
    title: str
    fields: tuple
    note: str = ""


@dataclass(frozen=True)
class Draw:
    """One sprite draw, as a renderer plans it and the tests record it from the game: cell
    `cell` of a cols x rows sheet `file`, its top-left at (x, y), mirrored when `flip`, with
    surface alpha `alpha` (see Image.draw) and colour mod `tint` (None: none). `scale` is a
    percentage drawn the way Fish Tycoon's scaled draw does (see scaled_cell)."""
    file: str
    cols: int
    rows: int
    cell: int
    x: int
    y: int
    flip: bool = False
    alpha: int = 255
    tint: tuple | None = None
    scale: int = 100


def cell_rect(sheet_w: int, sheet_h: int, cols: int, rows: int, cell: int) -> tuple[int, int, int, int]:
    """The cell's (left, top, right, bottom), as Fish Tycoon's 0x4095F0 cuts it: cells of
    width // cols by height // rows, the column and row clamped to the grid."""
    cols, rows = max(1, cols), max(1, rows)
    cw, ch = sheet_w // cols, sheet_h // rows
    col, row = min(cell % cols, cols - 1), min(cell // cols, rows - 1)
    return cw * col, ch * row, cw * col + cw, ch * row + ch


def _f32(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def _ctrunc_half(value: int) -> int:
    """C's value / 2 (toward zero)."""
    return -((-value) // 2) if value < 0 else value // 2


def scaled_cell(sheet: "Image", rect: tuple, scale: int) -> tuple["Image", int, int]:
    """Fish Tycoon's scaled draw (0x408190): the scale is percent / 100 as a float; 0x407750
    centres the picture on its unscaled place using the rounded size (w x s + 0.5), and the
    blitter 0x4041C0 draws trunc(w x s) by trunc(h x s) pixels, each the source pixel at
    trunc(position), the position starting at the cell's left (top) and growing by w / width
    (h / height) one pixel at a time (in doubles, as the game's x87 code adds them). Returns
    the picture and how far its top-left moves."""
    left, top, right, bottom = rect
    w, h = right - left, bottom - top
    if scale == 100 or w <= 0 or h <= 0:
        return sheet.sub(left, top, w, h), 0, 0
    s = _f32(scale / 100.0)
    rounded_w, rounded_h = int(w * s + 0.5), int(h * s + 0.5)
    dx, dy = -_ctrunc_half(rounded_w - w), -_ctrunc_half(rounded_h - h)
    dw, dh = int(w * s), int(h * s)
    if dw <= 0 or dh <= 0:
        return Image(0, 0), dx, dy
    xs, pos, step = [], float(left), w / dw
    for _ in range(dw):
        xs.append(int(pos))
        pos += step
    ys, pos, step = [], float(top), h / dh
    for _ in range(dh):
        ys.append(int(pos))
        pos += step
    out = Image(dw, dh)
    src, dst, sw = sheet.data, out.data, sheet.width
    for j, sy in enumerate(ys):
        for i, sx in enumerate(xs):
            s_at = (sy * sw + sx) * 4
            d_at = (j * dw + i) * 4
            dst[d_at:d_at + 4] = src[s_at:s_at + 4]
    return out, dx, dy


class Sheets:
    """Decoded sheets, read once from a source with .read(name) -> bytes | None. With `game` given and that game's
    HD art on (hd_scales), each sheet is the HD art at its normal size (hd_picture)."""

    def __init__(self, source, game: str | None = None) -> None:
        self.source = source
        self.game = game
        self._images: dict[str, Image] = {}
        self.pending: set[str] = set()      # sheets whose HD art is still being made: not kept, so it shows when ready

    def image(self, name: str) -> Image:
        key = name.casefold()
        if key not in self._images:
            data = self.source.read(name) if self.source is not None else None
            if data is None:
                raise PictureError(f"The game picture {name} was not found.")
            image = decode_png(data)
            if self.game is None:
                self._images[key] = image
                return image
            hd = hd_picture(self.game, image, data)
            if hd is image and _hd_entry(self.game, data) is not None:
                self.pending.add(key)
                return image
            self.pending.discard(key)
            self._images[key] = hd
        return self._images[key]

    def has(self, name: str) -> bool:
        try:
            self.image(name)
        except PictureError:
            return False
        return True


# ------------------------------------------------------------------ HD art in the patcher's windows (kit 7.3 hd_art)
# The owner (2026-12-11): "the patcher and everything should use the hd art if enabled". With a game's HD art on (the
# Upscaling tab sets hd_scales), every game picture the patcher's windows draw (the Upscaling preview, Picture Studio
# and its pickers, the Breeding Guide's pictures) is the HD art shown at the picture's normal size, so every layout
# stays the game's. The 2x art is used whichever scale is on: at the normal size the two look the same, and the 4x art
# takes about 40 s a big picture to read and shrink in plain Python. A picture with no HD art, or one a mod changed
# (source_sha256), is the original. Each normal-size picture is made once, ever (laptop 1, the owner's rule "process
# once, cache permanently"): kept in "HD Art Pictures" beside the patcher, by png_sha256 and size, each file checked
# against its SHA-256 in index.json. Made off the window's thread: a window shows the original until it is ready.
HD_ART_ROOT = Path(__file__).resolve().parents[1] / "assets" / "hd_art"
HD_CACHE_ROOT = Path(__file__).resolve().parents[1] / "HD Art Pictures"
HD_ART_GAMES = {"fish": "ft", "plant": "pt"}
HD_WINDOW_SCALE = 2
hd_scales = {"fish": 0, "plant": 0}
_hd_art: dict = {}                   # (game, scale) -> kit_hd_art.HdArt or None, opened once
_hd_images: dict = {}                # cache file name -> the picture at its normal size
_hd_lock = threading.Lock()
_hd_jobs: "queue.Queue" = queue.Queue()
_hd_queued: set = set()
_hd_worker: list = []


def hd_art(game: str):
    """The HD art the windows draw a game's pictures from (the 2x art, else the chosen scale's), or None when that
    game's HD art is off or not there."""
    chosen = hd_scales.get(game, 0)
    if not chosen:
        return None
    for k in dict.fromkeys((HD_WINDOW_SCALE, chosen)):
        if (game, k) not in _hd_art:
            try:
                art = kit_hd_art.open_hd_art(HD_ART_ROOT, HD_ART_GAMES[game], k, Image)
            except (OSError, ValueError, KeyError):
                art = None
            if art is not None:
                art.by_sha = {e["source_sha256"]: e for e in art.by_source.values()}
            _hd_art[(game, k)] = art
        if _hd_art[(game, k)] is not None:
            return _hd_art[(game, k)]
    return None


def _hd_entry(game: str, data: bytes):
    """(the HD art, its listing entry, the cache file name) for the game picture whose file is `data`, or None."""
    art = hd_art(game)
    e = art.by_sha.get(hashlib.sha256(data).hexdigest()) if art is not None else None
    if e is None:
        return None
    return art, e, f"{e['png_sha256']}_{int(e['logical_w'])}x{int(e['logical_h'])}.png"


def _hd_cached(name: str) -> bytes | None:
    """The cache file `name`, when its SHA-256 is the one index.json gives."""
    try:
        index = json.loads((HD_CACHE_ROOT / "index.json").read_text(encoding="utf-8"))
        data = (HD_CACHE_ROOT / name).read_bytes()
    except (OSError, ValueError):
        return None
    return data if isinstance(index, dict) and index.get(name) == hashlib.sha256(data).hexdigest() else None


def _hd_make(art, e, name: str, image: Image) -> Image:
    """The picture at its normal size from the HD art (each whole picture, grid cell or glyph from its HD texels,
    shrunk k times), kept in memory and in the cache folder; `image` itself when the HD art is damaged."""
    k, kind = int(e["scale"]), e.get("kind", "whole")
    if kind == "grid" and (int(e.get("cols", 1)), int(e.get("rows", 1))) != (1, 1):
        cw, ch = int(e["cell_w"]), int(e["cell_h"])
        rects = [(c * cw, r * ch, cw, ch) for r in range(int(e["rows"])) for c in range(int(e["cols"]))]
    elif kind == "glyphs":
        rects = [(x0, y0, x1 - x0, y1 - y0) for x0, y0, x1, y1 in (g["logical"] for g in e.get("glyphs", ()))]
    else:
        rects = [(0, 0, image.width, image.height)]
    out = image.copy()
    try:
        for x, y, w, h in rects:
            big = art.picture(e["source"], (x, y, w, h)) if w > 0 and h > 0 else None
            if big is not None and (big.width, big.height) == (w * k, h * k):
                _paste(out, _shrink(big, k), x, y)
    except OSError:                                 # damaged HD art (png_sha256): the original
        return image
    finally:
        art._textures.pop(e["file"], None)          # the big texture is not kept
    png = out.to_png()
    with _hd_lock:
        _hd_images[name] = out
        try:
            HD_CACHE_ROOT.mkdir(parents=True, exist_ok=True)
            (HD_CACHE_ROOT / name).write_bytes(png)
            index_path = HD_CACHE_ROOT / "index.json"
            try:
                index = json.loads(index_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                index = {}
            index = index if isinstance(index, dict) else {}
            index[name] = hashlib.sha256(png).hexdigest()
            temp = index_path.with_name("index.json.tmp")
            temp.write_text(json.dumps(index, indent=0, sort_keys=True), encoding="utf-8")
            os.replace(temp, index_path)
        except OSError:
            pass                                    # no cache folder: made again next session
    return out


def _hd_ready(game: str, data: bytes, image: Image | None) -> tuple[Image | None, bytes | None]:
    """(the normal-size HD picture, its PNG) when it is made; else (None, None), and it is made now off the window's
    thread, or queued for the HD worker when called on it."""
    found = _hd_entry(game, data)
    if found is None:
        return None, None
    art, e, name = found
    if name in _hd_images:
        return _hd_images[name], None
    png = _hd_cached(name)
    if png is not None:
        return None, png
    if threading.current_thread() is not threading.main_thread():
        image = image if image is not None else decode_png(data)
        if (int(e["logical_w"]), int(e["logical_h"])) != (image.width, image.height):
            return None, None
        return _hd_make(art, e, name, image), None
    with _hd_lock:
        if name not in _hd_queued:
            _hd_queued.add(name)
            _hd_jobs.put((game, bytes(data)))
            if not _hd_worker:
                worker = threading.Thread(target=_hd_work, name="HD art", daemon=True)
                _hd_worker.append(worker)
                worker.start()
    return None, None


def _hd_work() -> None:
    while True:
        game, data = _hd_jobs.get()
        try:
            _hd_ready(game, data, None)
        except Exception:                           # a picture that cannot be made stays the original
            pass
        finally:
            _hd_jobs.task_done()


def hd_picture(game: str, image: Image, data: bytes) -> Image:
    """`image` (the game picture whose file is `data`) as the game's HD art at its normal size, or `image` itself
    when there is no HD art for it or it is not made yet."""
    made, png = _hd_ready(game, data, image)
    if made is None and png is not None:
        made = decode_png(png)
        if (made.width, made.height) == (image.width, image.height):
            _hd_images[_hd_entry(game, data)[2]] = made
        else:
            made = None
    return made if made is not None else image


def hd_has_art(game: str | None, data: bytes) -> bool:
    """Whether the game picture whose file is `data` has HD art in use (made or not yet)."""
    return game is not None and _hd_entry(game, data) is not None


def hd_png(game: str | None, data: bytes) -> bytes:
    """A game picture's file `data` as the PNG of its HD art at its normal size (the Breeding Guide's pictures), or
    `data` itself when there is none or it is not made yet."""
    if game is None:
        return data
    made, png = _hd_ready(game, data, None)
    return png if png is not None else made.to_png() if made is not None else data


def _shrink(image: Image, k: int) -> Image:
    """`image` made k times smaller, each pixel the mean of its k x k block (premultiplied, so clear edges stay
    clean)."""
    w, h = image.width // k, image.height // k
    out = Image(w, h)
    src, dst, sw, n = image.data, out.data, image.width, k * k
    for y in range(h):
        for x in range(w):
            r = g = b = a = 0
            for j in range(k):
                at = ((y * k + j) * sw + x * k) * 4
                for _ in range(k):
                    pa = src[at + 3]
                    r += src[at] * pa
                    g += src[at + 1] * pa
                    b += src[at + 2] * pa
                    a += pa
                    at += 4
            d = (y * w + x) * 4
            if a:
                dst[d:d + 4] = bytes(((r + a // 2) // a, (g + a // 2) // a, (b + a // 2) // a, (a + n // 2) // n))
    return out


def _paste(dst: Image, src: Image, x: int, y: int) -> None:
    """src's pixels replace dst's at (x, y) (inside dst)."""
    row = src.width * 4
    for j in range(src.height):
        at = ((y + j) * dst.width + x) * 4
        dst.data[at:at + row] = src.data[j * row:(j + 1) * row]


# ------------------------------------------------------------------ Upscaled Art (the picture kit's studio.py)

UPSCALE = kit_studio.UPSCALE
upscaling = kit_studio.upscaling
art4 = kit_studio.art4


def upscaled_art(game: str):
    """with upscaled_art("fish"): ... -- the drawing below is 4x from the patcher's bundled 4x art."""
    return kit_studio.upscaled_art(Path(__file__).resolve().parents[1] / "assets" / f"{game}_tycoon_upscaled_art")


def piece4(name: str, sheet: Image, rect: tuple, scale: int = 100, flip: bool = False) -> Image:
    """The 4x picture of `rect` (game-size coordinates) of sheet `name`, scaled by `scale` percent as the game
    scales it."""
    piece = scaled_cell(art4(name, sheet), tuple(v * UPSCALE for v in rect), scale)[0]
    return piece.flipped() if flip else piece


def composite(sheets: Sheets, plan, width: int, height: int, origin: tuple[int, int] = (0, 0)) -> Image:
    """Draw a plan (Draw calls, in order) on a transparent width x height canvas, each call
    moved by -origin. With Upscaled Art on: a 4x canvas, each cell from the 4x art at 4x its place."""
    f = upscaling()
    canvas = Image(width * f, height * f)
    ox, oy = origin
    for call in plan:
        piece, dx, dy = _piece(sheets, call)
        if f != 1:
            sheet = sheets.image(call.file)
            rect = cell_rect(sheet.width, sheet.height, call.cols, call.rows, call.cell)
            piece = piece4(call.file, sheet, rect, call.scale, call.flip)
        canvas.draw(piece, (call.x + dx - ox) * f, (call.y + dy - oy) * f, call.alpha, call.tint)
    return canvas


def _piece(sheets: Sheets, call: Draw) -> tuple[Image, int, int]:
    key = ("piece", call.file.casefold(), call.cols, call.rows, call.cell, call.flip, call.scale)
    cached = sheets._images.get(key)
    if cached is None:
        sheet = sheets.image(call.file)
        rect = cell_rect(sheet.width, sheet.height, call.cols, call.rows, call.cell)
        piece, dx, dy = scaled_cell(sheet, rect, call.scale)
        if call.flip:
            piece = piece.flipped()
        cached = (piece, dx, dy)
        if call.file.casefold() not in getattr(sheets, "pending", ()):
            sheets._images[key] = cached
    return cached


def plan_bounds(sheets: Sheets, plan) -> tuple[int, int, int, int]:
    """(left, top, right, bottom) the plan's cells cover."""
    left = top = 10 ** 9
    right = bottom = -10 ** 9
    for call in plan:
        piece, dx, dy = _piece(sheets, call)
        x, y = call.x + dx, call.y + dy
        left, top = min(left, x), min(top, y)
        right, bottom = max(right, x + piece.width), max(bottom, y + piece.height)
    if left > right:
        return 0, 0, 1, 1
    return left, top, right, bottom


def render_plan(sheets: Sheets, plan) -> Image:
    """A plan drawn on a canvas just big enough for it."""
    left, top, right, bottom = plan_bounds(sheets, plan)
    return composite(sheets, plan, right - left, bottom - top, (left, top))


# ------------------------------------------------------------------ the Studio's picture cache

CACHE_FOLDER = "Picture Studio Pictures"
CACHE_FORMAT = "Fish and Plant Tycoon Fix Patcher: Picture Studio Pictures"
CACHE_ROOT = Path(__file__).resolve().parents[1] / CACHE_FOLDER     # a test points it elsewhere


def picture_source(game: str, copies, required, patcher_files):
    """The Studio's own picture cache for a game (see breeding_pictures.picture_source),
    with the renderer's file list `required` and patcher art `patcher_files`."""
    import breeding_pictures as bp
    spec = bp.CacheSpec(root=CACHE_ROOT, format=CACHE_FORMAT, required=tuple(required),
                        patcher=dict(patcher_files))
    return bp.picture_source(game, copies, spec=spec)
