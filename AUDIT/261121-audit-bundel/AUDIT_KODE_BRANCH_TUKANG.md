# AUDIT KODE NYATA (STRICT READ-ONLY) — JALUR `branch_id` TAMBAH & EDIT TUKANG
- **SHA256 DB Production (Sebelum):** `882B71683BAC5DF99C00F5AF5155F0F0DE68B2FAE49FB4209097511C7BFB7107`
- **SHA256 DB Production (Sesudah):** `882B71683BAC5DF99C00F5AF5155F0F0DE68B2FAE49FB4209097511C7BFB7107`
- **Integritas SHA256:** `IDENTIK 100%`

## BAGIAN 1: DUMP KODE REAL UTUH DARI DISK

### 1.1. `migrations/runner.py` — `CREATE TABLE` `workers` (Baris 940–987) & `personnel_tax_profiles` (Baris 2623–2643)
```sql
 940:     CREATE TABLE IF NOT EXISTS workers (
 941:         id                  INTEGER PRIMARY KEY AUTOINCREMENT,
 942:         kode                TEXT NOT NULL UNIQUE,
 943:         nama                TEXT NOT NULL,
 944:         keahlian            TEXT DEFAULT '',
 945:         no_ktp              TEXT DEFAULT '',
 946:         npwp                TEXT DEFAULT '',
 947:         npwp_ada            INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
 948:         no_telp             TEXT DEFAULT '',
 949:         alamat              TEXT DEFAULT '',
 950:         kota                TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
 951:         provinsi            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
 952:         kode_pos            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
 953:         tgl_lahir           TEXT DEFAULT NULL,
 954:         tgl_masuk           TEXT DEFAULT NULL,
 955:         tgl_keluar          TEXT DEFAULT NULL,
 956:         alasan_keluar       TEXT DEFAULT '',
 957:         status              TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
 958:         jenis_pegawai       TEXT NOT NULL DEFAULT 'Harian' CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap','Harian')),
 959:         status_ptkp         TEXT DEFAULT NULL,
 960:         ikut_bpjs_kes       INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
 961:         no_bpjs_kes         TEXT DEFAULT NULL,
 962:         ikut_bpjs_tk        INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
 963:         no_bpjs_tk          TEXT DEFAULT NULL,
 964:         kelas_risiko_jkk    TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
 965:         bank_nama           TEXT DEFAULT '',
 966:         bank_rekening       TEXT DEFAULT '',
 967:         bank_atas_nama      TEXT DEFAULT '',
 968:         upah_harian         INTEGER DEFAULT 0,
 969:         uang_makan_harian   INTEGER DEFAULT 0,
 970:         upah_lembur_jam     INTEGER DEFAULT 0,
 971:         foto_ktp            TEXT DEFAULT '',
 972:         nama_kontak_darurat TEXT DEFAULT '',
 973:         telp_kontak_darurat TEXT DEFAULT '',
 974:         is_active           INTEGER DEFAULT 1,
 975:         coa_beban_gaji_kode TEXT DEFAULT NULL,
 976:         coa_hutang_gaji_kode TEXT DEFAULT NULL,
 977:         coa_kasbon_kode     TEXT DEFAULT NULL,
 978:         anchor_1            TEXT DEFAULT NULL,
 979:         anchor_2            TEXT DEFAULT NULL,
 980:         kat_emp             TEXT DEFAULT 'WORKER',
 981:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
 982:         created_by          TEXT DEFAULT 'system',
 983:         updated_at          TEXT DEFAULT NULL,
 984:         updated_by          TEXT DEFAULT NULL,
 985:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
 986:         link_02 TEXT DEFAULT NULL
 987:     );

2623:     CREATE TABLE IF NOT EXISTS personnel_tax_profiles (
2624:         id               INTEGER PRIMARY KEY,
2625:         person_kode      TEXT NOT NULL,
2626:         kat_emp          TEXT NOT NULL CHECK(kat_emp IN ('EMPLOYEE','WORKER')),
2627:         skema_pemotongan TEXT NOT NULL CHECK(skema_pemotongan IN ('GROSS', 'NETT')),
2628:         npwp             TEXT DEFAULT '',
2629:         status_ptkp      TEXT NOT NULL,
2630:         berlaku_mulai    TEXT NOT NULL,
2631:         berlaku_sampai   TEXT DEFAULT NULL,
2632:         is_active        INTEGER DEFAULT 1,
2633:         branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2634:         anchor_1         TEXT DEFAULT NULL,
2635:         anchor_2         TEXT DEFAULT NULL,
2636:         created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
2637:         created_by       TEXT DEFAULT 'system',
2638:         updated_at       TEXT DEFAULT NULL,
2639:         updated_by       TEXT DEFAULT NULL,
2640:         link_01          TEXT DEFAULT NULL,
2641:         link_02          TEXT DEFAULT NULL,
2642:         UNIQUE(person_kode, berlaku_mulai)
2643:     );
```

