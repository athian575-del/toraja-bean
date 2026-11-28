# Lampiran Kode Akhir Verbatim, File Uji, dan Output Mentah — Wave 3A

## 1. Isi Akhir Verbatim Fungsi `_calculate_line` — `payroll/services/upah_service.py` (Baris 229–492)

```python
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
```

---

## 2. Isi Akhir Verbatim Fungsi `_calculate_line` — `payroll/services/gaji_service.py` (Baris 287–550)

```python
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
```

---

## 3. Isi Utuh `tests/test_wave3a_payroll_npwp_master.py` (Baris 1–507)

```python
import json
import sqlite3
from decimal import Decimal
import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter
from core.money import from_sen, to_sen
from migrations.runner import _create_database
from payroll.routes.payroll_api_router import GajiBody, GajiLine, UpahBody, UpahLine
import payroll.services.gaji_service as gaji_svc
import payroll.services.upah_service as upah_svc


def _setup_empty_ddl_db(tmp_path, withholder: str = "1", non_npwp_factor_bp: int = 13500):
    db_file = tmp_path / "wave3a_isolated.db"
    conn = sqlite3.connect(str(db_file))
    conn.execute("PRAGMA foreign_keys = ON")
    c = _SQLiteAdapter(conn)
    _create_database(c)

    c.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, 1)",
        (10001, "CAB-SYN-01", "Cabang Sintetik 01"),
    )

    # COA sintetik non-konvensional (BS/PL)
    c.execute(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) VALUES(1, 'SYN-PL-D', 'Beban Sintetik', 'D', 'PL', 10001)"
    )
    c.execute(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) VALUES(2, 'SYN-BS-K', 'Kewajiban Sintetik', 'K', 'BS', 10001)"
    )
    synthetic_coas = [
        ("910101", "Beban Gaji Sintetik", 1),
        ("910102", "Beban Upah Sintetik", 1),
        ("920101", "Hutang Gaji Sintetik", 2),
        ("920102", "Hutang Upah Sintetik", 2),
        ("920201", "Hutang PPh21 Sintetik", 2),
        ("920301", "Kasbon TK Sintetik", 2),
        ("920302", "Kasbon Karyawan Sintetik", 2),
    ]
    for kode, nama, cat_id in synthetic_coas:
        c.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, branch_id) VALUES(?, ?, ?, 1, 0, 1, 10001)",
            (kode, nama, cat_id),
        )

    c.execute(
        "INSERT INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES(?, ?, 'Aktif', 1, 10001)",
        ("CC-SYN-01", "Proyek Sintetik 01"),
    )
    c.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES('KARYAWAN', 'Karyawan', 'akun_kasbon_employee')"
    )
    c.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES('TUKANG', 'Tukang', 'akun_kasbon_tk')"
    )

    settings_rows = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("status_pemotong_pph21", withholder),
        ("dasar_pengenaan_bpjs", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_pph", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_bpjs_upah", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_pph_upah", json.dumps(["gaji_pokok"])),
        ("akun_gaji", "910101"),
        ("akun_hutang_gaji_employee", "920101"),
        ("akun_tk_langsung", "910102"),
        ("akun_hutang_upah_tk", "920102"),
        ("akun_pph21", "920201"),
        ("akun_kasbon_tk", "920301"),
        ("akun_kasbon_employee", "920302"),
    ]
    for k, v in settings_rows:
        c.execute("INSERT INTO settings(key, value) VALUES(?, ?)", (k, v))

    # Prefix non-bawaan pabrik agar lolos validate_prefix_is_configured
    c.execute(
        """
        INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active)
        VALUES('gaji', 'Gaji Sintetik', 'SYNGAJ', 3, 'monthly', 'gaji_header', 'kode', 1)
        """
    )
    c.execute(
        """
        INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active)
        VALUES('upah', 'Upah Sintetik', 'SYNUPH', 3, 'monthly', 'upah_header', 'kode', 1)
        """
    )

    # Master pajak sintetik (0 panggilan _seed_data)
    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp, is_active) VALUES('PPH21', 'PPh 21 Sintetik', 0, 1)")
    tax_rates_rows = [
        ("PPH21_NON_NPWP_FACTOR", "Faktor Non NPWP Sintetik", "PPH21", non_npwp_factor_bp),
        ("PPH21_BIAYA_JABATAN_RATE", "Biaya Jabatan Rate Sintetik", "PPH21", 500),
        ("PPH21_BIAYA_JABATAN_CAP", "Biaya Jabatan Cap Sintetik", "PPH21", 50000000),
        ("PPH21_PKP_FLOOR", "PKP Floor Sintetik", "PPH21", 100000),
        ("PPH21_TER_HARIAN_MIN", "TER Harian Min Sintetik", "PPH21", 45000000),
        ("PPH21_TER_HARIAN_MAX", "TER Harian Max Sintetik", "PPH21", 250000000),
        ("PPH21_UPAH_BULANAN_MAX", "Upah Bulanan Max Sintetik", "PPH21", 1000000000),
        ("PPH21_DPP_HARIAN_RATE", "DPP Harian Rate Sintetik", "PPH21", 5000),
    ]
    for kode, nama, jenis, tarif_bp in tax_rates_rows:
        c.execute(
            """
            INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, berlaku_mulai, is_active, branch_id)
            VALUES(?, ?, ?, ?, '2024-01-01', 1, 10001)
            """,
            (kode, nama, jenis, tarif_bp),
        )

    c.execute("INSERT INTO tax_ptkp(kode, label, nominal, is_active) VALUES('TK/0', 'TK/0 Sintetik', 5400000000, 1)")
    c.execute("INSERT INTO tax_brackets(label, threshold_min, threshold_max, rate_bp, is_active) VALUES('B1', 0, 6000000000, 500, 1)")
    c.execute("INSERT INTO tax_brackets(label, threshold_min, threshold_max, rate_bp, is_active) VALUES('B2', 6000000000, 0, 1500, 1)")
    c.execute(
        """
        INSERT INTO tax_ter_rates(kode_ter, kategori_ter, tipe_frekuensi, min_bruto_sen, max_bruto_sen, rate_bp, berlaku_mulai, berlaku_sampai, is_active)
        VALUES('SYN-TER-A', 'A', 'BULANAN', 0, 0, 200, '2024-01-01', '9999-12-31', 1)
        """
    )
    c.execute(
        """
        INSERT INTO tax_ter_rates(kode_ter, kategori_ter, tipe_frekuensi, min_bruto_sen, max_bruto_sen, rate_bp, berlaku_mulai, berlaku_sampai, is_active)
        VALUES('SYN-TER-H', 'HARIAN', 'HARIAN', 0, 0, 100, '2024-01-01', '9999-12-31', 1)
        """
    )

    # 2 Karyawan identik: EMP-NPWP (npwp_ada=1) vs EMP-NON (npwp_ada=0, no_ktp terisi!)
    employees = [
        ("EMP-NPWP", "Karyawan Dengan NPWP", "3201010101900001", "0123456789012345", 1),
        ("EMP-NON", "Karyawan Tanpa NPWP Ber-KTP", "3201010101900002", "", 0),
    ]
    for kode, nama, ktp, npwp, npwp_ada in employees:
        c.execute(
            """
            INSERT INTO employees(
                kode, nama, no_ktp, npwp, npwp_ada, jenis_pegawai, status_ptkp,
                gaji_pokok, status, ikut_bpjs_kes, ikut_bpjs_tk, kelas_risiko_jkk,
                is_active, branch_id
            ) VALUES(?, ?, ?, ?, ?, 'Tetap', 'TK/0', 1000000000, 'Aktif', 0, 0, '4', 1, 10001)
            """,
            (kode, nama, ktp, npwp, npwp_ada),
        )
        c.execute(
            """
            INSERT INTO personnel_tax_profiles(
                person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id
            ) VALUES(?, 'EMPLOYEE', 'GROSS', ?, 'TK/0', '2024-01-01', 1, 10001)
            """,
            (kode, npwp),
        )

    # 2 Pekerja identik + 1 labor group + 2 labor members + 1 unlinked member
    c.execute(
        "INSERT INTO labor_groups(id, kode, nama, is_active, branch_id) VALUES(1, 'GRP-SYN-01', 'Grup Sintetik', 1, 10001)"
    )
    workers = [
        (101, "WRK-NPWP", "Pekerja Dengan NPWP", "3201010101910001", "0987654321098765", 1),
        (102, "WRK-NON", "Pekerja Tanpa NPWP Ber-KTP", "3201010101910002", "", 0),
    ]
    for member_id, kode, nama, ktp, npwp, npwp_ada in workers:
        c.execute(
            """
            INSERT INTO workers(
                kode, nama, no_ktp, npwp, npwp_ada, status, jenis_pegawai, status_ptkp,
                ikut_bpjs_kes, ikut_bpjs_tk, kelas_risiko_jkk, upah_harian, is_active, branch_id
            ) VALUES(?, ?, ?, ?, ?, 'Aktif', 'Harian', 'TK/0', 0, 0, '4', 10000000, 1, 10001)
            """,
            (kode, nama, ktp, npwp, npwp_ada),
        )
        c.execute(
            """
            INSERT INTO labor_members(id, group_id, worker_kode, nama, jabatan, is_active, branch_id)
            VALUES(?, 1, ?, ?, 'Tukang', 1, 10001)
            """,
            (member_id, kode, nama),
        )
        c.execute(
            """
            INSERT INTO personnel_tax_profiles(
                person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id
            ) VALUES(?, 'WORKER', 'GROSS', ?, 'TK/0', '2024-01-01', 1, 10001)
            """,
            (kode, npwp),
        )

    c.execute(
        """
        INSERT INTO labor_members(id, group_id, worker_kode, nama, jabatan, is_active, branch_id)
        VALUES(199, 1, NULL, 'Member Tanpa Worker', 'Kenek', 1, 10001)
        """
    )

    conn.commit()
    return conn, c


def test_gaji_non_npwp_master_applied_and_dynamic_factor(tmp_path):
    conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
    try:
        body = GajiBody(
            periode="2026-06",
            tanggal="2026-06-25",
            keterangan="Uji NPWP Gaji",
            status="Posted",
            lines=[
                GajiLine(employee_kode="EMP-NPWP", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                GajiLine(employee_kode="EMP-NON", gaji_pokok=Decimal("10000000"), hari_kerja=20),
            ],
        )
        out = gaji_svc.GajiService.calculate_draft_gaji(c, body)
        by_emp = {ln["employee_kode"]: ln for ln in out["lines"]}

        # 10.000.000 * 2% = 200.000 (NPWP=1), * 1.35 = 270.000 (NPWP=0 meskipun no_ktp terisi)
        assert to_sen(by_emp["EMP-NPWP"]["pot_pph21"]) == 20_000_000
        assert to_sen(by_emp["EMP-NON"]["pot_pph21"]) == 27_000_000

        # Ubah PPH21_NON_NPWP_FACTOR di tax_rates menjadi 10000 bp (1.0x) -> otomatis sama tanpa ubah kode
        c.execute("UPDATE tax_rates SET tarif_bp=10000 WHERE kode='PPH21_NON_NPWP_FACTOR'")
        conn.commit()
        out_1x = gaji_svc.GajiService.calculate_draft_gaji(c, body)
        by_emp_1x = {ln["employee_kode"]: ln for ln in out_1x["lines"]}
        assert to_sen(by_emp_1x["EMP-NPWP"]["pot_pph21"]) == 20_000_000
        assert to_sen(by_emp_1x["EMP-NON"]["pot_pph21"]) == 20_000_000
    finally:
        conn.close()


def test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor(tmp_path, monkeypatch):
    conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
    try:
        recorded_calls = []
        orig_calc_all = upah_svc.calculate_all

        def _spy_calc_all(*args, **kwargs):
            recorded_calls.append((kwargs.get("person_kode"), kwargs.get("npwp_ada")))
            return orig_calc_all(*args, **kwargs)

        monkeypatch.setattr(upah_svc, "calculate_all", _spy_calc_all)

        body = UpahBody(
            tanggal="2026-06-15",
            group_id=1,
            cost_center="CC-SYN-01",
            tgl_mulai="2026-06-08",
            tgl_akhir="2026-06-14",
            tipe_upah="HARIAN",
            status="Draft",
            lines=[
                UpahLine(member_id=101, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
                UpahLine(member_id=102, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
            ],
        )

        # 1) Preview
        preview = upah_svc.UpahService.calculate_upah(c, body)
        by_wrk = {ln["worker_kode"]: ln for ln in preview["lines"]}
        # 1.000.000 * 1% = 10.000 (NPWP=1), * 1.35 = 13.500 (NPWP=0 meskipun no_ktp terisi)
        assert to_sen(by_wrk["WRK-NPWP"]["pot_pph21"]) == 1_000_000
        assert to_sen(by_wrk["WRK-NON"]["pot_pph21"]) == 1_350_000
        assert ("WRK-NPWP", 1) in recorded_calls
        assert ("WRK-NON", 0) in recorded_calls

        # 2) Dynamic factor 10000 bp (1.0x)
        c.execute("UPDATE tax_rates SET tarif_bp=10000 WHERE kode='PPH21_NON_NPWP_FACTOR'")
        conn.commit()
        preview_1x = upah_svc.UpahService.calculate_upah(c, body)
        by_wrk_1x = {ln["worker_kode"]: ln for ln in preview_1x["lines"]}
        assert to_sen(by_wrk_1x["WRK-NPWP"]["pot_pph21"]) == 1_000_000
        assert to_sen(by_wrk_1x["WRK-NON"]["pot_pph21"]) == 1_000_000

        # 3) Kembalikan ke 13500 bp lalu uji post Draft -> put Posted
        c.execute("UPDATE tax_rates SET tarif_bp=13500 WHERE kode='PPH21_NON_NPWP_FACTOR'")
        conn.commit()
        recorded_calls.clear()
        draft_res = upah_svc.UpahService.post_upah(c, body, actor="tester")
        assert ("WRK-NPWP", 1) in recorded_calls
        assert ("WRK-NON", 0) in recorded_calls

        recorded_calls.clear()
        body.status = "Posted"
        put_res = upah_svc.UpahService.put_upah(c, draft_res["id"], body, actor="tester")
        assert ("WRK-NPWP", 1) in recorded_calls
        assert ("WRK-NON", 0) in recorded_calls

        ul_rows = {
            r["worker_kode"]: r
            for r in c.execute("SELECT worker_kode, pot_pph21 FROM upah_lines WHERE header_kode=?", (put_res["id"],)).fetchall()
        }
        assert ul_rows["WRK-NPWP"]["pot_pph21"] == 1_000_000
        assert ul_rows["WRK-NON"]["pot_pph21"] == 1_350_000
    finally:
        conn.close()


def test_posting_gl_parity_gaji_and_upah(tmp_path):
    conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
    try:
        gaji_body = GajiBody(
            periode="2026-07",
            tanggal="2026-07-25",
            keterangan="Post Gaji Parity",
            status="Posted",
            lines=[
                GajiLine(employee_kode="EMP-NPWP", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                GajiLine(employee_kode="EMP-NON", gaji_pokok=Decimal("10000000"), hari_kerja=20),
            ],
        )
        gaji_res = gaji_svc.GajiService.post_gaji(c, gaji_body, actor="tester")
        g_hdr = c.execute("SELECT journal_ref_posting_kode FROM gaji_header WHERE kode=?", (gaji_res["id"],)).fetchone()
        g_jrn = c.execute(
            "SELECT SUM(debit) AS d, SUM(kredit) AS k FROM journal_lines WHERE header_kode=?",
            (g_hdr["journal_ref_posting_kode"],),
        ).fetchone()
        assert g_jrn["d"] == g_jrn["k"] and g_jrn["d"] > 0

        g_lines = {
            r["employee_kode"]: r["pot_pph21"]
            for r in c.execute("SELECT employee_kode, pot_pph21 FROM gaji_lines WHERE header_kode=?", (gaji_res["id"],)).fetchall()
        }
        g_stat = {
            r["person_kode"]: r["pot_pph21_sen"]
            for r in c.execute(
                "SELECT person_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_type='GAJI' AND source_kode=?",
                (gaji_res["id"],),
            ).fetchall()
        }
        g_jl = {
            r["employee_kode"]: r["kredit"]
            for r in c.execute(
                "SELECT employee_kode, kredit FROM journal_lines WHERE header_kode=? AND coa_kode='920201'",
                (g_hdr["journal_ref_posting_kode"],),
            ).fetchall()
        }
        assert g_lines == {"EMP-NPWP": 20_000_000, "EMP-NON": 27_000_000}
        assert g_stat == g_lines
        assert g_jl == g_lines

        upah_body = UpahBody(
            tanggal="2026-07-15",
            group_id=1,
            cost_center="CC-SYN-01",
            tgl_mulai="2026-07-08",
            tgl_akhir="2026-07-14",
            tipe_upah="HARIAN",
            status="Posted",
            lines=[
                UpahLine(member_id=101, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
                UpahLine(member_id=102, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
            ],
        )
        upah_res = upah_svc.UpahService.post_upah(c, upah_body, actor="tester")
        u_hdr = c.execute("SELECT journal_ref_posting_kode FROM upah_header WHERE kode=?", (upah_res["id"],)).fetchone()
        u_jrn = c.execute(
            "SELECT SUM(debit) AS d, SUM(kredit) AS k FROM journal_lines WHERE header_kode=?",
            (u_hdr["journal_ref_posting_kode"],),
        ).fetchone()
        assert u_jrn["d"] == u_jrn["k"] and u_jrn["d"] > 0

        u_lines = {
            r["worker_kode"]: r["pot_pph21"]
            for r in c.execute("SELECT worker_kode, pot_pph21 FROM upah_lines WHERE header_kode=?", (upah_res["id"],)).fetchall()
        }
        u_stat = {
            r["person_kode"]: r["pot_pph21_sen"]
            for r in c.execute(
                "SELECT person_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_type='UPAH' AND source_kode=?",
                (upah_res["id"],),
            ).fetchall()
        }
        u_jl = {
            r["worker_kode"]: r["kredit"]
            for r in c.execute(
                "SELECT worker_kode, kredit FROM journal_lines WHERE header_kode=? AND coa_kode='920201'",
                (u_hdr["journal_ref_posting_kode"],),
            ).fetchall()
        }
        assert u_lines == {"WRK-NPWP": 1_000_000, "WRK-NON": 1_350_000}
        assert u_stat == u_lines
        assert u_jl == u_lines
    finally:
        conn.close()


def test_non_pemotong_mode_zero_pph21_for_both_npwp(tmp_path):
    conn, c = _setup_empty_ddl_db(tmp_path, withholder="0", non_npwp_factor_bp=13500)
    try:
        gaji_out = gaji_svc.GajiService.calculate_draft_gaji(
            c,
            GajiBody(
                periode="2026-08",
                tanggal="2026-08-25",
                status="Draft",
                lines=[
                    GajiLine(employee_kode="EMP-NPWP", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                    GajiLine(employee_kode="EMP-NON", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                ],
            ),
        )
        assert all(to_sen(ln["pot_pph21"]) == 0 for ln in gaji_out["lines"])

        upah_out = upah_svc.UpahService.calculate_upah(
            c,
            UpahBody(
                tanggal="2026-08-15",
                group_id=1,
                cost_center="CC-SYN-01",
                tgl_mulai="2026-08-08",
                tgl_akhir="2026-08-14",
                status="Draft",
                lines=[
                    UpahLine(member_id=101, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
                    UpahLine(member_id=102, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
                ],
            ),
        )
        assert all(to_sen(ln["pot_pph21"]) == 0 for ln in upah_out["lines"])
    finally:
        conn.close()


def test_fail_closed_invalid_or_unlinked_npwp_master(tmp_path):
    conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
    try:
        # 1) Member 199 tidak tertaut ke workers (worker_kode IS NULL) -> wajib ditolak 400
        with pytest.raises(HTTPException) as exc_unlinked:
            upah_svc.UpahService.calculate_upah(
                c,
                UpahBody(
                    tanggal="2026-09-15",
                    group_id=1,
                    cost_center="CC-SYN-01",
                    tgl_mulai="2026-09-08",
                    tgl_akhir="2026-09-14",
                    status="Draft",
                    lines=[UpahLine(member_id=199, hari_kerja=5, hari_kerja_aktual=5, upah_harian_default=Decimal("100000"))],
                ),
            )
        assert exc_unlinked.value.status_code == 400

        # 2) Worker profile tanpa npwp_ada valid (None / invalid) -> wajib fail-closed, tidak fallback ke 1
        tax_ctx_u = upah_svc._load_tax_context(c)
        with pytest.raises(HTTPException) as exc_w_none:
            upah_svc._calculate_line(
                c,
                UpahBody(
                    tanggal="2026-09-15",
                    group_id=1,
                    cost_center="CC-SYN-01",
                    tgl_mulai="2026-09-08",
                    tgl_akhir="2026-09-14",
                    status="Draft",
                    lines=[UpahLine(member_id=102, hari_kerja=5, hari_kerja_aktual=5, upah_harian_default=Decimal("100000"))],
                ),
                UpahLine(member_id=102, hari_kerja=5, hari_kerja_aktual=5, upah_harian_default=Decimal("100000")),
                tax_ctx_u,
                {
                    "worker_kode": "WRK-NON",
                    "nama": "Tanpa NPWP",
                    "npwp_ada": None,
                    "ikut_bpjs_kes": 0,
                    "ikut_bpjs_tk": 0,
                    "kelas_risiko_jkk": "4",
                    "jenis_pegawai": "Harian",
                },
                {"WRK-NON": {"person_kode": "WRK-NON", "skema_pemotongan": "GROSS", "status_ptkp": "TK/0", "npwp": ""}},
            )
        assert exc_w_none.value.status_code == 400

        # 3) Employee profile tanpa npwp_ada valid (None / invalid) -> wajib fail-closed, tidak fallback ke 1
        tax_ctx_g = gaji_svc._load_tax_context(c)
        g_line = GajiLine(employee_kode="EMP-NON", gaji_pokok=Decimal("10000000"), hari_kerja=20)
        g_body = GajiBody(periode="2026-09", tanggal="2026-09-25", status="Draft", lines=[g_line])
        with pytest.raises(HTTPException) as exc_e_none:
            gaji_svc._calculate_line(
                c,
                g_body,
                g_line,
                tax_ctx_g,
                {"person_kode": "EMP-NON", "skema_pemotongan": "GROSS", "status_ptkp": "TK/0", "npwp": ""},
                preloaded={
                    "employee": {
                        "employee_kode": "EMP-NON",
                        "nama": "Tanpa NPWP",
                        "gaji_pokok": 1000000000,
                        "tunj_jabatan_standar": 0,
                        "tunj_makan_standar": 0,
                        "tunj_transport_standar": 0,
                        "npwp_ada": None,
                        "ikut_bpjs_kes": 0,
                        "ikut_bpjs_tk": 0,
                        "kelas_risiko_jkk": "4",
                        "jenis_pegawai": "Tetap",
                        "anchor_1": None,
                    },
                    "is_withholder": True,
                    "mtd_resolver": lambda *_: (0, 0, 0, 0, 0),
                    "ytd": (0, 0, 0),
                    "saldo_kasbon": 0,
                    "total_pot_kasbon": 0,
                },
            )
        assert exc_e_none.value.status_code == 400
    finally:
        conn.close()
```

