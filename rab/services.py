from core.time_helper import get_current_time_str, get_current_date_str
import datetime
from . import repositories as repo

# --- FUNGSI KALKULASI DASAR ---

from core.money import multiply_money

def qty_to_money(quantity: float, harga_satuan_sen: int) -> int:
    """Satu-satunya fungsi untuk mengalikan kuantitas dengan harga dan membulatkannya ke integer sen."""
    if not isinstance(harga_satuan_sen, int):
        raise TypeError("harga_satuan harus integer sen")
    if not isinstance(quantity, (int, float)):
        raise TypeError("quantity harus numerik")
    return multiply_money(harga_satuan_sen, quantity)

def hitung_total_komponen(koefisien: float, harga_satuan: int) -> int:
    """Menghitung total nilai komponen berdasarkan koefisien dan harga satuan."""
    return qty_to_money(koefisien, harga_satuan)

def hitung_total_item(volume: float, harga_satuan: int) -> int:
    """Menghitung total harga item berdasarkan volume dan harga satuan."""
    return qty_to_money(volume, harga_satuan)

# --- FUNGSI RECALCULATION CHAIN ---

def recalculate_kelompok(conn, kelompok_kode: str, updated_by: int) -> None:
    """Menghitung ulang subtotal kelompok berdasarkan total harga seluruh item di dalamnya."""
    total = repo.sum_total_item(conn, kelompok_kode)
    repo.update_kelompok_subtotal(conn, kelompok_kode, total, updated_by)

def recalculate_fase(conn, fase_kode: str, updated_by: int) -> None:
    """Menghitung ulang subtotal fase berdasarkan subtotal seluruh kelompok di dalamnya."""
    total = repo.sum_subtotal_kelompok(conn, fase_kode)
    repo.update_fase_subtotal(conn, fase_kode, total, updated_by)

def recalculate_version(conn, version_kode: str, updated_by: int) -> None:
    """Menghitung ulang total nilai RAB versi berdasarkan subtotal seluruh fase di dalamnya."""
    total = repo.sum_subtotal_fase(conn, version_kode)
    repo.update_version_total(conn, version_kode, total, updated_by)

def recalculate_from_kelompok(conn, kelompok_kode: str, updated_by: int) -> None:
    """Memicu pembaruan nilai berantai mulai dari tingkat kelompok hingga ke versi RAB teratas."""
    recalculate_kelompok(conn, kelompok_kode, updated_by)

    fase_kode = repo.get_fase_kode_by_kelompok(conn, kelompok_kode)
    recalculate_fase(conn, fase_kode, updated_by)

    version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
    recalculate_version(conn, version_kode, updated_by)

def recalculate_full_chain(conn, item_kode: str, updated_by: int) -> None:
    """Memicu pembaruan nilai secara berantai dari tingkat item hingga ke versi RAB teratas."""
    item = repo.get_item_by_kode(conn, item_kode)
    if not item:
        return
    recalculate_from_kelompok(conn, item['kelompok_kode'], updated_by)

# --- FUNGSI RECALCULATE DARI KOMPONEN ---

def recalculate_from_komponen(conn, item_kode: str, updated_by: int) -> None:
    """Memperbarui harga satuan item berdasarkan perubahan komponen detail, lalu memicu kalkulasi berantai."""
    komponen_list = repo.get_komponen_by_item(conn, item_kode)
    
    bahan_total = sum(k['total'] for k in komponen_list if k['tipe'] == 'BAHAN')
    jasa_total  = sum(k['total'] for k in komponen_list if k['tipe'] == 'JASA')
    alat_total  = sum(k['total'] for k in komponen_list if k['tipe'] == 'ALAT')
    
    harga_satuan_baru = bahan_total + jasa_total + alat_total
    
    item = repo.get_item_by_kode(conn, item_kode)
    if not item:
        return
        
    total_harga_baru = hitung_total_item(item['volume'], harga_satuan_baru)
    
    repo.update_item(
        conn, item_kode, item['uraian'], item['satuan_id'],
        item['volume'], harga_satuan_baru, item['mode_biaya'],
        total_harga_baru, item['urutan'], item['keterangan'], updated_by
    )
    
    recalculate_full_chain(conn, item_kode, updated_by)

# --- FUNGSI PROJECT ---

def generate_nomor_rab(conn, branch_id: int) -> str:
    """Delegasi penomoran RAB ke core numbering engine."""
    from core.numbering import generate_kode
    return generate_kode(conn, 'rab')

def create_project(conn, data: dict, created_by: int, branch_id: int) -> dict:
    """Buat proyek baru dengan auto-numbering."""
    nomor = generate_nomor_rab(conn, branch_id)
    nama = data.get('nama_proyek') or data.get('nama')
    if not nama:
        raise ValueError("Nama proyek wajib diisi")
    project_kode = repo.create_project(conn, nomor, nama,
        data.get('cost_center'), data.get('tipe_bangunan'),
        data.get('jumlah_lantai'), data.get('luas_bangunan'),
        data.get('luas_tanah'), data.get('alamat'), data.get('keterangan'),
        created_by, branch_id)
    return repo.get_project_by_id(conn, project_kode)

def get_project(conn, project_kode: str) -> dict:
    """Ambil data proyek berdasarkan ID (kode)."""
    return repo.get_project_by_id(conn, project_kode)

# --- FUNGSI VERSION ---

