import logging
import re, csv, io
from core.money import from_sen, to_sen
from datetime import datetime
from decimal import Decimal

_log = logging.getLogger(__name__)


def parse_amount(s: str) -> Decimal:
    if s is None:
        raise ValueError("Nominal kosong")
    s = str(s).strip()
    if not s:
        raise ValueError("Nominal kosong")
    s = re.sub(r"\s+", "", s)
    s = s.replace(",", "")
    if s.count(".") > 1:
        s = s.replace(".", "", s.count(".") - 1)
    try:
        return Decimal(s)
    except Exception as exc:
        raise ValueError(f"Nominal tidak valid: {s!r}") from exc

def parse_bca_csv(content: str) -> dict:
    lines = content.splitlines()
    year = datetime.now().year
    for i, line in enumerate(lines[:6]):
        m = re.search(r'\b(20\d{2})\b', line)
        if m:
            year = int(m.group(1))
            break

    csv_no_rekening = ''
    header_text = '\n'.join(lines[:6])
    for candidate in re.findall(r'[\d][\d\- ]{7,}[\d]', header_text):
        digits = re.sub(r'\D', '', candidate)
        if len(digits) >= 8:
            csv_no_rekening = digits
            break

    footer_keywords = ['saldo awal', 'mutasi db', 'mutasi cr', 'mutasi debet', 'mutasi kredit',
                       'saldo akhir', 'opening balance', 'total debet', 'total kredit', 'closing balance']

    data_lines = []
    saldo_awal_val  = from_sen(0)
    saldo_akhir_val = from_sen(0)
    total_db_val    = from_sen(0)
    total_cr_val    = from_sen(0)
    controls_found = set()

    for i, line in enumerate(lines):
        if i < 6:
            continue
        low = line.lower()
        is_footer = any(kw in low for kw in footer_keywords)
        if is_footer:
            nums = re.findall(r'[\d,]+\.\d{2}', line)
            if nums:
                val = parse_amount(nums[-1])
                if 'saldo awal' in low or 'opening' in low:
                    saldo_awal_val = val
                    controls_found.add('saldo_awal')
                elif 'db' in low or 'debet' in low:
                    total_db_val = val
                    controls_found.add('total_db')
                elif 'cr' in low or 'kredit' in low:
                    total_cr_val = val
                    controls_found.add('total_cr')
                elif 'saldo akhir' in low or 'closing' in low:
                    saldo_akhir_val = val
                    controls_found.add('saldo_akhir')
            continue
        stripped = line.strip().strip('"').strip()
        if not stripped:
            continue
        data_lines.append(line)

    transactions = []
    rejected_rows = []
    reader = csv.reader(io.StringIO('\n'.join(data_lines)))
    for row_number, cols in enumerate(reader, start=1):
        cols = [c.strip().strip('"') for c in cols]
        if cols and cols[0].strip().lower() in {'tanggal transaksi', 'tanggal', 'date'}:
            continue
        if len(cols) < 4:
            rejected_rows.append({'row': row_number, 'reason': 'Jumlah kolom kurang dari 4'})
            continue
        tgl_raw   = cols[0].strip()
        ket       = cols[1].strip() if len(cols) > 1 else ''
        cabang    = cols[2].strip() if len(cols) > 2 else ''
        jumlah_raw = cols[3].strip() if len(cols) > 3 else ''
        saldo_raw  = cols[4].strip() if len(cols) > 4 else '0'
        if tgl_raw.upper() == 'PEND':
            continue
        m = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{4})$', tgl_raw)
        if m:
            dd, mm, yyyy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            m = re.match(r'^(\d{1,2})/(\d{1,2})$', tgl_raw)
            if not m:
                rejected_rows.append({'row': row_number, 'reason': f'Tanggal tidak valid: {tgl_raw}'})
                continue
            dd, mm, yyyy = int(m.group(1)), int(m.group(2)), year
        try:
            tanggal = datetime(yyyy, mm, dd).strftime("%Y-%m-%d")
        except ValueError:
            rejected_rows.append({'row': row_number, 'reason': f'Tanggal tidak valid: {tgl_raw}'})
            continue
        m2 = re.match(r'^([\d,]+\.\d{2})\s*(DB|CR)$', jumlah_raw, re.IGNORECASE)
        if not m2:
            rejected_rows.append({'row': row_number, 'reason': f'Jumlah/arah tidak valid: {jumlah_raw}'})
            continue
        try:
            nominal = parse_amount(m2.group(1))
            arah    = m2.group(2).upper()
            saldo_setelah = parse_amount(
                re.sub(r'[,\s]', '', saldo_raw.replace('.', '', saldo_raw.count('.')-1))
                if saldo_raw.count('.') > 1 else saldo_raw.replace(',', '')
            )
        except ValueError as exc:
            rejected_rows.append({'row': row_number, 'reason': str(exc)})
            continue
        transactions.append({
            'tanggal': tanggal,
            'keterangan': ket,
            'cabang': cabang,
            'nominal': nominal,
            'arah': arah,
            'saldo_setelah': saldo_setelah,
        })

    return {
        'year': year,
        'transactions': transactions,
        'saldo_awal': saldo_awal_val,
        'saldo_akhir': saldo_akhir_val,
        'total_db': total_db_val,
        'total_cr': total_cr_val,
        'csv_no_rekening': csv_no_rekening,
        'controls_found': sorted(controls_found),
        'rejected_rows': rejected_rows,
    }
