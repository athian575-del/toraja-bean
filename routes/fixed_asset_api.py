# [FULL FROZEN FILE] routes/fixed_asset_api.py — Fixed Asset: kategori, aset, jadwal penyusutan
from datetime import date
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Header, Depends
from core.time_helper import get_current_date_str
from core.idempotency import ensure_idempotency
from core.auth import get_current_user
from core.db_adapter import db, rows, row
from core.settings import assert_leaf_coa, get_current_branch_id, get_head_branch_id
from core.journal_service import JournalPayload, JournalLine, write_journal
from core.models import AssetCategoryBody, FixedAssetBody
from core.enums import SystemModule
from core.money import from_sen, to_sen
from decimal import Decimal, ROUND_HALF_UP
from core.utils import check_period_lock, iter_chunks, normalize_limit_offset
from core.numbering import generate_kode
from core.audit_service import write_audit

_log = logging.getLogger(__name__)


router = APIRouter()

# ── Helpers ───────────────────────────────────────────────────────────────────

def _resolve_cat_id(c, cat_id_val, cat_kode_val) -> int:
    head_branch_id = get_head_branch_id(c)
    if cat_id_val is not None:
        cat = row(c.execute("SELECT * FROM asset_categories WHERE id=? AND is_active=1 AND branch_id=?", (cat_id_val, head_branch_id)).fetchone())
        if cat:
            return cat['id']
    if cat_kode_val is not None:
        if str(cat_kode_val).isdigit():
            cat = row(c.execute("SELECT * FROM asset_categories WHERE id=? AND is_active=1 AND branch_id=?", (int(cat_kode_val), head_branch_id)).fetchone())
            if cat:
                return cat['id']
        cat = row(c.execute("SELECT * FROM asset_categories WHERE nama=? AND is_active=1 AND branch_id=?", (str(cat_kode_val), head_branch_id)).fetchone())
        if cat:
            return cat['id']
    raise HTTPException(400, "Kategori aset tidak ditemukan.")

def _resolve_asset_id(c, identifier) -> int:
    if identifier is None:
        raise HTTPException(404, "Aset tidak ditemukan.")
    if str(identifier).isdigit():
        fa = c.execute("SELECT id FROM fixed_assets WHERE id=? AND branch_id=?", (int(identifier), get_current_branch_id(c))).fetchone()
        if fa:
            return fa['id']
    fa = c.execute("SELECT id FROM fixed_assets WHERE kode=? AND branch_id=?", (str(identifier), get_current_branch_id(c))).fetchone()
    if fa:
        return fa['id']
    raise HTTPException(404, f"Aset '{identifier}' tidak ditemukan.")

# ── Asset Categories ──────────────────────────────────────────────────────────

@router.get("/api/asset-categories")
def get_asset_categories():
    with db() as c:
        res = rows(c.execute("SELECT * FROM asset_categories WHERE is_active=1 AND branch_id=? ORDER BY nama", (get_head_branch_id(c),)).fetchall())
        for r in res:
            r['kode'] = str(r['id'])
            r['coa_aset'] = r['coa_kode'] or ''
            r['metode_depresiasi'] = 'GARIS_LURUS' if (r['metode'] or 'SL') in ('SL', 'GARIS_LURUS') else 'SALDO_MENURUN'
        return res

