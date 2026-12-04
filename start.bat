@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Instagram Growth Analyst
if not exist data mkdir data
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopy
%PY% -m igrowth.wizard en
exit /b
:nopy
echo Python was not found. Opening the download page...
echo While installing, tick "Add python.exe to PATH", then double-click start.bat again.
start "" https://www.python.org/downloads/
pause
