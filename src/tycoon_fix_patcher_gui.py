#!/usr/bin/env python3
"""Tkinter GUI for the combined Fish and Plant Tycoon fix patcher."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

import cheat
import difficulty_sliders as sliders
import experimental
from picture_kit import filter_preview
from picture_kit import styles as picture_styles
import fp_hd_art
import memory_needed
import picture_image
import picture_preview
import scroll_both
import tools_tab

from tycoon_fix_patcher import (
    CombinedPatchError,
    GAMES,
    capture_run,
    default_output_dir,
    find_game_in_parent,
    output_dir_at,
    patch_settings,
    restore_game,
    setting_asset_files,
    setting_checksum_note,
    setting_companion_details,
    setting_companion_files,
    setting_patch_details,
)


APP_NAME = "Fish & Plant Tycoon Fix Patcher"
CREATOR_DESCRIPTION = "🪴 Created with Codex AI, with contributions from Claude AI. Made with love by Lorsieab2 :) 🐟"
CREATOR_TEXT = "Created with Codex AI, with contributions from Claude AI. Made with love by Lorsieab2 :)"
FLOWER_NAMES_CREDIT = "Plant Tycoon flower names (Add unused flowers): credit to Virtual_Lady and Lorsieab2."
ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "patcher_local_settings.json"
FISH_PICTURE_PATH = ROOT / "assets" / "fish.png"
PLANT_PICTURE_PATH = ROOT / "assets" / "plant.png"
WINDOW_ICON_PATHS = (ROOT / "assets" / "patcher_icon_64.png", ROOT / "assets" / "patcher_icon_32.png")
# Beside the title, each game's own icon at 64 px, shown at its own size (the owner, 2026-12-10, every patcher):
# Plant Tycoon's 64x64 frame; Fish Tycoon has none, so its 32x32 frame doubled with square pixels (the owner's pick).
TITLE_ICON_PATHS = {"fish": ROOT / "assets" / "fish_title_icon_64.png",
                    "plant": ROOT / "assets" / "plant_title_icon_64.png"}
# Settings files written before v1.0.15 record only which settings were
# enabled, not which existed. These are the settings those versions had, so
# anything added later falls back to its manifest default.
LEGACY_KNOWN_SETTINGS = {
    "fish": [
        "crimson_comet_20_percent_cure",
        "unknown_chemical_three_uses",
        "universal_supply_slots",
        "golden_seahorse_repurchase",
    ],
    "plant": ["no_old_age_plant_deaths"],
}
# The owner: "Check for updates" opens the base GitHub repository, not the
# releases page.
RELEASES_URL = (
    "https://github.com/Lorsieab2/Fish-and-Plant-Tycoon-Fix-Patcher/"
)

# --- Patch selection: the four preset buttons and Patch Selection Settings ---
# Laid out and worded as in the Virtual Villagers Fun Patcher (all the owner's
# patchers match). Each preset REPLACES the ticks in both games; a setting
# that needs another one brings it along (requires_settings).
PRESET_BUTTONS = (
    ("Select All Patches", "select_all"),
    ("Default Patches", "default_patches"),
    ("Owner's Defaults", "owners_defaults"),
    ("Deselect All Patches", "deselect_all"),
)
PRESET_TITLES = {key: text for text, key in PRESET_BUTTONS}
# The owner (2026-11-01): "a new Owner's Default's setting will turn every
# patch ON, except for the "everything is free" cheat." By exact id, as VV's
# Owner's Defaults lists the patches it leaves off. Free upgrades and Add
# Money are therefore ticked by it. The owner (2026-11-01): "For Owner's Defaults,
# I'd like to have the ingame fonts toggled on." So Render Unicode with In-Game
# Fonts is on and Use Unicode Font (which excludes it) stays off.
# The owner (2026-12-09): "turn on the 4x upscaled graphics in owners defaults" -- Owner's Defaults
# ticks Sharp Full Screen Picture with each game's Picture style set to Upscaled Art (it replaces
# 2026-12-08's "turn off the 4k filter for all games"; Default Patches still leaves it off).
# The owner (2026-12-09), for Fish/Plant: "Yes, AI 4K at 50%" -- the style is now the AI 4K Filter, at Strength 50.
OWNERS_DEFAULTS_OFF = frozenset({"everything_free", "unicode_system_font", "red_dead"})
OWNERS_DEFAULTS_PICTURE_STYLE = picture_styles.AI_4K
OWNERS_DEFAULTS_PICTURE_STRENGTH = 50
# The owner (2026-11-01): "anything that sets prices to 0 is DEFAULT OFF".
# Every setting that makes a price $0; tests pin them off by default and out
# of Default Patches.
PRICE_ZERO_SETTINGS = frozenset({"free_upgrades", "everything_free"})
PATCH_SELECTION_TITLE = "Patch Selection Settings"
PATCH_SELECTION_HEADING = "Tick or untick patches in every game at once"
PATCH_SELECTION_TEXT = (
    "Choose patches below, then press Tick These or Untick These. Each patch is "
    "changed in every game that has it (the games are listed beside its name). "
    "A patch that needs another one turns it on too, just as when you tick it yourself, "
    "and of two patches that cannot be on together only one stays ticked."
)
# The "?" guides for the patch selection buttons (VV: data/how_to_use.json).
PATCH_HELP = {
    "select_all": (
        "Select All Patches",
        [
            "Ticks every patch in both games.",
            "Except Everything is Free (a CHEAT), which you tick yourself.",
            "Of two patches that cannot both be on (the two Unicode text settings), it ticks the "
            "default one, Render Unicode with In-Game Fonts.",
            "It replaces the current ticks; any row can still be changed by hand afterwards.",
        ],
    ),
    "default_patches": (
        "Default Patches",
        [
            "Ticks each game's recommended set, the one a fresh install starts with: every fix, "
            "and the new fish, flowers, store items, Time Warp and the EXPERIMENTAL settings, so "
            "the copies are the \"- Modded Upgrades\" ones.",
            "Cheats and anything free stay off until you tick them: every setting that makes prices "
            "$0 (Free upgrades and Everything is Free), Add Money, Buy Multiple Golden Seahorses "
            "and the Optimize Prices button.",
            "The AI 4K Filter stays off too, and Picture size is Off; turn them on yourself on the Upscaling tab "
            "(Owner's Defaults turns the filter on, at Strength 50).",
            "It replaces the current ticks; any row can still be changed by hand afterwards.",
        ],
    ),
    "owners_defaults": (
        "Owner's Defaults",
        [
            "Ticks the patcher owner's own choice: every patch in both games except Everything is Free "
            "and Use Unicode Font (it keeps Render Unicode with In-Game Fonts, which excludes it).",
            "The Upscaling tab's AI 4K Filter is on, at Strength 50, in both games; Picture size stays Off.",
            "On top of Default Patches that includes Free upgrades (every item on the Upgrades "
            "screen costs $0), Add Money, Buy Multiple Golden Seahorses and the Optimize Prices "
            "button.",
            "It replaces the current ticks; any row can still be changed by hand afterwards.",
        ],
    ),
    "deselect_all": (
        "Deselect All Patches",
        ["Unticks every patch in both games, so you can tick just the ones you want."],
    ),
    "patch_selection_settings": (
        "Patch Selection Settings",
        [
            "Opens a list of every patch by name, with the games that have it.",
            "Tick the patches you want, then press Tick These to turn them on in every game that "
            "has them, or Untick These to turn them off.",
            "A patch that needs another patch turns that one on too, just as when you tick it yourself.",
        ],
    ),
}


# The Upscaling tab holds every picture setting (the owner, 2026-12-11, as in the Virtual Villagers patcher's
# docs/wip/upscaling-tab-plan.md): each game's Picture size, the AI 4K Filter's own switch (the row "Sharp Full Screen
# Picture (AI 4K Filter)", no longer drawn on the Patches tab), its style and Strength, and HD art.
SHARP_PICTURE_SETTING = "sharp_picture"
UPSCALING_TAB_ROWS = {SHARP_PICTURE_SETTING}        # rows ticked on the Upscaling tab, not the Patches tab
# Picture size: two choices, one or the other (the owner, 2026-12-12: "i want two settings mutually exclusive: Stretch
# to Screen, and off"; "i want stretch to screen off in owners defaults"): Off everywhere by default. Off keeps the
# game's own shape -- the game as it is with the filter off (nothing installed), black bars at the sides with the
# filter on (Stretch=0); Stretch to Screen fills the screen with or without the filter (Stretch=1, in the kit's plain
# Pixel-Sharp style without it). Settings key "upscaling_fits" {game: "off"|"stretch"}.
UPSCALING_FIT_LABEL = "Picture size:"
UPSCALING_FIT_OFF = "Off (the game keeps its own shape)"
UPSCALING_FIT_STRETCH = "Stretch to Screen"
UPSCALING_FITS = (("off", UPSCALING_FIT_OFF), ("stretch", UPSCALING_FIT_STRETCH))
UPSCALING_FIT_KEYS = tuple(key for key, _label in UPSCALING_FITS)
# Both games stretch. Fish Tycoon's bigger picture is Maximizable Window's (native/ftfp_fish_window), which maps the
# mouse for it and reads the same "Stretch=" key as Sharp Picture.dll, so Fish's Stretch to Screen needs that patch:
# greyed out with a note while it is off, and the build then writes Off (the owner, 2026-12-12; never turned on here).
UPSCALING_STRETCH_GAMES = {"fish", "plant"}
UPSCALING_STRETCH_NEEDS = {"fish": "maximizable_window"}       # fish_patcher.MAXIMIZABLE_WINDOW_SETTING
UPSCALING_STRETCH_NEEDS_NOTE = "Stretch to Screen needs Maximizable window (Patches tab)."
UPSCALING_FILTER_LABEL = "AI 4K Filter (Sharp Full Screen Picture)"
UPSCALING_FILTER_NOTE = ("With the filter on, Off keeps the picture's shape with black bars at the sides; Stretch to "
                         "Screen fills the whole screen.")
# The "?" guides of the Upscaling tab and of the patch rows' own Settings windows.
SETTING_HELP = {
    "sharp_picture_fit": (
        "Picture size",
        [
            "How the game's picture fills a window or screen bigger than the game.",
            "Off (the default) keeps the game's own shape: with the AI 4K Filter off the game is as it is without the "
            "patcher; with the filter on the picture is drawn bigger with black bars at the sides.",
            "Stretch to Screen fills the whole screen, with or without the filter; everything looks a little wider. "
            "Without the filter the game's own pixels are made big (the Pixel-Sharp style).",
            "The mouse is not changed either way: every click lands where it did.",
            "Fish Tycoon's Stretch to Screen needs Maximizable window on the Patches tab; without it Picture size is "
            "Off.",
            "Patch again after a change.",
        ],
    ),
}


# The Picture tab (the owner, 2026-12-08: "how about putting the upscale stuff in a new patcher tab? settings for
# each game!!"): each game's picture style when Sharp Full Screen Picture is ticked. Written as "Style=" into
# "Sharp Picture.ini"; the black bars or stretch choice sits there too.
import fish_patcher as _fp  # noqa: E402  (Upscaled Art hidden in this release: fish_patcher.UPSCALED_ART_HIDDEN)
PICTURE_STYLES = tuple(s for s in picture_styles.STYLES if s[0] in _fp.SHARP_PICTURE_STYLES)
PICTURE_TAB_INTRO = picture_styles.TAB_INTRO
# HD art (the owner, 2026-12-11): "HD art: Disabled / 2x / 4x" per game, Disabled by default, 4x in Owner's Defaults.
# Written as "HDScale=" into "Sharp Picture.ini" with that scale's art (fish_patcher.install_hd_art).
PICTURE_HD_LABEL = "HD art:"
PICTURE_HD_CHOICES = ((0, "Disabled"), (2, "2x"), (4, "4x"))
PICTURE_HD_HELP = ("The game's pictures redrawn at 2x or 4x, drawn at their normal size. Needs a graphics card with "
                   "Shader Model 3; otherwise the AI 4K Filter is used. The art is a separate download on the release "
                   "page (\"Fish HD Art 2x\" and so on, one per game and scale): unzip it into this patcher's folder.")
OWNERS_DEFAULTS_PICTURE_HD = 4


def chosen_sharp_picture_style(app, game_id: str) -> str:
    variable = vars(app).get("picture_styles", {}).get(game_id)
    value = variable.get() if variable is not None else ""
    return value if value in {s[0] for s in PICTURE_STYLES} else PICTURE_STYLES[0][0]


def chosen_sharp_picture_strength(app, game_id: str) -> int:
    """The Picture tab's AI 4K Filter Strength for a game (0..100, steps of 5; 50 when unset)."""
    variable = vars(app).get("picture_strengths", {}).get(game_id)
    try:
        value = int(round(float(variable.get()))) if variable is not None else None
    except (tk.TclError, ValueError, TypeError):
        value = None
    return picture_styles.strength_or_default(value)


