"""Both scroll bars on every patcher window (the owner, 2026-12-12, for all the LDW patchers: "nah,
just mainly windows dialogues, long in-game popups get scroll bars").

Every Tk window and dialog the patcher opens shows a vertical and a horizontal scroll bar, always
(grayed while nothing overflows), its content scrolls both ways, and it can be resized. The shared
helper is src/scroll_both.py, copied byte for byte from the Virtual Villagers patcher.

The static checks walk src/: every Toplevel is built in a function that uses scroll_both (or is
listed in EXEMPT with the reason), no plain ttk.Scrollbar is left outside the helper, no window is
fixed-size, and tkinter.simpledialog is not used (scroll_both.ask_string instead). The Tk checks
build real windows and skip when there is no Tk display.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

HELPER = "scroll_both.py"

# file::enclosing function: a Toplevel that gets no bars, and why.
EXEMPT = {
    "breeding_guide.py::BreedingGuide._collect_show_tip":
        "a borderless hover tooltip of one label (tooltips are excluded from the rule)",
}

# file::function: a large resizable window whose page is lists, tables, texts and canvases that each
# have both bars (scroll_both.bars / scrolled, in the methods that build its tabs), with a smallest
# size that keeps its rows of controls on screen. Wrapping the whole window in one scrolling area
# would fight the areas inside it.
BARS_INSIDE = {
    "breeding_guide.py::BreedingGuide.__init__": "every table, details pane, picture grid and list",
    "game_mechanics_window.py::open_window": "each game's page (a Text) in _build_tab",
    "picture_studio.py::PictureStudio.__init__": "the save tree, both previews and each Make Your Own page",
}


def _toplevels(path: Path) -> list[tuple[str, ast.AST]]:
    """(Class.function[.inner], the function node) for each tk.Toplevel(...) call in `path`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[tuple[str, ast.AST]] = []

    def visit(node: ast.AST, names: list[str], function: ast.AST | None) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                inner = child if not isinstance(child, ast.ClassDef) else function
                visit(child, names + [child.name], inner)
                continue
            if (isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute)
                    and child.func.attr == "Toplevel"):
                found.append((".".join(names), function))
            visit(child, names, function)

    visit(tree, [], None)
    return found


def _uses_helper(function: ast.AST | None) -> bool:
    if function is None:
        return False
    return any(isinstance(node, ast.Name) and node.id == "scroll_both" for node in ast.walk(function))


class StaticRules(unittest.TestCase):
    def sources(self):
        return [path for path in sorted(SRC.glob("*.py")) if path.name != HELPER]

    def test_every_toplevel_uses_the_helper(self) -> None:
        missing, seen = [], set()
        for path in self.sources():
            for name, function in _toplevels(path):
                key = f"{path.name}::{name}"
                seen.add(key)
                if key in BARS_INSIDE:
                    self.assertIn("scroll_both.bars(", path.read_text(encoding="utf-8"), key)
                    self.assertIn("resizable(True, True)", ast.unparse(function), key)
                elif key not in EXEMPT and not _uses_helper(function):
                    missing.append(key)
        self.assertEqual(missing, [], "windows without both scroll bars (use scroll_both, or list in EXEMPT)")
        self.assertEqual(sorted((set(EXEMPT) | set(BARS_INSIDE)) - seen), [], "a listed window is gone")

    def test_no_plain_scrollbar_outside_the_helper(self) -> None:
        for path in self.sources():
            text = path.read_text(encoding="utf-8")
            for plain in ("ttk.Scrollbar(", "tk.Scrollbar("):
                self.assertNotIn(plain, text, f"{path.name}: use scroll_both.bars / AlwaysScrollbar")

    def test_no_fixed_size_window_and_no_simpledialog(self) -> None:
        for path in self.sources():
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("resizable(False", text, path.name)
            self.assertNotIn("simpledialog", text, f"{path.name}: use scroll_both.ask_string / ask_integer")


class LiveWindows(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import tkinter as tk
        try:
            cls.root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"no Tk display: {exc}")
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.root.destroy()

    def settle(self, window) -> None:
        for _ in range(4):
            window.update()

    def bars_of(self, window):
        import scroll_both
        found, stack = [], [window]
        while stack:
            widget = stack.pop()
            if isinstance(widget, scroll_both.AlwaysScrollbar):
                found.append(widget)
            stack.extend(widget.winfo_children())
        return found

    def assert_both_bars(self, window, name: str) -> None:
        self.settle(window)
        # Placed, never removed (a transient of the withdrawn test root is not mapped itself).
        bars = [bar for bar in self.bars_of(window) if bar.winfo_manager()]
        orients = {str(bar.cget("orient")) for bar in bars}
        self.assertEqual(orients, {"vertical", "horizontal"}, f"{name}: both bars shown")
        self.assertTrue(window.resizable()[0] and window.resizable()[1], f"{name}: resizable")

    def test_a_window_that_fits_shows_both_bars_grayed(self) -> None:
        import tkinter as tk
        from tkinter import ttk
        import scroll_both
        window = tk.Toplevel(self.root)
        try:
            frame = scroll_both.scroll_window(window, padding=8)
            ttk.Label(frame, text="short").pack()
            self.assert_both_bars(window, "small window")
            for bar in self.bars_of(window):
                self.assertTrue(bar.instate(["disabled"]), str(bar.cget("orient")))
        finally:
            window.destroy()

    def test_a_shrunk_window_scrolls_both_ways(self) -> None:
        import tkinter as tk
        from tkinter import ttk
        import scroll_both
        window = tk.Toplevel(self.root)
        try:
            frame = scroll_both.scroll_window(window, padding=8)
            ttk.Label(frame, text="W" * 80).pack(anchor="w")
            for n in range(60):
                ttk.Label(frame, text=f"row {n}").pack(anchor="w")
            self.settle(window)
            window.geometry("260x200")
            self.settle(window)
            for bar in self.bars_of(window):
                self.assertFalse(bar.instate(["disabled"]), str(bar.cget("orient")))
        finally:
            window.destroy()

    def test_the_tools_tab_dialogs(self) -> None:
        import tools_tab
        tab = SimpleNamespace(app=self.root)
        dialog, _frame = tools_tab.ToolsTab._dialog(tab, "Back Up Saves")
        try:
            self.assert_both_bars(dialog, "Tools tab dialog")
        finally:
            dialog.destroy()

    def test_the_save_folder_window(self) -> None:
        import save_folder_window
        before = set(self.root.winfo_children())
        save_folder_window.open_save_folder(self.root)
        windows = [w for w in self.root.winfo_children() if w not in before]
        try:
            self.assertEqual(len(windows), 1)
            self.assert_both_bars(windows[0], "Save Folder")
        finally:
            for window in windows:
                window.destroy()

    def test_the_credit_name_box(self) -> None:
        import translations_window as tw
        made = []
        saved = tw.CreditDialog.test_answer
        tw.CreditDialog.test_answer = made.append
        try:
            tw.CreditDialog(self.root)
            self.assert_both_bars(made[0].window, "Credit name")
        finally:
            tw.CreditDialog.test_answer = saved
            for dialog in made:
                dialog.window.destroy()

    def test_game_mechanics_pages(self) -> None:
        import game_mechanics_window as gmw
        window = gmw.open_window(self.root)
        try:
            self.assert_both_bars(window, "Game Mechanics")
        finally:
            window.destroy()
            gmw._open_window = None


if __name__ == "__main__":
    unittest.main()
