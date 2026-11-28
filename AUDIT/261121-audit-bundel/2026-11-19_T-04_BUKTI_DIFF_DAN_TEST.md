# BUKTI VERBATIM VERIFIKASI TAHAP C — TIKET T-04

**Tanggal:** 2026-11-19  
**Mode:** `STRICT READ-ONLY` (tanpa mengubah kode aplikasi, file tes, maupun DB Production)

---

## 1. STATUS & POTONGAN KODE AKTUAL PASCA-EDIT

> **Catatan Kepatuhan `AGENT_PROTOCOL.md` §6.A:** Pemeriksaan `Test-Path .git` bernilai `True`, namun perintah `git status` / `git diff` tidak dijalankan karena `AGENT_PROTOCOL.md` §6.A melarang mutlak membaca atau memeriksa diff Git. Sebagai gantinya, berikut adalah salinan verbatim potongan kode aktual pasca-edit dari seluruh 9 berkas target pada bagian yang diubah.

### 1.1 `payroll/core/validation.py` (`L11-52`)
```python
def validate_ptkp_for_entity(c, status_ptkp: str | None) -> str | None:
    """
    Validasi status PTKP berbasis status pemotong PPh 21 entitas:
    - Pemotong (status_pemotong_pph21 == '1'): status_ptkp wajib diisi & aktif di tax_ptkp.
    - Non-Pemotong (status_pemotong_pph21 == '0'): status_ptkp boleh kosong/None; jika diisi tetap dicek ke tax_ptkp.
    """
    from core.settings import is_pph21_withholder

    clean_ptkp = (status_ptkp or "").strip() or None
    if is_pph21_withholder(c) and not clean_ptkp:
        raise HTTPException(400, "Status PTKP wajib diisi karena perusahaan berstatus Pemotong PPh 21.")
    if clean_ptkp:
        exists = c.execute(
            "SELECT 1 FROM tax_ptkp WHERE kode = :kode AND is_active = 1",
            {"kode": clean_ptkp},
        ).fetchone()
        if not exists:
            raise HTTPException(400, f"Status PTKP '{clean_ptkp}' tidak ditemukan atau tidak aktif.")
    return clean_ptkp


def parse_json_list_setting(c, key: str, label: str) -> tuple[list[str] | None, str | None]:
    """
    Parse konfigurasi list JSON dari tabel settings tanpa silent fallback.
    Mengembalikan (daftar_komponen, pesan_error).
    """
    import json
    from core.settings import get_setting

    raw = get_setting(c, key, None)
    if raw is None or not str(raw).strip():
        return None, f"Konfigurasi '{label}' ({key}) belum diisi. Lengkapi di Pengaturan → Dasar Pajak terlebih dahulu."
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return None, f"Konfigurasi '{label}' ({key}) tidak valid (bukan JSON array). Perbaiki di Pengaturan → Dasar Pajak."
    if not isinstance(parsed, list):
        return None, f"Konfigurasi '{label}' ({key}) harus berupa daftar komponen (JSON array)."
    cleaned = [str(item).strip() for item in parsed if str(item).strip()]
    if not cleaned:
        return None, f"Konfigurasi '{label}' ({key}) kosong. Pilih minimal 1 komponen di Pengaturan → Dasar Pajak."
    return cleaned, None
```

### 1.2 `payroll/domain/payroll_orchestrator.py` (`L32-54, L125-162`)
```python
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
    jumlah_hari_pajak: float = 0.0,
    hitung_pph21: bool = True,
    # Bruto
    bruto_bpjs_sen: int = 0,
    bruto_pph_sen: int = 0,
```
```python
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
            jumlah_hari_pajak=jumlah_hari_pajak,
            ytd_bruto_before_sen=ytd_bruto_before_sen,
            ytd_tax_paid_before_sen=ytd_tax_paid_before_sen,
            mtd_bruto_before_sen=mtd_bruto_pph_before_sen,
            mtd_tax_paid_before_sen=mtd_tax_paid_before_sen,
            bpjs_ee_setahun_sen=(
                bpjs_ee_setahun_sen
                + bpjs_result.get("pot_bpjs_tk_jht_sen", 0)
                + bpjs_result.get("pot_bpjs_tk_jp_sen", 0)
            ),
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
            "jumlah_hari_pajak": jumlah_hari_pajak,
            "current_dpp_sen": 0,
            "bracket_details_json": None,
            "pot_pph21_sen": 0,
            "pph21_refund_sen": 0,
            "regulation_version": "NON_PEMOTONG+DBV71",
        }
```

### 1.3 `payroll/domain/bpjs_calculator.py` (`L51-106`)
```python
# [OVERRIDE FROZEN FUNCTION: calculate_bpjs — T-04 K-07 Short-circuit bruto_bpjs_sen <= 0]
def calculate_bpjs(
    c,
    *,
    bruto_bpjs_sen: int,
    ikut_bpjs_kes: int,
    ikut_bpjs_tk: int,
    kelas_risiko_jkk: str,
    tanggal: str,
    mtd_bruto_before_sen: int = 0,
    mtd_jht_paid_before_sen: int = 0,
    mtd_jp_paid_before_sen: int = 0,
) -> dict:
...
    result = {
        "pot_bpjs_kes_sen":       0,
        "pot_bpjs_kes_er_sen":    0,
        "pot_bpjs_tk_jht_sen":    0,
        "pot_bpjs_tk_jp_sen":     0,
        "pot_bpjs_tk_jht_er_sen": 0,
        "pot_bpjs_tk_jp_er_sen":  0,
        "pot_bpjs_tk_jkk_er_sen": 0,
        "pot_bpjs_tk_jkm_er_sen": 0,
        "bpjs_kes_base_sen":      0,
        "bpjs_tk_jp_base_sen":    0,
        "jkk_risk_class":         kelas_risiko_jkk,
        "regulation_version":     "PP44/2015+PP46/2015+DBV71",
    }

    if (bruto_bpjs_sen or 0) <= 0:
        return result
```

### 1.4 `payroll/repositories/employee_repo.py` (`L99-123, L203-227`)
```python
            {
                "skema": getattr(b, "skema_pemotongan", "GROSS"),
                "npwp": b.npwp or "",
                "ptkp": (b.status_ptkp or "").strip() or "-",
                "person_kode": kode,
                "kat_emp": "EMPLOYEE"
            }
...
                {
                    "person_kode": kode,
                    "kat_emp": "EMPLOYEE",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
                }
```
```python
            {
                "skema": getattr(b, "skema_pemotongan", "GROSS"),
                "npwp": b.npwp or "",
                "ptkp": (b.status_ptkp or "").strip() or "-",
                "person_kode": new_kode,
                "kat_emp": "EMPLOYEE"
            }
...
                {
                    "person_kode": new_kode,
                    "kat_emp": "EMPLOYEE",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
                }
```

