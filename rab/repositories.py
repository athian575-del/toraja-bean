from core.time_helper import get_current_time_str, get_current_date_str
# [FULL FROZEN FILE]
import sqlite3
from typing import List, Optional, Dict
from datetime import datetime

def assert_rab_branch(entity_branch_id: int, current_branch_id: int) -> None:
    if int(entity_branch_id) != int(current_branch_id):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Akses ditolak: data RAB milik cabang lain.")


def assert_version_is_draft(conn: sqlite3.Connection, version_kode: str) -> None:
    row = conn.execute("SELECT status FROM rab_version WHERE kode=?", (version_kode,)).fetchone()
    if not row:
        raise ValueError(f"Versi RAB '{version_kode}' tidak ditemukan.")
    status = row['status'] if isinstance(row, sqlite3.Row) or isinstance(row, dict) else row[0]
    if status != 'DRAFT':
        raise ValueError("Manipulasi data hanya diizinkan pada RAB berstatus DRAFT.")

# --- FUNGSI SATUAN ---

def get_all_satuan(conn: sqlite3.Connection) -> List[Dict]:
    """Mengambil semua data satuan yang aktif."""
    sql = "SELECT id, kode, nama, keterangan, is_active FROM rab_satuan WHERE is_active=1 ORDER BY kode"
    cursor = conn.execute(sql)
    return [dict(r) for r in cursor.fetchall()]

def get_satuan_by_id(conn: sqlite3.Connection, satuan_id: int) -> Optional[Dict]:
    """Mengambil data satuan berdasarkan ID."""
    sql = "SELECT id, kode, nama, keterangan, is_active FROM rab_satuan WHERE id=?"
    row = conn.execute(sql, (satuan_id,)).fetchone()
    return dict(row) if row else None

def create_satuan(conn, kode: str, nama: str, keterangan: Optional[str], created_by: int, branch_id: int) -> int:
    """Menambah data satuan baru."""
    sql = "INSERT INTO rab_satuan (kode, nama, keterangan, created_by, branch_id) VALUES (?,?,?,?,?) RETURNING id"
    return conn.execute(sql, (kode, nama, keterangan, created_by, branch_id)).scalar()

def update_satuan(conn: sqlite3.Connection, satuan_id: int, nama: str, keterangan: Optional[str], updated_by: int) -> None:
    """Memperbarui data satuan."""
    now = get_current_time_str()
    sql = "UPDATE rab_satuan SET nama=?, keterangan=?, updated_at=?, updated_by=? WHERE id=?"
    conn.execute(sql, (nama, keterangan, now, updated_by, satuan_id))

# --- FUNGSI FASE MASTER ---

def get_all_fase_master(conn: sqlite3.Connection) -> List[Dict]:
    """Mengambil semua fase master yang aktif."""
    sql = "SELECT id, kode, nama, urutan, is_active FROM rab_fase_master WHERE is_active=1 ORDER BY urutan"
    cursor = conn.execute(sql)
    return [dict(r) for r in cursor.fetchall()]

# --- FUNGSI KELOMPOK MASTER ---

def get_kelompok_master_by_fase(conn: sqlite3.Connection, fase_master_id: int) -> List[Dict]:
    """Mengambil kelompok master aktif berdasarkan ID fase master."""
    sql = "SELECT id, fase_master_id, kode, nama, urutan FROM rab_kelompok_master WHERE fase_master_id=? AND is_active=1 ORDER BY urutan"
    cursor = conn.execute(sql, (fase_master_id,))
    return [dict(r) for r in cursor.fetchall()]

# --- FUNGSI AHS ---

def get_all_ahs(conn: sqlite3.Connection) -> List[Dict]:
    """Mengambil semua data AHS aktif beserta kode satuannya."""
    sql = """
        SELECT a.id, a.kode, a.nama, a.satuan_id, s.kode as satuan_kode, a.sumber, a.is_active
        FROM rab_ahs_master a LEFT JOIN rab_satuan s ON a.satuan_id=s.id
        WHERE a.is_active=1 ORDER BY a.kode
    """
    cursor = conn.execute(sql)
    return [dict(r) for r in cursor.fetchall()]

