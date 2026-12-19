@echo off
rem DCSCrew v1.23: installs Python 3 and Pillow for the strip map (the system Python).
rem DCSCrew also comes with its own Python (Python\ next to this file, used first);
rem this file is for when that one doesn't work on your PC, or you want your own.
rem   1. Python 3.12 for this user, with winget (Windows 10/11), else the python.org
rem      installer, silently (per user, added to PATH, with the py launcher)
rem   2. py -3 -m pip install --user --upgrade pillow
rem   3. the strip-map self-test (Common\StripMap\selftest.py) with that Python and with
rem      the Python that comes with DCSCrew
rem Nothing else is changed. Run it with a double-click; no admin rights needed.
setlocal EnableExtensions
title Install Python for DCSCrew
set "HERE=%~dp0"
set "SELFTEST=%HERE%Common\StripMap\selftest.py"
if not exist "%SELFTEST%" set "SELFTEST=%USERPROFILE%\Saved Games\DCS\Mods\Services\DCSCrew\Common\StripMap\selftest.py"
set "BUNDLED=%HERE%Python\python.exe"
if not exist "%BUNDLED%" set "BUNDLED=%USERPROFILE%\Saved Games\DCS\Mods\Services\DCSCrew\Python\python.exe"
set "PYVER=3.12.10"
set "PYURL=https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe"
set "PYOPTS=/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 InstallLauncherAllUsers=0 Include_pip=1"
echo.
echo DCSCrew: Python and Pillow for the strip map
echo =============================================
echo.

call :findpy
if defined PY goto havepy

where winget >nul 2>nul
if errorlevel 1 goto download
echo Installing Python 3.12 with winget (for this user) ...
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements --override "%PYOPTS%"
call :findpy
if defined PY goto havepy

:download
echo Downloading the Python %PYVER% installer from python.org ...
set "PYEXE=%TEMP%\python-%PYVER%-amd64.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%PYURL%' -OutFile '%PYEXE%'"
if not exist "%PYEXE%" (
    echo The download did not work. Get Python 3 from https://www.python.org/downloads/ and run this file again.
    goto bundled
)
echo Installing Python %PYVER% (for this user, quietly) ...
"%PYEXE%" %PYOPTS%
call :findpy
if not defined PY (
    echo Python is not found after the install. Restart Windows and run this file again.
    goto bundled
)

:havepy
echo Python: %PY% %PYSEL%
"%PY%" %PYSEL% --version
echo.
echo Installing Pillow (pip install --user --upgrade pillow) ...
"%PY%" %PYSEL% -m pip install --user --upgrade pillow
if errorlevel 1 echo pip did not work - see the lines above.
echo.
echo Self-test with this Python:
"%PY%" %PYSEL% "%SELFTEST%"
if errorlevel 1 (echo   - the strip map can't use this Python yet.) else (echo   - the strip map can use this Python.)

:bundled
echo.
if exist "%BUNDLED%" (
    echo Self-test with the Python that comes with DCSCrew:
    "%BUNDLED%" "%SELFTEST%"
    if errorlevel 1 (echo   - that one does not work on this PC.) else (echo   - that one works; the strip map uses it first.)
) else (
    echo The Python that comes with DCSCrew is not there: %BUNDLED%
)
echo.
pause
exit /b 0

rem ---- sets PY (and PYSEL = -3 for the py launcher), or leaves PY empty
:findpy
set "PY="
set "PYSEL="
py -3 --version >nul 2>nul && (set "PY=py" & set "PYSEL=-3" & goto :eof)
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" (
    set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
    set "PYSEL=-3"
    goto :eof
)
if exist "%WINDIR%\py.exe" (
    set "PY=%WINDIR%\py.exe"
    set "PYSEL=-3"
    goto :eof
)
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    goto :eof
)
goto :eof
