"""Thin launcher untuk Audit Bundler Studio v3.3 (Modular, Offline, 100% Stdlib)."""

from __future__ import annotations

import gc
import sys
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import messagebox


def _global_exception_handler(exc_type, exc_value, exc_tb) -> None:
    err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    print(err_msg, file=sys.stderr, flush=True)
    try:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Audit Bundler Studio v3.3 — Startup Error", err_msg)
        root.destroy()
    except Exception:
        pass


def main() -> None:
    sys.excepthook = _global_exception_handler
    root_dir = Path(__file__).resolve().parent

    # Pastikan folder root proyek ada di sys.path saat dijalankan via pythonw.exe / double-click
    root_str = str(root_dir)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    from audit_bundler_core.ui_app import AuditBundlerStudio

    app: AuditBundlerStudio | None = None
    try:
        app = AuditBundlerStudio(root_dir)
        app.mainloop()
    finally:
        app = None
        gc.collect()


if __name__ == "__main__":
    main()
