@echo off
echo ===================================================
echo [ COFFEE AUDIT ] - MEMBUKA KUNCI (MODE EDIT MANUAL)
echo ===================================================
cd /d "%~dp0\.."

echo Membuka gembok Read-Only...
for /F "usebackq eol=# tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
    if exist "%%A" (
        echo Membuka Akses Edit: %%A
        attrib -r "%%A"
    )
)

echo.
echo ===================================================
echo STATUS: TERBUKA (UNLOCKED)
echo Seluruh file FROZEN sekarang BISA DIEDIT secara manual.
echo.
echo PERINGATAN:
echo JANGAN LUPA menjalankan kembali "01_LOCK_AI.bat"
echo setelah Anda selesai melakukan perubahan!
echo ===================================================
pause
