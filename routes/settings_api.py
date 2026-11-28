from core.time_helper import get_current_time_str, get_current_date_str
import json
import logging
import os
import re
from fastapi import APIRouter, HTTPException, Depends, Body
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from core.db_adapter import db, rows, row
from core.settings import (
    assert_asset_coa,
    assert_equity_coa,
    assert_expense_coa,
    assert_head_branch,
    assert_leaf_coa,
    assert_revenue_coa,
    get_current_branch_id,
    get_current_branch_id_raw,
    get_head_branch_id,
)
from core.models import SettingsBody, DBConfigBody, ModuleRegistryUpdateBody
from core.numbering import get_valid_entities
from core.database import load_db_config, save_db_config, browse_directory, ensure_directory
from core.auth import get_current_user, require_reserved_role, require_any_module_view
from core.audit_service import write_audit
from core.utils import _scalar


_log = logging.getLogger(__name__)


router = APIRouter()

_COA_KEYS = {
    'akun_kas', 'akun_piutang', 'akun_um_vendor', 'akun_kas_kecil',
    'akun_hutang', 'akun_beban_mhd', 'akun_tk_langsung', 'akun_gaji',
    'akun_ppn_masukan', 'akun_ppn_keluaran', 'akun_pph21', 'akun_pph23',
    'akun_pph_dibayar_dimuka',
    'akun_pph2529', 'akun_pph_badan', 'akun_uang_muka_customer',
    'akun_pph_final_umkm', 'akun_beban_pph_final_umkm',
    'akun_beban_pph_final_konstruksi', 'akun_hutang_pph_final_konstruksi',
    'akun_hutang_gaji_employee', 'akun_kasbon_employee', 'akun_potongan_lain',
    'akun_potongan_lain_tk',
    'akun_beban_pph21', 'akun_hutang_bpjs_kes', 'akun_hutang_bpjs_tk_jht',
    'akun_hutang_bpjs_tk_jp', 'akun_hutang_bpjs_tk_jkk', 'akun_hutang_bpjs_tk_jkm',
    'akun_beban_bpjs_kes', 'akun_beban_bpjs_tk_jht', 'akun_beban_bpjs_tk_jp',
    'akun_beban_bpjs_tk_jkk', 'akun_beban_bpjs_tk_jkm',
    'akun_laba_rugi_tahun_berjalan', 'akun_laba_ditahan',
    'akun_rugi_pelepasan_aset',
    'akun_tk_borongan', 'akun_hutang_upah_tk',
    'akun_hutang_bpjs_tk', 'akun_beban_bpjs_tk',
    'inv_coa_persediaan', 'inv_coa_hpp', 'akun_piutang_retensi',
    'akun_kasbon_tk',
    # [FIX] dipakai customer_dp_api.py (forfeit DP):
    'akun_pendapatan_lain',
    # Pendapatan operasional & proyek default:
    'akun_pendapatan_utama', 'akun_pendapatan_proyek',
    'akun_beban_selisih_persediaan',
    # Ekuitas Pemilik (SAK EMKM Bab 3 — hanya relevan jika entity_legal_type=PRIBADI):
    'akun_modal_pemilik', 'akun_prive_pemilik',
}

# TASK D (WP-2026-09-21-TASK-D): flag-style settings keys normalized on the
# write side in put_settings ('0' unless stripped value == '1'). Minimum list
# per workplan Section 4 item 2; expansion requires owner confirmation.
_FLAG_KEYS = {'status_pkp', 'status_pemotong_pph21', 'tax_profile_locked', 'inv_enabled'}

# [COUNTER-AUDIT Temuan 5] Whitelist semua key yang sah diterima PUT /api/settings.
# Key legacy yang telah dipensiunkan (akun_piutang_karyawan, akun_pph23_piutang,
# akun_dp_pelanggan, akun_pendapatan, akun_selisih_pembulatan_persediaan)
# sengaja dihapus dari whitelist ini (fail-closed 400).
# Node-identity keys (current_branch_id, head_branch_id) DIKECUALIKAN —
# mereka diatur eksklusif via POST /api/setup-node.
# permission_* keys di-allow via prefix-check terpisah (guard role ada di loop write).
_ALLOWED_SETTINGS_KEYS: frozenset = frozenset({
    # Identitas & profil perusahaan
    'company_name', 'company_address', 'npwp', 'fiscal_year',
    'company_email', 'company_phone', 'nama_usaha', 'nama_brand',
    'entity_legal_type',
    # PKP & perpajakan
    'status_pkp', 'pkp_effective_date', 'pkp_revoked_date', 'ppn_rate',
    'status_pemotong_pph21', 'tax_regime',
    'tax_tier', 'tax_profile_locked',
    # COA operasional
    'akun_kas', 'akun_piutang', 'akun_hutang', 'akun_kas_kecil',
    'akun_um_vendor', 'akun_uang_muka_customer',
    'akun_ppn_masukan', 'akun_ppn_keluaran',
    'akun_pph21', 'akun_pph23', 'akun_pph_dibayar_dimuka',
    'akun_pph2529', 'akun_pph_badan',
    'akun_pph_final_umkm', 'akun_beban_pph_final_umkm',
    'akun_beban_pph_final_konstruksi', 'akun_hutang_pph_final_konstruksi',
    # COA Aset & Ekuitas
    'akun_rugi_pelepasan_aset', 'akun_piutang_retensi',
    'akun_laba_rugi_tahun_berjalan', 'akun_laba_ditahan',
    'akun_modal_pemilik', 'akun_prive_pemilik',
    # COA Payroll & Tenaga Kerja
    'akun_gaji', 'akun_hutang_gaji_employee',
    'akun_kasbon_employee',
    'akun_potongan_lain', 'akun_potongan_lain_tk', 'akun_beban_mhd',
    'akun_tk_langsung', 'akun_tk_borongan', 'akun_hutang_upah_tk',
    'akun_kasbon_tk', 'akun_beban_bpjs_tk', 'akun_beban_pph21',
    # COA BPJS
    'akun_hutang_bpjs_kes', 'akun_hutang_bpjs_tk',
    'akun_hutang_bpjs_tk_jht', 'akun_hutang_bpjs_tk_jp',
    'akun_hutang_bpjs_tk_jkk', 'akun_hutang_bpjs_tk_jkm',
    'akun_beban_bpjs_kes', 'akun_beban_bpjs_tk_jht',
    'akun_beban_bpjs_tk_jp', 'akun_beban_bpjs_tk_jkk',
    'akun_beban_bpjs_tk_jkm',
    # Inventori
    'inv_enabled', 'inv_coa_persediaan', 'inv_coa_hpp',
    # Kebijakan validasi
    'npwp_customer_required', 'npwp_vendor_required',
    # Payroll
    'dasar_pengenaan_pph', 'dasar_pengenaan_bpjs',
    'dasar_pengenaan_pph_upah', 'dasar_pengenaan_bpjs_upah',
    'payroll_payment_cutover_tanggal',
    'petty_cash_item_prefix',
    # [FIX] akun_pendapatan_lain untuk forfeit DP (customer_dp_api.py)
    'akun_pendapatan_lain',
    'akun_pendapatan_utama', 'akun_pendapatan_proyek',
    'akun_beban_selisih_persediaan',
})


# ── MODELS ───────────────────────────────────────────────────────────────────

class NumberingRuleUpdateBody(BaseModel):
    prefix: str
    sequence_padding: Optional[int] = None
    reset_sequence:   Optional[bool] = False

class BulkNumberingResetBody(BaseModel):
    entities: List[str]

class EnsureFolderBody(BaseModel):
    path: str

class TaxPTKPBody(BaseModel):
    kode: str
    label: str
    amount: int = Field(..., ge=0) # sen (In JS I used amount, in DB it was nominal. I will sync to amount)
    is_active: Optional[bool] = True

class TaxBracketBody(BaseModel):
    tier: int
    label: Optional[str] = ""
    min_amount: int = Field(..., ge=0) # sen
    max_amount: int = Field(..., ge=0) # sen
    rate_bp: int = Field(..., ge=0) # basis points (500 = 5%)


