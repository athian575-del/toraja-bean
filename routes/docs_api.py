"""
routes/docs_api.py - Read-Only API Documentation & In-App User Guide
Menyajikan daftar dan isi 3 Dokumen Fondasi serta 12 Bab Panduan Pemakai Sistem.
100% Read-Only, ZERO Database Touch, ZERO Logic Mutation.
"""

import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from core.database import BASE_DIR
from core.version import FULL_IDENTITY, DISPLAY_VERSION, DBV

router = APIRouter(prefix="/api/docs", tags=["Documentation"])

DOCS_DIR = os.path.join(BASE_DIR, "FUNDAMENTAL dan SYSTEM")
USER_GUIDE_DIR = os.path.join(DOCS_DIR, "USER_GUIDE")

DOCS_REGISTRY = [
    # ── 3 DOKUMEN FONDASI UTAMA ────────────────────────────────────────────────
    {
        "id": "fondasi-00",
        "category": "FONDASI",
        "code": "DOC-00",
        "title": "Doktrin & Metodologi Rekonstruksi Sistem",
        "subtitle": "Doktrin akuntansi zero-sum, metodologi task-by-task, persona baku PT Bangun Prima Mandiri.",
        "icon": "⚖️",
        "badge": "Doktrin Akuntansi",
        "filename": "00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md",
        "path": os.path.join(DOCS_DIR, "00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md"),
    },
    {
        "id": "fondasi-01",
        "category": "FONDASI",
        "code": "DOC-01",
        "title": "Blueprint Kapabilitas & Arsitektur Sistem",
        "subtitle": "Peta arsitektur 10 domain bisnis, skema fisik tabel, rute frontend, dan arsitektur database.",
        "icon": "📐",
        "badge": "Arsitektur Sistem",
        "filename": "01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md",
        "path": os.path.join(DOCS_DIR, "01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md"),
    },
    {
        "id": "fondasi-02",
        "category": "FONDASI",
        "code": "DOC-02",
        "title": "Audit Teknis Kepatuhan PSAK & Logika Sistem",
        "subtitle": "Lembar audit kepatuhan PSAK 1, 14, 16, 72, dan prinsip zero-sum GL pada sistem riil.",
        "icon": "🛡️",
        "badge": "Audit Kepatuhan",
        "filename": "02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md",
        "path": os.path.join(DOCS_DIR, "02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md"),
    },
    # ── 12 BAB USER GUIDE (SOP OPERASIONAL LENGKAP) ───────────────────────────
    {
        "id": "bab-01",
        "category": "SIKLUS AWAL",
        "code": "BAB-01",
        "title": "Setup Identitas Node & Pengaturan Global",
        "subtitle": "Aktivasi entitas pusat (Node #10000), kunci desimal sen, dan nomor urut dokumen transaksi.",
        "icon": "🌐",
        "badge": "SOP Master",
        "filename": "BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md"),
    },
    {
        "id": "bab-02",
        "category": "SIKLUS AWAL",
        "code": "BAB-02",
        "title": "Bagan Akun (COA) & Kas / Bank",
        "subtitle": "Klasifikasi 5 kelompok akun universal, akun kontra, saldo normal, dan kas/bank awal Rp 500 Juta.",
        "icon": "🏦",
        "badge": "COA & Kas",
        "filename": "BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md"),
    },
    {
        "id": "bab-03",
        "category": "SIKLUS AWAL",
        "code": "BAB-03",
        "title": "Master Mitra Bisnis & Proyek (Pusat Biaya)",
        "subtitle": "Registrasi vendor material, klien pemilik proyek, penetapan TOP, limit piutang, dan cost center.",
        "icon": "🤝",
        "badge": "Mitra & Proyek",
        "filename": "BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md"),
    },
    {
        "id": "bab-04",
        "category": "LOGISTIK & SDM",
        "code": "BAB-04",
        "title": "Master Gudang, Kategori & Barang (PSAK 14)",
        "subtitle": "Katalog bahan material, valuasi Perpetual Moving Average, COA HPP, dan mekanisme Ghost Movement.",
        "icon": "📦",
        "badge": "PSAK 14",
        "filename": "BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md"),
    },
    {
        "id": "bab-05",
        "category": "LOGISTIK & SDM",
        "code": "BAB-05",
        "title": "Ketenagakerjaan & Regu Mandor (TER PPh 21)",
        "subtitle": "Data pekerja, regu mandor tukang, tarif upah harian, TER PPh 21, dan kasbon floating balance.",
        "icon": "👷",
        "badge": "Ketenagakerjaan",
        "filename": "BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md"),
    },
    {
        "id": "bab-06",
        "category": "LOGISTIK & SDM",
        "code": "BAB-06",
        "title": "Perencanaan RAB & Analisis Harga Satuan (AHS)",
        "subtitle": "Penyusunan anggaran biaya proyek Rp 1,5 Miliar, hierarki WBS, koefisien AHS, dan approval direksi.",
        "icon": "📊",
        "badge": "Anggaran RAB",
        "filename": "BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md"),
    },
    {
        "id": "bab-07",
        "category": "TRANSAKSI",
        "code": "BAB-07",
        "title": "Pengadaan Material & Hutang Usaha (P2P)",
        "subtitle": "Penerbitan PO 1.000 sak semen, faktur pembelian Rp 107 Juta, PPN 11%, PPh 23 2%, dan pelunasan kas/bank.",
        "icon": "🛍️",
        "badge": "Procure-to-Pay",
        "filename": "BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md"),
    },
    {
        "id": "bab-08",
        "category": "TRANSAKSI",
        "code": "BAB-08",
        "title": "Penggajian & Upah Borongan Mandor (H2P)",
        "subtitle": "Pencairan kasbon Rp 10 Juta, rekap presensi opname fisik, slip upah borongan Rp 75 Juta, dan potong kasbon.",
        "icon": "💼",
        "badge": "Hire-to-Pay",
        "filename": "BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md"),
    },
    {
        "id": "bab-09",
        "category": "TRANSAKSI",
        "code": "BAB-09",
        "title": "Termin Proyek, DP & Piutang (O2C / PSAK 72)",
        "subtitle": "Uang muka DP Rp 100 Juta (liabilitas kontrak), penagihan Termin I BAP 30% Rp 450 Juta, retensi 5%, & pelunasan.",
        "icon": "🏗️",
        "badge": "Order-to-Cash",
        "filename": "BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md"),
    },
    {
        "id": "bab-10",
        "category": "TRANSAKSI",
        "code": "BAB-10",
        "title": "Kas Kecil Imprest & Rekonsiliasi Bank",
        "subtitle": "Dana imprest Rp 10 Juta, belanja bahan pembantu Rp 8,36 Juta, penggantian kasir, dan rekonsiliasi CSV.",
        "icon": "🧾",
        "badge": "Kas & Bank",
        "filename": "BAB-10_KAS_BANK_DAN_REKONSILIASI.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-10_KAS_BANK_DAN_REKONSILIASI.md"),
    },
    {
        "id": "bab-11",
        "category": "FINANSIAL & LAPORAN",
        "code": "BAB-11",
        "title": "Aset Tetap & Penyusutan Garis Lurus (PSAK 16)",
        "subtitle": "Kapitalisasi mesin molen Rp 150 Juta, depresiasi 5 tahun (Rp 30 Juta/tahun), dan akrual beban kantor.",
        "icon": "🚜",
        "badge": "PSAK 16",
        "filename": "BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md"),
    },
    {
        "id": "bab-12",
        "category": "FINANSIAL & LAPORAN",
        "code": "BAB-12",
        "title": "Tutup Buku Tahunan & 4 Laporan Keuangan (R2R)",
        "subtitle": "Period Lock 12 bulan, Dual-Approval F07 direktur, Neraca Seimbang Rp 722.940.000, & Laba Rp 223.640.000.",
        "icon": "📈",
        "badge": "Record-to-Report",
        "filename": "BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md",
        "path": os.path.join(USER_GUIDE_DIR, "BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md"),
    },
]