### 1.5 `payroll/repositories/worker_repo.py` (`L126-150, L203-228`)
```python
            {
                "skema": getattr(b, "skema_pemotongan", "GROSS"),
                "npwp": b.npwp or "",
                "ptkp": (b.status_ptkp or "").strip() or "-",
                "person_kode": kode,
                "kat_emp": "WORKER"
            }
...
                {
                    "person_kode": kode,
                    "kat_emp": "WORKER",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
                }
```
```python
            {
                "skema": getattr(b, "skema_pemotongan", "GROSS"),
                "npwp": b.npwp or "",
                "ptkp": (b.status_ptkp or "").strip() or "-",
                "now": now,
                "person_kode": kode,
                "kat_emp": "WORKER"
            }
...
                {
                    "person_kode": kode,
                    "kat_emp": "WORKER",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": mulai_date
                }
```

### 1.6 `payroll/services/gaji_service.py` (`L57-68, L258-284, L310-390`)
```python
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
```
```python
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
```
```python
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

    is_withholder = is_pph21_withholder(c)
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
    mtd_bpjs, mtd_pph, _mtd_jht, _mtd_jp, mtd_tax = _load_mtd(
        c, body.tanggal, source_line.employee_kode,
        active_base_bpjs, active_base_pph, exclude_header,
        exclude_weekly_kodes=exclude_weekly_kodes,
    )
    ytd_bruto, ytd_tax, ytd_bpjs_ee = _load_ytd(
        c, body.tanggal, source_line.employee_kode, exclude_header, exclude_weekly_kodes=exclude_weekly_kodes
    )
    is_resigning = bool(
        employee.get("tgl_keluar") and employee["tgl_keluar"][:7] == body.tanggal[:7]
    )
    masa_terakhir = (body.tanggal or "")[5:7] == "12" or is_resigning
    bulan_berjalan = int((body.tanggal or "2026-01-01")[5:7]) if (body.tanggal and len(body.tanggal) >= 7) else 12
    masa_pajak_count = bulan_berjalan if is_resigning else 12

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
            npwp_ada=1,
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
```

### 1.7 `payroll/services/upah_service.py` (`L62-73, L198-224, L253-335, L539-544`)
```python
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
```
```python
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
        pph21_snap["metode_pajak"] = "TER_BULANAN" if jenis_pegawai == "Tetap" else "TER_HARIAN"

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
```
```python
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

    is_withholder = is_pph21_withholder(c)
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
    mtd_bpjs, mtd_pph, _mtd_jht, _mtd_jp, mtd_tax = _load_mtd(
        c, body.tanggal, worker["worker_kode"],
        active_base_bpjs, active_base_pph, exclude_header,
    )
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
            npwp_ada=1,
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
```
```python
    # [OVERRIDE FROZEN FUNCTION: _journal_accounts — T-04 K-07 Cabut Silent Fallback JHT]
    if used("pot_bpjs_tk") or used("pot_bpjs_tk_er"):
        accounts["bpjs_tk"] = require_setting(c, "akun_hutang_bpjs_tk", "Hutang BPJS Ketenagakerjaan (Lapangan)")
    if used("pot_bpjs_tk_er"):
        accounts["beban_bpjs_tk"] = require_setting(c, "akun_beban_bpjs_tk", "Beban BPJS Ketenagakerjaan (Lapangan)")
```

### 1.8 `routes/petty_cash_api.py` (`L72-95, L330-369, L1234-1265, L1326-1336, L1386-1422`)
```python
# [OVERRIDE FROZEN FUNCTION: PettyCashLineModel — T-04 K-07 Persistensi rab_komponen_kode]
class PettyCashLineModel(BaseModel):
    tanggal_nota: str
    no_nota: Optional[str] = ''
    keterangan: str
    nominal: Decimal
    coa_kode: str
    cost_center: Optional[str] = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''

    @field_validator('cost_center', 'rab_komponen_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v.strip() if isinstance(v, str) else v
```
```python
    detail = c.execute(
        "SELECT pl.petty_cash_index_id AS funding_index_id,pl.id,pl.tanggal_nota,"
        "pl.no_nota,pl.keterangan,pl.nominal,pl.coa_kode,coa.nama AS coa_nama,"
        "pl.cost_center,cc.nama AS cost_center_nama,pl.rab_komponen_kode "
        "FROM petty_cash_lines pl "
        "JOIN petty_cash funding ON funding.index_id=pl.petty_cash_index_id "
        "JOIN coa ON coa.kode=pl.coa_kode "
        "LEFT JOIN cost_centers cc ON cc.kode=pl.cost_center "
        "WHERE pl.link_02=? AND funding.branch_id=? "
        "ORDER BY pl.tanggal_nota,pl.no_nota,pl.petty_cash_index_id,pl.id",
        (index_id, branch_id),
    ).fetchall()
...
    for line in detail:
        identity = (
            line["tanggal_nota"], line["no_nota"], line["keterangan"],
            line["coa_kode"], line["coa_nama"], line["cost_center"],
            line["cost_center_nama"], line["rab_komponen_kode"],
        )
        if identity not in consolidated:
            consolidated[identity] = {
                "tanggal_nota": line["tanggal_nota"],
                "no_nota": line["no_nota"],
                "keterangan": line["keterangan"],
                "coa_kode": line["coa_kode"],
                "coa_nama": line["coa_nama"],
                "cost_center": line["cost_center"],
                "cost_center_nama": line["cost_center_nama"],
                "rab_komponen_kode": line["rab_komponen_kode"],
                "nominal": 0,
            }
        consolidated[identity]["nominal"] += int(line["nominal"])
```
```python
                if line.rab_komponen_kode:
                    if not line.cost_center:
                        raise HTTPException(
                            400,
                            f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
                        )
                    valid_rab = c.execute(
                        """
                        SELECT rk.kode
                        FROM rab_komponen rk
                        JOIN rab_item ri ON ri.kode = rk.item_kode
                        JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
                        JOIN rab_fase rf ON rf.kode = rkel.fase_kode
                        JOIN rab_version rv ON rv.kode = rf.version_kode
                        JOIN rab_project rp ON rp.kode = rv.project_kode
                        WHERE rk.kode = :komponen_kode
                          AND rp.cost_center = :cost_center
                          AND rp.branch_id = :branch_id
                          AND rv.status = 'APPROVED'
                          AND COALESCE(rv.is_active, 1) = 1
                        """,
                        {
                            "komponen_kode": line.rab_komponen_kode,
                            "cost_center": line.cost_center,
                            "branch_id": branch_id,
                        },
                    ).fetchone()
                    if not valid_rab:
                        raise HTTPException(
                            400,
                            f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
                        )
```
```python
                for idx, line in enumerate(b.lines):
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            ptjwb_id, idx + 1, line.tanggal_nota, line.no_nota or '',
                            line.keterangan, to_sen(line.nominal), line.coa_kode, line.cost_center,
                            line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
                        )
                    )
```
```python
            remaining_lines = [
                {
                    "tanggal_nota": l.tanggal_nota,
                    "no_nota": l.no_nota,
                    "keterangan": l.keterangan,
                    "coa_kode": l.coa_kode,
                    "cost_center": l.cost_center,
                    "rab_komponen_kode": l.rab_komponen_kode,
                    "rab_ref_meta": l.rab_ref_meta or '',
                    "nominal_sen": to_sen(l.nominal),
                }
                for l in b.lines
            ]
...
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            doc['index_id'], max_id, line['tanggal_nota'], line['no_nota'],
                            line['keterangan'], alloc_amount, line['coa_kode'], line['cost_center'],
                            line['rab_komponen_kode'], line['rab_ref_meta'], actor, ptjwb_id,
                        ),
                    )
```

