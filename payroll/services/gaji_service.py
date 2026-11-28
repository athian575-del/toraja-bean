# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# ==============================================================================
# MASTER REFERENCE: employees
# TRANSACTION HEADER: gaji_header
# TRANSACTION LINES: gaji_lines
# ==============================================================================
import json

from fastapi import HTTPException

from core import require_setting
from core.audit_service import write_audit
from core.enums import SystemModule
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen, multiply_money, to_sen
from core.settings import get_setting, is_pph21_withholder, get_current_branch_id
from core.utils import iter_chunks, _require_iso_date
from payroll.core.payroll_calculator import calculate_payroll_internal
from payroll.core.validation import parse_json_list_setting
from payroll.domain.payroll_orchestrator import calculate_all
from payroll.repositories import statutory_repo
from payroll.repositories.gaji_repo import GajiRepository


_MONEY_KEYS = [
    "gaji_pokok",
    "tunj_jabatan",
    "tunj_makan_standar",
    "tunj_transport_standar",
    "tunj_makan",
    "tunj_transport",
    "lembur",
    "tunj_lain",
    "pot_bpjs_kes",
    "pot_bpjs_tk",
    "pot_pph21",
    "pot_kasbon",
    "pot_lain",
    "pot_bpjs_tk_jht",
    "pot_bpjs_tk_jp",
    "pot_bpjs_kes_er",
    "pot_bpjs_tk_er",
    "pot_bpjs_tk_jht_er",
    "pot_bpjs_tk_jp_er",
    "pot_bpjs_tk_jkk_er",
    "pot_bpjs_tk_jkm_er",
    "pph21_refund_sen",
]


def _status(value):
    normalized = (value or "Posted").title()
    if normalized not in {"Draft", "Posted"}:
        raise HTTPException(400, "Status gaji harus Draft atau Posted")
    return normalized


# [OVERRIDE FROZEN FUNCTION: _load_tax_context — T-04 K-07 Zero Silent Fallback]
def _load_tax_context(c):
    base_bpjs, bpjs_err = parse_json_list_setting(c, "dasar_pengenaan_bpjs", "Dasar Pengenaan BPJS Kantor")
    base_pph, pph_err = parse_json_list_setting(c, "dasar_pengenaan_pph", "Dasar Pengenaan PPh 21 Kantor")
    return {
        "rates": {},
        "base_bpjs": base_bpjs,
        "bpjs_error": bpjs_err,
        "base_pph": base_pph,
        "pph_error": pph_err,
    }


def _load_employee(c, employee_kode):
    employee = c.execute(
        """
        SELECT kode AS employee_kode, nama, gaji_pokok, tunj_jabatan_standar,
               tunj_makan_standar, tunj_transport_standar, npwp_ada,
               ikut_bpjs_kes, ikut_bpjs_tk, status_ptkp, kelas_risiko_jkk,
               jenis_pegawai, tgl_keluar, anchor_1
        FROM employees
        WHERE kode=? AND status='Aktif' AND is_active=1
        """,
        (employee_kode,),
    ).fetchone()
    if not employee:
        raise HTTPException(400, f"Pegawai '{employee_kode}' tidak aktif atau tidak ditemukan")
    return employee


def _load_mtd(c, tanggal, employee_kode, base_bpjs, base_pph, exclude_header="", exclude_weekly_kodes=None):
    bulan = (tanggal or "")[:7]
    if not bulan:
        return 0, 0, 0, 0, 0

    exclude_weekly = list(exclude_weekly_kodes or [])
    weekly_params = {"employee_kode": employee_kode, "bulan_like": f"{bulan}%"}
    weekly_filter = ""
    if exclude_weekly:
        wk_placeholders = []
        for idx, wk in enumerate(exclude_weekly):
            pname = f"wk_{idx}"
            wk_placeholders.append(f":{pname}")
            weekly_params[pname] = wk
        weekly_filter = f" AND gmh.kode NOT IN ({','.join(wk_placeholders)})"

    mingguan = c.execute(
        f"""
        SELECT
            COALESCE(SUM(gml.total_insentif), 0) AS s_insentif,
            COALESCE(SUM(gml.bbm_parkir), 0) AS s_bbm,
            COALESCE(SUM(gml.total_lembur), 0) AS s_lembur
        FROM gaji_mingguan_lines gml
        JOIN gaji_mingguan_header gmh ON gmh.kode=gml.header_kode
        LEFT JOIN payroll_consolidation_events pce
          ON pce.weekly_source_kode = gmh.kode AND pce.is_void = 0
        WHERE gml.employee_kode = :employee_kode
          AND gmh.tanggal LIKE :bulan_like
          AND gmh.status = 'Posted'
          AND pce.id IS NULL
          {weekly_filter}
        """,
        weekly_params,
    ).fetchone() or {}
    mingguan_bruto = (mingguan.get("s_insentif") or 0) + (mingguan.get("s_bbm") or 0) + (mingguan.get("s_lembur") or 0)

    statutory = c.execute(
        """
        SELECT COUNT(*) AS n,
               COALESCE(SUM(p.current_bruto_sen),0) AS bruto_pph,
               COALESCE(SUM(p.pot_pph21_sen-p.pph21_refund_sen),0) AS pph
        FROM payroll_pph21_results p
        JOIN gaji_header gh ON gh.kode=p.gaji_header_kode
        WHERE p.person_type='EMPLOYEE' AND p.person_kode=?
          AND p.status='Posted' AND p.is_void=0 AND gh.tanggal LIKE ?
          AND (?='' OR p.source_kode!=?)
        """,
        (employee_kode, f"{bulan}%", exclude_header, exclude_header),
    ).fetchone() or {}
    if statutory.get("n"):
        bpjs = c.execute(
            """
            SELECT COALESCE(SUM(b.bruto_bpjs_sen),0) AS bruto_bpjs,
                   COALESCE(SUM(b.pot_bpjs_tk_jht_sen),0) AS jht,
                   COALESCE(SUM(b.pot_bpjs_tk_jp_sen),0) AS jp
            FROM payroll_bpjs_results b
            JOIN gaji_header gh ON gh.kode=b.gaji_header_kode
            WHERE b.person_type='EMPLOYEE' AND b.person_kode=?
              AND b.status='Posted' AND b.is_void=0 AND gh.tanggal LIKE ?
              AND (?='' OR b.source_kode!=?)
            """,
            (employee_kode, f"{bulan}%", exclude_header, exclude_header),
        ).fetchone() or {}
        return (
            (bpjs.get("bruto_bpjs") or 0) + mingguan_bruto,
            (statutory.get("bruto_pph") or 0) + mingguan_bruto,
            bpjs.get("jht") or 0,
            bpjs.get("jp") or 0,
            statutory.get("pph") or 0,
        )

    gaji = c.execute(
        """
        SELECT
            SUM(gl.gaji_pokok) AS s_pokok,
            SUM(gl.tunj_jabatan) AS s_jabatan,
            SUM(gl.tunj_makan) AS s_makan,
            SUM(gl.tunj_transport) AS s_transport,
            SUM(gl.lembur) AS s_lembur,
            SUM(gl.tunj_lain) AS s_lain,
            SUM(gl.pot_pph21) AS s_pph21,
            SUM(gl.pot_bpjs_tk_jht) AS s_jht,
            SUM(gl.pot_bpjs_tk_jp) AS s_jp
        FROM gaji_lines gl
        JOIN gaji_header gh ON gh.kode=gl.header_kode
        WHERE gl.employee_kode=?
          AND gh.tanggal LIKE ?
          AND gh.status='Posted'
          AND (?='' OR gh.kode!=?)
        """,
        (employee_kode, f"{bulan}%", exclude_header, exclude_header),
    ).fetchone() or {}

    accumulated = {
        "gaji_pokok": gaji.get("s_pokok") or 0,
        "tunj_jabatan": gaji.get("s_jabatan") or 0,
        "tunj_makan": gaji.get("s_makan") or 0,
        "tunj_transport": gaji.get("s_transport") or 0,
        "lembur": (gaji.get("s_lembur") or 0) + (mingguan.get("s_lembur") or 0),
        "tunj_lain": (
            (gaji.get("s_lain") or 0)
            + (mingguan.get("s_insentif") or 0)
            + (mingguan.get("s_bbm") or 0)
        ),
    }
    return (
        sum(accumulated.get(key, 0) for key in base_bpjs),
        sum(accumulated.get(key, 0) for key in base_pph),
        gaji.get("s_jht") or 0,
        gaji.get("s_jp") or 0,
        gaji.get("s_pph21") or 0,
    )


