# ==============================================================================
# MASTER REFERENCE: workers, labor_members
# TRANSACTION HEADER: upah_header
# TRANSACTION LINES: upah_lines
# ==============================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
import json

from fastapi import HTTPException

from core import require_setting
from core.enums import SystemModule
from core.audit_service import write_audit
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen, multiply_money, to_sen
from core.settings import get_setting, is_pph21_withholder, get_current_branch_id
from core.utils import iter_chunks, _require_iso_date
from payroll.core.payroll_calculator import calculate_payroll_internal
from payroll.core.validation import parse_json_list_setting
from payroll.domain.payroll_orchestrator import calculate_all
from payroll.repositories import statutory_repo
from payroll.repositories.upah_repo import UpahRepository


_MONEY_KEYS = [
    "upah_harian_default",
    "upah_pokok",
    "upah_lembur_default",
    "lembur",
    "uang_makan_harian",
    "uang_makan",
    "uang_transport",
    "uang_lain",
    "pot_kasbon",
    "pot_lain",
    "pot_bpjs_kes",
    "pot_bpjs_tk",
    "pot_pph21",
    "pot_bpjs_tk_jht",
    "pot_bpjs_tk_jp",
    "pph21_refund_sen",
]

_TAX_KEY_MAP = {
    "upah_pokok": "gaji_pokok",
    "uang_makan": "tunj_makan",
    "uang_transport": "tunj_transport",
    "uang_lain": "tunj_lain",
}


def _canonical_tax_keys(keys):
    return [_TAX_KEY_MAP.get(key, key) for key in keys]


def _status(value):
    normalized = (value or "Posted").title()
    if normalized not in {"Draft", "Posted"}:
        raise HTTPException(400, "Status upah harus Draft atau Posted")
    return normalized


# [OVERRIDE FROZEN FUNCTION: _load_tax_context — T-04 K-07 Zero Silent Fallback]
def _load_tax_context(c):
    base_bpjs, bpjs_err = parse_json_list_setting(c, "dasar_pengenaan_bpjs_upah", "Dasar Pengenaan BPJS Upah")
    base_pph, pph_err = parse_json_list_setting(c, "dasar_pengenaan_pph_upah", "Dasar Pengenaan PPh 21 Upah")
    return {
        "rates": {},
        "base_bpjs": _canonical_tax_keys(base_bpjs) if base_bpjs is not None else None,
        "bpjs_error": bpjs_err,
        "base_pph": _canonical_tax_keys(base_pph) if base_pph is not None else None,
        "pph_error": pph_err,
    }


def _load_worker(c, member_id):
    worker = c.execute(
        """
        SELECT w.kode AS worker_kode, w.upah_harian, w.uang_makan_harian,
               w.upah_lembur_jam, w.npwp_ada, w.ikut_bpjs_kes,
               w.ikut_bpjs_tk, w.status_ptkp, w.kelas_risiko_jkk,
               w.jenis_pegawai, w.tgl_keluar, lm.nama
        FROM labor_members lm
        JOIN workers w ON w.kode=lm.worker_kode
        WHERE lm.id=? AND lm.is_active=1 AND w.is_active=1
        """,
        (member_id,),
    ).fetchone()
    if not worker:
        raise HTTPException(400, f"Member ID {member_id} tidak valid atau sudah dinonaktifkan")
    return worker


def _load_mtd(c, tanggal, worker_kode, base_bpjs, base_pph, exclude_header=""):
    bulan = (tanggal or "")[:7]
    if not bulan:
        return 0, 0, 0, 0, 0

    statutory = c.execute(
        """
        SELECT COUNT(*) AS n,
               COALESCE(SUM(p.current_bruto_sen),0) AS bruto_pph,
               COALESCE(SUM(p.pot_pph21_sen-p.pph21_refund_sen),0) AS pph
        FROM payroll_pph21_results p
        JOIN upah_header uh ON uh.kode=p.upah_header_kode
        WHERE p.person_type='WORKER' AND p.person_kode=?
          AND p.status='Posted' AND p.is_void=0 AND uh.tanggal LIKE ?
          AND (?='' OR p.source_kode!=?)
        """,
        (worker_kode, f"{bulan}%", exclude_header, exclude_header),
    ).fetchone() or {}
    if statutory.get("n"):
        bpjs = c.execute(
            """
            SELECT COALESCE(SUM(b.bruto_bpjs_sen),0) AS bruto_bpjs,
                   COALESCE(SUM(b.pot_bpjs_tk_jht_sen),0) AS jht,
                   COALESCE(SUM(b.pot_bpjs_tk_jp_sen),0) AS jp
            FROM payroll_bpjs_results b
            JOIN upah_header uh ON uh.kode=b.upah_header_kode
            WHERE b.person_type='WORKER' AND b.person_kode=?
              AND b.status='Posted' AND b.is_void=0 AND uh.tanggal LIKE ?
              AND (?='' OR b.source_kode!=?)
            """,
            (worker_kode, f"{bulan}%", exclude_header, exclude_header),
        ).fetchone() or {}
        return (
            bpjs.get("bruto_bpjs") or 0,
            statutory.get("bruto_pph") or 0,
            bpjs.get("jht") or 0,
            bpjs.get("jp") or 0,
            statutory.get("pph") or 0,
        )

    row = c.execute(
        """
        SELECT
            SUM(ul.upah_pokok) AS s_pokok,
            SUM(ul.lembur) AS s_lembur,
            SUM(ul.uang_makan) AS s_makan,
            SUM(ul.uang_transport) AS s_transport,
            SUM(ul.uang_lain) AS s_lain,
            SUM(ul.pot_pph21) AS s_pph21,
            SUM(ul.pot_bpjs_tk_jht) AS s_jht,
            SUM(ul.pot_bpjs_tk_jp) AS s_jp
        FROM upah_lines ul
        JOIN upah_header uh ON uh.kode=ul.header_kode
        LEFT JOIN labor_members lm ON lm.id=ul.member_id
        WHERE COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) = :worker_kode
          AND uh.tanggal LIKE :bulan_like
          AND uh.status='Posted'
          AND (:exclude_header = '' OR uh.kode != :exclude_header)
        """,
        {"worker_kode": worker_kode, "bulan_like": f"{bulan}%", "exclude_header": exclude_header or ""},
    ).fetchone() or {}

    accumulated = {
        "gaji_pokok": row.get("s_pokok") or 0,
        "lembur": row.get("s_lembur") or 0,
        "tunj_makan": row.get("s_makan") or 0,
        "tunj_transport": row.get("s_transport") or 0,
        "tunj_lain": row.get("s_lain") or 0,
    }
    return (
        sum(accumulated.get(key, 0) for key in base_bpjs),
        sum(accumulated.get(key, 0) for key in base_pph),
        row.get("s_jht") or 0,
        row.get("s_jp") or 0,
        row.get("s_pph21") or 0,
    )


