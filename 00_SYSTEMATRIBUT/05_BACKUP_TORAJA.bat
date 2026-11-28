@echo off
setlocal enabledelayedexpansion

title TORAJA BEAN - Backup Aman ke GitHub (athian575-del/toraja-bean)
cd /d "%~dp0\.."

set "TARGET_REMOTE=https://github.com/athian575-del/toraja-bean.git"
set "GIT_USER=athian575-del"
set "GIT_EMAIL=athian575@gmail.com"

echo ======================================================================
echo   [ TORAJA BEAN ] BACKUP AMAN KE GITHUB: athian575-del/toraja-bean
echo   Target: %TARGET_REMOTE%
echo ======================================================================
echo.

set "CURRENT_REMOTE="
for /f "delims=" %%R in ('git remote get-url origin 2^>nul') do set "CURRENT_REMOTE=%%R"
if "!CURRENT_REMOTE!"=="" (
    git remote add origin "%TARGET_REMOTE%"
) else if /i not "!CURRENT_REMOTE!"=="%TARGET_REMOTE%" (
    git remote set-url origin "%TARGET_REMOTE%"
)

git config --local user.name "%GIT_USER%"
git config --local user.email "%GIT_EMAIL%"

for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
if defined DT (
    set "DEFAULT_MSG=backup: !DT:~0,4!-!DT:~4,2!-!DT:~6,2! !DT:~8,2!:!DT:~10,2!"
) else (
    set "DEFAULT_MSG=backup: update kode TORAJA BEAN"
)

set "COMMIT_MSG="
set /p COMMIT_MSG="Catatan backup (Enter = '!DEFAULT_MSG!'): "
if "!COMMIT_MSG!"=="" set "COMMIT_MSG=!DEFAULT_MSG!"

echo.
echo [1/4] Membuka kunci file frozen sementara...
if exist "00_SYSTEMATRIBUT\frozen_list.txt" (
    for /F "usebackq tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
        set "LINE=%%A"
        if not "!LINE!"=="" if not "!LINE:~0,1!"=="#" (
            if exist "!LINE!" attrib -r "!LINE!"
        )
    )
)

echo [2/4] Menambahkan perubahan...
git add -A
if errorlevel 1 (
    set "ERR_CODE=1"
    goto :RELOCK
)

echo [3/4] Membuat commit...
git diff --cached --quiet
if %errorlevel% equ 0 (
    echo       Tidak ada perubahan baru untuk di-commit. Tetap cek push ke GitHub...
) else (
    git commit -m "!COMMIT_MSG!"
    if errorlevel 1 (
        set "ERR_CODE=1"
        goto :RELOCK
    )
)

for /f "delims=" %%B in ('git branch --show-current 2^>nul') do set "CUR_BRANCH=%%B"
if "!CUR_BRANCH!"=="" set "CUR_BRANCH=main"

echo [4/4] Mengunggah ke GitHub (%TARGET_REMOTE% branch !CUR_BRANCH!)...
git push -u origin "!CUR_BRANCH!"
set "ERR_CODE=%errorlevel%"

:RELOCK
echo.
echo [*] Mengunci kembali file frozen...
if exist "00_SYSTEMATRIBUT\frozen_list.txt" (
    for /F "usebackq tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
        set "LINE=%%A"
        if not "!LINE!"=="" if not "!LINE:~0,1!"=="#" (
            if exist "!LINE!" attrib +r "!LINE!"
        )
    )
)

echo.
if "%ERR_CODE%"=="0" (
    echo   [SUKSES] Backup berhasil terkirim ke athian575-del/toraja-bean!
) else (
    echo   [GAGAL] Backup ke GitHub gagal (kode error: %ERR_CODE%). File frozen tetap terkunci aman.
)
pause
exit /b %ERR_CODE%