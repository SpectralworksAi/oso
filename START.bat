@echo off
setlocal
title OSO Public v1.9.1
echo %~dp0 | find "!" >nul
if not errorlevel 1 goto badpath
where py >nul 2>nul
if not errorlevel 1 goto havepy
where python >nul 2>nul
if not errorlevel 1 goto havepython
goto nopython
:havepy
start "" py "%~dp0splash.py"
exit /b 0
:havepython
start "" python "%~dp0splash.py"
exit /b 0
:badpath
echo STOP. Move the whole OSO folder to your Desktop. Nothing was changed.
pause
exit /b 1
:nopython
echo STOP. Install Python 3.11 or newer from python.org and tick Add Python to PATH.
pause
exit /b 1