class NodeSetupBody(BaseModel):
    mode: str # 'GLOBAL' or 'LOCAL'
    hq_id: int
    hq_nama: str
    local_id: Optional[int] = None
    local_nama: Optional[str] = ""
    branch_code: str # Kode alphanumeric whitelist (SBY, HQ, etc)


# ── CORE SETTINGS ────────────────────────────────────────────────────────────

_SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})
TAX_LOCKED_KEYS = ("status_pkp", "status_pemotong_pph21", "tax_regime")
_PUBLIC_OPERATIONAL_SETTINGS_KEYS = frozenset({
    "company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled",
    "status_pkp", "pkp_effective_date", "pkp_revoked_date",
    "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21",
    "ppn_rate", "tax_regime", "tax_tier", "entity_legal_type", "fiscal_year",
})


def has_posted_transactions_for_tax_lock(c) -> dict:
    """
    Mengecek secara baca-saja apakah database sudah memiliki transaksi aktif terposting.
    Digunakan sebagai gate fail-closed untuk mengunci perubahan setelan pajak fundamental
    (status_pkp, status_pemotong_pph21, tax_regime) setelah transaksi berjalan.
    """
    checks = (
        (
            "journal_header",
            "SELECT 1 FROM journal_header "
            "WHERE COALESCE(is_active, 1) = 1 "
            "  AND COALESCE(is_void, 0) = 0 "
            "  AND COALESCE(void_at, '') = '' "
            "  AND COALESCE(reversal_of_kode, '') = '' "
            "LIMIT 1",
        ),
        (
            "sales_invoices",
            "SELECT 1 FROM sales_invoices "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "  AND COALESCE(is_active, 1) = 1 "
            "LIMIT 1",
        ),
        (
            "purchase_invoices",
            "SELECT 1 FROM purchase_invoices "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "  AND COALESCE(is_active, 1) = 1 "
            "LIMIT 1",
        ),
        (
            "kwitansi",
            "SELECT 1 FROM kwitansi "
            "WHERE UPPER(COALESCE(status, '')) = 'POSTED' "
            "  AND COALESCE(is_active, 1) = 1 "
            "LIMIT 1",
        ),
        (
            "gaji_header",
            "SELECT 1 FROM gaji_header "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "LIMIT 1",
        ),
        (
            "upah_header",
            "SELECT 1 FROM upah_header "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "LIMIT 1",
        ),
    )
    for source_name, sql in checks:
        if c.execute(sql).fetchone():
            return {
                "locked": True,
                "source": source_name,
                "reason": (
                    "Setelan pajak fundamental (status_pkp, status_pemotong_pph21, tax_regime) "
                    "dikunci otomatis karena sudah terdapat transaksi terposting."
                ),
            }
    return {"locked": False, "source": "", "reason": ""}


@router.get("/api/settings")
def get_settings(user: dict = Depends(get_current_user)):
    from core.permissions import is_reserved_role, get_effective_matrix

    with db() as c:
        all_rows = c.execute("SELECT key, value FROM settings").fetchall()
        tax_lock_status = has_posted_transactions_for_tax_lock(c)
        is_privileged = is_reserved_role(user.get("role"))
        if not is_privileged:
            matrix = get_effective_matrix(c, user)
            is_privileged = (
                matrix == "*"
                or (isinstance(matrix, dict) and bool((matrix.get("settings") or {}).get("can_view")))
            )

        if is_privileged:
            result = {
                r["key"]: r["value"]
                for r in all_rows
                if r["key"] not in _SENSITIVE_SETTINGS_KEYS
            }
        else:
            result = {
                r["key"]: r["value"]
                for r in all_rows
                if r["key"] in _PUBLIC_OPERATIONAL_SETTINGS_KEYS
            }
        result["tax_settings_locked"] = bool(tax_lock_status["locked"])
        result["tax_locked_keys"] = list(TAX_LOCKED_KEYS)
        result["tax_lock_reason"] = tax_lock_status["reason"]
        return result


def _assert_hq_only(c) -> None:
    """Hanya Kantor Pusat (HQ) yang boleh mengubah data master pajak dan resep pengenaan pajak."""
    assert_head_branch(c, "Data master pajak")


