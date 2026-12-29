"""HD art (the owner, 2026-12-11): "HD art: Disabled / 2x / 4x" on the Upscaling tab, per game; Disabled by default,
4x in Owner's Defaults. "HDScale=2" or "=4" in "Sharp Picture.ini" (nothing when Disabled), and the art of that scale
(assets/hd_art/<ft|pt>/<k>x) copied into "<companion folder>/HD Art/<k>x", each PNG checked against png_sha256 and a
picture skipped when the copy's picture of that name is not the one it was made from (source_sha256).
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fish_patcher  # noqa: E402

HD = {"sharp_picture"}


def manifest(game: str) -> dict:
    return json.loads((ROOT / "data" / f"{game}_manifest.json").read_text(encoding="utf-8"))


class Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def entry(source: str, source_bytes: bytes, png: bytes) -> dict:
    file = source.replace("/", "__") + ".png"
    return {"file": file, "source": source, "source_sha256": sha(source_bytes), "scale": 2, "logical_w": 1,
            "logical_h": 1, "texture_w": 2, "texture_h": 2, "kind": "whole", "png_sha256": sha(png)}


def make_art(folder: Path, pictures: list[tuple[dict, bytes]]) -> None:
    folder.mkdir(parents=True)
    for e, png in pictures:
        (folder / e["file"]).write_bytes(png)
    (folder / "listing.json").write_text(json.dumps({"format": "vvfp-hd-art-listing", "version": 1, "scale": 2,
                                                     "game": "ft", "pictures": [e for e, _ in pictures]}),
                                         encoding="utf-8")


class TheIni(unittest.TestCase):
    def test_scale_or_default(self) -> None:
        for value, want in ((0, 0), (2, 2), (4, 4), ("4", 4), (" 2 ", 2), (None, 0), (1, 0), (3, 0), (8, 0),
                            ("x", 0), (True, 0), (4.0, 0)):
            with self.subTest(value=value):
                self.assertEqual(fish_patcher.hd_scale_or_default(value), want)

    def test_hdscale_only_when_on(self) -> None:
        for game in ("fish", "plant"):
            m = manifest(game)
            _, off = fish_patcher.sharp_picture_ini(m, HD, "bars", "ai-4k", 50)
            self.assertNotIn(b"HDScale", off)
            for hd in (2, 4):
                _, on = fish_patcher.sharp_picture_ini(m, HD, "bars", "ai-4k", 50, hd)
                self.assertEqual(on, off + f"HDScale={hd}\r\n".encode())
            with tempfile.TemporaryDirectory() as tmp:
                done = fish_patcher.install_sharp_picture_ini(m, HD, Path(tmp), "bars", "ai-4k", 50, 4)
                self.assertTrue((Path(tmp) / done[0]["path"]).read_bytes().endswith(b"\r\nHDScale=4\r\n"))

    def test_the_patchers_pass_it(self) -> None:
        for name in ("fish_patcher.py", "plant_patcher.py"):
            text = (ROOT / "src" / name).read_text("utf-8")
            self.assertEqual(text.count('getattr(args, "sharp_picture_hd", None)'), 2, name)
        import tycoon_fix_patcher as tfp
        args = tfp._namespace("plant", "v", "o", HD, True, sharp_picture_hd=4)
        self.assertEqual(args.sharp_picture_hd, 4)


class TheInstall(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.staging = self.tmp / "copy"
        (self.staging / "Assets").mkdir(parents=True)
        (self.staging / "Images").mkdir()
        self.m = manifest("fish")
        self.folder = Path(fish_patcher.sharp_picture_ini(self.m, HD)[0]).parent.as_posix()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def install(self, hd=2, enabled=HD):
        return fish_patcher.install_hd_art(self.m, enabled, self.staging, hd, "fish", art=self.tmp / "art")

    def test_copies_what_matches(self) -> None:
        in_dat, loose, patcher, modded = b"dat picture", b"loose picture", b"patcher picture", b"a mod's picture"
        with zipfile.ZipFile(self.staging / "Assets" / "ft.dat", "w") as z:
            z.writestr("fish1.png", in_dat)
            z.writestr("Bubble.png", b"the game's bubble")           # an Images file of that name wins
            z.writestr("rock.png", b"vanilla rock")
        (self.staging / "Images" / "bubble.png").write_bytes(loose)
        (self.staging / "Images" / "button.png").write_bytes(patcher)  # the patcher's own picture, put in Images
        (self.staging / "Images" / "rock.png").write_bytes(modded)
        pictures = [(entry("Images/fish1.png", in_dat, b"HD1"), b"HD1"),
                    (entry("Images/Bubble.png", loose, b"HD2"), b"HD2"),
                    (entry("Images/button.png", b"vanilla button", b"HD3"), b"HD3"),
                    (entry("ftfp/Images/button.png", patcher, b"HD4"), b"HD4"),
                    (entry("Images/rock.png", b"vanilla rock", b"HD5"), b"HD5"),
                    (entry("Images/missing.png", b"gone", b"HD6"), b"HD6")]
        make_art(self.tmp / "art" / "ft" / "2x", pictures)
        done = self.install()
        target = self.staging / self.folder / "HD Art" / "2x"
        self.assertEqual(done, [{"setting": "sharp_picture", "path": f"{self.folder}/HD Art/2x", "action": "added",
                                 "pictures": 3, "kept_original": 3, "damaged": []}])
        index = [line.split("\t") for line in (target / "index.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([f[1] for f in index], ["fish1.png", "bubble.png", "button.png"])
        # index.txt's FNV is of the bytes the game loads: the ft.dat member, or the loose file that wins
        import package_hd_art
        self.assertEqual([f[-1] for f in index],
                         [f"{package_hd_art.fnv1a32(b):08X}" for b in (in_dat, loose, patcher)])
        files = {"Images__fish1.png.png", "Images__Bubble.png.png", "ftfp__Images__button.png.png"}
        self.assertEqual({p.name for p in target.iterdir()}, files | {"listing.json", "index.txt"})
        self.assertEqual((target / "ftfp__Images__button.png.png").read_bytes(), b"HD4")

    def test_a_damaged_png_is_left_out(self) -> None:
        (self.staging / "Images" / "a.png").write_bytes(b"a")
        e = entry("Images/a.png", b"a", b"good")
        make_art(self.tmp / "art" / "ft" / "2x", [(e, b"damaged")])
        done = self.install()
        self.assertEqual((done[0]["pictures"], len(done[0]["damaged"])), (0, 1))

    def test_blue_dead_leaves_the_dead_sheets_out(self) -> None:
        for name in ("fish_adult_dead_Grid.png", "fish1.png"):
            (self.staging / "Images" / name).write_bytes(name.encode())
        make_art(self.tmp / "art" / "ft" / "2x", [(entry(f"Images/{n}", n.encode(), n.encode() + b"!"),
                                                  n.encode() + b"!")
                                                 for n in ("fish_adult_dead_Grid.png", "fish1.png")])
        target = self.staging / self.folder / "HD Art" / "2x"
        for dead, names in ((set(), ["fish_adult_dead_grid.png", "fish1.png"]), ({"blue_dead"}, ["fish1.png"]),
                            ({"red_dead"}, ["fish1.png"])):
            with self.subTest(dead=dead):
                self.install(enabled=HD | dead)
                index = (target / "index.txt").read_text(encoding="ascii").splitlines()
                self.assertEqual([line.split("\t")[1] for line in index], names)

    def test_nothing_when_off_and_a_missing_zip_is_reported(self) -> None:
        (self.staging / "Images" / "a.png").write_bytes(b"a")
        make_art(self.tmp / "art" / "ft" / "2x", [(entry("Images/a.png", b"a", b"p"), b"p")])
        self.assertEqual(self.install(hd=0), [])
        self.assertEqual(self.install(enabled=set()), [])            # Sharp Full Screen Picture off
        # 4x chosen without its HD art ZIP unzipped here (Owner's Defaults picks 4x): never silent
        missing = self.install(hd=4)
        self.assertEqual(missing, [{"setting": "sharp_picture", "path": f"{self.folder}/HD Art/4x",
                                    "action": "missing", "pictures": 0, "download": "Fish HD Art 4x"}])
        self.assertFalse((self.staging / self.folder / "HD Art").exists())
        warnings = fish_patcher.hd_art_warnings({"companion_files": missing})
        self.assertEqual(len(warnings), 1)
        self.assertIn('HD art 4x was chosen, but "Fish HD Art 4x" is not in the patcher\'s folder', warnings[0])
        self.assertIn("patch again", warnings[0])
        self.assertEqual(fish_patcher.hd_art_warnings({"companion_files": self.install(hd=2)}), [])
        self.assertEqual(fish_patcher.hd_art_warnings({}), [])

    def test_the_warning_reaches_the_log_and_the_success_window(self) -> None:
        for name, call in (("fish_patcher.py", "hd_art_warnings(report)"),
                           ("plant_patcher.py", "fish_patcher.hd_art_warnings(report)")):
            text = (ROOT / "src" / name).read_text("utf-8")
            self.assertIn(f'    for warning in {call}:\n        print(f"WARNING: {{warning}}")\n'
                          f'    print(f"PATCH PASS:', text.replace("\r\n", "\n"), name)
        gui = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text("utf-8")
        self.assertIn("for warning in _fp.hd_art_warnings(result):", gui)

    def test_an_older_scale_is_removed(self) -> None:
        old = self.staging / self.folder / "HD Art" / "4x"
        old.mkdir(parents=True)
        (old / "stale.png").write_bytes(b"x")
        (self.staging / "Images" / "a.png").write_bytes(b"a")
        make_art(self.tmp / "art" / "ft" / "2x", [(entry("Images/a.png", b"a", b"p"), b"p")])
        self.install()
        self.assertEqual([p.name for p in (self.staging / self.folder / "HD Art").iterdir()], ["2x"])

    @unittest.skipUnless((fish_patcher.HD_ART / "ft" / "2x" / "listing.json").is_file(), "no Fish HD art here")
    def test_the_shipped_fish_listing(self) -> None:
        listing = json.loads((fish_patcher.HD_ART / "ft" / "2x" / "listing.json").read_text(encoding="utf-8"))
        self.assertEqual((listing["format"], listing["version"], listing["scale"]), ("vvfp-hd-art-listing", 1, 2))
        for e in listing["pictures"]:
            self.assertTrue(e["source"].startswith(("Images/", "ftfp/Images/")), e["source"])
            self.assertTrue((fish_patcher.HD_ART / "ft" / "2x" / e["file"]).is_file(), e["file"])


class TheGui(unittest.TestCase):
    def test_the_choice(self) -> None:
        import tycoon_fix_patcher_gui as gui
        app = type("App", (), {})()
        self.assertEqual(gui.chosen_sharp_picture_hd(app, "fish"), 0)
        app.picture_hd = {"fish": Var(4), "plant": Var(3)}
        self.assertEqual(gui.chosen_sharp_picture_hd(app, "fish"), 4)
        self.assertEqual(gui.chosen_sharp_picture_hd(app, "plant"), 0)
        self.assertEqual(gui.PICTURE_HD_CHOICES, ((0, "Disabled"), (2, "2x"), (4, "4x")))
        self.assertEqual(gui.OWNERS_DEFAULTS_PICTURE_HD, 4)
        text = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(encoding="utf-8")
        self.assertIn('"sharp_picture_hd": chosen_sharp_picture_hd(self, game_id),', text)
        self.assertIn('"picture_hd": {gid: chosen_sharp_picture_hd(self, gid) for gid in GAMES},', text)
        self.assertIn("text=PICTURE_HD_LABEL", text)
        self.assertIn("text=PICTURE_HD_HELP", text)

    def test_the_preview_is_made_again_only_when_the_art_changes(self) -> None:
        import tycoon_fix_patcher_gui as gui
        from unittest import mock

        class Pane:
            def changed(self) -> None:
                pass
        for after, kept in ((4, False), (2, True)):
            app, pane = type("App", (), {})(), Pane()
            pane._cache = {"X:/game": "the scene"}
            app.picture_previews = {"fish": pane}
            app._save_settings = lambda: None
            app._picture_strength_state = lambda game: None
            with mock.patch.dict(gui.picture_image.hd_scales, {"fish": 2}), \
                    mock.patch.object(gui, "share_hd_art", lambda a: gui.picture_image.hd_scales.update(fish=after)):
                gui.App._picture_changed(app, "fish")
            self.assertEqual(bool(pane._cache), kept, after)

    def test_the_presets(self) -> None:
        import tycoon_fix_patcher_gui as gui
        app = type("App", (), {})()
        games = list(gui.GAMES)
        app.picture_styles = {g: Var("pixel-sharp") for g in games}
        app.picture_strengths = {g: Var(100) for g in games}
        app.picture_hd = {g: Var(2) for g in games}
        app._set_selection = lambda game, ids: None
        app.set_slider_values = lambda values: None
        app._save_settings = lambda: None
        app._picture_strength_state = lambda game: None
        app.status_var = Var("")
        gui.App._apply_preset(app, "owners_defaults")
        self.assertEqual({g: v.get() for g, v in app.picture_hd.items()}, {g: 4 for g in games})
        gui.App._apply_preset(app, "default_patches")
        self.assertEqual({g: v.get() for g, v in app.picture_hd.items()}, {g: 0 for g in games})


class TheWindows(unittest.TestCase):
    """The patcher's own windows (picture_image.Sheets with a game): the HD art at the picture's normal size."""

    def setUp(self) -> None:
        import picture_image as pi
        self.pi = pi
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.saved = (pi.HD_ART_ROOT, pi.HD_CACHE_ROOT, dict(pi.hd_scales))
        pi.HD_ART_ROOT, pi.HD_CACHE_ROOT = self.root, self.root / "cache"
        self.forget()
        # a 2 x 1 grid of 2 x 2 cells: red and blue; its 2x art (gutter 1) green and white, half clear
        self.small = pi.Image(4, 2)
        for x in range(4):
            for y in range(2):
                self.small.data[(y * 4 + x) * 4:(y * 4 + x) * 4 + 4] = bytes((255, 0, 0, 255) if x < 2 else
                                                                             (0, 0, 255, 255))
        self.small_png = self.small.to_png()
        tex = pi.Image(2 * (4 + 2), 4 + 2)
        for c, colour in ((0, (0, 255, 0, 255)), (1, (255, 255, 255, 255))):
            for y in range(4):
                for x in range(4):
                    px = colour if x < 2 else (0, 0, 0, 0)
                    at = ((1 + y) * tex.width + c * 6 + 1 + x) * 4
                    tex.data[at:at + 4] = bytes(px)
        png = tex.to_png()
        e = dict(entry("Images/sheet.png", self.small_png, png), kind="grid", logical_w=4, logical_h=2, cell_w=2,
                 cell_h=2, cols=2, rows=1, gutter=1)
        make_art(self.root / "ft" / "2x", [(e, png)])

    def tearDown(self) -> None:
        self.pi._hd_jobs.join()
        self.pi.HD_ART_ROOT, self.pi.HD_CACHE_ROOT, scales = self.saved
        self.pi.hd_scales.update(scales)
        self.forget()
        self._tmp.cleanup()

    def forget(self) -> None:
        """A new session: nothing in memory (the cache folder stays)."""
        self.pi._hd_art.clear()
        self.pi._hd_images.clear()
        self.pi._hd_queued.clear()

    def sheet(self, data: bytes):
        source = type("Source", (), {"read": lambda _s, name: data if name == "Sheet.png" else None})()
        return self.pi.Sheets(source, "fish").image("Sheet.png")

    def assert_hd(self, got) -> None:
        self.assertEqual((got.width, got.height), (4, 2))
        self.assertEqual(got.pixel(0, 0), (0, 255, 0, 255))    # cell 0: green ...
        self.assertEqual(got.pixel(1, 1), (0, 0, 0, 0))        # ... its right half clear
        self.assertEqual(got.pixel(2, 0), (255, 255, 255, 255))

    def test_hd_at_the_normal_size_made_once(self) -> None:
        self.pi.hd_scales["fish"] = 4                          # the 2x art is drawn whichever scale is on
        sheets = self.pi.Sheets(type("S", (), {"read": lambda _s, n: self.small_png})(), "fish")
        self.assertEqual(sheets.image("Sheet.png"), self.small)   # the window's thread: the original for now ...
        self.assertEqual(sheets.pending, {"sheet.png"})
        self.pi._hd_jobs.join()                                    # ... made by the HD worker
        self.assert_hd(sheets.image("Sheet.png"))                  # the same Sheets shows it once it is ready
        self.assertEqual(sheets.pending, set())
        cache = self.root / "cache"
        index = json.loads((cache / "index.json").read_text(encoding="utf-8"))
        (name, digest), = index.items()
        listing = json.loads((self.root / "ft" / "2x" / "listing.json").read_text(encoding="utf-8"))
        self.assertEqual(name, f"{listing['pictures'][0]['png_sha256']}_4x2.png")       # png_sha256 and size
        self.assertEqual(sha((cache / name).read_bytes()), digest)
        self.forget()                                              # a new session: read from the cache folder
        (self.root / "ft" / "2x" / "Images__sheet.png.png").unlink()    # (so it cannot be made again)
        self.assert_hd(self.sheet(self.small_png))
        self.assertEqual(self.pi.hd_png("fish", self.small_png), (cache / name).read_bytes())
        self.forget()                                              # a cache file that is not its SHA-256: unused
        (cache / name).write_bytes(self.small_png)
        self.assertEqual(self.sheet(self.small_png), self.small)

    def test_off_the_window_thread_it_is_made_at_once(self) -> None:
        import threading
        self.pi.hd_scales["fish"] = 2
        got = []
        worker = threading.Thread(target=lambda: got.append(self.sheet(self.small_png)))
        worker.start()
        worker.join()
        self.assert_hd(got[0])

    def test_the_original_otherwise(self) -> None:
        self.pi.hd_scales["fish"] = 0
        self.assertEqual(self.sheet(self.small_png), self.small)              # HD art off
        self.pi.hd_scales["fish"] = 2
        modded = self.pi.Image(4, 2, bytes(range(32)))
        self.assertEqual(self.sheet(modded.to_png()), modded)                # a mod changed the picture
        self.assertEqual(self.pi.Sheets(type("S", (), {"read": lambda _s, n: self.small_png})()).image("x.png"),
                         self.small)                                         # no game given
        (self.root / "ft" / "2x" / "Images__sheet.png.png").write_bytes(b"damaged")
        self.assertEqual(self.sheet(self.small_png), self.small)              # damaged HD art ...
        self.pi._hd_jobs.join()
        self.assertEqual(self.sheet(self.small_png), self.small)              # ... stays the original
        self.assertFalse((self.root / "cache" / "index.json").exists())

    def test_the_renderers_and_the_gui_use_it(self) -> None:
        src = ROOT / "src"
        self.assertIn("self.sheets = pi.Sheets(source, GAME)", (src / "pictures_fish.py").read_text("utf-8"))
        self.assertIn("self.sheets = Sheets(source, GAME)", (src / "pictures_plant.py").read_text("utf-8"))
        self.assertIn('picture_image.hd_png(game, data)', (src / "breeding_pictures.py").read_text("utf-8"))
        import tycoon_fix_patcher_gui as gui
        app = type("App", (), {})()
        app.picture_hd = {"fish": Var(4), "plant": Var(0)}
        gui.share_hd_art(app)
        self.assertEqual(self.pi.hd_scales, {"fish": 4, "plant": 0})


if __name__ == "__main__":
    unittest.main()
