"""HD art samples for Fish Tycoon and Plant Tycoon (developer tool; numpy, Pillow, onnxruntime, scipy).

One sheet per game: each row a piece of game art drawn at the same in-game size (4 screen pixels per game
pixel) four ways: original sharp (nearest) | original smooth (bilinear) | 2x HD art | 4x HD art.  The HD art is
made by src/hd_art_pipeline (hd_art_build with ft_config / pt_config), cached in <out>/work.

    python scripts/hd_art_samples_fp.py --fish "<COPY of Fish Tycoon>" --plant "<COPY of Plant Tycoon>"
        --models "<folder with scale2x.onnx and scale4x.onnx>" --out "<folder>"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hd_art_pipeline import hd_art_build as hb  # noqa: E402

S = 4                                   # screen pixels per game pixel
GRAY = (96, 96, 96, 255)
COLUMNS = ("original sharp", "original smooth", "2x", "4x")

# (label, picture key, what): ("cell", n) | ("rect", (x0, y0, x1, y1)) | ("text", "words")
ROWS = {
    "fish": (
        ("Fish body (species 3)", "Images/FISH_03_body_Grid.png", ("cell", 0)),
        ("Fish body (species 12)", "Images/FISH_12_body_Grid.png", ("cell", 0)),
        ("Fish top fin (species 3)", "Images/FISH_03_top_Grid.png", ("cell", 0)),
        ("DS fish body (patcher)", "ftfp/Images/FISH_25_body_Grid.png", ("cell", 0)),
        ("Tank plant (orange flower)", "Images/tankobject_plant05_orangeflower.png", ("rect", None)),
        ("Seahorse", "Images/seahorse_body_Grid.png", ("cell", 0)),
        ("Decoration (pagoda)", "Images/pagoda1.png", ("rect", None)),
        ("Tank background (crop)", "Images/maintank1_bg_png.png", ("rect", (300, 330, 460, 450))),
        ("Button (Play, mouse over)", "Images/mainmenuplaybutton.png", ("cell", 1)),   # frame 0 is clear
        ("Font (Paddington 18)", "Images/paddington_tt_18.png", ("text", "Fish Tycoon $1,234!")),
    ),
    "plant": (
        ("Foliage (Fern, crop)", "Images/Fern.png", ("rect", (0, 0, 136, 195))),
        ("Flower (56 x 56 sheet)", "Images/Flowers56x56_Grid.png", ("cell", 3)),
        ("New flower (patcher)", "ptfp/Images/flowers64x64_grid.png", ("cell", 30)),
        ("Bug", "Images/small_bugs.png", ("cell", 0)),
        ("Decoration (turtle)", "Images/turtle1.png", ("rect", None)),
        ("Greenhouse background (crop)", "Images/main_bg.png", ("rect", (300, 60, 460, 180))),
        ("Button (Play)", "Images/play_button.png", ("cell", 0)),
        ("Font (PT font small)", "Images/PTfontsmall.png", ("text", "Plant Tycoon $1,234!")),
    ),
}


def _region(img: Image.Image, e: dict, k: int, what) -> Image.Image:
    """The logical piece `what` of picture `e`: from the original (k = 1) or its k-times texture."""
    kind, arg = what
    if kind == "text":
        glyphs = {g["code"]: g for g in e["glyphs"]}
        first = e["glyphs"][0]
        boxes = [glyphs.get(ord(ch), first) for ch in arg]
        h = max(g["logical"][3] - g["logical"][1] for g in boxes)
        out = Image.new("RGBA", (sum(g["advance"] for g in boxes) * k, h * k))
        x = 0
        for g in boxes:
            box = g["logical"] if k == 1 else g["texels"]
            piece = img.crop(tuple(box))
            out.alpha_composite(piece, (x * k, 0))
            x += g["advance"]
        return out
    if kind == "cell":
        c, r = arg % e["cols"], arg // e["cols"]
        cw, ch = e["cell_w"], e["cell_h"]
        if k == 1:
            return img.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
        g = e["gutter"]
        x, y = c * (cw * k + 2 * g) + g, r * (ch * k + 2 * g) + g
        return img.crop((x, y, x + cw * k, y + ch * k))
    rect = arg or (0, 0, e["logical_w"], e["logical_h"])
    return img.crop(tuple(v * k for v in rect))


def _shown(piece: Image.Image, k: int, smooth: bool) -> Image.Image:
    """A k-times piece drawn at S screen pixels per game pixel."""
    size = (piece.width * S // k, piece.height * S // k)
    if size == piece.size:
        return piece
    return piece.resize(size, Image.BILINEAR if smooth else Image.NEAREST)


def sheet(game: str, source: Path, models: Path, out: Path) -> Path:
    config = __import__(f"hd_art_pipeline.{'ft' if game == 'fish' else 'pt'}_config", fromlist=["pictures"])
    wanted = {key.lower() for _l, key, _w in ROWS[game]}            # Fish Tycoon's ft.dat names are lower case
    pics = [p for p in config.pictures(source) if p.key.lower() in wanted]
    missing = wanted - {p.key.lower() for p in pics}
    if missing:
        raise SystemExit(f"not in the {game} config: {sorted(missing)}")
    work = out / "work"
    up = hb.Upscaler(models)
    hb.build_game(game, pics, [2, 4], up, work, work / "cache")
    listing = {k: {e["source"].lower(): e for e in json.loads((work / game / f"{k}x" / "listing.json").read_text(
        encoding="utf-8"))["pictures"]} for k in (2, 4)}
    by_key = {p.key.lower(): p for p in pics}
    rows = []
    for label, key, what in ROWS[game]:
        key = key.lower()
        e = listing[4][key]
        orig = Image.open(by_key[key].path).convert("RGBA")
        base = _region(orig, e, 1, what)
        cells = [_shown(base, 1, False), _shown(base, 1, True)]
        for k in (2, 4):
            ek = listing[k][key]
            tex = Image.open(work / game / f"{k}x" / ek["file"]).convert("RGBA")
            cells.append(_shown(_region(tex, ek, k, what), k, True))
        rows.append((label, cells))
    font = ImageFont.load_default()
    pad, head, label_h = 16, 28, 18
    col_w = max(c.width for _l, cells in rows for c in cells)
    width = pad + 4 * (col_w + pad)
    height = head + sum(label_h + max(c.height for c in cells) + pad for _l, cells in rows) + pad
    canvas = Image.new("RGBA", (width, height), GRAY)
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(COLUMNS):
        draw.text((pad + i * (col_w + pad), 8), name, fill=(255, 255, 255, 255), font=font)
    y = head
    for label, cells in rows:
        draw.text((pad, y), label, fill=(255, 255, 160, 255), font=font)
        y += label_h
        for i, c in enumerate(cells):
            canvas.alpha_composite(c, (pad + i * (col_w + pad), y))
        y += max(c.height for c in cells) + pad
    path = out / f"{'ft' if game == 'fish' else 'pt'}_sample.png"
    canvas.convert("RGB").save(path)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fish", type=Path, help="a COPY of the Fish Tycoon folder")
    ap.add_argument("--plant", type=Path, help="a COPY of the Plant Tycoon folder")
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for game, source in (("fish", a.fish), ("plant", a.plant)):
        if source:
            print(sheet(game, source, a.models, a.out))


if __name__ == "__main__":
    main()
