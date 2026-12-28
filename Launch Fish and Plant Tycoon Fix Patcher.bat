@echo off
setlocal
rem Results are compared with 0: winget and a crashed program give negative numbers, which "if errorlevel 1" misses.
cd /d "%~dp0"
rem Starts the patcher. Without a Python that can run it, or without the optional add-on, it asks before installing
rem anything. Python is tested by running it: Windows has a "python" that is only a link to the Microsoft Store.
set "APP=src\tycoon_fix_patcher_gui.py"
set "NO_NUMPY=Python add-on declined.txt"
set "SYS=%SystemRoot%\System32"
rem what this launcher installed, for "Uninstall Python and Add-ons.bat"; beside no patcher folder, so a newer one finds it
set "RECORD=%LocalAppData%\Fish and Plant Tycoon Fix Patcher\Installed by the patcher"
rem "py" from the Python install manager must not install a Python by itself while it is only being tested
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"

call :find_python
if defined PY goto addon

echo.
echo This patcher needs Python 3.10 or newer (free, with Tkinter), and this PC has none that works.
"%SYS%\where.exe" winget >nul 2>nul
if not "%errorlevel%"=="0" goto by_hand
echo Windows can install Python 3.13 for you now, from python.org's own installer.
echo.
call :ask "Install Python now?"
if not "%ANSWER%"=="Y" goto by_hand
echo.
rem a Python 3.13 that was already here (without Tkinter, say) is not recorded as installed by the patcher
set "HAD="
call winget list --id Python.Python.3.13 --exact --source winget >nul 2>nul
if "%errorlevel%"=="0" set "HAD=1"
call winget install --id Python.Python.3.13 --exact --source winget
call :find_python
if defined PY goto python_installed
echo.
echo Python was not installed, or Windows does not show it yet.
echo If the installation above finished, close this window and open the patcher again.
goto by_hand

:python_installed
if defined HAD goto addon
2>nul mkdir "%RECORD%"
2>nul (>"%RECORD%\python.txt" echo Python.Python.3.13)
echo.
echo Python is installed. To remove it later, open "Uninstall Python and Add-ons.bat" in this folder.
goto addon

:by_hand
echo.
echo To install it yourself:
echo   1. Get Python from https://www.python.org/downloads/
echo   2. In its installer, tick "Add python.exe to PATH" and keep "tcl/tk and IDLE" ticked.
echo   3. Open this patcher again.
echo.
pause
exit /b 1

:addon
if exist "%NO_NUMPY%" goto start
call "%PY%" %PYARG% -c "import sys, importlib.util; sys.exit(importlib.util.find_spec('numpy') is None)" >nul 2>nul
if "%errorlevel%"=="0" goto start
echo.
echo Optional: the add-on "numpy" makes the picture preview on the Upscaling tab bigger and faster.
echo Patching, the games and the HD art do not need it.
echo.
call :ask "Install numpy now?"
if "%ANSWER%"=="Y" goto get_numpy
if not "%ANSWER%"=="N" goto start
2>nul (>"%NO_NUMPY%" echo You chose not to install numpy. Delete this file to be asked again.)
goto start

:get_numpy
echo.
call "%PY%" %PYARG% -m pip install --disable-pip-version-check --only-binary=:all: numpy
if "%errorlevel%"=="0" goto numpy_installed
echo.
echo numpy could not be installed. The patcher works without it and opens now.
goto start

:numpy_installed
2>nul mkdir "%RECORD%"
2>nul (>>"%RECORD%\numpy.txt" call "%PY%" %PYARG% -c "import sys; sys.stdout.reconfigure(encoding='utf-8'); print(sys.executable)")
echo.
echo numpy is installed. To remove it later, open "Uninstall Python and Add-ons.bat" in this folder.

:start
call "%PY%" %PYARG% "%APP%"
if not "%errorlevel%"=="0" pause
exit /b

rem Sets PY (and PYARG) to the first Python that is 3.10 or newer and has Tkinter: "py -3", "python", then the
rem folders python.org's installers use, where a Python installed a moment ago is found before PATH shows it.
:find_python
set "PY="
call :try "py" -3
if not defined PY call :try "python"
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*" "%LocalAppData%\Python\pythoncore-3*" "%ProgramFiles%\Python3*") do if not defined PY call :try "%%~D\python.exe"
exit /b

:try
call "%~1" %2 -c "import sys, tkinter; sys.exit((3, 10).__gt__(sys.version_info[:2]))" >nul 2>nul
if not "%errorlevel%"=="0" exit /b
set "PY=%~1"
set "PYARG=%2"
exit /b

rem Asks a Y/N question and sets ANSWER to Y, N or nothing. (Not choice.exe: it beeps, without end when it has no keyboard.)
:ask
set "ANSWER="
set /p "ANSWER=%~1 [Y/N] "
if not defined ANSWER exit /b
set "ANSWER=%ANSWER:"=%"
if not defined ANSWER exit /b
set "ANSWER=%ANSWER:~0,1%"
if /i "%ANSWER%"=="Y" (set "ANSWER=Y") else if /i "%ANSWER%"=="N" (set "ANSWER=N") else set "ANSWER="
exit /b