### 1.2. `payroll/routes/payroll_api_router.py` — `WorkerBody` (Baris 33–109) & Endpoint Worker (Baris 480–497)
```python
  33: class WorkerBody(StrictBaseModel):
  34:     kode:                Optional[str]     = None
  35:     nama:                str
  36:     keahlian:            Optional[str]     = None
  37:     no_ktp:              Optional[str]     = None
  38:     npwp:                Optional[str]     = None
  39:     npwp_ada:            Optional[int]     = 0
  40:     no_telp:             Optional[str]     = None
  41:     alamat:              Optional[str]     = None
  42:     kota:                Optional[str]     = None
  43:     provinsi:            Optional[str]     = None
  44:     kode_pos:            Optional[str]     = None
  45:     tgl_lahir:           Optional[str]     = None
  46:     tgl_masuk:           Optional[str]     = None
  47:     tgl_keluar:          Optional[str]     = None
  48:     alasan_keluar:       Optional[str]     = None
  49:     status:              Optional[str]     = 'Aktif'
  50:     jenis_pegawai:       Optional[str]     = 'Harian'
  51:     skema_pemotongan:    Optional[str]     = 'GROSS'
  52:     status_ptkp:         Optional[str]     = None
  53:     ikut_bpjs_kes:       Optional[int]     = 0
  54:     no_bpjs_kes:         Optional[str]     = None
  55:     ikut_bpjs_tk:        Optional[int]     = 0
  56:     no_bpjs_tk:          Optional[str]     = None
  57:     bank_nama:           Optional[str]     = None
  58:     bank_rekening:       Optional[str]     = None
  59:     bank_atas_nama:      Optional[str]     = None
  60:     upah_harian:         Optional[Decimal] = from_sen(0)
  61:     uang_makan_harian:   Optional[Decimal] = from_sen(0)
  62:     upah_lembur_jam:     Optional[Decimal] = from_sen(0)
  63:     kelas_risiko_jkk:    Optional[str]     = '4'
  64:     coa_beban_gaji_kode: Optional[str]     = None
  65:     coa_hutang_gaji_kode: Optional[str]    = None
  66:     coa_kasbon_kode:     Optional[str]     = None
  67:     anchor_1:            Optional[str]     = None
  68:     anchor_2:            Optional[str]     = None
  69:     kat_emp:             Optional[str]     = 'WORKER'
  70:     nama_kontak_darurat: Optional[str]     = None
  71:     telp_kontak_darurat: Optional[str]     = None
  72:     foto_ktp:            Optional[str]     = None
  73: 
  74: 
  75:     @field_validator('kode', 'nama', 'keahlian', mode='before')
  76:     @classmethod
  77:     def sanitize_strings(cls, v):
  78:         return v.strip().upper() if isinstance(v, str) else v
  79: 
  80:     @field_validator('tgl_lahir', 'tgl_masuk', 'tgl_keluar', 'status_ptkp', 'no_bpjs_kes', 'no_bpjs_tk', mode='before')
  81:     @classmethod
  82:     def empty_str_to_none(cls, v):
  83:         if v == '':
  84:             return None
  85:         return v
  86: 
  87:     @field_validator('upah_harian', 'uang_makan_harian', 'upah_lembur_jam', mode='after')
  88:     @classmethod
  89:     def prevent_negative_money(cls, v):
  90:         if v is not None and v < 0:
  91:             raise ValueError("Nilai uang tidak boleh negatif")
  92:         return v
  93: 
  94:     # [OVERRIDE FROZEN FUNCTION: WorkerBody.normalize_ptkp — T-04 K-07]
  95:     @field_validator('status_ptkp', mode='after')
  96:     @classmethod
  97:     def normalize_ptkp(cls, v):
  98:         clean = str(v).strip() if v is not None else ""
  99:         return clean or None
 100: 
 101:     @model_validator(mode='after')
 102:     def validate_npwp_or_fallback_nik(self):
 103:         if self.npwp_ada == 1:
 104:             if not self.npwp or self.npwp.strip() == "":
 105:                 if self.no_ktp and self.no_ktp.strip() != "":
 106:                     self.npwp = self.no_ktp
 107:                 else:
 108:                     raise ValueError("Pekerja ditandai memiliki NPWP, namun kolom NPWP kosong. Harap isi NPWP atau No KTP (sebagai pengenal DJP).")
 109:         return self

 480: def get_worker(kode: str):
 481:     with db() as c: return worker_svc.WorkerService.get_worker(c, kode)
 482: 
 483: @router.post("/workers")
 484: def post_worker(b: WorkerBody):
 485:     with db() as c: return worker_svc.WorkerService.post_worker(c, b)
 486: 
 487: @router.put("/workers/{kode}")
 488: def put_worker(kode: str, b: WorkerBody):
 489:     with db() as c: return worker_svc.WorkerService.put_worker(c, kode, b)
 490: 
 491: @router.patch("/workers/{kode}/foto")
 492: def update_worker_foto(kode: str, foto: FotoBody):
 493:     with db() as c: return worker_svc.WorkerService.update_worker_foto(c, kode, foto.foto_ktp)
 494: 
 495: @router.delete("/workers/{kode}")
 496: def deactivate_worker(kode: str):
 497:     with db() as c: return worker_svc.WorkerService.deactivate_worker(c, kode)
```

### 1.3. `payroll/services/worker_service.py` (Utuh Baris 1–40)
```python
   1: from payroll.repositories.worker_repo import WorkerRepository
   2: from payroll.core.validation import validate_nik, validate_ptkp_for_entity
   3: from fastapi import HTTPException
   4: 
   5: class WorkerService:
   6:     @staticmethod
   7:     def get_workers(c, keahlian: str = None, active_only: int = 1):
   8:         return WorkerRepository.get_all(c, keahlian, active_only)
   9: 
  10:     @staticmethod
  11:     def get_keahlian_list(c):
  12:         return WorkerRepository.get_keahlian_list(c)
  13: 
  14:     @staticmethod
  15:     def get_worker(c, kode: str):
  16:         return WorkerRepository.get_by_kode(c, kode)
  17: 
  18:     @staticmethod
  19:     def post_worker(c, b):
  20:         validate_nik(b.no_ktp, "NIK Tukang")
  21:         b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
  22:         return WorkerRepository.create(c, b)
  23: 
  24:     @staticmethod
  25:     def put_worker(c, kode: str, b):
  26:         validate_nik(b.no_ktp, "NIK Tukang")
  27:         b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
  28:         return WorkerRepository.update(c, kode, b)
  29: 
  30:     @staticmethod
  31:     def update_worker_foto(c, kode: str, foto_path: str):
  32:         return WorkerRepository.update_foto(c, kode, foto_path)
  33: 
  34:     @staticmethod
  35:     def deactivate_worker(c, kode: str):
  36:         # Ada logika bisnis pengecekan sebelum "hapus"
  37:         worker = WorkerRepository.get_by_kode(c, kode)
  38:         if WorkerRepository.is_active_mandor(c, worker['kode']):
  39:             raise HTTPException(400, "Tukang masih aktif sebagai Mandor. Pindahkan mandor grup sebelum menonaktifkan.")
  40:         return WorkerRepository.deactivate(c, kode)
```

