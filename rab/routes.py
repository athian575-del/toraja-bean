from core.time_helper import get_current_time_str, get_current_date_str
# [FULL FROZEN FILE]
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List
from datetime import datetime
from .models import (
    SatuanCreate, AHSCreate, ProjectCreate, VersionCreate, VersionApprove,
    FaseCreate, KelompokCreate, ItemCreate, ItemUpdate, ImportAHSRequest, KomponenCreate
)
from . import services as svc
from . import repositories as repo
from core.db_adapter import db
from core.auth import get_current_user
from core.money import multiply_money

router = APIRouter(prefix="/api/rab", tags=["rab"])

# --- ENDPOINT SATUAN ---

@router.get("/satuan")
def get_all_satuan():
    """Mengambil semua data satuan aktif."""
    with db() as conn:
        data = repo.get_all_satuan(conn)
    return {'success': True, 'data': data}

@router.post("/satuan")
def create_satuan(b: SatuanCreate, user=Depends(get_current_user)):
    """Menambah data satuan baru."""
    with db() as conn:
        new_id = repo.create_satuan(conn, b.kode, b.nama, b.keterangan, user['id'], user['branch_id'])
    return {'success': True, 'data': {'id': new_id}}

@router.put("/satuan/{satuan_id}")
def update_satuan(satuan_id: int, b: SatuanCreate, user=Depends(get_current_user)):
    """Memperbarui data satuan."""
    with db() as conn:
        cek = repo.get_satuan_by_id(conn, satuan_id)
        if not cek:
            raise HTTPException(status_code=404, detail="Satuan tidak ditemukan")
        repo.update_satuan(conn, satuan_id, b.nama, b.keterangan, user['id'])
    return {'success': True}

# --- ENDPOINT FASE MASTER ---

@router.get("/fase-master")
def get_fase_master():
    """Mengambil semua fase master aktif beserta kelompok masternya."""
    with db() as conn:
        fases = repo.get_all_fase_master(conn)
        for fase in fases:
            fase['kelompok'] = repo.get_kelompok_master_by_fase(conn, fase['id'])
    return {'success': True, 'data': fases}

# --- ENDPOINT AHS ---

@router.get("/ahs")
def get_all_ahs():
    """Mengambil daftar AHS aktif."""
    with db() as conn:
        data = repo.get_all_ahs(conn)
    return {'success': True, 'data': data}

@router.get("/ahs/{ahs_id}")
def get_ahs_detail(ahs_id: int):
    """Mengambil detail AHS beserta komponennya."""
    with db() as conn:
        header = repo.get_ahs_by_id(conn, ahs_id)
        if not header:
            raise HTTPException(status_code=404, detail="AHS tidak ditemukan")
        komponen = repo.get_ahs_komponen(conn, ahs_id)
        header['komponen'] = komponen
    return {'success': True, 'data': header}

@router.post("/ahs")
def create_ahs(data: AHSCreate, user=Depends(get_current_user)):
    """Menambah data AHS master baru beserta komponennya."""
    with db() as conn:
        try:
            ahs_id = repo.create_ahs(conn, data.kode, data.nama, data.satuan_id, data.sumber, data.keterangan, user['id'], user['branch_id'])
            for k in data.komponen:
                repo.create_ahs_komponen(conn, ahs_id, k.tipe, k.uraian, k.satuan_id, k.koefisien, k.urutan, k.keterangan, user['id'], user['branch_id'], k.inv_item_kode)
            return {'success': True, 'data': {'id': ahs_id}}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.put("/ahs/{ahs_id}/toggle")
def toggle_ahs_active(ahs_id: int, user=Depends(get_current_user)):
    """Mengaktifkan/menonaktifkan status AHS."""
    now = get_current_time_str()
    with db() as conn:
        conn.execute("UPDATE rab_ahs_master SET is_active = CASE WHEN is_active=1 THEN 0 ELSE 1 END, updated_at=?, updated_by=? WHERE id=?", (now, user['id'], ahs_id))
    return {'success': True}

