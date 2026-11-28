import datetime
from fastapi import HTTPException

def get_current_time_str() -> str:
    """
    [FIX-AUDIT] Mengembalikan waktu UTC saat ini (bukan lokal).
    Format: YYYY-MM-DD HH:MM:SS.
    
    Standar arsitektur ERP: Store in UTC, Display in Local.
    Hal ini memastikan konsistensi dengan SQLite CURRENT_TIMESTAMP.
    """
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

def get_current_date_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')


def utc_now() -> datetime.datetime:
    """Mengembalikan objek datetime UTC dengan timezone (aware UTC datetime)."""
    return datetime.datetime.now(datetime.timezone.utc)


def calculate_due_date(c, invoice_date: str, requested_due_date: str = None, term_kode: str = None) -> str:
    """
    Kalkulasi tanggal jatuh tempo berdasarkan termin pembayaran (payment_terms)
    atau requested_due_date, dengan penegakan validasi fail-closed:
    - Tanggal jatuh tempo tidak boleh mendahului tanggal faktur (HTTP 422).
    - Jika term_kode diberikan dan requested_due_date kosong, hitung invoice_date + hari_jatuh_tempo.
    - Fallback ke invoice_date jika term_kode tidak memiliki delta hari.
    """
    tanggal_faktur = str(invoice_date or '').strip()
    tanggal_jatuh = str(requested_due_date or '').strip()
    
    if tanggal_jatuh:
        if tanggal_jatuh < tanggal_faktur:
            raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal faktur")
        return tanggal_jatuh
    
    hari_jatuh = 0
    if term_kode:
        row = c.execute("SELECT hari_jatuh_tempo FROM payment_terms WHERE kode = ?", (term_kode,)).fetchone()
        if row:
            val = row.get('hari_jatuh_tempo') if hasattr(row, 'get') else row['hari_jatuh_tempo']
            if val is not None:
                hari_jatuh = int(val)
            
    if hari_jatuh > 0:
        try:
            dt = datetime.datetime.strptime(tanggal_faktur, "%Y-%m-%d")
            return (dt + datetime.timedelta(days=hari_jatuh)).strftime("%Y-%m-%d")
        except ValueError:
            return tanggal_faktur
            
    return tanggal_faktur

