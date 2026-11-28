from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# core/numbering.py — Centralized entity code generation (D-110, RC24-v69)
# ─────────────────────────────────────────────────────────────────────────────
# ATURAN EMAS:
#   1. generate_kode() HANYA dipanggil di dalam transaksi (POST/PUT/Migration).
#   2. DILARANG memanggil generate_kode() di GET (Gunakan get_next_preview).
#   3. Assignment nomor final dilakukan saat DB Write, bukan Form Load.
#   4. Concurrency-safe: Menggunakan pola UPDATE ... SET current_sequence = current_sequence + 1.
# ─────────────────────────────────────────────────────────────────────────────

import os
import json
import logging
import re
from typing import Dict, Optional, Tuple
from datetime import datetime
from core.database.app_paths import BASE_DIR
from fastapi import HTTPException

_log = logging.getLogger(__name__)



# ── Constants ─────────────────────────────────────────────────────────────────

# Placeholder yang dikirim frontend jika ingin auto-number
AUTO_PLACEHOLDER = "[AUTO]"


# ── Default Prefix Cache ─────────────────────────────────────────────────────

_DEFAULT_PREFIX_MAP = None

def _load_default_prefix_map() -> dict:
    """Load dan cache peta default prefix dari config/numbering_defaults.json."""
    global _DEFAULT_PREFIX_MAP
    if _DEFAULT_PREFIX_MAP is None:
        try:
            path = os.path.join(BASE_DIR, 'config', 'numbering_defaults.json')
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            _DEFAULT_PREFIX_MAP = {e['entity_name']: e['prefix'] for e in data.get('entities', [])}
        except Exception:
            _log.error("Unhandled exception", exc_info=True)
            _DEFAULT_PREFIX_MAP = {}
    return _DEFAULT_PREFIX_MAP


# ── Internal Helpers ───────────────────────────────────────────────────────────

def _get_db_max_seq(c, table, col, prefix, date_part, period_type) -> int:
    """Mencari sequence tertinggi secara numerik di database untuk periode tertentu."""
    if period_type == 'none':
        # Global sequence (Master Data)
        pattern = f"{prefix}-%"
    else:
        # Transactional sequence (Daily/Monthly)
        pattern = f"{prefix}-{date_part}-%"

    # Scan seluruh record yang cocok dengan prefix/periode agar >50 dokumen/bulan tidak memicu tabrakan sequence.
    rows = c.execute(
        f"SELECT {col} FROM {table} WHERE {col} LIKE ?",
        (pattern,)
    ).fetchall()
    
    db_max = 0
    for r in rows:
        try:
            val = r[col]
            parts = val.split('-')
            # Format: PREFIX-DATE-SEQ atau PREFIX-NAMESEG-SEQ
            # Sequence selalu di bagian paling akhir
            if len(parts) >= 2:
                # Ambil digit numerik dari akhir string (mengabaikan inisial nama di master data)
                s = re.search(r'(\d+)$', parts[-1])
                if s:
                    seq_int = int(s.group(1))
                    if seq_int > db_max:
                        db_max = seq_int
        except (ValueError, IndexError):
            _log.warning(f"Format sequence tidak terbaca, dilewati saat hitung db_max: val={val!r}")
            continue
    return db_max


# ── Public API ─────────────────────────────────────────────────────────────────

def validate_prefix_is_configured(c, entity_name: str) -> None:
    """Guard: Tolak pembuatan dokumen jika prefix masih menggunakan nilai bawaan pabrik.
    Dipanggil di awal generate_kode() — satu titik penjaga untuk semua transaksi.
    Tidak dipanggil di GET endpoint manapun.
    """
    default_map = _load_default_prefix_map()
    default_prefix = default_map.get(entity_name)
    if not default_prefix:
        return  # Tidak ada default untuk entity ini, skip validasi

    rule = c.execute(
        "SELECT prefix FROM numbering_rules WHERE entity_name=? AND is_active=1",
        (entity_name,)
    ).fetchone()
    if not rule:
        return  # Belum ada rule — generate_kode() akan handle error ini

    if dict(rule)['prefix'] == default_prefix:
        raise HTTPException(
            400,
            f"Konfigurasi penomoran '{entity_name}' masih menggunakan prefix bawaan pabrik ('{default_prefix}'). "
            f"Harap ubah prefix di Settings \u2192 Penomoran sebelum membuat transaksi."
        )