### 1.9 `routes/inventory_api.py` (`L1465-1482, L1547-1583, L1629-1665, L1699, L1930, L2150-2155`)
```python
class StocktakeLineBody(BaseModel):
    inv_item_kode: str
    lot_id: int | None = None
    qty_fisik: int
    keterangan: str | None = None
    location_kode: str | None = None


def _resolve_stocktake_line_location(line_loc: str | None, header_loc: str) -> str:
    clean_line = (line_loc or "").strip()
    clean_header = (header_loc or "").strip()
    if clean_line and clean_line != clean_header:
        raise HTTPException(
            status_code=400,
            detail="Lokasi gudang baris harus sama dengan lokasi gudang header stock opname.",
        )
    return clean_header
```
```python
            line_loc = _resolve_stocktake_line_location(ln.location_kode, body.location_kode)
...
            c.execute(
                "INSERT INTO inv_stocktake_lines "
                "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (stocktake_kode, index, item["kode"], ln.lot_id, qty_sistem,
                 ln.qty_fisik, harga_wa_sen, ln.keterangan, line_loc, branch_id),
            )
```
```python
            line_loc = _resolve_stocktake_line_location(ln.location_kode, body.location_kode)
...
            c.execute(
                "INSERT INTO inv_stocktake_lines "
                "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (kode, index, item["kode"], ln.lot_id, qty_sistem,
                 ln.qty_fisik, harga_wa_sen, ln.keterangan, line_loc, branch_id),
            )
```
```python
        # _post_stocktake_core (L1699):
        line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), location_kode)

        # void_stocktake (L1930):
            line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), header_location_kode)

        # import_stocktake (L2150-2155):
                c.execute(
                    "INSERT INTO inv_stocktake_lines "
                    "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (stocktake_kode, valid_count + 1, item["kode"], None,
                     qty_sistem, ln["qty_fisik"], harga_wa_sen, ln["keterangan"], location_kode, branch_id),
                )
```

---

## 2. DDL FISIK `payroll_pph21_results` (`migrations/runner.py:2514-2585`)

```sql
    CREATE TABLE IF NOT EXISTS payroll_pph21_results (
        source_type               TEXT NOT NULL CHECK (source_type IN ('GAJI','UPAH','GAJI_MINGGUAN')),
        source_kode               TEXT NOT NULL,
        line_id                   INTEGER NOT NULL,
        person_type               TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','WORKER')),
        person_kode               TEXT NOT NULL,
        regulation_version        TEXT NOT NULL,
        input_hash                TEXT NOT NULL,
        status                    TEXT NOT NULL DEFAULT 'Posted' CHECK (status IN ('Posted','Void')),
        is_void                   INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0,1)),
        posted_at                 TEXT NOT NULL,
        journal_ref_kode          TEXT DEFAULT NULL,
        reversal_ref_kode         TEXT DEFAULT NULL,
        updated_at                TEXT DEFAULT NULL,
        metode_pajak              TEXT NOT NULL CHECK (metode_pajak IN (
            'TER_BULANAN',
            'TER_HARIAN',
            'PASAL_17_REKONSILIASI',
            'PASAL_17_50_PERSEN_HARIAN',
            'DEFERRED_TO_MONTHLY'
        )),
        rate_kode                 TEXT DEFAULT NULL,
        kategori_ter              TEXT DEFAULT NULL,
        status_ptkp               TEXT DEFAULT NULL,
        ptkp_nominal_sen          INTEGER NOT NULL DEFAULT 0,
        jumlah_hari_pajak         REAL NOT NULL DEFAULT 0.0,
        mtd_bruto_before_sen      INTEGER NOT NULL DEFAULT 0,
        mtd_tax_paid_before_sen   INTEGER NOT NULL DEFAULT 0,
        ytd_bruto_before_sen      INTEGER NOT NULL DEFAULT 0,
        ytd_tax_paid_before_sen   INTEGER NOT NULL DEFAULT 0,
        current_bruto_sen         INTEGER NOT NULL DEFAULT 0,
        current_dpp_sen           INTEGER NOT NULL DEFAULT 0,
        rate_applied_bp           INTEGER NOT NULL DEFAULT 0,
        bracket_details_json      TEXT DEFAULT NULL,
        pot_pph21_sen             INTEGER NOT NULL DEFAULT 0,
        pph21_refund_sen          INTEGER NOT NULL DEFAULT 0,
        created_at                TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by                TEXT DEFAULT 'system',
        branch_id                 INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        gaji_header_kode          TEXT DEFAULT NULL,
        upah_header_kode          TEXT DEFAULT NULL,
        gaji_mingguan_header_kode TEXT DEFAULT NULL,
        link_02                   TEXT DEFAULT NULL,
        PRIMARY KEY (source_type, source_kode, line_id),
        CONSTRAINT chk_pph21_parent CHECK (
            (gaji_header_kode IS NOT NULL AND upah_header_kode IS NULL     AND gaji_mingguan_header_kode IS NULL) OR
            (gaji_header_kode IS NULL     AND upah_header_kode IS NOT NULL AND gaji_mingguan_header_kode IS NULL) OR
            (gaji_header_kode IS NULL     AND upah_header_kode IS NULL     AND gaji_mingguan_header_kode IS NOT NULL)
        ),
        CONSTRAINT chk_pph21_type_match CHECK (
            (source_type = 'GAJI'          AND source_kode = gaji_header_kode) OR
            (source_type = 'UPAH'          AND source_kode = upah_header_kode) OR
            (source_type = 'GAJI_MINGGUAN' AND source_kode = gaji_mingguan_header_kode)
        ),
        CONSTRAINT chk_pph21_net_tax CHECK (
            (pot_pph21_sen >= 0 AND pph21_refund_sen = 0) OR
            (pot_pph21_sen = 0  AND pph21_refund_sen >= 0)
        ),
        CONSTRAINT chk_pph21_status_void CHECK (
            (status = 'Void'   AND is_void = 1) OR
            (status = 'Posted' AND is_void = 0)
        ),
        CONSTRAINT chk_pph21_harian_days CHECK (
            metode_pajak NOT IN ('TER_HARIAN','PASAL_17_50_PERSEN_HARIAN') OR jumlah_hari_pajak > 0
        ),
        FOREIGN KEY (gaji_header_kode)          REFERENCES gaji_header(kode)          ON DELETE RESTRICT,
        FOREIGN KEY (upah_header_kode)          REFERENCES upah_header(kode)          ON DELETE RESTRICT,
        FOREIGN KEY (gaji_mingguan_header_kode) REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
        FOREIGN KEY (gaji_header_kode,          line_id) REFERENCES gaji_lines(header_kode, id)          ON DELETE RESTRICT,
        FOREIGN KEY (upah_header_kode,          line_id) REFERENCES upah_lines(header_kode, id)          ON DELETE RESTRICT,
        FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
    );
```

