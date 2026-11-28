import sys
import os
import time

# ── 0. ANTI-TAMPER TIME BOMB ───────────────────────────────────────────────────
import datetime
def verify_license_time():
    now = datetime.datetime.now()
    if now.year < 2020 or now.year > 2027 or (now.year == 2027 and now.month > 6):
        sys.exit(1)
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from core.database import DB_PATH
        if DB_PATH and os.path.exists(DB_PATH):
            if os.path.getmtime(DB_PATH) > time.time() + 86400:
                sys.exit(1)
    except Exception:
        pass
verify_license_time()
# ──────────────────────────────────────────────────────────────────────────────

import subprocess
import threading
import webbrowser
import tkinter as tk
from tkinter import messagebox
import tempfile

_ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
from core.ports import BACKEND_PORT, FRONTEND_PORT

CREATE_NO_WINDOW = 0x08000000

LOCK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "coffee.lock")


def _acquire_single_instance():
    """Single-instance guard berbasis lock file + PID liveness.

    Return True  : lock berhasil dipegang instance ini.
    Return False : ada instance lain yang benar-benar hidup (PID tercatat
                   masih terdaftar di OS) — pemanggil harus berhenti.
    Stale lock (pemilik sudah mati/crash) otomatis dibersihkan supaya
    crash sebelumnya tidak mengunci aplikasi secara permanen.
    """
    if os.path.exists(LOCK_FILE):
        old_pid = ""
        try:
            with open(LOCK_FILE, "r", encoding="utf-8") as f:
                old_pid = (f.read() or "").strip()
        except Exception:
            old_pid = ""
        if old_pid.isdigit():
            try:
                probe = subprocess.run(
                    ["tasklist", "/FI", f"PID eq {old_pid}"],
                    capture_output=True, text=True,
                    creationflags=CREATE_NO_WINDOW,
                ).stdout or ""
            except Exception:
                probe = ""
            if old_pid in probe:
                return False  # instance lain benar-benar hidup
        # Stale lock (pemilik sudah mati) — bersihkan dan ambil alih.
        try:
            os.remove(LOCK_FILE)
        except Exception:
            pass
    try:
        fd = os.open(LOCK_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode("utf-8"))
        os.close(fd)
        return True
    except FileExistsError:
        return False
    except Exception:
        return True  # gagal buat lock (disk/izin) — jangan blok aplikasi


def kill_process_on_port(port):
    try:
        output = subprocess.check_output(
            f"netstat -ano | findstr :{port}", shell=True,
            creationflags=CREATE_NO_WINDOW
        ).decode('utf-8', errors='ignore')
        lines = output.strip().split('\n')
        pids_killed = set()
        for line in lines:
            if 'LISTENING' in line:
                parts = line.strip().split()
                if len(parts) >= 5:
                    pid = parts[-1]
                    if pid != '0' and pid not in pids_killed:
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", pid],
                            creationflags=CREATE_NO_WINDOW,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                        )
                        pids_killed.add(pid)
    except Exception:
        pass





class CoffeeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("COFFEE.CO Server")
        self.root.geometry("380x160")
        self.root.resizable(False, False)

        self.backend_proc = None
        self.frontend_proc = None

        self.lbl_status = tk.Label(root, text="Memulai sistem...", font=("Helvetica", 10, "bold"))
        self.lbl_status.pack(pady=(15, 5))

        self.lbl_detail = tk.Label(root, text="Membersihkan sisa peladen lama...", font=("Helvetica", 9), fg="gray")
        self.lbl_detail.pack(pady=0)

        self.btn_browser = tk.Button(root, text="Buka Browser (UI v2)", command=self.open_browser,
                                     state=tk.DISABLED, width=25)
        self.btn_browser.pack(pady=(10, 5))

        self.btn_exit = tk.Button(root, text="Matikan Semua & Keluar",
                                  command=self.on_closing, width=25, fg="red")
        self.btn_exit.pack(pady=0)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # FIX: gunakan daemon thread, update UI via self._ui()
        threading.Thread(target=self.start_servers, daemon=True).start()

    # ── Helper thread-safe UI update ──────────────────────────────────
    def _ui(self, widget, **kwargs):
        """Jadwalkan perubahan widget ke main thread (thread-safe)."""
        self.root.after(0, lambda: widget.config(**kwargs))

    # ── Server startup (berjalan di background thread) ────────────────
    def start_servers(self):
        self._ui(self.lbl_detail, text="Mengecek Database...")
        
        # --- DB Setup GUI Logic ---
        try:
            from core.database import DB_PATH
            db_folder = os.path.dirname(DB_PATH) if DB_PATH else None
            
            if db_folder and not os.path.exists(db_folder):
                ans = tk.messagebox.askyesno("Database Tidak Ditemukan", f"Folder database '{db_folder}' tidak ditemukan.\n\nApakah Anda ingin membuat folder dan database kosong baru?", parent=self.root)
                if ans:
                    os.makedirs(db_folder, exist_ok=True)
                    from migrations.runner import init_db
                    init_db()
                else:
                    tk.messagebox.showwarning(
                        "Persiapan Database",
                        f"Siapkan 'database' pada folder default sebelum dapat melanjutkan:\n\n"
                        f"📁 Direktori: {db_folder}\n"
                        f"📄 Nama File: {os.path.basename(DB_PATH)}",
                        parent=self.root
                    )
                    self.on_closing()
                    return
            elif DB_PATH and not os.path.exists(DB_PATH):
                ans = tk.messagebox.askyesno("Database Kosong", f"File '{os.path.basename(DB_PATH)}' tidak ada.\n\nApakah Anda ingin membuat database baru?", parent=self.root)
                if ans:
                    from migrations.runner import init_db
                    init_db()
                else:
                    tk.messagebox.showwarning(
                        "Persiapan Database",
                        f"Siapkan 'database' pada folder default sebelum dapat melanjutkan:\n\n"
                        f"📁 Direktori: {db_folder}\n"
                        f"📄 Nama File: {os.path.basename(DB_PATH)}",
                        parent=self.root
                    )
                    self.on_closing()
                    return
        except Exception as e:
            self._ui(self.lbl_status, text="Gagal Setup DB", fg="red")
            self._ui(self.lbl_detail, text=str(e)[:60])
            return
        # --------------------------

        self._ui(self.lbl_detail, text=f"Membersihkan Port {BACKEND_PORT} & {FRONTEND_PORT}...")
        kill_process_on_port(BACKEND_PORT)
        kill_process_on_port(FRONTEND_PORT)
        time.sleep(1)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        log_file = os.path.join(base_dir, "server_err.log")

        try:
            # Rotasi log (docs/ACTIVE_SCOPE_LOG_DETAIL.md): >5MB → simpan satu
            # generasi .old (riwayat bug selamat), mulai file kosong. BUKAN hapus.
            if os.path.exists(log_file) and os.path.getsize(log_file) > 5 * 1024 * 1024:
                try:
                    os.replace(log_file, log_file + ".old")
                except Exception:
                    pass
            
            self.log_fd = open(log_file, "a", encoding="utf-8")
            self.log_fd.write(f"\n\n{'='*80}\n")
            self.log_fd.write(f"🚀 [STARTUP APLIKASI] {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            self.log_fd.write(f"{'='*80}\n\n")
            self.log_fd.flush()

            # START BACKEND
            self._ui(self.lbl_detail, text=f"Menjalankan Backend (Port {BACKEND_PORT})...")
            py_exe = sys.executable.replace("pythonw.exe", "python.exe")
            self.backend_proc = subprocess.Popen(
                f'"{py_exe}" -m uvicorn main:app --host 0.0.0.0 --port {BACKEND_PORT}',
                cwd=base_dir,
                shell=True,
                creationflags=CREATE_NO_WINDOW,
                stdout=self.log_fd,
                stderr=subprocess.STDOUT
            )
            time.sleep(2)

            # START FRONTEND
            self._ui(self.lbl_detail, text=f"Menjalankan Frontend (Port {FRONTEND_PORT})...")
            frontend_dir = os.path.join(base_dir, "frontend-v2")
            self.frontend_proc = subprocess.Popen(
                f"npm.cmd run dev -- --port {FRONTEND_PORT}",
                cwd=frontend_dir,
                shell=True,
                creationflags=CREATE_NO_WINDOW,
                stdout=self.log_fd,
                stderr=subprocess.STDOUT
            )
            
            # Tunggu Vite server siap (maksimal 15 detik)
            import urllib.request
            for _ in range(30):
                try:
                    urllib.request.urlopen(f"http://localhost:{FRONTEND_PORT}/", timeout=0.5)
                    break
                except Exception:
                    time.sleep(0.5)

            # DONE — update UI dari main thread
            lan_ip = self._get_lan_ip()
            detail_msg = f"Akses HP/PC: http://{lan_ip}:{FRONTEND_PORT}" if lan_ip != "127.0.0.1" else "Tutup jendela ini untuk mematikan aplikasi."
            self._ui(self.lbl_status, text="🚀 Semua Peladen Berjalan Normal", fg="green")
            self._ui(self.lbl_detail, text=detail_msg)
            self._ui(self.btn_browser, state=tk.NORMAL)

            # FIX: buka browser via main thread
            self.root.after(200, self.open_browser)

        except Exception as e:
            self._ui(self.lbl_status, text="Terjadi Kesalahan", fg="red")
            self._ui(self.lbl_detail, text=str(e)[:60])
            if hasattr(self, 'log_fd'):
                self.log_fd.write(f"Error: {str(e)}\n")
                self.log_fd.flush()

    def _get_lan_ip(self):
        try:
            import socket
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            try:
                import socket
                return socket.gethostbyname(socket.gethostname())
            except Exception:
                return "127.0.0.1"

    def open_browser(self):
        webbrowser.open(f"http://localhost:{FRONTEND_PORT}/")


    def on_closing(self):
        self._ui(self.lbl_status, text="Mematikan sistem...", fg="red")
        self._ui(self.lbl_detail, text="Membersihkan memori peladen...")
        self._ui(self.btn_browser, state=tk.DISABLED)
        self._ui(self.btn_exit, state=tk.DISABLED)

        def _shutdown():
            if self.backend_proc:
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(self.backend_proc.pid)],
                        creationflags=CREATE_NO_WINDOW,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                except Exception:
                    pass

            if self.frontend_proc:
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(self.frontend_proc.pid)],
                        creationflags=CREATE_NO_WINDOW,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                except Exception:
                    pass

            try:
                if os.path.exists(LOCK_FILE):
                    os.remove(LOCK_FILE)
            except Exception:
                pass

            # FIX: destroy dari main thread
            self.root.after(0, self.root.destroy)

        threading.Thread(target=_shutdown, daemon=True).start()


if __name__ == "__main__":
    # Single-instance guard (F2, audit 2026-09-07): guard berbasis lock file
    # + PID liveness. Instance kedua dihentikan sebelum Tk dibuat — kalau
    # dibiarkan dobel-start, backend ditolak mutex main.py dan Vite bentrok
    # port 5173.
    if not _acquire_single_instance():
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0,
                "COFFEE.CO Server masih berjalan (jendela peladen terbuka).\n"
                "Tutup instance tersebut terlebih dahulu, lalu jalankan lagi.",
                "COFFEE.CO Server",
                0x00000040,  # MB_ICONINFORMATION
            )
        except Exception:
            pass
        sys.exit(0)
    root = tk.Tk()
    app = CoffeeApp(root)
    root.mainloop()
