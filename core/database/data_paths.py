import os
from .app_paths import EXEC_DIR

# UPLOAD_DIR di root/dbx/uploads agar satu paket dengan DB di root
UPLOAD_DIR = os.path.join(EXEC_DIR, "dbx", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
