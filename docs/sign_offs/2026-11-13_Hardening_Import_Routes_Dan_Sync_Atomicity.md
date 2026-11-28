# Sign-Off: Hardening Modul Import & Atomisitas Sync Jurnal

- **Tanggal:** 2026-11-13
- **Berkas Terkait:**
  - `routes/import_routes.py` (`import_tukang`, `import_ter`, `import_sync`)
  - `tests/test_fixes_2_3_4.py` (`test_import_routes_hardening_tukang_ter_and_sync_atomicity`)
- **Status Verifikasi:** `py -m pytest tests/test_fixes_2_3_4.py -v` → **5 passed** (`3.42s`)

---

## 1. Alasan & Latar Belakang

Audit lanjutan pada berkas [routes/import_routes.py](../../routes/import_routes.py) menemukan lima celah integritas data dan validasi akuntansi yang lolos dari perbaikan awal (`F-10`):

1. **`import_sync` berpotensi meninggalkan *orphan* `journal_header`:**
   Seluruh iterasi `for h in headers:` berada di dalam satu blok transaksi `with db() as c:` tanpa *savepoint* per dokumen. Jika `INSERT INTO journal_header` berhasil lalu salah satu `INSERT INTO journal_lines` gagal (misal pelanggaran FK `cost_center` atau kolom `coa_kode` invalid), blok `except Exception` hanya mencatat `skipped` dan melanjutkan loop — sehingga baris `journal_header` yatim ikut ter-commit.
2. **Fallback `branch_id = 0` (`SYSTEM_ROOT`) dan inkonsistensi header–baris pada `import_sync`:**
   Meskipun sudah terdapat kontrak `[BRANCH-IDENTITY CONTRACT]`, implementasinya memakai `h.get("branch_id", 0)` dan `l.get("branch_id", 0)` tanpa memvalidasi bahwa `branch_id` bersifat eksplisit (`> 0`) dan konsisten antara header serta semua baris jurnal.