def create_version(conn, project_kode: str, data: dict, created_by: int, branch_id: int) -> dict:
    """Buat versi baru (nomor_versi auto increment)."""
    conn.lock_transaction_key(f"rab-project:{project_kode}")
    nomor_terakhir = repo.get_latest_nomor_versi(conn, project_kode)
    nomor_baru = nomor_terakhir + 1
    version_kode = f"{project_kode}-V{nomor_baru}"
    version_kode_created = repo.create_version(conn, version_kode, project_kode, nomor_baru,
        data.get('label'), data.get('catatan'), created_by, branch_id)
    return repo.get_version_by_kode(conn, version_kode_created)

def approve_version(conn, version_kode: str, approved_by: int, catatan: str, branch_id: int) -> dict:
    """Approve versi — cek tidak ada versi lain yang sudah APPROVED."""
    # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-02 / K-28)]
    # Catatan Audit: Pada DBV-87, aturan "maksimal 1 versi APPROVED per project_kode" sudah dijaga
    # secara atomik di lapisan aplikasi menggunakan lock_transaction_key("rab-project:...").
    # Penambahan Partial UNIQUE INDEX idx_rab_version_one_approved WHERE status='APPROVED' di DDL
    # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
    version = repo.get_version_by_kode(conn, version_kode)
    if not version:
        raise ValueError("Version tidak ditemukan")
    conn.lock_transaction_key(f"rab-project:{version['project_kode']}")
    version = repo.get_version_by_kode(conn, version_kode)
    if not version:
        raise ValueError("Version tidak ditemukan")
    if version['status'] == 'APPROVED':
        raise ValueError("Version sudah APPROVED")
    existing_approved = repo.get_approved_version(conn, version['project_kode'])
    if existing_approved:
        raise ValueError(f"Sudah ada versi {existing_approved['nomor_versi']} yang APPROVED. Tidak bisa approve lebih dari satu versi.")
    repo.approve_version(conn, version_kode, approved_by, catatan)
    return repo.get_version_by_kode(conn, version_kode)

# --- FUNGSI IMPORT AHS KE ITEM ---

import uuid

def import_ahs_to_item(conn, item_kode: str, ahs_master_id: int, harga_per_komponen: dict, created_by: int, branch_id: int) -> dict:
    """Copy komponen AHS ke rab_komponen dengan harga yang diinput user."""
    ahs = repo.get_ahs_by_id(conn, ahs_master_id)
    if not ahs:
        raise ValueError("AHS tidak ditemukan")
    ahs_komps = repo.get_ahs_komponen(conn, ahs_master_id)
    for k in ahs_komps:
        harga = int(harga_per_komponen.get(k['uraian'], 0))
        koef = float(k['koefisien'] or 0)
        if harga < 0 or koef < 0:
            raise ValueError(f"Harga satuan atau koefisien komponen '{k['uraian']}' tidak boleh bernilai negatif")
        total = hitung_total_komponen(koef, harga)
        komponen_kode = f"{item_kode}-K{uuid.uuid4().hex[:6].upper()}"
        repo.create_komponen(conn, komponen_kode, item_kode, k['tipe'], k['uraian'], k['satuan_id'],
                              k['koefisien'], harga, total, k['keterangan'],
                              created_by, branch_id, k.get('inv_item_kode'))
    
    # Update ahs_master_id di item
    now = get_current_time_str()
    conn.execute("UPDATE rab_item SET ahs_master_id=?, updated_by=?, updated_at=? WHERE kode=?", 
                 (ahs_master_id, created_by, now, item_kode))
    
    recalculate_from_komponen(conn, item_kode, created_by)
    # (recalculate_from_komponen sudah commit)
    
    return repo.get_item_by_kode(conn, item_kode)

# --- FUNGSI ITEM CRUD ---

def create_item(conn, kelompok_kode: str, data: dict, created_by: int, branch_id: int) -> dict:
    """Buat item RAB baru."""
    volume = float(data['volume'])
    harga_satuan = int(data['harga_satuan'])
    total_harga = hitung_total_item(volume, harga_satuan)
    item_kode = f"{kelompok_kode}-I{uuid.uuid4().hex[:6].upper()}"
    repo.create_item(conn, item_kode, kelompok_kode, data.get('ahs_master_id'),
        data['uraian'], data['satuan_id'], volume, harga_satuan,
        data.get('mode_biaya', 'GABUNGAN'), total_harga,
        data.get('urutan', 0), data.get('keterangan'), created_by, branch_id)
    
    recalculate_full_chain(conn, item_kode, created_by)
    return repo.get_item_by_kode(conn, item_kode)

def update_item(conn, item_kode: str, data: dict, updated_by: int) -> dict:
    """Update data item RAB."""
    old = repo.get_item_by_kode(conn, item_kode)
    if not old:
        raise ValueError("Item tidak ditemukan")
        
    volume = float(data.get('volume', old['volume']))
    harga_satuan = int(data.get('harga_satuan', old['harga_satuan']))
    total_harga = hitung_total_item(volume, harga_satuan)
    
    repo.update_item(conn, item_kode,
        data.get('uraian', old['uraian']),
        data.get('satuan_id', old['satuan_id']),
        volume, harga_satuan,
        data.get('mode_biaya', old['mode_biaya']),
        total_harga,
        data.get('urutan', old['urutan']),
        data.get('keterangan', old['keterangan']),
        updated_by)
        
    recalculate_full_chain(conn, item_kode, updated_by)
    return repo.get_item_by_kode(conn, item_kode)