---

## 4. Output Mentah Utuh `pytest` (Foto Sebelum)

Perintah:
```powershell
py -m pytest tests/test_wave3a_payroll_npwp_master.py -v
```
Output mentah utuh:
```text
Command exited with code 1.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor FAILED [ 20%]
tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor FAILED [ 40%]
tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah FAILED [ 60%]
tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp PASSED [ 80%]
tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master FAILED [100%]

================================== FAILURES ===================================
____________ test_gaji_non_npwp_master_applied_and_dynamic_factor _____________

tmp_path = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-342/test_gaji_non_npwp_master_appl0')

    def test_gaji_non_npwp_master_applied_and_dynamic_factor(tmp_path):
        conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
        try:
            body = GajiBody(
                periode="2026-06",
                tanggal="2026-06-25",
                keterangan="Uji NPWP Gaji",
                status="Posted",
                lines=[
                    GajiLine(employee_kode="EMP-NPWP", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                    GajiLine(employee_kode="EMP-NON", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                ],
            )
            out = gaji_svc.GajiService.calculate_draft_gaji(c, body)
            by_emp = {ln["employee_kode"]: ln for ln in out["lines"]}
    
            # 10.000.000 * 2% = 200.000 (NPWP=1), * 1.35 = 270.000 (NPWP=0 meskipun no_ktp terisi)
            assert to_sen(by_emp["EMP-NPWP"]["pot_pph21"]) == 20_000_000
>           assert to_sen(by_emp["EMP-NON"]["pot_pph21"]) == 27_000_000
E           AssertionError: assert 20000000 == 27000000
E            +  where 20000000 = to_sen(Decimal('200000'))

tests\test_wave3a_payroll_npwp_master.py:218: AssertionError
_______ test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor ________

tmp_path = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-342/test_upah_non_npwp_master_prev0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x00000227F1A67CE0>

    def test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor(tmp_path, monkeypatch):
        conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
        try:
            recorded_calls = []
            orig_calc_all = upah_svc.calculate_all
    
            def _spy_calc_all(*args, **kwargs):
                recorded_calls.append((kwargs.get("person_kode"), kwargs.get("npwp_ada")))
                return orig_calc_all(*args, **kwargs)
    
            monkeypatch.setattr(upah_svc, "calculate_all", _spy_calc_all)
    
            body = UpahBody(
                tanggal="2026-06-15",
                group_id=1,
                cost_center="CC-SYN-01",
                tgl_mulai="2026-06-08",
                tgl_akhir="2026-06-14",
                tipe_upah="HARIAN",
                status="Draft",
                lines=[
                    UpahLine(member_id=101, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
                    UpahLine(member_id=102, hari_kerja=10, hari_kerja_aktual=10, upah_harian_default=Decimal("100000")),
                ],
            )
    
            # 1) Preview
            preview = upah_svc.UpahService.calculate_upah(c, body)
            by_wrk = {ln["worker_kode"]: ln for ln in preview["lines"]}
            # 1.000.000 * 1% = 10.000 (NPWP=1), * 1.35 = 13.500 (NPWP=0 meskipun no_ktp terisi)
            assert to_sen(by_wrk["WRK-NPWP"]["pot_pph21"]) == 1_000_000
>           assert to_sen(by_wrk["WRK-NON"]["pot_pph21"]) == 1_350_000
E           AssertionError: assert 1000000 == 1350000
E            +  where 1000000 = to_sen(Decimal('10000'))

tests\test_wave3a_payroll_npwp_master.py:262: AssertionError
____________________ test_posting_gl_parity_gaji_and_upah _____________________

tmp_path = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-342/test_posting_gl_parity_gaji_an0')

    def test_posting_gl_parity_gaji_and_upah(tmp_path):
        conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
        try:
            gaji_body = GajiBody(
                periode="2026-07",
                tanggal="2026-07-25",
                keterangan="Post Gaji Parity",
                status="Posted",
                lines=[
                    GajiLine(employee_kode="EMP-NPWP", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                    GajiLine(employee_kode="EMP-NON", gaji_pokok=Decimal("10000000"), hari_kerja=20),
                ],
            )
            gaji_res = gaji_svc.GajiService.post_gaji(c, gaji_body, actor="tester")
            g_hdr = c.execute("SELECT journal_ref_posting_kode FROM gaji_header WHERE kode=?", (gaji_res["id"],)).fetchone()
            g_jrn = c.execute(
                "SELECT SUM(debit) AS d, SUM(kredit) AS k FROM journal_lines WHERE header_kode=?",
                (g_hdr["journal_ref_posting_kode"],),
            ).fetchone()
            assert g_jrn["d"] == g_jrn["k"] and g_jrn["d"] > 0
    
            g_lines = {
                r["employee_kode"]: r["pot_pph21"]
                for r in c.execute("SELECT employee_kode, pot_pph21 FROM gaji_lines WHERE header_kode=?", (gaji_res["id"],)).fetchall()
            }
            g_stat = {
                r["person_kode"]: r["pot_pph21_sen"]
                for r in c.execute(
                    "SELECT person_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_type='GAJI' AND source_kode=?",
                    (gaji_res["id"],),
                ).fetchall()
            }
            g_jl = {
                r["employee_kode"]: r["kredit"]
                for r in c.execute(
                    "SELECT employee_kode, kredit FROM journal_lines WHERE header_kode=? AND coa_kode='920201'",
                    (g_hdr["journal_ref_posting_kode"],),
                ).fetchall()
            }
>           assert g_lines == {"EMP-NPWP": 20_000_000, "EMP-NON": 27_000_000}
E           AssertionError: assert {'EMP-NON': 20000000, 'EMP-NPWP': 20000000} == {'EMP-NON': 27000000, 'EMP-NPWP': 20000000}
E             
E             Omitting 1 identical items, use -vv to show
E             Differing items:
E             {'EMP-NON': 20000000} != {'EMP-NON': 27000000}
E             
E             Full diff:
E               {
E                   'EMP-NON': 20000000,
E                   'EMP-NPWP': 20000000,
E               }

tests\test_wave3a_payroll_npwp_master.py:337: AssertionError
______________ test_fail_closed_invalid_or_unlinked_npwp_master _______________

tmp_path = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-342/test_fail_closed_invalid_or_un0')

    def test_fail_closed_invalid_or_unlinked_npwp_master(tmp_path):
        conn, c = _setup_empty_ddl_db(tmp_path, withholder="1", non_npwp_factor_bp=13500)
        try:
            # 1) Member 199 tidak tertaut ke workers (worker_kode IS NULL) -> wajib ditolak 400
            with pytest.raises(HTTPException) as exc_unlinked:
                upah_svc.UpahService.calculate_upah(
                    c,
                    UpahBody(
                        tanggal="2026-09-15",
                        group_id=1,
                        cost_center="CC-SYN-01",
                        tgl_mulai="2026-09-08",
                        tgl_akhir="2026-09-14",
                        status="Draft",
                        lines=[UpahLine(member_id=199, hari_kerja=5, hari_kerja_aktual=5, upah_harian_default=Decimal("100000"))],
                    ),
                )
            assert exc_unlinked.value.status_code == 400
    
            # 2) Worker profile tanpa npwp_ada valid (None / invalid) -> wajib fail-closed, tidak fallback ke 1
            tax_ctx_u = upah_svc._load_tax_context(c)
>           with pytest.raises(HTTPException) as exc_w_none:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave3a_payroll_npwp_master.py:445: Failed
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor
FAILED tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor
FAILED tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah
FAILED tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master
================== 4 failed, 1 passed, 114 warnings in 8.71s ==================
```

