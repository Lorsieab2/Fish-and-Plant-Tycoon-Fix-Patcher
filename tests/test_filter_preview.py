"""The Picture tab's live preview (picture kit v6, src/picture_kit/filter_preview.py; the owner, 2026-12-09: "include
a mockup pic so the user can see in realtime how the different filter settings affect that pic (and the game)").

* Hand-checked cases: a flat picture stays flat in every style; Pixel-Sharp at a whole-number scale is exact
  blocks; the edge-directed 2x keeps the original pixels; Strength 0 is Pixel-Sharp, 50 the two mixed.
* numpy and plain Python give the same picture (numpy is optional for the players).
* The GPU (MSVC, fxc and a Direct3D 9Ex device; skipped without them): the preview's pixels are the ones the filter
  code the DLLs compile draws, at Strength 100, 50 and 0 and with Pixel-Sharp, 4x and 2x.
* The games' scenes (src/picture_preview.py, with the vanilla games): a fish in Tank 1, a plant in the greenhouse,
  at 800x600, the subject inside the picture; no folder -> the test picture and its note.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from picture_kit import filter_preview as fp  # noqa: E402

import test_sharp_picture as T  # noqa: E402
from ldw_paths import VANILLA_GAMES  # noqa: E402


def frame_of(w: int, h: int, pixels) -> fp.Frame:
    data = bytearray()
    for r, g, b in pixels:
        data += bytes((r, g, b, 255))
    return fp.Frame(w, h, data)


def worst(a: bytes, b: bytes) -> int:
    return max(abs(x - y) for x, y in zip(a, b)) if a else 0


def window(test: unittest.TestCase):
    """A Tk window, or the test skipped where there is no screen."""
    import tkinter as tk
    try:
        return tk.Tk()
    except tk.TclError as exc:
        test.skipTest(f"no Tk: {exc}")


class HandChecked(unittest.TestCase):
    def test_a_flat_picture_stays_flat(self) -> None:
        f = frame_of(40, 30, [(120, 60, 200)] * 1200)
        for style, strength in (("ai-4k", 100), ("ai-4k", 50), ("ai-4k", 0), ("pixel-sharp", 50)):
            for window in ((100, 75), (200, 150)):           # 2x and 4x (5x the frame)
                w, h, rgb = fp.render(f, style, strength, window, False, (10, 10, 40, 30))
                self.assertEqual(rgb, bytes((120, 60, 200)) * (w * h), (style, strength, window))

    def test_pixel_sharp_at_a_whole_number_scale_is_blocks(self) -> None:
        colours = [(10, 20, 30), (200, 0, 0), (0, 200, 0), (0, 0, 200),
                   (255, 255, 255), (0, 0, 0), (90, 90, 90), (250, 150, 50)]
        f = frame_of(4, 2, colours)
        self.assertEqual(fp.fit_rect(12, 6, 4, 2, False), (0, 0, 12, 6))
        w, h, rgb = fp.render(f, "pixel-sharp", 50, (12, 6), False, (0, 0, 12, 6))
        want = b"".join(bytes(colours[(y // 3) * 4 + x // 3]) for y in range(6) for x in range(12))
        self.assertEqual((w, h, rgb), (12, 6, want))

    def test_the_edge_directed_2x_keeps_the_originals(self) -> None:
        pixels = [[[((x * 37 + y * 91) % 255) / 255.0, (x * 13 % 255) / 255.0, (y * 29 % 255) / 255.0]
                   for x in range(9)] for y in range(7)]
        out = fp._ed2x_py(pixels)
        for y in range(7):
            for x in range(9):
                self.assertEqual(out[2 * y][2 * x], pixels[y][x])
        # a picture split by a vertical edge: the new pixels never leave the range of their neighbours
        edge = [[[0.0] * 3 if x < 4 else [1.0] * 3 for x in range(8)] for _y in range(6)]
        for row in fp._ed2x_py(edge):
            for px in row:
                self.assertTrue(all(0.0 <= v <= 1.0 for v in px))

    def test_the_strength_mix(self) -> None:
        f, focus = fp.test_pattern(160, 120)
        box = (40, 30, 100, 80)
        _, _, ps = fp.render(f, "pixel-sharp", 50, (400, 300), False, box)
        _, _, ai0 = fp.render(f, "ai-4k", 0, (400, 300), False, box)
        _, _, ai50 = fp.render(f, "ai-4k", 50, (400, 300), False, box)
        _, _, ai100 = fp.render(f, "ai-4k", 100, (400, 300), False, box)
        self.assertEqual(ai0, ps)
        self.assertGreater(worst(ai100, ps), 20)
        self.assertLessEqual(worst(ai50, bytes((a + b + 1) // 2 for a, b in zip(ai100, ps))), 1)

    def test_numpy_and_plain_python_agree(self) -> None:
        if fp.np is None:
            self.skipTest("numpy is not installed")
        f, _focus = fp.test_pattern(160, 120)
        for window, stretch in (((400, 300), False), ((300, 260), True), ((900, 700), False)):
            for style, strength in (("ai-4k", 100), ("ai-4k", 35), ("pixel-sharp", 50)):
                box = (20, 15, 70, 50)
                a = fp.render(f, style, strength, window, stretch, box, use_numpy=True)
                b = fp.render(f, style, strength, window, stretch, box, use_numpy=False)
                self.assertEqual(a[:2], b[:2])
                self.assertLessEqual(worst(a[2], b[2]), 1, (window, stretch, style, strength))

    def test_the_preview_picture(self) -> None:
        f, focus = fp.test_pattern()
        for zoom in (1, 2):
            w, h, rgb = fp.preview(f, focus, "ai-4k", 50, screen=(2560, 1440), zoom=zoom, view=(160, 120))
            self.assertEqual((w, h, len(rgb)), (160, 120, 160 * 120 * 3))
        self.assertEqual(fp.best_zoom(f, (0, 0, 30, 20), (2560, 1440), view=(480, 360)), 2)
        self.assertEqual(fp.best_zoom(f, (0, 0, 150, 130), (2560, 1440), view=(480, 360)), 1)
        self.assertTrue(fp.ppm(2, 1, b"\0" * 6).startswith(b"P6\n2 1\n255\n"))

    def _pane(self, root, scene, folder):
        return fp.PreviewPane(root, scene, lambda: ("ai-4k", 50, False), lambda: folder, screen=(1600, 1200))

    def _wait(self, root, pane, seconds: float = 120) -> None:
        import time
        end = time.time() + seconds
        while (pane._worker is not None or pane._job is not None) and time.time() < end:
            root.update()
            time.sleep(0.02)

    def test_an_unreadable_game_shows_the_test_picture(self) -> None:
        import tkinter as tk
        root = window(self)
        root.withdraw()
        try:
            def broken(folder):
                raise OSError("no such folder")
            for folder in ("X:/nothing", ""):                               # unreadable, and no folder chosen
                pane = self._pane(root, broken, folder)
                pane.draw()
                self._wait(root, pane)
                self.assertTrue(pane._cache["fallback"])
                frame, _focus = pane._cache["frame"]
                self.assertEqual((frame.width, frame.height), (800, 600))
                self.assertIn(fp.FALLBACK_NOTE, pane.note.cget("text"))
        finally:
            root.destroy()
        self.assertIn("test picture", fp.FALLBACK_NOTE)
        self.assertEqual(fp.LABEL, "Preview: what the game will look like with these settings")

    def test_every_string_can_be_translated(self) -> None:
        """The patcher's text(key, default) reaches every string the pane shows (VV request, kit 7.1)."""
        import tkinter as tk
        asked = []

        def text(key, default):
            asked.append(key)
            return "{error} !!" if key == "error" else f"<{key}>"
        root = window(self)
        root.withdraw()
        try:
            def broken(folder):
                raise OSError("x")
            pane = fp.PreviewPane(root, broken, lambda: ("upscaled-art", 50, False), lambda: "X:/no", text=text,
                                  screen=(1600, 1200))
            labels = [w.cget("text") for w in pane.frame.winfo_children() if w.winfo_class() == "TLabel"]
            self.assertIn("<label>", labels)
            row = [w for w in pane.frame.winfo_children() if w.winfo_class() == "TFrame"][0]
            self.assertEqual([b.cget("text") for b in row.winfo_children()], ["<zoom_label>", "<zoom_1x>", "<zoom_2x>"])
            pane.draw()
            self._wait(root, pane)
            self.assertIn("<note_fallback>", pane.note.cget("text"))
            self.assertIn("<note_upscaled>", pane.note.cget("text"))
            pane.show(pane._wanted + 1, None, False, "boom")
            self.assertEqual(pane.note.cget("text"), "boom !!")
            plain = fp.PreviewPane(root, broken, lambda: ("ai-4k", 50, False), lambda: "", screen=(1600, 1200))
            plain.show(1, None, False, "boom")
            self.assertEqual(plain.note.cget("text"), "The preview could not be drawn: boom")
        finally:
            root.destroy()
        self.assertEqual(set(fp.TEXTS), {"label", "zoom_label", "zoom_1x", "zoom_2x", "note_fallback", "note_upscaled",
                                         "note_slow", "error"})

    def test_the_worker_never_holds_the_pane(self) -> None:
        """Closing the window during a draw must not leave the worker thread holding the pane's Tk objects (Tcl
        aborts the process when one is freed off the main thread; seen in VF2's CI without numpy)."""
        import gc
        import threading
        import tkinter as tk
        import weakref
        started, release = threading.Event(), threading.Event()

        def slow(folder):
            started.set()
            release.wait(30)
            return None
        root = window(self)
        root.withdraw()
        pane = self._pane(root, slow, "X:/slow")
        pane.draw()
        self.assertTrue(started.wait(30))
        worker, gone = pane._worker, weakref.ref(pane)
        self.assertNotIn(pane, gc.get_referents(worker._target))           # the closure holds no pane ...
        root.destroy()                                                      # ... closed mid-draw
        self.assertTrue(pane._closed)
        del pane
        gc.collect()
        self.assertIsNone(gone())                                           # freed here, on the main thread
        release.set()
        worker.join(30)
        self.assertFalse(worker.is_alive())