@router.post("/api/asset-categories")
def post_asset_category(b: AssetCategoryBody, user: dict = Depends(get_current_user)):
    with db() as c:
        head_branch_id = get_head_branch_id(c)
        if get_current_branch_id(c) != head_branch_id:
            raise HTTPException(403, "Kategori aset hanya dapat dikelola oleh Kantor Pusat.")
        try:
            # BUG-008 fix: Konversi '' ke None agar tidak menyimpan string kosong ke kolom FK coa(kode).
            # assert_leaf_coa sudah handle None/'' dengan return early — guard ini untuk lapisan DB.
            coa_kode      = (b.coa_kode or b.coa_aset or '').strip() or None
            coa_akumulasi = (b.coa_akumulasi or '').strip() or None
            coa_beban     = (b.coa_beban or '').strip() or None
            metode = 'SL' if (b.metode or b.metode_depresiasi or 'SL').strip() in ('SL', 'GARIS_LURUS') else 'DB'
            assert_leaf_coa(c, coa_kode or '',        'COA Aset')
            assert_leaf_coa(c, coa_akumulasi or '', 'COA Akumulasi Penyusutan')
            assert_leaf_coa(c, coa_beban or '',     'COA Beban Penyusutan')
            new_id = c.execute(
                "INSERT INTO asset_categories(nama,coa_kode,coa_akumulasi,coa_beban,metode,is_active,created_by,branch_id) VALUES(?,?,?,?,?,1,?,?) RETURNING id",
                (b.nama, coa_kode, coa_akumulasi, coa_beban, metode, user["username"], head_branch_id)
            ).scalar()
            write_audit(c, table='asset_categories', record_id=str(new_id), action='INSERT', new_value=b.dict(), user=user["username"])
            return {"ok": True, "id": new_id, "kode": str(new_id)}
        except c.integrity_error():
            raise HTTPException(400, "Kode/nama aset kategori sudah ada atau berkonflik.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, str(e))

@router.put("/api/asset-categories/{cat_id}")
def put_asset_category(cat_id: str, b: AssetCategoryBody, user: dict = Depends(get_current_user)):
    with db() as c:
        head_branch_id = get_head_branch_id(c)
        if get_current_branch_id(c) != head_branch_id:
            raise HTTPException(403, "Kategori aset hanya dapat dikelola oleh Kantor Pusat.")
        cid = int(cat_id) if str(cat_id).isdigit() else 0
        if not cid:
            raise HTTPException(404, "Kategori tidak ditemukan.")
        # BUG-008 fix: Konversi '' ke None untuk UPDATE path juga — konsisten dengan POST path.
        coa_kode      = (b.coa_kode or b.coa_aset or '').strip() or None
        coa_akumulasi = (b.coa_akumulasi or '').strip() or None
        coa_beban     = (b.coa_beban or '').strip() or None
        metode = 'SL' if (b.metode or b.metode_depresiasi or 'SL').strip() in ('SL', 'GARIS_LURUS') else 'DB'
        assert_leaf_coa(c, coa_kode or '',        'COA Aset')
        assert_leaf_coa(c, coa_akumulasi or '', 'COA Akumulasi Penyusutan')
        assert_leaf_coa(c, coa_beban or '',     'COA Beban Penyusutan')
        c.execute(
            "UPDATE asset_categories SET nama=?,coa_kode=?,coa_akumulasi=?,coa_beban=?,metode=?,updated_by=? WHERE id=? AND branch_id=?",
            (b.nama, coa_kode, coa_akumulasi, coa_beban, metode, user["username"], cid, head_branch_id)
        )
        write_audit(c, table='asset_categories', record_id=str(cid), action='UPDATE', new_value=b.dict(), user=user["username"])
    return {"ok": True}

@router.delete("/api/asset-categories/{cat_id}")
def del_asset_category(cat_id: str, user: dict = Depends(get_current_user)):
    with db() as c:
        head_branch_id = get_head_branch_id(c)
        if get_current_branch_id(c) != head_branch_id:
            raise HTTPException(403, "Kategori aset hanya dapat dikelola oleh Kantor Pusat.")
        cid = int(cat_id) if str(cat_id).isdigit() else 0
        c.execute("SELECT COUNT(*) FROM fixed_assets WHERE category_id=?", (cid,))
        r = c.fetchone_raw()
        used = r[0] if r and r[0] is not None else 0
        if used:
            raise HTTPException(400, f"Kategori dipakai oleh {used} aset — tidak bisa dihapus.")
        c.execute("UPDATE asset_categories SET is_active=0, updated_by=? WHERE id=? AND branch_id=?", (user["username"], cid, head_branch_id))
        write_audit(c, table='asset_categories', record_id=str(cid), action='UPDATE', user=user["username"])
    return {"ok": True}

@router.get("/api/asset-categories/{cat_id}/precheck")
def precheck_asset_category(cat_id: str):
    with db() as c:
        cid = int(cat_id) if str(cat_id).isdigit() else 0
        category = c.execute("SELECT id FROM asset_categories WHERE id=? AND branch_id=?", (cid, get_head_branch_id(c))).fetchone()
        if not category:
            raise HTTPException(404, "Kategori tidak ditemukan.")
        c.execute("SELECT COUNT(*) FROM fixed_assets WHERE category_id=?", (cid,))
        r = c.fetchone_raw()
        used = r[0] if r and r[0] is not None else 0
    can = used == 0
    return {"can_delete": can, "reason": '' if can else f"Kategori dipakai oleh {used} aset.", "impact": {"assets": used}}

# ── Fixed Assets ──────────────────────────────────────────────────────────────

@router.get("/api/fixed-assets")
def get_fixed_assets(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        assets = rows(c.execute(
            "SELECT fa.*, ac.nama as cat_nama, ac.metode, ac.coa_kode, ac.coa_akumulasi, ac.coa_beban "
            "FROM fixed_assets fa JOIN asset_categories ac ON ac.id=fa.category_id "
            "WHERE fa.branch_id=? ORDER BY fa.kode LIMIT ? OFFSET ?",
            (get_current_branch_id(c), limit, offset),
        ).fetchall())
        dep_by_asset = {}
        asset_ids = [a['id'] for a in assets if a.get('id') is not None]
        for chunk in iter_chunks(asset_ids, 500):
            ph = ",".join("?" for _ in chunk)
            for dr in c.execute(
                f"SELECT asset_id, COALESCE(SUM(beban_penyusutan),0) AS dep "
                f"FROM depreciation_schedule "
                f"WHERE asset_id IN ({ph}) AND status='POSTED' "
                f"GROUP BY asset_id",
                tuple(chunk),
            ).fetchall():
                dep_by_asset[dr['asset_id']] = int(dr['dep'] or 0)

        for a in assets:
            dep = dep_by_asset.get(a['id'], 0)
            akum_awal = a['akumulasi_awal'] or 0
            akum_tot = akum_awal + dep
            nb = a['nilai_perolehan'] - akum_tot

            a['nilai_perolehan']   = from_sen(a['nilai_perolehan'])
            a['nilai_residu']      = from_sen(a.get('nilai_residu', 0) or 0)
            a['akumulasi_awal']    = from_sen(akum_awal)
            a['akumulasi_total']   = from_sen(akum_tot)
            a['nilai_buku']        = from_sen(nb)
            a['tanggal_perolehan'] = a['tanggal_beli']
            a['category_kode']     = str(a['category_id'])
            a['category_nama']     = a['cat_nama']
            a['status']            = (a['status'] or 'AKTIF').upper()
            a['kode_id']           = str(a['id'])
        return assets

@router.post("/api/fixed-assets")
def post_fixed_asset(b: FixedAssetBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    with db() as c:
        def _do_action():
            cat_id = _resolve_cat_id(c, b.category_id, b.category_kode)
            tanggal_beli = (b.tanggal_beli or b.tanggal_perolehan or "").strip()
            if not tanggal_beli:
                raise HTTPException(400, "Tanggal beli/perolehan wajib diisi.")

            kode = (b.kode or "").strip()
            if not kode or kode == "[AUTO]":
                kode = generate_kode(c, 'fixed_assets', b.nama, tanggal_beli)
            else:
                if c.execute("SELECT 1 FROM fixed_assets WHERE kode=?", (kode,)).fetchone():
                    raise HTTPException(400, f"Kode aset '{kode}' sudah ada.")

            tanggal_awal = b.tanggal_awal or tanggal_beli
            branch_id = get_current_branch_id(c)
            umur = b.umur_ekonomis if b.umur_ekonomis and b.umur_ekonomis >= 1 else 1
            nomor_seri = (b.nomor_seri or "").strip()
            inv_location_kode = (b.inv_location_kode or "").strip() or None
            pic_employee_kode = (b.pic_employee_kode or "").strip() or None

            new_id = c.execute(
                "INSERT INTO fixed_assets(kode,nama,category_id,nomor_seri,inv_location_kode,"
                "pic_employee_kode,tanggal_beli,nilai_perolehan,nilai_residu,akumulasi_awal,umur_ekonomis,"
                "tanggal_awal,status,keterangan,created_by,branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'AKTIF',?,?,?) RETURNING id",
                (kode, b.nama, cat_id, nomor_seri, inv_location_kode, pic_employee_kode,
                 tanggal_beli, to_sen(b.nilai_perolehan), to_sen(b.nilai_residu) if b.nilai_residu else 0,
                 to_sen(b.akumulasi_awal) if b.akumulasi_awal else 0,
                 umur, tanggal_awal, b.keterangan or '', user["username"], branch_id)
            ).scalar()
            write_audit(c, table='fixed_assets', record_id=kode, action='INSERT', new_value=b.dict(), user=user["username"])
            return {"ok": True, "id": new_id, "kode": kode}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.put("/api/fixed-assets/{asset_id}")
def put_fixed_asset(asset_id: str, b: FixedAssetBody, user: dict = Depends(get_current_user)):
    with db() as c:
        aid = _resolve_asset_id(c, asset_id)
        c.lock_transaction_key(f"fixed-asset:{aid}")
        c.execute(
            "SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'", (aid,)
        )
        r = c.fetchone_raw()
        has_posted = r[0] if r and r[0] is not None else 0
        if has_posted:
            raise HTTPException(400, "Aset sudah punya jadwal penyusutan ter-posting — hanya keterangan yang bisa diubah.")

        cat_id = _resolve_cat_id(c, b.category_id, b.category_kode)
        tanggal_beli = (b.tanggal_beli or b.tanggal_perolehan or "").strip()
        if not tanggal_beli:
            raise HTTPException(400, "Tanggal beli/perolehan wajib diisi.")
        tanggal_awal = b.tanggal_awal or tanggal_beli
        umur = b.umur_ekonomis if b.umur_ekonomis and b.umur_ekonomis >= 1 else 1
        nomor_seri = (b.nomor_seri or "").strip()
        inv_location_kode = (b.inv_location_kode or "").strip() or None
        pic_employee_kode = (b.pic_employee_kode or "").strip() or None

        c.execute(
            "UPDATE fixed_assets SET nama=?,category_id=?,nomor_seri=?,inv_location_kode=?,"
            "pic_employee_kode=?,tanggal_beli=?,nilai_perolehan=?,nilai_residu=?,akumulasi_awal=?,"
            "umur_ekonomis=?,tanggal_awal=?,keterangan=?,updated_by=? WHERE id=?",
            (b.nama, cat_id, nomor_seri, inv_location_kode, pic_employee_kode,
             tanggal_beli, to_sen(b.nilai_perolehan), to_sen(b.nilai_residu) if b.nilai_residu else 0,
             to_sen(b.akumulasi_awal) if b.akumulasi_awal else 0,
             umur, tanggal_awal, b.keterangan or '', user["username"], aid)
        )
        fa = c.execute("SELECT kode FROM fixed_assets WHERE id=?", (aid,)).fetchone()
        write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', new_value=b.dict(), user=user["username"])
    return {"ok": True}

@router.delete("/api/fixed-assets/{asset_id}")
def del_fixed_asset(asset_id: str, user: dict = Depends(get_current_user)):
    with db() as c:
        aid = _resolve_asset_id(c, asset_id)
        c.lock_transaction_key(f"fixed-asset:{aid}")
        fa = row(c.execute("SELECT * FROM fixed_assets WHERE id=?", (aid,)).fetchone())
        if not fa:
            raise HTTPException(404, "Aset tidak ditemukan.")
        if (fa["status"] or "").upper() == "DISPOSED":
            raise HTTPException(400, "Aset sudah berstatus Disposed.")
        c.execute("UPDATE depreciation_schedule SET status='VOID', updated_by=? WHERE asset_id=? AND status='PENDING'", (user["username"], aid,))
        c.execute("UPDATE fixed_assets SET status='DISPOSED', updated_by=? WHERE id=? AND status != 'DISPOSED'", (user["username"], aid,))
        if c.rowcount != 1:
            raise HTTPException(409, "Aset sudah di-dispose secara konkuren.")

        # Hitung Nilai Buku untuk Jurnal Pelepasan
        c.execute(
            "SELECT COALESCE(SUM(beban_penyusutan),0) FROM depreciation_schedule "
            "WHERE asset_id=? AND status='POSTED'", (aid,)
        )
        r = c.fetchone_raw()
        posted_dep = r[0] if r and r[0] is not None else 0
        akumulasi_berjalan = (fa['akumulasi_awal'] or 0) + posted_dep
        nilai_perolehan = fa['nilai_perolehan'] or 0
        nilai_buku = nilai_perolehan - akumulasi_berjalan

        # Ambil COA dari kategori
        cat = row(c.execute("SELECT * FROM asset_categories WHERE id=?", (fa['category_id'],)).fetchone())
        if not cat:
            raise HTTPException(400, "Kategori aset tidak valid.")

        coa_aset = cat.get('coa_kode') or cat.get('coa_aset')
        coa_akumulasi = cat.get('coa_akumulasi')
        
        # Ambil COA Rugi Laba Pelepasan Aset dari settings
        coa_rugi_laba = c.execute("SELECT value FROM settings WHERE key='akun_rugi_pelepasan_aset'").scalar()
        if not coa_rugi_laba:
            raise HTTPException(400, "Akun Rugi Pelepasan Aset belum diatur di menu Settings.")

        lines = []
        if akumulasi_berjalan > 0 and coa_akumulasi:
            lines.append(JournalLine(coa_kode=coa_akumulasi, debit=from_sen(akumulasi_berjalan), kredit=from_sen(0)))
        if nilai_buku > 0:
            lines.append(JournalLine(coa_kode=coa_rugi_laba, debit=from_sen(nilai_buku), kredit=from_sen(0)))
        if nilai_perolehan > 0 and coa_aset:
            lines.append(JournalLine(coa_kode=coa_aset, debit=from_sen(0), kredit=from_sen(nilai_perolehan)))

        if lines:
            tanggal_skrg = get_current_date_str()
            check_period_lock(c, tanggal_skrg)
            jp = JournalPayload(tanggal=tanggal_skrg,
                no_dokumen=f"DSP-{fa['kode']}",
                modul=SystemModule.ASSET,
                lines=lines,
                keterangan=f"Pelepasan Aset Tetap: {fa['kode']} - {fa['nama']}",
                source_type='disposal',
                source_kode=str(aid),
                created_by=user["username"]
            )
            write_journal(c, jp)

        write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', old_value=fa, user=user["username"])

    return {"ok": True}

@router.get("/api/fixed-assets/{asset_id}/precheck")
def precheck_fixed_asset(asset_id: str):
    with db() as c:
        aid = _resolve_asset_id(c, asset_id)
        fa = row(c.execute("SELECT * FROM fixed_assets WHERE id=?", (aid,)).fetchone())
        if not fa:
            raise HTTPException(404, "Aset tidak ditemukan.")
        if (fa["status"] or "").upper() == "DISPOSED":
            return {"can_delete": False, "reason": "Aset sudah berstatus Disposed.", "impact": {"pending": 0, "posted": 0}}
        c.execute("SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'",  (aid,))
        r = c.fetchone_raw()
        posted = r[0] if r and r[0] is not None else 0
        c.execute("SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='PENDING'", (aid,))
        r = c.fetchone_raw()
        pending = r[0] if r and r[0] is not None else 0
        if posted:
            return {"can_delete": False,
                    "reason": f"Aset sudah punya {posted} periode penyusutan yang diposting.",
                    "impact": {"pending": pending, "posted": posted}}
        return {"can_delete": True, "impact": {"pending": pending, "posted": posted}}

# ── Depreciation Schedule ─────────────────────────────────────────────────────

@router.get("/api/fixed-assets/{asset_id}/schedule")
def get_depreciation_schedule(asset_id: str):
    with db() as c:
        aid = _resolve_asset_id(c, asset_id)
        scheds = rows(c.execute(
            "SELECT * FROM depreciation_schedule WHERE asset_id=? AND status != 'VOID' ORDER BY periode", (aid,)
        ).fetchall())
        for s in scheds:
            s['nilai_buku_awal']  = from_sen(s['nilai_buku_awal'])
            s['beban_penyusutan'] = from_sen(s['beban_penyusutan'])
            s['akumulasi']        = from_sen(s['akumulasi'])
            s['nilai_buku_akhir'] = from_sen(s['nilai_buku_akhir'])
        return scheds

@router.post("/api/fixed-assets/{asset_id}/generate-schedule")
def generate_schedule(asset_id: str, umur_tahun: Optional[int] = Query(None, ge=1, le=50), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    with db() as c:
        def _do_action():
            aid = _resolve_asset_id(c, asset_id)
            c.lock_transaction_key(f"fixed-asset:{aid}")
            fa = row(c.execute(
                "SELECT fa.*, ac.metode, ac.coa_beban FROM fixed_assets fa "
                "JOIN asset_categories ac ON ac.id=fa.category_id WHERE fa.id=?",
                (aid,)
            ).fetchone())
            if not fa:
                raise HTTPException(404, "Aset tidak ditemukan.")
            if (fa.get("status") or "").upper() == "DISPOSED":
                raise HTTPException(400, "Aset sudah berstatus DISPOSED.")

            # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-03 / K-22, T-24)]
            # Catatan Audit: Pada DBV-87, pencegahan duplikasi periode jadwal penyusutan aktif
            # sudah dijaga secara atomik melalui lock_transaction_key("fixed-asset:{aid}") dan
            # pengubahan baris PENDING lama menjadi VOID sebelum INSERT jadwal baru.
            # Penambahan Partial UNIQUE INDEX idx_dep_sched_active_period WHERE status != 'VOID'
            # dan CHECK constraint (>= 0) di DDL sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88)
            # — JANGAN dilaporkan ulang sebagai temuan baru.
            c.execute("UPDATE depreciation_schedule SET status='VOID', updated_by=? WHERE asset_id=? AND status='PENDING'", (user["username"], aid,))

            c.execute(
                "SELECT COALESCE(SUM(beban_penyusutan),0), COUNT(*) FROM depreciation_schedule "
                "WHERE asset_id=? AND status='POSTED'", (aid,)
            )
            r = c.fetchone_raw()
            posted_dep = r[0] if r and r[0] is not None else 0
            posted_count = int(r[1] or 0) if (r and len(r) > 1 and r[1] is not None) else 0

            nilai_perolehan    = fa['nilai_perolehan']
            nilai_residu       = fa.get('nilai_residu', 0) or 0
            akumulasi_awal     = fa['akumulasi_awal'] or 0
            akumulasi_berjalan = akumulasi_awal + posted_dep
            nilai_buku_skrg    = nilai_perolehan - akumulasi_berjalan

            if nilai_buku_skrg <= nilai_residu:
                raise HTTPException(400, "Nilai buku aset sudah mencapai nilai residu — tidak perlu generate jadwal.")

            umur = umur_tahun or fa['umur_ekonomis'] or 1
            if umur < 1:
                raise HTTPException(400, "Umur ekonomis aset tidak boleh kurang dari 1 tahun.")

            metode = (fa.get('metode') or 'SL').strip().upper()
            is_declining_balance = metode in ('DB', 'SALDO_MENURUN')
            dasar_penyusutan = max(0, nilai_perolehan - nilai_residu)
            beban_per_bulan_sl = dasar_penyusutan // (umur * 12)

            tgl_mulai_str = fa['tanggal_awal'] or fa['tanggal_beli']
            tgl_mulai     = date.fromisoformat(tgl_mulai_str[:7] + '-01')

            c.execute(
                "SELECT MAX(periode) FROM depreciation_schedule WHERE asset_id=? AND status != 'VOID'", (aid,)
            )
            r = c.fetchone_raw()
            last_periode = r[0] if r and r[0] is not None else 0
            if last_periode:
                y, m = int(last_periode[:4]), int(last_periode[5:7])
                m += 1
                if m > 12: m = 1; y += 1
                tgl_mulai = date(y, m, 1)

            total_months = umur * 12
            remaining_months = max(0, total_months - posted_count)
            schedules, nb, akm = [], nilai_buku_skrg, akumulasi_berjalan
            beban_per_bulan_db = 0
            for i in range(remaining_months):
                if nb <= nilai_residu:
                    break
                if is_declining_balance and (i == 0 or (posted_count + i) % 12 == 0):
                    # PSAK 16 Double Declining Balance dengan switch-over ke Straight-Line saat SL sisa umur >= DDB
                    ddb_monthly = int(
                        (Decimal(nb) * Decimal(2) / Decimal(total_months)).quantize(
                            Decimal('1'), rounding=ROUND_HALF_UP
                        )
                    )
                    months_left = max(1, remaining_months - i)
                    sl_remaining = int(
                        (Decimal(max(0, nb - nilai_residu)) / Decimal(months_left)).quantize(
                            Decimal('1'), rounding=ROUND_HALF_UP
                        )
                    )
                    beban_per_bulan_db = max(1, ddb_monthly, sl_remaining)

                is_last_month = (i == remaining_months - 1)
                sisa_susut = max(0, nb - nilai_residu)
                beban_bulan = beban_per_bulan_db if is_declining_balance else beban_per_bulan_sl
                beban    = sisa_susut if is_last_month else min(beban_bulan, sisa_susut)
                akm_baru = akm + beban
                nb_akhir = nb - beban
                schedules.append((aid, tgl_mulai.strftime('%Y-%m'), nb, beban, akm_baru, nb_akhir))
                m2 = tgl_mulai.month + 1
                y2 = tgl_mulai.year + (1 if m2 > 12 else 0)
                m2 = m2 if m2 <= 12 else m2 - 12
                tgl_mulai = date(y2, m2, 1)
                nb, akm = nb_akhir, akm_baru

            sched_branch_id = int(fa.get("branch_id") or get_current_branch_id(c))
            for s in schedules:
                c.execute(
                    "INSERT INTO depreciation_schedule"
                    "(asset_id,periode,nilai_buku_awal,beban_penyusutan,akumulasi,nilai_buku_akhir,status,branch_id,created_by)"
                    "VALUES(?,?,?,?,?,?,'PENDING',?,?)", s + (sched_branch_id, user["username"])
                )
            write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', new_value={"generated": len(schedules)}, user=user["username"])
            return {"ok": True, "generated": len(schedules)}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/api/fixed-assets/{asset_id}/post-depreciation")
def post_depreciation(asset_id: str, periode: str = Query(...), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    with db() as c:
        def _do_action():
            aid = _resolve_asset_id(c, asset_id)
            c.lock_transaction_key(f"fixed-asset:{aid}")
            fa = row(c.execute(
                "SELECT fa.*, ac.coa_beban, ac.coa_akumulasi FROM fixed_assets fa "
                "JOIN asset_categories ac ON ac.id=fa.category_id WHERE fa.id=?",
                (aid,)
            ).fetchone())
            if not fa:
                raise HTTPException(404, "Aset tidak ditemukan.")
            if (fa.get("status") or "").upper() == "DISPOSED":
                raise HTTPException(400, "Aset sudah berstatus DISPOSED.")

            sched = row(c.execute(
                "SELECT * FROM depreciation_schedule WHERE asset_id=? AND periode=? AND status='PENDING'",
                (aid, periode)
            ).fetchone())
            if not sched:
                raise HTTPException(400, f"Tidak ada jadwal PENDING untuk periode {periode}.")

            coa_beban = fa['coa_beban']
            coa_akm   = fa['coa_akumulasi']
            if not coa_beban or not coa_akm:
                raise HTTPException(400, "Akun beban penyusutan atau akumulasi belum diisi di kategori aset.")

            c.execute(
                "SELECT COALESCE(SUM(beban_penyusutan),0) FROM depreciation_schedule "
                "WHERE asset_id=? AND status='POSTED'", (aid,)
            )
            r = c.fetchone_raw()
            posted_dep = r[0] if r and r[0] is not None else 0
            dasar_penyusutan = (fa['nilai_perolehan'] or 0) - (fa['nilai_residu'] or 0)
            total_akum = (fa['akumulasi_awal'] or 0) + posted_dep + sched['beban_penyusutan']
            if total_akum > dasar_penyusutan:
                raise HTTPException(
                    400,
                    f"Over-Depreciation Protection (Sunken Flaw #6): Posting ini akan menyebabkan total akumulasi penyusutan "
                    f"({from_sen(total_akum)}) melebihi Dasar Penyusutan / Nilai Perolehan dikurangi Nilai Residu ({from_sen(dasar_penyusutan)})."
                )

            no_dok = f"DEP-{fa['kode']}-{periode}"
            beban  = sched['beban_penyusutan']

            import calendar
            y, m = int(periode[:4]), int(periode[5:7])
            last_day = calendar.monthrange(y, m)[1]
            tgl_jurnal = f"{periode}-{last_day:02d}"
            
            check_period_lock(c, tgl_jurnal)

            jh_kode = write_journal(c, JournalPayload(tanggal=tgl_jurnal, no_dokumen=no_dok, modul=SystemModule.ASSET,
                keterangan=f"Penyusutan {fa['nama']} {periode}",
                source_type='depreciation', source_kode=str(sched['id']), created_by=user["username"],
                lines=[
                    JournalLine(coa_kode=coa_beban, debit=from_sen(beban),  kredit=Decimal('0.00')),
                    JournalLine(coa_kode=coa_akm,   debit=Decimal('0.00'),  kredit=from_sen(beban)),
                ]
            ))
            c.execute("UPDATE depreciation_schedule SET status='POSTED',journal_kode=?,updated_by=? WHERE id=? AND status='PENDING'",
                      (jh_kode, user["username"], sched['id']))
            if c.rowcount != 1:
                raise HTTPException(409, f"Jadwal penyusutan periode {periode} sudah diposting.")
            write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', new_value={"periode": periode, "journal": jh_kode}, user=user["username"])
            return {"ok": True, "journal_kode": jh_kode, "no_dokumen": no_dok}
        return ensure_idempotency(c, idempotency_key, _do_action)

