from payroll.repositories.group_repo import GroupRepository
from payroll.repositories.member_repo import MemberRepository
from core.audit_service import write_audit
import json
from types import SimpleNamespace

# [LABOR-GROUPS AUDIT R2 — 2026-09-09] Sunken Flaw #4 (Audit Trail Ghosting):
# seluruh mutasi master data labor_groups kini menulis jejak audit —
# sebelumnya tidak ada satu pun write_audit di modul ini.

def _group_snapshot(c, kode):
    r = c.execute("SELECT * FROM labor_groups WHERE kode=?", (kode,)).fetchone()
    return dict(r) if r else None

class GroupService:
    @staticmethod
    def get_groups(c):
        return GroupRepository.get_all(c)

    @staticmethod
    def post_group(c, b, actor: str = "system"):
        gid, kode = GroupRepository.create(c, b)
        if b.mandor_worker_kode:
            from payroll.repositories.worker_repo import WorkerRepository
            w = WorkerRepository.get_by_kode(c, b.mandor_worker_kode)
            member_payload = SimpleNamespace(group_id=gid, worker_kode=b.mandor_worker_kode, jabatan='Mandor')
            MemberRepository.create(c, member_payload, worker_data=w)
        for wkode in (b.anggota_worker_kodes or []):
            if wkode == b.mandor_worker_kode: continue
            from payroll.repositories.worker_repo import WorkerRepository
            w = WorkerRepository.get_by_kode(c, wkode)
            member_payload = SimpleNamespace(group_id=gid, worker_kode=wkode, jabatan='Tukang')
            MemberRepository.create(c, member_payload, worker_data=w)
        write_audit(
            c, "labor_groups", gid, "INSERT", None,
            json.dumps(_group_snapshot(c, kode), default=str),
            user=actor,
        )
        return {"ok": True, "kode": kode, "id": gid}

    @staticmethod
    def put_group(c, kode, b, actor: str = "system"):
        before = _group_snapshot(c, kode)
        if not before:
            from fastapi import HTTPException
            raise HTTPException(404, f"Group {kode} not found")
        GroupRepository.update(c, kode, b)
        gid = before["id"]
        if b.mandor_worker_kode:
            MemberRepository.set_mandor(c, gid, b.mandor_worker_kode)
        else:
            # [LABOR-GROUPS AUDIT R2] "Kosongkan mandor" kini benar-benar
            # menghapus mandor (NULL — bukan string kosong yang melanggar FK)
            # dan menurunkan jabatan mandor lama menjadi Tukang, konsisten
            # dengan perilaku set_mandor.
            prev_mandor = before.get("mandor_worker_kode")
            if prev_mandor:
                c.execute(
                    "UPDATE labor_members SET jabatan='Tukang' "
                    "WHERE group_id=? AND worker_kode=? AND is_active=1",
                    (gid, prev_mandor),
                )
        write_audit(
            c, "labor_groups", gid, "UPDATE",
            json.dumps(before, default=str),
            json.dumps(_group_snapshot(c, kode), default=str),
            user=actor,
        )
        return {"ok": True}

    @staticmethod
    def deactivate_group(c, kode, actor: str = "system"):
        from fastapi import HTTPException
        before = _group_snapshot(c, kode)
        if not before:
            raise HTTPException(404, f"Group {kode} not found")
        record_id = before["id"]

        # [GUARDRAIL: ANTI-ORPHAN DRAFT] Mencegah pembubaran grup jika masih ada draft upah yang belum diselesaikan
        draft_row = c.execute(
            "SELECT COUNT(*) AS cnt, GROUP_CONCAT(kode, ', ') AS kodes "
            "FROM upah_header WHERE group_id=? AND status='Draft'",
            (record_id,)
        ).fetchone()
        if draft_row and draft_row["cnt"] > 0:
            raise HTTPException(
                400,
                f"Grup '{before['nama']}' tidak dapat dinonaktifkan karena masih memiliki {draft_row['cnt']} dokumen upah berstatus Draft "
                f"({draft_row['kodes']}). Harap Posting atau Batalkan (Void) dokumen draft tersebut terlebih dahulu."
            )

        GroupRepository.deactivate(c, kode)
        write_audit(
            c, "labor_groups", record_id, "UPDATE",
            json.dumps(before, default=str),
            json.dumps({"is_active": 0}, default=str),
            user=actor,
        )
        return {"ok": True}
