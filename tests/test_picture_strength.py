"""The AI 4K Filter's Strength (picture kit v5; the owner, 2026-12-09, default 50: "50%"): "Strength=" in
"Sharp Picture.ini", 0..100 in steps of 5, missing or bad -> 50; the Picture tab's slider per game; the shader's
last pass gives lerp(pixel_sharp, ai4k, Strength / 100), and Strength 100 is the filter exactly as before.

* The ini (styles.strength_or_default, styles.ini_text, fish_patcher.sharp_picture_ini) and the DLL's reader
  (sharp_picture.h sp_read_strength: the same rule).
* The GUI: the slider's value reaches the patch config and the settings file.
* The picture (MSVC, the Windows SDK's fxc and a Direct3D 9Ex device; skipped without them): the filter code the
  DLLs compile, drawn into a hidden window, at Strength 100 equals the CPU reference as before, at 0 equals the
  Pixel-Sharp style, and at 50 is the two mixed half and half.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fish_patcher  # noqa: E402
from picture_kit import styles  # noqa: E402

import test_sharp_picture as T  # noqa: E402


class TheIni(unittest.TestCase):
    def test_strength_or_default(self) -> None:
        self.assertEqual(styles.STRENGTH_DEFAULT, 50)
        for value, want in ((0, 0), (5, 5), (50, 50), (100, 100), ("75", 75), (" 20 ", 20), ("0", 0),
                            (None, 50), ("", 50), ("abc", 50), ("-5", 50), (-5, 50), (105, 50), ("105", 50),
                            (37, 50), ("37", 50), (50.0, 50), (True, 50), ("1000", 50), ("５0", 50)):
            with self.subTest(value=value):
                self.assertEqual(styles.strength_or_default(value), want)

    def test_ini_text(self) -> None:
        # the old two-argument call still works and writes the default
        self.assertEqual(styles.ini_text("ai-4k", False),
                         b"; Written by the patcher for Sharp Full Screen Picture (the Picture tab).\r\n"
                         b"[Sharp Picture]\r\nStyle=ai-4k\r\nStretch=0\r\nStrength=50\r\nHDCompressed=0\r\n")
        # Compressed art (for weak computers; kit v8): HDCompressed=1 only when ticked
        self.assertIn(b"\r\nHDCompressed=1\r\n", styles.ini_text("upscaled-art", False, 50, True))
        self.assertIn(b"\r\nHDCompressed=0\r\n", styles.ini_text("upscaled-art", False, 50, 1))
        self.assertIn(b"\r\nStrength=100\r\n", styles.ini_text("ai-4k", True, 100))
        self.assertIn(b"\r\nStrength=0\r\n", styles.ini_text("pixel-sharp", False, 0))
        self.assertIn(b"\r\nStrength=50\r\n", styles.ini_text("ai-4k", False, 101))

    def test_the_patchers_write_it(self) -> None:
        for game in ("fish", "plant"):
            m = T.manifest(game)
            for strength, want in ((None, 50), (0, 0), (85, 85), (100, 100), (7, 50)):
                _, data = fish_patcher.sharp_picture_ini(m, {"sharp_picture"}, "bars", "ai-4k", strength)
                self.assertIn(f"\r\nStrength={want}\r\n".encode(), data)
            with tempfile.TemporaryDirectory() as tmp:
                done = fish_patcher.install_sharp_picture_ini(m, {"sharp_picture"}, Path(tmp), "bars", "ai-4k", 35)
                self.assertIn(b"Strength=35", (Path(tmp) / done[0]["path"]).read_bytes())
        for name in ("fish_patcher.py", "plant_patcher.py"):
            self.assertIn('getattr(args, "sharp_picture_strength", None)', (ROOT / "src" / name).read_text("utf-8"))

    def test_the_dll_reads_it_the_same_way(self) -> None:
        h = (T.COMMON / "sharp_picture.h").read_text(encoding="utf-8")
        self.assertIn("static int sp_strength = 50;", h)
        self.assertIn('GetPrivateProfileStringW(L"Sharp Picture", L"Strength", L"", value, 32, ini);', h)
        self.assertIn("return (digits == 0 || n > 100 || n % 5 != 0) ? 50 : n;", h)
        self.assertIn("sp_strength = sp_read_strength(ini);", h)        # sp_read_style reads it too
        self.assertIn("consts[3][0] = sp_strength >= 100 ? 1.0f", h)
        hlsl = (T.COMMON / "sharp_picture.hlsl").read_text(encoding="utf-8")
        self.assertIn("float4 strength : register(c4);", hlsl)
        self.assertIn("[branch] if (strength.x < 1.0) {", hlsl)


class TheGui(unittest.TestCase):
    def test_the_slider_reaches_the_config_and_the_settings(self) -> None:
        import tycoon_fix_patcher_gui as gui

        class Var:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value

            def set(self, value):
                self.value = value

        app = type("App", (), {})()
        self.assertEqual(gui.chosen_sharp_picture_strength(app, "fish"), 50)
        app.picture_strengths = {"fish": Var(35), "plant": Var(100.0)}
        self.assertEqual(gui.chosen_sharp_picture_strength(app, "fish"), 35)
        self.assertEqual(gui.chosen_sharp_picture_strength(app, "plant"), 100)
        app.picture_strengths["plant"] = Var(33)
        self.assertEqual(gui.chosen_sharp_picture_strength(app, "plant"), 50)
        text = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(encoding="utf-8")
        self.assertIn('"sharp_picture_strength": chosen_sharp_picture_strength(self, game_id),', text)
        self.assertIn('"picture_strengths": {gid: chosen_sharp_picture_strength(self, gid) for gid in GAMES},', text)
        self.assertIn("resolution=picture_styles.STRENGTH_STEP", text)
        self.assertIn("text=picture_styles.STRENGTH_LABEL", text)
        self.assertEqual(styles.STRENGTH_LABEL,
                         "Strength: lower keeps the original pixel art; higher is smoother (more AI look)")

    def test_the_value_reaches_the_ini(self) -> None:
        import tycoon_fix_patcher as tfp
        args = tfp._namespace("plant", "v", "o", {"sharp_picture"}, True, sharp_picture_style="ai-4k",
                              sharp_picture_strength=25)
        self.assertEqual(args.sharp_picture_strength, 25)
        _, data = fish_patcher.sharp_picture_ini(T.manifest("plant"), {"sharp_picture"}, args.sharp_picture_fit,
                                                 args.sharp_picture_style, args.sharp_picture_strength)
        self.assertIn(b"Strength=25\r\n", data)
        self.assertEqual(json.loads(json.dumps({"picture_strengths": {"fish": 25}}))["picture_strengths"]["fish"], 25)


def synthetic_frame() -> bytes:
    frame = bytearray(800 * 600 * 4)
    for y in range(600):
        for x in range(800):
            i = 4 * (y * 800 + x)
            v = ((x // 16 + y // 16) % 2) * 200 + (x * 55) // 800
            frame[i:i + 4] = bytes((v, (x * 255) // 800, (y * 255) // 600, 255))
    return bytes(frame)


@unittest.skipUnless(T.TOOLS, "needs MSVC and the Windows SDK's fxc")
class TheShader(unittest.TestCase):
    def test_strength_on_the_gpu(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            exe = T.build_harness(work)
            frame = synthetic_frame()
            for w, h in ((2560, 1440), (1920, 1080)):           # 4x and 2x
                with self.subTest(size=(w, h)):
                    runs = {}
                    for key, strength, style in (("ai100", 100, 0), ("ai0", 0, 0), ("ai50", 50, 0), ("ps", 100, 1)):
                        runs[key] = T.run_image(exe, frame, w, h, 0, 1, work / f"{key}{w}", strength, style)
                    ai = runs["ai100"]
                    # Strength 100: the filter as before (the reference's bar, tests/test_sharp_picture.py)
                    self.assertLessEqual(ai["worst"], 8)
                    self.assertLess(ai["over"] * 1000, ai["of"])
                    gpu = {k: r["gpu"] for k, r in runs.items()}
                    # Strength 0: the Pixel-Sharp style's picture
                    self.assertLessEqual(worst(gpu["ai0"], gpu["ps"]), 1)
                    # Strength 50: half and half (each rounded to 8 bits once more)
                    half = bytes((a + b + 1) // 2 for a, b in zip(gpu["ai100"], gpu["ps"]))
                    self.assertLessEqual(worst(gpu["ai50"], half), 2)
                    self.assertGreater(worst(gpu["ai100"], gpu["ps"]), 10)     # they do differ


def worst(a: bytes, b: bytes) -> int:
    """The largest colour difference (B, G, R of each 4-byte pixel)."""
    return max(max(abs(x - y) for x, y in zip(a[k::4], b[k::4])) for k in range(3))


if __name__ == "__main__":
    unittest.main()
