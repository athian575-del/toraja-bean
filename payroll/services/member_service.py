from payroll.repositories.member_repo import MemberRepository
from payroll.core.validation import validate_nik
from core.audit_service import write_audit
import json
from types import SimpleNamespace

# [LABOR-GROUPS AUDIT R2 — 2026-09-09] Sunken Flaw #4 (Audit Trail Ghosting):
# mutasi anggota grup kini menulis jejak audit — sebelumnya tidak ada.

def _member_by_id(c, member_id):
    r = c.execute("SELECT * FROM labor_members WHERE id=?", (member_id,)).fetchone()
    return dict(r) if r else None

class MemberService:
    @staticmethod
    def get_members(c, group_kode=None):
        return MemberRepository.get_all(c, group_kode)

    @staticmethod
    def post_member(c, b, actor: str = "system"):
        worker_data = None
        if b.worker_kode:
            from payroll.repositories.worker_repo import WorkerRepository
            worker_data = WorkerRepository.get_by_kode(c, b.worker_kode)
        else:
            validate_nik(b.no_ktp, "NIK Anggota")
        MemberRepository.create(c, b, worker_data)
        if b.worker_kode:
            new_row = c.execute(
                "SELECT * FROM labor_members WHERE group_id=? AND worker_kode=? "
                "AND is_active=1 ORDER BY id DESC LIMIT 1",
                (b.group_id, b.worker_kode),
            ).fetchone()
        else:
            new_row = c.execute(
                "SELECT * FROM labor_members WHERE group_id=? AND worker_kode IS NULL "
                "AND is_active=1 ORDER BY id DESC LIMIT 1",
                (b.group_id,),
            ).fetchone()
        if new_row:
            write_audit(c, "labor_members", new_row["id"], "INSERT", None,
                        json.dumps(dict(new_row), default=str), user=actor)
        return {"ok": True}

    @staticmethod
    def add_worker_to_group(c, group_kode, body, actor: str = "system"):
        from payroll.repositories.worker_repo import WorkerRepository
        from payroll.repositories.member_repo import MemberRepository
        from fastapi import HTTPException
        from types import SimpleNamespace
        
        # 1. Dapatkan group_id dan mandor_worker_kode
        row = c.execute("SELECT id, mandor_worker_kode FROM labor_groups WHERE kode=?", (group_kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Group {group_kode} not found")
        group_id = row['id']
        mandor_worker_kode = row['mandor_worker_kode']
        
        # 2. Dapatkan data pekerja
        w = WorkerRepository.get_by_kode(c, body.worker_kode)
        if c.execute("SELECT id FROM labor_members WHERE group_id=? AND worker_kode=? AND is_active=1", (group_id, body.worker_kode)).fetchone():
            raise HTTPException(400, f"Pekerja '{w['nama']}' sudah ada di grup ini")
        
        # 3. Poka-Yoke: Jabatan tidak lagi dilempar bebas dari frontend.
        # Jika dia adalah mandor di tabel grup ini, jabatannya = Mandor.
        # Jika bukan, jabatannya mengikuti profil skill bawaannya (keahlian).
        jabatan_asli = 'Mandor' if body.worker_kode == mandor_worker_kode else (w['keahlian'] if w['keahlian'] else 'Tukang')
        
        # 4. Insert
        member_payload = SimpleNamespace(group_id=group_id, worker_kode=body.worker_kode, jabatan=jabatan_asli)
        MemberRepository.create(c, member_payload, worker_data=w)
        new_row = c.execute(
            "SELECT * FROM labor_members WHERE group_id=? AND worker_kode=? AND is_active=1",
            (group_id, body.worker_kode),
        ).fetchone()
        if new_row:
            write_audit(c, "labor_members", new_row["id"], "INSERT", None,
                        json.dumps(dict(new_row), default=str), user=actor)
        
        return {"ok": True}

    @staticmethod
    def put_member(c, member_id, b, actor: str = "system"):
        validate_nik(b.no_ktp, "NIK Anggota")
        before = _member_by_id(c, member_id)
        MemberRepository.update(c, member_id, b)
        if before:
            write_audit(c, "labor_members", member_id, "UPDATE",
                        json.dumps(before, default=str),
                        json.dumps(_member_by_id(c, member_id), default=str), user=actor)
        return {"ok": True}

    @staticmethod
    def update_member_foto(c, member_id, foto_path):
        MemberRepository.update_foto(c, member_id, foto_path)
        return {"ok": True}

    @staticmethod
    def deactivate_member(c, group_kode, worker_kode, actor: str = "system"):
        from payroll.repositories.group_repo import GroupRepository
        from fastapi import HTTPException
        group_id = GroupRepository.get_id_by_kode(c, group_kode)
        if not group_id: raise HTTPException(404, "Group not found")
        before_rows = [dict(r) for r in c.execute(
            "SELECT * FROM labor_members WHERE group_id=? AND worker_kode=? AND is_active=1",
            (group_id, worker_kode),
        ).fetchall()]
        MemberRepository.deactivate(c, group_id, worker_kode)
        for r in before_rows:
            after = {**r, "is_active": 0}
            write_audit(c, "labor_members", r["id"], "UPDATE",
                        json.dumps(r, default=str), json.dumps(after, default=str), user=actor)
        return {"ok": True}
