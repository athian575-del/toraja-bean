from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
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

class WorkerRepository:
    @staticmethod
    def get_all(c, keahlian=None, active_only=1):
        q = """
            SELECT w.kode, w.nama, w.keahlian, w.status, w.upah_harian, w.upah_lembur_jam, w.uang_makan_harian, w.is_active,
                (SELECT GROUP_CONCAT(lg.nama, ', ') 
                 FROM labor_members lm 
                 JOIN labor_groups lg ON lg.id = lm.group_id 
                 WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_nama,
                (SELECT GROUP_CONCAT(lg.kode, ', ') 
                 FROM labor_members lm 
                 JOIN labor_groups lg ON lg.id = lm.group_id 
                 WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_kodes,
                COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
            FROM workers w
            LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
        """
        p, cond = [], []
        if active_only: cond.append("w.is_active=1")
        if keahlian:    cond.append("w.keahlian=?"); p.append(keahlian)
        if cond: q += " WHERE " + " AND ".join(cond)
        q += " ORDER BY w.nama"
        res = rows(c.execute(q, p).fetchall())
        for r in res:
            r['upah_harian'] = from_sen(r['upah_harian'] or 0)
            r['upah_lembur_jam'] = from_sen(r['upah_lembur_jam'] or 0)
            r['uang_makan_harian'] = from_sen(r['uang_makan_harian'] or 0)
        return res

    @staticmethod
    def get_worker_groups(c, worker_kode):
        return rows(c.execute(
            "SELECT lg.kode, lg.nama, (CASE WHEN lm.jabatan = 'Mandor' THEN 1 ELSE 0 END) as is_mandor FROM labor_members lm "
            "JOIN labor_groups lg ON lg.id=lm.group_id "
            "WHERE lm.worker_kode=? AND lm.is_active=1 AND lg.is_active=1", (worker_kode,)
        ).fetchall())

    @staticmethod
    def get_keahlian_list(c):
        return [r['keahlian'] for r in c.execute(
            "SELECT DISTINCT keahlian FROM workers WHERE keahlian!='' ORDER BY keahlian"
        ).fetchall()]

    @staticmethod
    def get_by_kode(c, worker_kode):
        w = row(c.execute("""
            SELECT w.*, COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
            FROM workers w
            LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
            WHERE w.kode=?
        """, (worker_kode,)).fetchone())
        if not w: raise HTTPException(404, f"Tukang dengan kode {worker_kode} tidak ditemukan")
        w['upah_harian'] = from_sen(w['upah_harian'] or 0)
        w['uang_makan_harian'] = from_sen(w['uang_makan_harian'] or 0)
        w['upah_lembur_jam'] = from_sen(w['upah_lembur_jam'] or 0)
        return w

    @staticmethod
    def create(c, b, actor: str = "system"):
        from core.settings import get_current_branch_id
        kode = b.kode if b.kode else generate_kode(c, 'worker', b.nama)
        if b.kode and not validate_kode_format(c, 'worker', b.kode):
            raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
        branch_id = get_current_branch_id(c)
        try:
            # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
            c.execute(
                """
                INSERT INTO workers (
                    kode, nama, keahlian, no_ktp, npwp, npwp_ada, no_telp,
                    alamat, kota, provinsi, kode_pos, tgl_lahir, tgl_masuk,
                    tgl_keluar, alasan_keluar, status, jenis_pegawai, status_ptkp,
                    ikut_bpjs_kes, no_bpjs_kes, ikut_bpjs_tk, no_bpjs_tk,
                    bank_nama, bank_rekening, bank_atas_nama, upah_harian,
                    uang_makan_harian, upah_lembur_jam, nama_kontak_darurat, telp_kontak_darurat,
                    foto_ktp, coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode, anchor_1, anchor_2, kat_emp, kelas_risiko_jkk,
                    created_by, branch_id
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?,
                    ?, ?
                )
                """,
                (kode, b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
                 b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
                 b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
                 b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
                 b.bank_nama, b.bank_rekening, b.bank_atas_nama, 
                 to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam), 
                 b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp,
                 b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, 'WORKER', b.kelas_risiko_jkk,
                 actor, branch_id)
            )
        except c.integrity_error():
            raise HTTPException(400, f"Kode tukang '{kode}' sudah ada")
        except Exception as e:
            _log.error(f"Unhandled exception saat insert worker kode={kode}", exc_info=True)
            raise HTTPException(500, f"Gagal menyimpan data tukang: {e}")

        write_audit(
            c,
            'workers',
            kode,
            'INSERT',
            None,
            {
                "kode": kode, "nama": b.nama, "keahlian": b.keahlian,
                "status": b.status, "upah_harian": to_sen(b.upah_harian), "branch_id": branch_id,
            },
            user=actor,
        )

        # [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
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
                "kat_emp": "WORKER"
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
                    "kat_emp": "WORKER",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
                    "branch_id": branch_id
                }
            )

        return {"ok": True, "kode": kode}

    # [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
    @staticmethod
    def update(c, kode, b, actor: str = "system"):
        from core.settings import get_current_branch_id
        existing = c.execute("SELECT * FROM workers WHERE kode=?", (kode,)).fetchone()
        old_data = dict(existing) if existing else None
        target_branch_id = int(existing["branch_id"]) if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c)
        now = get_current_time_str()
        # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
        c.execute(
            """
            UPDATE workers SET
                nama=?, keahlian=?, no_ktp=?, npwp=?, npwp_ada=?, no_telp=?,
                alamat=?, kota=?, provinsi=?, kode_pos=?, tgl_lahir=?, tgl_masuk=?,
                tgl_keluar=?, alasan_keluar=?, status=?, jenis_pegawai=?, status_ptkp=?,
                ikut_bpjs_kes=?, no_bpjs_kes=?, ikut_bpjs_tk=?, no_bpjs_tk=?,
                bank_nama=?, bank_rekening=?, bank_atas_nama=?, upah_harian=?,
                uang_makan_harian=?, upah_lembur_jam=?, nama_kontak_darurat=?, telp_kontak_darurat=?,
                foto_ktp=?, coa_beban_gaji_kode=?, coa_hutang_gaji_kode=?, coa_kasbon_kode=?, anchor_1=?, anchor_2=?, updated_at=?, updated_by=?, kelas_risiko_jkk=?
            WHERE kode=?
            """,
            (b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
             b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
             b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
             b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
             b.bank_nama, b.bank_rekening, b.bank_atas_nama, 
             to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam), 
             b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp, 
             b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, now, actor, b.kelas_risiko_jkk, kode)
        )
        
        new_data = {
            "nama": b.nama, "keahlian": b.keahlian, "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, 
            "no_telp": b.no_telp, "alamat": b.alamat, "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, 
            "tgl_lahir": b.tgl_lahir, "tgl_masuk": b.tgl_masuk, "tgl_keluar": b.tgl_keluar, "alasan_keluar": b.alasan_keluar, 
            "status": b.status, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
            "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes, "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
            "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama, 
            "upah_harian": to_sen(b.upah_harian), "uang_makan_harian": to_sen(b.uang_makan_harian), "upah_lembur_jam": to_sen(b.upah_lembur_jam), 
            "nama_kontak_darurat": b.nama_kontak_darurat, "telp_kontak_darurat": b.telp_kontak_darurat, "foto_ktp": b.foto_ktp,
            "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode, "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
            "kelas_risiko_jkk": b.kelas_risiko_jkk
        }
        write_audit(c, 'workers', kode, 'UPDATE', old_data, new_data, user=actor)
        
        mulai_date = getattr(b, "tgl_masuk", None) or now[:10]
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
                "person_kode": kode,
                "kat_emp": "WORKER"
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
                    "kat_emp": "WORKER",
                    "skema": getattr(b, "skema_pemotongan", "GROSS"),
                    "npwp": b.npwp or "",
                    "ptkp": (b.status_ptkp or "").strip() or "-",
                    "mulai": mulai_date,
                    "branch_id": target_branch_id
                }
            )

        return {"ok": True}

    @staticmethod
    def update_foto(c, kode, foto_path):
        from core.database.data_paths import UPLOAD_DIR
        from core.utils import remove_upload_file_if_exists
        old_row = c.execute("SELECT foto_ktp FROM workers WHERE kode=?", (kode,)).fetchone()
        old_foto = old_row["foto_ktp"] if old_row else ""
        c.execute("UPDATE workers SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        if old_foto and old_foto != foto_path:
            remove_upload_file_if_exists(UPLOAD_DIR, old_foto)
        return {"ok": True}

    # [OVERRIDE FROZEN SECTION — T-17 K-21: Guard 404/double-deactivate & audit actor]
    @staticmethod
    def deactivate(c, kode, actor: str = "system"):
        row = c.execute("SELECT kode, status, is_active FROM workers WHERE kode=?", (kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Pekerja {kode} tidak ditemukan")
        if int(row["is_active"] or 0) == 0 and str(row["status"] or "").strip().upper() == "NON-AKTIF":
            raise HTTPException(400, f"Pekerja {kode} sudah non-aktif")
        c.execute(
            "UPDATE workers SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
            (actor, kode),
        )
        write_audit(
            c, 'workers', kode, 'UPDATE',
            {"is_active": row["is_active"], "status": row["status"]},
            {"is_active": 0, "status": "Non-Aktif"},
            user=actor,
        )
        return {"ok": True}

    # [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali pekerja non-aktif & audit actor]
    @staticmethod
    def reactivate(c, kode, actor: str = "system"):
        row = c.execute("SELECT kode, status, is_active FROM workers WHERE kode=?", (kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Pekerja {kode} tidak ditemukan")
        if int(row["is_active"] or 0) == 1 and str(row["status"] or "").strip().upper() == "AKTIF":
            raise HTTPException(400, f"Pekerja {kode} sudah aktif")
        c.execute(
            "UPDATE workers SET is_active=1, status='Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
            (actor, kode),
        )
        write_audit(
            c, 'workers', kode, 'UPDATE',
            {"is_active": row["is_active"], "status": row["status"]},
            {"is_active": 1, "status": "Aktif"},
            user=actor,
        )
        return {"ok": True}

    @staticmethod
    def is_active_mandor(c, worker_kode):
        return c.execute("SELECT id FROM labor_groups WHERE mandor_worker_kode=? AND is_active=1", (worker_kode,)).fetchone() is not None