### 1.4. `payroll/repositories/worker_repo.py` (Utuh Baris 1–270)
```python
   1: from core.time_helper import get_current_time_str, get_current_date_str
   2: # =======================================================================
   3: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
   4: # This file is physically locked. Editing will cause Permission Denied.
   5: # =======================================================================
   6: import logging
   7: from payroll.utils.response_helpers import row, rows
   8: from core.numbering import generate_kode, validate_kode_format
   9: from core.money import to_sen, from_sen
  10: from fastapi import HTTPException
  11: from datetime import datetime
  12: from core.audit_service import write_audit
  13: 
  14: 
  15: _log = logging.getLogger(__name__)
  16: 
  17: class WorkerRepository:
  18:     @staticmethod
  19:     def get_all(c, keahlian=None, active_only=1):
  20:         q = """
  21:             SELECT w.kode, w.nama, w.keahlian, w.status, w.upah_harian, w.upah_lembur_jam, w.uang_makan_harian, w.is_active,
  22:                 (SELECT GROUP_CONCAT(lg.nama, ', ')
  23:                  FROM labor_members lm
  24:                  JOIN labor_groups lg ON lg.id = lm.group_id
  25:                  WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_nama,
  26:                 (SELECT GROUP_CONCAT(lg.kode, ', ')
  27:                  FROM labor_members lm
  28:                  JOIN labor_groups lg ON lg.id = lm.group_id
  29:                  WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_kodes,
  30:                 COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
  31:             FROM workers w
  32:             LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
  33:         """
  34:         p, cond = [], []
  35:         if active_only: cond.append("w.is_active=1")
  36:         if keahlian:    cond.append("w.keahlian=?"); p.append(keahlian)
  37:         if cond: q += " WHERE " + " AND ".join(cond)
  38:         q += " ORDER BY w.nama"
  39:         res = rows(c.execute(q, p).fetchall())
  40:         for r in res:
  41:             r['upah_harian'] = from_sen(r['upah_harian'] or 0)
  42:             r['upah_lembur_jam'] = from_sen(r['upah_lembur_jam'] or 0)
  43:             r['uang_makan_harian'] = from_sen(r['uang_makan_harian'] or 0)
  44:         return res
  45: 
  46:     @staticmethod
  47:     def get_worker_groups(c, worker_kode):
  48:         return rows(c.execute(
  49:             "SELECT lg.kode, lg.nama, (CASE WHEN lm.jabatan = 'Mandor' THEN 1 ELSE 0 END) as is_mandor FROM labor_members lm "
  50:             "JOIN labor_groups lg ON lg.id=lm.group_id "
  51:             "WHERE lm.worker_kode=? AND lm.is_active=1 AND lg.is_active=1", (worker_kode,)
  52:         ).fetchall())
  53: 
  54:     @staticmethod
  55:     def get_keahlian_list(c):
  56:         return [r['keahlian'] for r in c.execute(
  57:             "SELECT DISTINCT keahlian FROM workers WHERE keahlian!='' ORDER BY keahlian"
  58:         ).fetchall()]
  59: 
  60:     @staticmethod
  61:     def get_by_kode(c, worker_kode):
  62:         w = row(c.execute("""
  63:             SELECT w.*, COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
  64:             FROM workers w
  65:             LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
  66:             WHERE w.kode=?
  67:         """, (worker_kode,)).fetchone())
  68:         if not w: raise HTTPException(404, f"Tukang dengan kode {worker_kode} tidak ditemukan")
  69:         w['upah_harian'] = from_sen(w['upah_harian'] or 0)
  70:         w['uang_makan_harian'] = from_sen(w['uang_makan_harian'] or 0)
  71:         w['upah_lembur_jam'] = from_sen(w['upah_lembur_jam'] or 0)
  72:         return w
  73: 
  74:     @staticmethod
  75:     def create(c, b):
  76:         from core.settings import get_current_branch_id
  77:         kode = b.kode if b.kode else generate_kode(c, 'worker', b.nama)
  78:         if b.kode and not validate_kode_format(c, 'worker', b.kode):
  79:             raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
  80:         branch_id = get_current_branch_id(c)
  81:         try:
  82:             # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
  83:             c.execute(
  84:                 """
  85:                 INSERT INTO workers (
  86:                     kode, nama, keahlian, no_ktp, npwp, npwp_ada, no_telp,
  87:                     alamat, kota, provinsi, kode_pos, tgl_lahir, tgl_masuk,
  88:                     tgl_keluar, alasan_keluar, status, jenis_pegawai, status_ptkp,
  89:                     ikut_bpjs_kes, no_bpjs_kes, ikut_bpjs_tk, no_bpjs_tk,
  90:                     bank_nama, bank_rekening, bank_atas_nama, upah_harian,
  91:                     uang_makan_harian, upah_lembur_jam, nama_kontak_darurat, telp_kontak_darurat,
  92:                     foto_ktp, coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode, anchor_1, anchor_2, kat_emp, kelas_risiko_jkk, branch_id
  93:                 ) VALUES (
  94:                     ?, ?, ?, ?, ?, ?, ?,
  95:                     ?, ?, ?, ?, ?, ?,
  96:                     ?, ?, ?, ?, ?,
  97:                     ?, ?, ?, ?,
  98:                     ?, ?, ?,
  99:                     ?, ?, ?,
 100:                     ?, ?, ?,
 101:                     ?, ?, ?, ?, ?, ?, ?, ?
 102:                 )
 103:                 """,
 104:                 (kode, b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
 105:                  b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
 106:                  b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
 107:                  b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
 108:                  b.bank_nama, b.bank_rekening, b.bank_atas_nama,
 109:                  to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam),
 110:                  b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp,
 111:                  b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, 'WORKER', b.kelas_risiko_jkk, branch_id)
 112:             )
 113:         except c.integrity_error():
 114:             raise HTTPException(400, f"Kode tukang '{kode}' sudah ada")
 115:         except Exception as e:
 116:             _log.error(f"Unhandled exception saat insert worker kode={kode}", exc_info=True)
 117:             raise HTTPException(500, f"Gagal menyimpan data tukang: {e}")
 118: 
 119:         # [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
 120:         now = get_current_time_str()
 121:         upd = c.execute(
 122:             """
 123:             UPDATE personnel_tax_profiles
 124:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
 125:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
 126:             """,
 127:             {
 128:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
 129:                 "npwp": b.npwp or "",
 130:                 "ptkp": (b.status_ptkp or "").strip() or "-",
 131:                 "branch_id": branch_id,
 132:                 "now": now,
 133:                 "person_kode": kode,
 134:                 "kat_emp": "WORKER"
 135:             }
 136:         ).rowcount
 137: 
 138:         if upd == 0:
 139:             c.execute(
 140:                 """
 141:                 INSERT INTO personnel_tax_profiles
 142:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
 143:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
 144:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
 145:                     kat_emp=excluded.kat_emp,
 146:                     skema_pemotongan=excluded.skema_pemotongan,
 147:                     npwp=excluded.npwp,
 148:                     status_ptkp=excluded.status_ptkp,
 149:                     is_active=1,
 150:                     branch_id=excluded.branch_id,
 151:                     updated_at=CURRENT_TIMESTAMP
 152:                 """,
 153:                 {
 154:                     "person_kode": kode,
 155:                     "kat_emp": "WORKER",
 156:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
 157:                     "npwp": b.npwp or "",
 158:                     "ptkp": (b.status_ptkp or "").strip() or "-",
 159:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
 160:                     "branch_id": branch_id
 161:                 }
 162:             )
 163: 
 164:         return {"ok": True, "kode": kode}
 165: 
 166:     # [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
 167:     @staticmethod
 168:     def update(c, kode, b):
 169:         from core.settings import get_current_branch_id
 170:         existing = c.execute("SELECT * FROM workers WHERE kode=?", (kode,)).fetchone()
 171:         old_data = dict(existing) if existing else None
 172:         target_branch_id = int(existing["branch_id"]) if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c)
 173:         now = get_current_time_str()
 174:         # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
 175:         c.execute(
 176:             """
 177:             UPDATE workers SET
 178:                 nama=?, keahlian=?, no_ktp=?, npwp=?, npwp_ada=?, no_telp=?,
 179:                 alamat=?, kota=?, provinsi=?, kode_pos=?, tgl_lahir=?, tgl_masuk=?,
 180:                 tgl_keluar=?, alasan_keluar=?, status=?, jenis_pegawai=?, status_ptkp=?,
 181:                 ikut_bpjs_kes=?, no_bpjs_kes=?, ikut_bpjs_tk=?, no_bpjs_tk=?,
 182:                 bank_nama=?, bank_rekening=?, bank_atas_nama=?, upah_harian=?,
 183:                 uang_makan_harian=?, upah_lembur_jam=?, nama_kontak_darurat=?, telp_kontak_darurat=?,
 184:                 foto_ktp=?, coa_beban_gaji_kode=?, coa_hutang_gaji_kode=?, coa_kasbon_kode=?, anchor_1=?, anchor_2=?, updated_at=?, kelas_risiko_jkk=?
 185:             WHERE kode=?
 186:             """,
 187:             (b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
 188:              b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
 189:              b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
 190:              b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
 191:              b.bank_nama, b.bank_rekening, b.bank_atas_nama,
 192:              to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam),
 193:              b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp,
 194:              b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, now, b.kelas_risiko_jkk, kode)
 195:         )
 196: 
 197:         new_data = {
 198:             "nama": b.nama, "keahlian": b.keahlian, "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada,
 199:             "no_telp": b.no_telp, "alamat": b.alamat, "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
 200:             "tgl_lahir": b.tgl_lahir, "tgl_masuk": b.tgl_masuk, "tgl_keluar": b.tgl_keluar, "alasan_keluar": b.alasan_keluar,
 201:             "status": b.status, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
 202:             "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes, "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
 203:             "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
 204:             "upah_harian": to_sen(b.upah_harian), "uang_makan_harian": to_sen(b.uang_makan_harian), "upah_lembur_jam": to_sen(b.upah_lembur_jam),
 205:             "nama_kontak_darurat": b.nama_kontak_darurat, "telp_kontak_darurat": b.telp_kontak_darurat, "foto_ktp": b.foto_ktp,
 206:             "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode, "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
 207:             "kelas_risiko_jkk": b.kelas_risiko_jkk
 208:         }
 209:         write_audit(c, 'workers', kode, 'UPDATE', old_data, new_data)
 210: 
 211:         mulai_date = getattr(b, "tgl_masuk", None) or now[:10]
 212:         upd = c.execute(
 213:             """
 214:             UPDATE personnel_tax_profiles
 215:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
 216:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
 217:             """,
 218:             {
 219:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
 220:                 "npwp": b.npwp or "",
 221:                 "ptkp": (b.status_ptkp or "").strip() or "-",
 222:                 "branch_id": target_branch_id,
 223:                 "now": now,
 224:                 "person_kode": kode,
 225:                 "kat_emp": "WORKER"
 226:             }
 227:         ).rowcount
 228: 
 229:         if upd == 0:
 230:             c.execute(
 231:                 """
 232:                 INSERT INTO personnel_tax_profiles
 233:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
 234:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
 235:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
 236:                     kat_emp=excluded.kat_emp,
 237:                     skema_pemotongan=excluded.skema_pemotongan,
 238:                     npwp=excluded.npwp,
 239:                     status_ptkp=excluded.status_ptkp,
 240:                     is_active=1,
 241:                     branch_id=excluded.branch_id,
 242:                     updated_at=CURRENT_TIMESTAMP
 243:                 """,
 244:                 {
 245:                     "person_kode": kode,
 246:                     "kat_emp": "WORKER",
 247:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
 248:                     "npwp": b.npwp or "",
 249:                     "ptkp": (b.status_ptkp or "").strip() or "-",
 250:                     "mulai": mulai_date,
 251:                     "branch_id": target_branch_id
 252:                 }
 253:             )
 254: 
 255:         return {"ok": True}
 256: 
 257:     @staticmethod
 258:     def update_foto(c, kode, foto_path):
 259:         c.execute("UPDATE workers SET foto_ktp=? WHERE kode=?", (foto_path, kode))
 260:         return {"ok": True}
 261: 
 262:     @staticmethod
 263:     def deactivate(c, kode):
 264:         c.execute("UPDATE workers SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
 265:         write_audit(c, 'workers', kode, 'UPDATE', {"is_active": 1, "status": "Aktif"}, {"is_active": 0, "status": "Non-Aktif"})
 266:         return {"ok": True}
 267: 
 268:     @staticmethod
 269:     def is_active_mandor(c, worker_kode):
 270:         return c.execute("SELECT id FROM labor_groups WHERE mandor_worker_kode=? AND is_active=1", (worker_kode,)).fetchone() is not None
```