# --- ENDPOINT PROJECT ---

@router.get("/projects")
def get_all_projects(user=Depends(get_current_user)):
    """Mengambil semua proyek konstruksi."""
    with db() as conn:
        data = repo.get_all_projects(conn, user['branch_id'])
    return {'success': True, 'data': data}

@router.post("/projects")
def create_project(b: ProjectCreate, user=Depends(get_current_user)):
    """Membuat proyek baru."""
    with db() as conn:
        try:
            project = svc.create_project(conn, b.dict(), user['id'], user['branch_id'])
            return {'success': True, 'data': project}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.get("/projects/{project_kode}")
def get_project_detail(project_kode: str, user=Depends(get_current_user)):
    """Mengambil detail proyek beserta seluruh versinya."""
    with db() as conn:
        project = repo.get_project_by_id(conn, project_kode)
        if not project:
            raise HTTPException(status_code=404, detail="Project tidak ditemukan")
        repo.assert_rab_branch(project['branch_id'], user['branch_id'])
        versions = repo.get_versions_by_project(conn, project_kode)
        project['versions'] = versions
    return {'success': True, 'data': project}

@router.put("/projects/{project_kode}")
def update_project(project_kode: str, b: ProjectCreate, user=Depends(get_current_user)):
    """Memperbarui metadata proyek."""
    nama = b.nama_proyek or b.nama
    if not nama:
        raise HTTPException(status_code=400, detail="Nama proyek wajib diisi")
    with db() as conn:
        project = repo.get_project_by_id(conn, project_kode)
        if not project:
            raise HTTPException(status_code=404, detail="Project tidak ditemukan")
        repo.assert_rab_branch(project['branch_id'], user['branch_id'])
        repo.update_project(conn, project_kode, nama, b.cost_center, b.tipe_bangunan, b.jumlah_lantai, b.luas_bangunan, b.luas_tanah, b.alamat, b.keterangan, user['id'])
    return {'success': True}

@router.delete("/projects/{project_kode}")
def delete_project(project_kode: str, user=Depends(get_current_user)):
    """Menghapus proyek RAB."""
    with db() as conn:
        try:
            conn.lock_transaction_key(f"rab-project:{project_kode}")
            project = repo.get_project_by_id(conn, project_kode)
            if not project:
                raise HTTPException(status_code=404, detail="Project tidak ditemukan")
            repo.assert_rab_branch(project['branch_id'], user['branch_id'])
            repo.delete_project(conn, project_kode)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    return {'success': True}

# --- ENDPOINT VERSION ---

@router.get("/projects/{project_kode}/versions")
def get_versions(project_kode: str, user=Depends(get_current_user)):
    """Mengambil semua versi RAB dari sebuah proyek."""
    with db() as conn:
        project = repo.get_project_by_id(conn, project_kode)
        if not project:
            raise HTTPException(status_code=404, detail="Project tidak ditemukan")
        repo.assert_rab_branch(project['branch_id'], user['branch_id'])
        data = repo.get_versions_by_project(conn, project_kode)
    return {'success': True, 'data': data}

@router.post("/projects/{project_kode}/versions")
def create_version(project_kode: str, b: VersionCreate, user=Depends(get_current_user)):
    """Membuat versi RAB baru untuk proyek tertentu."""
    with db() as conn:
        try:
            project = repo.get_project_by_id(conn, project_kode)
            if not project:
                raise HTTPException(status_code=404, detail="Project tidak ditemukan")
            repo.assert_rab_branch(project['branch_id'], user['branch_id'])
            version = svc.create_version(conn, project_kode, b.dict(), user['id'], user['branch_id'])
            return {'success': True, 'data': version}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.post("/versions/{version_kode}/approve")