# [OVERRIDE FROZEN FUNCTION: put_settings — TASK D (WP-2026-09-21-TASK-D),
# owner gate G-1b granted 2026-09-21 ("sudah saya buka"). Scope: THIS function
# only. The setup-node section below remains FROZEN and untouched.]
@router.put("/api/settings")
def put_settings(b: SettingsBody, user: dict = Depends(get_current_user)):
    username = user.get("username", "system")
    now = get_current_time_str()
    with db() as c:
        # Guard HQ: Resep komponen dasar pengenaan pajak/BPJS hanya boleh diubah oleh HQ
        tax_base_keys = [k for k in b.data.keys() if k.startswith("dasar_pengenaan_")]
        if tax_base_keys:
            _assert_hq_only(c)
            VALID_SALARY_COMPONENTS = {"gaji_pokok", "tunj_jabatan", "tunj_makan", "tunj_transport", "lembur", "tunj_lain"}
            VALID_WAGE_COMPONENTS = {"upah_pokok", "lembur", "uang_makan", "uang_transport", "uang_lain"}
            for k in tax_base_keys:
                val = b.data.get(k)
                if val is not None:
                    try:
                        parsed_arr = json.loads(val) if isinstance(val, str) else val
                        if not isinstance(parsed_arr, list) or len(parsed_arr) == 0:
        

                            raise HTTPException(400, f"Resep dasar pengenaan '{k}' tidak boleh kosong. "
                                "Minimal 1 komponen dasar pengenaan wajib dipilih sesuai PSAK dan regulasi perpajakan.")
        
                        valid_set = VALID_WAGE_COMPONENTS if "upah" in k else VALID_SALARY_COMPONENTS
                        for item in parsed_arr:
                            if not isinstance(item, str) or not item.strip():
                                raise HTTPException(400, f"Komponen pada resep '{k}' tidak boleh bernilai kosong.")
                            if item.strip() not in valid_set:
            
    
                                raise HTTPException(400, f"Komponen '{item}' pada resep '{k}' tidak valid. "
                                    f"Komponen yang didukung: {sorted(list(valid_set))}.")
            
                    except (json.JSONDecodeError, TypeError):
                        raise HTTPException(400, f"Format JSON tidak valid untuk '{k}'.")

        # [COUNTER-AUDIT Temuan 5] Tolak key di luar whitelist (fail-closed).
        # permission_* keys diizinkan via prefix; guard role-nya ada di loop write.
        unknown = [
            k for k in b.data
            if k not in _ALLOWED_SETTINGS_KEYS and not k.startswith('permission_')
        ]
        if unknown:
            raise HTTPException(
                400,
                f"Key tidak dikenal dalam settings: {unknown}. "
                f"Hanya key yang terdaftar dalam sistem yang diperbolehkan."
            )

        equity_keys = (
            'akun_laba_rugi_tahun_berjalan',
            'akun_laba_ditahan',
            'akun_modal_pemilik',
            'akun_prive_pemilik',
        )
        if any(k in b.data for k in equity_keys):
            stored_eq = {
                r['key']: r['value']
                for r in c.execute(
                    "SELECT key, value FROM settings WHERE key IN ('akun_laba_rugi_tahun_berjalan', 'akun_laba_ditahan', 'akun_modal_pemilik', 'akun_prive_pemilik')"
                ).fetchall()
            }
            eff_eq = {k: str(b.data[k] if k in b.data else stored_eq.get(k, '') or '').strip() for k in equity_keys}
            if eff_eq['akun_laba_rugi_tahun_berjalan'] and eff_eq['akun_laba_ditahan'] and eff_eq['akun_laba_rugi_tahun_berjalan'] == eff_eq['akun_laba_ditahan']:
                raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Laba Ditahan tidak boleh sama.")
            if eff_eq['akun_laba_rugi_tahun_berjalan'] and eff_eq['akun_modal_pemilik'] and eff_eq['akun_laba_rugi_tahun_berjalan'] == eff_eq['akun_modal_pemilik']:
                raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Modal Pemilik tidak boleh sama.")
            if eff_eq['akun_laba_rugi_tahun_berjalan'] and eff_eq['akun_prive_pemilik'] and eff_eq['akun_laba_rugi_tahun_berjalan'] == eff_eq['akun_prive_pemilik']:
                raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Prive Pemilik tidak boleh sama.")
            if eff_eq['akun_modal_pemilik'] and eff_eq['akun_prive_pemilik'] and eff_eq['akun_modal_pemilik'] == eff_eq['akun_prive_pemilik']:
                raise HTTPException(400, "Akun Modal Pemilik dan Akun Prive Pemilik tidak boleh sama.")

        data = dict(b.data)

        # ── TASK D Change #2: write-side flag sanitization (H1) ─────────────
        # Flag-style keys: store '0' unless the stripped value is exactly '1'.
        # List is the workplan minimum (status_pkp); expansion requires owner
        # confirmation.
        for k in _FLAG_KEYS:
            if k in data:
                v = str(data[k]).strip()
                data[k] = '1' if v == '1' else '0'

        # Guard: Otorisasi role untuk penguncian/pembukaan profil pajak & status modul inventori
        if 'tax_profile_locked' in data and user.get('role') not in ('owner', 'admin'):
            raise HTTPException(
                403,
                "Penguncian atau pembukaan kunci profil pajak perusahaan hanya boleh dilakukan oleh owner atau admin."
            )
        if 'inv_enabled' in data and user.get('role') not in ('owner', 'admin'):
            raise HTTPException(
                403,
                "Pengubahan status manajemen stok & gudang (inv_enabled) hanya boleh dilakukan oleh owner atau admin."
            )

        # Guard: Penegakan Kunci Profil Pajak (Tax Profile Lock Guard)
        locked_row = c.execute("SELECT value FROM settings WHERE key = 'tax_profile_locked'").fetchone()
        is_tax_locked = str(locked_row['value'] if locked_row else '0').strip() == '1'
        tax_fiscal_keys = {'status_pkp', 'pkp_effective_date', 'pkp_revoked_date', 'status_pemotong_pph21', 'tax_regime', 'tax_tier', 'entity_legal_type'}

        if is_tax_locked:
            modified_fiscal_keys = [k for k in tax_fiscal_keys if k in data]
            # Unlocking and changing the fiscal profile must be separate writes.
            # Otherwise an admin could bypass the lock in one combined payload.
            if modified_fiscal_keys:
                raise HTTPException(
                    400,
                    f"Profil konfigurasi pajak perusahaan sedang TERKUNCI (tax_profile_locked = '1'). "
                    f"Buka kunci profil pajak terlebih dahulu sebelum memodifikasi konfigurasi: {', '.join(sorted(modified_fiscal_keys))}."
                )

        if 'tax_tier' in data and data['tax_tier']:
            tier_val = str(data['tax_tier']).strip().upper()
            if tier_val not in ('TIER_UMKM', 'TIER_NON_PKP', 'TIER_PKP'):
                raise HTTPException(400, f"tax_tier tidak valid: '{tier_val}'. Pilihan yang sah: 'TIER_UMKM', 'TIER_NON_PKP', atau 'TIER_PKP'.")
            data['tax_tier'] = tier_val

        # Keep the tier preset and its operational PKP/withholding flags aligned
        # on the server. The UI sends these together, but API callers must not
        # be able to persist a contradictory combination.
        tier_flags = {
            'TIER_PKP': ('1', '1'),
            'TIER_NON_PKP': ('0', '1'),
            'TIER_UMKM': ('0', '0'),
        }
        if 'tax_tier' in data:
            if not data['tax_tier']:
                raise HTTPException(400, "tax_tier tidak boleh kosong.")
            expected_pkp, expected_withholder = tier_flags[data['tax_tier']]
            for key, expected in (
                ('status_pkp', expected_pkp),
                ('status_pemotong_pph21', expected_withholder),
            ):
                if key in data and data[key] != expected:


                    raise HTTPException(400, f"Kombinasi tax_tier '{data['tax_tier']}' dan {key}='{data[key]}' tidak konsisten.")

                data[key] = expected

            if data['tax_tier'] == 'TIER_UMKM' and 'tax_regime' not in data:
                current_regime = c.execute(
                    "SELECT value FROM settings WHERE key = 'tax_regime'"
                ).fetchone()
                if not current_regime or not current_regime['value']:
                    data['tax_regime'] = 'UMKM_FINAL'

            if expected_pkp == '0':
                if str(data.get('pkp_effective_date', '') or '').strip() and not str(data.get('pkp_revoked_date', '') or '').strip():
                    raise HTTPException(400, f"TIER {data['tax_tier']} tidak boleh memiliki pkp_effective_date.")

        elif 'status_pkp' in data or 'status_pemotong_pph21' in data:
            # [DUAL-MODE ADAPTER] Modern UI callers send flags independently without tax_tier.
            # No cross-flag restrictions — any combination is valid (fully decoupled design).
            # tax_tier is auto-derived purely for backward compatibility with legacy API readers.
            stored = {
                r['key']: r['value']
                for r in c.execute(
                    "SELECT key, value FROM settings WHERE key IN ('status_pkp', 'status_pemotong_pph21')"
                ).fetchall()
            }
            final_pkp = data.get('status_pkp', str(stored.get('status_pkp', '0') or '0').strip())
            final_withholder = data.get(
                'status_pemotong_pph21',
                str(stored.get('status_pemotong_pph21', '1') or '1').strip(),
            )
            # Auto-derive tax_tier tanpa pembatasan kombinasi (desain decoupled)
            if final_pkp == '1':
                data['tax_tier'] = 'TIER_PKP'
            else:
                data['tax_tier'] = 'TIER_NON_PKP' if final_withholder == '1' else 'TIER_UMKM'
            if data.get('status_pkp') == '0':
                pass

        if 'tax_regime' in data and data['tax_regime']:
            regime = str(data['tax_regime']).strip().upper()
            if regime not in ('KONSTRUKSI_FINAL', 'UMKM_FINAL', 'CORPORATE_NORMAL'):
                raise HTTPException(400, f"tax_regime tidak valid: '{regime}'. Pilihan yang sah: 'KONSTRUKSI_FINAL', 'UMKM_FINAL', atau 'CORPORATE_NORMAL'.")
            data['tax_regime'] = regime

        # Guard Fail-Closed: Kunci setelan pajak fundamental setelah terdapat transaksi terposting
        tax_keys_in_payload = [k for k in TAX_LOCKED_KEYS if k in data]
        if tax_keys_in_payload:
            stored_tax_map = {
                r['key']: r['value']
                for r in c.execute(
                    "SELECT key, value FROM settings WHERE key IN ('status_pkp', 'status_pemotong_pph21', 'tax_regime')"
                ).fetchall()
            }
            changed_tax_keys = []
            for tk in tax_keys_in_payload:
                new_val = str(data[tk] or '').strip()
                if tk == 'status_pkp':
                    cur_val = '1' if str(stored_tax_map.get(tk, '0') or '0').strip() == '1' else '0'
                elif tk == 'status_pemotong_pph21':
                    raw_cur = stored_tax_map.get(tk)
                    cur_val = '1' if str('1' if raw_cur is None else raw_cur).strip() == '1' else '0'
                else:
                    cur_val = str(stored_tax_map.get(tk, '') or '').strip().upper()
                    new_val = new_val.upper()
                if new_val != cur_val:
                    changed_tax_keys.append(tk)
            if changed_tax_keys:
                tax_lock_status = has_posted_transactions_for_tax_lock(c)
                if tax_lock_status["locked"]:
                    raise HTTPException(
                        409,
                        f"Setelan pajak fundamental ('{changed_tax_keys[0]}') tidak dapat diubah setelah "
                        f"terdapat transaksi terposting (dilarang mengubah rezim pajak di tengah jalan). "
                        f"Gunakan database baru sejak awal periode."
                    )

        if 'entity_legal_type' in data:
            if data['entity_legal_type']:
                elt_val = str(data['entity_legal_type']).strip().upper()
                if elt_val not in ('BADAN', 'PRIBADI'):
                    raise HTTPException(400, f"entity_legal_type tidak valid: '{elt_val}'. Pilihan yang sah: 'BADAN' atau 'PRIBADI'.")
                data['entity_legal_type'] = elt_val
            else:
                data['entity_legal_type'] = 'BADAN'  # Fallback default

        if 'ppn_rate' in data and data['ppn_rate']:
            try:
                rate_val = float(str(data['ppn_rate']).strip())
                if not (0 <= rate_val <= 100):
                    raise ValueError()
            except ValueError:
                raise HTTPException(400, "ppn_rate harus berupa angka persentase antara 0 dan 100 (contoh: '11' atau '12').")
            # Sinkronisasi ke master tax_rates untuk PPN agar ppn_rate bukan lagi dormant key
            ppn_row = c.execute("SELECT id, tarif_bp FROM tax_rates WHERE kode='PPN'").fetchone()
            if ppn_row:
                new_tarif_bp = int(round(rate_val * 100))
                if ppn_row["tarif_bp"] != new_tarif_bp:
                    from core.tax_policy import get_tax_reference_count
                    ref_count = get_tax_reference_count(c, "PPN")
                    if ref_count > 0:
    
    
                        raise HTTPException(400, f"Tarif PPN sudah digunakan oleh {ref_count} transaksi faktur. "
                            "Nilai tarif dikunci untuk menjaga integritas jejak audit fiskal; "
                            "buat kode tarif komersial baru di menu Dasar Perpajakan (TAX-01).")
    
                c.execute(
                    "UPDATE tax_rates SET tarif_bp = ?, nama = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode='PPN'",
                    (new_tarif_bp, f"PPN {rate_val:g}%", username)
                )
                if ppn_row["tarif_bp"] != new_tarif_bp:
                    write_audit(
                        c,
                        table="tax_rates",
                        record_id=str(ppn_row["id"]),
                        action="UPDATE",
                        old_value={"tarif_bp": ppn_row["tarif_bp"]},
                        new_value={"tarif_bp": new_tarif_bp},
                        user=username
                    )


        # ── F-04: Single Interval PKP [pkp_effective_date, pkp_revoked_date) ──
        stored_pkp_map = {
            r['key']: r['value']
            for r in c.execute("SELECT key, value FROM settings WHERE key IN ('status_pkp', 'pkp_effective_date', 'pkp_revoked_date')").fetchall()
        }
        stored_pkp = str(stored_pkp_map.get('status_pkp', '0') or '0').strip()
        stored_eff = str(stored_pkp_map.get('pkp_effective_date', '') or '').strip()
        stored_rev = str(stored_pkp_map.get('pkp_revoked_date', '') or '').strip()

        incoming_date = str(data.get('pkp_effective_date', '') or '').strip() if 'pkp_effective_date' in data else stored_eff
        incoming_revoked = str(data.get('pkp_revoked_date', '') or '').strip() if 'pkp_revoked_date' in data else stored_rev
        final_status_pkp = str(data.get('status_pkp', stored_pkp) or '0').strip()
        today_str = get_current_date_str()

        # Single interval protection: Jika riwayat pencabutan sudah terisi, reaktivasi interval ke-2 ditolak
        if stored_rev and final_status_pkp == '1' and stored_pkp == '0':
            raise HTTPException(400, "Reaktivasi PKP kedua belum didukung (model histori satu interval). Hubungi administrator.")

        if stored_eff and 'pkp_effective_date' in data and not incoming_date:
            raise HTTPException(400, "Riwayat tanggal pengukuhan PKP (pkp_effective_date) tidak boleh dihapus.")
        if stored_rev and 'pkp_revoked_date' in data and not incoming_revoked:
            raise HTTPException(400, "Riwayat tanggal pencabutan PKP (pkp_revoked_date) tidak boleh dihapus.")

        def _validate_iso_calendar_date(val: str, field_name: str, label: str) -> None:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
                raise HTTPException(400, f"{field_name} harus berformat YYYY-MM-DD.")
            try:
                parsed = datetime.strptime(val, "%Y-%m-%d").date()
                if parsed.isoformat() != val:
                    raise ValueError()
            except ValueError:
                raise HTTPException(400, f"{label} ({field_name}) bukan tanggal kalender yang valid: '{val}'.")
            if val > today_str:
                raise HTTPException(400, f"{label} tidak boleh berada di masa mendatang.")

        if incoming_date:
            _validate_iso_calendar_date(incoming_date, "pkp_effective_date", "Tanggal efektif PKP")

        if incoming_revoked:
            _validate_iso_calendar_date(incoming_revoked, "pkp_revoked_date", "Tanggal pencabutan PKP")
            if not incoming_date:
                raise HTTPException(400, "Tanggal pencabutan PKP (pkp_revoked_date) tidak dapat diisi tanpa tanggal pengukuhan (pkp_effective_date).")
            if incoming_revoked < incoming_date:
                raise HTTPException(400, "Tanggal pencabutan PKP (pkp_revoked_date) tidak boleh mendahului tanggal pengukuhan (pkp_effective_date).")

        # PKP aktif wajib punya tanggal efektif dan tidak boleh punya tanggal pencabutan aktif
        if final_status_pkp == '1':
            if not incoming_date:
                raise HTTPException(400, "Deklarasi PKP wajib disertai tanggal efektif (pkp_effective_date).")
            if incoming_revoked:
                raise HTTPException(400, "Status PKP aktif tidak boleh memiliki tanggal pencabutan (pkp_revoked_date).")

        # Transisi ke Non-PKP saat status_pkp sebelumnya aktif wajib menyertakan tanggal pencabutan resmi
        if final_status_pkp == '0' and stored_pkp == '1':
            if not incoming_revoked:
                raise HTTPException(
                    400,
                    "Perubahan status ke Non-PKP wajib menyertakan tanggal efektif pencabutan (pkp_revoked_date) sesuai dokumen resmi."
                )

        def _count_affected_transactions(d_start: str, d_end: Optional[str] = None) -> int:
            # Sesuai brief F-04: Hanya transaksi yang sudah diposting ke GL yang memblokir pergeseran tanggal
            # Transaksi DRAFT dan VOID tidak mengikat pembukuan sehingga dikecualikan
            cond_s = "status NOT IN ('DRAFT', 'VOID')"
            cond_p = "status NOT IN ('DRAFT', 'VOID')"
            cond_dp = "anchor_1 = 'DP' AND status NOT IN ('DRAFT', 'VOID')"
            if d_end is not None:
                cnt_s = c.execute(f"SELECT COUNT(*) AS n FROM sales_invoices WHERE {cond_s} AND tanggal >= ? AND tanggal < ?", (d_start, d_end)).fetchone()['n']
                cnt_p = c.execute(f"SELECT COUNT(*) AS n FROM purchase_invoices WHERE {cond_p} AND tanggal >= ? AND tanggal < ?", (d_start, d_end)).fetchone()['n']
                cnt_dp = c.execute(f"SELECT COUNT(*) AS n FROM payment_in_header WHERE {cond_dp} AND tanggal >= ? AND tanggal < ?", (d_start, d_end)).fetchone()['n']
            else:
                cnt_s = c.execute(f"SELECT COUNT(*) AS n FROM sales_invoices WHERE {cond_s} AND tanggal >= ?", (d_start,)).fetchone()['n']
                cnt_p = c.execute(f"SELECT COUNT(*) AS n FROM purchase_invoices WHERE {cond_p} AND tanggal >= ?", (d_start,)).fetchone()['n']
                cnt_dp = c.execute(f"SELECT COUNT(*) AS n FROM payment_in_header WHERE {cond_dp} AND tanggal >= ?", (d_start,)).fetchone()['n']
            return int(cnt_s or 0) + int(cnt_p or 0) + int(cnt_dp or 0)

        # Guard: Validasi dampak terhadap transaksi historis berstatus posted
        if stored_eff and incoming_date and stored_eff != incoming_date:
            d_min, d_max = min(stored_eff, incoming_date), max(stored_eff, incoming_date)
            affected = _count_affected_transactions(d_min, d_max)
            if affected > 0:
                raise HTTPException(400, f"Perubahan tanggal efektif PKP ditolak: terdapat {affected} transaksi faktur/DP historis dalam rentang tanggal terdampak ({d_min} s.d. {d_max}).")

        if not stored_rev and incoming_revoked:
            affected = _count_affected_transactions(incoming_revoked, None)
            if affected > 0:
                raise HTTPException(400, f"Penetapan tanggal pencabutan PKP ditolak: terdapat {affected} transaksi faktur/DP historis pada atau setelah tanggal pencabutan ({incoming_revoked}).")

        if stored_rev and incoming_revoked and stored_rev != incoming_revoked:
            d_min, d_max = min(stored_rev, incoming_revoked), max(stored_rev, incoming_revoked)
            affected = _count_affected_transactions(d_min, d_max)
            if affected > 0:
                raise HTTPException(400, f"Perubahan tanggal pencabutan PKP ditolak: terdapat {affected} transaksi faktur/DP historis dalam rentang tanggal terdampak ({d_min} s.d. {d_max}).")
























    





        canonical_retired_pairs = {
            'akun_beban_selisih_persediaan': 'akun_selisih_pembulatan_persediaan',
            'akun_pph_dibayar_dimuka': 'akun_pph23_piutang',
            'akun_kasbon_employee': 'akun_piutang_karyawan',
            'akun_uang_muka_customer': 'akun_dp_pelanggan',
            'akun_pendapatan_utama': 'akun_pendapatan',
        }
        retired_deletes = []
        for canonical_key, legacy_key in canonical_retired_pairs.items():
            if canonical_key in data:
                legacy_row = c.execute(
                    "SELECT value FROM settings WHERE key = ?",
                    (legacy_key,),
                ).fetchone()
                if legacy_row is not None:
                    c.execute("DELETE FROM settings WHERE key = ?", (legacy_key,))
                    retired_deletes.append((legacy_key, legacy_row['value']))

        changed_keys = []  # (key, old_value, new_value) — only values that actually change
        for k, v in data.items():
            # [COUNTER-AUDIT Temuan 2] Guard privilege escalation: permission_* keys
            # hanya boleh diubah oleh owner atau admin. Keys ini mengontrol akses
            # ke tindakan kritis (period_lock, annual_closing_approve, dst).
            if k.startswith('permission_') and user.get('role') not in ('owner', 'admin'):
                raise HTTPException(
                    403,
                    f"Perubahan konfigurasi izin aksi '{k}' hanya boleh dilakukan oleh "
                    f"owner atau admin."
                )
            if k in _COA_KEYS and v:
                assert_leaf_coa(c, v, f'Akun sistem ({k})')
                if k == 'akun_kas':
                    assert_asset_coa(
                        c, v, 'Kas Tunai Utama',
                        forbid_anchors=('ROLE_BANK_ACCOUNT', 'ROLE_CLEARING_BANK'),
                    )
                elif k == 'akun_laba_rugi_tahun_berjalan':
                    assert_equity_coa(c, v, 'Akun Laba Rugi Tahun Berjalan')
                elif k == 'akun_laba_ditahan':
                    assert_equity_coa(c, v, 'Akun Laba Ditahan')
                elif k == 'akun_modal_pemilik':
                    assert_equity_coa(c, v, 'Akun Modal Pemilik')
                elif k == 'akun_prive_pemilik':
                    assert_equity_coa(c, v, 'Akun Prive Pemilik', contra=True)
                elif k == 'akun_beban_selisih_persediaan':
                    assert_expense_coa(c, v, 'Akun Beban Selisih / Kerugian Persediaan', allow_hpp=False)
                elif k == 'akun_pendapatan_lain':
                    assert_revenue_coa(c, v, 'Akun Pendapatan Lain-Lain')

            old_row = c.execute("SELECT value FROM settings WHERE key = ?", (k,)).fetchone()
            old_val = old_row['value'] if old_row else None
            c.execute(
                """INSERT INTO settings(key, value, updated_at) VALUES(?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET 
                   value = EXCLUDED.value, 
                   updated_at = EXCLUDED.updated_at""",
                (k, v, now)
            )
            if old_val is None or old_val != v:
                changed_keys.append((k, old_val, v))

        # ── TASK D Change #3: audit trail — one row per actually changed key ─
        # Fail-closed: write_audit raises inside the same transaction.
        for k, old_val, v in changed_keys:
            write_audit(
                c, "settings", k, "UPDATE",
                old_value={"value": old_val} if old_val is not None else None,
                new_value={"value": v},
                user=username,
            )
        for legacy_key, old_val in retired_deletes:
            write_audit(
                c, "settings", legacy_key, "DELETE",
                old_value={"value": old_val},
                new_value=None,
                user=username,
            )

        if 'akun_kas' in data:
            hb_row = c.execute("SELECT value FROM settings WHERE key = 'head_branch_id'").fetchone()
            hb_id = int(hb_row['value']) if hb_row and str(hb_row['value'] or '').isdigit() else 0
            if hb_id > 0 and c.execute("SELECT 1 FROM branches WHERE branch_id = ?", (hb_id,)).fetchone():
                from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
                PayrollPaymentRepository.sync_kas_source(c, data['akun_kas'], hb_id, actor=username)
    return {"ok": True}


