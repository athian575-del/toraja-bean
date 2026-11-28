# routes/field_api.py — Modul & Gatekeeper Jalur Lapangan (Field Entry Portal)
# ─────────────────────────────────────────────────────────────────────────────
# TUJUAN:
#   Menyediakan jalur masuk API yang disederhanakan khusus untuk staf/mandor lapangan.
#
# PRINSIP GATEKEEPER & ARSITEKTUR ERP:
#   1. STATUS TERKUNCI MUTLAK DRAFT:
#      Seluruh data yang masuk lewat endpoint ini WAJIB berstatus 'Draft'.
#      Aksi 'Posted', pembuatan jurnal umum (GL), pengurangan kas, dan pemotongan
#      pajak/BPJS final DIBLOKIR TOTAL di jalur ini.
#   2. SIMPLIFIKASI INPUT (BYPASS KERUMITAN KANTOR):
#      Pengguna lapangan hanya perlu memilih Proyek, Grup, Tanggal, dan mencatat
#      hari kerja/lembur per pekerja. Parameter akuntansi (COA, rekening bank,
#      metode pembayaran) di-resolve aman oleh backend tanpa membingungkan orang lapangan.
#   3. DATA PROVENANCE:
#      Data draf tersimpan di tabel utama (upah_header & upah_lines) sehingga staf
#      kantor dapat langsung mereview dan mempostingnya dari antarmuka desktop.
# ─────────────────────────────────────────────────────────────────────────────

from fastapi import APIRouter, HTTPException, Depends, Header, Query
from typing import Optional, List
from decimal import Decimal
from pydantic import field_validator
from core.models import StrictBaseModel
from core.auth import get_current_user, require_module_view, is_field_mandor_user
from core.idempotency import ensure_idempotency
from core.db_adapter import db
from core.settings import assert_active_cost_center, get_setting, get_current_branch_id
from core.money import from_sen
from core.utils import iter_chunks, normalize_limit_offset
from payroll.routes.payroll_api_router import UpahBody, UpahLine
from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen
import payroll.services.upah_service as upah_svc

router = APIRouter(
    prefix="/api/field",
    tags=["field-portal"],
    dependencies=[Depends(require_module_view("payroll"))],
)


# ── MODEL PYDANTIC KHUSUS LAPANGAN ───────────────────────────────────────────

