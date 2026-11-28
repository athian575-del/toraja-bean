# PANDUAN OPERASIONAL HTTPS & REVERSE PROXY (HTTPS_RUNBOOK)

Dokumen ini adalah panduan teknis bagi operator sistem untuk menjalankan aplikasi **coffee.co GL** di lingkungan produksi menggunakan protokol aman HTTPS (TLS/SSL).

---

## 1. Arsitektur Transport & Cookie Security

Aplikasi backend coffee.co GL (FastAPI/Uvicorn) dirancang berjalan secara lokal (`127.0.0.1:8000`) di balik Reverse Proxy yang melakukan terminasi TLS.

Pada Phase 3 (DBV-84), autentikasi mendukung transpor cookie:
- **Nama Cookie**: `gl_session`
- **Atribut Default**: `HttpOnly; SameSite=Strict; Path=/`
- **Atribut `Secure`**: Diaktifkan otomatis apabila variabel lingkungan `GL_FORCE_HTTPS=1`.

> **PENTING**: Pada mode pengembangan (development) atau instalasi desktop lokal murni (`http://localhost:8000`), jangan aktifkan `GL_FORCE_HTTPS` agar browser tidak menolak menyimpan cookie pada sambungan HTTP tanpa SSL.

---

## 2. Konfigurasi Lingkungan (`.env` / Environment Variables)

Untuk mengaktifkan proteksi HTTPS pada cookie:

```bash
# Aktifkan atribut Secure pada cookie gl_session
GL_FORCE_HTTPS=1

# Secret token autentikasi (wajib diganti di produksi)
GL_AUTH_SECRET=rahasia-produksi-yang-kuat-dan-acak-minimal-32-karakter
```

---

## 3. Contoh Konfigurasi Reverse Proxy

### Opsi A: Caddy Server (Sangat Direkomendasikan)
Caddy secara otomatis mengurus sertifikat SSL/TLS (Let's Encrypt / ZeroSSL) dan meneruskan header secara aman.

```caddy
akuntansi.perusahaan.com {
    reverse_proxy 127.0.0.1:8000 {
        header_up Host {host}
        header_up X-Real-IP {remote_host}
        header_up X-Forwarded-For {remote_host}
        header_up X-Forwarded-Proto {scheme}
    }
}
```

### Opsi B: Nginx

```nginx
server {
    listen 80;
    server_name akuntansi.perusahaan.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name akuntansi.perusahaan.com;

    ssl_certificate /etc/letsencrypt/live/akuntansi.perusahaan.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/akuntansi.perusahaan.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support (jika diperlukan untuk dev/HMR)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 4. Perlindungan CSRF & Validasi Host

Backend coffee.co GL mengimplementasikan pengaman CSRF terpadu (`core/auth.py:is_csrf_violation` + `main.py` middleware):
- Setiap request mutasi (`POST`, `PUT`, `PATCH`, `DELETE`) yang hanya terotentikasi melalui cookie (tanpa header `Authorization`) **wajib** menyertakan header `Origin` atau `Referer` yang nama host-nya cocok dengan `Host` request.
- Klien dengan header `Authorization: Bearer gl-...` otomatis dikecualikan (exempt).
- Pastikan konfigurasi Reverse Proxy **tidak mengubah atau memotong** header `Host`, `Origin`, dan `Referer`.

---

## 5. Checklist Verifikasi Operasional

Sebelum menyerahkan sistem ke pengguna produksi:

1. [ ] Jalankan backend dengan `GL_FORCE_HTTPS=1`.
2. [ ] Akses URL publik via browser (`https://...`). Pastikan gembok TLS hijau valid di browser.
3. [ ] Buka DevTools -> Storage / Application -> Cookies.
4. [ ] Login ke aplikasi:
   - Pastikan cookie `gl_session` terbit dengan atribut `HttpOnly`, `SameSite=Strict`, dan `Secure` (centang hijau).
5. [ ] Uji penggantian sandi:
   - Masuk ke Pengaturan -> Profil -> Keamanan & Kata Sandi.
   - Ganti kata sandi dan pastikan berhasil tanpa memicu error CSRF 403.
6. [ ] Uji Logout:
   - Klik tombol Keluar / Logout.
   - Pastikan cookie `gl_session` terhapus dari browser.
   - Pastikan token lama ditolak jika dikirim kembali.
