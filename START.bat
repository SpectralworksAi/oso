@echo off
setlocal
title OSO Public v0.1.0
echo OSO Public v0.1.0
echo 10 percent - checking the folder path
echo %~dp0 | find "!" >nul
if not errorlevel 1 goto badpath
echo 25 percent - checking Python
where py >nul 2>nul
if not errorlevel 1 goto havepy
where python >nul 2>nul
if not errorlevel 1 goto havepython
goto nopython
:havepy
set PY=py
goto checkfiles
:havepython
set PY=python
goto checkfiles
:checkfiles
echo 45 percent - checking program files
if not exist "%~dp0oso_server.py" goto missing
if not exist "%~dp0oso.html" goto missing
if not exist "%~dp0train_model.py" goto missing
if not exist "%~dp0merge_gguf.py" goto missing
if not exist "%~dp0sample-pairs.jsonl" goto missing
echo 65 percent - making your data folder
if not exist "%~dp0oso-data" mkdir "%~dp0oso-data"
echo 85 percent - starting OSO on this computer only
start "OSO Public" /min %PY% "%~dp0oso_server.py"
timeout /t 2 /nobreak >nul
echo 100 percent - opening your browser
start "" "http://127.0.0.1:8795"
echo OSO is open in your browser. This window will close by itself.
timeout /t 2 /nobreak >nul
exit /b 0
:badpath
echo STOP. This folder path has an exclamation mark in it.
echo Move the whole OSO folder to your Desktop, then double-click START again.
echo Nothing was changed.
pause
exit /b 1
:nopython
echo STOP. Python was not found on this computer.
echo Install Python 3.11 or newer from python.org and tick Add Python to PATH.
echo Then double-click START again. Nothing was changed.
pause
exit /b 1
:missing
echo STOP. A program file is missing from this folder.
echo Unzip the whole download again into a new folder, then double-click START.
echo Nothing was changed.
pause
exit /b 1
