@echo off
setlocal
title COFFEE.CO - Kunci Akses (Mode Aman WFC / Kafe / Wi-Fi Publik)

:: 1. Verifikasi hak Administrator
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Meminta hak Administrator Windows...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

set "BACKEND_PORT=8000"
set "FRONTEND_PORT=5173"
if exist "config\ports.json" (
    for /f "usebackq tokens=1,2 delims=," %%A in (`powershell -NoProfile -Command "$p = Get-Content 'config\ports.json' -Raw | ConvertFrom-Json; Write-Output \"$($p.backend_port),$($p.frontend_port)\""`) do (
        if not "%%A"=="" set "BACKEND_PORT=%%A"
        if not "%%B"=="" set "FRONTEND_PORT=%%B"
    )
)

echo ======================================================================
echo  [ COFFEE.CO ] MODE TUTUP AKSES JARINGAN (AMAN WFC / KAFE / PUBLIK)
echo ======================================================================
echo.

:: 2. Nonaktifkan Firewall Rules sesuai config\ports.json
powershell -NoProfile -Command ^
    "Disable-NetFirewallRule -DisplayName 'CoffeeGL Frontend' -ErrorAction SilentlyContinue; " ^
    "Disable-NetFirewallRule -DisplayName 'CoffeeGL Backend' -ErrorAction SilentlyContinue;"

echo  [STATUS] Port %FRONTEND_PORT% (Frontend) dan Port %BACKEND_PORT% (Backend) DITUTUP TOTAL.
echo           Laptop aman dari pemindaian perangkat lain di Wi-Fi kafe/publik.
echo           Aplikasi hanya bisa dibuka secara privat dari laptop ini sendiri.
echo ======================================================================
echo.

:: 3. Jalankan aplikasi jika belum berjalan
if not exist "coffee.lock" (
    echo  Menjalankan aplikasi COFFEE.CO...
    start "" run_coffee.pyw
) else (
    echo  Aplikasi sudah berjalan. Port berhasil dikunci seketika.
)

echo.
timeout /t 3 >nul
exit /b