@unittest.skipUnless(T.TOOLS, "needs MSVC and the Windows SDK's fxc")
class TheGpu(unittest.TestCase):
    def test_the_preview_is_the_gpus_picture(self) -> None:
        bgra = __import__("test_picture_strength").synthetic_frame()
        rgba = bytearray(bgra)
        rgba[0::4], rgba[2::4] = bgra[2::4], bgra[0::4]
        frame = fp.Frame(800, 600, rgba)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            exe = T.build_harness(work)
            for cw, ch in ((2560, 1440), (1920, 1080)):
                fx, fy, fwid, fhei = fp.fit_rect(cw, ch, 800, 600, False, True)
                box = (fwid // 3, fhei // 3, fwid // 3 + 160, fhei // 3 + 120)
                for strength, style, name in ((100, 0, "ai-4k"), (50, 0, "ai-4k"), (0, 0, "ai-4k"),
                                              (100, 1, "pixel-sharp")):
                    with self.subTest(size=(cw, ch), strength=strength, style=name):
                        r = T.run_image(exe, bgra, cw, ch, 0, 1, work / f"p{cw}{strength}{style}", strength, style)
                        self.assertEqual(r["rect"], (fx, fy, fwid, fhei))
                        gpu = bytearray()
                        for y in range(box[1], box[3]):
                            at = 4 * ((fy + y) * cw + fx + box[0])
                            row = r["gpu"][at:at + 4 * (box[2] - box[0])]
                            for k in range(0, len(row), 4):
                                gpu += bytes((row[k + 2], row[k + 1], row[k]))
                        _w, _h, cpu = fp.render(frame, name, strength, (cw, ch), False, box)
                        diffs = [abs(a - b) for a, b in zip(cpu, gpu)]
                        # the bar the filter's CPU reference meets (tests/test_sharp_picture.py)
                        self.assertLessEqual(max(diffs), 8)
                        self.assertLess(sum(d > 2 for d in diffs) * 1000, len(diffs))


GAMES_THERE = {"fish": (VANILLA_GAMES / "Fish Tycoon" / "Assets" / "ft.dat").is_file(),
               "plant": (VANILLA_GAMES / "Plant Tycoon" / "Images").is_dir()}


class TheWorkerGc(unittest.TestCase):
    def test_no_collection_on_a_worker_thread(self) -> None:
        # A closed window's Tk objects freed by a collection on a preview worker abort Tcl (found by the VF chat):
        # the cycle collector is off while any worker runs, back on when the last one ends.
        import gc
        self.assertTrue(gc.isenabled())
        fp._workers_gc(+1)
        fp._workers_gc(+1)
        self.assertFalse(gc.isenabled())
        fp._workers_gc(-1)
        fp._gc_resume()                 # (a worker still runs: stays off)
        self.assertFalse(gc.isenabled())
        fp._workers_gc(-1)
        self.assertTrue(gc.isenabled())    # back on with the last worker
        fp._gc_resume()
        self.assertTrue(gc.isenabled())


class TheScenes(unittest.TestCase):
    def test_each_games_scene(self) -> None:
        import picture_preview as pp
        self.assertIsNone(pp.preview_scene("fish", ""))
        for game, folder in (("fish", "Fish Tycoon"), ("plant", "Plant Tycoon")):
            with self.subTest(game=game):
                if not GAMES_THERE[game]:
                    self.skipTest("needs the vanilla games")
                frame, focus = pp.preview_scene(game, VANILLA_GAMES / folder)
                self.assertEqual((frame.width, frame.height), (800, 600))
                x, y, w, h = focus
                self.assertTrue(0 <= x and 0 <= y and x + w <= 800 and y + h <= 600 and w > 20 and h > 20, focus)
                # the subject is drawn: its box is not the background alone
                w2, h2, rgb = fp.preview(frame, focus, "pixel-sharp", 50, screen=(1600, 1200), view=(160, 120))
                self.assertGreater(len(set(rgb[k:k + 3] for k in range(0, len(rgb), 3))), 50)


if __name__ == "__main__":
    unittest.main()