### 1.5. `payroll/repositories/employee_repo.py` — `create` & `update` (Baris 36–254)
```python
  36:     @staticmethod
  37:     def create(c, b):
  38:         from core.settings import get_current_branch_id
  39:         kode = b.kode if b.kode else generate_kode(c, 'employee', b.nama)
  40:         if b.kode and not validate_kode_format(c, 'employee', b.kode):
  41:             raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
  42:         branch_id = get_current_branch_id(c)
  43:         try:
  44:             # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
  45:             c.execute(
  46:                 """
  47:                 INSERT INTO employees (
  48:                     kode, nama, jabatan, divisi, no_ktp, npwp, npwp_ada, no_telp,
  49:                     kontak_darurat_nama, kontak_darurat_telp, golongan_darah, email,
  50:                     alamat, kota, provinsi, kode_pos, foto_ktp, jenis_pegawai,
  51:                     status_ptkp, gaji_pokok, tunj_jabatan_standar, tunj_transport_standar,
  52:                     tunj_makan_standar, tgl_masuk, tgl_lahir, tgl_keluar, alasan_keluar,
  53:                     status, ikut_bpjs_kes, no_bpjs_kes, ikut_bpjs_tk, no_bpjs_tk,
  54:                     bank_nama, bank_rekening, bank_atas_nama, coa_beban_gaji_kode,
  55:                     coa_hutang_gaji_kode, coa_kasbon_kode, anchor_1, anchor_2, kat_emp, kelas_risiko_jkk, branch_id
  56:                 ) VALUES (
  57:                     :kode, :nama, :jabatan, :divisi, :no_ktp, :npwp, :npwp_ada, :no_telp,
  58:                     :kontak_darurat_nama, :kontak_darurat_telp, :golongan_darah, :email,
  59:                     :alamat, :kota, :provinsi, :kode_pos, :foto_ktp, :jenis_pegawai,
  60:                     :status_ptkp, :gaji_pokok, :tunj_jabatan_standar, :tunj_transport_standar,
  61:                     :tunj_makan_standar, :tgl_masuk, :tgl_lahir, :tgl_keluar, :alasan_keluar,
  62:                     :status, :ikut_bpjs_kes, :no_bpjs_kes, :ikut_bpjs_tk, :no_bpjs_tk,
  63:                     :bank_nama, :bank_rekening, :bank_atas_nama, :coa_beban_gaji_kode,
  64:                     :coa_hutang_gaji_kode, :coa_kasbon_kode, :anchor_1, :anchor_2, :kat_emp, :kelas_risiko_jkk, :branch_id
  65:                 )
  66:                 """,
  67:                 {
  68:                     "kode": kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
  69:                     "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
  70:                     "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
  71:                     "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
  72:                     "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
  73:                     "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
  74:                     "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
  75:                     "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
  76:                     "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
  77:                     "alasan_keluar": b.alasan_keluar, "status": b.status,
  78:                     "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
  79:                     "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
  80:                     "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
  81:                     "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
  82:                     "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
  83:                     "kat_emp": 'EMPLOYEE', "kelas_risiko_jkk": b.kelas_risiko_jkk, "branch_id": branch_id
  84:                 }
  85:             )
  86:         except c.integrity_error():
  87:             raise HTTPException(400, f"Kode karyawan '{kode}' sudah ada")
  88:         except Exception as e:
  89:             _log.error(f"Unhandled exception saat insert employee kode={kode}", exc_info=True)
  90:             raise HTTPException(500, f"Gagal menyimpan data karyawan: {e}")
  91: 
  92:         # [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
  93:         now = get_current_time_str()
  94:         upd = c.execute(
  95:             """
  96:             UPDATE personnel_tax_profiles
  97:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
  98:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
  99:             """,
 100:             {
 101:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
 102:                 "npwp": b.npwp or "",
 103:                 "ptkp": (b.status_ptkp or "").strip() or "-",
 104:                 "branch_id": branch_id,
 105:                 "now": now,
 106:                 "person_kode": kode,
 107:                 "kat_emp": "EMPLOYEE"
 108:             }
 109:         ).rowcount
 110: 
 111:         if upd == 0:
 112:             c.execute(
 113:                 """
 114:                 INSERT INTO personnel_tax_profiles
 115:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
 116:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
 117:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
 118:                     kat_emp=excluded.kat_emp,
 119:                     skema_pemotongan=excluded.skema_pemotongan,
 120:                     npwp=excluded.npwp,
 121:                     status_ptkp=excluded.status_ptkp,
 122:                     is_active=1,
 123:                     branch_id=excluded.branch_id,
 124:                     updated_at=CURRENT_TIMESTAMP
 125:                 """,
 126:                 {
 127:                     "person_kode": kode,
 128:                     "kat_emp": "EMPLOYEE",
 129:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
 130:                     "npwp": b.npwp or "",
 131:                     "ptkp": (b.status_ptkp or "").strip() or "-",
 132:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
 133:                     "branch_id": branch_id
 134:                 }
 135:             )
 136: 
 137:         return {"ok": True, "kode": kode}
 138: 
 139:     # [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
 140:     @staticmethod
 141:     def update(c, kode, b):
 142:         from core.settings import get_current_branch_id
 143:         # Fetch existing state for audit trail
 144:         existing = c.execute("SELECT kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,kontak_darurat_nama,kontak_darurat_telp,golongan_darah,email,alamat,kota,provinsi,kode_pos,foto_ktp,jenis_pegawai,status_ptkp,gaji_pokok,tunj_jabatan_standar,tunj_transport_standar,tunj_makan_standar,tgl_masuk,tgl_lahir,tgl_keluar,alasan_keluar,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,kelas_risiko_jkk,branch_id FROM employees WHERE kode=?", (kode,)).fetchone()
 145:         old_data = dict(existing) if existing else None
 146:         target_branch_id = int(existing["branch_id"]) if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c)
 147: 
 148:         new_kode = b.kode if b.kode else kode
 149:         now = get_current_time_str()
 150: 
 151:         # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
 152:         c.execute(
 153:             """
 154:             UPDATE employees SET
 155:                 kode=:new_kode, nama=:nama, jabatan=:jabatan, divisi=:divisi,
 156:                 no_ktp=:no_ktp, npwp=:npwp, npwp_ada=:npwp_ada, no_telp=:no_telp,
 157:                 kontak_darurat_nama=:kontak_darurat_nama, kontak_darurat_telp=:kontak_darurat_telp,
 158:                 golongan_darah=:golongan_darah, email=:email, alamat=:alamat, kota=:kota,
 159:                 provinsi=:provinsi, kode_pos=:kode_pos, foto_ktp=:foto_ktp,
 160:                 jenis_pegawai=:jenis_pegawai, status_ptkp=:status_ptkp, gaji_pokok=:gaji_pokok,
 161:                 tunj_jabatan_standar=:tunj_jabatan_standar, tunj_transport_standar=:tunj_transport_standar,
 162:                 tunj_makan_standar=:tunj_makan_standar, tgl_masuk=:tgl_masuk, tgl_lahir=:tgl_lahir,
 163:                 tgl_keluar=:tgl_keluar, alasan_keluar=:alasan_keluar, status=:status,
 164:                 ikut_bpjs_kes=:ikut_bpjs_kes, no_bpjs_kes=:no_bpjs_kes, ikut_bpjs_tk=:ikut_bpjs_tk,
 165:                 no_bpjs_tk=:no_bpjs_tk, bank_nama=:bank_nama, bank_rekening=:bank_rekening,
 166:                 bank_atas_nama=:bank_atas_nama, coa_beban_gaji_kode=:coa_beban_gaji_kode,
 167:                 coa_hutang_gaji_kode=:coa_hutang_gaji_kode, coa_kasbon_kode=:coa_kasbon_kode,
 168:                 anchor_1=:anchor_1, anchor_2=:anchor_2, updated_at=:updated_at,
 169:                 kelas_risiko_jkk=:kelas_risiko_jkk
 170:             WHERE kode=:old_kode
 171:             """,
 172:             {
 173:                 "new_kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
 174:                 "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
 175:                 "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
 176:                 "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
 177:                 "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
 178:                 "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
 179:                 "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
 180:                 "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
 181:                 "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
 182:                 "alasan_keluar": b.alasan_keluar, "status": b.status,
 183:                 "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
 184:                 "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
 185:                 "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
 186:                 "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
 187:                 "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
 188:                 "updated_at": now, "old_kode": kode, "kelas_risiko_jkk": b.kelas_risiko_jkk
 189:             }
 190:         )
 191: 
 192:         new_data = {
 193:             "kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
 194:             "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
 195:             "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
 196:             "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
 197:             "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, "foto_ktp": b.foto_ktp,
 198:             "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
 199:             "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
 200:             "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
 201:             "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
 202:             "alasan_keluar": b.alasan_keluar, "status": b.status,
 203:             "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
 204:             "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
 205:             "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
 206:             "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
 207:             "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
 208:             "kelas_risiko_jkk": b.kelas_risiko_jkk
 209:         }
 210:         write_audit(c, 'employees', kode, 'UPDATE', old_data, new_data)
 211: 
 212:         upd = c.execute(
 213:             """
 214:             UPDATE personnel_tax_profiles
 215:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
 216:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
 217:             """,
 218:             {
 219:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
 220:                 "npwp": b.npwp or "",
 221:                 "ptkp": (b.status_ptkp or "").strip() or "-",
 222:                 "branch_id": target_branch_id,
 223:                 "now": now,
 224:                 "person_kode": new_kode,
 225:                 "kat_emp": "EMPLOYEE"
 226:             }
 227:         ).rowcount
 228: 
 229:         if upd == 0:
 230:             c.execute(
 231:                 """
 232:                 INSERT INTO personnel_tax_profiles
 233:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
 234:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
 235:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
 236:                     kat_emp=excluded.kat_emp,
 237:                     skema_pemotongan=excluded.skema_pemotongan,
 238:                     npwp=excluded.npwp,
 239:                     status_ptkp=excluded.status_ptkp,
 240:                     is_active=1,
 241:                     branch_id=excluded.branch_id,
 242:                     updated_at=CURRENT_TIMESTAMP
 243:                 """,
 244:                 {
 245:                     "person_kode": new_kode,
 246:                     "kat_emp": "EMPLOYEE",
 247:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
 248:                     "npwp": b.npwp or "",
 249:                     "ptkp": (b.status_ptkp or "").strip() or "-",
 250:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
 251:                     "branch_id": target_branch_id
 252:                 }
 253:             )
 254: 
```