@router.get("/user-guide")
def get_user_guide_index():
    """Mengembalikan daftar indeks 15 dokumen panduan dan fondasi sistem."""
    return JSONResponse({
        "success": True,
        "total": len(DOCS_REGISTRY),
        "persona": "PT Bangun Prima Mandiri",
        "system_version": f"{FULL_IDENTITY} ({DISPLAY_VERSION} / {DBV})",
        "data": [
            {
                "id": doc["id"],
                "category": doc["category"],
                "code": doc["code"],
                "title": doc["title"],
                "subtitle": doc["subtitle"],
                "icon": doc["icon"],
                "badge": doc["badge"],
                "filename": doc["filename"],
            }
            for doc in DOCS_REGISTRY
        ]
    })

@router.get("/user-guide/{doc_id}")
def get_user_guide_content(doc_id: str):
    """Membaca isi markdown dokumen panduan secara aman dan terisolasi."""
    matched = next((d for d in DOCS_REGISTRY if d["id"] == doc_id), None)
    if not matched:
        raise HTTPException(status_code=404, detail=f"Dokumen dengan ID '{doc_id}' tidak ditemukan.")
    
    file_path = matched["path"]
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Berkas fisik '{matched['filename']}' tidak ditemukan di disk.")
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal membaca dokumen: {str(e)}")
    
    return JSONResponse({
        "success": True,
        "id": matched["id"],
        "category": matched["category"],
        "code": matched["code"],
        "title": matched["title"],
        "subtitle": matched["subtitle"],
        "icon": matched["icon"],
        "badge": matched["badge"],
        "filename": matched["filename"],
        "content": content
    })

@router.get("/user-guide/pdf/download")
def download_compiled_user_guide():
    """Mengunduh berkas master buku panduan PDF hasil kompilasi WeasyPrint."""
    pdf_path = os.path.join(BASE_DIR, "docs", "BUKU_PANDUAN_PEMAKAI_DAN_SOP_COFFEECO_GL.pdf")
    if os.path.exists(pdf_path):
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename="BUKU_PANDUAN_PEMAKAI_DAN_SOP_COFFEECO_GL.pdf"
        )
    html_path = os.path.join(BASE_DIR, "docs", "BUKU_PANDUAN_PEMAKAI_DAN_SOP_COFFEECO_GL.html")
    if os.path.exists(html_path):
        return FileResponse(
            html_path,
            media_type="text/html",
            filename="BUKU_PANDUAN_PEMAKAI_DAN_SOP_COFFEECO_GL.html"
        )
    raise HTTPException(status_code=404, detail="Berkas buku panduan belum dikompilasi.")

