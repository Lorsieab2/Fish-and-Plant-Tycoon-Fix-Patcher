"""The Picture tab's preview scenes (the picture kit's filter_preview.py hook, preview_scene): one game screen at the
game's own size, drawn at run time from the player's vanilla game folder (read only; no game art ships), with the
subject the preview opens on. The owner, 2026-12-09: "for fish/plant tycoon: use either a closeup for a plant or a
fish ... separate pics for each game".

  Fish Tycoon   one fish, drawn as Picture Studio draws it (pictures_fish), in Tank 1's water (MAINTANK1_BG_PNG.png)
  Plant Tycoon  one grown plant in its pot, drawn as the greenhouse draws it (pictures_plant's planner, at a pot's
                place), on the greenhouse (main_bg.png)
"""
from __future__ import annotations

from pathlib import Path

FISH_BACKGROUND = "MAINTANK1_BG_PNG.png"
FISH = {"subject": "fish", "body": 7, "fin": 7, "stage": "adult", "state": "healthy", "facing": "left", "frame": 0}
FISH_AT = (345, 250)                       # the fish's top left in the tank (game pixels)
PLANT_BACKGROUND = "main_bg.png"
PLANT = (12, 17, 0, "bloom")              # foliage, flower, shape, stage (pictures_plant.grow_custom)
PLANT_POT = 7                             # the greenhouse's middle row, middle pot (pictures_plant.GREENHOUSE_PLACES)


def fish_scene(folder):
    import pictures_fish as pf
    renderer = pf.load(Path(folder))
    frame = renderer.sheets.image(FISH_BACKGROUND).copy()
    fish = renderer.render_custom(FISH)
    box = fish.bbox()
    if box is None:
        return None
    x0, y0, x1, y1 = box
    frame.draw(fish, FISH_AT[0] - x0, FISH_AT[1] - y0)
    return frame, (FISH_AT[0], FISH_AT[1], x1 - x0, y1 - y0)


def plant_scene(folder):
    import pictures_plant as pp
    renderer = pp.load(Path(folder))
    frame = renderer.sheets.image(PLANT_BACKGROUND).copy()
    plant = pp.grow_custom(*PLANT)
    plant.water = 600                     # wet soil, as the greenhouse's sample pots
    x, y = pp.GREENHOUSE_PLACES[PLANT_POT]
    layer = pp.composite(renderer.sheets, renderer.planner.plan(plant, x, y), origin=(0, 0),
                         size=(frame.width, frame.height))
    box = layer.bbox()
    if box is None:
        return None
    frame.draw(layer, 0, 0)
    x0, y0, x1, y1 = box
    return frame, (x0, y0, x1 - x0, y1 - y0)


SCENES = {"fish": fish_scene, "plant": plant_scene}


def preview_scene(game_id: str, folder):
    """(frame, focus) for the game's preview, or None when there is no folder."""
    if not folder:
        return None
    return SCENES[game_id](folder)