# [OVERRIDE FROZEN FUNCTION: _load_ytd]
def _load_ytd(c, tanggal, employee_kode, exclude_header="", exclude_weekly_kodes=None):
    tahun = (tanggal or "")[:4]
    if not tahun:
        return 0, 0, 0
    row = c.execute(
        """
        SELECT COALESCE(SUM(p.current_bruto_sen),0) AS bruto,
               COALESCE(SUM(p.pot_pph21_sen-p.pph21_refund_sen),0) AS pph,
               COALESCE(SUM(b.pot_bpjs_tk_jht_sen+b.pot_bpjs_tk_jp_sen),0) AS bpjs_ee
        FROM payroll_pph21_results p
        LEFT JOIN payroll_bpjs_results b
          ON b.source_type=p.source_type AND b.source_kode=p.source_kode AND b.line_id=p.line_id
         AND b.status='Posted' AND b.is_void=0
        JOIN gaji_header gh ON gh.kode=p.gaji_header_kode
        WHERE p.person_type='EMPLOYEE' AND p.person_kode=?
          AND p.status='Posted' AND p.is_void=0 AND gh.tanggal LIKE ?
          AND (?='' OR p.source_kode!=?)
        """,
        (employee_kode, f"{tahun}%", exclude_header, exclude_header),
    ).fetchone() or {}

    bruto = row.get("bruto") or 0
    pph = row.get("pph") or 0
    bpjs_ee = row.get("bpjs_ee") or 0

    # Akumulasikan bruto mingguan berstatus Posted di tahun yang sama
    # yang belum pernah dikonsolidasikan ke dalam gaji_header aktif lain (pce.id IS NULL)
    # dan bukan weekly_kodes yang sedang dikonsolidasi pada slip ini
    exclude_weekly = list(exclude_weekly_kodes or [])
    weekly_filter = ""
    params = [employee_kode, f"{tahun}%"]
    if exclude_weekly:
        placeholders = ",".join("?" for _ in exclude_weekly)
        weekly_filter = f" AND gmh.kode NOT IN ({placeholders})"
        params.extend(exclude_weekly)

    weekly_row = c.execute(
        f"""
        SELECT COALESCE(SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur), 0) AS weekly_bruto
        FROM gaji_mingguan_lines gml
        JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode
        LEFT JOIN payroll_consolidation_events pce
          ON pce.weekly_source_kode = gmh.kode AND pce.is_void = 0
        WHERE gml.employee_kode = ?
          AND gmh.status = 'Posted'
          AND gmh.tanggal LIKE ?
          AND pce.id IS NULL
          {weekly_filter}
        """,
        tuple(params),
    ).fetchone() or {}

    bruto += (weekly_row.get("weekly_bruto") or 0)
    return bruto, pph, bpjs_ee


# [OVERRIDE FROZEN FUNCTION: _insert_statutory_snapshot — T-04 K-07 Non-Pemotong Snapshot]
def _insert_statutory_snapshot(c, header, journal_kode, line_id, calculated):
    orch = calculated["orch_res"]
    bpjs_snap = dict(orch["bpjs"])
    if bpjs_snap.get("jkk_risk_class") not in {"1", "2", "3", "4", "5"}:
        bpjs_snap["jkk_risk_class"] = "4"

    pph21_snap = dict(orch["pph21"])
    if pph21_snap.get("metode_pajak") == "NON_PEMOTONG":
        # DDL payroll_pph21_results membatasi metode_pajak pada daftar CHECK; rate_kode='NON_PEMOTONG' menandai non-pemotong.
        pph21_snap["metode_pajak"] = "TER_BULANAN"

    statutory_repo.insert_posted(
        c,
        source_type="GAJI",
        source_kode=header["kode"],
        line_id=line_id,
        person_type="EMPLOYEE",
        person_kode=calculated["employee"]["employee_kode"],
        branch_id=header["branch_id"],
        journal_ref_kode=journal_kode,
        bpjs_data=bpjs_snap,
        pph21_data=pph21_snap,
        bpjs_hash=orch["bpjs_input_hash"],
        pph21_hash=orch["pph21_input_hash"],
    )


