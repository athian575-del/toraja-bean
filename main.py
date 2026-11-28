# coffee.co GL — Sistem Akuntansi
# Stack: FastAPI + SQLite | Jalankan via run_coffee.pyw
# Struktur modular (RC12):
#   core/         → database helpers, settings helpers, Pydantic models
#   migrations/   → init_db() + semua migrasi schema v1–v7
#   gl_engine/    → pure functions laporan keuangan
#   routes/       → API endpoint per domain (GL)
#   *_routes.py   → router payroll, bank, import, admin (existing)

import os
import sys
import ctypes
import time
import datetime
import logging
import traceback
import sqlite3
from contextlib import asynccontextmanager

_IS_NATIVE = False

# ── PENGAMANAN ERROR NATIVE (.EXE) ───────────────────────────────────────────
from core.database.app_paths import EXEC_DIR  # lightweight module; safe before logging is configured
_err_log_path = os.path.join(EXEC_DIR, "server_err.log")

def _native_crash_handler(exctype, value, tb):
    import traceback, datetime
    try:
        with open(_err_log_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n{'='*80}\n")
            f.write(f"🚨 [FATAL NATIVE CRASH] {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*80}\n")
            f.write("".join(traceback.format_exception(exctype, value, tb)))
            f.write(f"{'='*80}\n\n")
    except Exception:
        pass
    sys.__excepthook__(exctype, value, tb)

sys.excepthook = _native_crash_handler

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
    _IS_NATIVE = True

if sys.stderr is None:
    try:
        sys.stderr = open(_err_log_path, "a", encoding="utf-8")
    except Exception:
        sys.stderr = open(os.devnull, "w")
# ─────────────────────────────────────────────────────────────────────────────

from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, RedirectResponse
import uvicorn

from core.context import ApplicationContext
from core.database import UPLOAD_DIR, DB_PATH, BASE_DIR
from core.database.verifier import verify_physical_schema
from core.ports import BACKEND_HOST, BACKEND_PORT, FRONTEND_PORT
from core.auth import get_current_user, is_csrf_violation, require_reserved_role
from routes import GL_ROUTERS, AUTH_ROUTER

# ── 0. ACQUIRE OS-LEVEL MUTEX ──────────────────────────────────────────────────
# Gagal secepat mungkin jika backend sudah berjalan (Single-Instance Lock)
MUTEX_NAME = "Global\\CoffeeGL_Backend_Mutex_RC24"
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # MX-01: use_last_error agar get_last_error() terisolasi dari panggilan ctypes internal
def _fatal_message(title: str, text: str):
    """Visible fatal error in EXE mode (--windows-disable-console)."""
    print(f"[main] {title}: {text}")  # still captured when a console exists
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text, title, 0x00000010)  # MB_ICONERROR
    except Exception:
        pass

mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
if ctypes.get_last_error() == 183: # ERROR_ALREADY_EXISTS
    _fatal_message(
        "coffee.co GL",
        "Aplikasi masih berjalan di instance lain.\n"
        "Tutup instance tersebut terlebih dahulu, lalu jalankan lagi."
    )
    sys.exit(0)
print("[main] Mutex acquisition SUCCESS.")

# ── 0.5 ANTI-TAMPER TIME BOMB (LICENSE CHECK) ──────────────────────────────────
def verify_license_time():
    now = datetime.datetime.now()
    if now.year < 2020:
        sys.exit(1)
    if now.year > 2027 or (now.year == 2027 and now.month > 6):
        sys.exit(1)
    try:
        if DB_PATH and os.path.exists(DB_PATH):
            db_mtime = os.path.getmtime(DB_PATH)
            current_timestamp = time.time()
            if db_mtime > current_timestamp + 86400:
                sys.exit(1)
    except Exception:
        pass

verify_license_time()

# ── 1. INITIALIZE APPLICATION CONTEXT ─────────────────────────────────────────
ctx = ApplicationContext()

# ── Rotasi log (docs/ACTIVE_SCOPE_LOG_DETAIL.md): >5MB → .old, riwayat selamat ──
# Dipasang SEBELUM basicConfig. Mode EXE (tanpa launcher) memakai jalur ini;
# mode launcher sudah merotasi lebih dulu — rotasi kedua menjadi no-op (file kecil).
try:
    if os.path.exists(_err_log_path) and os.path.getsize(_err_log_path) > 5 * 1024 * 1024:
        os.replace(_err_log_path, _err_log_path + ".old")
