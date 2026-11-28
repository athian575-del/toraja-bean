# LAPORAN SIGN-OFF PENUTUPAN AUDIT & PERBAIKAN
> **Tanggal:** 10 November 2026  
> **Modul:** `M-BNK` (Import Mutasi Rekening Koran Bank)  
> **Berkas Terdampak:**  
> - [`banking/services/import_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/services/import_service.py)  
> - [`frontend-v2/src/pages/BankImportPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankImportPage.jsx)  
> - [`tests/test_bank_import_whitespace_dedup.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_bank_import_whitespace_dedup.py)  
> **Status Pengujian Regresi:** `15 PASSED` (`test_bank_import_whitespace_dedup.py` & `test_banking_regressions.py`)

---

## 1. ALASAN & LATAR BELAKANG

Perbaikan ini dilakukan untuk menutup celah struktural pada mekanisme deduplikasi dan validasi rantai saldo saat impor mutasi bank (`process_csv_import`):

1. **Kerapuhan Pencocokan Berbasis Teks (`keterangan`) Semata:**
   - Ekspor CSV BCA awal bulan vs akhir bulan sering mengalami pergeseran jumlah spasi internal pada kolom `keterangan`.
   - Selain spasi, sumber mutasi bank dapat berasal dari konversi PDF ke CSV yang menghasilkan perbedaan tanda baca atau pemotongan karakter pada `keterangan`, meskipun angka finansialnya (`tanggal`, `nominal`, `arah`, `saldo_setelah`) 100% merupakan transaksi yang sama.
   - Penggunaan `dict` tunggal pada fallback kunci finansial berisiko menimpa entri jika terjadi transaksi *ping-pong* (Debet $\rightarrow$ Kredit $\rightarrow$ Debet dengan nominal sama pada hari yang sama).
2. **Ketiadaan Kunci Gembok Rantai Saldo pada Tabel Database Produksi (*Post-Merge DB Continuity Lock*):**
   - Sebelumnya, sistem hanya memvalidasi rantai saldo berjalan (`running_balance`) di dalam file CSV secara terisolasi sebelum proses `INSERT`.
   - Sistem belum memvalidasi ulang apakah seluruh baris di tabel `bank_statements` database produksi (gabungan data lama + data baru) tetap membentuk rantai saldo berjalan yang utuh tanpa ada tanggal/baris yang terlewat (*gap*) dan selaras dengan `Saldo Akhir` snapshot CSV.
3. **Kebutuhan Inspeksi Visual Mandiri (*Human-in-the-Loop Validation*) Saat Hash Berbeda:**
   - Apabila ditemukan baris dengan kunci transisi angka `(tanggal, nominal, arah, saldo_setelah)` yang sudah ada di database namun `content_hash` / bunyi teks keterangannya berbeda, sistem wajib menahan transaksi (`rollback`) dan menampilkan daftar perbandingan berdampingan (*Keterangan Database* vs *Keterangan CSV*) beserta saran tindakan agar dapat diperiksa secara visual oleh pengguna sebelum disetujui.

---

## 2. LOGIKA SISTEM

1. **Normalisasi Kanonikal Whitespace pada `_content_hash_payload`:**
   Seluruh karakter whitespace (`\s+`) pada `keterangan` dan `cabang` dibersihkan sebelum pembentukan SHA-256 hash sehingga pergeseran spasi ekspor BCA menghasilkan hash yang 100% identik.
2. **Deduplikasi Berbasis Frekuensi Transisi Angka Murni (`Counter`):**
   - Setiap baris mutasi bank dengan `nominal > 0` secara matematis mengunci Saldo Sebelum dan Saldo Setelah sekaligus.
   - Sistem memuat riwayat `(tanggal, int(nominal), arah, int(saldo_setelah))` dari `bank_statements` ke dalam `existing_rows_by_fin_key` (`defaultdict(list)`) dan menghitung frekuensinya menggunakan `existing_fin_counts` (`Counter`).
   - Selama frekuensi kemunculan kunci finansial pada CSV (`seen_fin_counts[fin_key]`) $\le$ `existing_fin_counts[fin_key]`, baris tersebut mutlak diklasifikasikan sebagai **Duplikat (`DILEWATI`)** dan tidak akan pernah di-`INSERT` ulang ke database, sekaligus tetap mengizinkan transaksi *ping-pong* yang sah di hari yang sama.
3. **Mekanisme Peringatan Visual & Persetujuan (`hash_differences` & `approve_hash_diff`):**
   - Jika suatu baris terdeteksi sebagai duplikat berdasarkan transisi angka (`is_fin_transition_dup`), namun `content_hash`-nya berbeda dari baris yang tersimpan di database, sistem mencatat rincian perbedaan tersebut ke dalam `hash_differences` dengan saran: `"Dilewati sebagai Duplikat (Pertahankan data di database)"`.
   - Pada unggahan pertama (`approve_hash_diff=False`), sistem mengeksekusi `c.raw_conn().rollback()` dan mengembalikan daftar `hash_differences` ke UI `BankImportPage.jsx` (`ok: False, warning: True, requires_approval: True`).
   - Saat pengguna memeriksa tabel perbandingan di layar dan menekan tombol **"✅ Setujui Saran & Lanjutkan Import"**, baris duplikat tersebut tetap dilewati (`DILEWATI` / tidak ditumpuk), sementara baris transaksi baru yang sah disimpan ke database.
4. **Kunci Gembok Rantai Saldo Database Pasca-Gabung (*Post-Merge Database Continuity & Snapshot Lock*):**
   - Sebelum transaksi di-`COMMIT`, sistem menarik seluruh baris `bank_statements` pada rekening dan periode terkait (`ORDER BY tanggal ASC, index_id ASC`).
   - Sistem memverifikasi baris demi baris bahwa $\text{Saldo Setelah}_{i-1} \pm \text{Nominal}_i == \text{Saldo Setelah}_i$. Jika ada 1 baris saja yang melompat/terlewat (misal kurang transaksi sore hari pada tanggal sebelumnya) atau terduplikasi, sistem langsung menolak dengan `ValueError` dan membatalkan seluruh transaksi (`rollback`).
   - Jika tanggal terakhir CSV mencakup tanggal paling akhir di database pada periode tersebut, `saldo_setelah` baris terakhir di database wajib sama persis dengan `Saldo Akhir` pada snapshot rekap CSV.

---

## 3. PERBANDINGAN KODE (OLD VS NEW)

### A. Backend Service — [`banking/services/import_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/services/import_service.py)