def approve_version(version_kode: str, b: VersionApprove, user=Depends(get_current_user)):
    """Menyetujui (Approve) sebuah versi RAB."""
    with db() as conn:
        try:
            version = repo.get_version_by_kode(conn, version_kode)
            if not version:
                raise HTTPException(status_code=404, detail="Version tidak ditemukan")
            repo.assert_rab_branch(version['branch_id'], user['branch_id'])
            result = svc.approve_version(conn, version_kode, user['id'], b.catatan, user['branch_id'])
            return {'success': True, 'data': result}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

# --- ENDPOINT FULL HIERARKI ---

@router.get("/versions/{version_kode}/full")
def get_full_rab_hierarchy(version_kode: str, user=Depends(get_current_user)):
    """Mengambil seluruh struktur hierarki RAB dalam satu response."""
    with db() as conn:
        version = repo.get_version_by_kode(conn, version_kode)
        if not version:
            raise HTTPException(status_code=404, detail="Version tidak ditemukan")
        repo.assert_rab_branch(version['branch_id'], user['branch_id'])
        fases = repo.get_fase_by_version(conn, version_kode)
        all_kelompoks = repo.get_all_kelompok_by_version(conn, version_kode)
        all_items = repo.get_all_items_by_version(conn, version_kode)
        all_komponens = repo.get_all_komponen_by_version(conn, version_kode)

        komponens_by_item = {}
        for komp in all_komponens:
            ik = komp.pop('item_kode', None)
            if ik:
                komponens_by_item.setdefault(ik, []).append(komp)

        items_by_kelompok = {}
        for it in all_items:
            it['komponens'] = komponens_by_item.get(it['kode'], [])
            items_by_kelompok.setdefault(it['kelompok_kode'], []).append(it)

        kelompoks_by_fase = {}
        for kel in all_kelompoks:
            kel['items'] = items_by_kelompok.get(kel['kode'], [])
            kelompoks_by_fase.setdefault(kel['fase_kode'], []).append(kel)

        for fase in fases:
            fase['kelompoks'] = kelompoks_by_fase.get(fase['kode'], [])
        version['fases'] = fases
    return {'success': True, 'data': version}

# --- ENDPOINT FASE ---

@router.post("/versions/{version_kode}/fase")
def create_fase(version_kode: str, b: FaseCreate, user=Depends(get_current_user)):
    """Menambah fase pekerjaan baru ke dalam versi RAB."""
    import uuid
    with db() as conn:
        version = repo.get_version_by_kode(conn, version_kode)
        if not version:
            raise HTTPException(status_code=404, detail="Version tidak ditemukan")
        repo.assert_rab_branch(version['branch_id'], user['branch_id'])
        repo.assert_version_is_draft(conn, version_kode)
        fase_kode = b.kode or f"{version_kode}-F{uuid.uuid4().hex[:6].upper()}"
        created_kode = repo.create_fase(conn, fase_kode, version_kode, b.fase_master_id, b.nama, b.urutan, user['id'], user['branch_id'])
    return {'success': True, 'data': {'kode': created_kode}}

@router.put("/fase/{fase_kode}")
def update_fase(fase_kode: str, b: FaseCreate, user=Depends(get_current_user)):
    """Memperbarui data fase pekerjaan."""
    with db() as conn:
        fase = conn.execute("SELECT version_kode, branch_id FROM rab_fase WHERE kode=?", (fase_kode,)).fetchone()
        if not fase:
            raise HTTPException(status_code=404, detail="Fase tidak ditemukan")
        repo.assert_rab_branch(fase['branch_id'], user['branch_id'])
        repo.assert_version_is_draft(conn, fase['version_kode'])
        repo.update_fase(conn, fase_kode, b.nama, b.urutan, user['id'])
    return {'success': True}