except Exception:
    pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(_err_log_path, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# ── 2. INISIALISASI FOLDER + DATABASE ─────────────────────────────────────────
ctx.lifecycle.set_config_loading()
os.makedirs(UPLOAD_DIR, exist_ok=True)

ctx.lifecycle.set_database_connecting()
db_folder = os.path.dirname(DB_PATH) if DB_PATH else None

if db_folder and not os.path.exists(db_folder):
    os.makedirs(db_folder, exist_ok=True)
    print(f"[main] Folder database dibuat: {db_folder}")
elif DB_PATH and not os.path.exists(DB_PATH):
    # E1: File database belum ada (EXE first-run). JANGAN exit — db_adapter
    # auto-recovery (db_adapter.py:131-140) buat schema + seed saat koneksi
    # pertama, ekuivaleen met launcher yang panggil init_db().
    print(f"[main] File database belum ada: {DB_PATH}. Tersimpan via auto-recovery saat koneksi pertama.")
elif DB_PATH:
    print(f"[main] Database ditemukan: {DB_PATH}")
    # Jalankan Audit Fisik Database saat startup (D-109)
    audit = verify_physical_schema(DB_PATH)
    if audit["ok"]:
        print(f"[DATABASE AUDIT] {audit['message']}")
    else:
        msg = f"Database yang dipilih SALAH atau versinya tidak cocok!\n\n{audit['message']}\n\nAplikasi akan ditutup untuk mencegah kerusakan data."
        print(f"[main] ERROR: {msg}")
        sys.exit(1)

ctx.lifecycle.set_database_ready()
ctx.lifecycle.set_ready()

# ── 3. FASTAPI APP ─────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sesi Security Guard (Zero Lingering Session on Server Startup):
    # Cabut seluruh sesi aktif yang tersisa di database saat peladen dinyalakan (1x saja)
    # agar peramban wajib meminta kredensial login baru.
    try:
        from core.db_adapter import db
        with db() as c:
            c.execute(
                "UPDATE sessions SET revoked = 1, revoked_reason = 'server-restart' WHERE revoked = 0"
            )
            logging.info("[auth] Sesi lama berhasil dicabut pada saat peladen dinyalakan.")
    except Exception as e:
        logging.warning(f"[auth] Gagal membersihkan sesi lama saat startup: {e}")

    ctx.lifecycle.set_running()
    yield
    ctx.lifecycle.set_stopping()
    ctx.lifecycle.set_stopped()

app = FastAPI(title="coffee.co GL", lifespan=lifespan)
app.state.ctx = ctx

@app.middleware("http")
async def csrf_middleware(request: Request, call_next):
    if is_csrf_violation(request):
        return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})
    return await call_next(request)

# ── Handler IntegrityError adaptif driver ────────────────────────────────────
# NOTA VERBATIM: starlette 0.38.6 _lookup_exception_handler iterates
# type(exc).__mro__ dan cek `cls in exc_handlers` — key TUPLE tidak pernah
# ter-matm (silently ignored). Register handler per exception CLASS singel.
async def integrity_error_handler(request: Request, exc: Exception):
    logging.warning(f"IntegrityError (Conflict) at {request.method} {request.url.path}: {exc}")
    return JSONResponse(status_code=409, content={"detail": f"Data conflict (409) - {str(exc)}"})

_INTEGRITY_EXC = [sqlite3.IntegrityError]
if os.environ.get("DATABASE_URL", "").startswith("postgresql"):
    try:
        import psycopg2
        _INTEGRITY_EXC.append(psycopg2.IntegrityError)
    except ImportError:
        pass

for _exc_cls in _INTEGRITY_EXC:
    app.add_exception_handler(_exc_cls, integrity_error_handler)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    separator = "\n\n" + ("=" * 80) + "\n"
    footer = "\n" + ("=" * 80) + "\n\n"
    error_msg = (
        f"{separator}"
        f"🚨 [TANGGAL KEJADIAN: {now}] 🚨\n"
        f"📌 LOKASI ERROR: {request.method} {request.url.path}\n"
        f"--------------------------------------------------------------------------------\n"
        f"{traceback.format_exc()}"
        f"{footer}"
    )
    logging.error(error_msg)
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})