def chosen_sharp_picture_hd(app, game_id: str) -> int:
    """The Upscaling tab's HD art scale for a game: 0 (Disabled), 2 or 4; 0 when unset."""
    variable = vars(app).get("picture_hd", {}).get(game_id)
    try:
        value = variable.get() if variable is not None else 0
    except (tk.TclError, ValueError):
        value = 0
    return _fp.hd_scale_or_default(value)


def share_hd_art(app) -> None:
    """The patcher's own windows draw each game's pictures from its HD art when it is on (picture_image)."""
    for gid in GAMES:
        picture_image.hd_scales[gid] = chosen_sharp_picture_hd(app, gid)


def upscaling_stretch_allowed(app, game_id: str) -> bool:
    """Whether a game can stretch now: Fish Tycoon only with Maximizable window ticked."""
    if game_id not in UPSCALING_STRETCH_GAMES:
        return False
    needed = UPSCALING_STRETCH_NEEDS.get(game_id)
    if needed is None:
        return True
    variable = vars(app).get("patch_vars", {}).get(game_id, {}).get(needed)
    try:
        return bool(variable.get()) if variable is not None else False
    except tk.TclError:
        return False


def picked_upscaling_fit(app, game_id: str) -> str:
    """The Picture size the player picked ("off" or "stretch"), kept even while it cannot apply."""
    variable = vars(app).get("upscaling_fits", {}).get(game_id)
    try:
        value = variable.get() if variable is not None else "off"
    except tk.TclError:
        value = "off"
    return value if value in UPSCALING_FIT_KEYS and game_id in UPSCALING_STRETCH_GAMES else "off"


def chosen_upscaling_fit(app, game_id: str) -> str:
    """A game's Picture size as built: "off" or "stretch" (Off when unset, bad, or when the game cannot stretch now:
    Fish Tycoon without Maximizable window)."""
    return picked_upscaling_fit(app, game_id) if upscaling_stretch_allowed(app, game_id) else "off"


def upscaling_filter_on(app, game_id: str) -> bool:
    """The AI 4K Filter's switch for a game: its row's tick."""
    variable = vars(app).get("patch_vars", {}).get(game_id, {}).get(SHARP_PICTURE_SETTING)
    try:
        return bool(variable.get()) if variable is not None else False
    except tk.TclError:
        return False


def upscaling_companion_needed(filter_on: bool, fit: str, hd_scale: int = 0) -> bool:
    """Whether a game's build ships "Sharp Picture.dll": the AI 4K Filter on, Stretch to Screen, or HD art."""
    return bool(filter_on) or fit == "stretch" or hd_scale > 0


def upscaling_style(filter_on: bool, chosen: str) -> str:
    """The style written for a game: the chosen one with the filter on, else the kit's plain Pixel-Sharp (the game's
    own pixels made big, for Stretch to Screen or HD art without the filter)."""
    return chosen if filter_on else picture_styles.PIXEL_SHARP


def saved_upscaling_fits(data: dict, filter_on: dict[str, bool]) -> dict[str, str]:
    """Each game's saved fit ("off" or "stretch"). A settings file from before the Upscaling tab has only
    "sharp_picture_fit" (Plant Tycoon's, used while the filter row was ticked): Plant takes it when its filter is
    ticked, else Off -- the same build as before. An older "bars" is Off; a bad value is Off."""
    saved = data.get("upscaling_fits")
    old = "stretch" if data.get("sharp_picture_fit") == "stretch" else "off"
    out = {}
    for game in GAMES:
        if isinstance(saved, dict):
            fit = saved.get(game) if saved.get(game) in UPSCALING_FIT_KEYS else "off"
        else:
            fit = old if game == "plant" and filter_on.get(game) else "off"     # Fish never stretched then
        out[game] = fit if game in UPSCALING_STRETCH_GAMES else "off"
    return out


def sharp_picture_fit_for(fit: str) -> str:
    """The patcher's own fit word ("Stretch=" in the ini) for a Picture size: "stretch", or "bars" for Off."""
    return "stretch" if fit == "stretch" else "bars"


# A patch row's own Settings... window (the Virtual Families and Virtual Villagers patchers': a patch's options sit
# behind a button on its row). One mechanism for every such row: each Difficulty Slider. (Plant Tycoon's Sharp Full
# Screen Picture row had one for black bars or stretch; that choice is now the Upscaling tab's Picture size.)
PATCH_SETTINGS_BUTTON = "Settings..."


def has_patch_settings(game_id: str, setting_id: str) -> bool:
    return setting_id in sliders.BY_ID


SLIDER_SETTINGS_INTRO = (
    "The slider reads -10 to 10: 10 is 10 times, -10 a tenth, -2 half, and 1, in the middle, the normal game. Drag "
    "it or type a number in the box (0.5 and -2 both mean half). It is used only while this patch is ticked. Patch "
    "the game again after changing it.")
for _slider in sliders.BY_ID.values():
    PATCH_HELP["slider:" + _slider.setting_id] = (_slider.name, list(_slider.guide))


def load_slider_settings(data: dict) -> dict[str, int | float]:
    """The sliders' numbers a settings file keeps ("difficulty_sliders": {id: number}), each kept within 0.1-10; a
    missing or unreadable one is 1, the normal game."""
    return sliders.clean_values(data.get("difficulty_sliders") if isinstance(data, dict) else None)


def with_requirements(game_id: str, ids) -> set[str]:
    """The settings plus every setting they need, as ticking them by hand does."""
    settings = patch_settings(game_id)
    chosen = {setting_id for setting_id in ids if setting_id in settings}
    pending = list(chosen)
    while pending:
        for needed in settings[pending.pop()].get("requires_settings", []):
            if needed in settings and needed not in chosen:
                chosen.add(needed)
                pending.append(needed)
    return chosen


UNICODE_FONT_SETTING = "unicode_system_font"
DEFAULT_UNICODE_FONT = "Segoe UI"


def unicode_font_families(master) -> list[str]:
    """The installed font families (not the vertical "@" ones), Segoe UI first."""
    try:
        from tkinter import font as tkfont
        names = sorted({f for f in tkfont.families(master) if f and not f.startswith("@")}, key=str.casefold)
    except tk.TclError:
        names = []
    return [DEFAULT_UNICODE_FONT] + [f for f in names if f != DEFAULT_UNICODE_FONT]


def chosen_unicode_font(app) -> str:
    variable = vars(app).get("unicode_font")      # not getattr: a Tk without it recurses
    return (variable.get().strip() if variable is not None else "") or DEFAULT_UNICODE_FONT


def chosen_unicode_font_file(app) -> str:
    """The font file chosen in the Tools tab's "Unicode Font..." window ("" for none)."""
    variable = vars(app).get("unicode_font_file")
    return variable.get().strip() if variable is not None else ""


def conflicts(game_id: str) -> dict[str, set[str]]:
    """Each setting's `conflicts_settings` (both ways round): settings that are never on together,
    such as the two Unicode text settings. Ticking one unticks the other."""
    settings = patch_settings(game_id)
    found: dict[str, set[str]] = {}
    for setting_id, setting in settings.items():
        for other in setting.get("conflicts_settings", []) or []:
            if other in settings:
                found.setdefault(setting_id, set()).add(other)
                found.setdefault(other, set()).add(setting_id)
    return found


def preferred_order(game_id: str, ids) -> list[str]:
    """`ids` in the order to tick them so that, of two that exclude each other, the default one
    (the one a fresh install has on) is ticked last and so stays on."""
    settings = patch_settings(game_id)
    return sorted(ids, key=lambda sid: (bool(settings.get(sid, {}).get("default", False)), sid == "blue_dead", sid))


def resolve_conflicts(game_id: str, ids) -> set[str]:
    """`ids` with at most one of each set of settings that exclude each other: the default one
    is kept (Select All Patches ticks "Render Unicode with In-Game Fonts", not "Use Unicode Font", and the
    blue dead colour, not the red)."""
    chosen: set[str] = set()
    clash = conflicts(game_id)
    for sid in reversed(preferred_order(game_id, ids)):
        if not clash.get(sid, set()) & chosen:
            chosen.add(sid)
    return chosen


