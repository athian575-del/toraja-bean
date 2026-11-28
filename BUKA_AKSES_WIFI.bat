@echo off
setlocal
title COFFEE.CO - Buka Akses Wi-Fi / LAN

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
echo  [ COFFEE.CO ] MODE BUKA AKSES JARINGAN (WI-FI / LAN)
echo ======================================================================
echo.

:: 2. Aktifkan & sinkronkan Firewall Rules sesuai config\ports.json
powershell -NoProfile -Command ^
    "if (Get-NetFirewallRule -DisplayName 'CoffeeGL Frontend' -ErrorAction SilentlyContinue) { " ^
    "  Set-NetFirewallRule -DisplayName 'CoffeeGL Frontend' -Enabled True -LocalPort %FRONTEND_PORT% | Out-Null; " ^
    "} else { " ^
    "  New-NetFirewallRule -DisplayName 'CoffeeGL Frontend' -Direction Inbound -LocalPort %FRONTEND_PORT% -Protocol TCP -Action Allow | Out-Null; " ^
    "}; " ^
    "if (Get-NetFirewallRule -DisplayName 'CoffeeGL Backend' -ErrorAction SilentlyContinue) { " ^
    "  Set-NetFirewallRule -DisplayName 'CoffeeGL Backend' -Enabled True -LocalPort %BACKEND_PORT% | Out-Null; " ^
    "} else { " ^
    "  New-NetFirewallRule -DisplayName 'CoffeeGL Backend' -Direction Inbound -LocalPort %BACKEND_PORT% -Protocol TCP -Action Allow | Out-Null; " ^
    "}"

echo  [STATUS] Port %FRONTEND_PORT% (Frontend) dan Port %BACKEND_PORT% (Backend) DIBUKA.
echo           Perangkat lain (HP / Laptop) di jaringan Wi-Fi dapat mengakses.
echo ======================================================================
echo.

:: 3. Jalankan aplikasi jika belum berjalan
if not exist "coffee.lock" (
    echo  Menjalankan aplikasi COFFEE.CO...
    start "" run_coffee.pyw
) else (
    echo  Aplikasi sudah berjalan. Aturan firewall langsung aktif.
)

echo.
timeout /t 3 >nul
exit /b
