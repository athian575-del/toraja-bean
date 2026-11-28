@echo off
echo ===================================================
echo [ COFFEE AUDIT ] - SAFE GIT RESTORE
echo ===================================================
cd /d "%~dp0\.."

echo 1. Membuka Kunci (Unlock)...
for /F "usebackq eol=# tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
    if exist "%%A" attrib -r "%%A"
)

echo 2. Menjalankan Git Restore pada file tracking...
git restore .

echo.
echo 3. Mengunci Kembali (Lock)...
for /F "usebackq eol=# tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
    if exist "%%A" attrib +r "%%A"
)

echo.
echo Selesai!
pause