def get_ahs_by_id(conn: sqlite3.Connection, ahs_id: int) -> Optional[Dict]:
    """Mengambil detail header AHS berdasarkan ID."""
    sql = """
        SELECT a.id, a.kode, a.nama, a.satuan_id, s.kode as satuan_kode, a.sumber, a.keterangan, a.is_active
        FROM rab_ahs_master a LEFT JOIN rab_satuan s ON a.satuan_id=s.id WHERE a.id=?
    """
    row = conn.execute(sql, (ahs_id,)).fetchone()
    return dict(row) if row else None

def get_ahs_komponen(conn: sqlite3.Connection, ahs_id: int) -> List[Dict]:
    """Mengambil daftar komponen AHS berdasarkan ID AHS master."""
    sql = """
        SELECT ak.id, ak.tipe, ak.uraian, ak.satuan_id, s.kode as satuan_kode, ak.koefisien, ak.urutan, ak.keterangan, ak.inv_item_kode
        FROM rab_ahs_komponen ak LEFT JOIN rab_satuan s ON ak.satuan_id=s.id
        WHERE ak.ahs_master_id=? ORDER BY ak.urutan
    """
    cursor = conn.execute(sql, (ahs_id,))
    return [dict(r) for r in cursor.fetchall()]

def create_ahs(conn, kode: str, nama: str, satuan_id: int, sumber: Optional[str], keterangan: Optional[str], created_by: int, branch_id: int) -> int:
    """Menambah data AHS master baru."""
    sql = "INSERT INTO rab_ahs_master (kode, nama, satuan_id, sumber, keterangan, created_by, branch_id) VALUES (?,?,?,?,?,?,?) RETURNING id"
    return conn.execute(sql, (kode, nama, satuan_id, sumber, keterangan, created_by, branch_id)).scalar()

def create_ahs_komponen(conn, ahs_master_id: int, tipe: str, uraian: str, satuan_id: int, koefisien: float, urutan: int, keterangan: Optional[str], created_by: int, branch_id: int, inv_item_kode: Optional[str] = None) -> int:
    """Menambah komponen detail ke dalam AHS master."""
    sql = """
        INSERT INTO rab_ahs_komponen (ahs_master_id, tipe, uraian, satuan_id, koefisien, urutan, keterangan, created_by, branch_id, inv_item_kode)
        VALUES (?,?,?,?,?,?,?,?,?,?) RETURNING id
    """
    return conn.execute(sql, (ahs_master_id, tipe, uraian, satuan_id, koefisien, urutan, keterangan, created_by, branch_id, inv_item_kode)).scalar()

# --- FUNGSI PROJECT ---

def get_all_projects(conn, branch_id: int) -> List[Dict]:
    """Mengambil semua data proyek konstruksi berdasarkan branch."""
    sql = """
        SELECT p.kode, p.nama_proyek, p.nama_proyek AS nama, p.cost_center, 
               p.tipe_bangunan, p.jumlah_lantai, p.luas_bangunan, p.luas_tanah, p.status, p.created_at,
               cc.nama AS cost_center_nama, cc.customer_kode, c.nama AS customer_nama
        FROM rab_project p
        LEFT JOIN cost_centers cc ON p.cost_center = cc.kode
        LEFT JOIN customers c ON cc.customer_kode = c.kode
        WHERE p.branch_id=? ORDER BY p.created_at DESC
    """
    cursor = conn.execute(sql, (branch_id,))
    return [dict(r) for r in cursor.fetchall()]

def get_project_by_id(conn: sqlite3.Connection, project_kode: str) -> Optional[Dict]:
    """Mengambil data proyek berdasarkan ID (kode)."""
    sql = """
        SELECT p.*, p.nama_proyek AS nama,
               cc.nama AS cost_center_nama, cc.customer_kode, c.nama AS customer_nama
        FROM rab_project p
        LEFT JOIN cost_centers cc ON p.cost_center = cc.kode
        LEFT JOIN customers c ON cc.customer_kode = c.kode
        WHERE p.kode=?
    """
    row = conn.execute(sql, (project_kode,)).fetchone()
    return dict(row) if row else None

def get_project_by_nomor(conn: sqlite3.Connection, nomor: str) -> Optional[Dict]:
    """Mengambil data proyek berdasarkan nomor unik."""
    sql = "SELECT kode FROM rab_project WHERE kode=?"
    row = conn.execute(sql, (nomor,)).fetchone()
    return dict(row) if row else None