# ── 4. DAFTARKAN ROUTER GL (routes package) ────────────────────────────────────
from core.auth import require_module

for item in GL_ROUTERS:
    if isinstance(item, tuple):
        router, module_key = item
        # Health probe (live/ready/version) TANPA guard: ConnectionManager dan
        # orkestrator mem-poll TANPA header Authorization; probe infrastruktur
        # tidak membocorkan data operasional apa pun. Sebelumnya poll ini selalu
        # 401 sehingga frontend mengira sistem OFFLINE (memicu antrean mutasi).
        if getattr(router, "prefix", "") == "/api/health":
            app.include_router(router)
            continue
        deps = [Depends(get_current_user)]
        if module_key:
            deps.append(Depends(require_module(module_key)))
        app.include_router(router, dependencies=deps)
    else:
        app.include_router(item, dependencies=[Depends(get_current_user)])

# Auth router TANPA guard: bootstrap/login/me adalah pintu masuk token.
# Keamanan dijaga di dalam endpoint (bootstrap sekali-pakai, rate-limit login,
# verifikasi token di /me) — lihat core/auth_login.py.
app.include_router(AUTH_ROUTER)

# ── 5. STATIC FILES + HALAMAN ─────────────────────────────────────────────────
_DISALLOWED_UPLOAD_EXTS = frozenset({".svg", ".html", ".htm", ".js", ".mjs", ".xml"})


@app.get("/uploads/{filename}")
def get_uploaded_file(filename: str, user: dict = Depends(get_current_user)):
    """Serve uploaded files only to authenticated users with path-traversal & active-content guards."""
    if not filename or filename in (".", "..") or os.path.basename(filename) != filename:
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    ext = os.path.splitext(filename)[1].lower()
    if ext in _DISALLOWED_UPLOAD_EXTS:
        raise HTTPException(status_code=403, detail="Tipe berkas tidak diizinkan.")
    real_dir = os.path.realpath(UPLOAD_DIR)
    real_target = os.path.realpath(os.path.join(real_dir, filename))
    if os.path.commonpath([real_dir, real_target]) != real_dir or real_target == real_dir:
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    if not os.path.isfile(real_target):
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    return FileResponse(
        real_target,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=300",
        },
    )
# Mount folder PANDUAN agar index.html di dalamnya bisa diakses (D-112)
panduan_dir = os.path.join(BASE_DIR, "PANDUAN")
if os.path.exists(panduan_dir):
    app.mount("/PANDUAN", StaticFiles(directory=panduan_dir, html=True), name="PANDUAN")

frontend_dist = os.path.join(BASE_DIR, "frontend-v2", "dist")

if os.path.exists(frontend_dist):
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    def serve_frontend_index():
        return FileResponse(os.path.join(frontend_dist, "index.html"))
        
    @app.get("/favicon.svg")
    def serve_favicon():
        path = os.path.join(frontend_dist, "favicon.svg")
        return FileResponse(path) if os.path.exists(path) else JSONResponse(status_code=404, content={"detail": "Not Found"})

    @app.get("/icons.svg")
    def serve_icons():
        path = os.path.join(frontend_dist, "icons.svg")
        return FileResponse(path) if os.path.exists(path) else JSONResponse(status_code=404, content={"detail": "Not Found"})

    @app.exception_handler(404)
    async def custom_404_handler(request: Request, exc: Exception):
        path = request.url.path
        if request.method == "GET" and not path.startswith("/api") and "." not in path.split("/")[-1]:
            return FileResponse(os.path.join(frontend_dist, "index.html"))
        return JSONResponse(status_code=404, content={"detail": "Not Found"})

else:
    @app.get("/")
    def root():
        return HTMLResponse(
            content=f"""
            <html>
                <head><title>UI V1 Dinonaktifkan</title></head>
                <body style="font-family: sans-serif; text-align: center; padding: 50px;">
                    <h2 style="color: #333;">UI/UX V1 Telah Dinonaktifkan</h2>
                    <p>Aplikasi ini sekarang menggunakan antarmuka V2 (React/Vite).</p>
                    <p>Silakan akses <a href="http://localhost:{FRONTEND_PORT}">http://localhost:{FRONTEND_PORT}</a> atau jalankan <code>run_coffee.pyw</code>.</p>
                    <script>
                        setTimeout(() => {{ window.location.href = "http://localhost:{FRONTEND_PORT}"; }}, 4000);
                    </script>
                </body>
            </html>
            """
        )

