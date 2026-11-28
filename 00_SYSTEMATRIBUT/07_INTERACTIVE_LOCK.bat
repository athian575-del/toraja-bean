@echo off
setlocal enabledelayedexpansion
title Interactive Attribute Manager

cd /d "%~dp0\.."
set LIST_FILE=00_SYSTEMATRIBUT\frozen_list.txt
set SEARCH_TERM=

if not exist "%LIST_FILE%" (
    echo [ERROR] File %LIST_FILE% tidak ditemukan!
    pause
    exit /b
)

:MAIN_MENU
set SEARCH_TERM=
cls
echo ===================================================
echo [ COFFEE AUDIT ] - INTERACTIVE ATTRIBUTE MANAGER
echo ===================================================
echo.
echo Silakan Pilih Aksi:
echo [1] KUNCI (Lock / Read-Only) File Tertentu
echo [2] BUKA KUNCI (Unlock / Akses Edit) File Tertentu
echo [3] CEK STATUS (Lihat Kondisi Kunci)
echo [0] Keluar
echo.
set SEL_ACT=
set /p SEL_ACT="Masukkan pilihan aksi (0-3): "

if "%SEL_ACT%"=="0" exit /b
if "%SEL_ACT%"=="1" (
    set ATTR_CMD=+r
    set ATTR_LBL=MENGUNCI
    goto FILE_MENU
) else if "%SEL_ACT%"=="2" (
    set ATTR_CMD=-r
    set ATTR_LBL=MEMBUKA KUNCI
    goto FILE_MENU
) else if "%SEL_ACT%"=="3" (
    goto CHECK_STATUS
) else (
    goto MAIN_MENU
)

:CHECK_STATUS
cls
echo ===================================================
echo [ COFFEE AUDIT ] - STATUS KUNCI FILE (READ-ONLY)
echo ===================================================
echo.
set count=0
for /F "tokens=*" %%A in (%LIST_FILE%) do (
    set /a count+=1
    set "FPATH=%%A"
    if exist "!FPATH!" (
        for %%F in ("!FPATH!") do set "ATTR=%%~aF"
        if /i "!ATTR:~1,1!"=="r" (
            echo [!count!] [LOCKED]   %%A
        ) else (
            echo [!count!] [UNLOCKED] %%A
        )
    ) else (
        echo [!count!] [MISSING]  %%A
    )
)
echo.
echo ===================================================
pause
goto MAIN_MENU

:FILE_MENU
cls
echo ===================================================
echo AKSI SAAT INI: !ATTR_LBL!
echo ===================================================
echo.
set count=0
for /F "tokens=*" %%A in (%LIST_FILE%) do (
    set /a count+=1
    set "file[!count!]=%%A"
)

if not "!SEARCH_TERM!"=="" (
    echo HASIL PENCARIAN UNTUK: "!SEARCH_TERM!"
    echo ---------------------------------------------------
    set found=0
    for /L %%I in (1, 1, !count!) do (
        echo !file[%%I]! | findstr /I "!SEARCH_TERM!" >nul
        if !errorlevel! equ 0 (
            echo [%%I] !file[%%I]!
            set /a found+=1
        )
    )
    if !found!==0 echo Tidak ada file yang cocok.
    echo ---------------------------------------------------
    echo [B] Bersihkan Pencarian (Tampilkan Semua)
) else (
    echo DAFTAR SELURUH FILE:
    echo ---------------------------------------------------
    for /L %%I in (1, 1, !count!) do (
        echo [%%I] !file[%%I]!
    )
    echo ---------------------------------------------------
)

echo.
echo [A] Terapkan ke SEMUA File
echo [0] Kembali ke Menu Utama
echo.
set SEL=
set /p SEL="Ketik NOMOR, ATAU ketik KATA KUNCI untuk mencari file: "

if "%SEL%"=="" goto FILE_MENU
if "%SEL%"=="0" (
    set SEARCH_TERM=
    goto MAIN_MENU
)
if /i "%SEL%"=="A" (
    set SEARCH_TERM=
    echo.
    echo Mengeksekusi !ATTR_LBL! untuk SEMUA file...
    for /L %%I in (1, 1, !count!) do (
        echo Memproses: !file[%%I]!
        attrib !ATTR_CMD! "!file[%%I]!"
    )
    echo.
    echo Selesai!
    pause
    goto MAIN_MENU
)
if /i "%SEL%"=="B" (
    set SEARCH_TERM=
    goto FILE_MENU
)

:: Cek apakah input adalah angka valid
set "is_num=0"
for /f "delims=0123456789" %%a in ("%SEL%") do set is_num=1

if "!is_num!"=="0" (
    set "SELECTED_FILE=!file[%SEL%]!"
    if not "!SELECTED_FILE!"=="" (
        goto EXECUTE_ACTION
    )
)

:: Jika input bukan angka (atau angka tidak valid), gunakan sebagai KATA KUNCI pencarian
set SEARCH_TERM=%SEL%
goto FILE_MENU

:EXECUTE_ACTION
echo.
echo ---------------------------------------------------
echo Memproses !ATTR_LBL! pada:
echo !SELECTED_FILE!
attrib !ATTR_CMD! "!SELECTED_FILE!"
echo ---------------------------------------------------
echo Eksekusi Selesai!
pause
goto FILE_MENU