class FieldUpahLineInput(StrictBaseModel):
    member_id: int
    hari_kerja: float = 1.0
    lembur_jam: float = 0.0
    upah_harian_default: Optional[float] = 0.0
    upah_lembur_default: Optional[float] = 0.0
    uang_makan_harian: Optional[float] = 0.0
    uang_transport: Optional[float] = 0.0
    uang_lain: Optional[float] = 0.0
    uang_lain_ket: Optional[str] = ""
    pot_kasbon: Optional[float] = 0.0
    pot_lain: Optional[float] = 0.0
    pot_lain_ket: Optional[str] = ""

    @field_validator(
        "hari_kerja", "lembur_jam", "upah_harian_default", "upah_lembur_default",
        "uang_makan_harian", "uang_transport", "uang_lain", "pot_kasbon", "pot_lain",
        mode="after"
    )
    @classmethod
    def prevent_negative_values(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai komponen upah atau potongan tidak boleh bernilai negatif.")
        return v


class FieldUpahDraftRequest(StrictBaseModel):
    tanggal: str
    group_id: int
    cost_center: str
    tgl_mulai: Optional[str] = None
    tgl_akhir: Optional[str] = None
    keterangan: Optional[str] = ""
    lines: List[FieldUpahLineInput]

    @field_validator("tanggal", mode="after")
    @classmethod
    def validate_tanggal_not_empty(cls, v):
        if not v or str(v).strip() == "":
            raise ValueError("Tanggal absensi/upah wajib diisi.")
        return v.strip()


# ── ENDPOINTS MASTER DATA RINGKAS ────────────────────────────────────────────

@router.get("/projects")
def get_field_active_projects(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    """Mengambil daftar proyek aktif untuk pilihan lokasi kerja orang lapangan."""
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        rows = c.execute(
            """
            SELECT kode, nama, lokasi, status
            FROM cost_centers
            WHERE is_active = 1 AND status != 'Non-Aktif'
            ORDER BY kode ASC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()
        return [{"kode": r["kode"], "nama": r["nama"], "lokasi": r["lokasi"] or ""} for r in rows]


@router.get("/groups")
def get_field_labor_groups(
    user: dict = Depends(get_current_user),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """Mengambil daftar kelompok pekerja aktif beserta nama anggotanya.
    Jika user memiliki role 'Mandor Lapangan' atau ditautkan ke mandor (anchor_1),
    hanya kelompok yang dipimpinnya (mandor_worker_kode) yang ditampilkan.
    """
    from core.permissions import is_reserved_role
    limit, offset = normalize_limit_offset(limit, offset, default_limit=200, max_limit=1000)
    with db() as c:
        role = (user.get("role") or "").strip()
        worker_kode = user.get("worker_kode") or user.get("anchor_1")
        if not worker_kode and user.get("username"):
            u_row = c.execute("SELECT anchor_1 FROM users WHERE username = ?", (user.get("username"),)).fetchone()
            if u_row:
                worker_kode = u_row["anchor_1"]

        if is_reserved_role(role):
            groups = c.execute(
                """
                SELECT lg.id, lg.kode, lg.nama, lg.keterangan, lg.mandor_worker_kode
                FROM labor_groups lg
                WHERE lg.is_active = 1
                ORDER BY lg.nama ASC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        elif worker_kode:
            groups = c.execute(
                """
                SELECT lg.id, lg.kode, lg.nama, lg.keterangan, lg.mandor_worker_kode
                FROM labor_groups lg
                WHERE lg.is_active = 1 AND lg.mandor_worker_kode = ?
                ORDER BY lg.nama ASC
                LIMIT ? OFFSET ?
                """,
                (worker_kode, limit, offset),
            ).fetchall()
        elif role == "Mandor Lapangan":
            # Mandor belum ditautkan ke kode pekerja mandor -> isolasi total
            return []
        else:
            groups = c.execute(
                """
                SELECT lg.id, lg.kode, lg.nama, lg.keterangan, lg.mandor_worker_kode
                FROM labor_groups lg
                WHERE lg.is_active = 1
                ORDER BY lg.nama ASC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

        branch_id = get_current_branch_id(c)
        coa_kasbon_tk = (get_setting(c, "akun_kasbon_tk") or "").strip()

        group_ids = [g["id"] for g in groups]
        members_by_group = {gid: [] for gid in group_ids}
        worker_kodes_set = set()

        for chunk_gids in iter_chunks(group_ids, 500):
            ph = ",".join("?" for _ in chunk_gids)
            mem_rows = c.execute(
                f"""
                SELECT lm.group_id, lm.id, lm.nama, lm.jabatan, lm.worker_kode,
                       COALESCE(w.upah_harian, 0) AS upah_harian_sen,
                       COALESCE(w.upah_lembur_jam, 0) AS upah_lembur_jam_sen,
                       COALESCE(w.uang_makan_harian, 0) AS uang_makan_harian_sen
                FROM labor_members lm
                LEFT JOIN workers w ON (
                    (lm.worker_kode IS NOT NULL AND TRIM(lm.worker_kode) != '' AND TRIM(w.kode) = TRIM(lm.worker_kode))
                    OR (LOWER(TRIM(w.nama)) = LOWER(TRIM(lm.nama)))
                )
                WHERE lm.group_id IN ({ph}) AND lm.is_active = 1
                ORDER BY (CASE WHEN lm.jabatan = 'Mandor' THEN 1 ELSE 0 END) DESC, lm.nama ASC
                """,
                tuple(chunk_gids),
            ).fetchall()
            for m in mem_rows:
                members_by_group[m["group_id"]].append(m)
                if m["worker_kode"]:
                    worker_kodes_set.add(m["worker_kode"])

        kasbon_by_worker = {}
        if worker_kodes_set and coa_kasbon_tk:
            for chunk_wks in iter_chunks(sorted(worker_kodes_set), 500):
                ph_wk = ",".join("?" for _ in chunk_wks)
                kb_rows = c.execute(
                    f"""
                    SELECT jl.worker_kode,
                           COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
                    FROM journal_lines jl
                    JOIN journal_header jh ON jh.kode = jl.header_kode
                    WHERE jl.coa_kode = ?
                      AND jl.worker_kode IN ({ph_wk})
                      AND jl.branch_id = ?
                      AND jh.branch_id = ?
                      AND jh.is_void = 0
                      AND COALESCE(jh.void_at,'') = ''
                      AND COALESCE(jh.reversal_of_kode,'') = ''
                    GROUP BY jl.worker_kode
                    """,
                    tuple([coa_kasbon_tk] + chunk_wks + [branch_id, branch_id]),
                ).fetchall()
                for kr in kb_rows:
                    kasbon_by_worker[kr["worker_kode"]] = int(kr["saldo_sen"] or 0)

        result = []
        for g in groups:
            m_list = []
            for m in members_by_group.get(g["id"], []):
                w_kd = m["worker_kode"] or ""
                kasbon_sen = max(0, kasbon_by_worker.get(w_kd, 0)) if (w_kd and coa_kasbon_tk) else 0
                m_list.append({
                    "id": m["id"],
                    "nama": m["nama"],
                    "jabatan": m["jabatan"],
                    "worker_kode": w_kd,
                    "upah_harian": float(from_sen(m["upah_harian_sen"])),
                    "upah_lembur_jam": float(from_sen(m["upah_lembur_jam_sen"])),
                    "uang_makan_harian": float(from_sen(m["uang_makan_harian_sen"])),
                    "kasbon_outstanding": float(from_sen(kasbon_sen)),
                })

            result.append({
                "id": g["id"],
                "kode": g["kode"],
                "nama": g["nama"],
                "keterangan": g["keterangan"] or "",
                "mandor_worker_kode": g["mandor_worker_kode"] or "",
                "members": m_list
            })
        return result


@router.get("/check-existing")
def check_field_existing_draft(tanggal: str, group_id: int, user: dict = Depends(get_current_user)):
    """
    Memeriksa status dokumen di database server untuk kelompok dan tanggal tertentu.
    Mencegah data ganda atau klaim dobel. Jika berstatus Draft, sertakan rincian baris
    agar mandor dapat memuat kembali data dari server.
    """
    with db() as c:
        if is_field_mandor_user(user):
            worker_kode = (user.get("worker_kode") or user.get("anchor_1") or "").strip()
            if not worker_kode and user.get("username"):
                u_row = c.execute("SELECT anchor_1 FROM users WHERE username = ?", (user.get("username"),)).fetchone()
                if u_row:
                    worker_kode = (u_row["anchor_1"] or "").strip()
            grp = c.execute(
                "SELECT mandor_worker_kode FROM labor_groups WHERE id = ?",
                (group_id,),
            ).fetchone()
            if not worker_kode or not grp or (grp["mandor_worker_kode"] or "").strip() != worker_kode:
                raise HTTPException(
                    status_code=403,
                    detail="Akses ditolak: Anda hanya berwenang memeriksa draf kelompok pekerja yang Anda pimpin.",
                )

        row = c.execute(
            """
            SELECT kode, tanggal, cost_center, keterangan, status, created_at, created_by,
                   (SELECT COUNT(*) FROM upah_lines ul WHERE ul.header_kode = uh.kode) AS total_pekerja
            FROM upah_header uh
            WHERE uh.group_id = ? AND uh.tanggal = ? AND uh.status != 'Void'
            ORDER BY (CASE WHEN uh.status = 'Posted' THEN 1 ELSE 2 END) ASC, uh.created_at DESC
            LIMIT 1
            """,
            (group_id, tanggal)
        ).fetchone()

        if not row:
            return {"has_existing": False, "status": None, "kode": None}

        lines_data = []
        if row["status"] == "Draft":
            lines = c.execute(
                """
                SELECT member_id, hari_kerja, upah_harian_default, lembur_jam,
                       upah_lembur_default, uang_makan_harian, uang_transport,
                       uang_lain, uang_lain_ket, pot_kasbon, pot_lain, pot_lain_ket
                FROM upah_lines
                WHERE header_kode = ?
                """,
                (row["kode"],)
            ).fetchall()
            lines_data = [
                {
                    "member_id": l["member_id"],
                    "hari_kerja": float(l["hari_kerja"] or 0),
                    "upah_harian_default": float(from_sen(l["upah_harian_default"])),
                    "lembur_jam": float(l["lembur_jam"] or 0),
                    "upah_lembur_default": float(from_sen(l["upah_lembur_default"])),
                    "uang_makan_harian": float(from_sen(l["uang_makan_harian"])),
                    "uang_transport": float(from_sen(l["uang_transport"])),
                    "uang_lain": float(from_sen(l["uang_lain"])),
                    "uang_lain_ket": l["uang_lain_ket"] or "",
                    "pot_kasbon": float(from_sen(l["pot_kasbon"])),
                    "pot_lain": float(from_sen(l["pot_lain"])),
                    "pot_lain_ket": l["pot_lain_ket"] or "",
                }
                for l in lines
            ]

        clean_ket = (row["keterangan"] or "").replace("[LAPANGAN]", "").strip()

        return {
            "has_existing": True,
            "status": row["status"],
            "kode": row["kode"],
            "cost_center": row["cost_center"],
            "keterangan": clean_ket,
            "total_pekerja": row["total_pekerja"],
            "created_at": row["created_at"],
            "created_by": row["created_by"],
            "lines": lines_data
        }


# ── GATEKEEPER PENYIMPANAN DRAFT LAPANGAN ─────────────────────────────────────

@router.post("/upah-draft")
def submit_field_upah_draft(
    payload: FieldUpahDraftRequest,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user)
):
    """
    Menyimpan draf absensi/upah harian dari perangkat lapangan.
    GATEKEEPER MUTLAK:
    - Status dipaksa menjadi 'Draft'.
    - Jurnal Akuntansi (GL) TIDAK AKAN DIBENTUK.
    - Kas atau Bank TIDAK AKAN BERKURANG.
    - Mandor hanya diizinkan mengisi grup yang dipimpinnya.
    - Deteksi ganda: Mencegah duplikasi klaim hari yang sama.
    """
    if not payload.lines:
        raise HTTPException(status_code=400, detail="Daftar kehadiran pekerja tidak boleh kosong.")

    actor = user.get("username", "field-operator") if isinstance(user, dict) else "field-operator"

    with db() as c:
        # 1. Validasi Proyek Aktif
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_active_cost_center]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # cc = c.execute(
        #     "SELECT status, is_active FROM cost_centers WHERE kode = ?",
        #     (payload.cost_center,)
        # ).fetchone()
        # if not cc or cc["is_active"] == 0 or cc["status"] == "Non-Aktif":
        #     raise HTTPException(
        #         status_code=400,
        #         detail=f"Proyek '{payload.cost_center}' tidak ditemukan atau sudah selesai/non-aktif."
        #     )
        # ==============================================================================
        assert_active_cost_center(c, payload.cost_center, context="Kehadiran pekerja ditolak.", require_exists=True, missing_status_code=400)

        # 2. Validasi Kelompok Pekerja & Otorisasi Mandor
        grp = c.execute(
            "SELECT is_active, mandor_worker_kode FROM labor_groups WHERE id = ?",
            (payload.group_id,)
        ).fetchone()
        if not grp or grp["is_active"] == 0:
            raise HTTPException(status_code=400, detail="Kelompok pekerja tidak ditemukan atau non-aktif.")

        from core.permissions import is_reserved_role
        role = (user.get("role") or "").strip()
        if not is_reserved_role(role):
            worker_kode = user.get("worker_kode") or user.get("anchor_1")
            if not worker_kode and user.get("username"):
                u_row = c.execute("SELECT anchor_1 FROM users WHERE username = ?", (user.get("username"),)).fetchone()
                if u_row:
                    worker_kode = u_row["anchor_1"]
            if role == "Mandor Lapangan" or worker_kode:
                if not worker_kode or grp["mandor_worker_kode"] != worker_kode:
                    raise HTTPException(
                        status_code=403,
                        detail="Akses ditolak: Anda hanya berwenang mengisi kehadiran kelompok pekerja yang Anda pimpin."
                    )

        def _do_submit():
            # 3. Filter Baris Secara Akuntansi: Hanya simpan pekerja dengan aktivitas moneter nyata
            valid_items = [
                item for item in payload.lines
                if (float(item.hari_kerja) > 0 or float(item.lembur_jam) > 0
                    or float(item.uang_transport or 0) > 0 or float(item.uang_lain or 0) > 0
                    or float(item.pot_kasbon or 0) > 0 or float(item.pot_lain or 0) > 0)
            ]
            if not valid_items:
                raise HTTPException(
                    status_code=400,
                    detail="Minimal harus ada 1 pekerja yang memiliki hari kerja, lembur, atau penerimaan/potongan finansial."
                )

            # 4. Deteksi Duplikasi Dokumen Berdasarkan Sumber Database Server
            existing_posted = c.execute(
                "SELECT kode, status FROM upah_header WHERE group_id = ? AND tanggal = ? AND status = 'Posted' LIMIT 1",
                (payload.group_id, payload.tanggal)
            ).fetchone()

            if existing_posted:
                raise HTTPException(
                    status_code=400,
                    detail=f"Klaim Ditolak: Presensi untuk kelompok ini pada tanggal {payload.tanggal} sudah DIPOSTING ({existing_posted['kode']}). Dokumen baru tidak dapat diajukan."
                )

            existing_draft = c.execute(
                "SELECT kode, status FROM upah_header WHERE group_id = ? AND tanggal = ? AND status = 'Draft' ORDER BY created_at DESC LIMIT 1",
                (payload.group_id, payload.tanggal)
            ).fetchone()

            formatted_lines = [
                UpahLine(
                    member_id=item.member_id,
                    hari_kerja=float(item.hari_kerja),
                    upah_harian_default=Decimal(str(item.upah_harian_default or 0)),
                    lembur_jam=float(item.lembur_jam),
                    upah_lembur_default=Decimal(str(item.upah_lembur_default or 0)),
                    uang_makan_harian=Decimal(str(item.uang_makan_harian or 0)),
                    uang_transport=Decimal(str(item.uang_transport or 0)),
                    uang_lain=Decimal(str(item.uang_lain or 0)),
                    uang_lain_ket=item.uang_lain_ket or "",
                    pot_kasbon=Decimal(str(item.pot_kasbon or 0)),
                    pot_lain=Decimal(str(item.pot_lain or 0)),
                    pot_lain_ket=item.pot_lain_ket or ""
                )
                for item in valid_items
            ]

            ket_clean = payload.keterangan.strip() if payload.keterangan else ""
            label_ket = f"[LAPANGAN] {ket_clean}".strip() if ket_clean else "[LAPANGAN] Input Mandor"

            upah_body = UpahBody(
                tanggal=payload.tanggal,
                group_id=payload.group_id,
                cost_center=payload.cost_center,
                tgl_mulai=payload.tgl_mulai or payload.tanggal,
                tgl_akhir=payload.tgl_akhir or payload.tanggal,
                keterangan=label_ket,
                tipe_upah="HARIAN",
                status="Draft",  # HARD-LOCKED GATEKEEPER
                payment_status="Unpaid",
                lines=formatted_lines
            )

            # Jika draf sudah ada di server, perbarui draf tersebut in-place (cegah dokumen ganda)
            if existing_draft:
                upah_svc.UpahService.put_upah(c, existing_draft["kode"], upah_body, actor=actor)
                return {
                    "ok": True,
                    "kode": existing_draft["kode"],
                    "no_dokumen": existing_draft["kode"],
                    "status": "Draft",
                    "is_update": True,
                    "message": f"Draf absensi ({existing_draft['kode']}) berhasil diperbarui dengan data terkini."
                }

            # 5. Panggil service resmi untuk pembuatan dokumen Draft baru jika belum ada
            res = upah_svc.UpahService.post_upah(c, upah_body, actor=actor)
            return {
                "ok": True,
                "kode": res["id"],
                "no_dokumen": res["no_dokumen"],
                "status": "Draft",
                "is_update": False,
                "message": "Draf absensi/upah lapangan berhasil disimpan. Menunggu verifikasi kantor."
            }

        return ensure_idempotency(c, idempotency_key, _do_submit)


@router.get("/my-drafts")
def get_recent_field_drafts(limit: int = 20, user: dict = Depends(get_current_user)):
    """
    Mengambil riwayat draf yang masuk dari lapangan agar mandor dapat memeriksa
    laporan yang sudah berhasil dikirim.
    """
    from core.permissions import is_reserved_role
    role = (user.get("role") or "").strip()
    with db() as c:
        worker_kode = user.get("worker_kode") or user.get("anchor_1")
        if not worker_kode and user.get("username"):
            u_row = c.execute("SELECT anchor_1 FROM users WHERE username = ?", (user.get("username"),)).fetchone()
            if u_row:
                worker_kode = u_row["anchor_1"]

        if not is_reserved_role(role) and (role == "Mandor Lapangan" or worker_kode):
            if not worker_kode:
                return []
            rows = c.execute(
                """
                SELECT uh.kode, uh.tanggal, uh.cost_center, uh.group_id, uh.keterangan, uh.status,
                       uh.created_at, uh.created_by, lg.nama AS group_nama,
                       (SELECT COUNT(*) FROM upah_lines ul WHERE ul.header_kode = uh.kode) AS total_pekerja
                FROM upah_header uh
                JOIN labor_groups lg ON lg.id = uh.group_id
                WHERE uh.status = 'Draft' AND lg.mandor_worker_kode = ?
                ORDER BY uh.created_at DESC, uh.tanggal DESC
                LIMIT ?
                """,
                (worker_kode, limit)
            ).fetchall()
        else:
            rows = c.execute(
                """
                SELECT uh.kode, uh.tanggal, uh.cost_center, uh.group_id, uh.keterangan, uh.status,
                       uh.created_at, uh.created_by, lg.nama AS group_nama,
                       (SELECT COUNT(*) FROM upah_lines ul WHERE ul.header_kode = uh.kode) AS total_pekerja
                FROM upah_header uh
                JOIN labor_groups lg ON lg.id = uh.group_id
                WHERE uh.status = 'Draft'
                ORDER BY uh.created_at DESC, uh.tanggal DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [
            {
                "kode": r["kode"],
                "tanggal": r["tanggal"],
                "cost_center": r["cost_center"],
                "group_id": r["group_id"],
                "group_nama": r["group_nama"],
                "keterangan": r["keterangan"] or "",
                "status": r["status"],
                "total_pekerja": r["total_pekerja"],
                "created_at": r["created_at"],
                "created_by": r["created_by"]
            }
            for r in rows
        ]
