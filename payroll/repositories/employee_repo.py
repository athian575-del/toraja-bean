from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE]
# [AI CONTEXT] ACTIVE DATABASE TABLES: employees
# DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
import logging
from payroll.utils.response_helpers import row, rows
from core.numbering import generate_kode, validate_kode_format
from core.money import to_sen, from_sen
from fastapi import HTTPException
from datetime import datetime
from core.audit_service import write_audit



_log = logging.getLogger(__name__)

class EmployeeRepository:
    # [OVERRIDE FROZEN SECTION — T-17 K-21: Filter active_only pada get_all karyawan]
    @staticmethod
    def get_all(c, active_only: int = 1):
        where_clause = "WHERE e.is_active=1 " if int(active_only) != 0 else ""
        res = rows(c.execute(f"""
            SELECT e.*, COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan 
            FROM employees e
            LEFT JOIN personnel_tax_profiles ptp ON e.kode = ptp.person_kode AND ptp.kat_emp = 'EMPLOYEE' AND ptp.is_active = 1
            {where_clause}ORDER BY e.nama
        """).fetchall())
        for r in res:
            r['gaji_pokok'] = from_sen(r.get('gaji_pokok') or 0)
            r['tunj_jabatan_standar'] = from_sen(r.get('tunj_jabatan_standar') or 0)
            r['tunj_transport_standar'] = from_sen(r.get('tunj_transport_standar') or 0)
            r['tunj_makan_standar'] = from_sen(r.get('tunj_makan_standar') or 0)
        return res

    @staticmethod
    def create(c, b, actor: str = "system"):
        from core.settings import get_current_branch_id
        kode = b.kode if b.kode else generate_kode(c, 'employee', b.nama)
        if b.kode and not validate_kode_format(c, 'employee', b.kode):
            raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
        branch_id = get_current_branch_id(c)
        try:
            # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
            c.execute(
                """
                INSERT INTO employees (
                    kode, nama, jabatan, divisi, no_ktp, npwp, npwp_ada, no_telp,
                    kontak_darurat_nama, kontak_darurat_telp, golongan_darah, email,
                    alamat, kota, provinsi, kode_pos, foto_ktp, jenis_pegawai,
                    status_ptkp, gaji_pokok, tunj_jabatan_standar, tunj_transport_standar,
                    tunj_makan_standar, tgl_masuk, tgl_lahir, tgl_keluar, alasan_keluar,
                    status, ikut_bpjs_kes, no_bpjs_kes, ikut_bpjs_tk, no_bpjs_tk,
                    bank_nama, bank_rekening, bank_atas_nama, coa_beban_gaji_kode,
                    coa_hutang_gaji_kode, coa_kasbon_kode, anchor_1, anchor_2, kat_emp, kelas_risiko_jkk,
                    created_by, branch_id
                ) VALUES (
                    :kode, :nama, :jabatan, :divisi, :no_ktp, :npwp, :npwp_ada, :no_telp,
                    :kontak_darurat_nama, :kontak_darurat_telp, :golongan_darah, :email,
                    :alamat, :kota, :provinsi, :kode_pos, :foto_ktp, :jenis_pegawai,
                    :status_ptkp, :gaji_pokok, :tunj_jabatan_standar, :tunj_transport_standar,
                    :tunj_makan_standar, :tgl_masuk, :tgl_lahir, :tgl_keluar, :alasan_keluar,
                    :status, :ikut_bpjs_kes, :no_bpjs_kes, :ikut_bpjs_tk, :no_bpjs_tk,
                    :bank_nama, :bank_rekening, :bank_atas_nama, :coa_beban_gaji_kode,
                    :coa_hutang_gaji_kode, :coa_kasbon_kode, :anchor_1, :anchor_2, :kat_emp, :kelas_risiko_jkk,
                    :created_by, :branch_id
                )
                """,
                {
                    "kode": kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
                    "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
                    "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
                    "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
                    "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
                    "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
                    "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
                    "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
                    "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
                    "alasan_keluar": b.alasan_keluar, "status": b.status,
                    "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
                    "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
                    "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
                    "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
                    "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
                    "kat_emp": 'EMPLOYEE', "kelas_risiko_jkk": b.kelas_risiko_jkk,
                    "created_by": actor, "branch_id": branch_id
                }
            )
        except c.integrity_error():
            raise HTTPException(400, f"Kode karyawan '{kode}' sudah ada")
        except Exception as e:
            _log.error(f"Unhandled exception saat insert employee kode={kode}", exc_info=True)
            raise HTTPException(500, f"Gagal menyimpan data karyawan: {e}")

        write_audit(
            c,
            'employees',
            kode,
            'INSERT',
            None,
            {
                "kode": kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
                "status": b.status, "gaji_pokok": to_sen(b.gaji_pokok), "branch_id": branch_id,
            },
            user=actor,
        )
            
        # [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
        now = get_current_time_str()
        upd = c.execute(
            """
            UPDATE personnel_tax_profiles 
            SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
            WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
            """,
            {
                "skema": getattr(b, "skema_pemotongan", "GROSS"),
                "npwp": b.npwp or "",
                "ptkp": (b.status_ptkp or "").strip() or "-",
                "branch_id": branch_id,
                "now": now,
                "person_kode": kode,
                "kat_emp": "EMPLOYEE"
            }
        ).rowcount

        if upd == 0:
            c.execute(
                """
                INSERT INTO personnel_tax_profiles 
                (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
                VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
                ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
                    kat_emp=excluded.kat_emp,
                    skema_pemotongan=excluded.skema_pemotongan,
                    npwp=excluded.npwp,
                    status_ptkp=excluded.status_ptkp,
                    is_active=1,
                    branch_id=excluded.branch_id,
                    updated_at=CURRENT_TIMESTAMP
                """,
                {
                    "person_kode": kode,
                    "kat_emp": "EMPLOYEE",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
                    "branch_id": branch_id
                }
            )

        return {"ok": True, "kode": kode}

    # [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
    @staticmethod
    def update(c, kode, b, actor: str = "system"):
        from core.settings import get_current_branch_id
        # Fetch existing state for audit trail
        existing = c.execute("SELECT kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,kontak_darurat_nama,kontak_darurat_telp,golongan_darah,email,alamat,kota,provinsi,kode_pos,foto_ktp,jenis_pegawai,status_ptkp,gaji_pokok,tunj_jabatan_standar,tunj_transport_standar,tunj_makan_standar,tgl_masuk,tgl_lahir,tgl_keluar,alasan_keluar,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,kelas_risiko_jkk,branch_id FROM employees WHERE kode=?", (kode,)).fetchone()
        old_data = dict(existing) if existing else None
        target_branch_id = int(existing["branch_id"]) if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c)

        new_kode = b.kode if b.kode else kode
        now = get_current_time_str()

        # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
        c.execute(
            """
            UPDATE employees SET 
                kode=:new_kode, nama=:nama, jabatan=:jabatan, divisi=:divisi,
                no_ktp=:no_ktp, npwp=:npwp, npwp_ada=:npwp_ada, no_telp=:no_telp,
                kontak_darurat_nama=:kontak_darurat_nama, kontak_darurat_telp=:kontak_darurat_telp,
                golongan_darah=:golongan_darah, email=:email, alamat=:alamat, kota=:kota,
                provinsi=:provinsi, kode_pos=:kode_pos, foto_ktp=:foto_ktp,
                jenis_pegawai=:jenis_pegawai, status_ptkp=:status_ptkp, gaji_pokok=:gaji_pokok,
                tunj_jabatan_standar=:tunj_jabatan_standar, tunj_transport_standar=:tunj_transport_standar,
                tunj_makan_standar=:tunj_makan_standar, tgl_masuk=:tgl_masuk, tgl_lahir=:tgl_lahir,
                tgl_keluar=:tgl_keluar, alasan_keluar=:alasan_keluar, status=:status,
                ikut_bpjs_kes=:ikut_bpjs_kes, no_bpjs_kes=:no_bpjs_kes, ikut_bpjs_tk=:ikut_bpjs_tk,
                no_bpjs_tk=:no_bpjs_tk, bank_nama=:bank_nama, bank_rekening=:bank_rekening,
                bank_atas_nama=:bank_atas_nama, coa_beban_gaji_kode=:coa_beban_gaji_kode,
                coa_hutang_gaji_kode=:coa_hutang_gaji_kode, coa_kasbon_kode=:coa_kasbon_kode,
                anchor_1=:anchor_1, anchor_2=:anchor_2, updated_at=:updated_at, updated_by=:updated_by,
                kelas_risiko_jkk=:kelas_risiko_jkk
            WHERE kode=:old_kode
            """,
            {
                "new_kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
                "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
                "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
                "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
                "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
                "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
                "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
                "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
                "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
                "alasan_keluar": b.alasan_keluar, "status": b.status,
                "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
                "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
                "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
                "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
                "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
                "updated_at": now, "updated_by": actor, "old_kode": kode, "kelas_risiko_jkk": b.kelas_risiko_jkk
            }
        )

        new_data = {
            "kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
            "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
            "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
            "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
            "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, "foto_ktp": b.foto_ktp,
            "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
            "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
            "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
            "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
            "alasan_keluar": b.alasan_keluar, "status": b.status,
            "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
            "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
            "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
            "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
            "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
            "kelas_risiko_jkk": b.kelas_risiko_jkk
        }
        write_audit(c, 'employees', kode, 'UPDATE', old_data, new_data, user=actor)

        upd = c.execute(
            """
            UPDATE personnel_tax_profiles 
            SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
            WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
            """,
            {
                "skema": getattr(b, "skema_pemotongan", "GROSS"),
                "npwp": b.npwp or "",
                "ptkp": (b.status_ptkp or "").strip() or "-",
                "branch_id": target_branch_id,
                "now": now,
                "person_kode": new_kode,
                "kat_emp": "EMPLOYEE"
            }
        ).rowcount

        if upd == 0:
            c.execute(
                """
                INSERT INTO personnel_tax_profiles 
                (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
                VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
                ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
                    kat_emp=excluded.kat_emp,
                    skema_pemotongan=excluded.skema_pemotongan,
                    npwp=excluded.npwp,
                    status_ptkp=excluded.status_ptkp,
                    is_active=1,
                    branch_id=excluded.branch_id,
                    updated_at=CURRENT_TIMESTAMP
                """,
                {
                    "person_kode": new_kode,
                    "kat_emp": "EMPLOYEE",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
                    "branch_id": target_branch_id
                }
            )

    @staticmethod
    def update_foto(c, kode, foto_path):
        from core.database.data_paths import UPLOAD_DIR
        from core.utils import remove_upload_file_if_exists
        old_row = c.execute("SELECT foto_ktp FROM employees WHERE kode=?", (kode,)).fetchone()
        old_foto = old_row["foto_ktp"] if old_row else ""
        c.execute("UPDATE employees SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        if old_foto and old_foto != foto_path:
            remove_upload_file_if_exists(UPLOAD_DIR, old_foto)
        return {"ok": True}

    # [OVERRIDE FROZEN SECTION — T-17 K-21: Guard 404/double-deactivate & audit actor]
    @staticmethod
    def deactivate(c, kode, actor: str = "system"):
        row = c.execute("SELECT kode, status, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Karyawan {kode} tidak ditemukan")
        if int(row["is_active"] or 0) == 0 and str(row["status"] or "").strip().upper() == "NON-AKTIF":
            raise HTTPException(400, f"Karyawan {kode} sudah non-aktif")
        c.execute(
            "UPDATE employees SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
            (actor, kode),
        )
        write_audit(
            c, 'employees', kode, 'UPDATE',
            {"is_active": row["is_active"], "status": row["status"]},
            {"is_active": 0, "status": "Non-Aktif"},
            user=actor,
        )
        return {"ok": True}

    # [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali karyawan non-aktif & audit actor]
    @staticmethod
    def reactivate(c, kode, actor: str = "system"):
        row = c.execute("SELECT kode, status, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Karyawan {kode} tidak ditemukan")
        if int(row["is_active"] or 0) == 1 and str(row["status"] or "").strip().upper() == "AKTIF":
            raise HTTPException(400, f"Karyawan {kode} sudah aktif")
        c.execute(
            "UPDATE employees SET is_active=1, status='Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
            (actor, kode),
        )
        write_audit(
            c, 'employees', kode, 'UPDATE',
            {"is_active": row["is_active"], "status": row["status"]},
            {"is_active": 1, "status": "Aktif"},
            user=actor,
        )
        return {"ok": True}
