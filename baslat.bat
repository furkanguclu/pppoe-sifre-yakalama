@echo off
chcp 65001 >nul
title PPPoE Sifre Yakalama

rem --- Yonetici degilse kendini yonetici olarak yeniden baslat ---
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Yonetici izni isteniyor, cikan pencerede EVET de...
    powershell -Command "Start-Process -Verb RunAs -FilePath '%~f0'"
    exit /b
)

cd /d "%~dp0"
echo.

rem --- Python'u bul (once py launcher, sonra python) ---
where py >nul 2>&1
if %errorlevel%==0 (
    py "%~dp0pppoe_capture.py"
    goto son
)
where python >nul 2>&1
if %errorlevel%==0 (
    python "%~dp0pppoe_capture.py"
    goto son
)

echo ============================================================
echo  Python bulunamadi!
echo  Once Python kur: https://www.python.org/downloads/
echo  Kurulumda "Add Python to PATH" kutusunu ISARETLE.
echo  Sonra:  python -m pip install scapy rich
echo ============================================================

:son
echo.
pause