def create_project(conn, kode: str, nama_proyek: str, cost_center: Optional[str], tipe_bangunan: Optional[str], jumlah_lantai: Optional[int], luas_bangunan: Optional[int], luas_tanah: Optional[int], alamat: Optional[str], keterangan: Optional[str], created_by: int, branch_id: int) -> str:
    """Membuat data proyek baru."""
    sql = """
        INSERT INTO rab_project (kode, nama_proyek, cost_center, tipe_bangunan, jumlah_lantai, luas_bangunan, luas_tanah, alamat, keterangan, created_by, branch_id)
        VALUES (?,?,?,?,?,?,?,?,?,?,?) RETURNING kode
    """
    return conn.execute(sql, (kode, nama_proyek, cost_center, tipe_bangunan, jumlah_lantai, luas_bangunan, luas_tanah, alamat, keterangan, created_by, branch_id)).scalar()

def update_project(conn: sqlite3.Connection, project_kode: str, nama_proyek: str, cost_center: Optional[str], tipe_bangunan: Optional[str], jumlah_lantai: Optional[int], luas_bangunan: Optional[int], luas_tanah: Optional[int], alamat: Optional[str], keterangan: Optional[str], updated_by: int) -> None:
    now = get_current_time_str()
    sql = """
        UPDATE rab_project SET nama_proyek=?, cost_center=?, tipe_bangunan=?, jumlah_lantai=?, luas_bangunan=?, luas_tanah=?, alamat=?, keterangan=?, updated_at=?, updated_by=? WHERE kode=?
    """
    conn.execute(sql, (nama_proyek, cost_center, tipe_bangunan, jumlah_lantai, luas_bangunan, luas_tanah, alamat, keterangan, now, updated_by, project_kode))

def delete_project(conn: sqlite3.Connection, project_kode: str) -> None:
    """Menghapus proyek beserta seluruh versinya (hanya jika belum ada versi APPROVED)."""
    proj = conn.execute("SELECT kode FROM rab_project WHERE kode=?", (project_kode,)).fetchone()
    if not proj:
        raise ValueError("Project tidak ditemukan")
    
    approved = conn.execute("SELECT COUNT(*) FROM rab_version WHERE project_kode=? AND status='APPROVED'", (project_kode,)).fetchone()
    if approved and approved[0] > 0:
        raise ValueError("Proyek tidak dapat dihapus karena memiliki versi RAB yang sudah disetujui (APPROVED).")
    
    conn.execute("DELETE FROM rab_version WHERE project_kode=?", (project_kode,))
    conn.execute("DELETE FROM rab_project WHERE kode=?", (project_kode,))

# --- FUNGSI VERSION ---

def get_versions_by_project(conn: sqlite3.Connection, project_kode: str) -> List[Dict]:
    """Mengambil semua versi RAB untuk proyek tertentu."""
    sql = """
        SELECT kode, project_kode, nomor_versi, label, status, total_rab, approved_by, approved_at, catatan, created_at
        FROM rab_version WHERE project_kode=? ORDER BY nomor_versi DESC
    """
    cursor = conn.execute(sql, (project_kode,))
    return [dict(r) for r in cursor.fetchall()]

def get_version_by_kode(conn: sqlite3.Connection, version_kode: str) -> Optional[Dict]:
    """Mengambil data versi RAB berdasarkan ID (kode)."""
    sql = "SELECT * FROM rab_version WHERE kode=?"
    row = conn.execute(sql, (version_kode,)).fetchone()
    return dict(row) if row else None

def get_latest_nomor_versi(conn: sqlite3.Connection, project_kode: str) -> int:
    """Mengambil nomor versi tertinggi yang sudah ada untuk proyek tersebut."""
    sql = "SELECT COALESCE(MAX(nomor_versi), 0) FROM rab_version WHERE project_kode=?"
    return int(conn.execute(sql, (project_kode,)).scalar())

def get_approved_version(conn: sqlite3.Connection, project_kode: str) -> Optional[Dict]:
    """Mengambil versi RAB yang sudah disetujui (APPROVED)."""
    sql = "SELECT kode, nomor_versi FROM rab_version WHERE project_kode=? AND status='APPROVED' LIMIT 1"
    row = conn.execute(sql, (project_kode,)).fetchone()
    return dict(row) if row else None

