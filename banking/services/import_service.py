from collections import Counter, defaultdict
from datetime import datetime
import re
from core import db
from core.money import to_sen, from_sen
from core.numbering import generate_kode
from core.parsers.bank_parser import parse_bca_csv
from banking.repositories.account_repo import get_active_account_by_kode, get_account_by_no_rekening, insert_import_log
from banking.repositories.statement_repo import get_statement_hashes, insert_statement
import hashlib
from decimal import Decimal
import logging

_log = logging.getLogger(__name__)

def _content_hash_payload(
    account_id: int,
    tanggal: str,
    nominal: Decimal,
    arah: str,
    keterangan: str,
    cabang: str,
    saldo_setelah: Decimal,
) -> bytes:
    try:
        nominal_dec = nominal if isinstance(nominal, Decimal) else from_sen(nominal)
        saldo_setelah_dec = (
            saldo_setelah if isinstance(saldo_setelah, Decimal) else from_sen(saldo_setelah)
        )
    except Exception:
        _log.error("Unhandled exception", exc_info=True)
        nominal_dec = from_sen(0)
        saldo_setelah_dec = from_sen(0)
    nominal_q = nominal_dec.quantize(Decimal("0.01"))
    saldo_setelah_q = saldo_setelah_dec.quantize(Decimal("0.01"))
    norm_ket = re.sub(r'\s+', '', str(keterangan or '')).upper()
    norm_cabang = re.sub(r'\s+', '', str(cabang or '')).upper()
    raw = (
        f"{account_id}|{tanggal}|{nominal_q:.2f}|{arah}|"
        f"{norm_ket}|{norm_cabang}|{saldo_setelah_q:.2f}"
    )
    return raw.encode()


def content_hash(
    account_id: int,
    tanggal: str,
    nominal: Decimal,
    arah: str,
    keterangan: str,
    cabang: str,
    saldo_setelah: Decimal,
) -> str:
    return hashlib.sha256(
        _content_hash_payload(
            account_id, tanggal, nominal, arah, keterangan, cabang, saldo_setelah
        )
    ).hexdigest()