3. **Tabrakan indeks unik `idx_jh_source` akibat `source_kode: null` & ketimpangan metadata/counter di `import_sync`:**
   - `str(h.get("source_kode", ""))` mengubah JSON `null` (`None`) menjadi string literal `"None"`, yang bersama `source_type = "OFFLINE_SYNC"` menyebabkan dokumen kedua dengan `source_kode: null` gagal pada `UNIQUE INDEX idx_jh_source` ([migrations/runner.py](../../migrations/runner.py#L577-L579)).
   - `no_ref_eksternal` selalu ditimpa dengan `no_dokumen` meskipun payload mengirim nilai `no_ref_eksternal` sendiri.
   - `invalid_coa` menambahkan entri ke `results["errors"]` tanpa menaikkan `results["skipped"]`.
   - Duplikasi `sum(l.get("debit", 0) ...)` sebelum blok `try:` dapat melempar `TypeError` (HTTP 500) jika payload memiliki `debit: null`.
4. **`import_tukang` men-hardcode `branch_id = 0` pada `labor_members`:**
   Variabel `current_branch = assert_head_branch(c, "Master Data")` sudah diambil dan dipakai untuk `workers`, namun `INSERT INTO labor_members` tetap mengisi nilai konstan `0`.
5. **`import_ter` meloloskan tanggal `berlaku_mulai` invalid & memakai aritmetika `float`:**
   Format tanggal `YYYY-MM-DD` hanya diuji lewat `datetime.strptime` di dalam loop SCD2 (yang menelan exception lewat `_log.error`), sehingga baris bertanggal invalid tetap ter-`INSERT` ke `tax_ter_rates`. Selain itu parsing nominal Rp dan tarif memakai `float` alih-alih `Decimal` dan `to_sen()`.

---

## 2. Logika Sistem

1. **Atomisitas Per Dokumen (`SAVEPOINT`) di `import_sync`:**
   - Transaksi write dibuka eksplisit dengan `c.begin_write()` di awal `with db() as c:`.
   - Setiap dokumen membungkus fase `INSERT INTO journal_header` + `INSERT INTO journal_lines` dengan `SAVEPOINT sp_import_sync_doc`.
   - Jika `IntegrityError` pada header atau `Exception` pada baris terjadi, eksekusi menjalankan `ROLLBACK TO SAVEPOINT sp_import_sync_doc` dan `RELEASE SAVEPOINT sp_import_sync_doc` (kompatibel dengan SQLite dan PostgreSQL), lalu menaikkan `results["skipped"]` tanpa mencemari tabel `journal_header`.
2. **Penegakan Identitas Cabang & Presisi Zero-Sum (`import_sync`):**
   - Helper `_parse_positive_branch_id` dan `_resolve_sync_branch_id` menolak `branch_id` kosong, boolean, `<= 0`, atau berbeda antara header dan baris jurnal.
   - Helper `_normalize_sync_lines` memusatkan validasi tipe integer non-negatif dan keseimbangan PSAK (`sum(debit_sen) == sum(kredit_sen)`) di dalam satu jalur validasi.
   - `source_kode: None` dinormalisasi ke string kosong `""` (aman terhadap indeks parsial `idx_jh_source WHERE source_type != '' AND source_kode != ''`), sementara `no_ref_eksternal` payload tetap dipertahankan jika terisi.
3. **Kepatuhan Node & Domain Pada `import_tukang` & `import_ter`:**
   - `labor_members.branch_id` menerima `current_branch` dari `assert_head_branch`.
   - `import_ter` memvalidasi `datetime.strptime(berlaku_mulai, "%Y-%m-%d")`, menggunakan `Decimal`/`to_sen` (`rate_bp` integer basis points), serta menegakkan batas constraint `chk_ter_range` dan `chk_ter_rate` di layer parsing sebelum menyentuh database.

*(Catatan Ruang Lingkup: `export_sync` tetap dibiarkan tanpa filter `current_branch_id` sesuai desain ekspor lintas-prefix di `routes/__init__.py`, dan `get_request_status` di `routes/misc_api.py` tetap tidak diubah karena skema `idempotency_keys` berada di berkas frozen `migrations/runner.py` serta penggunaan UUID v4 `crypto.randomUUID()` memadai untuk konteks ERP internal saat ini.)*

---

## 3. Perbandingan (Old vs New)

### A. `import_tukang` — `branch_id` pada `labor_members` (`routes/import_routes.py`)

**Old:**
```python
                c.execute(
                    "INSERT INTO labor_members"
                    "(group_id,worker_kode,nama,jabatan,is_active, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,0)",
                    (group_map[gkode], worker_kode, nama, jabatan,
                     1 if len(r) > 10 and str(r[10]).strip() in ('1','true','True','Aktif') else 0,
                     now, "import-excel", now, "import-excel")
                )
```

**New:**
```python
                c.execute(
                    "INSERT INTO labor_members"
                    "(group_id,worker_kode,nama,jabatan,is_active, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (group_map[gkode], worker_kode, nama, jabatan,
                     1 if len(r) > 10 and str(r[10]).strip() in ('1','true','True','Aktif') else 0,
                     now, "import-excel", now, "import-excel", current_branch)
                )
```

### B. `import_ter` — Validasi Tanggal & Presisi `Decimal` (`routes/import_routes.py`)

**Old:**
```python
    for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not r or not r[0] or not r[1]: continue
        try:
            kode_ter = str(r[0]).strip()
            kategori_ter = str(r[1]).strip().upper()
            frekuensi = str(r[2]).strip().upper()
            if kategori_ter not in ('A', 'B', 'C', 'HARIAN') or frekuensi not in ('BULANAN', 'HARIAN'):
                results["skipped"] += 1; results["errors"].append(f"Baris {i}: Kategori/Frekuensi tidak valid")
                continue
            
            bawah_rp = int(float(str(r[3]).strip() or 0))
            atas_rp = int(float(str(r[4]).strip() or 0))
            tarif_pct = float(str(r[5]).strip() or 0.0)
            berlaku_mulai = str(r[6]).strip()

            min_bruto_sen = bawah_rp * 100
            max_bruto_sen = atas_rp * 100
            rate_bp = int(round(tarif_pct * 100))

            groups_to_close.add((kategori_ter, frekuensi, berlaku_mulai))
            rows_to_insert.append({
                "kode_ter": kode_ter, "kategori_ter": kategori_ter, "tipe_frekuensi": frekuensi,
                "min_bruto_sen": min_bruto_sen, "max_bruto_sen": max_bruto_sen, "rate_bp": rate_bp,
                "berlaku_mulai": berlaku_mulai
            })
        except Exception as e:
            results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
```

**New:**
```python
    for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not r or not r[0] or not r[1]: continue
        try:
            kode_ter = str(r[0]).strip()
            kategori_ter = str(r[1]).strip().upper()
            frekuensi = str(r[2] or '').strip().upper()
            if kategori_ter not in ('A', 'B', 'C', 'HARIAN') or frekuensi not in ('BULANAN', 'HARIAN'):
                results["skipped"] += 1; results["errors"].append(f"Baris {i}: Kategori/Frekuensi tidak valid")
                continue

            bawah_dec = Decimal(str(r[3] if r[3] is not None else 0).strip() or '0')
            atas_dec = Decimal(str(r[4] if r[4] is not None else 0).strip() or '0')
            tarif_dec = Decimal(str(r[5] if r[5] is not None else 0).strip() or '0')
            berlaku_mulai = str(r[6] or '').strip()
            datetime.strptime(berlaku_mulai, "%Y-%m-%d")

            min_bruto_sen = to_sen(bawah_dec)
            max_bruto_sen = to_sen(atas_dec)
            rate_bp = int((tarif_dec * Decimal("100")).to_integral_value())

            if min_bruto_sen < 0 or max_bruto_sen < 0:
                raise ValueError("Batas bruto tidak boleh negatif")
            if max_bruto_sen != 0 and max_bruto_sen < min_bruto_sen:
                raise ValueError("Batas atas bruto harus >= batas bawah bruto (atau 0 untuk tak terhingga)")
            if not (0 <= rate_bp <= 10000):
                raise ValueError("Tarif harus berada di antara 0% dan 100%")

            groups_to_close.add((kategori_ter, frekuensi, berlaku_mulai))
            rows_to_insert.append({
                "kode_ter": kode_ter, "kategori_ter": kategori_ter, "tipe_frekuensi": frekuensi,
                "min_bruto_sen": min_bruto_sen, "max_bruto_sen": max_bruto_sen, "rate_bp": rate_bp,
                "berlaku_mulai": berlaku_mulai
            })
        except (InvalidOperation, ValueError, TypeError, IndexError) as e:
            results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
```

### C. `import_sync` — Validasi `branch_id`, `source_kode`, Zero-Sum, & Rollback Savepoint (`routes/import_routes.py`)

**Old:**
```python
            # Validasi zero-sum
            total_debit = sum(l.get("debit", 0) for l in h_lines)
            total_kredit = sum(l.get("kredit", 0) for l in h_lines)
            
            if total_debit != total_kredit:
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} tidak balance (D: {total_debit}, K: {total_kredit})")
                continue
                
            try:
                # Insert header tanpa menyertakan ID (Auto Increment/Re-mapping)
                try:
                    import_date = h.get("tanggal")
                    if import_date:
                        c.lock_transaction_key(f"accounting-period:{str(import_date)[:7]}")
                    if is_period_locked(c, import_date):
                        results["skipped"] += 1
                        continue
                    invalid_coa = validate_coa(c, [l.get("coa_kode") for l in h_lines])
                    if invalid_coa:
                        results["errors"].append({"doc": no_dokumen, "invalid_coa": invalid_coa})
                        continue
...
                    c.execute("""
                        INSERT INTO journal_header
                        (kode, tanggal, modul, keterangan, is_void, void_at, void_by, void_reason, approved_by, branch_id, source_type, source_kode, created_at, created_by, updated_at, updated_by, no_ref_eksternal, reversal_of_kode)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        no_dokumen, h.get("tanggal"), h.get("modul"), h.get("keterangan", ""),
                        h.get("is_void", 0), h.get("void_at", ""), h.get("void_by", ""),
                        h.get("void_reason", ""), h.get("approved_by", ""), h.get("branch_id", 0),
                        h.get("source_type", "OFFLINE_SYNC"), str(h.get("source_kode", "")),
                        now, "system-sync", now, "system-sync",
                        no_dokumen, h.get("reversal_of_kode")
                    ))
                except c.integrity_error():
                    results["skipped"] += 1
                    continue
                
                # Insert lines menggunakan nilai integer sen yang sudah dinormalisasi
                for index, l in enumerate(normalized_lines, start=1):
                    c.execute("""
                        INSERT INTO journal_lines
                        (header_kode, id, coa_kode, debit, kredit, keterangan, cost_center, customer_kode, vendor_kode, employee_kode, worker_kode, created_at, created_by, updated_at, updated_by, branch_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        no_dokumen, index, l.get("coa_kode"), l["debit_sen"], l["kredit_sen"],
                        l.get("keterangan", ""), l.get("cost_center"), l.get("customer_kode"),
                        l.get("vendor_kode"), l.get("employee_kode"), l.get("worker_kode"),
                        now, "system-sync", now, "system-sync", l.get("branch_id", 0)
                    ))
                
                results["imported"] += 1
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} error: {str(e)}")
```

**New:**
```python
            try:
                import_date = h.get("tanggal")
                if import_date:
                    c.lock_transaction_key(f"accounting-period:{str(import_date)[:7]}")
                if is_period_locked(c, import_date):
                    results["skipped"] += 1
                    continue
                invalid_coa = validate_coa(c, [l.get("coa_kode") for l in h_lines])
                if invalid_coa:
                    results["skipped"] += 1
                    results["errors"].append({"doc": no_dokumen, "invalid_coa": invalid_coa})
                    continue

                normalized_lines = _normalize_sync_lines(h_lines)
                sync_branch_id = _resolve_sync_branch_id(h, normalized_lines)
            except (ValueError, TypeError) as e:
                results["skipped"] += 1
                results["errors"].append({"doc": no_dokumen, "error": str(e)})
                continue
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} error: {str(e)}")
                continue

            source_type = str(h.get("source_type") or "OFFLINE_SYNC").strip() or "OFFLINE_SYNC"
            raw_source_kode = h.get("source_kode")
            source_kode = "" if raw_source_kode is None else str(raw_source_kode).strip()
            raw_ext_ref = h.get("no_ref_eksternal")
            no_ref_eksternal = (
                str(raw_ext_ref).strip()
                if raw_ext_ref not in (None, "")
                else str(no_dokumen)
            )

            c.execute("SAVEPOINT sp_import_sync_doc")
            try:
                try:
                    c.execute("""
                        INSERT INTO journal_header
                        (kode, tanggal, modul, keterangan, is_void, void_at, void_by, void_reason, approved_by, branch_id, source_type, source_kode, created_at, created_by, updated_at, updated_by, no_ref_eksternal, reversal_of_kode)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        no_dokumen, h.get("tanggal"), h.get("modul"), h.get("keterangan", ""),
                        h.get("is_void", 0), h.get("void_at", ""), h.get("void_by", ""),
                        h.get("void_reason", ""), h.get("approved_by", ""), sync_branch_id,
                        source_type, source_kode,
                        now, "system-sync", now, "system-sync",
                        no_ref_eksternal, h.get("reversal_of_kode")
                    ))
                except c.integrity_error():
                    c.execute("ROLLBACK TO SAVEPOINT sp_import_sync_doc")
                    c.execute("RELEASE SAVEPOINT sp_import_sync_doc")
                    results["skipped"] += 1
                    continue
                
                for index, l in enumerate(normalized_lines, start=1):
                    c.execute("""
                        INSERT INTO journal_lines
                        (header_kode, id, coa_kode, debit, kredit, keterangan, cost_center, customer_kode, vendor_kode, employee_kode, worker_kode, created_at, created_by, updated_at, updated_by, branch_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        no_dokumen, index, l.get("coa_kode"), l["debit_sen"], l["kredit_sen"],
                        l.get("keterangan", ""), l.get("cost_center"), l.get("customer_kode"),
                        l.get("vendor_kode"), l.get("employee_kode"), l.get("worker_kode"),
                        now, "system-sync", now, "system-sync", sync_branch_id
                    ))
                
                c.execute("RELEASE SAVEPOINT sp_import_sync_doc")
                results["imported"] += 1
            except Exception as e:
                c.execute("ROLLBACK TO SAVEPOINT sp_import_sync_doc")
                c.execute("RELEASE SAVEPOINT sp_import_sync_doc")
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} error: {str(e)}")
```

