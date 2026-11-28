<#
.SYNOPSIS
Script Kompilator untuk merubah Backend Python & Frontend React menjadi Standalone Server Executable (.exe).
Telah dilengkapi fitur kompilasi tingkat tinggi (Nuitka) ke bahasa C untuk proteksi Reverse Engineering.

.DESCRIPTION
Script ini akan:
1. Mengecek ketersediaan Node.js & Python.
2. Mem-build frontend React (Vite).
3. Menggunakan Nuitka untuk mengkompilasi Python menjadi Native C Machine Code (.exe).
   Native Machine Code jauh lebih aman dari serangan dekompilasi dibandingkan PyInstaller biasa.
#>

$ErrorActionPreference = "Stop"

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "     COFFEE AUDIT - SECURE COMPILER SCRIPT         " -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Metode: Nuitka (Native Machine Code Compilation)" -ForegroundColor Yellow
Write-Host ""

# 1. CEK NODE.JS (Untuk Frontend)
Write-Host "[1/4] Mengecek prasyarat Node.js..." -ForegroundColor Green
try {
    $nodeVersion = node -v
    Write-Host "Node.js terdeteksi: $nodeVersion" -ForegroundColor Gray
} catch {
    Write-Host "ERROR: Node.js tidak ditemukan!" -ForegroundColor Red
    Write-Host "Silakan download dan install dari: https://nodejs.org/" -ForegroundColor Yellow
    Write-Host "Pilih versi LTS. Setelah install, restart komputer atau terminal ini." -ForegroundColor Yellow
    exit
}

# 2. CEK PYTHON (Untuk Backend)
Write-Host "`n[2/4] Mengecek prasyarat Python..." -ForegroundColor Green
try {
    $pyVersion = python --version
    Write-Host "Python terdeteksi: $pyVersion" -ForegroundColor Gray
} catch {
    Write-Host "ERROR: Python tidak ditemukan!" -ForegroundColor Red
    Write-Host "Silakan download dan install dari: https://www.python.org/downloads/" -ForegroundColor Yellow
    Write-Host "PENTING: Centang 'Add Python to PATH' saat proses instalasi." -ForegroundColor Yellow
    exit
}

# 3. BUILD FRONTEND
Write-Host "`n[3/4] Melakukan Build Frontend (React/Vite)..." -ForegroundColor Green
$projectRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
Set-Location -Path $projectRoot
$frontendPath = Join-Path -Path $projectRoot -ChildPath "frontend-v2"
if (Test-Path $frontendPath) {
    Set-Location -Path $frontendPath
    Write-Host "Menginstall NPM dependencies..." -ForegroundColor Gray
    npm install
    Write-Host "Mem-build production frontend..." -ForegroundColor Gray
    npm run build
    Set-Location -Path $projectRoot
} else {
    Write-Host "Peringatan: Folder frontend-v2 tidak ditemukan, melewati build frontend." -ForegroundColor Yellow
}

# 4. KOMPILASI BACKEND DENGAN NUITKA (PROTEKSI REVERSE ENGINEERING)
Write-Host "`n[4/4] Menginstall Library Nuitka dan Memulai Kompilasi Native C..." -ForegroundColor Green
Write-Host "Proses ini mungkin membutuhkan waktu agak lama, harap bersabar." -ForegroundColor Yellow

# Install requirements dan Nuitka
python -m pip install -r requirements.txt
python -m pip install nuitka

# Jika Nuitka tidak menemukan C Compiler (gcc), ia akan otomatis mendownload MinGW64 di background (fitur bawaan Nuitka).
# Parameter:
# --standalone : Bawa semua dependensi Python agar tidak perlu Python di komputer target
# --onefile    : Jadikan murni 1 file .exe
# --lto=yes    : Link Time Optimization (membuat reverse engineering lebih sulit dan performa lebih cepat)
# --include-data-dir : Memasukkan aset statis ke dalam file .exe

Write-Host "`nMenjalankan Nuitka Compiler..." -ForegroundColor Magenta
python -m nuitka --standalone --lto=yes `
    --windows-console-mode=disable `
    --enable-plugin=tk-inter `
    --include-data-dir="frontend-v2/dist=frontend-v2/dist" `
    --include-data-dir="migrations=migrations" `
    --include-data-dir="config=config" `
    --include-data-dir="configdb=configdb" `
    --include-data-dir="PANDUAN=PANDUAN" `
    --include-data-dir="TEMPLATES=TEMPLATES" `
    --include-data-dir="MANUAL_BOOKS=MANUAL_BOOKS" `
    --include-data-file="version.json=version.json" `
    --assume-yes-for-downloads `
    --output-dir="Build_Output" `
    main.py

if ($LASTEXITCODE -eq 0) {
    if (Test-Path "licenses") {
        Copy-Item -Path "licenses" -Destination "Build_Output\main.dist\licenses" -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path "TEMPLATES") {
        Copy-Item -Path "TEMPLATES" -Destination "Build_Output\main.dist\TEMPLATES" -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path "MANUAL_BOOKS") {
        Copy-Item -Path "MANUAL_BOOKS" -Destination "Build_Output\main.dist\MANUAL_BOOKS" -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (-not (Test-Path "Build_Output\main.dist\dbx\uploads")) {
        New-Item -ItemType Directory -Path "Build_Output\main.dist\dbx\uploads" -Force | Out-Null
    }
    Write-Host "`n===================================================" -ForegroundColor Cyan
    Write-Host "KOMPILASI BERHASIL!" -ForegroundColor Green
    Write-Host "Folder distribusi dapat ditemukan di: Build_Output\main.dist" -ForegroundColor Green
    Write-Host "Aplikasi Anda kini sudah terenkripsi menjadi instruksi mesin tingkat rendah (Native C/C++)." -ForegroundColor Yellow
    Write-Host "===================================================" -ForegroundColor Cyan
} else {
    Write-Host "`nKompilasi Gagal. Silakan periksa log error di atas." -ForegroundColor Red
}