def _load_ytd(c, tanggal, worker_kode, exclude_header=""):
    tahun = (tanggal or "")[:4]
    if not tahun:
        return 0, 0, 0
    row = c.execute(
        """
        SELECT COALESCE(SUM(p.current_bruto_sen), 0) AS bruto,
               COALESCE(SUM(p.pot_pph21_sen - p.pph21_refund_sen), 0) AS pph,
               COALESCE(SUM(b.pot_bpjs_tk_jht_sen + b.pot_bpjs_tk_jp_sen), 0) AS bpjs_ee
        FROM payroll_pph21_results p
        LEFT JOIN payroll_bpjs_results b
          ON b.source_type = p.source_type AND b.source_kode = p.source_kode AND b.line_id = p.line_id
         AND b.status = 'Posted' AND b.is_void = 0
        JOIN upah_header uh ON uh.kode = p.upah_header_kode
        WHERE p.person_type = 'WORKER' AND p.person_kode = :worker_kode
          AND p.status = 'Posted' AND p.is_void = 0 AND uh.tanggal LIKE :tahun_like
          AND (:exclude_header = '' OR p.source_kode != :exclude_header)
        """,
        {"worker_kode": worker_kode, "tahun_like": f"{tahun}%", "exclude_header": exclude_header or ""},
    ).fetchone() or {}
    return (
        row.get("bruto") or 0,
        row.get("pph") or 0,
        row.get("bpjs_ee") or 0,
    )


# [OVERRIDE FROZEN FUNCTION: _insert_statutory_snapshot — T-04 K-07 Non-Pemotong Snapshot]
def _insert_statutory_snapshot(c, header, journal_kode, line_id, calculated):
    orch = calculated["orch_res"]
    bpjs_snap = dict(orch["bpjs"])
    if bpjs_snap.get("jkk_risk_class") not in {"1", "2", "3", "4", "5"}:
        bpjs_snap["jkk_risk_class"] = "4"

    pph21_snap = dict(orch["pph21"])
    if pph21_snap.get("metode_pajak") == "NON_PEMOTONG":
        # DDL payroll_pph21_results membatasi metode_pajak pada daftar CHECK; rate_kode='NON_PEMOTONG' menandai non-pemotong.
        jenis_pegawai = calculated["worker"].get("jenis_pegawai") or "Harian"
        hari_pajak = float(pph21_snap.get("jumlah_hari_pajak") or 0)
        pph21_snap["metode_pajak"] = "TER_HARIAN" if (jenis_pegawai != "Tetap" and hari_pajak > 0) else "TER_BULANAN"

    statutory_repo.insert_posted(
        c,
        source_type="UPAH",
        source_kode=header["kode"],
        line_id=line_id,
        person_type="WORKER",
        person_kode=calculated["worker"]["worker_kode"],
        branch_id=header["branch_id"],
        journal_ref_kode=journal_kode,
        bpjs_data=bpjs_snap,
        pph21_data=pph21_snap,
        bpjs_hash=orch["bpjs_input_hash"],
        pph21_hash=orch["pph21_input_hash"],
    )