# [OVERRIDE FROZEN FUNCTION: _calculate_line — T-03 K-06 Saldo Kasbon Konsisten Non-Blocking]
def _calculate_line(c, body, source_line, tax_context, tax_profile, weekly_bruto=0, exclude_header="", exclude_weekly_kodes=None, preloaded=None):
    if not tax_profile:
        raise HTTPException(400, f"Profil pajak (GROSS/NETT) belum diatur untuk pegawai {source_line.employee_kode}")

    pre = preloaded or {}
    if "employee" in pre:
        employee = pre["employee"]
        if not employee:
            raise HTTPException(400, f"Pegawai '{source_line.employee_kode}' tidak aktif atau tidak ditemukan")
    else:
        employee = _load_employee(c, source_line.employee_kode)
    hari_kerja = source_line.hari_kerja

    is_weekly_allowance = (employee.get("anchor_1") == "BULANAN_TUNJANGAN_MINGGUAN")
    tm_std = 0 if is_weekly_allowance else (employee["tunj_makan_standar"] or 0)
    tt_std = 0 if is_weekly_allowance else (employee["tunj_transport_standar"] or 0)

    components = {
        "gp": employee["gaji_pokok"] or 0,
        "tj": employee["tunj_jabatan_standar"] or 0,
        "tm": multiply_money(tm_std, hari_kerja),
        "tt": multiply_money(tt_std, hari_kerja),
        "lembur": to_sen(source_line.lembur),
        "tlain": to_sen(source_line.tunj_lain),
        "p_ksb": to_sen(source_line.pot_kasbon),
        "p_lain": to_sen(source_line.pot_lain),
    }

    ikut_bpjs_kes = int(employee.get("ikut_bpjs_kes") or 0)
    ikut_bpjs_tk = int(employee.get("ikut_bpjs_tk") or 0)
    if (ikut_bpjs_kes == 1 or ikut_bpjs_tk == 1) and tax_context.get("bpjs_error"):
        raise HTTPException(400, tax_context["bpjs_error"])

    raw_jkk = str(employee.get("kelas_risiko_jkk") or "").strip()
    if ikut_bpjs_tk == 1 and raw_jkk not in {"1", "2", "3", "4", "5"}:
        raise HTTPException(
            400,
            f"Kelas Risiko JKK pegawai '{source_line.employee_kode}' belum diisi atau tidak valid ('{raw_jkk}'). "
            "Lengkapi di Master Karyawan terlebih dahulu.",
        )

    is_withholder = pre["is_withholder"] if "is_withholder" in pre else is_pph21_withholder(c)
    if is_withholder and tax_context.get("pph_error"):
        raise HTTPException(400, tax_context["pph_error"])

    effective_ptkp = (tax_profile.get("status_ptkp") or "").strip()
    if is_withholder and (not effective_ptkp or effective_ptkp == "-"):
        raise HTTPException(
            400,
            f"Status PTKP pegawai '{source_line.employee_kode}' belum diisi. "
            "Lengkapi Status PTKP di Master Karyawan terlebih dahulu karena perusahaan berstatus Pemotong PPh 21.",
        )

    active_base_bpjs = (tax_context.get("base_bpjs") or []) if (ikut_bpjs_kes == 1 or ikut_bpjs_tk == 1) else []
    active_base_pph = (tax_context.get("base_pph") or []) if is_withholder else []

    canonical = {
        "gaji_pokok": components["gp"], "tunj_jabatan": components["tj"],
        "tunj_makan": components["tm"], "tunj_transport": components["tt"],
        "lembur": components["lembur"], "tunj_lain": components["tlain"],
    }
    bruto_bpjs_sen = (sum(canonical.get(k, 0) for k in active_base_bpjs) + weekly_bruto) if active_base_bpjs else 0
    bruto_pph_sen = (sum(canonical.get(k, 0) for k in active_base_pph) + weekly_bruto) if active_base_pph else 0
    if "mtd_resolver" in pre:
        mtd_bpjs, mtd_pph, _mtd_jht, _mtd_jp, mtd_tax = pre["mtd_resolver"](
            source_line.employee_kode, active_base_bpjs, active_base_pph
        )
    else:
        mtd_bpjs, mtd_pph, _mtd_jht, _mtd_jp, mtd_tax = _load_mtd(
            c, body.tanggal, source_line.employee_kode,
            active_base_bpjs, active_base_pph, exclude_header,
            exclude_weekly_kodes=exclude_weekly_kodes,
        )
    if "ytd" in pre:
        ytd_bruto, ytd_tax, ytd_bpjs_ee = pre["ytd"]
    else:
        ytd_bruto, ytd_tax, ytd_bpjs_ee = _load_ytd(
            c, body.tanggal, source_line.employee_kode, exclude_header, exclude_weekly_kodes=exclude_weekly_kodes
        )
    is_resigning = bool(
        employee.get("tgl_keluar") and employee["tgl_keluar"][:7] == body.tanggal[:7]
    )
    masa_terakhir = (body.tanggal or "")[5:7] == "12" or is_resigning
    bulan_berjalan = int((body.tanggal or "2026-01-01")[5:7]) if (body.tanggal and len(body.tanggal) >= 7) else 12
    masa_pajak_count = bulan_berjalan if is_resigning else 12

    # [OVERRIDE FROZEN FUNCTION: _calculate_line — Wave 3A F-05A-07 Murni Master npwp_ada]
    raw_npwp_ada = employee.get("npwp_ada")
    if isinstance(raw_npwp_ada, bool) or raw_npwp_ada not in (0, 1):
        raise HTTPException(
            400,
            f"Status NPWP pegawai '{source_line.employee_kode}' tidak valid atau belum diatur ({raw_npwp_ada!r}).",
        )
    npwp_ada = int(raw_npwp_ada)

    try:
        orch_res = calculate_all(
            c=c,
            source_type="GAJI",
            jenis_pegawai=employee.get("jenis_pegawai") or "Tetap",
            person_kode=source_line.employee_kode,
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
            jumlah_hari_pajak=0,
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
            "p_bkes": tax["pot_bpjs_kes"],
            "p_btk": tax["pot_bpjs_tk"],
            "p_pph": tax["pot_pph21"],
            "p_btk_jht": tax["pot_bpjs_tk_jht"],
            "p_btk_jp": tax["pot_bpjs_tk_jp"],
            "p_bkes_er": tax["pot_bpjs_kes_er"],
            "p_btk_er": tax["pot_bpjs_tk_er"],
            "p_btk_jht_er": tax["pot_bpjs_tk_jht_er"],
            "p_btk_jp_er": tax["pot_bpjs_tk_jp_er"],
            "p_btk_jkk_er": tax["pot_bpjs_tk_jkk_er"],
            "p_btk_jkm_er": tax["pot_bpjs_tk_jkm_er"],
        }
    )
    result = calculate_payroll_internal(
        {
            "gaji_pokok": components["gp"],
            "tunj_jabatan": components["tj"],
            "tunj_makan": components["tm"],
            "tunj_transport": components["tt"],
            "lembur": components["lembur"],
            "tunj_lain": components["tlain"],
            "pot_kasbon": components["p_ksb"],
            "pot_lain": components["p_lain"],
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
            f"Total potongan melebihi pendapatan pegawai {source_line.employee_kode}",
        )

    p_ksb = components["p_ksb"]
    total_p_ksb = pre.get("total_pot_kasbon", p_ksb)
    is_kasbon_exceeded = False
    kasbon_warning = None
    if "saldo_kasbon" in pre:
        saldo_as_of = pre["saldo_kasbon"]
    else:
        from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
        branch_id = get_current_branch_id(c)
        akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=source_line.employee_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=body.tanggal,
            exclude_source_kode=exclude_header,
        )
    effective_p_ksb = max(p_ksb, total_p_ksb)
    if p_ksb > 0 and effective_p_ksb > saldo_as_of:
        is_kasbon_exceeded = True
        kasbon_warning = (
            f"Informasi: Potongan kasbon (Rp {from_sen(effective_p_ksb):,}) melebihi catatan saldo sistem "
            f"(tercatat: Rp {from_sen(saldo_as_of):,}). Tetap diproses sesuai instruksi operasional."
        )

    line = source_line.model_copy(
        update={
            "employee_nama": employee["nama"],
            "gaji_pokok": from_sen(components["gp"]),
            "tunj_jabatan": from_sen(components["tj"]),
            "tunj_makan_standar": from_sen(employee["tunj_makan_standar"] or 0),
            "tunj_transport_standar": from_sen(employee["tunj_transport_standar"] or 0),
            "tunj_makan": from_sen(components["tm"]),
            "tunj_transport": from_sen(components["tt"]),
            "pot_bpjs_kes": from_sen(tax["pot_bpjs_kes"]),
            "pot_bpjs_tk": from_sen(tax["pot_bpjs_tk"]),
            "pot_pph21": from_sen(tax["pot_pph21"]),
            "pot_bpjs_tk_jht": from_sen(tax["pot_bpjs_tk_jht"]),
            "pot_bpjs_tk_jp": from_sen(tax["pot_bpjs_tk_jp"]),
        }
    )
    output = line.model_dump()
    output["pph21_refund"] = from_sen(tax["pph21_refund_employee"])
    output["take_home_pay"] = from_sen(result["cash_out_sen"])
    output["saldo_kasbon"] = from_sen(saldo_as_of)
    output["is_kasbon_exceeded"] = is_kasbon_exceeded
    output["kasbon_warning"] = kasbon_warning
    return {
        "line": line,
        "output": output,
        "components": components,
        "tax": tax,
        "result": result,
        "employee": employee,
        "orch_res": orch_res,
    }


