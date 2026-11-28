# coffee.co GL — UI/UX Baru (frontend-v2)

Project ini SEPENUHNYA TERPISAH dari `static/` (UI lama). Tidak ada file
di luar folder ini yang diubah oleh project ini.

## Menjalankan (development)

1. Pastikan backend FastAPI (project lama) berjalan di `http://127.0.0.1:8000`
   (jalankan seperti biasa via `run_coffee.pyw`).
2. Di folder ini, jalankan:
   ```
   npm install
   npm run dev
   ```
3. Buka URL yang ditampilkan Vite (default `http://localhost:5173`).
4. Halaman akan menampilkan status tes koneksi ke `/api/coa` (diproxy ke backend).

## Status

- Fase 0: Scaffolding — SELESAI jika halaman menampilkan status "OK" atau "ERROR"
  dengan pesan yang jelas (lihat BRIEF_FASE0_SCAFFOLDING.md Bagian 6).
- Fase 1: Screen COA — belum dimulai.

## Catatan Deploy (BUKAN bagian Fase 0 — hanya dokumentasi untuk nanti)

Saat UI ini siap dipakai, satu baris berikut DAPAT ditambahkan ke `main.py`
(di luar fase ini, hanya dicatat sebagai referensi):
```python
app.mount("/v2", StaticFiles(directory="frontend-v2/dist", html=True), name="v2")
```
Ini membuat UI baru bisa diakses di `/v2` tanpa mengubah `/` (UI lama).