def create_version(conn, kode: str, project_kode: str, nomor_versi: int, label: Optional[str], catatan: Optional[str], created_by: int, branch_id: int) -> str:
    """Membuat versi RAB baru."""
    sql = "INSERT INTO rab_version (kode, project_kode, nomor_versi, label, catatan, created_by, branch_id) VALUES (?,?,?,?,?,?,?) RETURNING kode"
    return conn.execute(sql, (kode, project_kode, nomor_versi, label, catatan, created_by, branch_id)).scalar()

def update_version_total(conn: sqlite3.Connection, version_kode: str, total_rab: int, updated_by: int) -> None:
    """Memperbarui total nilai nominal RAB pada suatu versi."""
    now = get_current_time_str()
    sql = "UPDATE rab_version SET total_rab=?, updated_at=?, updated_by=? WHERE kode=?"
    conn.execute(sql, (total_rab, now, updated_by, version_kode))

def approve_version(conn: sqlite3.Connection, version_kode: str, approved_by: int, catatan: Optional[str]) -> None:
    """Menyetujui versi RAB dan mencatat approver-nya."""
    now = get_current_time_str()
    sql = """
        UPDATE rab_version SET status='APPROVED', approved_by=?, approved_at=?, catatan=?, updated_at=?, updated_by=?
        WHERE kode=? AND status='DRAFT'
    """
    conn.execute(sql, (approved_by, now, catatan, now, approved_by, version_kode))
    if conn.rowcount != 1:
        raise ValueError("Version sudah APPROVED atau berubah status secara konkuren")

# --- FUNGSI FASE ---

def get_fase_by_version(conn: sqlite3.Connection, version_kode: str) -> List[Dict]:
    """Mengambil semua fase pekerjaan untuk versi RAB tertentu."""
    sql = "SELECT kode, version_kode, fase_master_id, nama, urutan, subtotal FROM rab_fase WHERE version_kode=? ORDER BY urutan"
    cursor = conn.execute(sql, (version_kode,))
    return [dict(r) for r in cursor.fetchall()]

def create_fase(conn, kode: str, version_kode: str, fase_master_id: Optional[int], nama: str, urutan: int, created_by: int, branch_id: int) -> str:
    """Menambah fase pekerjaan baru ke dalam versi RAB."""
    sql = """
        INSERT INTO rab_fase (kode, version_kode, fase_master_id, nama, urutan, created_by, branch_id)
        VALUES (?,?,?,?,?,?,?) RETURNING kode
    """
    return conn.execute(sql, (kode, version_kode, fase_master_id, nama, urutan, created_by, branch_id)).scalar()

def update_fase(conn: sqlite3.Connection, fase_kode: str, nama: str, urutan: int, updated_by: int) -> None:
    """Memperbarui metadata fase pekerjaan."""
    now = get_current_time_str()
    sql = "UPDATE rab_fase SET nama=?, urutan=?, updated_at=?, updated_by=? WHERE kode=?"
    conn.execute(sql, (nama, urutan, now, updated_by, fase_kode))

def update_fase_subtotal(conn: sqlite3.Connection, fase_kode: str, subtotal: int, updated_by: int) -> None:
    """Memperbarui subtotal nilai nominal fase."""
    now = get_current_time_str()
    sql = "UPDATE rab_fase SET subtotal=?, updated_at=?, updated_by=? WHERE kode=?"
    conn.execute(sql, (subtotal, now, updated_by, fase_kode))

def delete_fase(conn: sqlite3.Connection, fase_kode: str) -> None:
    """Menghapus fase pekerjaan (beserta seluruh kelompok dan item di dalamnya)."""
    sql = "DELETE FROM rab_fase WHERE kode=?"
    conn.execute(sql, (fase_kode,))

# --- FUNGSI KELOMPOK ---

def get_kelompok_by_fase(conn: sqlite3.Connection, fase_kode: str) -> List[Dict]:
    """Mengambil semua kelompok pekerjaan dalam suatu fase."""
    sql = "SELECT kode, fase_kode, kelompok_master_id, nama, urutan, subtotal FROM rab_kelompok WHERE fase_kode=? ORDER BY urutan"
    cursor = conn.execute(sql, (fase_kode,))
    return [dict(r) for r in cursor.fetchall()]