def generate_kode(c, entity_name: str, nama: str = '', transaction_date: str = None) -> str:
    """Generate kode entitas berikutnya dengan logic fully dynamic dari database.
    Fungsi ini melakukan UPDATE ke numbering_rules secara atomik.
    """
    # 0. Guard: Tolak jika prefix masih bawaan pabrik
    validate_prefix_is_configured(c, entity_name)

    # 1. Ambil Rule dari DB (Single Source of Truth)
    rule = c.execute(
        "SELECT * FROM numbering_rules WHERE entity_name=? AND is_active=1",
        (entity_name,)
    ).fetchone()

    if not rule:
        raise HTTPException(400, f"Entity '{entity_name}' tidak terdaftar atau tidak aktif.")

    rule = dict(rule)
    prefix      = rule['prefix']
    period_type = rule['period_type'] # daily, monthly, none
    table       = rule['table_name']
    col         = rule['column_name']
    padding     = rule['sequence_padding']
    last_period = rule.get('last_period', '')

    # 2. Resolve Date Part
    date_part = ""
    if period_type != 'none':
        if not transaction_date:
            transaction_date = get_current_date_str()
        
        # Format YYMMDD (daily) atau YYMM (monthly)
        date_part = transaction_date.replace('-', '')[2:6] # YYMM
        if period_type == 'daily':
            date_part += transaction_date.replace('-', '')[6:8] # DD

    # 3. Handle Transactional Entities (Reset Periodik)
    if period_type != 'none':
        # A. Periode Sama: Increment atomik
        if date_part == last_period:
            c.execute(
                "UPDATE numbering_rules SET current_sequence = current_sequence + 1, updated_at=CURRENT_TIMESTAMP "
                "WHERE entity_name=?", (entity_name,)
            )
            new_seq = c.execute("SELECT current_sequence FROM numbering_rules WHERE entity_name=?", (entity_name,)).scalar()

            # Double-check ke tabel fisik sebagai pengaman extra (konsisten dengan master data)
            db_max = _get_db_max_seq(c, table, col, prefix, date_part, period_type)
            if db_max >= new_seq:
                new_seq = db_max + 1
                c.execute(
                    "UPDATE numbering_rules SET current_sequence=?, updated_at=CURRENT_TIMESTAMP WHERE entity_name=?",
                    (new_seq, entity_name)
                )
        
        # B. Periode Baru (atau Backdate): Scan DB untuk pengaman
        else:
            db_max = _get_db_max_seq(c, table, col, prefix, date_part, period_type)
            new_seq = db_max + 1
            
            # Jika periode baru (maju), update counter global agar tersinkronisasi
            if date_part > last_period:
                c.execute(
                    "UPDATE numbering_rules SET current_sequence = ?, last_period = ?, updated_at=CURRENT_TIMESTAMP "
                    "WHERE entity_name=?", (new_seq, date_part, entity_name)
                )
            # Jika backdate, jangan ganggu counter global, cukup return nomor hasil scan
            
        return f"{prefix}-{date_part}-{str(new_seq).zfill(padding)}"

    # 4. Handle Master Data Entities (Sequence Global + Name Segment)
    else:
        nama_clean = (nama or '').strip()
        if not nama_clean:
            # Fallback jika nama kosong tapi diminta generate (misal dari migration)
            name_seg = "XXX"
        else:
            # Generate Name Segment (3 huruf pertama yang alfabet)
            nama_alpha = re.sub(r'[^A-Za-z]', '', nama_clean).upper()
            name_seg = (nama_alpha + 'XXX')[:3]

        # Master data selalu increment atomik (tidak ada reset periodik)
        c.execute(
            "UPDATE numbering_rules SET current_sequence = current_sequence + 1, updated_at=CURRENT_TIMESTAMP "
            "WHERE entity_name=?", (entity_name,)
        )
        new_seq = c.execute("SELECT current_sequence FROM numbering_rules WHERE entity_name=?", (entity_name,)).scalar()

        # Double check ke tabel fisik sebagai pengaman extra
        db_max = _get_db_max_seq(c, table, col, prefix, "", "none")
        if db_max >= new_seq:
            new_seq = db_max + 1
            # Sync back ke rule
            c.execute("UPDATE numbering_rules SET current_sequence=? WHERE entity_name=?", (new_seq, entity_name))

        return f"{prefix}-{name_seg}{str(new_seq).zfill(padding)}"


def get_next_preview(c, entity_name: str, nama: str = '', transaction_date: str = None) -> str:
    """Preview kode berikutnya TANPA melakukan update/increment ke database."""
    rule = c.execute("SELECT * FROM numbering_rules WHERE entity_name=? AND is_active=1", (entity_name,)).fetchone()
    if not rule: return ""
    rule = dict(rule)
    
    prefix      = rule['prefix']
    period_type = rule['period_type']
    padding     = rule['sequence_padding']

    if period_type != 'none':
        if not transaction_date: transaction_date = get_current_date_str()
        date_part = transaction_date.replace('-', '')[2:6]
        if period_type == 'daily': date_part += transaction_date.replace('-', '')[6:8]
        
        if date_part == rule['last_period']:
            next_seq = rule['current_sequence'] + 1
        else:
            next_seq = _get_db_max_seq(c, rule['table_name'], rule['column_name'], prefix, date_part, period_type) + 1
        return f"{prefix}-{date_part}-{str(next_seq).zfill(padding)}"

    # Master Data
    nama_alpha = re.sub(r'[^A-Za-z]', '', (nama or '').strip()).upper()
    name_seg = (nama_alpha + 'XXX')[:3]
    return f"{prefix}-{name_seg}{str(rule['current_sequence']+1).zfill(padding)}"


def get_all_rules(c) -> list:
    """Kembalikan semua numbering rules."""
    rows = c.execute("SELECT * FROM numbering_rules ORDER BY entity_name").fetchall()
    return [dict(r) for r in rows]


def get_valid_entities(c) -> set:
    """Ambil semua entity_name yang terdaftar di database."""
    rows = c.execute("SELECT entity_name FROM numbering_rules WHERE is_active=1").fetchall()
    return {r['entity_name'] for r in rows}


def validate_kode_format(c, entity_name: str, kode: str) -> bool:
    """Relaksasi validasi: Cukup cek apakah prefix sesuai (D-110, RC24-v69)."""
    if not kode: return True
    rule = c.execute("SELECT prefix FROM numbering_rules WHERE entity_name=?", (entity_name,)).fetchone()
    if not rule: return True # Jika tidak ada rule, anggap valid (bebas)
    prefix = dict(rule)['prefix']
    return str(kode).upper().startswith(prefix.upper())
