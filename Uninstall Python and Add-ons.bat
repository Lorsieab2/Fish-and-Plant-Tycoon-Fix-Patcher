@echo off
setlocal
rem Results are compared with 0: winget and a crashed program give negative numbers, which "if errorlevel 1" misses.
cd /d "%~dp0"
rem Optional: removes what the patcher's launcher installed (it keeps a record), after asking about each one.
rem A Python or numpy that was already on this PC is never touched.
set "RECORD=%LocalAppData%\Fish and Plant Tycoon Fix Patcher\Installed by the patcher"
set "ASKED="

echo This removes what the Fish and Plant Tycoon Fix Patcher installed on this PC, if you want to.
echo Close the patcher first. Your games, saves and patched copies are not touched.

if exist "%RECORD%\numpy.txt" call :numpy
if exist "%RECORD%\python.txt" call :python
rem only when they are empty:
2>nul rmdir "%RECORD%"
2>nul rmdir "%LocalAppData%\Fish and Plant Tycoon Fix Patcher"
echo.
if not defined ASKED echo The patcher has not installed Python or an add-on on this PC, so there is nothing to remove.
if defined ASKED echo Done.
echo.
pause
exit /b 0

:numpy
set "ASKED=1"
echo.
echo The patcher installed the Python add-on "numpy" (for its picture preview).
call :ask "Remove numpy?"
if not "%ANSWER%"=="Y" exit /b
set "FAILED=1"
rem the record is UTF-8: a folder may have any letters in its name
"%SystemRoot%\System32\chcp.com" 65001 >nul
for /f "usebackq delims=" %%P in ("%RECORD%\numpy.txt") do call :remove_numpy "%%P"
if exist "%RECORD%\numpy failed" set "FAILED=1"
2>nul del "%RECORD%\numpy failed"
if defined FAILED echo numpy could not be removed. You can run this again later.
if not defined FAILED del "%RECORD%\numpy.txt"
exit /b

:remove_numpy
set "FAILED="
rem that Python is gone, and numpy with it
if not exist "%~1" exit /b
call "%~1" -m pip uninstall --yes --disable-pip-version-check numpy
if not "%errorlevel%"=="0" 2>nul (>"%RECORD%\numpy failed" echo 1)
exit /b

:python
set "ASKED=1"
echo.
echo The patcher installed Python 3.13. Without Python this patcher cannot open, and any other program that
echo uses this Python stops working too (the other Last Day of Work patchers, for example).
call :ask "Remove Python 3.13?"
if not "%ANSWER%"=="Y" exit /b
echo.
call winget uninstall --id Python.Python.3.13 --exact --source winget
if not "%errorlevel%"=="0" goto python_failed
del "%RECORD%\python.txt"
echo If "Python Launcher" is still listed in Windows' Settings, Apps, Installed apps, you can uninstall it there.
exit /b

:python_failed
echo Python was not removed. You can uninstall "Python 3.13" in Windows' Settings, Apps, Installed apps.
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