### 1.6. `routes/import_routes.py` — `_sync_imported_tax_profile` (Baris 112–142) & `import_tukang` (Baris 229–350)
```python
 112: def _sync_imported_tax_profile(
 113:     c,
 114:     *,
 115:     person_kode: str,
 116:     kat_emp: str,
 117:     npwp: str,
 118:     status_ptkp: str | None,
 119:     berlaku_mulai: str,
 120:     branch_id: int,
 121:     now: str,
 122: ) -> None:
 123:     ptp_ptkp = status_ptkp if status_ptkp else "-"
 124:     upd = c.execute(
 125:         "UPDATE personnel_tax_profiles "
 126:         "SET npwp = ?, status_ptkp = ?, branch_id = ?, updated_at = ?, updated_by = ? "
 127:         "WHERE person_kode = ? AND kat_emp = ? AND is_active = 1",
 128:         (npwp, ptp_ptkp, branch_id, now, "import-excel", person_kode, kat_emp),
 129:     )
 130:     if upd.rowcount == 0:
 131:         c.execute(
 132:             "INSERT INTO personnel_tax_profiles "
 133:             "(person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id, created_at, created_by) "
 134:             "VALUES (?, ?, 'GROSS', ?, ?, ?, 1, ?, ?, 'import-excel') "
 135:             "ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET "
 136:             "kat_emp = excluded.kat_emp, npwp = excluded.npwp, status_ptkp = excluded.status_ptkp, "
 137:             "is_active = 1, branch_id = excluded.branch_id, updated_at = excluded.created_at, updated_by = excluded.created_by",
 138:             (person_kode, kat_emp, npwp, ptp_ptkp, berlaku_mulai, branch_id, now),
 139:         )
 140: 
 141: 
 142: @router.post("/karyawan")

 229: async def import_tukang(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
 230:     if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
 231:         raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
 232:     check_openpyxl()
 233:     content = await file.read()
 234:     try:
 235:         wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
 236:     except Exception as e:
 237:         _log.error("Unhandled exception", exc_info=True)
 238:         raise HTTPException(400, f"File tidak valid: {e}")
 239:     results = {"imported": 0, "skipped": 0, "errors": []}
 240:     with db() as c:
 241:         # ==============================================================================
 242:         # [CONSOLIDATED TO core.settings.assert_head_branch]
 243:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 244:         # current_branch = get_current_branch_id(c)
 245:         # if current_branch != get_head_branch_id(c):
 246:         #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
 247:         # ==============================================================================
 248:         current_branch = assert_head_branch(c, "Master Data")
 249: 
 250:         group_map = {r['kode']: r['id'] for r in c.execute(
 251:             "SELECT kode,id FROM labor_groups WHERE is_active=1"
 252:         ).fetchall()}
 253:         for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
 254:             if not r or not r[0] or not r[1]: continue
 255:             gkode = str(r[0]).strip(); nama = str(r[1]).strip()
 256:             jabatan = str(r[2] or 'Tukang').strip()
 257:             if gkode not in group_map:
 258:                 results["skipped"] += 1
 259:                 results["errors"].append(f"Baris {i}: Grup '{gkode}' tidak ditemukan"); continue
 260:             if jabatan not in ('Mandor','Tukang','Kenek'): jabatan = 'Tukang'
 261:             try:
 262:                 no_ktp = str(r[3] or '').strip()
 263:                 existing = c.execute(
 264:                     "SELECT id FROM labor_members WHERE group_id=? AND LOWER(nama)=LOWER(?) AND is_active=1",
 265:                     (group_map[gkode], nama)
 266:                 ).fetchone()
 267:                 if existing:
 268:                     results["skipped"] += 1
 269:                     results["errors"].append(f"Baris {i}: '{nama}' di grup '{gkode}' sudah ada, dilewati"); continue
 270:                 now = get_current_time_str()
 271:                 npwp_val = str(r[4] or '').strip()
 272:                 npwp_ada_val = 1 if npwp_val else 0
 273:                 has_ptkp_col = len(r) > 12
 274:                 raw_ptkp = str(r[12] or '').strip() if has_ptkp_col else ''
 275:                 clean_ptkp = validate_ptkp_for_entity(c, raw_ptkp)
 276: 
 277:                 worker_kode = None
 278:                 existing_worker_ptkp = None
 279:                 if no_ktp:
 280:                     found = c.execute("SELECT kode, status_ptkp FROM workers WHERE no_ktp=? LIMIT 1", (no_ktp,)).fetchone()
 281:                     if found:
 282:                         worker_kode = found["kode"]
 283:                         existing_worker_ptkp = found["status_ptkp"]
 284: 
 285:                 if not worker_kode:
 286:                     worker_kode = generate_kode(c, 'worker', nama)
 287:                     final_worker_ptkp = clean_ptkp
 288:                     c.execute(
 289:                         "INSERT INTO workers(kode,nama,keahlian,no_ktp,npwp,npwp_ada,no_telp,alamat,tgl_lahir,"
 290:                         "status,jenis_pegawai,status_ptkp,ikut_bpjs_kes,ikut_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,is_active,"
 291:                         "created_at,created_by,updated_at,updated_by,branch_id) "
 292:                         "VALUES(?,?,?,?,?,?,?,?,?,'Aktif','Harian',?,0,0,?,?,?,1,?,?,?,?,?)",
 293:                         (worker_kode, nama, jabatan.upper(), no_ktp, npwp_val, npwp_ada_val,
 294:                          str(r[5] or '').strip(), str(r[6] or '').strip(), str(r[7] or '').strip(),
 295:                          final_worker_ptkp,
 296:                          str(r[8] or '').strip(), str(r[9] or '').strip(),
 297:                          str(r[11] or '').strip() if len(r) > 11 else '',
 298:                          now, "import-excel", now, "import-excel", current_branch)
 299:                     )
 300:                 else:
 301:                     if has_ptkp_col:
 302:                         final_worker_ptkp = clean_ptkp
 303:                         c.execute(
 304:                             "UPDATE workers SET nama=?, keahlian=?, npwp=?, npwp_ada=?, no_telp=?, alamat=?, tgl_lahir=?, "
 305:                             "status_ptkp=?, bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
 306:                             (nama, jabatan.upper(), npwp_val, npwp_ada_val, str(r[5] or '').strip(), str(r[6] or '').strip(),
 307:                              str(r[7] or '').strip(), final_worker_ptkp, str(r[8] or '').strip(), str(r[9] or '').strip(),
 308:                              str(r[11] or '').strip() if len(r) > 11 else '', now, "import-excel", worker_kode)
 309:                         )
 310:                     else:
 311:                         final_worker_ptkp = existing_worker_ptkp
 312:                         c.execute(
 313:                             "UPDATE workers SET nama=?, keahlian=?, npwp=?, npwp_ada=?, no_telp=?, alamat=?, tgl_lahir=?, "
 314:                             "bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
 315:                             (nama, jabatan.upper(), npwp_val, npwp_ada_val, str(r[5] or '').strip(), str(r[6] or '').strip(),
 316:                              str(r[7] or '').strip(), str(r[8] or '').strip(), str(r[9] or '').strip(),
 317:                              str(r[11] or '').strip() if len(r) > 11 else '', now, "import-excel", worker_kode)
 318:                         )
 319: 
 320:                 _sync_imported_tax_profile(
 321:                     c,
 322:                     person_kode=worker_kode,
 323:                     kat_emp="WORKER",
 324:                     npwp=npwp_val,
 325:                     status_ptkp=final_worker_ptkp,
 326:                     berlaku_mulai=now[:10],
 327:                     branch_id=current_branch,
 328:                     now=now,
 329:                 )
 330: 
 331:                 c.execute(
 332:                     "INSERT INTO labor_members"
 333:                     "(group_id,worker_kode,nama,jabatan,is_active, "
 334:                     "created_at, created_by, updated_at, updated_by, branch_id) "
 335:                     "VALUES(?,?,?,?,?,?,?,?,?,?)",
 336:                     (group_map[gkode], worker_kode, nama, jabatan,
 337:                      1 if len(r) > 10 and str(r[10]).strip() in ('1','true','True','Aktif') else 0,
 338:                      now, "import-excel", now, "import-excel", current_branch)
 339:                 )
 340:                 results["imported"] += 1
 341:             except HTTPException as he:
 342:                 results["skipped"] += 1
 343:                 results["errors"].append(f"Baris {i}: {he.detail}")
 344:             except Exception as e:
 345:                 _log.error("Unhandled exception", exc_info=True)
 346:                 results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
 347:     return results
 348: 
 349: 
 350: @router.post("/ter")
```

