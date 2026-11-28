# core/idempotency.py
# ══════════════════════════════════════════════════════════════════════════════
# Modul Idempotency (Anti Double-Submit Guard)
# ══════════════════════════════════════════════════════════════════════════════

from typing import Any, Callable
from fastapi import HTTPException
from pydantic import BaseModel
import json

def ensure_idempotency(c, idempotency_key: str, execute_fn: Callable) -> Any:
    """
    Menjamin bahwa eksekusi berdasarkan idempotency_key hanya dijalankan sekali.
    Jika key sudah ada di database, fungsi akan mengembalikan respons yang sama 
    seperti sebelumnya tanpa mengeksekusi ulang `execute_fn`.

    Args:
        c: DB adapter cursor (dari core.db_adapter).
        idempotency_key (str): Kunci unik dari Header HTTP. Jika kosong, fungsi langsung dijalankan.
        execute_fn (Callable): Fungsi yang akan dieksekusi jika key belum ada.

    Returns:
        Any: Hasil eksekusi dari `execute_fn` atau respons yang di-cache.
    """
    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        return execute_fn()
    idempotency_key = idempotency_key.strip()

    # Cek apakah key sudah ada
    try:
        row = c.execute(
            "SELECT response_body, status_code FROM idempotency_keys WHERE key=?",
            (idempotency_key,)
        ).fetchone()
        
        if row:
            # Jika sudah ada, kembalikan response lama (cached)
            # Jika response kosong, artinya transaksi masih berjalan oleh request lain (sedang dilock)
            if not row['response_body']:
                raise HTTPException(status_code=409, detail="Transaksi sedang diproses. Mohon tunggu.")
            return json.loads(row['response_body'])
            
        # KUNCI PINTU SEBELUM EKSEKUSI (Anti Race-Condition)
        # Masukkan kunci dengan response_body kosong sebagai penanda (Lock)
        c.execute(
            "INSERT INTO idempotency_keys (key, response_body, status_code) VALUES (?, ?, ?)",
            (idempotency_key, "", 202)
        )
        
        # Jika belum ada, kita jalankan eksekusi finansial (Aman)
        result = execute_fn()

        # Setelah eksekusi berhasil, Update gembok dengan hasil aktual
        if isinstance(result, BaseModel):
            result_json = result.model_dump_json()
        elif isinstance(result, dict):
            result_json = json.dumps(result, default=str)
        else:
            result_json = "{}"

        c.execute(
            "UPDATE idempotency_keys SET response_body=?, status_code=200 WHERE key=?",
            (result_json, idempotency_key)
        )
        return result

    except c.integrity_error():
        # Jika IntegrityError terjadi di INSERT awal, berarti request lain sudah berhasil menguncinya milidetik sebelumnya
        raise HTTPException(status_code=409, detail="Concurrent request detected for the same idempotency key")
