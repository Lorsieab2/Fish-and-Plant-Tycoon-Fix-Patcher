"""The launcher (.bat): finds a Python that works, and asks before it installs Python or the optional add-on.

The real launcher runs in a temporary folder, with stand-ins for py, python and winget on its PATH: nothing is
installed or downloaded, and the PC's own Pythons are not seen."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = "Launch Fish and Plant Tycoon Fix Patcher.bat"
DECLINED = "Python add-on declined.txt"
STORE_STUB = "@exit /b 9009\r\n"     # the Microsoft Store's stand-in: there, but not a Python


def fake_python(numpy: bool = True, pip: int = 0) -> str:
    """A Python that works: it logs each call and answers as asked."""
    return ("@echo off\r\n"
            '>>"%FAKE_LOG%" echo %~n0 %*\r\n'
            'echo %* | "%SystemRoot%\\System32\\findstr.exe" /c:"find_spec" >nul && exit /b ' + ("0" if numpy else "1") + "\r\n"
            'echo %* | "%SystemRoot%\\System32\\findstr.exe" /c:"-m pip" >nul && exit /b ' + str(pip) + "\r\n"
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
        shutil.copyfile(ROOT / LAUNCHER, self.app / LAUNCHER)

    def tool(self, name: str, text: str) -> None:
        (self.bin / f"{name}.cmd").write_bytes(text.encode("ascii"))

    def run_launcher(self, answers: str = "") -> tuple[int, str, list[str]]:
        log = self.base / "calls.log"
        system = os.environ["SystemRoot"]
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
        env.update(PATH=str(self.bin), LOCALAPPDATA=str(self.local), PROGRAMFILES=str(self.base / "none"),
                   FAKE_LOG=str(log))
        done = subprocess.run(rf'"{system}\System32\cmd.exe" /d /s /c ""{self.app / LAUNCHER}""', cwd=self.app, env=env,
                              input=answers, capture_output=True, text=True, timeout=60)
        calls = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []
        return done.returncode, done.stdout + done.stderr, calls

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
        for stub in (None, STORE_STUB):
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
        self.tool("winget", '@>>"%FAKE_LOG%" echo winget %*\r\n')
        code, out, calls = self.run_launcher("N\n")
        self.assertEqual(code, 1)
        self.assertIn("Install Python now?", out)
        self.assertIn("https://www.python.org/downloads/", out)
        self.assertEqual(calls, [])

    def test_no_answer_installs_nothing(self) -> None:
        self.tool("winget", '@>>"%FAKE_LOG%" echo winget %*\r\n')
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
        self.tool("winget", '@>>"%FAKE_LOG%" echo winget %*\r\n'
                            f'@mkdir "{folder}"\r\n'
                            f'@mklink /J "{folder}\\Python313" "{sys.base_prefix}" >nul\r\n')
        self.addCleanup(lambda: (folder / "Python313").exists() and os.rmdir(folder / "Python313"))
        self.real_app()
        code, out, calls = self.run_launcher("Y\n")
        self.assertEqual(calls, ["winget install --id Python.Python.3.13 --exact --source winget"])
        self.assertEqual(code, 0, out)
        self.assertIn("OPENED", out)

    def test_an_install_that_fails_shows_the_address(self) -> None:
        self.tool("winget", "@exit /b 1\r\n")
        code, out, _calls = self.run_launcher("Y\n")
        self.assertEqual(code, 1)
        self.assertIn("open the patcher again", out)
        self.assertIn("https://www.python.org/downloads/", out)

    def test_the_add_on_is_asked_for_once_when_declined(self) -> None:
        self.tool("python", fake_python(numpy=False))
        _code, out, calls = self.run_launcher("N\n")
        self.assertIn("Install numpy now?", out)
        self.assertFalse([c for c in calls if "pip" in c])
        self.assertEqual(len(self.started(calls)), 1)
        self.assertTrue((self.app / DECLINED).is_file())
        _code, out, calls = self.run_launcher()
        self.assertNotIn("Install numpy now?", out)
        self.assertEqual(len(self.started(calls)), 2)

    def test_the_add_on_is_installed_with_the_same_python(self) -> None:
        self.tool("py", fake_python(numpy=False))
        _code, _out, calls = self.run_launcher("Y\n")
        pip = [c for c in calls if "-m pip" in c]
        self.assertEqual(pip, ["py -3 -m pip install --disable-pip-version-check --only-binary=:all: numpy"])
        self.assertEqual(len(self.started(calls)), 1)
        self.assertFalse((self.app / DECLINED).exists())

    def test_a_failed_add_on_still_opens_the_patcher(self) -> None:
        self.tool("python", fake_python(numpy=False, pip=1))
        code, out, calls = self.run_launcher("Y\n")
        self.assertEqual(code, 0, out)
        self.assertIn("could not be installed", out)
        self.assertEqual(len(self.started(calls)), 1)

    def test_the_real_python_passes_the_probe(self) -> None:
        """The probe itself, on this Python: 3.10+ with Tkinter is accepted."""
        self.tool("python", f'@"{sys.executable}" %*\r\n')
        self.real_app()
        code, out, _calls = self.run_launcher()
        self.assertEqual(code, 0, out)
        self.assertIn("OPENED", out)

    def test_the_file_is_plain_windows_text(self) -> None:
        data = (ROOT / LAUNCHER).read_bytes()
        self.assertTrue(data.isascii())
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))


if __name__ == "__main__":
    unittest.main()