@router.delete("/fase/{fase_kode}")
def delete_fase(fase_kode: str, user=Depends(get_current_user)):
    """Menghapus fase pekerjaan beserta isinya."""
    with db() as conn:
        fase = conn.execute("SELECT version_kode, branch_id FROM rab_fase WHERE kode=?", (fase_kode,)).fetchone()
        if not fase:
            raise HTTPException(status_code=404, detail="Fase tidak ditemukan")
        repo.assert_rab_branch(fase['branch_id'], user['branch_id'])
        repo.assert_version_is_draft(conn, fase['version_kode'])
        repo.delete_fase(conn, fase_kode)
        svc.recalculate_version(conn, fase['version_kode'], user['id'])
    return {'success': True}

# --- ENDPOINT KELOMPOK ---

@router.post("/fase/{fase_kode}/kelompok")
def create_kelompok(fase_kode: str, b: KelompokCreate, user=Depends(get_current_user)):
    """Menambah kelompok pekerjaan baru ke dalam fase."""
    import uuid
    with db() as conn:
        fase = conn.execute("SELECT version_kode, branch_id FROM rab_fase WHERE kode=?", (fase_kode,)).fetchone()
        if not fase:
            raise HTTPException(status_code=404, detail="Fase tidak ditemukan")
        repo.assert_rab_branch(fase['branch_id'], user['branch_id'])
        version_kode = fase['version_kode']
        repo.assert_version_is_draft(conn, version_kode)
        kelompok_kode = b.kode or f"{fase_kode}-K{uuid.uuid4().hex[:6].upper()}"
        created_kode = repo.create_kelompok(conn, kelompok_kode, fase_kode, b.kelompok_master_id, b.nama, b.urutan, user['id'], user['branch_id'])
    return {'success': True, 'data': {'kode': created_kode}}

@router.put("/kelompok/{kelompok_kode}")
def update_kelompok(kelompok_kode: str, b: KelompokCreate, user=Depends(get_current_user)):
    """Memperbarui data kelompok pekerjaan."""
    with db() as conn:
        kelompok = conn.execute("SELECT fase_kode, branch_id FROM rab_kelompok WHERE kode=?", (kelompok_kode,)).fetchone()
        if not kelompok:
            raise HTTPException(status_code=404, detail="Kelompok tidak ditemukan")
        repo.assert_rab_branch(kelompok['branch_id'], user['branch_id'])
        version_kode = repo.get_version_kode_by_fase(conn, kelompok['fase_kode'])
        repo.assert_version_is_draft(conn, version_kode)
        repo.update_kelompok(conn, kelompok_kode, b.nama, b.urutan, user['id'])
    return {'success': True}

@router.delete("/kelompok/{kelompok_kode}")
def delete_kelompok(kelompok_kode: str, user=Depends(get_current_user)):
    """Menghapus kelompok pekerjaan beserta isinya."""
    with db() as conn:
        kelompok = conn.execute("SELECT fase_kode, branch_id FROM rab_kelompok WHERE kode=?", (kelompok_kode,)).fetchone()
        if not kelompok:
            raise HTTPException(status_code=404, detail="Kelompok tidak ditemukan")
        repo.assert_rab_branch(kelompok['branch_id'], user['branch_id'])
        fase_kode = kelompok['fase_kode']
        version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
        repo.assert_version_is_draft(conn, version_kode)
        repo.delete_kelompok(conn, kelompok_kode)
        svc.recalculate_fase(conn, fase_kode, user['id'])
        version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
        svc.recalculate_version(conn, version_kode, user['id'])
    return {'success': True}

# --- ENDPOINT ITEM ---

@router.post("/kelompok/{kelompok_kode}/items")
def create_item(kelompok_kode: str, b: ItemCreate, user=Depends(get_current_user)):
    """Menambah item pekerjaan baru ke dalam kelompok."""
    with db() as conn:
        try:
            kelompok = conn.execute("SELECT fase_kode, branch_id FROM rab_kelompok WHERE kode=?", (kelompok_kode,)).fetchone()
            if not kelompok:
                raise HTTPException(status_code=404, detail="Kelompok tidak ditemukan")
            repo.assert_rab_branch(kelompok['branch_id'], user['branch_id'])
            version_kode = repo.get_version_kode_by_fase(conn, kelompok['fase_kode'])
            repo.assert_version_is_draft(conn, version_kode)
            item = svc.create_item(conn, kelompok_kode, b.dict(), user['id'], user['branch_id'])
            return {'success': True, 'data': item}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.put("/items/{item_kode}")