### 1.7. `frontend-v2/src/pages/WorkersPage.jsx` — `INITIAL_FORM`, State, Handlers, & `onSave`
```javascript
  36: const INITIAL_FORM = {
  37:   kode: null, nama: '', keahlian: '', no_ktp: '', npwp: '', npwp_ada: 0, no_telp: '',
  38:   alamat: '', kota: '', provinsi: '', kode_pos: '', tgl_lahir: '', tgl_masuk: '', tgl_keluar: '', alasan_keluar: '',
  39:   status: 'Aktif', jenis_pegawai: 'Harian', status_ptkp: '', skema_pemotongan: 'GROSS',
  40:   ikut_bpjs_kes: 0, no_bpjs_kes: '', ikut_bpjs_tk: 0, no_bpjs_tk: '', kelas_risiko_jkk: '4',
  41:   bank_nama: '', bank_rekening: '', bank_atas_nama: '',
  42:   upah_harian: '', uang_makan_harian: '', upah_lembur_jam: '',
  43:   nama_kontak_darurat: '', telp_kontak_darurat: '', foto_ktp: '',
  44:   coa_beban_gaji_kode: '', coa_hutang_gaji_kode: '', coa_kasbon_kode: '', anchor_1: '', anchor_2: ''
  45: };
  46: 

 627: export default function WorkersPage() {
 628:   const { toast } = useToast();
 629:   const [rows, setRows]                   = useState([]);
 630:   const [loading, setLoading]             = useState(true);
 631:   const [saving, setSaving]               = useState(false);
 632:   const [uploading, setUploading]         = useState(false);
 633:   const [deleting, setDeleting]           = useState(null);
 634:   const [search, setSearch]               = useState('');
 635:   const [filterStatus, setFilterStatus]   = useState('Semua');
 636:   const [filterKeahlian, setFilterKeahlian] = useState('');
 637:   const [selectedWorker, setSelected]     = useState(null);
 638:   const [panelMode, setPanelMode]         = useState(null); // null | 'view' | 'edit'
 639:   const [detailLoading, setDetailLoading] = useState(false);
 640:   const [form, setForm]                   = useState({ ...INITIAL_FORM });
 641:   const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
 642:   const [ptkpList, setPtkpList]                   = useState([]);
 643:   const [isPemotongPPh21, setIsPemotongPPh21]     = useState(true);
 644:   const [loadError, setLoadError]                 = useState(null);
 645: 

 714:   const handleSelectRow = async (row) => {
 715:     setDetailLoading(true);
 716:     try {
 717:       const detail = await getWorker(row.kode);
 718:       setSelected(detail.data || detail);
 719:       setPanelMode('view');
 720:     } catch (e) {
 721:       toast(e?.message || 'Gagal memuat detail pekerja', 'error');
 722:     } finally {
 723:       setDetailLoading(false);
 724:     }
 725:   };
 726: 
 727:   const handleEdit = () => {
 728:     if (loading || loadError) {
 729:       toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat mengubah data pekerja: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
 730:       return;
 731:     }
 732:     if (!selectedWorker) return;
 733:     setForm({ ...INITIAL_FORM, ...selectedWorker });
 734:     setPanelMode('edit');
 735:   };
 736: 
 737:   const handleCreate = () => {
 738:     if (loading || loadError) {
 739:       toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat menambah pekerja baru: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
 740:       return;
 741:     }
 742:     setSelected(null);
 743:     setForm({ ...INITIAL_FORM });
 744:     setPanelMode('edit');
 745:   };
 746: 
 747:   const confirmDeleteAction = async () => {
 748:     if (loading || loadError) {
 749:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
 750:       return;
 751:     }
 752:     if (!selectedWorker) return;
 753:     setDeleting(selectedWorker.kode);
 754:     try {
 755:       await updateWorker(selectedWorker.kode, { status: 'Non-Aktif', is_active: 0 });
 756:       toast(`Pekerja ${selectedWorker.nama} dinonaktifkan.`, 'success');
 757:       setShowDeleteConfirm(false);
 758:       setSelected(null);
 759:       setPanelMode(null);
 760:       load();
 761:     } catch (e) {
 762:       toast(e?.message || 'Gagal menonaktifkan pekerja', 'error');
 763:     } finally {
 764:       setDeleting(null);
 765:     }

 945:                  onSave={async () => {
 946:                    if (loading || loadError) {
 947:                      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}. Harap muat ulang data terlebih dahulu.`, 'error');
 948:                      return;
 949:                    }
 950:                    if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }
 951:                    if (isPemotongPPh21 && !form.status_ptkp) { toast('Status PTKP wajib dipilih', 'error'); return; }
 952:                    if (form.no_ktp && form.no_ktp.replace(/\D/g, '').length !== 16) {
 953:                      toast('No. KTP harus 16 digit angka', 'error'); return;
 954:                    }
 955: 
 956:                    const uh = Math.round(Number(form.upah_harian)) || 0;
 957:                    const um = Math.round(Number(form.uang_makan_harian)) || 0;
 958:                    const ul = Math.round(Number(form.upah_lembur_jam)) || 0;
 959: 
 960:                    if (uh < 0 || um < 0 || ul < 0) {
 961:                      toast('Nilai upah tidak boleh negatif', 'error'); return;
 962:                    }
 963: 
 964:                    setSaving(true);
 965:                    try {
 966:                      const payload = {
 967:                        ...form,
 968:                        status_ptkp: form.status_ptkp || null,
 969:                        upah_harian: uh,
 970:                        uang_makan_harian: um,
 971:                        upah_lembur_jam: ul
 972:                      };
 973:                      if (payload.npwp_ada === 0) payload.npwp = '';
 974:                      if (payload.ikut_bpjs_kes === 0) payload.no_bpjs_kes = '';
 975:                      if (payload.ikut_bpjs_tk === 0) payload.no_bpjs_tk = '';
 976:                      if (payload.status === 'Aktif') {
 977:                        payload.tgl_keluar = '';
 978:                        payload.alasan_keluar = '';
 979:                      }
 980: 
 981:                      if (selectedWorker) {
 982:                        await updateWorker(selectedWorker.kode, payload);
 983:                        toast('Pekerja berhasil diupdate', 'success');
 984:                        setSelected(prev => ({ ...prev, ...payload }));
 985:                        setPanelMode('view');
 986:                        load();
 987:                      } else {
 988:                        /* const res = */ await createWorker(payload);
 989:                        toast('Pekerja berhasil dibuat', 'success');
 990:                        setPanelMode(null);
 991:                        setSelected(null);
 992:                        load();
 993:                      }
 994:                    } catch (e) {
 995:                      toast(e?.message || 'Gagal menyimpan pekerja', 'error');
 996:                    } finally {
 997:                      setSaving(false);
 998:                      setDetailLoading(false);
 999:                    }