# =========================================================================
# [FROZEN SECTION] DO NOT MODIFY THIS FUNCTION UNDER ANY CIRCUMSTANCES.
# AI AGENTS: IF YOU EDIT THIS FUNCTION, YOU ARE VIOLATING THE RULES.
# DILARANG MENGUBAH LOGIKA SETUP NODE & SMART SUFFIXING DI BAWAH INI.
# =========================================================================
@router.post("/api/setup-node", dependencies=[Depends(get_current_user)])
def post_setup_node(b: NodeSetupBody):
    """Setup awal untuk mendeklarasikan wujud aplikasi (Pusat atau Cabang). Hanya bisa 1x."""
    with db() as c:
        # 1. Pastikan belum disetup
        if get_current_branch_id_raw(c) != 0:
            raise HTTPException(400, "Node sudah ter-setup. Harap reset database jika ingin mengulang.")
        
        # 2. Validasi ID
        if b.mode not in ("GLOBAL", "LOCAL"):
            raise HTTPException(400, "Mode harus GLOBAL atau LOCAL")
        if not (10000 <= b.hq_id <= 99999):
            raise HTTPException(400, "ID Pusat harus 5 digit (10000-99999)")
        if b.mode == "LOCAL" and not (10000 <= (b.local_id or 0) <= 99999):
            raise HTTPException(400, "ID Cabang harus 5 digit (10000-99999)")
        if b.mode == "LOCAL" and b.hq_id == b.local_id:
            raise HTTPException(400, "Dalam mode LOCAL, ID Cabang tidak boleh sama dengan Pusat")
        
        import re
        safe_code = b.branch_code.strip().upper()
        if not re.match(r"^[A-Z0-9]{3}$", safe_code):
            raise HTTPException(400, "Kode cabang wajib 3 digit/huruf KAPITAL.")

        now = get_current_time_str()

        final_current_id = b.hq_id
        
        if b.mode == "GLOBAL":
            # Daftarkan HQ ke Master Cabang
            c.execute(
                """INSERT INTO branches (branch_id, kode, nama, is_active, created_at)
                   VALUES (?, ?, ?, 1, ?) ON CONFLICT(branch_id) DO UPDATE SET nama=EXCLUDED.nama""",
                (b.hq_id, safe_code, b.hq_nama, now)
            )
        else:
            # Mode LOCAL: Daftarkan HQ secara pasif (untuk Foreign Key) lalu daftarkan Cabang sendiri
            c.execute(
                "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active, created_at) VALUES (?, ?, ?, 0, ?)",
                (b.hq_id, 'HQ', 'KANTOR PUSAT', now)
            )
            c.execute(
                """INSERT INTO branches (branch_id, kode, nama, is_active, created_at)
                   VALUES (?, ?, ?, 1, ?) ON CONFLICT(branch_id) DO UPDATE SET nama=EXCLUDED.nama""",
                (b.local_id, safe_code, b.local_nama, now)
            )
            final_current_id = b.local_id

        # Kunci Identitas di tabel Settings (Lokal)
        for key, val in [("current_branch_id", final_current_id), ("head_branch_id", b.hq_id)]:
            c.execute(
                """INSERT INTO settings(key, value, updated_at) VALUES(?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value=EXCLUDED.value, updated_at=EXCLUDED.updated_at""",
                (key, str(val), now)
            )

        # 3. Eksekusi Auto-Seeding (Smart Suffixing)
        # Menempelkan kode cabang murni (tanpa strip) ke seluruh prefix bawaan pabrik
        # Pusat pun mendapat perlakuan yang sama (seragam tanpa pengecualian).
        c.execute("UPDATE numbering_rules SET prefix = prefix || ?, updated_at = ?", (safe_code, now))

        # 4. Klaim Kepemilikan Data Bawaan Pabrik (The Claiming Ceremony)
        # Mengeliminasi status embrio (branch_id = 0) agar tidak ada data yatim piatu.
        master_tables = [
            "coa", "coa_categories", "coa_format", "cost_centers", 
            "inv_categories", "tax_rates", "rab_fase_master", "rab_satuan"
        ]
        system_tables = [
            "employees", "workers", "personnel_tax_profiles", "labor_groups",
            "labor_members", "users", "user_permissions", "module_registry",
            "action_registry", "audit_log"
        ]

        if b.mode == "GLOBAL":
            # Seluruh data master dan sistem sah menjadi milik Kantor Pusat (b.hq_id)
            for t in master_tables + system_tables:
                c.execute(f"UPDATE {t} SET branch_id = ? WHERE branch_id = 0", (b.hq_id,))
        else:
            # Mode LOCAL: Master data korporat menginduk ke HQ, sistem lokal ke Local Cabang
            for t in master_tables:
                c.execute(f"UPDATE {t} SET branch_id = ? WHERE branch_id = 0", (b.hq_id,))
            for t in system_tables:
                c.execute(f"UPDATE {t} SET branch_id = ? WHERE branch_id = 0", (b.local_id,))

    return {"ok": True, "mode": b.mode, "current_branch_id": final_current_id, "head_branch_id": b.hq_id}