@app.get("/panduan")
def panduan():
    path_modern = os.path.join(BASE_DIR, "PANDUAN", "index.html")
    if os.path.exists(path_modern):
        return FileResponse(path_modern)
    return RedirectResponse(url=f"http://localhost:{FRONTEND_PORT}/panduan", status_code=307)

@app.get("/db-test", dependencies=[Depends(require_reserved_role())])
@app.get("/db_test.html", dependencies=[Depends(require_reserved_role())])
def db_test_tool():
    if os.environ.get("GL_ENABLE_DEV_TOOLS") != "1":
        return JSONResponse(status_code=404, content={"detail": "Not Found"})
    path = os.path.join(BASE_DIR, "DB_TEST.HTML")
    if os.path.exists(path):
        return FileResponse(path)
    return HTMLResponse("<h1>Admin Tool Dinonaktifkan di versi Aplikasi</h1>", status_code=404)




if __name__ == "__main__":
    # ── 6. NATIVE DESKTOP UI (PyWebView) ──────────────────────────────────────────
    import threading
    import webview
    
    def start_backend_server():
        try:
            uvicorn.run(app, host=BACKEND_HOST, port=BACKEND_PORT)
        except Exception as e:
            _fatal_message(
                "coffee.co GL - Peladen gagal jalan",
                f"Port {BACKEND_PORT} gagal diikat ({e}).\nPastikan tidak ada aplikasi lain "
                f"memakai port {BACKEND_PORT}, lalu jalankan lagi."
            )
            os._exit(1)
        
    server_thread = threading.Thread(target=start_backend_server, daemon=True)
    server_thread.start()
    
    # Beri waktu uvicorn & OS untuk mengikat port
    time.sleep(1.5)
    
    import urllib.request
    server_ok = False
    for _ in range(20):
        try:
            urllib.request.urlopen(f"http://{BACKEND_HOST}:{BACKEND_PORT}/api/health/live", timeout=0.5)
            server_ok = True
            break
        except Exception:
            time.sleep(0.5)
    if not server_ok:
        _fatal_message("coffee.co GL", f"Peladen backend tidak merespons di port {BACKEND_PORT}.")
        os._exit(1)
    
    # ── GRACEFUL SHUTDOWN HANDLER ──────────────────────────────────────────────
    # Dipanggil oleh PyWebView saat tombol 'X' ditekan (sebelum jendela benar-benar
    # tutup). Return True = jendela TETAP TERBUKA (kita tangani sendiri via os._exit).
    # Return False = biarkan PyWebView menutup sendiri (tidak dipakai).
    def on_closing():
        """Pagar penutupan: konfirmasi → WAL flush → terminasi bersih."""
        # 1. Dialog konfirmasi (Native Windows MessageBox)
        IDYES = 6
        MB_YESNO        = 0x00000004
        MB_ICONQUESTION = 0x00000020
        result = ctypes.windll.user32.MessageBoxW(
            0,
            "Tutup aplikasi?\n\nSemua data yang belum tersimpan akan diamankan sebelum keluar.",
            "coffee.co GL — Konfirmasi Keluar",
            MB_YESNO | MB_ICONQUESTION
        )
        if result != IDYES:
            return True  # Pengguna batal — jendela tetap terbuka

        # 2. Flush WAL ke berkas utama agar tidak ada data menggantung di memori
        try:
            import sqlite3 as _sqlite3
            _conn = _sqlite3.connect(DB_PATH)
            _conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            _conn.close()
            print("[main] WAL checkpoint TRUNCATE berhasil.")
        except Exception as _e:
            print(f"[main] WAL checkpoint gagal (diabaikan): {_e}")

        # 3. Terminasi bersih — matikan seluruh proses Python termasuk thread uvicorn
        print("[main] Aplikasi ditutup secara bersih.")
        os._exit(0)
    # ──────────────────────────────────────────────────────────────────────────────

    # Buat jendela Native OS dengan on_closing barrier.
    window = webview.create_window(
        title="coffee.co GL - Enterprise",
        url=f"http://{BACKEND_HOST}:{BACKEND_PORT}",
        width=1280,
        height=800,
        min_size=(1024, 768)
    )
    window.events.closing += on_closing

    webview.start()