def preset_selection(preset: str, game_id: str) -> set[str]:
    """The exact settings a preset button ticks in one game."""
    settings = patch_settings(game_id)
    if preset == "select_all":
        ids = {sid for sid, s in settings.items() if cheat.in_enable_all(s)}
    elif preset == "default_patches":
        ids = {sid for sid, s in settings.items() if s.get("default", False)}
    elif preset == "owners_defaults":
        ids = {sid for sid in settings if sid not in OWNERS_DEFAULTS_OFF}
    elif preset == "deselect_all":
        ids = set()
    else:
        raise ValueError(f"unknown preset: {preset}")
    return with_requirements(game_id, resolve_conflicts(game_id, ids))


def patches_by_name() -> list[tuple[str, list[tuple[str, str]]]]:
    """One entry per patch name: (name, [(game_id, setting_id), ...]), in the
    order the patches first appear (Fish Tycoon's list, then Plant Tycoon's)."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for game_id in GAMES:
        for setting_id, setting in patch_settings(game_id).items():
            name = str(setting.get("name", setting_id))
            grouped.setdefault(name, []).append((game_id, setting_id))
    return list(grouped.items())


def games_label(entries: list[tuple[str, str]]) -> str:
    games = {game_id for game_id, _sid in entries}
    if len(games) == len(GAMES):
        return "both games"
    return ", ".join(GAMES[game_id].title for game_id in GAMES if game_id in games)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self._load_brand_images()
        self.geometry("1000x880")
        scroll_both.always_resizable(self)
        self.busy = False
        self.game_choice = tk.StringVar(master=self, value="fish")
        self.output_parent = tk.StringVar(master=self)
        # Use Unicode Font's font, one for both games (written into "Unicode Text.ini")
        self.unicode_font = tk.StringVar(master=self, value=DEFAULT_UNICODE_FONT)
        self.unicode_font_file = tk.StringVar(master=self, value="")   # the Unicode Font window's file
        self.upscaling_fits = {gid: tk.StringVar(master=self, value="off") for gid in GAMES}   # Picture size
        self.picture_styles = {gid: tk.StringVar(master=self, value=PICTURE_STYLES[0][0]) for gid in GAMES}
        self.picture_strengths = {gid: tk.IntVar(master=self, value=picture_styles.STRENGTH_DEFAULT) for gid in GAMES}
        self.picture_hd = {gid: tk.IntVar(master=self, value=0) for gid in GAMES}
        self.path_vars = {
            game_id: {
                "vanilla": tk.StringVar(master=self),
                "output": tk.StringVar(master=self),
                "backup": tk.StringVar(master=self),
            }
            for game_id in GAMES
        }
        self.patch_vars = {
            game_id: {
                setting_id: tk.BooleanVar(master=self, value=bool(setting.get("default", False)))
                for setting_id, setting in patch_settings(game_id).items()
            }
            for game_id in GAMES
        }
        self._link_setting_requirements()
        self.status_var = tk.StringVar(master=self,
            value="Choose one game or both games. Close the games before patching."
        )
        self.detect_status_var = tk.StringVar(master=self,
            value=(
                "Choose the folder that holds the game folders, and the patcher "
                "finds the exact Fish Tycoon.exe and Plant Tycoon.exe inside it."
            )
        )
        self.busy_controls: list[tk.Widget] = []
        # The Breeding Guide's options (Show Spoilers), remembered with the rest.
        self.breeding_settings: dict = {"show_spoilers": False}
        # The Difficulty Sliders' numbers, by setting id (1, the normal game, until set).
        self.slider_values: dict[str, int | float] = sliders.clean_values(None)
        self._settings_windows: dict[str, tk.Toplevel] = {}   # the rows' Settings... windows
        self._load_settings()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _link_setting_requirements(self) -> None:
        """A setting that builds on another (DS Store Items on DS Exclusive
        Fish) turns it on with it, and goes off when it goes off."""
        for game_id in GAMES:
            settings = patch_settings(game_id)
            variables = self.patch_vars[game_id]
            for setting_id, setting in settings.items():
                for needed in setting.get("requires_settings", []):
                    if needed not in variables:
                        continue
                    dependent, base = variables[setting_id], variables[needed]
                    dependent.trace_add("write", lambda *_a, d=dependent, b=base: d.get() and not b.get() and b.set(True))
                    base.trace_add("write", lambda *_a, d=dependent, b=base: not b.get() and d.get() and d.set(False))
            # Two settings that exclude each other: ticking one unticks the other.
            for setting_id, others in conflicts(game_id).items():
                for other in others:
                    if setting_id in variables and other in variables:
                        mine, theirs = variables[setting_id], variables[other]
                        mine.trace_add("write", lambda *_a, m=mine, t=theirs: m.get() and t.get() and t.set(False))

    def _load_brand_images(self) -> None:
        self.fish_picture = tk.PhotoImage(master=self, file=str(FISH_PICTURE_PATH))
        self.plant_picture = tk.PhotoImage(master=self, file=str(PLANT_PICTURE_PATH))
        self.fish_heading = tk.PhotoImage(master=self, file=str(TITLE_ICON_PATHS["fish"]))
        self.plant_heading = tk.PhotoImage(master=self, file=str(TITLE_ICON_PATHS["plant"]))
        self.fish_emoji = self.fish_picture.subsample(8, 8)
        self.plant_emoji = self.plant_picture.subsample(8, 8)

        # The owner (2026-12-09): "putting the game icons as the patcher icon" -- "put the fish
        # tycoon icon on one side and the plant tycoon one on the other side". The games' own
        # exe icons (their 256-colour 32 and 16 px pictures): Fish Tycoon's on the left, Plant
        # Tycoon's on the right, in a 64 and a 32 px window icon.
        self.window_icon = tk.PhotoImage(master=self, file=str(WINDOW_ICON_PATHS[0]))
        self.window_icon_small = tk.PhotoImage(master=self, file=str(WINDOW_ICON_PATHS[1]))
        self.iconphoto(True, self.window_icon, self.window_icon_small)

    def _creator_line(
        self, parent: tk.Widget, *, small: bool = False
    ) -> ttk.Frame:
        line = ttk.Frame(parent)
        ttk.Label(line, image=self.plant_emoji).pack(side="left")
        ttk.Label(
            line,
            text=CREATOR_TEXT,
            font=("Segoe UI", 9 if small else 10, "bold" if not small else "normal"),
        ).pack(side="left", padx=3)
        ttk.Label(line, image=self.fish_emoji).pack(side="left")
        return line

    def _build_ui(self) -> None:
        # The page is taller than most screens, so the whole body scrolls, both ways, with both
        # bars always shown (grayed when nothing overflows): scroll_both, the shared LDW helper.
        self.content_area = scroll_both.ScrollFrame(self, padding=18)
        self.content_area.pack(fill="both", expand=True)
        self.content_canvas = self.content_area.canvas
        outer = self.content_area.inner

        heading = ttk.Frame(outer)
        heading.pack(fill="x")
        ttk.Label(heading, image=self.fish_heading).pack(side="left")
        ttk.Label(
            heading, text=APP_NAME, font=("Segoe UI", 18, "bold")
        ).pack(side="left", padx=8)
        ttk.Label(heading, image=self.plant_heading).pack(side="left")
        self._creator_line(outer).pack(anchor="w", pady=(2, 4))
        ttk.Label(
            outer,
            text=(
                "Creates verified modded copies in separate save-isolated folders. "
                "The selected vanilla folders are never replaced."
            ),
        ).pack(anchor="w")
        self._build_detect_box(outer)
        destination = ttk.LabelFrame(
            outer, text="Where to save the modified game folders", padding=8
        )
        destination.pack(fill="x", pady=(8, 4))
        place = ttk.Frame(destination)
        place.pack(fill="x")
        ttk.Entry(place, textvariable=self.output_parent).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(
            place,
            text="Choose Location...",
            command=self._browse_output_parent,
        ).pack(side="left", padx=(8, 0))
        ttk.Label(
            destination,
            text=(
                "Creates only “Fish Tycoon - Modded” and/or "
                "“Plant Tycoon - Modded” here; with new fish, flowers "
                "or store items, “… - Modded Upgrades” instead."
            ),
            wraplength=880,
        ).pack(anchor="w", pady=(5, 0))
        update = tk.Label(
            outer,
            text="Check for updates",
            fg="#0057c2",
            cursor="hand2",
            font=("Segoe UI", 9, "underline"),
        )
        update.pack(anchor="w", pady=(3, 10))
        update.bind("<Button-1>", lambda _event: webbrowser.open(RELEASES_URL))
        self._build_patch_selection(outer)

        notebook = ttk.Notebook(outer)
        notebook.pack(fill="both", expand=True)
        one = ttk.Frame(notebook, padding=14)
        both = ttk.Frame(notebook, padding=14)
        tools = ttk.Frame(notebook, padding=14)
        picture = ttk.Frame(notebook, padding=14)
        notebook.add(one, text="One Game")
        notebook.add(both, text="Both Games")
        notebook.add(picture, text="Upscaling")   # the owner, 2026-12-11: "Upscaling", not "Picture"
        notebook.add(tools, text="Tools")
        self._build_one_tab(one)
        self._build_both_tab(both)
        self._build_picture_tab(picture)
        self._build_tools_tab(tools)

        status = ttk.LabelFrame(outer, text="Status and verification log", padding=10)
        status.pack(fill="both", expand=True, pady=(10, 0))
        ttk.Label(
            status, textvariable=self.status_var, wraplength=920, justify="left"
        ).pack(anchor="w")
        self.log = tk.Text(status, height=10, wrap="word", font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, pady=(8, 0))

        self._creator_line(outer, small=True).pack(anchor="w", pady=(8, 0))
        ttk.Label(outer, text=FLOWER_NAMES_CREDIT, font=("Segoe UI", 9)).pack(anchor="w")

    def _content_resized(self, _event: tk.Event | None = None) -> None:
        self.content_area._fit()

    def _build_detect_box(self, outer: tk.Widget) -> None:
        box = ttk.LabelFrame(outer, text="Find your installed games", padding=8)
        box.pack(fill="x", pady=(8, 0))
        row = ttk.Frame(box)
        row.pack(fill="x")
        self.detect_button = tk.Button(
            row,
            text="Find Both in Parent Folder...",
            command=self._find_both,
            bg="#12508f",
            fg="white",
            activebackground="#0e4074",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=5,
        )
        self.detect_button.pack(side="left")
        self.busy_controls.append(self.detect_button)
        for game_id, spec in GAMES.items():
            button = ttk.Button(
                row,
                text=f"Find {spec.title}...",
                command=lambda value=game_id: self._find_one(value),
            )
            button.pack(side="left", padx=(8, 0))
            self.busy_controls.append(button)
        ttk.Label(
            box,
            textvariable=self.detect_status_var,
            wraplength=920,
            justify="left",
        ).pack(anchor="w", pady=(6, 0))

    def _set_busy(self, busy: bool) -> None:
        """Lock every action while one runs, dropping rebuilt panel widgets."""
        self.busy = busy
        state = "disabled" if busy else "normal"
        live = []
        for widget in self.busy_controls:
            try:
                if not widget.winfo_exists():
                    continue
                widget.configure(state=state)
            except tk.TclError:
                continue
            live.append(widget)
        self.busy_controls = live

    def _apply_detected(self, game_id: str, vanilla: Path) -> None:
        variables = self.path_vars[game_id]
        variables["vanilla"].set(str(vanilla))
        parent = self.output_parent.get().strip()
        variables["output"].set(
            str(
                output_dir_at(game_id, parent)
                if parent
                else default_output_dir(game_id, vanilla)
            )
        )

    # --- Patch selection (both games) -------------------------------------

    def _build_patch_selection(self, outer: tk.Widget) -> None:
        """The VV patcher's row: Select All Patches, Default Patches, Owner's
        Defaults, Deselect All Patches (each with a "?"), and below it Patch
        Selection Settings... on its own row."""
        box = ttk.LabelFrame(outer, text="Patch selection (both games)", padding=8)
        box.pack(fill="x", pady=(0, 10))
        self.patch_selection_box = box
        actions = ttk.Frame(box)
        actions.pack(anchor="w")
        for index, (text, key) in enumerate(PRESET_BUTTONS):
            button = ttk.Button(actions, text=text, command=lambda k=key: self._apply_preset(k))
            button.pack(side="left", padx=(0 if index == 0 else 8, 0))
            self.busy_controls.append(button)
            self._patch_help_button(actions, key).pack(side="left", padx=(2, 0))
        settings_row = ttk.Frame(box)
        settings_row.pack(anchor="w", pady=(6, 0))
        button = ttk.Button(
            settings_row,
            text="Patch Selection Settings...",
            command=self._open_patch_selection_settings,
        )
        button.pack(side="left")
        self.busy_controls.append(button)
        self._patch_help_button(settings_row, "patch_selection_settings").pack(
            side="left", padx=(2, 0)
        )

    def _patch_help_button(self, parent: tk.Widget, key: str) -> ttk.Button:
        PATCH_HELP[key] if key in PATCH_HELP else SETTING_HELP[key]  # a key with no guide fails here
        return ttk.Button(parent, text="?", width=2, command=lambda: self._show_patch_help(key))

    def _show_patch_help(self, key: str) -> tk.Toplevel:
        """The small "How to use" window for one button, as the Tools tab's."""
        windows = self.__dict__.setdefault("patch_help_windows", {})
        window = windows.get(key)
        if window is not None and window.winfo_exists():
            window.deiconify()
            window.lift()
            return window
        title, lines = PATCH_HELP[key] if key in PATCH_HELP else SETTING_HELP[key]
        window = tk.Toplevel(self)
        window.title(f"How to use: {title}")
        window.transient(self)
        frame = scroll_both.scroll_window(window, padding=16)
        ttk.Label(frame, text=title, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        for line in lines:
            ttk.Label(frame, text=line, wraplength=480, justify="left").pack(anchor="w", pady=(0, 6))
        ttk.Button(frame, text="Close", command=window.destroy).pack(anchor="e", pady=(6, 0))
        window.bind("<Escape>", lambda _e: window.destroy())
        windows[key] = window
        return window

    def _set_selection(self, game_id: str, chosen: set[str]) -> None:
        """Replace one game's ticks with exactly ``chosen`` (requirements included)."""
        variables = self.patch_vars[game_id]
        # Unticks first: unticking a setting unticks what needs it, and a
        # later tick of a dependent ticks its base again.
        for setting_id, variable in variables.items():
            if setting_id not in chosen and variable.get():
                variable.set(False)
        for setting_id, variable in variables.items():
            if setting_id in chosen and not variable.get():
                variable.set(True)

    def _apply_preset(self, preset: str) -> None:
        """One of the four preset buttons: replaces the ticks in both games."""
        for game_id in GAMES:
            self._set_selection(game_id, preset_selection(preset, game_id))
        if preset == "owners_defaults":
            # The owner (2026-12-03): Owner's Defaults ticks the sliders at 1x.
            self.set_slider_values(sliders.clean_values(None))
            # The owner (2026-12-09): "turn on the 4x upscaled graphics in owners defaults".
            for variable in vars(self).get("picture_styles", {}).values():
                variable.set(OWNERS_DEFAULTS_PICTURE_STYLE)
        # Picture size Off in every preset (the owner, 2026-12-12: "i want stretch to screen off in owners defaults").
        for variable in vars(self).get("upscaling_fits", {}).values():
            variable.set("off")
        for gid in GAMES:
            self._picture_strength_state(gid)
        for pane in vars(self).get("picture_previews", {}).values():
            pane.changed()
        if preset in ("default_patches", "owners_defaults"):
            # The AI 4K Filter's Strength (kit v5): the default, 50 (the owner, 2026-12-09: "50%").
            for gid, variable in vars(self).get("picture_strengths", {}).items():
                variable.set(OWNERS_DEFAULTS_PICTURE_STRENGTH)
                self._picture_strength_state(gid)
            # HD art: Disabled in Default Patches, 4x in Owner's Defaults (the owner, 2026-12-11).
            for variable in vars(self).get("picture_hd", {}).values():
                variable.set(OWNERS_DEFAULTS_PICTURE_HD if preset == "owners_defaults" else 0)
            share_hd_art(self)
            for pane in vars(self).get("picture_previews", {}).values():
                pane.changed()
        self._save_settings()
        self.status_var.set(f"{PRESET_TITLES[preset]}: set in both games.")

    def _set_named_patches(self, names, tick: bool) -> int:
        """Tick or untick every game's patch with one of these names; return
        how many of those patches now have that state."""
        wanted = set(names)
        entries = [entry for name, group in patches_by_name() if name in wanted for entry in group]
        if tick:
            # Of two chosen patches that exclude each other, the default one is ticked last and stays on.
            order = {game_id: preferred_order(game_id, [sid for g, sid in entries if g == game_id]) for game_id in GAMES}
            entries = [(game_id, sid) for game_id in GAMES for sid in order[game_id]]
        for game_id, setting_id in entries:
            self.patch_vars[game_id][setting_id].set(tick)
        self._save_settings()
        return sum(1 for game_id, setting_id in entries if self.patch_vars[game_id][setting_id].get() == tick)

    def _open_patch_selection_settings(self) -> tk.Toplevel:
        """The owner: "an option to individually toggle patches across games
        on/off". One row per patch name; Tick These / Untick These apply the
        chosen names to every game that has a patch of that name (VV's
        Patch Selection Settings window)."""
        existing = getattr(self, "_patch_selection_dialog", None)
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_set()
            return existing
        dialog = tk.Toplevel(self)
        dialog.title(PATCH_SELECTION_TITLE)
        dialog.transient(self)
        self._patch_selection_dialog = dialog
        # The buttons stay in view under the list, which scrolls both ways.
        buttons = ttk.Frame(dialog, padding=(16, 0, 16, 16))
        buttons.pack(side="bottom", fill="x", pady=(14, 0))
        frame = scroll_both.scroll_window(dialog, padding=16, before=buttons)
        ttk.Label(frame, text=PATCH_SELECTION_HEADING, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(frame, text=PATCH_SELECTION_TEXT, wraplength=560, justify="left").pack(
            anchor="w", pady=(4, 10)
        )
        choices: list[tuple[str, tk.BooleanVar]] = []
        for name, entries in patches_by_name():
            var = tk.BooleanVar(master=dialog, value=False)
            ttk.Checkbutton(frame, text=f"{name}   ({games_label(entries)})", variable=var).pack(
                anchor="w", padx=(6, 0)
            )
            choices.append((name, var))
        self._patch_selection_choices = choices

        def apply(tick: bool) -> None:
            names = [name for name, var in choices if var.get()]
            if not names:
                messagebox.showinfo(
                    PATCH_SELECTION_TITLE, "Tick at least one patch in the list first.", parent=dialog
                )
                return
            count = self._set_named_patches(names, tick)
            self.status_var.set(
                f"{'Ticked' if tick else 'Unticked'} {count} patch"
                f"{'' if count == 1 else 'es'} across the games: {', '.join(names)}."
            )

        self._patch_selection_apply = apply
        ttk.Button(buttons, text="Tick These", command=lambda: apply(True)).pack(side="left")
        ttk.Button(buttons, text="Untick These", command=lambda: apply(False)).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(buttons, text="Close", command=dialog.destroy).pack(side="right")
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        return dialog

    def _build_one_tab(self, tab: ttk.Frame) -> None:
        select = ttk.LabelFrame(tab, text="Game", padding=10)
        select.pack(fill="x")
        for column, (game_id, spec) in enumerate(GAMES.items()):
            ttk.Radiobutton(
                select,
                text=spec.title,
                value=game_id,
                variable=self.game_choice,
                command=self._rebuild_one_game,
            ).grid(row=0, column=column, sticky="w", padx=(0, 20))
        self.one_game_body = ttk.Frame(tab)
        self.one_game_body.pack(fill="both", expand=True, pady=(10, 0))
        self._rebuild_one_game()

        actions = ttk.Frame(tab)
        actions.pack(fill="x", pady=(10, 0))
        ttk.Button(
            actions, text="Validate", command=lambda: self._start(False, True)
        ).pack(side="left")
        ttk.Button(
            actions, text="Dry Run", command=lambda: self._start(False, True)
        ).pack(side="left", padx=8)
        self.one_apply = tk.Button(
            actions,
            text="Create Modded Copy",
            command=lambda: self._start(False, False),
            bg="#07852f",
            fg="white",
            activebackground="#056d27",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=5,
        )
        self.one_apply.pack(side="left")
        self.busy_controls.append(self.one_apply)
        restore = ttk.Button(
            actions,
            text="Restore Output EXE from Backup",
            command=self._start_restore,
        )
        restore.pack(side="left", padx=8)
        self.busy_controls.append(restore)

    def _rebuild_one_game(self) -> None:
        if not hasattr(self, "one_game_body"):
            return
        for child in self.one_game_body.winfo_children():
            child.destroy()
        game_id = self.game_choice.get()
        self._build_game_panel(self.one_game_body, game_id)

    def _build_both_tab(self, tab: ttk.Frame) -> None:
        ttk.Label(
            tab,
            text=(
                "Both exact originals are validated before either fixed folder is written."
            ),
        ).pack(anchor="w", pady=(0, 8))
        for game_id in GAMES:
            panel = ttk.LabelFrame(tab, text=GAMES[game_id].title, padding=10)
            panel.pack(fill="x", pady=5)
            self._build_game_panel(panel, game_id, compact=True)

        finders = ttk.Frame(tab)
        finders.pack(fill="x", pady=(10, 0))
        find_both = ttk.Button(
            finders,
            text="Find Both in Parent Folder...",
            command=self._find_both,
        )
        find_both.pack(side="left")
        self.busy_controls.append(find_both)

        actions = ttk.Frame(tab)
        actions.pack(fill="x", pady=(10, 0))
        ttk.Button(
            actions,
            text="Validate Both",
            command=lambda: self._start(True, True),
        ).pack(side="left", padx=(16, 8))
        ttk.Button(
            actions,
            text="Dry Run Both",
            command=lambda: self._start(True, True),
        ).pack(side="left")
        self.both_apply = tk.Button(
            actions,
            text="Patch Both",
            command=lambda: self._start(True, False),
            bg="#07852f",
            fg="white",
            activebackground="#056d27",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=5,
        )
        self.both_apply.pack(side="left", padx=8)
        self.busy_controls.append(self.both_apply)

    def _build_game_panel(
        self, parent: tk.Widget, game_id: str, *, compact: bool = False
    ) -> None:
        spec = GAMES[game_id]
        variables = self.path_vars[game_id]
        paths = ttk.LabelFrame(parent, text="Files and folders", padding=8)
        paths.pack(fill="x")
        self._path_row(
            paths,
            0,
            "Vanilla game folder",
            variables["vanilla"],
            lambda: self._browse_vanilla(game_id),
        )
        self._path_row(
            paths,
            2,
            f"Modified folder ({spec.modded_folder_name})",
            variables["output"],
            lambda: self._browse_output(game_id),
        )
        if not compact:
            self._path_row(
                paths,
                4,
                "Backup folder (restore)",
                variables["backup"],
                lambda: self._browse_backup(game_id),
            )

        patches = ttk.LabelFrame(parent, text=f"{spec.title} patches", padding=8)
        patches.pack(fill="x", pady=(8, 0))
        body = ttk.Frame(patches)
        body.grid(row=0, column=0, sticky="ew")
        patches.columnconfigure(0, weight=1)
        for setting_id, setting in patch_settings(game_id).items():
            if setting_id in UPSCALING_TAB_ROWS:
                continue                        # ticked on the Upscaling tab (its variable is the same)
            entry = ttk.Frame(body)
            entry.pack(fill="x", anchor="w", pady=(0, 6))
            header = ttk.Frame(entry)
            header.pack(anchor="w")
            ttk.Checkbutton(
                header,
                text=str(setting.get("name", setting_id)),
                variable=self.patch_vars[game_id][setting_id],
                command=self._save_settings,
            ).pack(side="left")
            if has_patch_settings(game_id, setting_id):
                if setting_id in sliders.BY_ID:
                    self._patch_help_button(header, "slider:" + setting_id).pack(side="left", padx=(6, 0))
                ttk.Button(header, text=PATCH_SETTINGS_BUTTON,
                           command=lambda sid=setting_id: self.open_patch_settings(sid)).pack(side="left", padx=(6, 0))
            # The owner's label for the settings that change how much the game
            # holds (src/experimental.py): beside the name, in every tab.
            experimental_setting = experimental.is_experimental(setting)
            if experimental_setting:
                ttk.Label(
                    header,
                    text=experimental.LABEL,
                    foreground="#b00020",
                    font=("Segoe UI", 9, "bold"),
                ).pack(side="left", padx=(8, 0))
            # The cheat label (src/cheat.py), styled as the experimental one.
            if cheat.is_cheat(setting):
                ttk.Label(
                    header,
                    text=cheat.LABEL,
                    foreground="#b00020",
                    font=("Segoe UI", 9, "bold"),
                ).pack(side="left", padx=(8, 0))
            # What the setting adds or does, in plain words: shown everywhere,
            # including the compact Both Games panels.
            summary = str(setting.get("summary", "")).strip()
            if experimental_setting:
                summary = experimental.labelled(summary)
            if summary:
                ttk.Label(
                    entry,
                    text=summary,
                    wraplength=780 if compact else 820,
                    justify="left",
                ).pack(anchor="w", padx=(24, 0))
            if setting_id == UNICODE_FONT_SETTING:
                self._unicode_font_row(entry)
            # A warning is shown in both tabs, including the compact Both
            # Games panels, which leave out descriptions.
            warning = str(setting.get("warning", "")).strip()
            if warning:
                ttk.Label(
                    entry,
                    text=f"Warning: {warning}",
                    wraplength=780 if compact else 820,
                    foreground="#9a3b00",
                    justify="left",
                ).pack(anchor="w", padx=(24, 0))
            if compact:
                continue
            description = str(setting.get("description", ""))
            if description.strip() == str(setting.get("summary", "")).strip():
                description = ""        # said once (Everything is Free's one sentence)
            if description or experimental_setting:
                ttk.Label(
                    entry,
                    text=experimental.labelled(description) if experimental_setting else description,
                    wraplength=820,
                    foreground="#444444",
                    justify="left",
                ).pack(anchor="w", padx=(24, 0))
            self._technical_details(entry, game_id, setting_id)

    def _technical_details(
        self, parent: tk.Widget, game_id: str, setting_id: str
    ) -> None:
        """A collapsed list of every byte this setting changes, and why.

        Kept behind a disclosure so the window stays readable for players while
        the detail is one click away for anyone who wants it.
        """
        byte_details = setting_patch_details(game_id, setting_id)
        details = byte_details + setting_companion_details(game_id, setting_id)
        asset_files = setting_asset_files(game_id, setting_id)
        companion_files = setting_companion_files(game_id, setting_id)
        if not details and not asset_files and not companion_files:
            return
        holder = ttk.Frame(parent)
        holder.pack(fill="x", anchor="w", padx=(24, 0), pady=(2, 0))
        content = ttk.Frame(holder)
        if asset_files:
            label = f"Technical details — {len(asset_files)} file" + ("s" if len(asset_files) != 1 else "")
            ttk.Label(
                content,
                text=(
                    "Merged into the modded game folder only where the game does not "
                    "already have the file. Nothing in the executable changes."
                ),
                wraplength=760,
                justify="left",
                foreground="#333333",
            ).pack(anchor="w", pady=(4, 0))
            for path in asset_files:
                ttk.Label(
                    content,
                    text=path,
                    font=("Consolas", 9),
                    foreground="#12508f",
                ).pack(anchor="w", padx=(14, 0))
        elif companion_files:
            label = (
                f"Technical details — {len(details)} executable change" + ("s" if len(details) != 1 else "")
                + f", {len(companion_files)} file" + ("s" if len(companion_files) != 1 else "")
            )
            ttk.Label(
                content,
                text=(
                    "Copied into the modded game folder: the companion DLL into the patcher's "
                    "folder beside the executable, and the new sprites into Images."
                ),
                wraplength=760,
                justify="left",
                foreground="#333333",
            ).pack(anchor="w", pady=(4, 0))
            for path in companion_files:
                ttk.Label(
                    content,
                    text=path,
                    font=("Consolas", 9),
                    foreground="#12508f",
                ).pack(anchor="w", padx=(14, 0))
        else:
            label = f"Technical details — {len(details)} change" + ("s" if len(details) != 1 else "")
        link = tk.Label(
            holder,
            text=f"▸ {label}",
            fg="#0057c2",
            cursor="hand2",
            font=("Segoe UI", 9, "underline"),
        )
        link.pack(anchor="w")

        for detail in details:
            ttk.Label(
                content,
                text=f"{detail.where}  ·  {detail.length} bytes",
                font=("Consolas", 9, "bold"),
                foreground="#12508f",
            ).pack(anchor="w", pady=(4, 0))
            if detail.note:
                ttk.Label(
                    content,
                    text=detail.note,
                    wraplength=760,
                    justify="left",
                    foreground="#333333",
                ).pack(anchor="w", padx=(14, 0))
        checksum = setting_checksum_note(game_id) if byte_details else ""
        if checksum:
            ttk.Label(
                content,
                text=checksum,
                wraplength=760,
                justify="left",
                foreground="#666666",
            ).pack(anchor="w", pady=(6, 0))

        shown = tk.BooleanVar(master=self, value=False)

        def toggle(_event: tk.Event | None = None) -> None:
            if shown.get():
                content.pack_forget()
                link.configure(text=f"▸ {label}")
            else:
                content.pack(fill="x", anchor="w", pady=(2, 4))
                link.configure(text=f"▾ {label}")
            shown.set(not shown.get())
            self.after_idle(self._content_resized, None)

        link.bind("<Button-1>", toggle)

    # --- Tools: save backups and player slot names --------------------------

    def _build_picture_tab(self, tab: ttk.Frame) -> None:
        """The Picture tab: each game's style (AI 4K Filter, Pixel-Sharp, Upscaled Art), the AI 4K Filter's
        Strength, its Picture size (Off or Stretch to Screen; Fish Tycoon's needs Maximizable window) and HD art; and a
        live preview of the game's picture with those settings (the picture kit's filter_preview.py)."""
        ttk.Label(tab, text=PICTURE_TAB_INTRO, wraplength=860, justify="left").pack(anchor="w", pady=(0, 8))
        self.picture_previews = {}
        self.picture_strength_scales = {}
        self.upscaling_filter_widgets = {}
        self.upscaling_stretch_radios = {}
        self.upscaling_stretch_notes = {}
        for gid, spec in GAMES.items():
            box = ttk.LabelFrame(tab, text=spec.title, padding=8)
            box.pack(fill="x", pady=(0, 8))
            # Picture size: one line, Off or Stretch to Screen.
            fit = ttk.Frame(box)
            fit.pack(fill="x", anchor="w")
            ttk.Label(fit, text=UPSCALING_FIT_LABEL).pack(side="left", padx=(0, 6))
            for value, label in UPSCALING_FITS:
                radio = ttk.Radiobutton(fit, text=label, value=value, variable=self.upscaling_fits[gid],
                                        command=lambda g=gid: self._picture_changed(g))
                radio.pack(side="left", padx=(0, 10))
                if value == "stretch":
                    self.upscaling_stretch_radios[gid] = radio
            self._patch_help_button(fit, "sharp_picture_fit").pack(side="left")
            needed = UPSCALING_STRETCH_NEEDS.get(gid)
            if needed is not None:
                # greyed out with a short note while the needed patch is off (never ticked from here)
                note = ttk.Label(box, text=UPSCALING_STRETCH_NEEDS_NOTE, foreground="#555555")
                self.upscaling_stretch_notes[gid] = note
                if needed in self.patch_vars[gid]:
                    self.patch_vars[gid][needed].trace_add("write", lambda *_a, g=gid: self._upscaling_stretch_state(g))
            self._upscaling_stretch_state(gid)
            # The AI 4K Filter: its switch (the row's own tick), then its style and Strength.
            ttk.Checkbutton(box, text=UPSCALING_FILTER_LABEL, variable=self.patch_vars[gid][SHARP_PICTURE_SETTING],
                            command=lambda g=gid: self._picture_changed(g)).pack(anchor="w", pady=(8, 0))
            ttk.Label(box, text=UPSCALING_FILTER_NOTE, wraplength=820, justify="left").pack(anchor="w", padx=(20, 0))
            widgets = []
            for value, label, about in PICTURE_STYLES:
                radio = ttk.Radiobutton(box, text=f"{label}: {about}", value=value, variable=self.picture_styles[gid],
                                        command=lambda g=gid: self._picture_changed(g))
                radio.pack(anchor="w", padx=(20, 0))
                widgets.append(radio)
                if value == picture_styles.AI_4K:
                    row = ttk.Frame(box)
                    row.pack(anchor="w", padx=(44, 0), pady=(0, 2))
                    ttk.Label(row, text=picture_styles.STRENGTH_LABEL).pack(anchor="w")
                    scale = tk.Scale(row, from_=picture_styles.STRENGTH_MIN, to=picture_styles.STRENGTH_MAX,
                                     resolution=picture_styles.STRENGTH_STEP, orient="horizontal", length=320,
                                     variable=self.picture_strengths[gid],
                                     command=lambda _v, g=gid: self._picture_changed(g))
                    scale.pack(anchor="w")
                    self.picture_strength_scales[gid] = scale
            self.upscaling_filter_widgets[gid] = widgets
            ttk.Separator(box).pack(fill="x", pady=4)
            row = ttk.Frame(box)
            row.pack(anchor="w")
            ttk.Label(row, text=PICTURE_HD_LABEL).pack(side="left", padx=(0, 6))
            for value, label in PICTURE_HD_CHOICES:
                ttk.Radiobutton(row, text=label, value=value, variable=self.picture_hd[gid],
                                command=lambda g=gid: self._picture_changed(g)).pack(side="left", padx=(0, 8))
            ttk.Label(box, text=PICTURE_HD_HELP, wraplength=820, justify="left").pack(anchor="w")
            memory = ttk.Label(box, wraplength=820, justify="left")
            memory.pack(anchor="w")

            def show_memory(*_a, g=gid, label=memory) -> None:
                label.configure(text=f"Memory needed: {memory_needed.line(g, chosen_sharp_picture_hd(self, g))}.")

            self.picture_hd[gid].trace_add("write", show_memory)      # Owner's Defaults and the like change it too
            show_memory()
            missing = fp_hd_art.missing_note(gid)
            if missing:
                ttk.Label(box, text=missing, wraplength=820, justify="left", foreground="#a05000").pack(anchor="w")
            ttk.Separator(box).pack(fill="x", pady=4)
            pane = filter_preview.PreviewPane(
                box, lambda folder, g=gid: picture_preview.preview_scene(g, folder),
                lambda g=gid: self._upscaling_preview_settings(g),
                lambda g=gid: self.path_vars[g]["vanilla"].get())
            pane.pack(anchor="w")
            self.picture_previews[gid] = pane
            self.path_vars[gid]["vanilla"].trace_add("write", lambda *_a, p=pane: p.changed())
            self.patch_vars[gid][SHARP_PICTURE_SETTING].trace_add(
                "write", lambda *_a, g=gid: self._picture_strength_state(g))
            self._picture_strength_state(gid)
            pane.changed()

    def _upscaling_preview_settings(self, gid: str) -> tuple[str, int, bool]:
        """What the preview draws: (style, Strength, stretch) as the patch will write them (the plain Pixel-Sharp
        picture with the filter off)."""
        return (upscaling_style(upscaling_filter_on(self, gid), chosen_sharp_picture_style(self, gid)),
                chosen_sharp_picture_strength(self, gid), chosen_upscaling_fit(self, gid) == "stretch")

    def _upscaling_stretch_state(self, gid: str) -> None:
        """Stretch to Screen is greyed out, with its note shown, while the game cannot stretch (Fish Tycoon without
        Maximizable window). The picked choice is kept; the build writes Off meanwhile."""
        allowed = upscaling_stretch_allowed(self, gid)
        radio = vars(self).get("upscaling_stretch_radios", {}).get(gid)
        if radio is not None:
            radio.state(["!disabled"] if allowed else ["disabled"])
        note = vars(self).get("upscaling_stretch_notes", {}).get(gid)
        if note is not None:
            if allowed:
                note.pack_forget()
            elif not note.winfo_manager():
                note.pack(anchor="w", padx=(20, 0), after=radio.master if radio is not None else None)
        pane = vars(self).get("picture_previews", {}).get(gid)
        if pane is not None:
            pane.changed()

    def _picture_strength_state(self, gid: str) -> None:
        """The filter's style and Strength are greyed out while its switch is off; the Strength slider is for the AI
        4K Filter, greyed out with the other styles too. Picture size is never changed by the switch."""
        on = upscaling_filter_on(self, gid)
        for widget in vars(self).get("upscaling_filter_widgets", {}).get(gid, ()):
            widget.state(["!disabled"] if on else ["disabled"])
        scale = vars(self).get("picture_strength_scales", {}).get(gid)
        if scale is not None:
            ai = on and chosen_sharp_picture_style(self, gid) == picture_styles.AI_4K
            scale.configure(state="normal" if ai else "disabled", foreground="#000000" if ai else "#999999")

    def _picture_changed(self, gid: str) -> None:
        before = picture_image.hd_scales.get(gid)
        self._save_settings()
        share_hd_art(self)
        self._picture_strength_state(gid)
        pane = vars(self).get("picture_previews", {}).get(gid)
        if pane is not None:
            if picture_image.hd_scales.get(gid) != before:
                pane._cache = {}          # the scene is drawn from the HD art too: made again
            pane.changed()

    def _build_tools_tab(self, tab: ttk.Frame) -> None:
        """The Tools tab, laid out and working like the Virtual Villagers Fun
        Patcher's (src/tools_tab.py)."""
        self.tools = tools_tab.ToolsTab(self, tab)

    def _path_row(
        self,
        parent: tk.Widget,
        row: int,
        label: str,
        variable: tk.StringVar,
        browse_command,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
        ttk.Entry(parent, textvariable=variable).grid(
            row=row, column=1, sticky="ew", padx=8, pady=3
        )
        ttk.Button(parent, text="Browse...", command=browse_command).grid(
            row=row, column=2, pady=3
        )
        link = tk.Label(
            parent,
            textvariable=variable,
            fg="#0057c2",
            cursor="hand2",
            font=("Segoe UI", 9, "underline"),
            anchor="w",
        )
        link.grid(row=row + 1, column=1, sticky="ew", padx=8, pady=(0, 3))
        link.bind("<Button-1>", lambda _event, var=variable: self._open_folder(var.get()))
        parent.columnconfigure(1, weight=1)

    def _browse_vanilla(self, game_id: str) -> None:
        spec = GAMES[game_id]
        current = self.path_vars[game_id]["vanilla"].get().strip()
        chosen = filedialog.askdirectory(
            title=f"Choose the folder containing {spec.exe_name}",
            initialdir=current or str(Path.home()),
        )
        if not chosen:
            return
        variables = self.path_vars[game_id]
        previous_vanilla = variables["vanilla"].get().strip()
        previous_default = (
            str(default_output_dir(game_id, previous_vanilla))
            if previous_vanilla
            else ""
        )
        variables["vanilla"].set(chosen)
        if not variables["output"].get().strip() or variables["output"].get().strip() == previous_default:
            variables["output"].set(
                str(
                    output_dir_at(game_id, self.output_parent.get().strip())
                    if self.output_parent.get().strip()
                    else default_output_dir(game_id, chosen)
                )
            )
        self._save_settings()

    def _browse_output(self, game_id: str) -> None:
        spec = GAMES[game_id]
        current = self.path_vars[game_id]["output"].get().strip()
        chosen = filedialog.askdirectory(
            title=f"Choose where to create {spec.modded_folder_name}",
            initialdir=current or str(Path.home()),
        )
        if not chosen:
            return
        candidate = Path(chosen)
        if candidate.name.casefold() != spec.modded_folder_name.casefold():
            candidate /= spec.modded_folder_name
        self.path_vars[game_id]["output"].set(str(candidate))
        self.output_parent.set(str(candidate.parent))
        self._save_settings()

    def _browse_output_parent(self) -> None:
        current = self.output_parent.get().strip()
        chosen = filedialog.askdirectory(
            title="Choose where to save the modified Fish and Plant Tycoon folders",
            initialdir=current or str(Path.home()),
        )
        if not chosen:
            return
        self.output_parent.set(chosen)
        for game_id in GAMES:
            self.path_vars[game_id]["output"].set(
                str(output_dir_at(game_id, chosen))
            )
        self._save_settings()

    def _browse_backup(self, game_id: str) -> None:
        current = self.path_vars[game_id]["backup"].get().strip()
        chosen = filedialog.askdirectory(
            title=f"Choose a timestamped {GAMES[game_id].title} backup folder",
            initialdir=current or str(Path.home()),
        )
        if chosen:
            self.path_vars[game_id]["backup"].set(chosen)
            self._save_settings()

    def _find_both(self) -> None:
        chosen = filedialog.askdirectory(
            title="Choose the parent folder containing Fish Tycoon and Plant Tycoon",
            initialdir=str(Path.home()),
        )
        if not chosen:
            return
        problems = []
        found: list[str] = []
        for game_id, spec in GAMES.items():
            matches = find_game_in_parent(game_id, chosen)
            if len(matches) == 1:
                self._apply_detected(game_id, matches[0].parent)
                found.append(spec.title)
            elif not matches:
                problems.append(f"Not found: {spec.exe_name}")
            else:
                problems.append(f"More than one match: {spec.exe_name}")
        self._save_settings()
        if problems:
            messagebox.showwarning(APP_NAME, "\n".join(problems))
        else:
            self.status_var.set("Found both exact executable filenames. Ready to validate.")

    def _find_one(self, game_id: str) -> None:
        spec = GAMES[game_id]
        current = self.path_vars[game_id]["vanilla"].get().strip()
        initial = (
            str(Path(current).parent)
            if current and Path(current).parent.is_dir()
            else str(Path.home())
        )
        chosen = filedialog.askdirectory(
            title=f"Choose the parent folder containing {spec.title}",
            initialdir=initial,
        )
        if not chosen:
            return
        matches = find_game_in_parent(game_id, chosen)
        if not matches:
            messagebox.showwarning(
                APP_NAME,
                f"Could not find {spec.vanilla_exe_name} in that folder "
                "or its immediate subfolders.",
            )
            return
        if len(matches) > 1:
            messagebox.showwarning(
                APP_NAME,
                f"Found more than one {spec.vanilla_exe_name}. "
                "Please choose the exact vanilla game folder instead.",
            )
            return
        self._apply_detected(game_id, matches[0].parent)
        self._save_settings()
        self.detect_status_var.set(f"Filled in: {spec.title}.")
        self.status_var.set(
            f"Found the exact {spec.vanilla_exe_name}. Ready to validate."
        )

    def _selected_settings(self, game_id: str) -> list[str]:
        return sorted(
            setting_id
            for setting_id, variable in self.patch_vars[game_id].items()
            if variable.get()
        )

    def _configs(self, both: bool) -> dict[str, dict]:
        ids = list(GAMES) if both else [self.game_choice.get()]
        configs = {}
        for game_id in ids:
            variables = self.path_vars[game_id]
            vanilla = variables["vanilla"].get().strip().strip('"')
            output = variables["output"].get().strip().strip('"')
            if not vanilla:
                raise CombinedPatchError(
                    f"Choose the {GAMES[game_id].title} vanilla game folder."
                )
            if not output:
                if self.output_parent.get().strip():
                    output = str(
                        output_dir_at(game_id, self.output_parent.get().strip())
                    )
                else:
                    output = str(default_output_dir(game_id, vanilla))
                variables["output"].set(output)
            elif Path(output).name.casefold() != GAMES[
                game_id
            ].modded_folder_name.casefold():
                output = str(output_dir_at(game_id, output))
                variables["output"].set(output)
            enabled = self._selected_settings(game_id)
            filter_on = SHARP_PICTURE_SETTING in enabled
            fit = chosen_upscaling_fit(self, game_id)
            if not filter_on and upscaling_companion_needed(False, fit, chosen_sharp_picture_hd(self, game_id)) \
                    and SHARP_PICTURE_SETTING in self.patch_vars[game_id]:
                # Stretch to Screen or HD art without the filter: the companion ships with the plain Pixel-Sharp style
                # (added to this patch only, never to the saved selection).
                enabled = enabled + [SHARP_PICTURE_SETTING]
            configs[game_id] = {
                "vanilla_dir": vanilla,
                "output_dir": output,
                "enabled": enabled,
                "unicode_font": chosen_unicode_font(self),
                "unicode_font_file": chosen_unicode_font_file(self),
                "sharp_picture_fit": sharp_picture_fit_for(fit),
                "sharp_picture_style": upscaling_style(filter_on, chosen_sharp_picture_style(self, game_id)),
                "sharp_picture_strength": chosen_sharp_picture_strength(self, game_id),
                "sharp_picture_hd": chosen_sharp_picture_hd(self, game_id),
                "sliders": {s.setting_id: self.slider_number(s.setting_id) for s in sliders.game_sliders(game_id)},
            }
        return configs

    def _start(self, both: bool, dry_run: bool) -> None:
        if self.busy:
            return
        try:
            configs = self._configs(both)
        except CombinedPatchError as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        self._save_settings()
        if not dry_run and not messagebox.askokcancel(
            APP_NAME,
            memory_needed.message({gid: chosen_sharp_picture_hd(self, gid) for gid in configs}, memory_needed.this_pc()),
        ):
            return
        label = (
            ("Both-games dry run" if dry_run else "Patch both games")
            if both
            else ("Dry run" if dry_run else "Create modded copy")
        )
        self._set_busy(True)
        self.status_var.set(f"{label} in progress...")
        self.log.insert("end", f"\n=== {label} ===\n")

        self._in_worker(
            lambda: capture_run(configs, dry_run=dry_run),
            lambda done, error: self._finish(label, *(done or ([], "")), error, dry_run),
        )

    def _in_worker(self, work, finished) -> None:
        """Run work() in a thread and finished(its result, "") or finished(None, the error) on Tk's thread.

        The worker only puts its outcome in a queue: every Tk call (after() included) from another thread can
        abort the patcher with a Tcl panic, e.g. when a window closes meanwhile. The main thread polls the queue."""
        outcome: queue.Queue = queue.Queue()

        def worker() -> None:
            try:
                outcome.put((work(), ""))
            except Exception as exc:
                outcome.put((None, str(exc)))

        def poll() -> None:
            try:
                done, error = outcome.get_nowait()
            except queue.Empty:
                self.after(50, poll)
                return
            finished(done, error)

        threading.Thread(target=worker, daemon=True).start()
        self.after(50, poll)

    def _start_restore(self) -> None:
        if self.busy:
            return
        game_id = self.game_choice.get()
        variables = self.path_vars[game_id]
        backup = variables["backup"].get().strip().strip('"')
        output = variables["output"].get().strip().strip('"')
        if not backup or not output:
            messagebox.showerror(
                APP_NAME, "Choose the backup folder and modded output folder first."
            )
            return
        self._save_settings()
        self._set_busy(True)
        self.status_var.set("Restore in progress...")
        self.log.insert("end", "\n=== Restore output EXE from backup ===\n")

        self._in_worker(
            lambda: restore_game(game_id, backup, output),
            lambda text, error: self._finish_restore(text or "", error),
        )

    def _finish_restore(self, text: str, error: str) -> None:
        self._set_busy(False)
        if text:
            self.log.insert("end", text)
            self.log.see("end")
        if error:
            self.status_var.set("Restore failed.")
            messagebox.showerror(APP_NAME, error)
            return
        self.status_var.set("Restore completed successfully.")
        messagebox.showinfo(
            APP_NAME, "The original executable was restored in the modded folder."
        )

    def _finish(
        self,
        label: str,
        results: list[dict],
        text: str,
        error: str,
        dry_run: bool,
    ) -> None:
        self._set_busy(False)
        if text:
            self.log.insert("end", text)
            self.log.see("end")
        if error:
            self.status_var.set(f"{label} failed.")
            messagebox.showerror(APP_NAME, error)
            return
        self.status_var.set(f"{label} completed successfully.")
        if dry_run:
            messagebox.showinfo(
                APP_NAME,
                "Exact executable identity and all selected patch bytes validated.\n"
                "No game files were written.",
            )
        else:
            self._show_success(results)

    def _show_success(self, results: list[dict]) -> None:
        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} complete")
        body = scroll_both.scroll_window(win, padding=14)
        win.geometry("840x420")
        ttk.Label(
            body, text="Modded game folder(s) created successfully!", font=("Segoe UI", 15, "bold")
        ).pack(anchor="w")
        ttk.Label(
            body, text="Click any path below to open it in File Explorer."
        ).pack(anchor="w", pady=(4, 12))
        for result in results:
            title = Path(str(result["target"]["path"])).name
            group = ttk.LabelFrame(body, text=title, padding=8)
            group.pack(fill="x", pady=4)
            self._success_link(group, "Vanilla folder", str(result["vanilla_game_dir"]))
            self._success_link(group, "Modded folder", str(result["output_dir"]))
            if result.get("backup_dir"):
                self._success_link(group, "Backup folder", str(result["backup_dir"]))
            for warning in _fp.hd_art_warnings(result):
                ttk.Label(group, text=warning, wraplength=760, justify="left",
                          foreground="#a05000").pack(anchor="w", pady=(4, 0))
        ttk.Label(body, text="Have fun! -Lorsieab2 :)").pack(anchor="w", pady=(12, 0))
        ttk.Button(body, text="Close", command=win.destroy).pack(anchor="e")

    def _success_link(self, parent: tk.Widget, label: str, path: str) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text=f"{label}:").pack(side="left")
        link = tk.Label(
            row,
            text=path,
            fg="#0057c2",
            cursor="hand2",
            font=("Segoe UI", 9, "underline"),
        )
        link.pack(side="left", padx=8)
        link.bind("<Button-1>", lambda _event, value=path: self._open_folder(value))

    def _open_folder(self, raw: str) -> None:
        if not raw.strip():
            messagebox.showerror(APP_NAME, "Choose a folder first.")
            return
        path = Path(raw.strip().strip('"')).expanduser()
        if not path.is_dir():
            messagebox.showerror(APP_NAME, f"Folder does not exist:\n\n{path}")
            return
        try:
            subprocess.Popen(["explorer", str(path.resolve())])
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not open folder:\n\n{exc}")

    def _load_settings(self) -> None:
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        selected = data.get("selected_game")
        if selected in GAMES:
            self.game_choice.set(selected)
        self.output_parent.set(str(data.get("output_parent", "")))
        if "unicode_font" in vars(self):
            self.unicode_font.set(str(data.get("unicode_font", "")).strip() or DEFAULT_UNICODE_FONT)
        if "unicode_font_file" in vars(self):
            self.unicode_font_file.set(str(data.get("unicode_font_file", "")).strip())
        if "picture_styles" in vars(self):
            saved_styles = data.get("picture_styles") if isinstance(data.get("picture_styles"), dict) else {}
            for gid, variable in self.picture_styles.items():
                variable.set(saved_styles.get(gid) if saved_styles.get(gid) in {s[0] for s in PICTURE_STYLES}
                             else PICTURE_STYLES[0][0])
        if "picture_strengths" in vars(self):
            saved = data.get("picture_strengths") if isinstance(data.get("picture_strengths"), dict) else {}
            for gid, variable in self.picture_strengths.items():
                variable.set(picture_styles.strength_or_default(saved.get(gid)))
                self._picture_strength_state(gid)
        if "picture_hd" in vars(self):
            saved = data.get("picture_hd") if isinstance(data.get("picture_hd"), dict) else {}
            for gid, variable in self.picture_hd.items():
                variable.set(_fp.hd_scale_or_default(saved.get(gid)))
            share_hd_art(self)
        for pane in vars(self).get("picture_previews", {}).values():
            pane.changed()
        if "slider_values" in vars(self):
            self.slider_values = load_slider_settings(data)
        # the save roots chosen for any copy (src/save_folder.py): the save tools search them too
        import save_folder
        roots = data.get("save_roots") if isinstance(data.get("save_roots"), list) else []
        self.save_roots = [str(path) for path in save_folder.remember_roots(roots)]
        breeding = data.get("breeding_guide")
        if isinstance(breeding, dict):
            self.breeding_settings = {"show_spoilers": bool(breeding.get("show_spoilers", False))}
        game_data = data.get("games", {})
        for game_id in GAMES:
            saved = game_data.get(game_id, {}) if isinstance(game_data, dict) else {}
            if isinstance(saved, dict):
                self.path_vars[game_id]["vanilla"].set(str(saved.get("vanilla", "")))
                saved_output = str(saved.get("output", ""))
                if saved_output and Path(saved_output).name.casefold() == (
                    f"{GAMES[game_id].title} - Fixed".casefold()
                ):
                    saved_output = str(
                        Path(saved_output).parent / GAMES[game_id].modded_folder_name
                    )
                self.path_vars[game_id]["output"].set(saved_output)
                self.path_vars[game_id]["backup"].set(str(saved.get("backup", "")))
                enabled = saved.get("enabled")
                if isinstance(enabled, list):
                    # Only settings the file knew about are restored; a setting
                    # added since it was saved keeps its manifest default
                    # instead of reading as unticked.
                    known = saved.get("known")
                    if not isinstance(known, list):
                        known = LEGACY_KNOWN_SETTINGS.get(game_id, [])
                    for setting_id, variable in self.patch_vars[game_id].items():
                        if setting_id in known:
                            variable.set(setting_id in enabled)
        # Picture size, read after the ticks: an older file's one fit follows its filter's tick.
        if "upscaling_fits" in vars(self):
            fits = saved_upscaling_fits(data, {g: upscaling_filter_on(self, g) for g in GAMES})
            for gid, variable in self.upscaling_fits.items():
                variable.set(fits[gid])
        if "upscaling_filter_widgets" in vars(self):           # the Upscaling tab is built
            for gid in GAMES:
                self._picture_strength_state(gid)
        for pane in vars(self).get("picture_previews", {}).values():
            pane.changed()

    def open_patch_settings(self, setting_id: str) -> tk.Toplevel:
        """A patch row's Settings... window (one per row; a second click brings it forward). Every choice is saved
        at once and written into the patch's .ini by the next patch."""
        existing = self._settings_windows.get(setting_id)
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_set()
            return existing
        dialog = tk.Toplevel(self)
        dialog.transient(self)
        self._settings_windows[setting_id] = dialog
        frame = scroll_both.scroll_window(dialog, padding=16)
        name = self._slider_settings(dialog, frame, setting_id)
        dialog.title(f"{name} - {PATCH_SETTINGS_BUTTON.rstrip('.')}")
        ttk.Button(frame, text="Close", command=dialog.destroy).pack(anchor="e", pady=(14, 0))
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        return dialog

    # ------------------------------------------------------------------ the Difficulty Sliders

    def slider_number(self, setting_id: str) -> int | float:
        """A slider's number now, kept within 0.1-10 (1 when unset)."""
        return sliders.saved_value(vars(self).get("slider_values", {}).get(setting_id))

    def set_slider_values(self, values: dict) -> None:
        self.slider_values = sliders.clean_values(values)
        for window in list(vars(self).get("_settings_windows", {}).values()):
            if window.winfo_exists() and hasattr(window, "show_number"):
                window.show_number()

    def _slider_settings(self, dialog: tk.Toplevel, frame: ttk.Frame, setting_id: str) -> str:
        """A Difficulty Slider's Settings: its name, what the numbers mean, and the slider (label, track, number box
        and "?"), as the Virtual Families 1 patcher's."""
        slider = sliders.BY_ID[setting_id]
        ttk.Label(frame, text=slider.name, font=("Segoe UI", 10, "bold"), wraplength=560,
                  justify="left").pack(anchor="w")
        ttk.Label(frame, text=SLIDER_SETTINGS_INTRO, wraplength=560, justify="left").pack(anchor="w", pady=(4, 8))
        line = ttk.Frame(frame)
        line.pack(fill="x", anchor="w")
        ttk.Label(line, text=slider.name + ":").pack(side="left", padx=(0, 4))
        position = tk.IntVar(master=dialog, value=sliders.slider_position(self.slider_number(setting_id)))
        text = tk.StringVar(master=dialog)

        def show_number() -> None:
            value = self.slider_number(setting_id)
            text.set(sliders.multiplier_label(value))
            if sliders.slider_value(position.get()) != value:
                position.set(sliders.slider_position(value))

        def store(value) -> None:
            if value != self.slider_number(setting_id):
                self.slider_values[setting_id] = value
                self._save_settings()
            show_number()

        def moved(_value) -> None:
            store(sliders.slider_value(position.get()))

        def commit(_event=None) -> None:
            value = sliders.typed_value(text.get())
            if value is None:
                show_number()
            else:
                store(value)

        ttk.Label(line, text=sliders.multiplier_label(0.1)).pack(side="left")
        scale = tk.Scale(line, variable=position, orient="horizontal", from_=0, to=sliders.SLIDER_STEPS,
                         resolution=1, length=160, showvalue=False, command=moved)
        scale.pack(side="left")
        ttk.Label(line, text=sliders.multiplier_label(10)).pack(side="left")
        box = ttk.Entry(line, textvariable=text, width=5, justify="right")
        box.pack(side="left", padx=(6, 0))
        box.bind("<Return>", commit)
        box.bind("<KP_Enter>", commit)
        box.bind("<FocusOut>", commit)
        self._patch_help_button(line, "slider:" + setting_id).pack(side="left", padx=(4, 0))
        show_number()
        dialog.show_number, dialog.scale, dialog.box, dialog.commit = show_number, scale, box, commit
        return slider.name

    def _unicode_font_row(self, parent: tk.Widget) -> None:
        """Use Unicode Font's font picker: the installed font families, Segoe UI by default. A letter
        the font lacks comes from the fonts for other scripts (Yu Gothic, Microsoft YaHei, Malgun
        Gothic, Segoe UI Historic, Segoe UI Emoji ...), in the DLL."""
        if "unicode_font" not in vars(self):
            self.unicode_font = tk.StringVar(master=parent, value=DEFAULT_UNICODE_FONT)
        row = ttk.Frame(parent)
        row.pack(anchor="w", padx=(24, 0), pady=(2, 0))
        ttk.Label(row, text="Font:").pack(side="left")
        box = ttk.Combobox(row, textvariable=self.unicode_font, values=unicode_font_families(parent), width=32)
        box.pack(side="left", padx=(6, 0))
        box.bind("<<ComboboxSelected>>", lambda _e: self._save_settings())
        box.bind("<FocusOut>", lambda _e: self._save_settings())
        ttk.Label(row, text="then Segoe UI, Segoe UI Historic, Segoe UI Symbol, Segoe UI Emoji, the CJK fonts ... "
                            "for letters it lacks (Tools tab: Unicode Font... for any font or a font file, "
                            "with previews)").pack(side="left", padx=(8, 0))

    def _save_settings(self) -> str:
        """Save the remembered paths and choices; return why not, or ""."""
        data = {
            "selected_game": self.game_choice.get(),
            "output_parent": self.output_parent.get().strip(),
            "games": {
                game_id: {
                    "vanilla": self.path_vars[game_id]["vanilla"].get().strip(),
                    "output": self.path_vars[game_id]["output"].get().strip(),
                    "backup": self.path_vars[game_id]["backup"].get().strip(),
                    "enabled": self._selected_settings(game_id),
                    "known": list(self.patch_vars[game_id]),
                }
                for game_id in GAMES
            },
            "breeding_guide": {"show_spoilers": bool(getattr(self, "breeding_settings", {}).get("show_spoilers", False))},
            "unicode_font": chosen_unicode_font(self),
            "unicode_font_file": chosen_unicode_font_file(self),
            "upscaling_fits": {gid: picked_upscaling_fit(self, gid) for gid in GAMES},
            "picture_styles": {gid: chosen_sharp_picture_style(self, gid) for gid in GAMES},
            "picture_strengths": {gid: chosen_sharp_picture_strength(self, gid) for gid in GAMES},
            "picture_hd": {gid: chosen_sharp_picture_hd(self, gid) for gid in GAMES},
            "difficulty_sliders": sliders.clean_values(vars(self).get("slider_values")),
            "save_roots": list(getattr(self, "save_roots", [])),
        }
        try:
            SETTINGS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            # A patcher extracted somewhere read-only (Program Files, a locked
            # folder) must still patch and still close; only the remembered
            # paths and choices are lost.
            problem = (
                f"Could not save your settings to {SETTINGS_PATH} ({exc.strerror or exc}). "
                "Patching still works; your choices will not be remembered."
            )
            self.status_var.set(problem)
            # The status line is overwritten as soon as a run starts, so the
            # log keeps a lasting copy, once per session rather than per click.
            if not getattr(self, "settings_save_logged", False):
                self.settings_save_logged = True
                self.log.insert("end", problem + "\n")
                self.log.see("end")
            return problem
        return ""

    def _close(self) -> None:
        if self.busy and not messagebox.askyesno(
            APP_NAME, "An operation is running. Close anyway?"
        ):
            return
        problem = self._save_settings()
        if problem:
            messagebox.showwarning(APP_NAME, problem)
        self.destroy()


def main() -> int:
    App().mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
