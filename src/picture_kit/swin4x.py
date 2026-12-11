"""One-pass 4x upscaling with waifu2x's swin_unet "art" scale4x model, transparency kept, every 4x4 block checked.

Part of the picture kit (picture_kit/__init__.py): the Upscaled Art builder of every patcher. The owner (2026-12-11,
after comparing small heads): the one-pass 4x model of unlimited.waifu2x.net, "UPSCALE EVERY SINGLE GRAPHIC USED
EVERYWHERE IF IT APPEARS IN GAME NO EXCEPTIONS".

The model is nunif's waifu2x swin_unet art scale4x (github.com/nagadomi/nunif, MIT) as published in ONNX
(unlimited.waifu2x.net/models/swin_unet/art/scale4x.onnx), run with onnxruntime on the developer's PC only: the
patchers ship the finished art, so neither the model nor onnxruntime/numpy is shipped (they are imported here, when
art is made). The site's method:

1. a picture with transparency gets a clear border of PAD pixels, and its clear pixels' colors are filled from their
   solid neighbours (waifu2x.py's bleed), so no black or white fringe is upscaled into the edges;
2. RGB 0..1, NCHW, input "x", output "y", in tiles of TILE pixels (TILE - 16 a multiple of 12 and of 16), each with
   8 pixels of context (edge pixels repeated at the picture's edge); the model gives each tile's middle 4x;
3. the alpha is run through the same model as 3 equal channels (their mean is the 4x alpha);
4. RGB under fully clear pixels is set to 0 and the border is cut off again.

Then repair: every 4x4 block is held to the check of the game's renderer (upscaled_art.h, ua_block_fits_at: the
block's premultiplied average within UA_TOL of its pixel's 3x3 neighbourhood, channel by channel). A block that is off
is moved toward its pixel (the whole block shifted, premultiplied), and if that is not enough it becomes its pixel's
color; so every picture passes and nothing is left to the filter ("fixed, not dropped").
"""
from __future__ import annotations

import os
from pathlib import Path

from picture_kit import PictureError, waifu2x

FACTOR = 4
CONTEXT = 8                         # pixels of context around each tile (the model's offset: 32 at 4x)
TILE = 256                          # input tile: (TILE - 16) % 12 == 0 and (TILE - 16) % 16 == 0
PAD = waifu2x.PAD
TOL = 24                            # upscaled_art.h UA_TOL
MARGIN = 6                          # a repaired block's average is put this far inside the tolerance
MODEL_ID = "swin_unet/art/scale4x"
MODEL_FILE = "scale4x.onnx"


class ModelMissing(PictureError):
    """The swin_unet model (or onnxruntime) is not where the builder looks."""


def find_model(extra: Path | None = None) -> Path:
    """scale4x.onnx: `extra`, $WAIFU2X_SWIN_ONNX, or tools\\waifu2x\\swin_unet\\art\\scale4x.onnx in the patcher's
    folder (or one above it)."""
    candidates = [extra] if extra else []
    if os.environ.get("WAIFU2X_SWIN_ONNX"):
        candidates.append(Path(os.environ["WAIFU2X_SWIN_ONNX"]))
    for top in Path(__file__).resolve().parents[1:4]:
        for tools in ("Tools", "tools"):
            candidates.append(top / tools / "waifu2x" / "swin_unet" / "art" / MODEL_FILE)
    for c in candidates:
        if c and c.is_file():
            return c
    raise ModelMissing("The 4x model is not installed: put swin_unet\\art\\scale4x.onnx (unlimited.waifu2x.net) in "
                       "a tools\\waifu2x folder beside the patcher, or set WAIFU2X_SWIN_ONNX.")


_sessions: dict = {}


def _session(model: Path):
    try:
        import onnxruntime as ort
    except ImportError as exc:
        raise ModelMissing("The 4x model needs onnxruntime and numpy (pip install onnxruntime).") from exc
    s = _sessions.get(model)
    if s is None:
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        s = _sessions[model] = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
    return s


def _run(session, rgb):
    """rgb: float32 H x W x 3 in 0..1 -> its 4x (4H x 4W x 3), tile by tile."""
    import numpy as np
    h, w = rgb.shape[:2]
    core = TILE - 2 * CONTEXT
    padded = np.pad(rgb, ((CONTEXT, CONTEXT + core), (CONTEXT, CONTEXT + core), (0, 0)), mode="edge")
    out = np.zeros((h * FACTOR, w * FACTOR, 3), np.float32)
    for y in range(0, h, core):
        for x in range(0, w, core):
            tile = padded[y:y + TILE, x:x + TILE]
            res = session.run(["y"], {"x": np.ascontiguousarray(tile.transpose(2, 0, 1)[None])})[0][0]
            res = res.transpose(1, 2, 0)
            off = (res.shape[0] - core * FACTOR) // 2       # the model's own offset already cut: 0
            res = res[off:off + core * FACTOR, off:off + core * FACTOR]
            ch, cw = min(core, h - y) * FACTOR, min(core, w - x) * FACTOR
            out[y * FACTOR:y * FACTOR + ch, x * FACTOR:x * FACTOR + cw] = res[:ch, :cw]
    return np.clip(out, 0.0, 1.0)