1000:                  }}
```

### 1.8. Grep `anomali_termin_faktur` & `KWITANSI_TERMIN` di `routes/` dan `frontend-v2/src/`
```text
routes/contractor_billing_api.py:49: _CONTRACTOR_RECEIPT_TYPE = "KWITANSI_TERMIN_KONTRAKTOR"
routes/contractor_billing_api.py:1232:                 ?, 'KWITANSI_TERMIN', ?, ?, ?
routes/contractor_billing_api.py:2752:                 CURRENT_TIMESTAMP, ?, ?, 'KWITANSI_TERMIN', 'POSTED', ?, ?, ?
routes/customer_dp_api.py:280:     ) if inv.get("anchor_1") == "KWITANSI_TERMIN" else ""
routes/customer_dp_api.py:294:             if inv.get("anchor_1") == "KWITANSI_TERMIN"
routes/customer_dp_api.py:968:         ) if inv.get("anchor_1") == "KWITANSI_TERMIN" else ""
routes/period_routes.py:467:                   COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN'
routes/reports_api.py:229:         # Audit & Deteksi Anomali Historis: jika ada sales_invoices warisan ber-tag KWITANSI_TERMIN
routes/reports_api.py:233:             "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1"
routes/reports_api.py:235:         anomali_termin_faktur = {
routes/reports_api.py:239:             "keterangan": "Ditemukan faktur lama ber-tag KWITANSI_TERMIN pada sales_invoices." if (anomali_si_row and anomali_si_row["cnt"] > 0) else "Tidak ada anomali faktur termin.",
routes/reports_api.py:385:             "anomali_termin_faktur": anomali_termin_faktur,
routes/reports_api.py:512:             # Audit Anomali Historis: Deteksi sales_invoices lama ber-tag KWITANSI_TERMIN
routes/reports_api.py:516:                 "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1"
routes/reports_api.py:518:             res["anomali_termin_faktur"] = {
routes/sales_api.py:266:     # For kwitansi termin (anchor_1='KWITANSI_TERMIN'), total is already Netto (DP already deducted at issuance).
routes/sales_api.py:275:     ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
routes/sales_api.py:289:             if inv.get('anchor_1') == 'KWITANSI_TERMIN'
routes/sales_api.py:337:         "    COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN' "
routes/sales_api.py:347:             # Kwitansi termin (anchor_1 = 'KWITANSI_TERMIN') has status = 'POSTED' upon publication.
routes/sales_api.py:350:                 "(si.status = ? OR (si.status = 'POSTED' AND si.anchor_1 = 'KWITANSI_TERMIN')) "
routes/sales_api.py:360:                 "(si.status = ? OR (si.status = 'POSTED' AND si.anchor_1 = 'KWITANSI_TERMIN')) "
routes/sales_api.py:503:         ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
routes/sales_api.py:1817:             f"    WHERE NOT (COALESCE(paid_si.anchor_1, '') = 'KWITANSI_TERMIN' AND ("
```

## BAGIAN 2: FAKTA REAL DB PRODUCTION (READ-ONLY URI + `PRAGMA query_only = ON`)

### 2.1. Query 1: `SELECT kode, nama, status_ptkp, status, is_active, branch_id, created_at, updated_at FROM workers WHERE kode IN ('TKGRMB-RIA008', 'TKGRMB-SUH009', 'TKGRMB-DED010') ORDER BY kode`
```text
kode | nama | status_ptkp | status | is_active | branch_id | created_at | updated_at
--- | --- | --- | --- | --- | --- | --- | ---
'TKGRMB-DED010' | 'DEDE HILMAN' | 'K/2' | 'Aktif' | 1 | 10000 | '2026-11-07 08:40:19' | '2026-11-20 09:32:10'
'TKGRMB-RIA008' | 'RIAN MAULANA' | 'TK/0' | 'Aktif' | 1 | 10000 | '2026-11-07 08:31:40' | '2026-11-20 09:33:03'
'TKGRMB-SUH009' | 'SUHENDI' | 'TK/0' | 'Aktif' | 1 | 10000 | '2026-11-07 08:38:13' | '2026-11-20 09:33:16'

Total rows: 3
```

### 2.2. Query 2: `SELECT * FROM personnel_tax_profiles WHERE person_kode IN ('TKGRMB-RIA008', 'TKGRMB-SUH009', 'TKGRMB-DED010') ORDER BY person_kode, id`
```text
id | person_kode | kat_emp | skema_pemotongan | npwp | status_ptkp | berlaku_mulai | berlaku_sampai | is_active | branch_id | anchor_1 | anchor_2 | created_at | created_by | updated_at | updated_by | link_01 | link_02
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
13 | 'TKGRMB-DED010' | 'WORKER' | 'GROSS' | '' | 'K/2' | '2026-10-24' | NULL | 1 | 10000 | NULL | NULL | '2026-11-07 08:40:19' | 'system' | '2026-11-20 09:32:10' | NULL | NULL | NULL
11 | 'TKGRMB-RIA008' | 'WORKER' | 'GROSS' | '' | 'TK/0' | '2026-10-24' | NULL | 1 | 10000 | NULL | NULL | '2026-11-07 08:31:40' | 'system' | '2026-11-20 09:33:03' | NULL | NULL | NULL
12 | 'TKGRMB-SUH009' | 'WORKER' | 'GROSS' | '' | 'TK/0' | '2026-10-24' | NULL | 1 | 10000 | NULL | NULL | '2026-11-07 08:38:13' | 'system' | '2026-11-20 09:33:16' | NULL | NULL | NULL

Total rows: 3
```

### 2.3. Query 3: `SELECT * FROM personnel_tax_profiles WHERE COALESCE(branch_id, 0) = 0 ORDER BY id`
```text
Columns: id, person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, berlaku_sampai, is_active, branch_id, anchor_1, anchor_2, created_at, created_by, updated_at, updated_by, link_01, link_02
(0 rows)
```

### 2.4. Query 4A: `SELECT COUNT(*) AS cnt FROM workers WHERE COALESCE(branch_id, 0) = 0` & Query 4B: `SELECT COUNT(*) AS cnt FROM employees WHERE COALESCE(branch_id, 0) = 0`
```text
--- workers ---
cnt
---
0

Total rows: 1
--- employees ---
cnt
---
0

Total rows: 1
```

### 2.5. Query 5A: `SELECT COUNT(*) AS cnt_4410014 FROM coa WHERE kode = '4410014'` & Query 5B: `SELECT id, kode, is_active, coa_kode FROM tax_rates WHERE kode = 'PB1-10'`
```text
--- coa 4410014 ---
cnt_4410014
---
0

Total rows: 1
--- tax_rates PB1-10 ---
id | kode | is_active | coa_kode
--- | --- | --- | ---
22 | 'PB1-10' | 1 | NULL

Total rows: 1
```