# [OVERRIDE FROZEN FUNCTION: _calculate_line — T-03 K-06 Saldo Kasbon Konsisten Non-Blocking]
def _calculate_line(c, body, source_line, tax_context, worker, profiles_map, exclude_header="", preloaded=None):
    if not worker:
        raise HTTPException(400, f"Member ID {source_line.member_id} tidak valid atau sudah dinonaktifkan")

    tax_profile = profiles_map.get(worker["worker_kode"])
    if not tax_profile:
        raise HTTPException(400, f"Profil pajak (GROSS/NETT) belum diatur untuk pekerja {worker['worker_kode']}")

    pre = preloaded or {}
    # Override tarif: gunakan nilai frontend secara penuh (single source of truth), termasuk jika diubah menjadi 0
    eff_harian = to_sen(source_line.upah_harian_default)
    eff_lembur = to_sen(source_line.upah_lembur_default)
    eff_makan = to_sen(source_line.uang_makan_harian)
    components = {
        "worker_kode": worker["worker_kode"],
        "u_harian_def_sen": eff_harian,
        "u_pokok_sen": multiply_money(eff_harian, source_line.hari_kerja),
        "u_lembur_def_sen": eff_lembur,
        "u_lembur_sen": multiply_money(eff_lembur, source_line.lembur_jam),
        "u_makan_sen": multiply_money(eff_makan, source_line.hari_kerja),
        "u_trans_sen": to_sen(source_line.uang_transport),
        "u_lain_sen": to_sen(source_line.uang_lain),
        "p_ksb_sen": to_sen(source_line.pot_kasbon),
        "p_lain_sen": to_sen(source_line.pot_lain),
    }

    ikut_bpjs_kes = int(worker.get("ikut_bpjs_kes") or 0)
    ikut_bpjs_tk = int(worker.get("ikut_bpjs_tk") or 0)
    if (ikut_bpjs_kes == 1 or ikut_bpjs_tk == 1) and tax_context.get("bpjs_error"):
        raise HTTPException(400, tax_context["bpjs_error"])

    raw_jkk = str(worker.get("kelas_risiko_jkk") or "").strip()
    if ikut_bpjs_tk == 1 and raw_jkk not in {"1", "2", "3", "4", "5"}:
        raise HTTPException(
            400,
            f"Kelas Risiko JKK pekerja '{worker['worker_kode']}' belum diisi atau tidak valid ('{raw_jkk}'). "
            "Lengkapi di Master Pekerja terlebih dahulu.",
        )

    is_withholder = pre["is_withholder"] if "is_withholder" in pre else is_pph21_withholder(c)
    if is_withholder and tax_context.get("pph_error"):
        raise HTTPException(400, tax_context["pph_error"])

    effective_ptkp = (tax_profile.get("status_ptkp") or "").strip()
    if is_withholder and (not effective_ptkp or effective_ptkp == "-"):
        raise HTTPException(
            400,
            f"Status PTKP pekerja '{worker['worker_kode']}' belum diisi. "
            "Lengkapi Status PTKP di Master Pekerja terlebih dahulu karena perusahaan berstatus Pemotong PPh 21.",
        )

    active_base_bpjs = (tax_context.get("base_bpjs") or []) if (ikut_bpjs_kes == 1 or ikut_bpjs_tk == 1) else []
    active_base_pph = (tax_context.get("base_pph") or []) if is_withholder else []

    canonical = {
        "gaji_pokok": components["u_pokok_sen"],
        "lembur": components["u_lembur_sen"],
        "tunj_makan": components["u_makan_sen"],
        "tunj_transport": components["u_trans_sen"],
        "tunj_lain": components["u_lain_sen"],
    }
    bruto_bpjs_sen = sum(canonical.get(k, 0) for k in active_base_bpjs) if active_base_bpjs else 0
    bruto_pph_sen = sum(canonical.get(k, 0) for k in active_base_pph) if active_base_pph else 0
    if "mtd_resolver" in pre:
        mtd_bpjs, mtd_pph, _mtd_jht, _mtd_jp, mtd_tax = pre["mtd_resolver"](
            worker["worker_kode"], active_base_bpjs, active_base_pph
        )
    else:
        mtd_bpjs, mtd_pph, _mtd_jht, _mtd_jp, mtd_tax = _load_mtd(
            c, body.tanggal, worker["worker_kode"],
            active_base_bpjs, active_base_pph, exclude_header,
        )
    if "ytd" in pre:
        ytd_bruto, ytd_tax, ytd_bpjs_ee = pre["ytd"]
    else:
        ytd_bruto, ytd_tax, ytd_bpjs_ee = _load_ytd(
            c, body.tanggal, worker["worker_kode"], exclude_header
        )
    is_resigning = bool(
        worker.get("tgl_keluar") and str(worker["tgl_keluar"])[:7] == (body.tanggal or "")[:7]
    )
    masa_terakhir = (body.tanggal or "")[5:7] == "12" or is_resigning
    bulan_berjalan = int((body.tanggal or "2026-01-01")[5:7]) if (body.tanggal and len(body.tanggal) >= 7) else 12
    masa_pajak_count = bulan_berjalan if is_resigning else 12
    jumlah_hari_pajak = source_line.hari_kerja_aktual or source_line.hari_kerja
    # Fix: minimum 1 hari pajak jika ada pendapatan (skenario lembur tanpa hari kerja reguler)
    if jumlah_hari_pajak <= 0 and (bruto_bpjs_sen > 0 or bruto_pph_sen > 0):
        jumlah_hari_pajak = 1.0

    # [OVERRIDE FROZEN FUNCTION: _calculate_line — Wave 3A F-05A-07 Murni Master npwp_ada]
    raw_npwp_ada = worker.get("npwp_ada")
    if isinstance(raw_npwp_ada, bool) or raw_npwp_ada not in (0, 1):
        raise HTTPException(
            400,
            f"Status NPWP pekerja '{worker['worker_kode']}' tidak valid atau belum diatur ({raw_npwp_ada!r}).",
        )
    npwp_ada = int(raw_npwp_ada)

    try:
        orch_res = calculate_all(
            c=c,
            source_type="UPAH",
            jenis_pegawai=worker.get("jenis_pegawai") or "Harian",
            person_kode=worker["worker_kode"],
            tanggal=body.tanggal,
            kelas_risiko_jkk=raw_jkk,
            ikut_bpjs_kes=ikut_bpjs_kes,
            ikut_bpjs_tk=ikut_bpjs_tk,
            status_ptkp=effective_ptkp,
            npwp_ada=npwp_ada,
            hitung_pph21=is_withholder,
            bruto_bpjs_sen=bruto_bpjs_sen,
            bruto_pph_sen=bruto_pph_sen,
            masa_terakhir=masa_terakhir,
            jumlah_hari_pajak=jumlah_hari_pajak,
            mtd_bruto_bpjs_before_sen=mtd_bpjs,
            mtd_bruto_pph_before_sen=mtd_pph,
            mtd_tax_paid_before_sen=mtd_tax,
            ytd_bruto_before_sen=ytd_bruto,
            ytd_tax_paid_before_sen=ytd_tax,
            bpjs_ee_setahun_sen=ytd_bpjs_ee,
            masa_pajak_count=masa_pajak_count,
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, str(exc))

    if not is_withholder:
        orch_res["pph21"]["pot_pph21_sen"] = 0
        orch_res["pph21"]["pph21_refund_sen"] = 0
        orch_res["pph21"]["current_dpp_sen"] = 0
        orch_res["pph21"]["rate_applied_bp"] = 0

    pot_pph_real = orch_res["pph21"]["pot_pph21_sen"]
    if not is_withholder:
        pot_pph_potong_karyawan = 0
        pot_pph_beban_perusahaan = 0
    elif tax_profile["skema_pemotongan"] == "GROSS":
        pot_pph_potong_karyawan = pot_pph_real
        pot_pph_beban_perusahaan = 0
    else:
        pot_pph_potong_karyawan = 0
        pot_pph_beban_perusahaan = pot_pph_real

    tax = {
        "pot_bpjs_kes": orch_res["bpjs"]["pot_bpjs_kes_sen"],
        "pot_bpjs_tk": orch_res["bpjs"]["pot_bpjs_tk_jht_sen"] + orch_res["bpjs"]["pot_bpjs_tk_jp_sen"],
        "pot_pph21": pot_pph_potong_karyawan,
        "pot_bpjs_tk_jht": orch_res["bpjs"]["pot_bpjs_tk_jht_sen"],
        "pot_bpjs_tk_jp": orch_res["bpjs"]["pot_bpjs_tk_jp_sen"],
        "pot_bpjs_kes_er": orch_res["bpjs"]["pot_bpjs_kes_er_sen"],
        "pot_bpjs_tk_er": orch_res["bpjs"]["pot_bpjs_tk_jht_er_sen"] + orch_res["bpjs"]["pot_bpjs_tk_jp_er_sen"] + orch_res["bpjs"]["pot_bpjs_tk_jkk_er_sen"] + orch_res["bpjs"]["pot_bpjs_tk_jkm_er_sen"],
        "pot_bpjs_tk_jht_er": orch_res["bpjs"]["pot_bpjs_tk_jht_er_sen"],
        "pot_bpjs_tk_jp_er": orch_res["bpjs"]["pot_bpjs_tk_jp_er_sen"],
        "pot_bpjs_tk_jkk_er": orch_res["bpjs"]["pot_bpjs_tk_jkk_er_sen"],
        "pot_bpjs_tk_jkm_er": orch_res["bpjs"]["pot_bpjs_tk_jkm_er_sen"],
        "pot_pph21_er": pot_pph_beban_perusahaan,
        "pph21_refund": orch_res["pph21"].get("pph21_refund_sen", 0),
        "pph21_refund_employee": (
            orch_res["pph21"].get("pph21_refund_sen", 0)
            if tax_profile["skema_pemotongan"] == "GROSS" else 0
        ),
        "pph21_refund_er": (
            orch_res["pph21"].get("pph21_refund_sen", 0)
            if tax_profile["skema_pemotongan"] == "NETT" else 0
        ),
    }
    components.update(
        {
            "pot_pph21_sen": tax["pot_pph21"],
            "pot_bpjs_kes_sen": tax["pot_bpjs_kes"],
            "pot_bpjs_tk_sen": tax["pot_bpjs_tk"],
            "pot_bpjs_tk_jht_sen": tax["pot_bpjs_tk_jht"],
            "pot_bpjs_tk_jp_sen": tax["pot_bpjs_tk_jp"],
        }
    )
    result = calculate_payroll_internal(
        {
            "gaji_pokok": components["u_pokok_sen"],
            "tunj_jabatan": 0,
            "tunj_makan": components["u_makan_sen"],
            "tunj_transport": components["u_trans_sen"],
            "lembur": components["u_lembur_sen"],
            "tunj_lain": components["u_lain_sen"],
            "pot_kasbon": components["p_ksb_sen"],
            "pot_lain": components["p_lain_sen"],
            "pot_bpjs_kes": tax["pot_bpjs_kes"],
            "pot_bpjs_tk": tax["pot_bpjs_tk"],
            "pot_pph21": tax["pot_pph21"],
        },
        tax_context["rates"],
    )
    if tax["pph21_refund_employee"]:
        result["cash_out_sen"] += tax["pph21_refund_employee"]
        result["netto_raw_sen"] += tax["pph21_refund_employee"]
    if result["netto_raw_sen"] < 0:
        raise HTTPException(
            400,
            f"Total potongan melebihi pendapatan pekerja {worker['worker_kode']}",
        )

    p_ksb_sen = components["p_ksb_sen"]
    total_p_ksb_sen = pre.get("total_pot_kasbon", p_ksb_sen)
    is_kasbon_exceeded = False
    kasbon_warning = None
    if "saldo_kasbon" in pre:
        saldo_as_of = pre["saldo_kasbon"]
    else:
        from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
        branch_id = get_current_branch_id(c)
        akun_kasbon = get_akun_kasbon_by_tipe(c, "TUKANG")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=None,
            worker_kode=worker["worker_kode"],
            branch_id=branch_id,
            as_of_date=body.tanggal,
            exclude_source_kode=exclude_header,
        )
    effective_p_ksb_sen = max(p_ksb_sen, total_p_ksb_sen)
    if p_ksb_sen > 0 and effective_p_ksb_sen > saldo_as_of:
        is_kasbon_exceeded = True
        kasbon_warning = (
            f"Potongan kasbon (Rp {from_sen(effective_p_ksb_sen):,}) melebihi saldo kasbon tercatat "
            f"per {body.tanggal} (tersedia: Rp {from_sen(saldo_as_of):,})."
        )

    line = source_line.model_copy(
        update={
            "upah_harian_default": from_sen(components["u_harian_def_sen"]),
            "upah_pokok": from_sen(components["u_pokok_sen"]),
            "upah_lembur_default": from_sen(components["u_lembur_def_sen"]),
            "lembur": from_sen(components["u_lembur_sen"]),
            "uang_makan": from_sen(components["u_makan_sen"]),
            "pot_bpjs_kes": from_sen(tax["pot_bpjs_kes"]),
            "pot_bpjs_tk": from_sen(tax["pot_bpjs_tk"]),
            "pot_pph21": from_sen(tax["pot_pph21"]),
        }
    )
    output = line.model_dump()
    output.update(
        {
            "member_nama": worker["nama"],
            "worker_kode": worker["worker_kode"],
            "uang_makan_harian": from_sen(eff_makan),
            "pot_bpjs_tk_jht": from_sen(tax["pot_bpjs_tk_jht"]),
            "pot_bpjs_tk_jp": from_sen(tax["pot_bpjs_tk_jp"]),
            "take_home_pay": from_sen(result["cash_out_sen"]),
            "pph21_refund": from_sen(tax["pph21_refund_employee"]),
            "saldo_kasbon_as_of": from_sen(saldo_as_of),
            "is_kasbon_exceeded": is_kasbon_exceeded,
            "kasbon_warning": kasbon_warning,
        }
    )
    return {
        "line": line,
        "output": output,
        "components": components,
        "tax": tax,
        "result": result,
        "worker": worker,
        "orch_res": orch_res,
    }


