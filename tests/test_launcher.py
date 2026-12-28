"""The launcher (.bat): finds a Python that works, and asks before it installs Python or the optional add-on.
The uninstaller (.bat): removes what the launcher recorded that it installed, and nothing else.

The real launcher runs in a temporary folder, with stand-ins for py, python and winget on its PATH: nothing is
installed or downloaded, and the PC's own Pythons are not seen."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = "Launch Fish and Plant Tycoon Fix Patcher.bat"
UNINSTALLER = "Uninstall Python and Add-ons.bat"
DECLINED = "Python add-on declined.txt"
RECORD = Path("Fish and Plant Tycoon Fix Patcher") / "Installed by the patcher"
# it logs each call, and its "list" says that Python 3.13 is not installed
NOT_FOUND = -1978335212               # winget's "no installed package found", 0x8A150014: negative
WINGET = f'@if "%1"=="list" exit /b {NOT_FOUND}\r\n' '@>>"%FAKE_LOG%" echo winget %*\r\n'
STORE_STUB = "@exit /b 9009\r\n"     # the Microsoft Store's stand-in: there, but not a Python


def fake_python(numpy: bool = True, pip: int = 0) -> str:
    """A Python that works: it logs each call and answers as asked."""
    return ("@echo off\r\n"
            '>>"%FAKE_LOG%" echo %~n0 %*\r\n'
            'echo %* | "%SystemRoot%\\System32\\findstr.exe" /c:"find_spec" >nul && exit /b ' + ("0" if numpy else "1") + "\r\n"
            'echo %* | "%SystemRoot%\\System32\\findstr.exe" /c:"-m pip" >nul && exit /b ' + str(pip) + "\r\n"
            'echo %* | "%SystemRoot%\\System32\\findstr.exe" /c:"print(sys.executable)" >nul && (if defined FAKE_REAL ("%FAKE_REAL%" %*) else echo %FAKE_BIN%\\%~n0.cmd)\r\n'
            "exit /b 0\r\n")


@unittest.skipUnless(os.name == "nt", "the launcher is a Windows batch file")
class LauncherTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.app = self.base / "My patcher (new) & co"     # the characters that break careless batch files
        self.bin, self.local = self.base / "bin", self.base / "local"
        for folder in (self.app, self.bin, self.local):
            folder.mkdir()
        for name in (LAUNCHER, UNINSTALLER):
            shutil.copyfile(ROOT / name, self.app / name)
        self.record = self.local / RECORD

    def tool(self, name: str, text: str) -> None:
        (self.bin / f"{name}.cmd").write_bytes(text.encode("ascii"))

    def run_launcher(self, answers: str = "", name: str = LAUNCHER, real: str = "") -> tuple[int, str, list[str]]:
        log = self.base / "calls.log"
        system = os.environ["SystemRoot"]
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
        env.update(PATH=str(self.bin), LOCALAPPDATA=str(self.local), PROGRAMFILES=str(self.base / "none"),
                   FAKE_LOG=str(log), FAKE_BIN=str(self.bin), FAKE_REAL=real)
        # each answer is sent when its question shows, as a person types it
        run = subprocess.Popen(rf'"{system}\System32\cmd.exe" /d /s /c ""{self.app / name}""', cwd=self.app, env=env,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        stop = threading.Timer(30, lambda: subprocess.run(
            [rf"{system}\System32\taskkill.exe", "/t", "/f", "/pid", str(run.pid)], capture_output=True))
        stop.start()
        try:
            left, shown = list(answers), bytearray()
            if not left:
                run.stdin.close()
            while byte := run.stdout.read(1):
                shown += byte
                if left and shown.endswith(b"[Y/N] "):
                    run.stdin.write(left.pop(0).encode() + b"\n")
                    run.stdin.flush()
                    if not left:
                        run.stdin.close()
            code = run.wait()
        finally:
            stop.cancel()
            run.stdout.close()
        out = shown.decode("oem", "replace")
        calls = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []
        return code, out, calls

    def started(self, calls: list[str]) -> list[str]:
        return [c for c in calls if "tycoon_fix_patcher_gui.py" in c]

    def test_py_is_used_first_and_nothing_is_asked(self) -> None:
        self.tool("py", fake_python())
        self.tool("python", fake_python())
        code, out, calls = self.run_launcher()
        self.assertEqual(code, 0, out)
        self.assertNotIn("Install", out)
        self.assertEqual(self.started(calls), [r'py -3 "src\tycoon_fix_patcher_gui.py"'])

    def test_python_is_used_when_py_is_missing_or_does_not_work(self) -> None:
        for stub in (None, STORE_STUB, "@exit /b -1073741819\r\n"):
            with self.subTest(stub=stub):
                if stub:
                    self.tool("py", stub)
                self.tool("python", fake_python())
                (self.base / "calls.log").unlink(missing_ok=True)
                code, out, calls = self.run_launcher()
                self.assertEqual(code, 0, out)
                self.assertEqual([c.split()[0] for c in self.started(calls)], ["python"])

    def test_no_python_answer_no_installs_nothing(self) -> None:
        self.tool("python", STORE_STUB)
        self.tool("winget", WINGET)
        code, out, calls = self.run_launcher("N")
        self.assertEqual(code, 1)
        self.assertIn("Install Python now?", out)
        self.assertIn("https://www.python.org/downloads/", out)
        self.assertEqual(calls, [])

    def test_no_answer_installs_nothing(self) -> None:
        self.tool("winget", WINGET)
        code, _out, calls = self.run_launcher("")
        self.assertEqual((code, calls), (1, []))

    def test_no_python_and_no_winget_shows_the_address(self) -> None:
        code, out, _calls = self.run_launcher()
        self.assertEqual(code, 1)
        self.assertNotIn("Install Python now?", out)
        self.assertIn("https://www.python.org/downloads/", out)

    def real_app(self) -> None:
        """A stand-in patcher for the tests that end with this PC's real Python."""
        (self.app / DECLINED).write_text("x")
        (self.app / "src").mkdir()
        (self.app / "src" / "tycoon_fix_patcher_gui.py").write_text("print('OPENED')\n")

    def test_yes_installs_python_and_opens_the_patcher(self) -> None:
        """The new Python is not on this window's PATH yet: it is found in the installer's own folder."""
        folder = self.local / "Programs" / "Python"
        self.tool("winget", WINGET +
                            f'@mkdir "{folder}"\r\n'
                            f'@mklink /J "{folder}\\Python313" "{sys.base_prefix}" >nul\r\n')
        self.addCleanup(lambda: (folder / "Python313").exists() and os.rmdir(folder / "Python313"))
        self.real_app()
        code, out, calls = self.run_launcher("Y")
        self.assertEqual(calls, ["winget install --id Python.Python.3.13 --exact --source winget"])
        self.assertEqual(code, 0, out)
        self.assertIn("OPENED", out)
        self.assertTrue((self.record / "python.txt").is_file())

    def test_a_python_that_was_there_before_is_never_recorded(self) -> None:
        """Python 3.13 without Tkinter, say: the install repairs it, but it is not the patcher's to remove."""
        folder = self.local / "Programs" / "Python"
        self.tool("winget", '@if "%1"=="list" exit /b 0\r\n'
                            f'@mkdir "{folder}"\r\n'
                            f'@mklink /J "{folder}\\Python313" "{sys.base_prefix}" >nul\r\n')
        self.addCleanup(lambda: (folder / "Python313").exists() and os.rmdir(folder / "Python313"))
        self.real_app()
        code, out, _calls = self.run_launcher("Y")
        self.assertEqual(code, 0, out)
        self.assertIn("OPENED", out)
        self.assertFalse(self.record.exists())

    def test_an_install_that_fails_shows_the_address(self) -> None:
        self.tool("winget", f"@exit /b {NOT_FOUND}\r\n")
        code, out, _calls = self.run_launcher("Y")
        self.assertEqual(code, 1)
        self.assertIn("open the patcher again", out)
        self.assertFalse(self.record.exists())
        self.assertIn("https://www.python.org/downloads/", out)

    def test_the_add_on_is_asked_for_once_when_declined(self) -> None:
        self.tool("python", fake_python(numpy=False))
        _code, out, calls = self.run_launcher("N")
        self.assertIn("Install numpy now?", out)
        self.assertFalse([c for c in calls if "pip" in c])
        self.assertEqual(len(self.started(calls)), 1)
        self.assertTrue((self.app / DECLINED).is_file())
        _code, out, calls = self.run_launcher()
        self.assertNotIn("Install numpy now?", out)
        self.assertEqual(len(self.started(calls)), 2)

    def test_the_add_on_is_installed_with_the_same_python(self) -> None:
        self.tool("py", fake_python(numpy=False))
        _code, _out, calls = self.run_launcher("Y")
        pip = [c for c in calls if "-m pip" in c]
        self.assertEqual(pip, ["py -3 -m pip install --disable-pip-version-check --only-binary=:all: numpy"])
        self.assertEqual(len(self.started(calls)), 1)
        self.assertFalse((self.app / DECLINED).exists())
        self.assertEqual((self.record / "numpy.txt").read_text().strip().lower(), str(self.bin / "py.cmd").lower())

    def test_a_failed_add_on_still_opens_the_patcher(self) -> None:
        self.tool("python", fake_python(numpy=False, pip=-1073741819))
        code, out, calls = self.run_launcher("Y")
        self.assertEqual(code, 0, out)
        self.assertIn("could not be installed", out)
        self.assertFalse(self.record.exists())
        self.assertEqual(len(self.started(calls)), 1)

    def test_the_real_python_passes_the_probe(self) -> None:
        """The probe itself, on this Python: 3.10+ with Tkinter is accepted."""
        self.tool("python", f'@"{sys.executable}" %*\r\n')
        self.real_app()
        code, out, _calls = self.run_launcher()
        self.assertEqual(code, 0, out)
        self.assertIn("OPENED", out)

    # ---- the uninstaller

    def uninstall(self, answers: str = "") -> tuple[int, str, list[str]]:
        (self.base / "calls.log").unlink(missing_ok=True)
        return self.run_launcher(answers, UNINSTALLER)

    def recorded(self, python: bool = True, numpy: bool = True) -> None:
        self.record.mkdir(parents=True)
        if python:
            (self.record / "python.txt").write_text("Python.Python.3.13\n")
        if numpy:
            (self.record / "numpy.txt").write_text(f"{self.bin / 'python.cmd'}\n")

    def test_uninstall_leaves_what_the_patcher_did_not_install(self) -> None:
        self.tool("python", fake_python())
        self.tool("winget", WINGET)
        code, out, calls = self.uninstall()
        self.assertEqual((code, calls), (0, []), out)
        self.assertIn("nothing to remove", out)
        self.assertNotIn("[Y/N]", out)

    def test_uninstall_removes_both_after_two_yeses(self) -> None:
        self.tool("python", fake_python())
        self.tool("winget", WINGET)
        self.recorded()
        code, out, calls = self.uninstall("YY")
        self.assertEqual(code, 0, out)
        self.assertEqual(calls, ["python -m pip uninstall --yes --disable-pip-version-check numpy",
                                 "winget uninstall --id Python.Python.3.13 --exact --source winget"])
        self.assertFalse((self.local / RECORD.parts[0]).exists())

    def test_uninstall_does_nothing_without_a_yes(self) -> None:
        for answers in ("NN", "", "xx"):
            with self.subTest(answers=answers):
                self.tool("python", fake_python())
                self.tool("winget", WINGET)
                shutil.rmtree(self.record, ignore_errors=True)
                self.recorded()
                _code, _out, calls = self.uninstall(answers)
                self.assertEqual(calls, [])
                self.assertEqual(sorted(p.name for p in self.record.iterdir()), ["numpy.txt", "python.txt"])

    def test_uninstall_can_remove_only_one(self) -> None:
        self.tool("python", fake_python())
        self.tool("winget", WINGET)
        self.recorded()
        _code, _out, calls = self.uninstall("YN")
        self.assertEqual(calls, ["python -m pip uninstall --yes --disable-pip-version-check numpy"])
        self.assertEqual([p.name for p in self.record.iterdir()], ["python.txt"])

    def test_a_failed_uninstall_keeps_the_record_and_says_so(self) -> None:
        self.tool("python", fake_python(pip=-1073741819))     # a crash: 0xC0000005
        self.tool("winget", WINGET + f"@exit /b {NOT_FOUND}\r\n")
        self.recorded()
        _code, out, _calls = self.uninstall("YY")
        self.assertIn("numpy could not be removed", out)
        self.assertIn("Python was not removed", out)
        self.assertEqual(sorted(p.name for p in self.record.iterdir()), ["numpy.txt", "python.txt"])

    def test_what_the_launcher_installed_the_uninstaller_removes(self) -> None:
        self.tool("python", fake_python(numpy=False))
        self.run_launcher("Y")
        _code, out, calls = self.uninstall("Y")
        self.assertEqual(calls, ["python -m pip uninstall --yes --disable-pip-version-check numpy"], out)
        self.assertFalse((self.local / RECORD.parts[0]).exists())

    def test_a_python_in_a_folder_with_any_letters_is_recorded(self) -> None:
        """A user name outside the PC's own code page: the real Python writes its path, as UTF-8."""
        folder = self.base / "\u6f22\u5b57 \u00e9 \u0416"
        made = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(folder), sys.base_prefix], capture_output=True)
        self.assertEqual(made.returncode, 0, made.stderr)
        self.addCleanup(os.rmdir, folder)
        self.tool("python", fake_python(numpy=False))
        self.run_launcher("Y", real=str(folder / "python.exe"))
        self.assertEqual((self.record / "numpy.txt").read_text(encoding="utf-8").strip(), str(folder / "python.exe"))

    def test_uninstall_reaches_every_recorded_python(self) -> None:
        """Two Pythons, one in such a folder, and one that is gone; a failure in one keeps the record."""
        folder = self.base / "\u6f22\u5b57 \u00e9 \u0416"
        folder.mkdir()
        for first, kept in ((0, False), (1, True)):
            with self.subTest(first=first):
                shutil.rmtree(self.record, ignore_errors=True)
                self.record.mkdir(parents=True)
                (folder / "one.cmd").write_bytes(fake_python(pip=first).encode("ascii"))
                self.tool("two", fake_python())
                (self.record / "numpy.txt").write_text(
                    f"{folder / 'one.cmd'}\n{self.bin / 'two.cmd'}\n{self.base / 'gone.exe'}\n", encoding="utf-8")
                _code, out, calls = self.uninstall("Y")
                self.assertEqual([c.split()[0] for c in calls], ["one", "two"], out)
                self.assertEqual("could not be removed" in out, kept)
                self.assertEqual((self.record / "numpy.txt").exists(), kept)
                self.assertFalse((self.record / "numpy failed").exists())

    def test_an_empty_record_is_not_called_done(self) -> None:
        self.recorded(python=False, numpy=False)
        (self.record / "numpy.txt").write_text("")
        _code, out, _calls = self.uninstall("Y")
        self.assertIn("could not be removed", out)
        self.assertTrue((self.record / "numpy.txt").exists())

    def test_only_a_yes_is_a_yes(self) -> None:
        """Nothing typed, another key, a quote or a batch character: not a Yes, and nothing breaks."""
        self.tool("python", STORE_STUB)
        self.tool("winget", WINGET)
        for answer in ("", "x", '"', "&", "%", "n"):
            with self.subTest(answer=answer):
                code, out, calls = self.run_launcher(answer)
                self.assertEqual((code, calls), (1, []), out)
                self.assertIn("https://www.python.org/downloads/", out)

    def test_no_check_misses_a_negative_result(self) -> None:
        for name in (LAUNCHER, UNINSTALLER):
            code = [line for line in (ROOT / name).read_text("ascii").splitlines() if not line.startswith("rem ")]
            self.assertNotIn("errorlevel 1", "\n".join(code).lower(), name)

    def test_neither_file_uses_the_tool_that_beeps(self) -> None:
        """choice.exe beeps on a key it does not expect, and without end when it has no keyboard."""
        for name in (LAUNCHER, UNINSTALLER):
            code = [line for line in (ROOT / name).read_text("ascii").splitlines() if not line.startswith("rem ")]
            self.assertNotIn("choice", "\n".join(code).lower(), name)

    def test_the_files_are_plain_windows_text(self) -> None:
        for name in (LAUNCHER, UNINSTALLER):
            data = (ROOT / name).read_bytes()
            self.assertTrue(data.isascii(), name)
            self.assertEqual(data.count(b"\n"), data.count(b"\r\n"), name)


if __name__ == "__main__":
    unittest.main()