def create_kelompok(conn, kode: str, fase_kode: str, kelompok_master_id: Optional[int], nama: str, urutan: int, created_by: int, branch_id: int) -> str:
    """Menambah kelompok pekerjaan baru ke dalam fase."""
    sql = """
        INSERT INTO rab_kelompok (kode, fase_kode, kelompok_master_id, nama, urutan, created_by, branch_id)
        VALUES (?,?,?,?,?,?,?) RETURNING kode
    """
    return conn.execute(sql, (kode, fase_kode, kelompok_master_id, nama, urutan, created_by, branch_id)).scalar()

def update_kelompok(conn: sqlite3.Connection, kelompok_kode: str, nama: str, urutan: int, updated_by: int) -> None:
    """Memperbarui metadata kelompok pekerjaan."""
    now = get_current_time_str()
    sql = "UPDATE rab_kelompok SET nama=?, urutan=?, updated_at=?, updated_by=? WHERE kode=?"
    conn.execute(sql, (nama, urutan, now, updated_by, kelompok_kode))

def update_kelompok_subtotal(conn: sqlite3.Connection, kelompok_kode: str, subtotal: int, updated_by: int) -> None:
    """Memperbarui subtotal nilai nominal kelompok."""
    now = get_current_time_str()
    sql = "UPDATE rab_kelompok SET subtotal=?, updated_at=?, updated_by=? WHERE kode=?"
    conn.execute(sql, (subtotal, now, updated_by, kelompok_kode))

def delete_kelompok(conn: sqlite3.Connection, kelompok_kode: str) -> None:
    """Menghapus kelompok pekerjaan (beserta item di dalamnya)."""
    sql = "DELETE FROM rab_kelompok WHERE kode=?"
    conn.execute(sql, (kelompok_kode,))

# --- FUNGSI ITEM ---

def get_items_by_kelompok(conn: sqlite3.Connection, kelompok_kode: str) -> List[Dict]:
    """Mengambil semua item pekerjaan dalam suatu kelompok."""
    sql = """
        SELECT ri.kode, ri.kelompok_kode, ri.ahs_master_id, ri.uraian, ri.satuan_id, rs.kode as satuan_kode,
               ri.volume, ri.harga_satuan, ri.mode_biaya, ri.total_harga, ri.urutan, ri.keterangan
        FROM rab_item ri LEFT JOIN rab_satuan rs ON ri.satuan_id=rs.id
        WHERE ri.kelompok_kode=? ORDER BY ri.urutan
    """
    cursor = conn.execute(sql, (kelompok_kode,))
    return [dict(r) for r in cursor.fetchall()]

def get_item_by_kode(conn: sqlite3.Connection, item_kode: str) -> Optional[Dict]:
    """Mengambil detail data item pekerjaan berdasarkan ID (kode)."""
    sql = "SELECT ri.*, rs.kode as satuan_kode FROM rab_item ri LEFT JOIN rab_satuan rs ON ri.satuan_id=rs.id WHERE ri.kode=?"
    row = conn.execute(sql, (item_kode,)).fetchone()
    return dict(row) if row else None

def create_item(conn, kode: str, kelompok_kode: str, ahs_master_id: Optional[int], uraian: str, satuan_id: int, volume: float, harga_satuan: int, mode_biaya: str, total_harga: int, urutan: int, keterangan: Optional[str], created_by: int, branch_id: int) -> str:
    """Menambah item pekerjaan baru ke dalam kelompok."""
    sql = """
        INSERT INTO rab_item (kode, kelompok_kode, ahs_master_id, uraian, satuan_id, volume, harga_satuan, mode_biaya, total_harga, urutan, keterangan, created_by, branch_id)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING kode
    """
    return conn.execute(sql, (kode, kelompok_kode, ahs_master_id, uraian, satuan_id, volume, harga_satuan, mode_biaya, total_harga, urutan, keterangan, created_by, branch_id)).scalar()

def update_item(conn: sqlite3.Connection, item_kode: str, uraian: str, satuan_id: int, volume: float, harga_satuan: int, mode_biaya: str, total_harga: int, urutan: int, keterangan: Optional[str], updated_by: int) -> None:
    """Memperbarui data item pekerjaan."""
    now = get_current_time_str()
    sql = """
        UPDATE rab_item SET uraian=?, satuan_id=?, volume=?, harga_satuan=?, mode_biaya=?, total_harga=?, urutan=?, keterangan=?, updated_at=?, updated_by=? WHERE kode=?
    """
    conn.execute(sql, (uraian, satuan_id, volume, harga_satuan, mode_biaya, total_harga, urutan, keterangan, now, updated_by, item_kode))