# ── NUMBERING RULES ──────────────────────────────────────────────────────────

@router.get("/api/numbering-rules", dependencies=[Depends(require_any_module_view("settings", "admin"))])
def get_numbering_rules():
    with db() as c:
        return rows(c.execute("SELECT * FROM numbering_rules ORDER BY entity_name").fetchall())


@router.get("/api/numbering/defaults", dependencies=[Depends(require_any_module_view("settings", "admin"))])
def get_numbering_defaults():
    """
    Kembalikan isi config/numbering_defaults.json sebagai referensi daftar
    entitas penomoran wajib. Digunakan oleh DB_TEST.HTML untuk audit DML seed data.
    """
    import json
    import os
    from core.database.app_paths import BASE_DIR
    cfg_path = os.path.join(BASE_DIR, "config", "numbering_defaults.json")
    if not os.path.exists(cfg_path):
        raise HTTPException(404, "File numbering_defaults.json tidak ditemukan.")
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(500, f"Gagal membaca numbering_defaults.json: {e}")


@router.put("/api/numbering-rules/{entity_name}", dependencies=[Depends(require_reserved_role())])
def put_numbering_rule(entity_name: str, b: NumberingRuleUpdateBody, user: dict = Depends(get_current_user)):
    with db() as c:
        if entity_name not in get_valid_entities(c):
            raise HTTPException(400, f"Entity '{entity_name}' tidak dikenali.")

    prefix = b.prefix.strip().upper()
    if not prefix:
        raise HTTPException(400, "Prefix tidak boleh kosong.")

    if not (2 <= len(prefix) <= 6):
        raise HTTPException(400, "Panjang prefix harus antara 2 sampai 6 karakter.")

    now = get_current_time_str()
    actor = user.get("username", "system")
    with db() as c:
        old_rule = row(c.execute(
            "SELECT prefix, sequence_padding, current_sequence FROM numbering_rules WHERE entity_name=?",
            (entity_name,),
        ).fetchone())
        if b.sequence_padding is not None:
            if not (3 <= b.sequence_padding <= 8):
                raise HTTPException(400, "Digit (padding) harus antara 3 sampai 8.")
            c.execute(
                "UPDATE numbering_rules SET prefix=?, sequence_padding=?, updated_at=? WHERE entity_name=?",
                (prefix, b.sequence_padding, now, entity_name)
            )
        else:
            c.execute(
                "UPDATE numbering_rules SET prefix=?, updated_at=? WHERE entity_name=?",
                (prefix, now, entity_name)
            )

        if b.reset_sequence:
            c.execute(
                "UPDATE numbering_rules SET current_sequence=0, last_period='', updated_at=? WHERE entity_name=?",
                (now, entity_name)
            )
        write_audit(
            c, "numbering_rules", entity_name, "UPDATE",
            old_rule,
            {"prefix": prefix, "sequence_padding": b.sequence_padding, "reset_sequence": bool(b.reset_sequence)},
            user=actor,
        )
    return {"ok": True}


