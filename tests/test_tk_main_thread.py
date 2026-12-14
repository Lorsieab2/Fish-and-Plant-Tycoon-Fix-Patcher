"""Tk is only ever called from its own thread (VF #242, via VV and laptop 1).

A Tk call from a worker thread (after(), a widget method, a variable's set()) can abort the patcher with a Tcl panic
(exit 3), e.g. when a window closes during a download. Every worker only computes, then hands its result over (a
queue or a dict) to the main thread, which polls it with after() and does all the Tk calls.

The live tests swap the interpreter (`.tk`) of every widget and variable under a root for a guard that records,
and refuses, any use from another thread, then run each worker path: Patch / Dry run, Restore, the translation list
from GitHub and the filter preview. The static test checks that no thread's target calls Tk directly.
"""
from __future__ import annotations

import ast
import gc
import re
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class OffThreadTk(RuntimeError):
    pass


class Guard:
    """Stands in for a root's Tcl interpreter: records, and refuses, any use from a thread other than the main one
    (refused so the test itself never makes the off-thread call it is looking for)."""

    def __init__(self, real) -> None:
        self._real = real
        self.calls: list[tuple[str, str]] = []

    def __getattr__(self, name: str):
        if threading.current_thread() is not threading.main_thread():
            self.calls.append((threading.current_thread().name, name))
            raise OffThreadTk(f"Tk's {name} called from {threading.current_thread().name}")
        return getattr(self._real, name)


def guard(root) -> Guard:
    """Put a Guard on `root`, every widget and every variable that uses its interpreter; widgets and variables made
    later inherit it from their master."""
    import tkinter
    real = root.tk
    proxy = Guard(real)
    for obj in gc.get_objects():
        try:
            if isinstance(obj, tkinter.Misc) and obj.tk is real:
                obj.tk = proxy
            elif isinstance(obj, tkinter.Variable) and getattr(obj, "_tk", None) is real:
                obj._tk = proxy
        except Exception:
            pass
    return proxy


def pump(root, done, seconds: float = 60.0) -> None:
    end = time.monotonic() + seconds
    while not done() and time.monotonic() < end:
        root.update()
        time.sleep(0.02)


def need_display():
    import tkinter
    try:
        root = tkinter.Tk()
    except tkinter.TclError as exc:
        raise unittest.SkipTest(f"no display for Tk: {exc}")
    root.withdraw()
    return root


class GuardTests(unittest.TestCase):
    def test_the_guard_catches_a_call_from_a_thread(self) -> None:
        root = need_display()
        try:
            proxy = guard(root)
            caught = []

            def worker() -> None:
                try:
                    root.after(0, lambda: None)
                except OffThreadTk as exc:
                    caught.append(exc)

            thread = threading.Thread(target=worker, name="worker")
            thread.start()
            thread.join(10)
            self.assertEqual(len(caught), 1)
            self.assertEqual(proxy.calls[:1], [("worker", "createcommand")])     # after() registers its callback first
            root.after(0, lambda: None)                     # the main thread is never refused
        finally:
            root.tk = proxy._real
            root.destroy()


class PatcherWindowTests(unittest.TestCase):
    """The patcher window's Patch / Dry run and Restore run in a worker; their results reach Tk on its thread."""

    def setUp(self) -> None:
        need_display().destroy()
        import tycoon_fix_patcher_gui as gui
        self.gui = gui
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patch = mock.patch.object(gui, "SETTINGS_PATH", Path(temp.name) / "patcher_local_settings.json")
        patch.start()
        self.addCleanup(patch.stop)
        self.app = gui.App()
        self.app.withdraw()
        self.addCleanup(self.app.destroy)
        self.guard = guard(self.app)
        self.addCleanup(lambda: setattr(self.app, "tk", self.guard._real))

    def run_patch(self, capture_run) -> list:
        finished = []
        with mock.patch.object(self.gui, "capture_run", side_effect=capture_run), \
                mock.patch.object(self.app, "_configs", return_value={}), \
                mock.patch.object(self.app, "_save_settings"), \
                mock.patch.object(self.app, "_finish", side_effect=lambda *a: finished.append(a)):
            self.app._start(False, True)
            pump(self.app, lambda: finished)
        return finished

    def test_a_patch_finishes_on_tks_thread(self) -> None:
        def capture_run(configs, *, dry_run):
            time.sleep(0.2)
            return [{"game": "fish"}], "the log"
        finished = self.run_patch(capture_run)
        self.assertEqual(finished, [("Dry run", [{"game": "fish"}], "the log", "", True)])
        self.assertEqual(self.guard.calls, [])

    def test_a_failed_patch_finishes_on_tks_thread(self) -> None:
        def capture_run(configs, *, dry_run):
            raise RuntimeError("no game folder")
        finished = self.run_patch(capture_run)
        self.assertEqual(finished, [("Dry run", [], "", "no game folder", True)])
        self.assertEqual(self.guard.calls, [])

    def test_a_restore_finishes_on_tks_thread(self) -> None:
        game = self.app.game_choice.get()
        self.app.path_vars[game]["backup"].set(r"X:\backup")
        self.app.path_vars[game]["output"].set(r"X:\output")
        finished = []
        for outcome in ("restored", RuntimeError("no backup")):
            def restore_game(game_id, backup, output, outcome=outcome):
                time.sleep(0.1)
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
            finished.clear()
            with mock.patch.object(self.gui, "restore_game", side_effect=restore_game), \
                    mock.patch.object(self.app, "_save_settings"), \
                    mock.patch.object(self.app, "_finish_restore", side_effect=lambda *a: finished.append(a)):
                self.app._start_restore()
                pump(self.app, lambda: finished)
            self.assertEqual(finished, [("restored", "")] if outcome == "restored" else [("", "no backup")])
            self.app._set_busy(False)
        self.assertEqual(self.guard.calls, [])


class OtherWorkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = need_display()
        self.addCleanup(self.root.destroy)
        self.guard = guard(self.root)
        self.addCleanup(lambda: setattr(self.root, "tk", self.guard._real))

    def test_the_translation_list_from_github(self) -> None:
        import translations_window as tw
        with tempfile.TemporaryDirectory() as raw, \
                mock.patch.object(tw.tgh, "list_remote", side_effect=lambda *a, **k: time.sleep(0.2) or []):
            dialog = tw.DownloadDialog(self.root, "fish", Path(raw), threaded=True, opener=object())
            pump(self.root, lambda: "GitHub" in dialog.status.get() and "Asking" not in dialog.status.get())
            self.assertIn("No translation", dialog.status.get())
            dialog.window.destroy()
        self.assertEqual(self.guard.calls, [])

    def test_the_translation_list_window_closed_mid_download(self) -> None:
        """Closing the window while the list loads: nothing of the dialog (its StringVar's clean-up is a Tk call)
        may be freed on the worker, and the poll stops quietly."""
        import translations_window as tw
        started, release = threading.Event(), threading.Event()

        def slow(*_a, **_k):
            started.set()
            release.wait(10)
            return []
        with tempfile.TemporaryDirectory() as raw, mock.patch.object(tw.tgh, "list_remote", side_effect=slow):
            dialog = tw.DownloadDialog(self.root, "fish", Path(raw), threaded=True, opener=object())
            self.assertTrue(started.wait(10))
            workers = [t for t in threading.enumerate() if t.daemon and t is not threading.current_thread()]
            dialog.window.destroy()
            del dialog
            gc.collect()
            release.set()
            for worker in workers:
                worker.join(10)
            gc.collect()
            pump(self.root, lambda: False, 0.5)            # the pending poll finds the window gone
        self.assertEqual(self.guard.calls, [])

    def test_the_filter_preview(self) -> None:
        from picture_kit import filter_preview as fp

        def broken(folder):
            raise OSError("no such folder")
        pane = fp.PreviewPane(self.root, broken, lambda: ("ai-4k", 50, False), lambda: "X:/none", screen=(1600, 1200))
        pane.draw()
        pump(self.root, lambda: pane._worker is None and pane._job is None, 120)
        self.assertIn(fp.FALLBACK_NOTE, pane.note.cget("text"))
        self.assertEqual(self.guard.calls, [])


class StaticTests(unittest.TestCase):
    """Every threading.Thread's target, where it is a function or lambda of its own, makes no Tk call."""

    TK = re.compile(r"\.after\(|\.after_idle\(|\.configure\(|\.config\(|\.insert\(|\.delete\(|\.see\(|messagebox\.|"
                    r"winfo_|\.destroy\(|_var\.set\(|\.state\(|\.update_idletasks\(|\.event_generate\(")

    def test_no_thread_target_calls_tk(self) -> None:
        checked = 0
        for path in sorted((ROOT / "src").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            functions = {}
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.setdefault(node.name, []).append(node)
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call) and ast.unparse(node.func).endswith("Thread")):
                    continue
                target = next((k.value for k in node.keywords if k.arg == "target"), None)
                if target is None:
                    continue
                self.assertFalse(isinstance(target, ast.Attribute), f"{path.name}: Thread(target={ast.unparse(target)})")
                bodies = [target] if isinstance(target, ast.Lambda) else functions.get(getattr(target, "id", ""), [])
                for body in bodies:
                    checked += 1
                    text = ast.unparse(body)
                    self.assertIsNone(self.TK.search(text), f"{path.name}: a thread's target calls Tk:\n{text}")
                    # it holds no self either (VV's rule): what a thread holds can be freed on it
                    names = {n.id for n in ast.walk(body) if isinstance(n, ast.Name)}
                    self.assertNotIn("self", names, f"{path.name}: a thread's target holds self:\n{text}")
        self.assertGreaterEqual(checked, 4)     # Breeding Guide, translations, the patcher window, the filter preview


if __name__ == "__main__":
    unittest.main()
