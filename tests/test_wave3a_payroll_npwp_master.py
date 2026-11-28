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