@router.post("/api/numbering-rules/bulk-reset", dependencies=[Depends(require_reserved_role())])
def post_bulk_reset_numbering(b: BulkNumberingResetBody, user: dict = Depends(get_current_user)):
    if not b.entities:
        return {"ok": True, "count": 0}
    
    now = get_current_time_str()
    actor = user.get("username", "system")
    with db() as c:
        for entity in b.entities:
            c.execute(
                "UPDATE numbering_rules SET current_sequence=0, last_period='', updated_at=? "
                "WHERE entity_name=?",
                (now, entity)
            )
        write_audit(
            c, "numbering_rules", "bulk-reset", "UPDATE",
            None, {"entities": list(b.entities)}, user=actor,
        )
    return {"ok": True, "count": len(b.entities)}


# ── TAX BASE CONFIG (TAX-01) ──────────────────────────────────────────────────
# Catatan: _assert_hq_only didefinisikan satu kali di baris 152-154 (bersih, tanpa duplikat).


@router.get("/api/tax-base/ptkp")
def get_tax_ptkp():
    with db() as c:
        # Map DB column 'nominal' to JS 'amount', expose is_active
        res = c.execute("SELECT kode, label, nominal as amount, is_active FROM tax_ptkp ORDER BY nominal ASC").fetchall()
        return rows(res)


@router.put("/api/tax-base/ptkp/batch")
def put_tax_ptkp_batch(items: List[TaxPTKPBody] = Body(...), user: dict = Depends(get_current_user)):
    username = user.get("username", "unknown")
    if not items:
        raise HTTPException(400, "Daftar PTKP tidak boleh kosong.")
    seen = set()
    for item in items:
        clean_kode = item.kode.strip().upper()
        if clean_kode in seen:
            raise HTTPException(400, f"Target duplikat dalam batch: {clean_kode}")
        seen.add(clean_kode)
    with db() as c:
        _assert_hq_only(c)
        existing_ptkp = {}
        for item in items:
            clean_kode = item.kode.strip().upper()
            old_data = row(c.execute("SELECT kode, label, nominal as amount, is_active FROM tax_ptkp WHERE kode = ?", (clean_kode,)).fetchone())
            if not old_data:
                raise HTTPException(404, f"Kode PTKP '{clean_kode}' tidak ditemukan.")
            existing_ptkp[clean_kode] = old_data
        for item in items:
            clean_kode = item.kode.strip().upper()
            old_data = existing_ptkp[clean_kode]
            active_val = 1 if (item.is_active is None or item.is_active) else 0
            if active_val == 0:
                emp_count = _scalar(
                    c,
                    "SELECT COUNT(*) FROM employees WHERE status_ptkp = ? AND status = 'Aktif' AND is_active = 1",
                    (clean_kode,)
                ) or 0
                worker_count = _scalar(
                    c,
                    "SELECT COUNT(*) FROM workers WHERE status_ptkp = ? AND status = 'Aktif' AND is_active = 1",
                    (clean_kode,)
                ) or 0
                total_active = int(emp_count) + int(worker_count)
                if total_active > 0:


                    raise HTTPException(400, f"Status PTKP '{clean_kode}' tidak dapat dinonaktifkan karena sedang digunakan oleh "
                        f"{total_active} karyawan/pekerja aktif ({emp_count} karyawan kantor, {worker_count} pekerja lapangan). "
                        "Alihkan status PTKP mereka terlebih dahulu sebelum menonaktifkan.")

            c.execute(
                "UPDATE tax_ptkp SET label=?, nominal=?, is_active=?, updated_at=CURRENT_TIMESTAMP WHERE kode=?",
                (item.label, item.amount, active_val, clean_kode)
            )
            write_audit(c, table="tax_ptkp", record_id=clean_kode, action="UPDATE", 
                        old_value=old_data, new_value=item.model_dump() if hasattr(item, "model_dump") else item.dict(), user=username)
    return {"ok": True}