def update_item(item_kode: str, b: ItemUpdate, user=Depends(get_current_user)):
    """Memperbarui data item pekerjaan."""
    with db() as conn:
        try:
            item_data = repo.get_item_by_kode(conn, item_kode)
            if not item_data:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_rab_branch(item_data['branch_id'], user['branch_id'])
            fase_kode = conn.execute("SELECT fase_kode FROM rab_kelompok WHERE kode=?", (item_data['kelompok_kode'],)).fetchone()['fase_kode']
            version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
            repo.assert_version_is_draft(conn, version_kode)
            item = svc.update_item(conn, item_kode, b.dict(), user['id'])
            return {'success': True, 'data': item}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.delete("/items/{item_kode}")
def delete_item(item_kode: str, user=Depends(get_current_user)):
    """Menghapus item pekerjaan."""
    with db() as conn:
        try:
            item = repo.get_item_by_kode(conn, item_kode)
            if not item:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_rab_branch(item['branch_id'], user['branch_id'])
            kelompok_kode = item['kelompok_kode']
            fase_kode = conn.execute("SELECT fase_kode FROM rab_kelompok WHERE kode=?", (kelompok_kode,)).fetchone()['fase_kode']
            version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
            repo.assert_version_is_draft(conn, version_kode)
            repo.delete_item(conn, item_kode)
            svc.recalculate_from_kelompok(conn, kelompok_kode, user['id'])
            return {'success': True}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.post("/items/{item_kode}/import-ahs")
def import_ahs_to_item(item_kode: str, b: ImportAHSRequest, user=Depends(get_current_user)):
    """Mengimpor komponen AHS ke dalam item RAB."""
    with db() as conn:
        try:
            item_data = repo.get_item_by_kode(conn, item_kode)
            if not item_data:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_rab_branch(item_data['branch_id'], user['branch_id'])
            version_kode = repo.get_version_kode_by_item(conn, item_kode)
            if not version_kode:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_version_is_draft(conn, version_kode)
            item = svc.import_ahs_to_item(conn, item_kode, b.ahs_master_id, b.harga_per_komponen, user['id'], user['branch_id'])
            return {'success': True, 'data': item}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

# --- ENDPOINT KOMPONEN ---

@router.post("/items/{item_kode}/komponen")
def create_komponen(item_kode: str, b: KomponenCreate, user=Depends(get_current_user)):
    """Menambah komponen biaya detail ke dalam item pekerjaan."""
    with db() as conn:
        try:
            item_data = repo.get_item_by_kode(conn, item_kode)
            if not item_data:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_rab_branch(item_data['branch_id'], user['branch_id'])
            version_kode = repo.get_version_kode_by_item(conn, item_kode)
            if not version_kode:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_version_is_draft(conn, version_kode)
            import uuid
            total = multiply_money(b.harga_satuan, b.koefisien)
            komponen_kode = f"{item_kode}-K{uuid.uuid4().hex[:6].upper()}"
            repo.create_komponen(conn, komponen_kode, item_kode, b.tipe, b.uraian, b.satuan_id, b.koefisien, b.harga_satuan, total, b.keterangan, user['id'], user['branch_id'], b.inv_item_kode, b.source_worker_kode)
            svc.recalculate_from_komponen(conn, item_kode, user['id'])
            return {'success': True}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.put("/komponen/{komponen_kode}")