def delete_item(conn: sqlite3.Connection, item_kode: str) -> None:
    """Menghapus item pekerjaan."""
    sql = "DELETE FROM rab_item WHERE kode=?"
    conn.execute(sql, (item_kode,))

# --- FUNGSI KOMPONEN ---

def get_komponen_by_item(conn: sqlite3.Connection, item_kode: str) -> List[Dict]:
    """Mengambil detail komponen biaya untuk suatu item pekerjaan."""
    sql = """
        SELECT rk.kode, rk.tipe, rk.uraian, rk.satuan_id, rs.kode as satuan_kode,
               rk.koefisien, rk.harga_satuan, rk.total, rk.keterangan, rk.source_worker_kode, rk.snapshot_rate, rk.is_overridden, rk.override_reason
        FROM rab_komponen rk LEFT JOIN rab_satuan rs ON rk.satuan_id=rs.id
        WHERE rk.item_kode=? ORDER BY rk.tipe, rk.uraian
    """
    cursor = conn.execute(sql, (item_kode,))
    return [dict(r) for r in cursor.fetchall()]

def get_all_kelompok_by_version(conn: sqlite3.Connection, version_kode: str) -> List[Dict]:
    """Batch read: ambil semua kelompok dalam satu versi RAB."""
    sql = """
        SELECT rk.kode, rk.fase_kode, rk.kelompok_master_id, rk.nama, rk.urutan, rk.subtotal
        FROM rab_kelompok rk
        JOIN rab_fase rf ON rf.kode = rk.fase_kode
        WHERE rf.version_kode = ?
        ORDER BY rk.urutan
    """
    return [dict(r) for r in conn.execute(sql, (version_kode,)).fetchall()]

def get_all_items_by_version(conn: sqlite3.Connection, version_kode: str) -> List[Dict]:
    """Batch read: ambil semua item pekerjaan dalam satu versi RAB."""
    sql = """
        SELECT ri.kode, ri.kelompok_kode, ri.ahs_master_id, ri.uraian, ri.satuan_id, rs.kode as satuan_kode,
               ri.volume, ri.harga_satuan, ri.mode_biaya, ri.total_harga, ri.urutan, ri.keterangan
        FROM rab_item ri
        JOIN rab_kelompok rk ON rk.kode = ri.kelompok_kode
        JOIN rab_fase rf ON rf.kode = rk.fase_kode
        LEFT JOIN rab_satuan rs ON ri.satuan_id = rs.id
        WHERE rf.version_kode = ?
        ORDER BY ri.urutan
    """
    return [dict(r) for r in conn.execute(sql, (version_kode,)).fetchall()]

def get_all_komponen_by_version(conn: sqlite3.Connection, version_kode: str) -> List[Dict]:
    """Batch read: ambil semua komponen biaya dalam satu versi RAB."""
    sql = """
        SELECT rkomp.kode, rkomp.item_kode, rkomp.tipe, rkomp.uraian, rkomp.satuan_id, rs.kode as satuan_kode,
               rkomp.koefisien, rkomp.harga_satuan, rkomp.total, rkomp.keterangan,
               rkomp.source_worker_kode, rkomp.snapshot_rate, rkomp.is_overridden, rkomp.override_reason
        FROM rab_komponen rkomp
        JOIN rab_item ri ON ri.kode = rkomp.item_kode
        JOIN rab_kelompok rk ON rk.kode = ri.kelompok_kode
        JOIN rab_fase rf ON rf.kode = rk.fase_kode
        LEFT JOIN rab_satuan rs ON rkomp.satuan_id = rs.id
        WHERE rf.version_kode = ?
        ORDER BY rkomp.tipe, rkomp.uraian
    """
    return [dict(r) for r in conn.execute(sql, (version_kode,)).fetchall()]

