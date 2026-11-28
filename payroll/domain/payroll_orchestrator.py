# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
"""
payroll/domain/payroll_orchestrator.py
DBV-71 Fase A — Koordinator seluruh calculator domain (shadow mode).

Digunakan HANYA oleh test suite pada Fase A.
Service (gaji_service, upah_service, gaji_mingguan_service) TIDAK diubah.
Integrasi ke service: Fase B (persetujuan terpisah).
"""

from __future__ import annotations
from decimal import Decimal
from typing import Optional
import hashlib
import json

from payroll.domain.bpjs_calculator import calculate_bpjs
from payroll.domain.pph21_calculator import calculate_pph21


def _build_bpjs_hash(payload: dict) -> str:
    """SHA-256 canonical hash untuk BPJS input. Keys diurutkan alphabetical."""
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _build_pph21_hash(payload: dict) -> str:
    """SHA-256 canonical hash untuk PPh 21 input. Keys diurutkan alphabetical."""
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


# [OVERRIDE FROZEN FUNCTION: calculate_all — T-04 K-07 Skip PPh 21 saat Non-Pemotong]
def calculate_all(
    c,
    *,
    # Identity
    person_kode: str,
    jenis_pegawai: str,
    source_type: str,
    tanggal: str,
    # BPJS flags
    ikut_bpjs_kes: int,
    ikut_bpjs_tk: int,
    kelas_risiko_jkk: str,
    # PPh 21
    status_ptkp: str,
    npwp_ada: int,
    masa_terakhir: bool = False,
    jumlah_hari_pajak: Decimal | int | float = Decimal("0"),
    hitung_pph21: bool = True,
    # Bruto
    bruto_bpjs_sen: int = 0,
    bruto_pph_sen: int = 0,
    # MTD/YTD akumulasi (sebelum slip ini)
    mtd_bruto_bpjs_before_sen: int = 0,
    mtd_bruto_pph_before_sen: int = 0,
    mtd_tax_paid_before_sen: int = 0,
    ytd_bruto_before_sen: int = 0,
    ytd_tax_paid_before_sen: int = 0,
    # Untuk rekonsiliasi
    bpjs_ee_setahun_sen: int = 0,
    masa_pajak_count: int = 12,
) -> dict:
    """
    Hitung BPJS + PPh 21 dan kembalikan seluruh output statutory.

    Returns
    -------
    dict:
        bpjs: dict (output calculate_bpjs)
        pph21: dict (output calculate_pph21)
        bpjs_input_hash: str
        pph21_input_hash: str
    """
    if int(bruto_bpjs_sen or 0) < 0:
        raise ValueError("bruto_bpjs_sen tidak boleh bernilai negatif.")
    if int(bruto_pph_sen or 0) < 0:
        raise ValueError("bruto_pph_sen tidak boleh bernilai negatif.")

    # ── Hash payload (canonical, alphabetical keys) ───────────────────────────
    bpjs_hash_payload = {
        "bruto_bpjs_sen":        bruto_bpjs_sen,
        "hash_version":          "bpjs_v1",
        "ikut_bpjs_kes":         ikut_bpjs_kes,
        "ikut_bpjs_tk":          ikut_bpjs_tk,
        "kelas_risiko_jkk":      kelas_risiko_jkk,
        "mtd_bruto_before_sen":  mtd_bruto_bpjs_before_sen,
        "person_kode":           person_kode,
        "source_type":           source_type,
        "tanggal":               tanggal,
    }
    bpjs_result  = calculate_bpjs(
        c,
        bruto_bpjs_sen=bruto_bpjs_sen,
        ikut_bpjs_kes=ikut_bpjs_kes,
        ikut_bpjs_tk=ikut_bpjs_tk,
        kelas_risiko_jkk=kelas_risiko_jkk,
        tanggal=tanggal,
        mtd_bruto_before_sen=mtd_bruto_bpjs_before_sen,
    )

    # [PMK 168/2023] Premi asuransi pemberi kerja penambah Bruto PPh 21:
    premi_er_pph_sen = (
        bpjs_result.get("pot_bpjs_kes_er_sen", 0) +
        bpjs_result.get("pot_bpjs_tk_jkk_er_sen", 0) +
        bpjs_result.get("pot_bpjs_tk_jkm_er_sen", 0)
    )
    final_bruto_pph_sen = bruto_pph_sen + premi_er_pph_sen
    hari_pajak_dec = Decimal(str(0 if jumlah_hari_pajak is None else jumlah_hari_pajak))
    hari_pajak_str = format(hari_pajak_dec, "f")
    if "." in hari_pajak_str:
        hari_pajak_str = hari_pajak_str.rstrip("0").rstrip(".") or "0"
    effective_bpjs_ee_setahun_sen = (
        bpjs_ee_setahun_sen
        + bpjs_result.get("pot_bpjs_tk_jht_sen", 0)
        + bpjs_result.get("pot_bpjs_tk_jp_sen", 0)
    )

    pph21_hash_payload = {
        "bruto_pph_sen":         final_bruto_pph_sen,
        "hash_version":          "pph21_v1",
        "hari_kerja":            hari_pajak_str,
        "jenis_pegawai":         jenis_pegawai,
        "jumlah_hari_pajak":     hari_pajak_str,
        "npwp_ada":              npwp_ada,
        "person_kode":           person_kode,
        "source_type":           source_type,
        "status_ptkp":           status_ptkp,
        "tanggal":               tanggal,
        "masa_terakhir":         bool(masa_terakhir),
        "mtd_bruto_before_sen":  mtd_bruto_pph_before_sen,
        "mtd_tax_paid_before_sen": mtd_tax_paid_before_sen,
        "ytd_bruto_before_sen":  ytd_bruto_before_sen,
        "ytd_tax_paid_before_sen": ytd_tax_paid_before_sen,
        "bpjs_ee_setahun_sen":   effective_bpjs_ee_setahun_sen,
    }

    if hitung_pph21:
        pph21_result = calculate_pph21(
            c,
            jenis_pegawai=jenis_pegawai,
            source_type=source_type,
            bruto_pph_sen=final_bruto_pph_sen,
            status_ptkp=status_ptkp,
            npwp_ada=npwp_ada,
            tanggal=tanggal,
            masa_terakhir=masa_terakhir,
            jumlah_hari_pajak=hari_pajak_dec,
            ytd_bruto_before_sen=ytd_bruto_before_sen,
            ytd_tax_paid_before_sen=ytd_tax_paid_before_sen,
            mtd_bruto_before_sen=mtd_bruto_pph_before_sen,
            mtd_tax_paid_before_sen=mtd_tax_paid_before_sen,
            bpjs_ee_setahun_sen=effective_bpjs_ee_setahun_sen,
            masa_pajak_count=masa_pajak_count,
        )
    else:
        # Non-Pemotong PPh 21: lewati calculate_pph21 & _get_ptkp sepenuhnya.
        pph21_result = {
            "metode_pajak": "NON_PEMOTONG",
            "kategori_ter": "-",
            "rate_kode": "NON_PEMOTONG",
            "rate_applied_bp": 0,
            "ptkp_nominal_sen": 0,
            "jumlah_hari_pajak": float(hari_pajak_dec),
            "current_dpp_sen": 0,
            "bracket_details_json": None,
            "pot_pph21_sen": 0,
            "pph21_refund_sen": 0,
            "regulation_version": "NON_PEMOTONG+DBV71",
        }

    bpjs_result.update(
        {
            "jkk_risk_class": kelas_risiko_jkk,
            "mtd_bruto_before_sen": mtd_bruto_bpjs_before_sen,
            "bruto_bpjs_sen": bruto_bpjs_sen,
        }
    )
    pph21_result.update(
        {
            "status_ptkp": status_ptkp,
            "mtd_bruto_before_sen": mtd_bruto_pph_before_sen,
            "mtd_tax_paid_before_sen": mtd_tax_paid_before_sen,
            "ytd_bruto_before_sen": ytd_bruto_before_sen,
            "ytd_tax_paid_before_sen": ytd_tax_paid_before_sen,
            "current_bruto_sen": final_bruto_pph_sen,
        }
    )

    return {
        "bpjs":             bpjs_result,
        "pph21":            pph21_result,
        "bpjs_input_hash":  _build_bpjs_hash(bpjs_hash_payload),
        "pph21_input_hash": _build_pph21_hash(pph21_hash_payload),
    }