def update_komponen(komponen_kode: str, b: KomponenCreate, user=Depends(get_current_user)):
    """Memperbarui data komponen biaya detail."""
    with db() as conn:
        try:
            komp = conn.execute("SELECT item_kode, branch_id FROM rab_komponen WHERE kode=?", (komponen_kode,)).fetchone()
            if not komp:
                raise HTTPException(status_code=404, detail="Komponen tidak ditemukan")
            repo.assert_rab_branch(komp['branch_id'], user['branch_id'])
            version_kode = repo.get_version_kode_by_komponen(conn, komponen_kode)
            if not version_kode:
                raise HTTPException(status_code=404, detail="Komponen tidak ditemukan")
            repo.assert_version_is_draft(conn, version_kode)
            total = multiply_money(b.harga_satuan, b.koefisien)
            repo.update_komponen(conn, komponen_kode, b.tipe, b.uraian, b.satuan_id, b.koefisien, b.harga_satuan, total, b.keterangan, user['id'], b.inv_item_kode, b.source_worker_kode)
            svc.recalculate_from_komponen(conn, komp['item_kode'], user['id'])
            return {'success': True}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

@router.delete("/komponen/{komponen_kode}")
def delete_komponen(komponen_kode: str, user=Depends(get_current_user)):
    """Menghapus baris komponen biaya detail."""
    with db() as conn:
        try:
            row = conn.execute("SELECT item_kode, branch_id FROM rab_komponen WHERE kode=?", (komponen_kode,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Komponen tidak ditemukan")
            repo.assert_rab_branch(row['branch_id'], user['branch_id'])
            item_kode = row['item_kode']
            version_kode = repo.get_version_kode_by_komponen(conn, komponen_kode)
            if not version_kode:
                raise HTTPException(status_code=404, detail="Versi RAB tidak ditemukan")
            repo.assert_version_is_draft(conn, version_kode)

            repo.delete_komponen(conn, komponen_kode)
            svc.recalculate_from_komponen(conn, item_kode, user['id'])
            return {'success': True}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

# --- ENDPOINT LAPORAN ---

@router.get("/versions/{version_kode}/rekap")
def get_rekap_rab(version_kode: str, user=Depends(get_current_user)):
    """Mengambil data rekapitulasi RAB untuk laporan."""
    with db() as conn:
        project_sql = """
            SELECT p.nama_proyek, v.nomor_versi, v.status, v.total_rab, v.branch_id
            FROM rab_version v JOIN rab_project p ON v.project_kode = p.kode
            WHERE v.kode = ?
        """
        proj = conn.execute(project_sql, (version_kode,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Version tidak ditemukan")
        repo.assert_rab_branch(proj['branch_id'], user['branch_id'])
            
        rekap = {
            'project_nama': proj['nama_proyek'],
            'version_nomor': proj['nomor_versi'],
            'status': proj['status'],
            'total_rab': proj['total_rab'],
            'fases': []
        }
        
        fases = repo.get_fase_by_version(conn, version_kode)
        all_kelompoks = repo.get_all_kelompok_by_version(conn, version_kode)
        all_items = repo.get_all_items_by_version(conn, version_kode)

        items_by_kelompok = {}
        for i in all_items:
            items_by_kelompok.setdefault(i['kelompok_kode'], []).append({
                'uraian': i['uraian'],
                'satuan_kode': i['satuan_kode'],
                'volume': i['volume'],
                'harga_satuan': i['harga_satuan'],
                'total_harga': i['total_harga'],
            })

        kelompoks_by_fase = {}
        for k in all_kelompoks:
            kelompoks_by_fase.setdefault(k['fase_kode'], []).append({
                'kode': k['kode'],
                'nama': k['nama'],
                'subtotal': k['subtotal'],
                'items': items_by_kelompok.get(k['kode'], []),
            })

        for f in fases:
            rekap['fases'].append({
                'kode': f['kode'],
                'nama': f['nama'],
                'subtotal': f['subtotal'],
                'kelompoks': kelompoks_by_fase.get(f['kode'], []),
            })
            
    return {'success': True, 'data': rekap}
