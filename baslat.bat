@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Instagram Buyume Analizi
if not exist data mkdir data
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopy
%PY% -m igrowth.wizard tr
exit /b
:nopy
echo Python bulunamadi. Indirme sayfasi aciliyor...
echo Kurarken "Add python.exe to PATH" kutusunu isaretleyin, sonra baslat.bat dosyasina tekrar cift tiklayin.
start "" https://www.python.org/downloads/
pause