def _calculate_lines(c, body, exclude_header=""):
    if not body.lines:
        return []

    context = _load_tax_context(c)

    member_ids = sorted({line.member_id for line in body.lines if line.member_id is not None})
    workers_map = {}
    for chunk in iter_chunks(member_ids, 500):
        ph = ",".join("?" for _ in chunk)
        workers_raw = c.execute(
            f"""
            SELECT lm.id AS member_id, w.kode AS worker_kode, w.upah_harian, w.uang_makan_harian,
                   w.upah_lembur_jam, w.npwp_ada, w.ikut_bpjs_kes,
                   w.ikut_bpjs_tk, w.status_ptkp, w.kelas_risiko_jkk,
                   w.jenis_pegawai, w.tgl_keluar, lm.nama
            FROM labor_members lm
            JOIN workers w ON w.kode=lm.worker_kode
            WHERE lm.id IN ({ph}) AND lm.is_active=1 AND w.is_active=1
            """,
            tuple(chunk),
        ).fetchall()
        for w in workers_raw:
            workers_map[w["member_id"]] = w

    worker_kodes = sorted({w["worker_kode"] for w in workers_map.values() if w.get("worker_kode")})
    profiles_map = {}
    for chunk in iter_chunks(worker_kodes, 500):
        wk_ph = ",".join("?" for _ in chunk)
        profiles_raw = c.execute(
            f"""
            SELECT person_kode, skema_pemotongan, status_ptkp, npwp
            FROM personnel_tax_profiles
            WHERE is_active=1 AND person_kode IN ({wk_ph})
              AND berlaku_mulai <= ? AND (berlaku_sampai IS NULL OR berlaku_sampai >= ?)
            """,
            (*chunk, body.tanggal, body.tanggal),
        ).fetchall()
        for p in profiles_raw:
            profiles_map[p["person_kode"]] = p

    is_withholder = is_pph21_withholder(c)
    branch_id = get_current_branch_id(c)
    from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
    akun_kasbon = get_akun_kasbon_by_tipe(c, "TUKANG")

    bulan = (body.tanggal or "")[:7]
    tahun = (body.tanggal or "")[:4]

    statutory_mtd_map = {}
    bpjs_mtd_map = {}
    upah_mtd_map = {}
    if bulan and worker_kodes:
        for chunk in iter_chunks(worker_kodes, 500):
            wk_ph = ",".join("?" for _ in chunk)
            for sr in c.execute(
                f"""
                SELECT p.person_kode, COUNT(*) AS n,
                       COALESCE(SUM(p.current_bruto_sen), 0) AS bruto_pph,
                       COALESCE(SUM(p.pot_pph21_sen - p.pph21_refund_sen), 0) AS pph
                FROM payroll_pph21_results p
                JOIN upah_header uh ON uh.kode = p.upah_header_kode
                WHERE p.person_type = 'WORKER' AND p.person_kode IN ({wk_ph})
                  AND p.status = 'Posted' AND p.is_void = 0 AND uh.tanggal LIKE ?
                  AND (? = '' OR p.source_kode != ?)
                GROUP BY p.person_kode
                """,
                tuple(list(chunk) + [f"{bulan}%", exclude_header or "", exclude_header or ""]),
            ).fetchall():
                if sr["n"]:
                    statutory_mtd_map[sr["person_kode"]] = sr

            stat_chunk = [wk for wk in chunk if wk in statutory_mtd_map]
            non_stat_chunk = [wk for wk in chunk if wk not in statutory_mtd_map]
            if stat_chunk:
                s_ph = ",".join("?" for _ in stat_chunk)
                for br in c.execute(
                    f"""
                    SELECT b.person_kode,
                           COALESCE(SUM(b.bruto_bpjs_sen), 0) AS bruto_bpjs,
                           COALESCE(SUM(b.pot_bpjs_tk_jht_sen), 0) AS jht,
                           COALESCE(SUM(b.pot_bpjs_tk_jp_sen), 0) AS jp
                    FROM payroll_bpjs_results b
                    JOIN upah_header uh ON uh.kode = b.upah_header_kode
                    WHERE b.person_type = 'WORKER' AND b.person_kode IN ({s_ph})
                      AND b.status = 'Posted' AND b.is_void = 0 AND uh.tanggal LIKE ?
                      AND (? = '' OR b.source_kode != ?)
                    GROUP BY b.person_kode
                    """,
                    tuple(stat_chunk + [f"{bulan}%", exclude_header or "", exclude_header or ""]),
                ).fetchall():
                    bpjs_mtd_map[br["person_kode"]] = br
            if non_stat_chunk:
                ns_ph = ",".join("?" for _ in non_stat_chunk)
                for ur in c.execute(
                    f"""
                    SELECT COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) AS wk,
                           SUM(ul.upah_pokok) AS s_pokok,
                           SUM(ul.lembur) AS s_lembur,
                           SUM(ul.uang_makan) AS s_makan,
                           SUM(ul.uang_transport) AS s_transport,
                           SUM(ul.uang_lain) AS s_lain,
                           SUM(ul.pot_pph21) AS s_pph21,
                           SUM(ul.pot_bpjs_tk_jht) AS s_jht,
                           SUM(ul.pot_bpjs_tk_jp) AS s_jp
                    FROM upah_lines ul
                    JOIN upah_header uh ON uh.kode = ul.header_kode
                    LEFT JOIN labor_members lm ON lm.id = ul.member_id
                    WHERE COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) IN ({ns_ph})
                      AND uh.tanggal LIKE ?
                      AND uh.status = 'Posted'
                      AND (? = '' OR uh.kode != ?)
                    GROUP BY COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode)
                    """,
                    tuple(non_stat_chunk + [f"{bulan}%", exclude_header or "", exclude_header or ""]),
                ).fetchall():
                    upah_mtd_map[ur["wk"]] = ur

    def _mtd_resolver(wk_kode, base_bpjs, base_pph):
        if not bulan:
            return 0, 0, 0, 0, 0
        stat = statutory_mtd_map.get(wk_kode)
        if stat:
            bpjs = bpjs_mtd_map.get(wk_kode) or {}
            return (
                bpjs.get("bruto_bpjs") or 0,
                stat.get("bruto_pph") or 0,
                bpjs.get("jht") or 0,
                bpjs.get("jp") or 0,
                stat.get("pph") or 0,
            )
        ur = upah_mtd_map.get(wk_kode) or {}
        accumulated = {
            "gaji_pokok": ur.get("s_pokok") or 0,
            "lembur": ur.get("s_lembur") or 0,
            "tunj_makan": ur.get("s_makan") or 0,
            "tunj_transport": ur.get("s_transport") or 0,
            "tunj_lain": ur.get("s_lain") or 0,
        }
        return (
            sum(accumulated.get(key, 0) for key in base_bpjs),
            sum(accumulated.get(key, 0) for key in base_pph),
            ur.get("s_jht") or 0,
            ur.get("s_jp") or 0,
            ur.get("s_pph21") or 0,
        )

    ytd_map = {wk: (0, 0, 0) for wk in worker_kodes}
    if tahun and worker_kodes:
        for chunk in iter_chunks(worker_kodes, 500):
            wk_ph = ",".join("?" for _ in chunk)
            for yr in c.execute(
                f"""
                SELECT p.person_kode,
                       COALESCE(SUM(p.current_bruto_sen), 0) AS bruto,
                       COALESCE(SUM(p.pot_pph21_sen - p.pph21_refund_sen), 0) AS pph,
                       COALESCE(SUM(b.pot_bpjs_tk_jht_sen + b.pot_bpjs_tk_jp_sen), 0) AS bpjs_ee
                FROM payroll_pph21_results p
                LEFT JOIN payroll_bpjs_results b
                  ON b.source_type = p.source_type AND b.source_kode = p.source_kode AND b.line_id = p.line_id
                 AND b.status = 'Posted' AND b.is_void = 0
                JOIN upah_header uh ON uh.kode = p.upah_header_kode
                WHERE p.person_type = 'WORKER' AND p.person_kode IN ({wk_ph})
                  AND p.status = 'Posted' AND p.is_void = 0 AND uh.tanggal LIKE ?
                  AND (? = '' OR p.source_kode != ?)
                GROUP BY p.person_kode
                """,
                tuple(list(chunk) + [f"{tahun}%", exclude_header or "", exclude_header or ""]),
            ).fetchall():
                ytd_map[yr["person_kode"]] = (
                    int(yr["bruto"] or 0),
                    int(yr["pph"] or 0),
                    int(yr["bpjs_ee"] or 0),
                )

    kasbon_map = {}
    if worker_kodes and akun_kasbon:
        date_cond = " AND jh.tanggal <= ?" if body.tanggal else ""
        excl_cond = " AND COALESCE(jh.source_kode, '') != ?" if exclude_header else ""
        extra_params = []
        if body.tanggal:
            extra_params.append(body.tanggal)
        if exclude_header:
            extra_params.append(exclude_header)
        for chunk in iter_chunks(worker_kodes, 500):
            wk_ph = ",".join("?" for _ in chunk)
            for kr in c.execute(
                f"""
                SELECT jl.worker_kode,
                       COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                WHERE jl.coa_kode = ?
                  AND jl.worker_kode IN ({wk_ph})
                  AND jl.branch_id = ?
                  AND jh.branch_id = ?
                  AND jh.is_void = 0
                  AND COALESCE(jh.void_at, '') = ''
                  AND COALESCE(jh.reversal_of_kode, '') = ''
                  {date_cond}
                  {excl_cond}
                GROUP BY jl.worker_kode
                """,
                tuple([akun_kasbon] + chunk + [branch_id, branch_id] + extra_params),
            ).fetchall():
                kasbon_map[kr["worker_kode"]] = int(kr["saldo_sen"] or 0)

    worker_pot_totals = {}
    for line in body.lines:
        w_row = workers_map.get(line.member_id)
        if w_row:
            wk_k = w_row["worker_kode"]
            worker_pot_totals[wk_k] = worker_pot_totals.get(wk_k, 0) + to_sen(line.pot_kasbon)

    def _build_preloaded(w_row):
        if not w_row:
            return None
        wk_k = w_row["worker_kode"]
        return {
            "is_withholder": is_withholder,
            "mtd_resolver": _mtd_resolver,
            "ytd": ytd_map.get(wk_k, (0, 0, 0)),
            "saldo_kasbon": kasbon_map.get(wk_k, 0),
            "total_pot_kasbon": worker_pot_totals.get(wk_k, 0),
        }

    return [
        _calculate_line(
            c, body, line, context, workers_map.get(line.member_id), profiles_map, exclude_header,
            preloaded=_build_preloaded(workers_map.get(line.member_id)),
        )
        for line in body.lines
    ]


