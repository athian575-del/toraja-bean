# Config Directory — Documentation

> `module-registry.json` dan `groups.json` adalah **source of truth** modul/menu.
> `frontend-v2/src/data/sidebar.json` dihasilkan dari registry. `sidebar.json`
> di folder ini adalah snapshot legacy yang tetap diselaraskan untuk consumer lama,
> tetapi tidak boleh mengalahkan registry.

---

## Struktur Folder

```
config/
├── module-registry.json   ← Daftar lengkap semua modul/menu
├── groups.json            ← Definisi kelompok sidebar & urutannya
├── sidebar.json           ← Snapshot legacy; bukan generator frontend
├── seed_manifest.json     ← Kontrak validasi seed per semantic module
└── README.md              ← Dokumentasi ini
```

---

## module-registry.json — Schema

| Field            | Tipe      | Wajib | Keterangan |
|------------------|-----------|-------|------------|
| `index`          | string    | ✅    | ID unik global. Format: `[GRUP]-[NOMOR]` (BNK-01, PUR-02) |
| `group`          | string    | ✅    | ID grup dari `groups.json` |
| `order`          | integer   | ✅    | Urutan tampil dalam grup. Tidak harus berurutan, bisa 10/20/30 untuk fleksibilitas insert |
| `label`          | string    | ✅    | Teks yang tampil di sidebar |
| `icon`           | string    | ✅    | Nama icon (Feather Icons / sesuaikan dengan library aktif) |
| `route`          | string    | ✅    | Target navigasi |
| `file`           | string    | ✅    | File JS yang menghandle modul. `null` jika belum diimplementasi |
| `permission`     | string    | ✅    | Key akses. Kosong string `""` = semua role bisa akses |
| `visible`        | boolean   | ✅    | `true` = tampil di sidebar. `false` = tersembunyi tapi terdaftar |
| `status`         | enum      | ✅    | Lihat tabel Status di bawah |
| `notes`          | string    | —     | Catatan audit atau konteks tambahan |
| `since`          | string    | —     | Versi pertama modul terdaftar. `null` jika belum diimplementasi |
| `action_required`| string    | —     | Tindakan yang perlu diambil. Hapus field ini setelah selesai |

### Status Values

| Value        | Arti |
|--------------|------|
| `active`     | Berjalan normal, sudah di posisi yang benar |
| `ghost`      | Menu/route ada di sidebar, tapi file implementasi hilang — **berpotensi error** |
| `hidden`     | Berfungsi normal tapi tidak tampil di sidebar (diakses via cara lain) |
| `misplaced`  | Ada di sidebar tapi group atau index tidak sesuai standar |
| `conflict`   | Index bentrok dengan modul lain |
| `planned`    | Direncanakan, belum diimplementasi, tidak tampil di sidebar |
| `deprecated` | Akan dihapus, masih aktif sementara untuk backward compatibility |

---

## groups.json — Schema

| Field         | Tipe    | Keterangan |
|---------------|---------|------------|
| `id`          | string  | ID unik grup, dipakai sebagai nilai `group` di module-registry |
| `order`       | integer | Urutan heading grup di sidebar |
| `label`       | string  | Teks heading yang tampil |
| `icon`        | string  | Icon heading grup |
| `description` | string  | Deskripsi internal, tidak tampil ke user |
| `status`      | enum    | `active` / `partial` (ada modul planned) / `ghost` (semua modul ghost) |

---

## Aturan Kontribusi

### Menambah Modul Baru
1. Tentukan grup yang tepat di `groups.json`
2. Tambah entry baru di `module-registry.json` dengan `status: "planned"` dan `visible: false`
3. Set `file: null` sampai implementasi selesai
4. Setelah implementasi selesai, ubah status ke `active`, isi `file`, set `visible: true`
5. Update `last_updated` di `_meta`

### Memindah Modul
1. Ubah `group` dan `order` di registry
2. Catat alasan di `notes`
3. Jangan hapus entry lama — ubah statusnya dulu

### Menghapus Modul
1. Ubah `status` ke `deprecated` terlebih dahulu
2. Set `visible: false`
3. Hapus entry setelah minimum 1 release cycle

### Re-indexing
1. Buat entry baru dengan index yang benar
2. Tandai entry lama sebagai `deprecated`
3. Catat relasi di `notes` kedua entry

---

## Status Ringkasan (per 2026-08-29, DBV-81)

| Status      | Jumlah | Modul                                                        |
|-------------|--------|--------------------------------------------------------------|
| active      | 57     | Sesuai seluruh entry `status: active` pada registry; purchase aktif: PUR-02, PUR-04, PUR-05 |
| partial     | 2      | RAB-01, PAY-03                                               |
| ghost       | 1      | SYS-01 (Backup Database — tidak berfungsi)                   |
| planned     | 2      | PUR-03, FIN-01                                               |
| deprecated  | 1      | PUR-01 (identity pembelian legacy; tidak boleh dipakai menu aktif) |

Status: registry, sidebar generated, dan snapshot legacy diverifikasi melalui
`tools/sync_sidebar.py --check` serta `tests/test_sidebar_contract.py`.