@router.put("/api/tax-base/ptkp/{kode:path}")
def put_tax_ptkp(kode: str, b: TaxPTKPBody, user: dict = Depends(get_current_user)):
    kode_clean = kode.strip().upper()
    username = user.get("username", "unknown")
    with db() as c:
        _assert_hq_only(c)
        old_data = row(c.execute("SELECT kode, label, nominal as amount, is_active FROM tax_ptkp WHERE kode = ?", (kode_clean,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Kode PTKP '{kode_clean}' tidak ditemukan.")
            
        active_val = 1 if (b.is_active is None or b.is_active) else 0
        if active_val == 0:
            emp_count = _scalar(
                c,
                "SELECT COUNT(*) FROM employees WHERE status_ptkp = ? AND status = 'Aktif' AND is_active = 1",
                (kode_clean,)
            ) or 0
            worker_count = _scalar(
                c,
                "SELECT COUNT(*) FROM workers WHERE status_ptkp = ? AND status = 'Aktif' AND is_active = 1",
                (kode_clean,)
            ) or 0
            total_active = int(emp_count) + int(worker_count)
            if total_active > 0:
                raise HTTPException(
                    400,
                    f"Status PTKP '{kode_clean}' tidak dapat dinonaktifkan karena sedang digunakan oleh "
                    f"{total_active} karyawan/pekerja aktif ({emp_count} karyawan kantor, {worker_count} pekerja lapangan). "
                    "Alihkan status PTKP mereka terlebih dahulu sebelum menonaktifkan."
                )
        c.execute(
            "UPDATE tax_ptkp SET label=?, nominal=?, is_active=?, updated_at=CURRENT_TIMESTAMP WHERE kode=?",
            (b.label, b.amount, active_val, kode_clean)
        )
        
        new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
        write_audit(c, table="tax_ptkp", record_id=kode_clean, action="UPDATE", old_value=old_data, new_value=new_data, user=username)
    return {"ok": True}


@router.get("/api/tax-base/brackets")
def get_tax_brackets():
    with db() as c:
        # Return raw integer basis points — frontend handles display conversion
        res = c.execute("""
            SELECT id as tier, label, threshold_min as min_amount, threshold_max as max_amount, 
            rate_bp
            FROM tax_brackets ORDER BY threshold_min ASC
        """).fetchall()
        return rows(res)


@router.put("/api/tax-base/brackets/batch")
def put_tax_brackets_batch(items: List[TaxBracketBody] = Body(...), user: dict = Depends(get_current_user)):
    username = user.get("username", "unknown")
    if not items:
        raise HTTPException(400, "Daftar tarif progresif tidak boleh kosong.")
    seen_tiers = set()
    for item in items:
        if item.tier in seen_tiers:
            raise HTTPException(400, f"Tier duplikat dalam batch: {item.tier}")
        seen_tiers.add(item.tier)
    with db() as c:
        _assert_hq_only(c)
        # Ambil seluruh tier aktif yang tersimpan di DB, diurutkan menurut threshold_min ASC
        db_brackets = rows(c.execute(
            "SELECT id as tier, label, threshold_min as min_amount, threshold_max as max_amount, rate_bp "
            "FROM tax_brackets WHERE is_active = 1 ORDER BY threshold_min ASC"
        ).fetchall())
        if not db_brackets:
            raise HTTPException(404, "Data konfigurasi bracket tarif progresif aktif tidak ditemukan.")

        existing_brackets = {b["tier"]: b for b in db_brackets}

        # Validasi bahwa semua tier dalam payload benar-benar terdaftar di DB
        for item in items:
            if item.tier not in existing_brackets:
                raise HTTPException(404, f"Tier bracket PPh21 id={item.tier} tidak ditemukan.")

        # Bentuk merged end-state (keadaan akhir gabungan):
        # Mempertahankan urutan tier kanonikal dari DB (threshold_min ASC), lalu menimpa baris yang ada di payload
        items_by_tier = {item.tier: item for item in items}
        merged_state = []
        for b in db_brackets:
            tier_id = b["tier"]
            if tier_id in items_by_tier:
                item = items_by_tier[tier_id]
                merged_state.append({
                    "tier": tier_id,
                    "label": item.label or f"Tier {tier_id}",
                    "min_amount": item.min_amount,
                    "max_amount": item.max_amount,
                    "rate_bp": item.rate_bp
                })
            else:
                merged_state.append({
                    "tier": tier_id,
                    "label": b["label"],
                    "min_amount": b["min_amount"],
                    "max_amount": b["max_amount"],
                    "rate_bp": b["rate_bp"]
                })

        # Validasi keadaan akhir:
        # 1. Batas individual min vs max
        for br in merged_state:
            tier_id = br["tier"]
            if br["max_amount"] > 0 and br["min_amount"] > br["max_amount"]:
                raise HTTPException(400, f"Tier {tier_id}: Min > Max tidak sah.")

        # 2. Sesuai UU PPh Pasal 17, Lapis 1 (Tier 1) wajib dimulai dari Rp 0 (0 sen) tanpa syarat jumlah item
        if merged_state and merged_state[0]["min_amount"] != 0:
            raise HTTPException(400, "Batas bawah Tarif Progresif Lapis 1 (Tier 1) wajib bernilai 0 sen (Rp 0).")

        # 3. Kontinuitas antartier pada merged state: min tier N harus sama persis dengan max tier N-1
        for i in range(1, len(merged_state)):
            curr = merged_state[i]
            prev = merged_state[i - 1]
            if curr["min_amount"] != prev["max_amount"]:
                raise HTTPException(
                    400,
                    f"Tier {curr['tier']}: Batas bawah harus sama dengan batas atas tier sebelumnya."
                )

        # 4. Lapis terakhir boleh terbuka (max_amount == 0), tapi lapis tengah tidak boleh terbuka
        for i in range(len(merged_state) - 1):
            if merged_state[i]["max_amount"] == 0:
                raise HTTPException(
                    400,
                    f"Tier {merged_state[i]['tier']}: Batas atas terbuka (0) hanya diizinkan untuk lapis terakhir."
                )
        if merged_state[-1]["max_amount"] != 0 and merged_state[-1]["max_amount"] <= merged_state[-1]["min_amount"]:
            raise HTTPException(
                400,
                f"Tier {merged_state[-1]['tier']}: Batas atas lapis terakhir harus 0 (tidak terbatas) atau lebih besar dari batas bawah."
            )

        for item in items:
            tier_id = item.tier
            old_data = existing_brackets[tier_id]
            c.execute(
                """UPDATE tax_brackets SET label=?, threshold_min=?, threshold_max=?, rate_bp=?, 
                   updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                (item.label or f"Tier {tier_id}", item.min_amount, item.max_amount, item.rate_bp, tier_id)
            )
            write_audit(c, table="tax_brackets", record_id=tier_id, action="UPDATE", 
                        old_value=old_data, new_value=item.model_dump() if hasattr(item, "model_dump") else item.dict(), user=username)
    return {"ok": True}


@router.put("/api/tax-base/brackets/{tier}")
def put_tax_bracket(tier: int, b: TaxBracketBody, user: dict = Depends(get_current_user)):
    username = user.get("username", "unknown")
    if b.max_amount > 0 and b.min_amount > b.max_amount:
        raise HTTPException(400, f"Batas minimal (Rp {b.min_amount}) tidak boleh lebih besar dari batas maksimal (Rp {b.max_amount}).")
        
    with db() as c:
        _assert_hq_only(c)
        old_data = row(c.execute("SELECT id as tier, label, threshold_min as min_amount, threshold_max as max_amount, rate_bp FROM tax_brackets WHERE id = ?", (tier,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Tier bracket PPh21 id={tier} tidak ditemukan.")
            
        # Ambil seluruh tier aktif berurutan berdasarkan nilai ambang batas threshold_min ASC
        all_brackets = rows(c.execute(
            "SELECT id as tier, label, threshold_min as min_amount, threshold_max as max_amount, rate_bp "
            "FROM tax_brackets WHERE is_active = 1 ORDER BY threshold_min ASC"
        ).fetchall())

        idx = next((i for i, br in enumerate(all_brackets) if br["tier"] == tier), None)
        if idx is not None:
            # Lapis pertama wajib dimulai dari Rp 0 (0 sen)
            if idx == 0 and b.min_amount != 0:
                raise HTTPException(400, "Batas bawah Tarif Progresif Lapis 1 (Tier 1) wajib bernilai 0 sen (Rp 0).")
            # Kontinuitas dengan tier sebelumnya
            if idx > 0:
                prev_tier = all_brackets[idx - 1]
                if b.min_amount != prev_tier["max_amount"]:


                    raise HTTPException(400, f"Tier {tier}: Batas bawah (Rp {b.min_amount}) harus sama dengan batas atas tier sebelumnya (Rp {prev_tier['max_amount']}).")

            # Kontinuitas dengan tier berikutnya
            if idx < len(all_brackets) - 1:
                next_tier = all_brackets[idx + 1]
                if b.max_amount != next_tier["min_amount"]:


                    raise HTTPException(400, f"Tier {tier}: Batas atas (Rp {b.max_amount}) harus sama dengan batas bawah tier berikutnya (Rp {next_tier['min_amount']}).")

            elif idx == len(all_brackets) - 1:
                # Lapis terakhir (paling atas): batas atas boleh 0 (tidak terbatas)
                if b.max_amount != 0 and b.max_amount <= b.min_amount:
                    raise HTTPException(400, f"Tier {tier}: Batas atas lapis terakhir harus 0 (tidak terbatas) atau lebih besar dari batas bawah.")

        c.execute(
            """UPDATE tax_brackets SET label=?, threshold_min=?, threshold_max=?, rate_bp=?, 
               updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (b.label, b.min_amount, b.max_amount, b.rate_bp, tier)
        )
        
        new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
        write_audit(c, table="tax_brackets", record_id=tier, action="UPDATE", old_value=old_data, new_value=new_data, user=username)
    return {"ok": True}


# ── DB CONFIG ────────────────────────────────────────────────────────────────

@router.get("/api/settings/db-config", dependencies=[Depends(require_reserved_role())])
def get_db_config():
    return load_db_config()


@router.post("/api/settings/db-config", dependencies=[Depends(require_reserved_role())])
def post_db_config(b: DBConfigBody, user: dict = Depends(get_current_user)):
    save_db_config(b.db_folder, b.db_name)
    with db() as c:
        write_audit(
            c, "settings", "db-config", "UPDATE",
            None, {"db_folder": b.db_folder, "db_name": b.db_name},
            user=user.get("username", "system"),
        )
    return {"ok": True}


@router.get("/api/settings/db-info", dependencies=[Depends(require_reserved_role())])
def get_db_info():
    from core.database import DB_PATH, UPLOAD_DIR, BASE_DIR, STATIC
    return {
        "db_path": DB_PATH,
        "upload_dir": UPLOAD_DIR,
        "base_dir": BASE_DIR,
        "static_dir": STATIC
    }


@router.get("/api/settings/browse", dependencies=[Depends(require_reserved_role())])
def get_browse(path: str = "root"):
    return browse_directory(path)


@router.post("/api/settings/ensure-folder", dependencies=[Depends(require_reserved_role())])
def post_ensure_folder(b: EnsureFolderBody, user: dict = Depends(get_current_user)):
    ok = ensure_directory(b.path)
    if not ok:
        raise HTTPException(400, "Gagal membuat folder. Pastikan path valid.")
    with db() as c:
        write_audit(
            c, "settings", "ensure-folder", "INSERT",
            None, {"path": b.path},
            user=user.get("username", "system"),
        )
    return {"ok": True}


@router.get("/api/settings/payment-methods")
def get_payment_methods():
    with db() as c:
        return rows(c.execute("SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash FROM payment_methods WHERE is_active=1 ORDER BY kode").fetchall())


# ── MODULE REGISTRY ──────────────────────────────────────────────────────────

@router.get("/api/module-registry")
def get_module_registry(user: dict = Depends(get_current_user)):
    with db() as c:
        return rows(c.execute("SELECT module_key, label, is_active FROM module_registry ORDER BY label").fetchall())


@router.put("/api/module-registry/{module_key}")
def put_module_registry(module_key: str, b: ModuleRegistryUpdateBody, user: dict = Depends(get_current_user)):
    from core.permissions import is_reserved_role
    if not user or not is_reserved_role(user.get("role")):
        raise HTTPException(403, "Akses ditolak: hanya Owner/Superuser.")

    with db() as c:
        # MODULE-REGISTRY GUARD (audit finding 2026-09-17): endpoint ini semula
        # TANPA autentikasi, TANPA cek role, dan TANPA audit — siapa pun yang
        # bisa mengirim HTTP request dapat mengubah status modul tanpa jejak.
        # Kini wajib token valid + role reserved ('owner'/'admin'), 404 dicek
        # SEBELUM mutasi, dan setiap toggle tercatat di audit_log (fail-closed:
        # audit ikut transaksi yang sama dengan UPDATE).
        old = c.execute(
            "SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)
        ).fetchone()
        if not old:
            raise HTTPException(404, f"Module '{module_key}' tidak ditemukan.")
        c.execute(
            "UPDATE module_registry SET is_active=?, updated_at=CURRENT_TIMESTAMP WHERE module_key=?",
            (b.is_active, module_key)
        )
        write_audit(
            c, table="module_registry", record_id=module_key, action="UPDATE",
            old_value={"is_active": int(old["is_active"])},
            new_value={"is_active": int(b.is_active)},
            user=user["username"],
        )
    return {"ok": True}


# ── UI SETTINGS ──────────────────────────────────────────────────────────────
class UISettingsBody(BaseModel):
    theme: Optional[Dict[str, str]] = None
    custom1: Optional[Dict[str, str]] = None
    custom2: Optional[Dict[str, str]] = None
    
from core.database.app_paths import BASE_DIR
UI_SETTINGS_FILE = os.path.join(BASE_DIR, "config", "ui_settings.json")

@router.get("/api/settings/ui")
def get_ui_settings():
    try:
        import json
        if os.path.exists(UI_SETTINGS_FILE):
            with open(UI_SETTINGS_FILE, "r") as f:
                return json.load(f)
    except Exception as e:
        _log.error(f"Failed to read UI settings: {e}")
    return {"theme": None, "custom1": None, "custom2": None}

@router.post("/api/settings/ui", dependencies=[Depends(require_reserved_role())])
def save_ui_settings(body: UISettingsBody, user: dict = Depends(get_current_user)):
    try:
        import json
        data = {}
        if os.path.exists(UI_SETTINGS_FILE):
            try:
                with open(UI_SETTINGS_FILE, "r") as f:
                    data = json.load(f)
            except:
                pass
        
        if body.theme is not None:
            data["theme"] = body.theme
        if body.custom1 is not None:
            data["custom1"] = body.custom1
        if body.custom2 is not None:
            data["custom2"] = body.custom2
            
        with open(UI_SETTINGS_FILE, "w") as f:
            json.dump(data, f, indent=2)

        with db() as c:
            write_audit(
                c, "settings", "ui_settings", "UPDATE",
                None, {"keys": [k for k in ("theme", "custom1", "custom2") if getattr(body, k) is not None]},
                user=user.get("username", "system"),
            )
            
        return {"status": "ok", "message": "UI Settings saved globally"}
    except Exception as e:
        _log.error(f"Failed to save UI settings: {e}")
        raise HTTPException(status_code=500, detail="Gagal menyimpan UI settings")