---

## 5. Output Mentah Utuh `pytest` (Foto Sesudah) dan Pemindaian Anti-Hardcode

Perintah:
```powershell
py -m pytest tests/test_wave3a_payroll_npwp_master.py -v ; Select-String -Path "payroll\services\upah_service.py","payroll\services\gaji_service.py" -Pattern "npwp_ada\s*=\s*1|npwp_ada"
```
Output mentah utuh:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor PASSED [ 20%]
tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor PASSED [ 40%]
tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah PASSED [ 60%]
tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp PASSED [ 80%]
tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
PASSED tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor
PASSED tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor
PASSED tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah
PASSED tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp
PASSED tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master
======================= 5 passed, 114 warnings in 8.50s =======================

payroll\services\upah_service.py:80:               w.upah_lembur_jam, w.npwp_ada, w.ikut_bpjs_kes,
payroll\services\upah_service.py:319:    # [OVERRIDE FROZEN FUNCTION: _calculate_line — Wave 3A F-05A-07 Murni Master npwp_ada]
payroll\services\upah_service.py:320:    raw_npwp_ada = worker.get("npwp_ada")
payroll\services\upah_service.py:321:    if isinstance(raw_npwp_ada, bool) or raw_npwp_ada not in (0, 1):
payroll\services\upah_service.py:324:            f"Status NPWP pekerja '{worker['worker_kode']}' tidak valid atau belum diatur ({raw_npwp_ada!r}).",
payroll\services\upah_service.py:326:    npwp_ada = int(raw_npwp_ada)
payroll\services\upah_service.py:339:            npwp_ada=npwp_ada,
payroll\services\upah_service.py:508:                   w.upah_lembur_jam, w.npwp_ada, w.ikut_bpjs_kes,
payroll\services\gaji_service.py:75:               tunj_makan_standar, tunj_transport_standar, npwp_ada,
payroll\services\gaji_service.py:374:    # [OVERRIDE FROZEN FUNCTION: _calculate_line — Wave 3A F-05A-07 Murni Master npwp_ada]
payroll\services\gaji_service.py:375:    raw_npwp_ada = employee.get("npwp_ada")
payroll\services\gaji_service.py:376:    if isinstance(raw_npwp_ada, bool) or raw_npwp_ada not in (0, 1):
payroll\services\gaji_service.py:379:            f"Status NPWP pegawai '{source_line.employee_kode}' tidak valid atau belum diatur ({raw_npwp_ada!r}).",
payroll\services\gaji_service.py:381:    npwp_ada = int(raw_npwp_ada)
payroll\services\gaji_service.py:394:            npwp_ada=npwp_ada,
payroll\services\gaji_service.py:581:                   tunj_makan_standar, tunj_transport_standar, npwp_ada,
```