---

## 3. ISI PENUH FILE TES (`tests/test_t04_k07_verification.py`, `L1-796`)

```python
import os
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from core.db_adapter import db, invalidate_schema_cache, _SQLiteAdapter
from migrations.runner import _create_database, _seed_data
from payroll.domain.payroll_orchestrator import calculate_all
from payroll.routes.payroll_api_router import (
    EmployeeBody,
    GajiBody,
    GajiLine,
    GajiMingguanBody,
    GajiMingguanLine,
    UpahBody,
    UpahLine,
    WorkerBody,
)
from payroll.services.employee_service import EmployeeService
from payroll.services.gaji_service import GajiService
from payroll.services.upah_service import UpahService
from payroll.services.worker_service import WorkerService
from routes.inventory_api import (
    StocktakeBody,
    StocktakeLineBody,
    StocktakeVoidBody,
    create_stocktake,
    get_stocktake,
    post_stocktake,
    update_stocktake,
    void_stocktake,
)
from routes.payroll_tax_report_api import _fetch_tax_report_data
from routes.petty_cash_api import (
    PettyCashLineModel,
    PettyCashPertjwbBody,
    _petty_cash_expense_context,
    get_settlement_drafts,
    pertanggungjawaban,
)
from routes.report_pdf_api import _stocktake_worksheet_context


TEST_USER = {"username": "auditor_t04", "role": "admin"}


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    # Activate Pusat node (10001) + cost center + base COA categories/accounts + inventory + RAB + petty cash
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PST", "Kantor Pusat Test", 1),
    )
    adapter.execute(
        "UPDATE users SET branch_id = 10001 WHERE id = 1",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, ?, ?, ?)",
        ("CC-PROYEK-A", "Proyek A", "Aktif", 1, 10001),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, ?, ?, ?)",
        ("CC-PROYEK-B", "Proyek B", "Aktif", 1, 10001),
    )

    cats = [
        ("ASSET", "Aset", "D", "BS", 1),
        ("LIABILITY", "Kewajiban", "K", "BS", 2),
        ("REVENUE", "Pendapatan", "K", "PL", 3),
        ("COGS", "Beban Pokok", "D", "PL", 4),
        ("EXPENSE", "Beban Operasional", "D", "PL", 5),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 10001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {
        r["kode"]: r["id"]
        for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()
    }

    coas = [
        ("1101", "Kas Kecil Operasional", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1102", "Kas Utama Pusat", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1131", "Kasbon Karyawan", cat_ids["ASSET"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1132", "Kasbon Tenaga Kerja", cat_ids["ASSET"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1140", "Persediaan Bahan Baku", cat_ids["ASSET"], None),
        ("2101", "Hutang Gaji Karyawan", cat_ids["LIABILITY"], None),
        ("2102", "Hutang Upah Lapangan", cat_ids["LIABILITY"], None),
        ("2111", "Hutang BPJS Kesehatan", cat_ids["LIABILITY"], None),
        ("2112", "Hutang BPJS TK", cat_ids["LIABILITY"], None),
        ("2113", "Hutang BPJS TK JHT", cat_ids["LIABILITY"], None),
        ("2114", "Hutang BPJS TK JP", cat_ids["LIABILITY"], None),
        ("2115", "Hutang BPJS TK JKK", cat_ids["LIABILITY"], None),
        ("2116", "Hutang BPJS TK JKM", cat_ids["LIABILITY"], None),
        ("2120", "Hutang PPh 21", cat_ids["LIABILITY"], None),
        ("4101", "Pendapatan Lain-Lain", cat_ids["REVENUE"], None),
        ("5101", "HPP Persediaan", cat_ids["COGS"], "ROLE_COGS"),
        ("6101", "Beban Gaji Kantor", cat_ids["EXPENSE"], None),
        ("6102", "Beban Upah Lapangan", cat_ids["EXPENSE"], None),
        ("6103", "Beban Operasional Kas Kecil", cat_ids["EXPENSE"], None),
        ("6104", "Beban BPJS Kesehatan", cat_ids["EXPENSE"], None),
        ("6105", "Beban BPJS TK", cat_ids["EXPENSE"], None),
        ("6106", "Beban Selisih Persediaan", cat_ids["EXPENSE"], None),
        ("6107", "Beban PPh 21", cat_ids["EXPENSE"], None),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cat_id, anchor_1),
        )

    settings_updates = {
        "current_branch_id": "10001",
        "head_branch_id": "10001",
        "status_pemotong_pph21": "0",
        "akun_kas_kecil": "1101",
        "akun_kas": "1102",
        "inv_coa_persediaan": "1140",
        "inv_coa_hpp": "5101",
        "akun_beban_selisih_persediaan": "6106",
        "akun_pendapatan_lain": "4101",
        "akun_gaji": "6101",
        "akun_hutang_gaji_employee": "2101",
        "akun_kasbon_employee": "1131",
        "akun_tk_langsung": "6102",
        "akun_hutang_upah_tk": "2102",
        "akun_kasbon_tk": "1132",
        "akun_pph21": "2120",
        "akun_beban_pph21": "6107",
        "akun_hutang_bpjs_kes": "2111",
        "akun_beban_bpjs_kes": "6104",
        "akun_hutang_bpjs_tk": "2112",
        "akun_beban_bpjs_tk": "6105",
        "akun_hutang_bpjs_tk_jht": "2113",
        "akun_hutang_bpjs_tk_jp": "2114",
        "akun_hutang_bpjs_tk_jkk": "2115",
        "akun_hutang_bpjs_tk_jkm": "2116",
        "akun_beban_bpjs_tk_jht": "6105",
        "akun_beban_bpjs_tk_jp": "6105",
        "akun_beban_bpjs_tk_jkk": "6105",
        "akun_beban_bpjs_tk_jkm": "6105",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    # Configure non-default branch prefixes in numbering_rules so validate_prefix_is_configured passes
    adapter.execute(
        "UPDATE numbering_rules SET prefix = prefix || 'PST' WHERE is_active = 1",
    )

    # Inventory master & initial stock for Stocktake (T4b)
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_UTAMA', 1, 10001)",
        ("GDG-01", "Gudang Utama 01"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_PROYEK', 1, 10001)",
        ("GDG-02", "Gudang Proyek 02"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
        "VALUES (?, ?, '1140', '5101', 1, 10001)",
        ("CAT-MAT", "Material Konstruksi"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES (?, ?, 'FISIK', 'CAT-MAT', 'SAK', 5000000, 1, 10001)",
        ("ITM-SEMEN", "Semen Portland"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_stock_balances(inv_item_kode, location_kode, branch_id, stok_qty, stok_booking) "
        "VALUES ('ITM-SEMEN', 'GDG-01', 10001, 10.0, 0.0)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_valuation_balances(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
        "VALUES ('ITM-SEMEN', 10001, 10.0, 50000000)",
    )

    # Payroll base labor group
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-01', 'Tim Lapangan A', 1, 10001)",
    )

    # Base employee for Petty Cash holder
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, jenis_pegawai, status_ptkp, status, is_active, branch_id) "
        "VALUES ('EMP-PC-01', 'Pemegang Kas Kecil', 'Admin', 'Tetap', NULL, 'Aktif', 1, 10001)",
    )
    # Seed open Petty Cash KELUAR voucher for T4a
    adapter.execute(
        "INSERT OR IGNORE INTO petty_cash(index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, status, is_void, is_active, branch_id) "
        "VALUES ('PC-OUT-001', '2026-11-01', 'KELUAR', 'EMP-PC-01', 'EMP-PC-01', 100000000, 'Dana Operasional', 'OUTSTANDING', 0, 1, 10001)",
    )

    # Seed RAB hierarchy: APPROVED on CC-PROYEK-A, DRAFT on CC-PROYEK-A, APPROVED on CC-PROYEK-B
    satuan_id = adapter.execute("SELECT id FROM rab_satuan LIMIT 1").fetchone()["id"]
    adapter.execute(
        "INSERT OR IGNORE INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) "
        "VALUES ('PRJ-A', 'Proyek A', 'CC-PROYEK-A', 'ACTIVE', 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) "
        "VALUES ('PRJ-B', 'Proyek B', 'CC-PROYEK-B', 'ACTIVE', 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-A-APP', 'PRJ-A', 1, 'V1 Approved', 'APPROVED', 1, 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-A-DRF', 'PRJ-A', 2, 'V2 Draft', 'DRAFT', 1, 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-B-APP', 'PRJ-B', 1, 'V1 Approved B', 'APPROVED', 1, 1, 10001)",
    )
    for ver_suffix in ("A-APP", "A-DRF", "B-APP"):
        ver_kode = f"VER-{ver_suffix}"
        fase_kode = f"FASE-{ver_suffix}"
        kel_kode = f"KEL-{ver_suffix}"
        item_kode = f"ITEM-{ver_suffix}"
        komp_kode = f"KOMP-{ver_suffix}"
        adapter.execute(
            "INSERT OR IGNORE INTO rab_fase(kode, version_kode, nama, urutan, created_by, branch_id) "
            "VALUES (?, ?, 'Persiapan', 1, 1, 10001)",
            (fase_kode, ver_kode),
        )
        adapter.execute(
            "INSERT OR IGNORE INTO rab_kelompok(kode, fase_kode, nama, urutan, is_active, created_by, branch_id) "
            "VALUES (?, ?, 'Kelompok 1', 1, 1, 1, 10001)",
            (kel_kode, fase_kode),
        )
        adapter.execute(
            "INSERT OR IGNORE INTO rab_item(kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, created_by, branch_id) "
            "VALUES (?, ?, 'Pekerjaan Persiapan', ?, 1, 100000, 100000, 1, 10001)",
            (item_kode, kel_kode, satuan_id),
        )
        adapter.execute(
            "INSERT OR IGNORE INTO rab_komponen(kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) "
            "VALUES (?, ?, 'BAHAN', 'Komponen Bahan', ?, 1, 100000, 100000, 1, 10001)",
            (komp_kode, item_kode, satuan_id),
        )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t04_k07_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_run.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _set_settings(**pairs):
    with db() as c:
        for k, v in pairs.items():
            c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))


def _create_emp_and_get_gaji_line(nama="Pegawai Test", ptkp=None, kes=0, tk=0, jkk="4", gp=Decimal("5000000")):
    with db() as c:
        res = EmployeeService.post_employee(
            c,
            EmployeeBody(
                kode=None,
                nama=nama,
                no_ktp="3201010101900001",
                jenis_pegawai="Tetap",
                tgl_masuk="2026-01-01",
                status_ptkp=ptkp,
                gaji_pokok=gp,
                ikut_bpjs_kes=kes,
                ikut_bpjs_tk=tk,
                kelas_risiko_jkk=jkk,
            ),
        )
        emp_kode = res["kode"]
    return emp_kode, GajiBody(
        periode="2026-11",
        tanggal="2026-11-15",
        lines=[GajiLine(employee_kode=emp_kode, gaji_pokok=gp, hari_kerja=22)],
    )


def _create_worker_and_get_upah_line(nama="Tukang Test", ptkp=None, kes=0, tk=0, jkk="4", upah=Decimal("200000")):
    with db() as c:
        res = WorkerService.post_worker(
            c,
            WorkerBody(
                kode=None,
                nama=nama,
                keahlian="Kayu",
                no_ktp="3201010101900002",
                jenis_pegawai="Harian",
                tgl_masuk="2026-01-01",
                status_ptkp=ptkp,
                upah_harian=upah,
                ikut_bpjs_kes=kes,
                ikut_bpjs_tk=tk,
                kelas_risiko_jkk=jkk,
            ),
        )
        wrk_kode = res["kode"]
        c.execute(
            "INSERT INTO labor_members(group_id, worker_kode, nama, jabatan, is_active, branch_id) "
            "VALUES (1, ?, ?, 'Tukang', 1, 10001)",
            (wrk_kode, nama),
        )
        member_id = c.execute("SELECT id FROM labor_members WHERE worker_kode = ?", (wrk_kode,)).scalar()
    return wrk_kode, UpahBody(
        tanggal="2026-11-15",
        group_id=1,
        cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08",
        tgl_akhir="2026-11-14",
        lines=[UpahLine(member_id=member_id, hari_kerja=6, upah_harian_default=upah, upah_pokok=upah * 6)],
    )


# ── T1: RELAKSASI PTKP NON-PEMOTONG PPH 21 ───────────────────────────────────

def test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21():
    _set_settings(status_pemotong_pph21="0")

    emp_kode, gaji_body = _create_emp_and_get_gaji_line(nama="Emp Non Pemotong", ptkp="")
    wrk_kode, upah_body = _create_worker_and_get_upah_line(nama="Tukang Non Pemotong", ptkp=None)

    with db() as c:
        # Update also allows blank PTKP
        WorkerService.put_worker(
            c,
            wrk_kode,
            WorkerBody(
                kode=wrk_kode,
                nama="Tukang Non Pemotong Updated",
                keahlian="Kayu",
                no_ktp="3201010101900002",
                jenis_pegawai="Harian",
                tgl_masuk="2026-01-01",
                status_ptkp="   ",
                upah_harian=Decimal("200000"),
            ),
        )
        emp_row = c.execute("SELECT status_ptkp FROM employees WHERE kode = ?", (emp_kode,)).fetchone()
        wrk_row = c.execute("SELECT status_ptkp FROM workers WHERE kode = ?", (wrk_kode,)).fetchone()
        prof_emp = c.execute("SELECT status_ptkp FROM personnel_tax_profiles WHERE person_kode = ?", (emp_kode,)).fetchone()
        prof_wrk = c.execute("SELECT status_ptkp FROM personnel_tax_profiles WHERE person_kode = ?", (wrk_kode,)).fetchone()

        assert emp_row["status_ptkp"] is None
        assert wrk_row["status_ptkp"] is None
        assert prof_emp["status_ptkp"] == "-"
        assert prof_wrk["status_ptkp"] == "-"

        # Direct orchestrator check
        orch = calculate_all(
            c=c,
            source_type="GAJI",
            jenis_pegawai="Tetap",
            person_kode=emp_kode,
            tanggal="2026-11-15",
            kelas_risiko_jkk="4",
            ikut_bpjs_kes=0,
            ikut_bpjs_tk=0,
            status_ptkp="",
            npwp_ada=1,
            hitung_pph21=False,
            bruto_bpjs_sen=0,
            bruto_pph_sen=500000000,
        )
        assert orch["pph21"]["pot_pph21_sen"] == 0
        assert orch["pph21"]["metode_pajak"] == "NON_PEMOTONG"
        assert orch["pph21"]["kategori_ter"] == "-"
        assert orch["pph21"]["rate_kode"] == "NON_PEMOTONG"

    with db() as c:
        calc_g = GajiService.calculate_draft_gaji(c, gaji_body)
        assert Decimal(str(calc_g["lines"][0]["pot_pph21"])) == Decimal("0")
        post_g = GajiService.post_gaji(c, gaji_body, actor="tester")
        snap_g = c.execute(
            "SELECT rate_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_kode = ?",
            (post_g["id"],),
        ).fetchone()
        assert snap_g["rate_kode"] == "NON_PEMOTONG"
        assert snap_g["pot_pph21_sen"] == 0

    with db() as c:
        calc_u = UpahService.calculate_upah(c, upah_body)
        assert Decimal(str(calc_u["lines"][0]["pot_pph21"])) == Decimal("0")
        post_u = UpahService.post_upah(c, upah_body, actor="tester")
        snap_u = c.execute(
            "SELECT rate_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_kode = ?",
            (post_u["id"],),
        ).fetchone()
        assert snap_u["rate_kode"] == "NON_PEMOTONG"
        assert snap_u["pot_pph21_sen"] == 0


def test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code():
    _set_settings(status_pemotong_pph21="1")

    with db() as c:
        with pytest.raises(HTTPException) as exc_e:
            EmployeeService.post_employee(
                c,
                EmployeeBody(
                    kode="EMP-ERR-01",
                    nama="Karyawan Tanpa PTKP",
                    no_ktp="3201010101900001",
                    jenis_pegawai="Tetap",
                    status_ptkp=None,
                ),
            )
        assert exc_e.value.status_code == 400

        with pytest.raises(HTTPException) as exc_w:
            WorkerService.post_worker(
                c,
                WorkerBody(
                    kode="TKG-ERR-01",
                    nama="Tukang Tanpa PTKP",
                    no_ktp="3201010101900002",
                    status_ptkp="",
                ),
            )
        assert exc_w.value.status_code == 400

        with pytest.raises(HTTPException) as exc_inv:
            EmployeeService.post_employee(
                c,
                EmployeeBody(
                    kode="EMP-INV-01",
                    nama="PTKP Palsu",
                    no_ktp="3201010101900001",
                    jenis_pegawai="Tetap",
                    status_ptkp="XYZ/99",
                ),
            )
        assert exc_inv.value.status_code == 400

        # Valid active PTKP succeeds
        EmployeeService.post_employee(
            c,
            EmployeeBody(
                kode=None,
                nama="Karyawan TK0",
                no_ktp="3201010101900001",
                jenis_pegawai="Tetap",
                tgl_masuk="2026-01-01",
                status_ptkp="TK/0",
                gaji_pokok=Decimal("10000000"),
            ),
        )

    # Toggle: created while non-pemotong, then switched to pemotong -> payroll must reject 400
    _set_settings(status_pemotong_pph21="0")
    _, gaji_body_missing = _create_emp_and_get_gaji_line(nama="Emp Late", ptkp=None)
    _set_settings(status_pemotong_pph21="1")
    with db() as c:
        with pytest.raises(HTTPException) as exc_calc:
            GajiService.calculate_draft_gaji(c, gaji_body_missing)
        assert exc_calc.value.status_code == 400


def test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing():
    _set_settings(status_pemotong_pph21="0")
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp Report", ptkp=None)
    _, upah_body = _create_worker_and_get_upah_line(nama="Tukang Report", ptkp=None)

    with db() as c:
        GajiService.post_gaji(c, gaji_body, actor="tester")
        UpahService.post_upah(c, upah_body, actor="tester")

    with db() as c:
        rpt = _fetch_tax_report_data(c, 10001, "2026-11-01", "2026-11-30")
        assert len(rpt["karyawan"]) == 1
        assert len(rpt["tukang"]) == 1
        assert rpt["karyawan"][0]["status_ptkp"] == "-"
        assert rpt["tukang"][0]["status_ptkp"] == "-"


# ── T2: GUARD BPJS ANTI HTTP 500 & ZERO SILENT FALLBACK ──────────────────────

def test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa():
    _set_settings(
        status_pemotong_pph21="0",
        dasar_pengenaan_bpjs="",
        dasar_pengenaan_bpjs_upah="[]",
        akun_hutang_bpjs_kes="",
        akun_beban_bpjs_kes="",
        akun_hutang_bpjs_tk="",
        akun_beban_bpjs_tk="",
        akun_hutang_bpjs_tk_jht="",
        akun_beban_bpjs_tk_jht="",
    )
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp No BPJS", kes=0, tk=0)
    _, upah_body = _create_worker_and_get_upah_line(nama="Tukang No BPJS", kes=0, tk=0)

    with db() as c:
        c.execute("DELETE FROM tax_rates WHERE jenis = 'BPJS'")

    with db() as c:
        res_g = GajiService.post_gaji(c, gaji_body, actor="tester")
        assert res_g["ok"] is True

    with db() as c:
        res_u = UpahService.post_upah(c, upah_body, actor="tester")
        assert res_u["ok"] is True


def test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback():
    _set_settings(status_pemotong_pph21="0")
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp BPJS 1", kes=1, tk=1, jkk="4")
    _, upah_body = _create_worker_and_get_upah_line(nama="Tukang BPJS 1", kes=1, tk=1, jkk="4")

    # (i) Invalid / empty dasar_pengenaan_bpjs & dasar_pengenaan_bpjs_upah -> HTTP 400
    for bad_val in ("", "{not-json", "[]"):
        _set_settings(dasar_pengenaan_bpjs=bad_val, dasar_pengenaan_bpjs_upah=bad_val)
        with db() as c:
            with pytest.raises(HTTPException) as exc_g:
                GajiService.calculate_draft_gaji(c, gaji_body)
            assert exc_g.value.status_code == 400
            with pytest.raises(HTTPException) as exc_u:
                UpahService.calculate_upah(c, upah_body)
            assert exc_u.value.status_code == 400

    # Restore valid BPJS base settings
    _set_settings(
        dasar_pengenaan_bpjs='["gaji_pokok"]',
        dasar_pengenaan_bpjs_upah='["upah_pokok"]',
    )

    # (ii) Missing / invalid kelas_risiko_jkk when ikut_bpjs_tk == 1 -> HTTP 400 (bypass SQL CHECK by testing anchor via service? Wait: test empty/wrong setting or CHECK - let's test COA BPJS TK missing on Upah)
    # Test COA BPJS TK missing in upah_service even when JHT is populated -> HTTP 400 (zero fallback to JHT!)
    _set_settings(akun_hutang_bpjs_tk="", akun_hutang_bpjs_tk_jht="2113")
    with db() as c:
        with pytest.raises(HTTPException) as exc_coa:
            UpahService.post_upah(c, upah_body, actor="tester")
        assert exc_coa.value.status_code == 400

    # Restore COA BPJS TK, clear BPJS tax_rates -> HTTP 400 (not 500)
    _set_settings(akun_hutang_bpjs_tk="2112")
    with db() as c:
        c.execute("DELETE FROM tax_rates WHERE jenis = 'BPJS'")
    with db() as c:
        with pytest.raises(HTTPException) as exc_rate_g:
            GajiService.calculate_draft_gaji(c, gaji_body)
        assert exc_rate_g.value.status_code == 400
        with pytest.raises(HTTPException) as exc_rate_u:
            UpahService.calculate_upah(c, upah_body)
        assert exc_rate_u.value.status_code == 400


def test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500():
    _set_settings(status_pemotong_pph21="0", dasar_pengenaan_bpjs='["gaji_pokok"]')
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp Zero", kes=1, tk=1, gp=Decimal("0"))

    with db() as c:
        c.execute("DELETE FROM tax_rates WHERE jenis = 'BPJS'")

    with db() as c:
        calc = GajiService.calculate_draft_gaji(c, gaji_body)
        assert Decimal(str(calc["lines"][0]["pot_bpjs_kes"])) == Decimal("0")
        assert Decimal(str(calc["lines"][0]["pot_bpjs_tk"])) == Decimal("0")


# ── T3: HAPUS FIELD SILUMAN payment_method_kode DI AKRUAL PAYROLL ──────────────

def test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat():
    for cls in (GajiBody, UpahBody, GajiMingguanBody):
        assert "payment_method_kode" not in cls.model_fields

    # Without payment_method_kode
    g = GajiBody(periode="2026-11", tanggal="2026-11-15", lines=[GajiLine(employee_kode="EMP-1")])
    u = UpahBody(
        tanggal="2026-11-15", group_id=1, cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08", tgl_akhir="2026-11-14",
        lines=[UpahLine(member_id=1)],
    )
    gm = GajiMingguanBody(
        minggu_ke="2026-W46", tgl_mulai="2026-11-09", tgl_akhir="2026-11-15",
        tanggal="2026-11-15", lines=[GajiMingguanLine(employee_kode="EMP-1")],
    )
    assert not hasattr(g, "payment_method_kode")
    assert not hasattr(u, "payment_method_kode")
    assert not hasattr(gm, "payment_method_kode")

    # Legacy payload sending payment_method_kode is still accepted cleanly (no 422)
    g_legacy = GajiBody(
        periode="2026-11", tanggal="2026-11-15", payment_method_kode="TRANSFER",
        lines=[GajiLine(employee_kode="EMP-1")],
    )
    u_legacy = UpahBody(
        tanggal="2026-11-15", group_id=1, cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08", tgl_akhir="2026-11-14", payment_method_kode="TUNAI",
        lines=[UpahLine(member_id=1)],
    )
    assert not hasattr(g_legacy, "payment_method_kode")
    assert not hasattr(u_legacy, "payment_method_kode")


# ── T4A: SILENT FIELD DROP rab_komponen_kode PADA petty_cash_lines ─────────────

def test_t4a_petty_cash_persists_and_validates_rab_komponen_kode():
    # Rejects linking rab_komponen_kode without cost_center -> HTTP 400
    body_no_cc = PettyCashPertjwbBody(
        tanggal="2026-11-15",
        petty_cash_index_id="PC-OUT-001",
        keterangan="Test no CC",
        is_draft=True,
        lines=[
            PettyCashLineModel(
                tanggal_nota="2026-11-10",
                keterangan="Beli paku",
                nominal=Decimal("50000"),
                coa_kode="6103",
                cost_center=None,
                rab_komponen_kode="KOMP-A-APP",
            )
        ],
    )
    with pytest.raises(HTTPException) as exc_nocc:
        pertanggungjawaban(body_no_cc, idempotency_key=None, user=TEST_USER)
    assert exc_nocc.value.status_code == 400

    # Rejects DRAFT RAB component or wrong cost_center component -> HTTP 400
    for bad_komp in ("KOMP-A-DRF", "KOMP-B-APP", "KOMP-GHOST"):
        body_bad = PettyCashPertjwbBody(
            tanggal="2026-11-15",
            petty_cash_index_id="PC-OUT-001",
            keterangan="Test bad RAB",
            is_draft=True,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-11-10",
                    keterangan="Beli paku",
                    nominal=Decimal("50000"),
                    coa_kode="6103",
                    cost_center="CC-PROYEK-A",
                    rab_komponen_kode=bad_komp,
                )
            ],
        )
        with pytest.raises(HTTPException) as exc_bad:
            pertanggungjawaban(body_bad, idempotency_key=None, user=TEST_USER)
        assert exc_bad.value.status_code == 400

    # Valid APPROVED RAB component persists in DRAFT and returns via get_settlement_drafts
    body_draft = PettyCashPertjwbBody(
        tanggal="2026-11-15",
        petty_cash_index_id="PC-OUT-001",
        keterangan="Draft RAB",
        is_draft=True,
        lines=[
            PettyCashLineModel(
                tanggal_nota="2026-11-10",
                keterangan="Beli semen",
                nominal=Decimal("100000"),
                coa_kode="6103",
                cost_center="CC-PROYEK-A",
                rab_komponen_kode="KOMP-A-APP",
            )
        ],
    )
    draft_res = pertanggungjawaban(body_draft, idempotency_key=None, user=TEST_USER)
    assert draft_res["ok"] is True
    drafts = get_settlement_drafts()
    assert drafts[0]["lines"][0]["rab_komponen_kode"] == "KOMP-A-APP"

    # Valid APPROVED RAB component persists in POSTED and returns in _petty_cash_expense_context
    body_post = PettyCashPertjwbBody(
        tanggal="2026-11-15",
        petty_cash_index_id="PC-OUT-001",
        keterangan="Posted RAB",
        is_draft=False,
        lines=[
            PettyCashLineModel(
                tanggal_nota="2026-11-10",
                keterangan="Beli semen final",
                nominal=Decimal("150000"),
                coa_kode="6103",
                cost_center="CC-PROYEK-A",
                rab_komponen_kode="KOMP-A-APP",
            )
        ],
    )
    post_res = pertanggungjawaban(body_post, idempotency_key=None, user=TEST_USER)
    ptjwb_id = post_res["settlement_id"]

    with db() as c:
        line_row = c.execute(
            "SELECT rab_komponen_kode FROM petty_cash_lines WHERE link_02 = ?",
            (ptjwb_id,),
        ).fetchone()
        assert line_row["rab_komponen_kode"] == "KOMP-A-APP"
        ctx = _petty_cash_expense_context(c, ptjwb_id, 10001)
        assert len(ctx["rows"]) == 1
        assert int(ctx["rows"][0]["nominal"]) == 15000000


# ── T4B: SILENT FIELD DROP location_kode PADA inv_stocktake_lines ──────────────

def test_t4b_stocktake_persists_validates_and_voids_line_location_kode():
    # Rejects mismatching line location_kode vs header location_kode -> HTTP 400
    with pytest.raises(HTTPException) as exc_mis:
        create_stocktake(
            StocktakeBody(
                tgl_stocktake="2026-11-15",
                location_kode="GDG-01",
                lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=8, location_kode="GDG-02")],
            ),
            user=TEST_USER,
        )
    assert exc_mis.value.status_code == 400

    # Create without explicit line location_kode -> mirrors header GDG-01
    created = create_stocktake(
        StocktakeBody(
            tgl_stocktake="2026-11-15",
            location_kode="GDG-01",
            keterangan="Opname test",
            lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=9)],
        ),
        user=TEST_USER,
    )
    st_kode = created["kode"]
    fetched = get_stocktake(st_kode)
    assert fetched["lines"][0]["location_kode"] == "GDG-01"

    # Update with matching line location_kode -> still GDG-01; mismatch -> 400
    with pytest.raises(HTTPException) as exc_upd_mis:
        update_stocktake(
            st_kode,
            StocktakeBody(
                tgl_stocktake="2026-11-15",
                location_kode="GDG-01",
                lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=8, location_kode="GDG-02")],
            ),
            u=TEST_USER,
        )
    assert exc_upd_mis.value.status_code == 400

    update_stocktake(
        st_kode,
        StocktakeBody(
            tgl_stocktake="2026-11-15",
            location_kode="GDG-01",
            lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=8, location_kode="GDG-01")],
        ),
        u=TEST_USER,
    )

    with db() as c:
        ws_ctx = _stocktake_worksheet_context(c, st_kode, 10001)
        assert ws_ctx["rows"][0]["location_kode"] == "GDG-01"

    # Post deficit (10 -> 8) & verify stock balance reduced at GDG-01, then Void restores to 10
    post_res = post_stocktake(st_kode, idempotency_key=None, user=TEST_USER)
    assert post_res["ok"] is True
    with db() as c:
        bal = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-SEMEN' AND location_kode='GDG-01' AND branch_id=10001"
        ).scalar()
        assert bal == 8.0

    void_res = void_stocktake(st_kode, StocktakeVoidBody(void_reason="Salah hitung"), user=TEST_USER)
    assert void_res["ok"] is True
    with db() as c:
        bal_after = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-SEMEN' AND location_kode='GDG-01' AND branch_id=10001"
        ).scalar()
        assert bal_after == 10.0
```

---

## 4. OUTPUT MENTAH PYTEST (`py -m pytest tests/test_t04_k07_verification.py -v`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 9 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 11%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 22%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 33%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 44%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 55%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 66%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 77%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 88%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 525 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 525 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 9 passed, 1050 warnings in 4.52s =======================
```