def _journal_accounts(c, tipe_upah, calculated):
    accounts = {
        "upah": require_setting(
            c, "akun_tk_borongan" if tipe_upah == "BORONGAN" else "akun_tk_langsung"
        ),
        "hutang": require_setting(c, "akun_hutang_upah_tk", "Hutang Upah Tenaga Kerja"),
    }
    used = lambda key: any(item["tax"].get(key, 0) for item in calculated)
    comps = lambda key: any(item["components"].get(key, 0) for item in calculated)
    if comps("p_ksb_sen") or any(item["result"].get("new_receivable_sen", 0) for item in calculated):
        accounts["kasbon"] = require_setting(c, "akun_kasbon_tk")
    if comps("p_lain_sen"):
        val_tk = get_setting(c, "akun_potongan_lain_tk")
        accounts["pot_lain"] = val_tk if (val_tk and val_tk.strip()) else require_setting(c, "akun_potongan_lain", "Potongan Lain (Kantor/TK)")
    if used("pot_pph21") or used("pot_pph21_er") or used("pph21_refund"):
        accounts["pph21"] = require_setting(c, "akun_pph21")
    if used("pot_pph21_er") or used("pph21_refund_er"):
        accounts["beban_pph21"] = require_setting(c, "akun_beban_pph21")
    if used("pot_bpjs_kes") or used("pot_bpjs_kes_er"):
        accounts["bpjs_kes"] = require_setting(c, "akun_hutang_bpjs_kes")
    if used("pot_bpjs_kes_er"):
        accounts["beban_bpjs_kes"] = require_setting(c, "akun_beban_bpjs_kes")

    # [OVERRIDE FROZEN FUNCTION: _journal_accounts — T-04 K-07 Cabut Silent Fallback JHT]
    if used("pot_bpjs_tk") or used("pot_bpjs_tk_er"):
        accounts["bpjs_tk"] = require_setting(c, "akun_hutang_bpjs_tk", "Hutang BPJS Ketenagakerjaan (Lapangan)")
    if used("pot_bpjs_tk_er"):
        accounts["beban_bpjs_tk"] = require_setting(c, "akun_beban_bpjs_tk", "Beban BPJS Ketenagakerjaan (Lapangan)")

    tk_liability_subs = {
        "pot_bpjs_tk_jht": ("hutang_jht", "akun_hutang_bpjs_tk_jht"),
        "pot_bpjs_tk_jp": ("hutang_jp", "akun_hutang_bpjs_tk_jp"),
        "pot_bpjs_tk_jht_er": ("hutang_jht", "akun_hutang_bpjs_tk_jht"),
        "pot_bpjs_tk_jp_er": ("hutang_jp", "akun_hutang_bpjs_tk_jp"),
        "pot_bpjs_tk_jkk_er": ("hutang_jkk", "akun_hutang_bpjs_tk_jkk"),
        "pot_bpjs_tk_jkm_er": ("hutang_jkm", "akun_hutang_bpjs_tk_jkm"),
    }
    for tax_key, (acc_key, setting_name) in tk_liability_subs.items():
        if used(tax_key):
            accounts[acc_key] = (get_setting(c, setting_name) or "").strip() or accounts.get("bpjs_tk") or require_setting(c, setting_name)

    tk_expense_subs = {
        "pot_bpjs_tk_jht_er": ("beban_jht", "akun_beban_bpjs_tk_jht"),
        "pot_bpjs_tk_jp_er": ("beban_jp", "akun_beban_bpjs_tk_jp"),
        "pot_bpjs_tk_jkk_er": ("beban_jkk", "akun_beban_bpjs_tk_jkk"),
        "pot_bpjs_tk_jkm_er": ("beban_jkm", "akun_beban_bpjs_tk_jkm"),
    }
    for tax_key, (acc_key, setting_name) in tk_expense_subs.items():
        if used(tax_key):
            accounts[acc_key] = (get_setting(c, setting_name) or "").strip() or accounts.get("beban_bpjs_tk") or require_setting(c, setting_name)
    return accounts