def create_komponen(conn, kode: str, item_kode: str, tipe: str, uraian: str, satuan_id: int, koefisien: float, harga_satuan: int, total: int, keterangan: Optional[str], created_by: int, branch_id: int, inv_item_kode: Optional[str] = None, source_worker_kode: Optional[str] = None) -> str:
    """Menambah komponen biaya detail ke dalam item pekerjaan."""
    sql = """
        INSERT INTO rab_komponen (kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, keterangan, created_by, branch_id, inv_item_kode, source_worker_kode)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING kode
    """
    return conn.execute(sql, (kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, keterangan, created_by, branch_id, inv_item_kode, source_worker_kode)).scalar()

def update_komponen(conn: sqlite3.Connection, komponen_kode: str, tipe: str, uraian: str, satuan_id: int, koefisien: float, harga_satuan: int, total: int, keterangan: Optional[str], updated_by: int, inv_item_kode: Optional[str] = None, source_worker_kode: Optional[str] = None) -> None:
    """Memperbarui data komponen biaya detail."""
    now = get_current_time_str()
    sql = """
        UPDATE rab_komponen SET tipe=?, uraian=?, satuan_id=?, koefisien=?, harga_satuan=?, total=?, keterangan=?, updated_at=?, updated_by=?, inv_item_kode=?, source_worker_kode=? WHERE kode=?
    """
    conn.execute(sql, (tipe, uraian, satuan_id, koefisien, harga_satuan, total, keterangan, now, updated_by, inv_item_kode, source_worker_kode, komponen_kode))

def delete_komponen(conn: sqlite3.Connection, komponen_kode: str) -> None:
    """Menghapus satu baris komponen biaya detail."""
    sql = "DELETE FROM rab_komponen WHERE kode=?"
    conn.execute(sql, (komponen_kode,))

# --- FUNGSI QUERY UNTUK RECALCULATION ---

def sum_subtotal_kelompok(conn: sqlite3.Connection, fase_kode: str) -> int:
    """Menjumlahkan subtotal dari seluruh kelompok dalam satu fase."""
    sql = "SELECT COALESCE(SUM(subtotal), 0) FROM rab_kelompok WHERE fase_kode=?"
    return int(conn.execute(sql, (fase_kode,)).scalar())

def sum_subtotal_fase(conn: sqlite3.Connection, version_kode: str) -> int:
    """Menjumlahkan subtotal dari seluruh fase dalam satu versi RAB."""
    sql = "SELECT COALESCE(SUM(subtotal), 0) FROM rab_fase WHERE version_kode=?"
    return int(conn.execute(sql, (version_kode,)).scalar())

def sum_total_item(conn: sqlite3.Connection, kelompok_kode: str) -> int:
    """Menjumlahkan total harga dari seluruh item dalam satu kelompok."""
    sql = "SELECT COALESCE(SUM(total_harga), 0) FROM rab_item WHERE kelompok_kode=?"
    return int(conn.execute(sql, (kelompok_kode,)).scalar())

def get_fase_kode_by_kelompok(conn: sqlite3.Connection, kelompok_kode: str) -> str:
    """Mendapatkan kode fase induk dari suatu kelompok."""
    sql = "SELECT fase_kode FROM rab_kelompok WHERE kode=?"
    return str(conn.execute(sql, (kelompok_kode,)).scalar())

def get_version_kode_by_fase(conn: sqlite3.Connection, fase_kode: str) -> str:
    """Mendapatkan kode versi induk dari suatu fase."""
    sql = "SELECT version_kode FROM rab_fase WHERE kode=?"
    return str(conn.execute(sql, (fase_kode,)).scalar())

def get_version_kode_by_item(conn: sqlite3.Connection, item_kode: str) -> Optional[str]:
    """Mendapatkan kode versi induk dari suatu item."""
    item = get_item_by_kode(conn, item_kode)
    if not item:
        return None
    fase_kode = get_fase_kode_by_kelompok(conn, item['kelompok_kode'])
    return get_version_kode_by_fase(conn, fase_kode)

def get_version_kode_by_komponen(conn: sqlite3.Connection, komponen_kode: str) -> Optional[str]:
    """Mendapatkan kode versi induk dari suatu komponen."""
    row = conn.execute("SELECT item_kode FROM rab_komponen WHERE kode=?", (komponen_kode,)).fetchone()
    if not row:
        return None
    item_kode = row['item_kode'] if isinstance(row, sqlite3.Row) or isinstance(row, dict) else row[0]
    return get_version_kode_by_item(conn, item_kode)



