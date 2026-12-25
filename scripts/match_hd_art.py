"""Give the shipped black-matted HD pictures the game's own colors (hd_art_pipeline 1.1's match_source), without the model
files: python scripts/match_hd_art.py <fish|plant> <folder of a patched game copy> [2 4]
Rewrites assets/hd_art/<ft|pt>/<k>x: each picture that listing.json marks edge_unmatted and version 1.0, and its entry."""
from __future__ import annotations

import hashlib
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hd_art_pipeline import fp_config, hd_art_build as build  # noqa: E402

Image.MAX_IMAGE_PIXELS = None


def boxes(e):
    """(x, y, w, h, texel x, texel y) of each cell, glyph or the whole picture."""
    k, g = e["scale"], e.get("gutter", 0)
    if e["kind"] == "glyphs":
        for b in e["glyphs"]:
            x0, y0, x1, y1 = b["logical"]
            yield x0, y0, x1 - x0, y1 - y0, b["texels"][0], b["texels"][1]
        return
    w, h = e["cell_w"], e["cell_h"]
    for r in range(e["rows"]):
        for c in range(e["cols"]):
            yield c * w, r * h, w, h, c * (w * k + 2 * g) + g, r * (h * k + 2 * g) + g


def matched(job):
    folder, e, source = job
    data = Path(source).read_bytes()
    if hashlib.sha256(data).hexdigest() != e["source_sha256"]:
        raise SystemExit(f"{source} is not the picture the HD art was made from")
    own = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
    tex = np.array(Image.open(folder / e["file"]).convert("RGBA"))
    k, g = e["scale"], e.get("gutter", 0)
    for x, y, w, h, tx, ty in boxes(e):
        cell = build.match_source(tex[ty:ty + h * k, tx:tx + w * k], own[y:y + h, x:x + w], k)
        tex[ty - g:ty + h * k + g, tx - g:tx + w * k + g] = build._extrude(cell, g)
    buf = io.BytesIO()
    Image.fromarray(tex, "RGBA").save(buf, "PNG", optimize=False, compress_level=6)
    return e["source"], buf.getvalue()


def main(argv):
    game, copy, scales = argv[0], Path(argv[1]), [int(k) for k in argv[2:]] or [2, 4]
    pictures = {p.key: p for p in fp_config.pictures(game, copy)}
    for k in scales:
        folder = ROOT / "assets" / "hd_art" / {"fish": "ft", "plant": "pt"}[game] / f"{k}x"
        listing = json.loads((folder / "listing.json").read_text(encoding="utf-8"))
        todo = {e["source"]: e for e in listing["pictures"] if e["edge_unmatted"] and e["pipeline_version"] == "1.0"}
        with ProcessPoolExecutor(3) as pool:
            for key, png in pool.map(matched, [(folder, e, str(pictures[s].path)) for s, e in todo.items()]):
                e = todo[key]
                (folder / e["file"]).write_bytes(png)
                e.update(png_sha256=hashlib.sha256(png).hexdigest(), pipeline_version=build.PIPELINE_VERSION,
                         cache_key=build.cache_key(e["source_sha256"], k, pictures[key]))
        (folder / "listing.json").write_text(json.dumps(listing, indent=1), encoding="utf-8", newline="\r\n")
        print(f"{game} {k}x: {len(todo)} pictures matched")


if __name__ == "__main__":
    main(sys.argv[1:])