def process_csv_import(
    account_kode: str,
    filename: str,
    content: str,
    approve_hash_diff: bool = False,
):
    account_kode = account_kode.upper()
    if isinstance(filename, str) and filename.startswith("[APPROVED_HASH_DIFF]"):
        approve_hash_diff = True
        filename = filename[len("[APPROVED_HASH_DIFF]"):]

    with db() as c:
        from core.settings import get_current_branch_id, get_head_branch_id
        # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-01 / K-25)]
        # Catatan Audit: Pada DBV-87, bank_statements & bank_statement_imports memiliki FK komposit
        # (account_id, branch_id) -> bank_accounts(id, branch_id), sedangkan bank_accounts adalah
        # master HQ (branch_id = head_branch_id). Desain aktif mengunci impor mutasi di HQ sehingga
        # aman 100% di DBV-87. Pelepasan FK komposit ke REFERENCES bank_accounts(id) sudah tercatat
        # di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
        if get_current_branch_id(c) != get_head_branch_id(c):
            raise ValueError("Import mutasi bank hanya boleh dijalankan pada node Kantor Pusat")
        acc = get_active_account_by_kode(c, account_kode)
        if not acc:
            _log.error("Rekening bank tidak ditemukan untuk kode '%s'.", account_kode)
            raise ValueError("Rekening bank tidak ditemukan")

        # Serializes imports per account on PostgreSQL and reserves the SQLite
        # writer. The duplicate check and inserts therefore form one critical section.
        c.lock_transaction_key(f"bank-import:{acc['branch_id']}:{acc['id']}")

        parsed = parse_bca_csv(content)
        transactions = parsed['transactions']
        rejected_rows = parsed.get('rejected_rows', [])
        if rejected_rows:
            sample = '; '.join(
                f"baris {item['row']}: {item['reason']}" for item in rejected_rows[:5]
            )
            raise ValueError(
                f"Import ditolak: {len(rejected_rows)} baris CSV tidak valid. {sample}"
            )
        if not transactions:
            _log.error("Tidak ada transaksi yang bisa diparsing dari file CSV '%s'.", filename)
            raise ValueError("Tidak ada transaksi yang bisa diparsing dari file CSV ini")

        required_controls = {'saldo_awal', 'saldo_akhir', 'total_db', 'total_cr'}
        missing_controls = required_controls - set(parsed.get('controls_found', []))
        if missing_controls:
            raise ValueError(
                "Import ditolak: kontrol rekening koran tidak lengkap (" +
                ", ".join(sorted(missing_controls)) + ")"
            )

        parsed_db = sum((tx['nominal'] for tx in transactions if tx['arah'] == 'DB'), from_sen(0))
        parsed_cr = sum((tx['nominal'] for tx in transactions if tx['arah'] == 'CR'), from_sen(0))
        if parsed_db != parsed['total_db'] or parsed_cr != parsed['total_cr']:
            raise ValueError(
                "Import ditolak: total transaksi tidak sama dengan kontrol mutasi DB/CR pada CSV"
            )
        if parsed['saldo_awal'] + parsed_cr - parsed_db != parsed['saldo_akhir']:
            raise ValueError(
                "Import ditolak: saldo awal + kredit - debet tidak sama dengan saldo akhir"
            )

        running_balance = parsed['saldo_awal']
        for position, tx in enumerate(transactions, start=1):
            running_balance += tx['nominal'] if tx['arah'] == 'CR' else -tx['nominal']
            if running_balance != tx['saldo_setelah']:
                raise ValueError(
                    f"Import ditolak: saldo berjalan tidak cocok pada transaksi ke-{position}"
                )

        csv_norek    = parsed.get('csv_no_rekening', '')

        master_norek = re.sub(r'\D', '', acc.get('no_rekening', ''))
        if csv_norek and master_norek and csv_norek != master_norek:
            _log.warning("No. rekening di CSV '%s' tidak cocok dengan rekening yang dipilih '%s' untuk kode rekening '%s'.", csv_norek, acc.get('no_rekening'), account_kode)
            raise ValueError(f"No. rekening di CSV ({csv_norek}) tidak cocok dengan master rekening yang dipilih ({acc['no_rekening']})")

        baris_baru   = 0
        baris_skip   = 0
        periode_list = set()
        details_list = []  # Detailed results

        existing_hashes = get_statement_hashes(c, acc['id'])
        existing_rows_by_fin_key = defaultdict(list)
        for r in c.execute(
            "SELECT index_id, tanggal, nominal, arah, saldo_setelah, keterangan, content_hash "
            "FROM bank_statements "
            "WHERE account_id=? AND branch_id=? "
            "ORDER BY tanggal ASC, index_id ASC",
            (acc['id'], acc['branch_id'])
        ).fetchall():
            fk = (r['tanggal'], int(r['nominal']), r['arah'], int(r['saldo_setelah']))
            existing_rows_by_fin_key[fk].append(r)

        existing_fin_counts = Counter(
            {k: len(v) for k, v in existing_rows_by_fin_key.items()}
        )
        seen_fin_counts = Counter()
        hash_differences = []

        for tx in transactions:
            try:
                dt = datetime.strptime(tx['tanggal'], "%Y-%m-%d")
                periode = dt.strftime("%Y-%m")
            except Exception:
                _log.error("Unhandled exception", exc_info=True)
                _log.warning("Tanggal tidak valid '%s' pada baris transaksi: %s.", tx.get('tanggal'), tx.get('keterangan'))
                details_list.append({
                    "tanggal": tx.get('tanggal', ''),
                    "keterangan": tx.get('keterangan', ''),
                    "nominal": tx.get('nominal', from_sen(0)),
                    "arah": tx.get('arah', ''),
                    "status": "DITOLAK",
                    "alasan": "Tanggal tidak valid"
                })
                continue

            periode_list.add(periode)

            chash = content_hash(
                acc['id'], tx['tanggal'], tx['nominal'], tx['arah'],
                tx['keterangan'], tx['cabang'], tx['saldo_setelah'],
            )

            nominal_sen = to_sen(tx['nominal'])
            saldo_setelah_sen = to_sen(tx['saldo_setelah'])
            fin_key = (tx['tanggal'], nominal_sen, tx['arah'], saldo_setelah_sen)
            seen_fin_counts[fin_key] += 1
            occ_idx = seen_fin_counts[fin_key]

            is_exact_hash_dup = (chash in existing_hashes) and (occ_idx <= existing_fin_counts[fin_key])
            is_fin_transition_dup = (occ_idx <= existing_fin_counts[fin_key])
            is_duplicate = is_exact_hash_dup or is_fin_transition_dup

            if is_duplicate:
                baris_skip += 1
                alasan_skip = "Duplikat (Sudah di-import)"
                if is_fin_transition_dup and not is_exact_hash_dup:
                    matched_row = existing_rows_by_fin_key[fin_key][occ_idx - 1]
                    if (matched_row.get('content_hash') or '') != chash:
                        hash_differences.append({
                            "index_id_db": matched_row['index_id'],
                            "tanggal": tx['tanggal'],
                            "arah": tx['arah'],
                            "nominal": tx['nominal'],
                            "saldo_setelah": tx['saldo_setelah'],
                            "keterangan_db": matched_row['keterangan'],
                            "keterangan_csv": tx['keterangan'],
                            "saran": "Dilewati sebagai Duplikat (Pertahankan data di database)",
                        })
                        alasan_skip = (
                            "Disetujui sebagai Duplikat (Perbedaan teks keterangan diabaikan)"
                            if approve_hash_diff
                            else "Saran: Dilewati sebagai Duplikat (Perbedaan teks keterangan — menunggu persetujuan)"
                        )
                details_list.append({
                    "tanggal": tx['tanggal'],
                    "keterangan": tx['keterangan'],
                    "nominal": tx['nominal'],
                    "arah": tx['arah'],
                    "status": "DILEWATI",
                    "alasan": alasan_skip
                })
                continue

            index_id    = generate_kode(c, 'bank_statement', transaction_date=tx['tanggal'])
            flag_export = 1 if tx['arah'] == 'DB' else 0
            nominal_sen = to_sen(tx['nominal'])
            saldo_setelah_sen = to_sen(tx['saldo_setelah'])

            insert_statement(
                c, index_id, acc['id'], tx['tanggal'], tx['keterangan'],
                nominal_sen, tx['arah'], saldo_setelah_sen, flag_export, periode, chash
            )

            # Do not mutate pre-import existing_hashes / existing_fin_counts mid-loop
            # so legitimate same-day ping-pong transactions in the same CSV are preserved.
            baris_baru += 1
            details_list.append({
                "tanggal": tx['tanggal'],
                "keterangan": tx['keterangan'],
                "nominal": tx['nominal'],
                "arah": tx['arah'],
                "status": "DITERIMA",
                "alasan": "Transaksi Baru"
            })

        periode_list_sorted = sorted(periode_list)
        if periode_list_sorted:
            placeholders = ",".join("?" for _ in periode_list_sorted)
            db_rows = c.execute(
                f"SELECT index_id, tanggal, nominal, arah, saldo_setelah "
                f"FROM bank_statements "
                f"WHERE account_id=? AND branch_id=? AND periode IN ({placeholders}) "
                f"ORDER BY tanggal ASC, index_id ASC",
                (acc['id'], acc['branch_id'], *periode_list_sorted),
            ).fetchall()

            if db_rows:
                db_running_sen = int(db_rows[0]['saldo_setelah'])
                for row_idx in range(1, len(db_rows)):
                    curr_row = db_rows[row_idx]
                    mutasi_sen = (
                        int(curr_row['nominal'])
                        if curr_row['arah'] == 'CR'
                        else -int(curr_row['nominal'])
                    )
                    expected_saldo_sen = db_running_sen + mutasi_sen
                    actual_saldo_sen = int(curr_row['saldo_setelah'])
                    if actual_saldo_sen != expected_saldo_sen:
                        raise ValueError(
                            f"Import ditolak: rantai saldo di database tidak selaras pada tanggal "
                            f"{curr_row['tanggal']} (dokumen {curr_row['index_id']}). "
                            f"Pastikan tidak ada transaksi/tanggal yang terlewat dari mutasi sebelumnya."
                        )
                    db_running_sen = actual_saldo_sen

                csv_last_tgl = transactions[-1]['tanggal']
                csv_saldo_akhir_sen = to_sen(parsed['saldo_akhir'])
                if csv_last_tgl >= db_rows[-1]['tanggal']:
                    if int(db_rows[-1]['saldo_setelah']) != csv_saldo_akhir_sen:
                        raise ValueError(
                            "Import ditolak: saldo akhir mutasi di database tidak cocok dengan "
                            "Saldo Akhir pada rekap file CSV."
                        )

        if hash_differences and not approve_hash_diff:
            c.raw_conn().rollback()
            _log.info(
                "Impor untuk file '%s' ditunda: ditemukan %d perbedaan rincian teks keterangan (menunggu persetujuan).",
                filename,
                len(hash_differences),
            )
            return {
                "ok": False,
                "warning": True,
                "requires_approval": True,
                "message": (
                    f"Ditemukan {len(hash_differences)} baris mutasi dengan tanggal, nominal, "
                    f"arah mutasi, dan saldo akhir yang sama di database, namun teks keterangannya "
                    f"berbeda. Silakan baca daftar perbandingan di bawah ini dan setujui saran "
                    f"yang diajukan sebelum impor dilanjutkan."
                ),
                "hash_differences": hash_differences,
                "total": len(transactions),
                "baris_baru": baris_baru,
                "baris_skip": baris_skip,
                "saldo_awal": parsed['saldo_awal'],
                "saldo_akhir": parsed['saldo_akhir'],
                "details": details_list,
            }
        insert_import_log(
            c, acc['id'], filename,
            periode_list_sorted[0] if periode_list_sorted else '',
            periode_list_sorted[-1] if periode_list_sorted else '',
            to_sen(parsed['saldo_awal']), to_sen(parsed['saldo_akhir']),
            to_sen(parsed['total_db']), to_sen(parsed['total_cr']),
            len(transactions), baris_baru, baris_skip
        )

        _log.info("Impor selesai sukses untuk file '%s'. Baru: %d, Dilewati: %d, Total: %d.", filename, baris_baru, baris_skip, len(transactions))

    return {
        "ok": True,
        "total": len(transactions),
        "baris_baru": baris_baru,
        "baris_skip": baris_skip,
        "saldo_awal": parsed['saldo_awal'],
        "saldo_akhir": parsed['saldo_akhir'],
        "details": details_list,
        "hash_differences": hash_differences,
    }