#### Kode Lama (Old):
```python
        existing_hashes = get_statement_hashes(c, acc['id'])
        existing_fin_keys = {
            (r['tanggal'], r['nominal'], r['arah'], r['saldo_setelah']): re.sub(r'\s+', '', str(r['keterangan'] or '')).upper()
            for r in c.execute(
                "SELECT tanggal, nominal, arah, saldo_setelah, keterangan FROM bank_statements "
                "WHERE account_id=? AND branch_id=?",
                (acc['id'], acc['branch_id'])
            ).fetchall()
        }

        for tx in transactions:
            ...
            nominal_sen = to_sen(tx['nominal'])
            saldo_setelah_sen = to_sen(tx['saldo_setelah'])
            fin_key = (tx['tanggal'], nominal_sen, tx['arah'], saldo_setelah_sen)

            is_duplicate = (chash in existing_hashes)
            if not is_duplicate and fin_key in existing_fin_keys:
                clean_tx_ket = re.sub(r'\s+', '', str(tx.get('keterangan') or '')).upper()
                if clean_tx_ket == existing_fin_keys[fin_key]:
                    is_duplicate = True

            if is_duplicate:
                baris_skip += 1
                details_list.append({
                    "tanggal": tx['tanggal'],
                    "keterangan": tx['keterangan'],
                    "nominal": tx['nominal'],
                    "arah": tx['arah'],
                    "status": "DILEWATI",
                    "alasan": "Duplikat (Sudah di-import)"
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

            existing_hashes.add(chash)
            existing_fin_keys[fin_key] = re.sub(r'\s+', '', str(tx.get('keterangan') or '')).upper()
            baris_baru += 1
```

#### Kode Baru (New):
```python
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
            ...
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
            ...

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
```

---

### B. Frontend UI — [`frontend-v2/src/pages/BankImportPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankImportPage.jsx)

#### Kode Lama (Old):
```javascript
  const handleUpload = async () => {
    if (!selectedKode) return setErrorMsg('Pilih rekening bank terlebih dahulu');
    if (!selectedFile) return setErrorMsg('Pilih file CSV mutasi BCA');

    setUploading(true);
    setErrorMsg('');
    setUploadResult(null);

    try {
      const res = await importBankCsv(selectedKode, selectedFile);
      
      const barisDitolak = (res.details || []).filter(x => x.status === 'DITOLAK').length;
      setUploadResult({
        baris_baru: res.baris_baru,
        baris_skip: res.baris_skip,
        baris_ditolak: barisDitolak
      });
```

#### Kode Baru (New):
```javascript
  const handleUpload = async (approveHashDiff = false) => {
    if (!selectedKode) return setErrorMsg('Pilih rekening bank terlebih dahulu');
    if (!selectedFile) return setErrorMsg('Pilih file CSV mutasi BCA');

    setUploading(true);
    setErrorMsg('');
    setUploadResult(null);
    if (!approveHashDiff) setPendingApproval(null);

    try {
      const fileToSend = approveHashDiff
        ? new File([selectedFile], '[APPROVED_HASH_DIFF]' + selectedFile.name, { type: selectedFile.type || 'text/csv' })
        : selectedFile;
      const res = await importBankCsv(selectedKode, fileToSend);
      if (res && res.ok === false && res.warning && res.requires_approval) {
        setPendingApproval(res);
        return;
      }
      setPendingApproval(null);
      
      const barisDitolak = (res.details || []).filter(x => x.status === 'DITOLAK').length;
      setUploadResult({
        baris_baru: res.baris_baru,
        baris_skip: res.baris_skip,
        baris_ditolak: barisDitolak
      });
```