def _premul(px):
    """uint8 H x W x 4 (RGBA straight) -> int32 (a, r*a, g*a, b*a)/255 like ua_premul (ua_div255)."""
    import numpy as np
    p = px.astype(np.int32)
    a = p[..., 3]

    def d(x):
        return (x + 1 + (x >> 8)) >> 8
    return np.stack([a, d(p[..., 0] * a), d(p[..., 1] * a), d(p[..., 2] * a)], axis=-1)


def _bad_blocks(big, src):
    """Bool h x w: the blocks of `big` (uint8 4h x 4w x 4) that fail ua_block_fits_at against `src` (h x w x 4)."""
    import numpy as np
    h, w = src.shape[:2]
    s = _premul(big).reshape(h, FACTOR, w, FACTOR, 4).sum(axis=(1, 3))
    avg = (s + FACTOR * FACTOR // 2) // (FACTOR * FACTOR)
    p = _premul(src)
    pe = np.pad(p, ((1, 1), (1, 1), (0, 0)), mode="edge")    # edge pixels repeat: same min/max as skipping them
    lo = np.full_like(p, 255)
    hi = np.zeros_like(p)
    for dy in range(3):
        for dx in range(3):
            n = pe[dy:dy + h, dx:dx + w]
            lo = np.minimum(lo, n)
            hi = np.maximum(hi, n)
    return ((avg < lo - TOL) | (avg > hi + TOL)).any(axis=-1), lo, hi, avg


def repair(big, src):
    """Every 4x4 block of `big` (uint8 RGBA, 4x `src`) made to pass the renderer's check; returns (fixed, moved,
    replaced) block counts' array and numbers."""
    import numpy as np
    h, w = src.shape[:2]
    moved = replaced = 0
    for _round in range(3):
        bad, lo, hi, avg = _bad_blocks(big, src)
        if not bad.any():
            return big, moved, replaced
        target = np.clip(avg, lo - TOL + MARGIN, hi + TOL - MARGIN)
        shift = (target - avg).astype(np.float32)                 # premultiplied, per block
        for by, bx in zip(*np.nonzero(bad)):
            blk = big[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4].astype(np.float32)
            a = blk[..., 3:4] / 255.0
            pre = np.concatenate([blk[..., 3:4], blk[..., :3] * a], axis=-1) + shift[by, bx]
            pa = np.clip(pre[..., 0:1], 0, 255)
            rgb = np.where(pa > 0, np.clip(pre[..., 1:], 0, pa) * 255.0 / np.maximum(pa, 1e-6), 0)
            big[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4] = np.concatenate([np.rint(rgb), np.rint(pa)], -1).astype(np.uint8)
        moved += int(bad.sum())
    bad = _bad_blocks(big, src)[0]
    for by, bx in zip(*np.nonzero(bad)):                           # still off: the block is its pixel
        big[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4] = src[by, bx]
        replaced += 1
    if _bad_blocks(big, src)[0].any():
        raise PictureError("a 4x4 block could not be repaired")   # cannot happen: a pixel's own block fits it
    return big, moved, replaced


def _to_array(img):
    import numpy as np
    return np.frombuffer(bytes(img.data), np.uint8).reshape(img.height, img.width, 4).copy()


def upscale_array(session, img):
    """The patcher's RGBA picture `img` -> uint8 4h x 4w x 4 (before repair)."""
    import numpy as np
    src = _to_array(img)
    alpha_used = bool((src[..., 3] != 255).any())
    if not alpha_used:
        rgb = _run(session, src[..., :3].astype(np.float32) / 255.0)
        out = np.empty(rgb.shape[:2] + (4,), np.uint8)
        out[..., :3] = np.rint(rgb * 255.0)
        out[..., 3] = 255
        return out
    padded = waifu2x._padded(img, PAD)
    waifu2x._bleed(padded)
    p = _to_array(padded)
    rgb = _run(session, p[..., :3].astype(np.float32) / 255.0)
    a1 = np.repeat(p[..., 3:4].astype(np.float32) / 255.0, 3, axis=-1)
    alpha = _run(session, a1).mean(axis=-1)
    cut = PAD * FACTOR
    rgb, alpha = rgb[cut:-cut, cut:-cut], alpha[cut:-cut, cut:-cut]
    out = np.empty(rgb.shape[:2] + (4,), np.uint8)
    out[..., 3] = np.rint(alpha * 255.0)
    out[..., :3] = np.where(out[..., 3:4] > 0, np.rint(rgb * 255.0), 0)
    return out


def upscale_many(pictures: dict, factor: int = FACTOR, model: Path | None = None, stats: dict | None = None) -> dict:
    """{name: picture} each made 4x bigger by the swin_unet model, transparency kept, every block passing the
    renderer's check. `stats` (optional) gets {name: (blocks moved, blocks replaced)}."""
    if factor != FACTOR:
        raise PictureError("The swin_unet model makes pictures 4 times bigger.")
    session = _session(find_model(model))
    out = {}
    for name, img in pictures.items():
        big = upscale_array(session, img)
        big, moved, replaced = repair(big, _to_array(img))
        if stats is not None:
            stats[name] = (moved, replaced)
        res = type(img)(img.width * FACTOR, img.height * FACTOR)
        res.data[:] = big.tobytes()
        out[name] = res
    return out