def _append_journal_lines(c, lines, calculated, accounts, cost_center=""):
    comps = calculated["components"]
    tax = calculated["tax"]
    result = calculated["result"]
    worker_kode = calculated["worker"]["worker_kode"]
    bruto = sum(
        comps[key]
        for key in ("u_pokok_sen", "u_lembur_sen", "u_makan_sen", "u_trans_sen", "u_lain_sen")
    )

    if bruto:
        lines.append(JournalLine(accounts["upah"], debit=from_sen(bruto), worker_kode=worker_kode, cost_center=cost_center or ''))
    if comps["p_ksb_sen"]:
        lines.append(JournalLine(accounts["kasbon"], kredit=from_sen(comps["p_ksb_sen"]), worker_kode=worker_kode))
    if comps["p_lain_sen"]:
        lines.append(JournalLine(accounts["pot_lain"], kredit=from_sen(comps["p_lain_sen"]), worker_kode=worker_kode))
    if tax["pot_pph21"]:
        lines.append(JournalLine(accounts["pph21"], kredit=from_sen(tax["pot_pph21"]), worker_kode=worker_kode))
    if tax["pot_bpjs_kes"]:
        lines.append(JournalLine(accounts["bpjs_kes"], kredit=from_sen(tax["pot_bpjs_kes"]), worker_kode=worker_kode))
    if tax["pot_bpjs_tk_jht"]:
        lines.append(JournalLine(accounts["hutang_jht"], kredit=from_sen(tax["pot_bpjs_tk_jht"]), worker_kode=worker_kode))
    if tax["pot_bpjs_tk_jp"]:
        lines.append(JournalLine(accounts["hutang_jp"], kredit=from_sen(tax["pot_bpjs_tk_jp"]), worker_kode=worker_kode))
    if tax["pot_bpjs_kes_er"]:
        lines.append(JournalLine(accounts["beban_bpjs_kes"], debit=from_sen(tax["pot_bpjs_kes_er"]), worker_kode=worker_kode))
        lines.append(JournalLine(accounts["bpjs_kes"], kredit=from_sen(tax["pot_bpjs_kes_er"]), worker_kode=worker_kode))
    for tax_key, expense_key, liability_key in (
        ("pot_bpjs_tk_jht_er", "beban_jht", "hutang_jht"),
        ("pot_bpjs_tk_jp_er", "beban_jp", "hutang_jp"),
        ("pot_bpjs_tk_jkk_er", "beban_jkk", "hutang_jkk"),
        ("pot_bpjs_tk_jkm_er", "beban_jkm", "hutang_jkm"),
    ):
        amount = tax.get(tax_key, 0)
        if amount:
            lines.append(JournalLine(accounts[expense_key], debit=from_sen(amount), worker_kode=worker_kode))
            lines.append(JournalLine(accounts[liability_key], kredit=from_sen(amount), worker_kode=worker_kode))
    if tax.get("pot_pph21_er"):
        lines.append(JournalLine(accounts["beban_pph21"], debit=from_sen(tax["pot_pph21_er"]), worker_kode=worker_kode))
        lines.append(JournalLine(accounts["pph21"], kredit=from_sen(tax["pot_pph21_er"]), worker_kode=worker_kode))
    if tax.get("pph21_refund"):
        lines.append(JournalLine(accounts["pph21"], debit=from_sen(tax["pph21_refund"]), worker_kode=worker_kode))
        if tax.get("pph21_refund_er"):
            lines.append(JournalLine(accounts["beban_pph21"], kredit=from_sen(tax["pph21_refund_er"]), worker_kode=worker_kode))
    if result["new_receivable_sen"]:
        receivable = accounts["kasbon"]
        lines.append(JournalLine(receivable, debit=from_sen(result["new_receivable_sen"]), worker_kode=worker_kode))
    if result["cash_out_sen"]:
        lines.append(JournalLine(accounts["hutang"], kredit=from_sen(result["cash_out_sen"]), worker_kode=worker_kode))


