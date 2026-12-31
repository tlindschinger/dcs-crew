@echo off
rem DCSCrew v1.58: makes sure autoexec.cfg lets the DCSCrew mission bridge in. It needs
rem     "userhooks" in net.allow_unsafe_api   and   "server" in net.allow_dostring_in
rem (DCS 2.9.18 and later: both are lists, for example
rem     net.allow_unsafe_api = { "userhooks", }
rem     net.allow_dostring_in = { "server", } )
rem They give F10 map marks, signal flares, DF beacons and hit calls in single player and as host.
rem The work is done by Common\Tools\setup_autoexec.py with the Python that comes with DCSCrew
rem (Python\ next to this file; else an installed Python 3). It backs up autoexec.cfg first,
rem adds only what is missing and changes nothing else. Safe to run twice.
rem Run it with a double-click; no admin rights needed. Restart DCS afterwards.
setlocal EnableExtensions
title Set up autoexec.cfg for DCSCrew
set "HERE=%~dp0"
set "SCRIPT=%HERE%Common\Tools\setup_autoexec.py"
echo.
echo DCSCrew: autoexec.cfg for the mission bridge
echo =============================================
echo.
if not exist "%SCRIPT%" (
    echo %SCRIPT% is missing - download DCSCrew again.
    goto manual
)
set "PY=%HERE%Python\python.exe"
if exist "%PY%" (
    "%PY%" -I -B "%SCRIPT%" --from "%HERE%."
    if not errorlevel 1 goto end
    echo The Python that comes with DCSCrew did not work - trying an installed Python.
)
py -3 --version >nul 2>nul
if errorlevel 1 goto manual
py -3 -I -B "%SCRIPT%" --from "%HERE%."
if not errorlevel 1 goto end

:manual
echo.
echo autoexec.cfg was not changed. Add these lines yourself at the end of
echo Saved Games\DCS\Config\autoexec.cfg (make the file if it is missing):
echo.
echo     if not net then net = {} end
echo     if type(net.allow_unsafe_api) ~= "table" then net.allow_unsafe_api = {} end
echo     table.insert(net.allow_unsafe_api, "userhooks")
echo     if type(net.allow_dostring_in) ~= "table" then net.allow_dostring_in = {} end
echo     table.insert(net.allow_dostring_in, "server")

:end
echo.
echo Press a key to close this window.
pause >nul
endlocal
exit /b