def _calculate_lines(c, body, exclude_header="", weekly_bruto_map=None, exclude_weekly_kodes=None):
    if not body.lines:
        return []

    if weekly_bruto_map is None:
        weekly_bruto_map = {}
    context = _load_tax_context(c)

    employee_kodes = sorted({line.employee_kode for line in body.lines if line.employee_kode})
    profiles_map = {}
    employees_map = {}
    for chunk in iter_chunks(employee_kodes, 500):
        ph = ",".join("?" for _ in chunk)
        profiles_raw = c.execute(
            f"""
            SELECT person_kode, skema_pemotongan, status_ptkp, npwp
            FROM personnel_tax_profiles
            WHERE is_active=1 AND person_kode IN ({ph})
              AND berlaku_mulai <= ? AND (berlaku_sampai IS NULL OR berlaku_sampai >= ?)
            """,
            (*chunk, body.tanggal, body.tanggal),
        ).fetchall()
        for p in profiles_raw:
            profiles_map[p["person_kode"]] = p

        emp_raw = c.execute(
            f"""
            SELECT kode AS employee_kode, nama, gaji_pokok, tunj_jabatan_standar,
                   tunj_makan_standar, tunj_transport_standar, npwp_ada,
                   ikut_bpjs_kes, ikut_bpjs_tk, status_ptkp, kelas_risiko_jkk,
                   jenis_pegawai, tgl_keluar, anchor_1
            FROM employees
            WHERE kode IN ({ph}) AND status='Aktif' AND is_active=1
            """,
            tuple(chunk),
        ).fetchall()
        for er in emp_raw:
            employees_map[er["employee_kode"]] = er

    is_withholder = is_pph21_withholder(c)
    branch_id = get_current_branch_id(c)
    from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
    akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")

    bulan = (body.tanggal or "")[:7]
    tahun = (body.tanggal or "")[:4]
    exclude_weekly = list(exclude_weekly_kodes or [])

    mingguan_mtd_map = {}
    statutory_mtd_map = {}
    bpjs_mtd_map = {}
    gaji_mtd_map = {}
    if bulan and employee_kodes:
        wk_not_in = ""
        if exclude_weekly:
            wk_ph = ",".join("?" for _ in exclude_weekly)
            wk_not_in = f" AND gmh.kode NOT IN ({wk_ph})"
        for chunk in iter_chunks(employee_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            m_params = list(chunk) + [f"{bulan}%"] + exclude_weekly
            for mr in c.execute(
                f"""
                SELECT gml.employee_kode,
                       COALESCE(SUM(gml.total_insentif), 0) AS s_insentif,
                       COALESCE(SUM(gml.bbm_parkir), 0) AS s_bbm,
                       COALESCE(SUM(gml.total_lembur), 0) AS s_lembur
                FROM gaji_mingguan_lines gml
                JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode
                LEFT JOIN payroll_consolidation_events pce
                  ON pce.weekly_source_kode = gmh.kode AND pce.is_void = 0
                WHERE gml.employee_kode IN ({ph})
                  AND gmh.tanggal LIKE ?
                  AND gmh.status = 'Posted'
                  AND pce.id IS NULL
                  {wk_not_in}
                GROUP BY gml.employee_kode
                """,
                tuple(m_params),
            ).fetchall():
                mingguan_mtd_map[mr["employee_kode"]] = mr

            for sr in c.execute(
                f"""
                SELECT p.person_kode, COUNT(*) AS n,
                       COALESCE(SUM(p.current_bruto_sen), 0) AS bruto_pph,
                       COALESCE(SUM(p.pot_pph21_sen - p.pph21_refund_sen), 0) AS pph
                FROM payroll_pph21_results p
                JOIN gaji_header gh ON gh.kode = p.gaji_header_kode
                WHERE p.person_type = 'EMPLOYEE' AND p.person_kode IN ({ph})
                  AND p.status = 'Posted' AND p.is_void = 0 AND gh.tanggal LIKE ?
                  AND (? = '' OR p.source_kode != ?)
                GROUP BY p.person_kode
                """,
                tuple(list(chunk) + [f"{bulan}%", exclude_header, exclude_header]),
            ).fetchall():
                if sr["n"]:
                    statutory_mtd_map[sr["person_kode"]] = sr

            stat_chunk = [ek for ek in chunk if ek in statutory_mtd_map]
            non_stat_chunk = [ek for ek in chunk if ek not in statutory_mtd_map]
            if stat_chunk:
                s_ph = ",".join("?" for _ in stat_chunk)
                for br in c.execute(
                    f"""
                    SELECT b.person_kode,
                           COALESCE(SUM(b.bruto_bpjs_sen), 0) AS bruto_bpjs,
                           COALESCE(SUM(b.pot_bpjs_tk_jht_sen), 0) AS jht,
                           COALESCE(SUM(b.pot_bpjs_tk_jp_sen), 0) AS jp
                    FROM payroll_bpjs_results b
                    JOIN gaji_header gh ON gh.kode = b.gaji_header_kode
                    WHERE b.person_type = 'EMPLOYEE' AND b.person_kode IN ({s_ph})
                      AND b.status = 'Posted' AND b.is_void = 0 AND gh.tanggal LIKE ?
                      AND (? = '' OR b.source_kode != ?)
                    GROUP BY b.person_kode
                    """,
                    tuple(stat_chunk + [f"{bulan}%", exclude_header, exclude_header]),
                ).fetchall():
                    bpjs_mtd_map[br["person_kode"]] = br
            if non_stat_chunk:
                ns_ph = ",".join("?" for _ in non_stat_chunk)
                for gr in c.execute(
                    f"""
                    SELECT gl.employee_kode,
                           SUM(gl.gaji_pokok) AS s_pokok,
                           SUM(gl.tunj_jabatan) AS s_jabatan,
                           SUM(gl.tunj_makan) AS s_makan,
                           SUM(gl.tunj_transport) AS s_transport,
                           SUM(gl.lembur) AS s_lembur,
                           SUM(gl.tunj_lain) AS s_lain,
                           SUM(gl.pot_pph21) AS s_pph21,
                           SUM(gl.pot_bpjs_tk_jht) AS s_jht,
                           SUM(gl.pot_bpjs_tk_jp) AS s_jp
                    FROM gaji_lines gl
                    JOIN gaji_header gh ON gh.kode = gl.header_kode
                    WHERE gl.employee_kode IN ({ns_ph})
                      AND gh.tanggal LIKE ?
                      AND gh.status = 'Posted'
                      AND (? = '' OR gh.kode != ?)
                    GROUP BY gl.employee_kode
                    """,
                    tuple(non_stat_chunk + [f"{bulan}%", exclude_header, exclude_header]),
                ).fetchall():
                    gaji_mtd_map[gr["employee_kode"]] = gr

    def _mtd_resolver(emp_kode, base_bpjs, base_pph):
        if not bulan:
            return 0, 0, 0, 0, 0
        mingguan = mingguan_mtd_map.get(emp_kode) or {}
        mingguan_bruto = (mingguan.get("s_insentif") or 0) + (mingguan.get("s_bbm") or 0) + (mingguan.get("s_lembur") or 0)
        stat = statutory_mtd_map.get(emp_kode)
        if stat:
            bpjs = bpjs_mtd_map.get(emp_kode) or {}
            return (
                (bpjs.get("bruto_bpjs") or 0) + mingguan_bruto,
                (stat.get("bruto_pph") or 0) + mingguan_bruto,
                bpjs.get("jht") or 0,
                bpjs.get("jp") or 0,
                stat.get("pph") or 0,
            )
        gaji = gaji_mtd_map.get(emp_kode) or {}
        accumulated = {
            "gaji_pokok": gaji.get("s_pokok") or 0,
            "tunj_jabatan": gaji.get("s_jabatan") or 0,
            "tunj_makan": gaji.get("s_makan") or 0,
            "tunj_transport": gaji.get("s_transport") or 0,
            "lembur": (gaji.get("s_lembur") or 0) + (mingguan.get("s_lembur") or 0),
            "tunj_lain": (
                (gaji.get("s_lain") or 0)
                + (mingguan.get("s_insentif") or 0)
                + (mingguan.get("s_bbm") or 0)
            ),
        }
        return (
            sum(accumulated.get(key, 0) for key in base_bpjs),
            sum(accumulated.get(key, 0) for key in base_pph),
            gaji.get("s_jht") or 0,
            gaji.get("s_jp") or 0,
            gaji.get("s_pph21") or 0,
        )

    ytd_map = {ek: (0, 0, 0) for ek in employee_kodes}
    if tahun and employee_kodes:
        wk_ytd_not_in = ""
        if exclude_weekly:
            wk_ph = ",".join("?" for _ in exclude_weekly)
            wk_ytd_not_in = f" AND gmh.kode NOT IN ({wk_ph})"
        for chunk in iter_chunks(employee_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            y_stat = {}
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
                JOIN gaji_header gh ON gh.kode = p.gaji_header_kode
                WHERE p.person_type = 'EMPLOYEE' AND p.person_kode IN ({ph})
                  AND p.status = 'Posted' AND p.is_void = 0 AND gh.tanggal LIKE ?
                  AND (? = '' OR p.source_kode != ?)
                GROUP BY p.person_kode
                """,
                tuple(list(chunk) + [f"{tahun}%", exclude_header, exclude_header]),
            ).fetchall():
                y_stat[yr["person_kode"]] = (
                    int(yr["bruto"] or 0),
                    int(yr["pph"] or 0),
                    int(yr["bpjs_ee"] or 0),
                )
            y_wk = {}
            for wr in c.execute(
                f"""
                SELECT gml.employee_kode,
                       COALESCE(SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur), 0) AS weekly_bruto
                FROM gaji_mingguan_lines gml
                JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode
                LEFT JOIN payroll_consolidation_events pce
                  ON pce.weekly_source_kode = gmh.kode AND pce.is_void = 0
                WHERE gml.employee_kode IN ({ph})
                  AND gmh.status = 'Posted'
                  AND gmh.tanggal LIKE ?
                  AND pce.id IS NULL
                  {wk_ytd_not_in}
                GROUP BY gml.employee_kode
                """,
                tuple(list(chunk) + [f"{tahun}%"] + exclude_weekly),
            ).fetchall():
                y_wk[wr["employee_kode"]] = int(wr["weekly_bruto"] or 0)
            for ek in chunk:
                b0, p0, e0 = y_stat.get(ek, (0, 0, 0))
                ytd_map[ek] = (b0 + y_wk.get(ek, 0), p0, e0)

    kasbon_map = {}
    if employee_kodes and akun_kasbon:
        date_cond = " AND jh.tanggal <= ?" if body.tanggal else ""
        excl_cond = " AND COALESCE(jh.source_kode, '') != ?" if exclude_header else ""
        extra_params = []
        if body.tanggal:
            extra_params.append(body.tanggal)
        if exclude_header:
            extra_params.append(exclude_header)
        for chunk in iter_chunks(employee_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            for kr in c.execute(
                f"""
                SELECT jl.employee_kode,
                       COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                WHERE jl.coa_kode = ?
                  AND jl.employee_kode IN ({ph})
                  AND jl.branch_id = ?
                  AND jh.branch_id = ?
                  AND jh.is_void = 0
                  AND COALESCE(jh.void_at, '') = ''
                  AND COALESCE(jh.reversal_of_kode, '') = ''
                  {date_cond}
                  {excl_cond}
                GROUP BY jl.employee_kode
                """,
                tuple([akun_kasbon] + chunk + [branch_id, branch_id] + extra_params),
            ).fetchall():
                kasbon_map[kr["employee_kode"]] = int(kr["saldo_sen"] or 0)

    emp_pot_totals = {}
    for line in body.lines:
        if line.employee_kode:
            emp_pot_totals[line.employee_kode] = emp_pot_totals.get(line.employee_kode, 0) + to_sen(line.pot_kasbon)

    return [
        _calculate_line(
            c, body, line, context, profiles_map.get(line.employee_kode),
            weekly_bruto=weekly_bruto_map.get(line.employee_kode, 0),
            exclude_header=exclude_header,
            exclude_weekly_kodes=exclude_weekly_kodes,
            preloaded={
                "employee": employees_map.get(line.employee_kode),
                "is_withholder": is_withholder,
                "mtd_resolver": _mtd_resolver,
                "ytd": ytd_map.get(line.employee_kode, (0, 0, 0)),
                "saldo_kasbon": kasbon_map.get(line.employee_kode, 0),
                "total_pot_kasbon": emp_pot_totals.get(line.employee_kode, 0),
            },
        )
        for line in body.lines
    ]


def _journal_accounts(c, calculated):
    accounts = {
        "gaji": require_setting(c, "akun_gaji"),
        "hutang": require_setting(c, "akun_hutang_gaji_employee"),
    }
    used = lambda key: any(item["tax"].get(key, 0) for item in calculated)
    comps = lambda key: any(item["components"].get(key, 0) for item in calculated)
    if comps("p_ksb") or any(item["result"].get("new_receivable_sen", 0) for item in calculated):
        accounts["kasbon"] = require_setting(c, "akun_kasbon_employee")
    if comps("p_lain"):
        accounts["pot_lain"] = require_setting(c, "akun_potongan_lain")
    if used("pot_pph21") or used("pot_pph21_er") or used("pph21_refund"):
        accounts["pph21"] = require_setting(c, "akun_pph21")
    if used("pot_pph21_er") or used("pph21_refund_er"):
        accounts["beban_pph21"] = require_setting(c, "akun_beban_pph21")
    mapping = {
        "pot_bpjs_kes": ("bpjs_kes", "akun_hutang_bpjs_kes"),
        "pot_bpjs_kes_er": ("beban_bpjs_kes", "akun_beban_bpjs_kes"),
        "pot_bpjs_tk_jht": ("hutang_jht", "akun_hutang_bpjs_tk_jht"),
        "pot_bpjs_tk_jp": ("hutang_jp", "akun_hutang_bpjs_tk_jp"),
        "pot_bpjs_tk_jht_er": ("beban_jht", "akun_beban_bpjs_tk_jht"),
        "pot_bpjs_tk_jp_er": ("beban_jp", "akun_beban_bpjs_tk_jp"),
        "pot_bpjs_tk_jkk_er": ("beban_jkk", "akun_beban_bpjs_tk_jkk"),
        "pot_bpjs_tk_jkm_er": ("beban_jkm", "akun_beban_bpjs_tk_jkm"),
    }
    liability_mapping = {
        "pot_bpjs_kes_er": ("bpjs_kes", "akun_hutang_bpjs_kes"),
        "pot_bpjs_tk_jht_er": ("hutang_jht", "akun_hutang_bpjs_tk_jht"),
        "pot_bpjs_tk_jp_er": ("hutang_jp", "akun_hutang_bpjs_tk_jp"),
        "pot_bpjs_tk_jkk_er": ("hutang_jkk", "akun_hutang_bpjs_tk_jkk"),
        "pot_bpjs_tk_jkm_er": ("hutang_jkm", "akun_hutang_bpjs_tk_jkm"),
    }
    for tax_key, (name, setting) in mapping.items():
        if used(tax_key):
            accounts[name] = require_setting(c, setting)
    for tax_key, (name, setting) in liability_mapping.items():
        if used(tax_key):
            accounts[name] = require_setting(c, setting)
    return accounts


def _append_journal_lines(c, lines, calculated, accounts):
    comps = calculated["components"]
    tax = calculated["tax"]
    result = calculated["result"]
    employee_kode = calculated["employee"]["employee_kode"]
    bruto = sum(comps[key] for key in ("gp", "tj", "tm", "tt", "lembur", "tlain"))

    if bruto:
        lines.append(JournalLine(accounts["gaji"], debit=from_sen(bruto), employee_kode=employee_kode))
    if comps["p_ksb"]:
        lines.append(JournalLine(accounts["kasbon"], kredit=from_sen(comps["p_ksb"]), employee_kode=employee_kode))
    if comps["p_lain"]:
        lines.append(JournalLine(accounts["pot_lain"], kredit=from_sen(comps["p_lain"]), employee_kode=employee_kode))
    if comps["p_pph"]:
        lines.append(JournalLine(accounts["pph21"], kredit=from_sen(comps["p_pph"]), employee_kode=employee_kode))
    if tax["pot_bpjs_kes"]:
        lines.append(JournalLine(accounts["bpjs_kes"], kredit=from_sen(tax["pot_bpjs_kes"]), employee_kode=employee_kode))
    if tax["pot_bpjs_tk_jht"]:
        lines.append(JournalLine(accounts["hutang_jht"], kredit=from_sen(tax["pot_bpjs_tk_jht"]), employee_kode=employee_kode))
    if tax["pot_bpjs_tk_jp"]:
        lines.append(JournalLine(accounts["hutang_jp"], kredit=from_sen(tax["pot_bpjs_tk_jp"]), employee_kode=employee_kode))

    employer_pairs = (
        ("pot_bpjs_kes_er", "beban_bpjs_kes", "bpjs_kes"),
        ("pot_bpjs_tk_jht_er", "beban_jht", "hutang_jht"),
        ("pot_bpjs_tk_jp_er", "beban_jp", "hutang_jp"),
        ("pot_bpjs_tk_jkk_er", "beban_jkk", "hutang_jkk"),
        ("pot_bpjs_tk_jkm_er", "beban_jkm", "hutang_jkm"),
    )
    for tax_key, expense_key, liability_key in employer_pairs:
        amount = tax[tax_key]
        if amount:
            lines.append(JournalLine(accounts[expense_key], debit=from_sen(amount), employee_kode=employee_kode))
            lines.append(JournalLine(accounts[liability_key], kredit=from_sen(amount), employee_kode=employee_kode))

    if tax.get("pot_pph21_er"):
        lines.append(JournalLine(accounts["beban_pph21"], debit=from_sen(tax["pot_pph21_er"]), employee_kode=employee_kode))
        lines.append(JournalLine(accounts["pph21"], kredit=from_sen(tax["pot_pph21_er"]), employee_kode=employee_kode))
    if tax.get("pph21_refund"):
        lines.append(JournalLine(accounts["pph21"], debit=from_sen(tax["pph21_refund"]), employee_kode=employee_kode))
        if tax.get("pph21_refund_er"):
            lines.append(JournalLine(accounts["beban_pph21"], kredit=from_sen(tax["pph21_refund_er"]), employee_kode=employee_kode))

    if result["new_receivable_sen"]:
        receivable = accounts["kasbon"]
        lines.append(JournalLine(receivable, debit=from_sen(result["new_receivable_sen"]), employee_kode=employee_kode))
    if result["cash_out_sen"]:
        lines.append(JournalLine(accounts["hutang"], kredit=from_sen(result["cash_out_sen"]), employee_kode=employee_kode))


# [OVERRIDE FROZEN FUNCTION: _enforce_kasbon_post_guard — Wave 2B-2 F-05A-02 Hard Guard Anti-Saldo Kasbon Minus]
def _enforce_kasbon_post_guard(c, body, exclude_header=""):
    pot_by_emp = {}
    for line in body.lines:
        p_ksb_sen = to_sen(line.pot_kasbon)
        if p_ksb_sen < 0:
            raise HTTPException(400, "Potongan kasbon tidak boleh bernilai negatif.")
        if p_ksb_sen == 0:
            continue
        _load_employee(c, line.employee_kode)
        pot_by_emp[line.employee_kode] = pot_by_emp.get(line.employee_kode, 0) + p_ksb_sen

    if not pot_by_emp:
        return

    tanggal = _require_iso_date(body.tanggal)
    branch_id = get_current_branch_id(c)
    from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
    akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")

    for emp_kode in sorted(pot_by_emp.keys()):
        total_pot_sen = pot_by_emp[emp_kode]
        c.lock_transaction_key(f"kasbon-balance:{branch_id}:EMPLOYEE:{emp_kode}:{akun_kasbon}")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=emp_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=tanggal,
            exclude_source_kode=exclude_header,
        )
        saldo_total = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=emp_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=None,
            exclude_source_kode=exclude_header,
        )
        if total_pot_sen > saldo_as_of:
            raise HTTPException(
                400,
                f"Potongan kasbon pegawai '{emp_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi saldo kasbon aktif per {tanggal} (tersedia: Rp {from_sen(saldo_as_of):,}).",
            )
        if total_pot_sen > saldo_total:
            raise HTTPException(
                400,
                f"Potongan kasbon pegawai '{emp_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi sisa saldo kasbon keseluruhan (tersedia: Rp {from_sen(saldo_total):,}).",
            )


class GajiService:
    @staticmethod
    def generate_draft_gaji(c, periode):
        employees = c.execute(
            """
            SELECT kode, nama, gaji_pokok, tunj_jabatan_standar,
                   tunj_makan_standar, tunj_transport_standar, anchor_1
            FROM employees
            WHERE status='Aktif' AND is_active=1
            ORDER BY nama
            """
        ).fetchall()
        lines = []
        for employee in employees:
            skema = (employee["anchor_1"] or "BULANAN_FULL").strip()
            # Karyawan murni mingguan tidak masuk draf bulanan
            if skema == "MINGGUAN_MURNI":
                continue
            is_weekly_allowance = (skema == "BULANAN_TUNJANGAN_MINGGUAN")
            tm_std = from_sen(0) if is_weekly_allowance else from_sen(employee["tunj_makan_standar"] or 0)
            tt_std = from_sen(0) if is_weekly_allowance else from_sen(employee["tunj_transport_standar"] or 0)
            lines.append(
                {
                    "employee_kode": employee["kode"],
                    "employee_nama": employee["nama"],
                    "gaji_pokok": from_sen(employee["gaji_pokok"] or 0),
                    "tunj_jabatan": from_sen(employee["tunj_jabatan_standar"] or 0),
                    "tunj_makan_standar": tm_std,
                    "tunj_transport_standar": tt_std,
                    "tunj_makan": from_sen(0),
                    "tunj_transport": from_sen(0),
                    "lembur": from_sen(0),
                    "tunj_lain": from_sen(0),
                    "tunj_lain_ket": "",
                    "pot_kasbon": from_sen(0),
                    "pot_lain": from_sen(0),
                    "pot_lain_ket": "",
                    "hari_kerja": 0.0,
                    "lembur_jam": 0.0,
                    "pot_bpjs_kes": from_sen(0),
                    "pot_bpjs_tk": from_sen(0),
                    "pot_pph21": from_sen(0),
                    "pot_bpjs_tk_jht": from_sen(0),
                    "pot_bpjs_tk_jp": from_sen(0),
                    "anchor_1": skema,
                }
            )
        # [OVERRIDE FROZEN FUNCTION: generate_draft_gaji — T-04 K-07 Hapus field siluman payment_method_kode]
        return {
            "periode": periode,
            "tanggal": "",
            "keterangan": f"Gaji Bulan {periode}",
            "lines": lines,
        }

    @staticmethod
    def calculate_draft_gaji(c, body):
        exclude_header = body.no_dokumen or ""
        weekly_kodes = getattr(body, "weekly_kodes", None) or []
        weekly_bruto_map = {}
        if weekly_kodes:
            from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
            weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)
        calculated = _calculate_lines(c, body, exclude_header, weekly_bruto_map=weekly_bruto_map, exclude_weekly_kodes=weekly_kodes)
        output = body.model_dump()
        output["lines"] = [item["output"] for item in calculated]
        return output

    @staticmethod
    def get_gaji(c, limit=24):
        headers = GajiRepository.get_headers(c, limit)
        for header in headers:
            lines = GajiRepository.get_lines(c, header["kode"])
            total_take_home = from_sen(0)
            for line in lines:
                for key in _MONEY_KEYS:
                    if key in line and line[key] is not None:
                        line[key] = from_sen(line[key])
                gross = sum(
                    line.get(key, from_sen(0))
                    for key in ("gaji_pokok", "tunj_jabatan", "tunj_makan", "tunj_transport", "lembur", "tunj_lain")
                )
                deductions = sum(
                    line.get(key, from_sen(0))
                    for key in ("pot_bpjs_kes", "pot_bpjs_tk", "pot_pph21", "pot_kasbon", "pot_lain")
                )
                line["take_home_pay"] = gross - deductions + line.get("pph21_refund_sen", from_sen(0))
                total_take_home += line["take_home_pay"]
            header["no_dokumen"] = header["kode"]
            header["total_pegawai"] = len(lines)
            header["total_take_home"] = total_take_home
            header["lines"] = lines
        return headers

    @staticmethod
    def post_gaji(c, body, actor: str = 'system'):
        from core.numbering import generate_kode
        from core.settings import get_current_branch_id
        from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository

        body.status = _status(body.status)
        if not body.branch_id:
            body.branch_id = get_current_branch_id(c)
        weekly_kodes = getattr(body, "weekly_kodes", None) or []
        weekly_bruto_map = {}
        if body.status != "Draft" and weekly_kodes:
            weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body)

        no_dokumen = generate_kode(c, "gaji", transaction_date=body.tanggal)
        header_kode = GajiRepository.create_header(c, body, no_dokumen)
        calculated = _calculate_lines(c, body, weekly_bruto_map=weekly_bruto_map, exclude_weekly_kodes=weekly_kodes)

        for index, item in enumerate(calculated, start=1):
            GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE gaji_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Draft":
            c.execute("UPDATE gaji_header SET status='Draft' WHERE kode=?", (header_kode,))
        else:
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=no_dokumen,
                    modul=SystemModule.GAJI,
                    source_type="gaji_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE gaji_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = GajiRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", header_kode, expected_liability_sen)

            if weekly_kodes:
                for w_kode in weekly_kodes:
                    statutory_repo.insert_consolidation(
                        c,
                        weekly_source_kode=w_kode,
                        monthly_header_kode=header_kode,
                        branch_id=header["branch_id"],
                        consolidated_by=actor
                    )

        new_header = GajiRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "gaji_header",
            header_kode,
            "INSERT",
            None,
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": no_dokumen}

    @staticmethod
    def put_gaji(c, header_kode, body, actor: str = 'system'):
        from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
        
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        existing = GajiRepository.get_header_by_kode(c, header_kode)
        if not existing:
            raise HTTPException(404, "Data gaji tidak ditemukan")
        if (existing["status"] or "").title() != "Draft":
            raise HTTPException(
                409, f"Dokumen dengan status '{existing['status']}' tidak dapat diedit. Hanya dokumen Draft yang dapat diperbarui."
            )
        
        # statutory_repo.void_posted(c, source_type="GAJI", source_kode=header_kode)

        body.status = _status(body.status)
        weekly_kodes = getattr(body, "weekly_kodes", None) or []
        weekly_bruto_map = {}
        if body.status != "Draft" and weekly_kodes:
            weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body, exclude_header=header_kode)

        old_header = dict(existing)
        c.execute("DELETE FROM gaji_lines WHERE header_kode=?", (header_kode,))
        c.execute(
            """
            UPDATE gaji_header
            SET tanggal=?, periode=?, keterangan=?, status=?, updated_at=CURRENT_TIMESTAMP
            WHERE kode=? AND status='Draft'
            """,
            (body.tanggal, body.periode, body.keterangan, body.status, header_kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Dokumen gaji sudah berubah status secara konkuren.")

        calculated = _calculate_lines(c, body, header_kode, weekly_bruto_map=weekly_bruto_map, exclude_weekly_kodes=weekly_kodes)
        for index, item in enumerate(calculated, start=1):
            GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE gaji_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Posted":
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=header_kode,
                    modul=SystemModule.GAJI,
                    source_type="gaji_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE gaji_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = GajiRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", header_kode, expected_liability_sen)

            if weekly_kodes:
                statutory_repo.void_consolidation(c, monthly_header_kode=header_kode)
                for w_kode in weekly_kodes:
                    statutory_repo.insert_consolidation(
                        c,
                        weekly_source_kode=w_kode,
                        monthly_header_kode=header_kode,
                        branch_id=header["branch_id"],
                        consolidated_by=actor
                    )

        new_header = GajiRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "gaji_header",
            header_kode,
            "UPDATE",
            json.dumps(old_header, default=str),
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": header_kode}

    # [OVERRIDE FROZEN FUNCTION: del_gaji — V-06 Zero-Trust Actor Identity Injection]
    @staticmethod
    def del_gaji(c, header_kode, actor: str = 'system'):
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        header = GajiRepository.get_header_by_kode(c, header_kode)
        if not header or header["status"] == "Void":
            return {"ok": True}
        from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
        if PayrollPaymentRepository.has_posted_payment(c, "gaji_header_kode", header_kode):
            raise HTTPException(409, "Gaji tidak dapat di-void karena sudah memiliki Payment Posted.")
        # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-54] Blokir void apabila sudah masuk dokumen setoran pajak aktif.
        settled_row = c.execute(
            """
            SELECT tsh.kode, tsh.status
            FROM tax_settlement_lines tsl
            JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
            WHERE tsl.source_type = 'GAJI'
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
                f"Gaji tidak dapat di-void karena sudah masuk dalam dokumen setoran pajak '{settled_row['kode']}' (status: {settled_row['status']}). Batalkan setoran pajak terlebih dahulu.",
            )

        if header["status"] == "Posted":
            reversal_kode = void_journal(c, no_dokumen=header_kode, reason="Void gaji", void_by=actor)
            if not reversal_kode:
                raise HTTPException(400, f"Jurnal gaji '{header_kode}' tidak ditemukan atau tanpa baris")
            statutory_repo.void_posted(
                c, source_type="GAJI", source_kode=header_kode,
                reversal_ref_kode=reversal_kode,
            )
            statutory_repo.void_consolidation(c, monthly_header_kode=header_kode)
        GajiRepository.void_header(c, header_kode)
        write_audit(
            c,
            "gaji_header",
            header_kode,
            "UPDATE",
            json.dumps(dict(header), default=str),
            '{"status": "Void"}',
            user=actor,
        )
        return {"ok": True}