def _convert_stored_lines(lines):
    for line in lines:
        for key in _MONEY_KEYS:
            if key in line and line[key] is not None:
                line[key] = from_sen(line[key])
        gross = sum(
            line.get(key, from_sen(0))
            for key in ("upah_pokok", "lembur", "uang_makan", "uang_transport", "uang_lain")
        )
        deductions = sum(
            line.get(key, from_sen(0))
            for key in ("pot_kasbon", "pot_lain", "pot_bpjs_kes", "pot_bpjs_tk", "pot_pph21")
        )
        line["take_home_pay"] = gross - deductions + line.get("pph21_refund_sen", from_sen(0))
    return lines


# [OVERRIDE FROZEN FUNCTION: _enforce_kasbon_post_guard — Wave 2B-2 F-05A-02 Hard Guard Anti-Saldo Kasbon Minus]
def _enforce_kasbon_post_guard(c, body, exclude_header=""):
    pot_by_worker = {}
    for line in body.lines:
        p_ksb_sen = to_sen(line.pot_kasbon)
        if p_ksb_sen < 0:
            raise HTTPException(400, "Potongan kasbon tidak boleh bernilai negatif.")
        if p_ksb_sen == 0:
            continue
        worker = _load_worker(c, line.member_id)
        wk = worker["worker_kode"]
        pot_by_worker[wk] = pot_by_worker.get(wk, 0) + p_ksb_sen

    if not pot_by_worker:
        return

    tanggal = _require_iso_date(body.tanggal)
    branch_id = get_current_branch_id(c)
    from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
    akun_kasbon = get_akun_kasbon_by_tipe(c, "TUKANG")

    for worker_kode in sorted(pot_by_worker.keys()):
        total_pot_sen = pot_by_worker[worker_kode]
        c.lock_transaction_key(f"kasbon-balance:{branch_id}:WORKER:{worker_kode}:{akun_kasbon}")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=None,
            worker_kode=worker_kode,
            branch_id=branch_id,
            as_of_date=tanggal,
            exclude_source_kode=exclude_header,
        )
        saldo_total = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=None,
            worker_kode=worker_kode,
            branch_id=branch_id,
            as_of_date=None,
            exclude_source_kode=exclude_header,
        )
        if total_pot_sen > saldo_as_of:
            raise HTTPException(
                400,
                f"Potongan kasbon pekerja '{worker_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi saldo kasbon aktif per {tanggal} (tersedia: Rp {from_sen(saldo_as_of):,}).",
            )
        if total_pot_sen > saldo_total:
            raise HTTPException(
                400,
                f"Potongan kasbon pekerja '{worker_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi sisa saldo kasbon keseluruhan (tersedia: Rp {from_sen(saldo_total):,}).",
            )


class UpahService:
    @staticmethod
    def get_upah(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
        headers = UpahRepository.get_headers(
            c, group_id, cost_center, from_date, to_date, limit
        )
        for header in headers:
            lines = _convert_stored_lines(UpahRepository.get_lines(c, header["kode"]))
            header["total_take_home"] = sum(
                (line["take_home_pay"] for line in lines), from_sen(0)
            )
            header["lines"] = lines
        return headers

    @staticmethod
    def get_upah_detail(c, header_kode):
        header = UpahRepository.get_header_by_kode(c, header_kode)
        if not header:
            raise HTTPException(404, "Data upah tidak ditemukan")
        header["lines"] = _convert_stored_lines(
            UpahRepository.get_lines(c, header_kode)
        )
        header["total_take_home"] = sum(
            (line["take_home_pay"] for line in header["lines"]), from_sen(0)
        )
        return header

    @staticmethod
    def calculate_upah(c, body):
        group = c.execute(
            "SELECT is_active FROM labor_groups WHERE id=?", (body.group_id,)
        ).fetchone()
        if not group or not group["is_active"]:
            raise HTTPException(400, "Grup pekerja tidak ditemukan atau sudah dinonaktifkan")
        calculated = _calculate_lines(c, body, body.no_dokumen or "")
        output = body.model_dump()
        output["lines"] = [item["output"] for item in calculated]
        output["total_take_home"] = sum(
            (item["output"]["take_home_pay"] for item in calculated), from_sen(0)
        )
        return output

    @staticmethod
    def post_upah(c, body, actor: str = 'system'):
        from core.numbering import generate_kode

        body.status = _status(body.status)
        if body.cost_center:
            cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (body.cost_center,)).fetchone()
            if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
                raise HTTPException(400, f"Proyek '{body.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")

        group = c.execute(
            "SELECT is_active FROM labor_groups WHERE id=?", (body.group_id,)
        ).fetchone()
        if not group or not group["is_active"]:
            raise HTTPException(400, "Grup pekerja tidak ditemukan atau sudah dinonaktifkan")

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body)

        # [OVERRIDE FROZEN FUNCTION: post_upah — TASK 9 Backend Numbering Generator Integrity]
        no_dokumen = generate_kode(c, "upah", transaction_date=body.tanggal)
        body.no_dokumen = no_dokumen
        header_kode = UpahRepository.create_header(c, body)
        calculated = _calculate_lines(c, body)
        for index, item in enumerate(calculated, start=1):
            line_data = item["line"]
            UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE upah_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Draft":
            c.execute("UPDATE upah_header SET status='Draft' WHERE kode=?", (header_kode,))
        else:
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, body.tipe_upah, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts, cost_center=body.cost_center)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=body.no_dokumen,
                    modul=SystemModule.UPAH,
                    source_type="upah_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE upah_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = UpahRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "upah_header_kode", header_kode, expected_liability_sen)

        new_header = UpahRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "upah_header",
            header_kode,
            "INSERT",
            None,
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": body.no_dokumen}

    @staticmethod
    def put_upah(c, header_kode, body, actor: str = 'system'):
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        existing = UpahRepository.get_header_by_kode(c, header_kode)
        if not existing:
            raise HTTPException(404, "Data upah tidak ditemukan")
        if (existing["status"] or "").title() != "Draft":
            raise HTTPException(
                409, f"Dokumen dengan status '{existing['status']}' tidak dapat diedit. Hanya dokumen Draft yang dapat diperbarui."
            )
        
        old_header = dict(existing)

        # statutory_repo.void_posted(c, source_type="UPAH", source_kode=header_kode)

        body.status = _status(body.status)
        if body.cost_center:
            cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (body.cost_center,)).fetchone()
            if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
                raise HTTPException(400, f"Proyek '{body.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")

        group = c.execute(
            "SELECT is_active FROM labor_groups WHERE id=?", (body.group_id,)
        ).fetchone()
        if not group or not group["is_active"]:
            raise HTTPException(400, "Grup pekerja tidak ditemukan atau sudah dinonaktifkan")

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body, exclude_header=header_kode)

        c.execute("DELETE FROM upah_lines WHERE header_kode=?", (header_kode,))
        c.execute(
            """
            UPDATE upah_header
            SET tanggal=?, cost_center=?, group_id=?, tipe_upah=?, tgl_mulai=?,
                tgl_akhir=?, keterangan=?, status=?, updated_at=CURRENT_TIMESTAMP
            WHERE kode=? AND status='Draft'
            """,
            (
                body.tanggal,
                body.cost_center,
                body.group_id,
                body.tipe_upah,
                body.tgl_mulai,
                body.tgl_akhir,
                body.keterangan,
                body.status,
                header_kode,
            ),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Dokumen upah sudah berubah status secara konkuren.")
        body.no_dokumen = header_kode
        calculated = _calculate_lines(c, body, header_kode)
        for index, item in enumerate(calculated, start=1):
            line_data = item["line"]
            UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE upah_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Posted":
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, body.tipe_upah, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts, cost_center=body.cost_center)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=header_kode,
                    modul=SystemModule.UPAH,
                    source_type="upah_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE upah_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = UpahRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "upah_header_kode", header_kode, expected_liability_sen)
        
        new_header = UpahRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "upah_header",
            header_kode,
            "UPDATE",
            json.dumps(old_header, default=str),
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": header_kode}

    # [OVERRIDE FROZEN FUNCTION: del_upah — V-06 Zero-Trust Actor Identity Injection]
    @staticmethod
    def del_upah(c, header_kode, actor: str = 'system'):
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        header = UpahRepository.get_header_by_kode(c, header_kode)
        if not header or header["status"] == "Void":
            return {"ok": True}
        from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
        if PayrollPaymentRepository.has_posted_payment(c, "upah_header_kode", header_kode):
            raise HTTPException(409, "Upah tidak dapat di-void karena sudah memiliki Payment Posted.")
        # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-54] Blokir void apabila sudah masuk dokumen setoran pajak aktif.
        settled_row = c.execute(
            """
            SELECT tsh.kode, tsh.status
            FROM tax_settlement_lines tsl
            JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
            WHERE tsl.source_type = 'UPAH'
              AND tsl.source_kode = ?
              AND tsl.branch_id = ?
              AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
            LIMIT 1
            """,
            (header_kode, header["branch_id"]),
        ).fetchone()
        if settled_row:
            raise HTTPException(
                409,
                f"Upah tidak dapat di-void karena sudah masuk dalam dokumen setoran pajak '{settled_row['kode']}' (status: {settled_row['status']}). Batalkan setoran pajak terlebih dahulu.",
            )
        if header["status"] == "Posted":
            reversal_kode = void_journal(c, header_kode, "Void upah", void_by=actor)
            if not reversal_kode:
                raise HTTPException(400, f"Jurnal upah '{header_kode}' tidak ditemukan atau tanpa baris")
            statutory_repo.void_posted(
                c, source_type="UPAH", source_kode=header_kode,
                reversal_ref_kode=reversal_kode,
            )
        UpahRepository.void_header(c, header_kode)
        write_audit(
            c,
            "upah_header",
            header_kode,
            "UPDATE",
            json.dumps(dict(header), default=str),
            '{"status": "Void"}',
            user=actor,
        )
        return {"ok": True}
