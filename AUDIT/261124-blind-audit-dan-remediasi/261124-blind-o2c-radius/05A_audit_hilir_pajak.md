# LAPORAN AUDIT HILIR BAGIAN A: BUKU PEMBANTU PAJAK (TAX LEDGER), CUT-OFF MASA PAJAK, KEPATUHAN NPWP & SETORAN PAJAK KOMERSIAL
**Kode Berkas:** `05A_audit_hilir_pajak.md`  
**Fokus Audit:** Radius O2C Hilir Bagian A — Buku Pembantu Pajak (`tax_ledger_entries`), Logika Cut-Off Masa Pajak Tanpa Kolom Tanggal Fisik, Rekonsiliasi 6 Jalur PPN Keluaran vs GL, Mekanisme Setoran Pajak Komersial (`commercial_tax_settlement_service.py`), Anti-Double-Settlement, Integritas Guard Void Hulu, dan Penegakan Kepatuhan NPWP.  
**Mode Operasional:** STRICT READ-ONLY AUDIT (0 mutasi kode, 0 perubahan skema DBV-87, pembacaan DB via `mode=ro`).  
**Tanggal Audit:** 2026-11-24  

---

## BAGIAN 1: BUKTI INTEGRITAS AWAL & DDL AKTUAL TABEL PAJAK (`mode=ro`)

### 1.1. Verifikasi Integritas Database Production SEBELUM Audit
Pemeriksaan sidik jari kriptografis SHA256 pada berkas database fisik produksi `dbx\coffee - REMBRANDT.db` dilakukan sebelum audit dimulai dengan hasil identik terhadap patokan integritas:
- **Expected SHA256:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Output Terminal Mentah SEBELUM:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

### 1.2. Ekstraksi DDL Fisik Aktual Tabel-Tabel Pajak dari Production DB (`mode=ro`)
Ekstraksi dilakukan langsung dari `sqlite_master` menggunakan URI `file:dbx/coffee - REMBRANDT.db?mode=ro`:

#### A. Tabel `tax_ledger_entries` (Buku Pembantu Pajak Transaksional)
```sql
CREATE TABLE tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```
> **Temuan Kritis DDL:** Tabel `tax_ledger_entries` **TIDAK MEMILIKI KOLOM `tanggal` FISIK TRANSAKSI**. Kolom penanggalan yang ada hanyalah `created_at` (timestamp sistem insert). Hubungan dengan tanggal akuntansi bergantung sepenuhnya pada pemetaan referensi dokumen/jurnal melalui `link_01`, `no_dokumen`, dan JSON di `link_02`.

#### B. Tabel `tax_rates` (Master Tarif Pajak)
```sql
CREATE TABLE tax_rates (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        jenis           TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        tarif_bp        INTEGER NOT NULL DEFAULT 0,
        coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        berlaku_mulai   TEXT NOT NULL,
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```

#### C. Tabel `tax_jenis` (Klasifikasi Jenis Pajak)
```sql
CREATE TABLE tax_jenis (
        kode         TEXT PRIMARY KEY NOT NULL,
        label        TEXT NOT NULL,
        requires_pkp INTEGER NOT NULL DEFAULT 0,
        is_active    INTEGER NOT NULL DEFAULT 1,
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        anchor_1     TEXT DEFAULT NULL,
        anchor_2     TEXT DEFAULT NULL,
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by   TEXT DEFAULT 'system',
        updated_at   TEXT DEFAULT NULL,
        updated_by   TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```

#### D. Tabel `tax_settlement_header` (Header Dokumen Penyetoran Pajak)
```sql
CREATE TABLE tax_settlement_header (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        periode                  TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        status                   TEXT DEFAULT 'Draft',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        version                  INTEGER NOT NULL DEFAULT 1,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        created_at               TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL
    );
```
> **Konvensi Kolom Polimorfik:**  
> - `anchor_1`: Menampung domain penyetoran (`'PAYROLL'` atau `'COMMERCIAL'`).  
> - `anchor_2`: Menampung kategori pajak komersial (`'PPN'`, `'PPH_AP'`, `'PB1'`, `'UMKM_FINAL'`).  
> - `link_01`: Menampung nomor bukti setor negara (NTPN / Kode Billing).  
> - `link_02`: Menampung ringkasan moneter JSON (`grand_total_sen`, `ppn_keluaran_sen`, `ppn_masukan_sen`, dll.).

#### E. Tabel `tax_settlement_lines` (Baris Rincian Penyetoran Pajak)
```sql
CREATE TABLE tax_settlement_lines (
        header_kode        TEXT NOT NULL REFERENCES tax_settlement_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        source_type        TEXT NOT NULL,
        source_kode        TEXT NOT NULL,
        person_kode        TEXT NOT NULL,
        kat_emp            TEXT NOT NULL,
        nominal_bruto_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_bruto_sen >= 0),
        pot_bpjs_kes_sen       INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_kes_sen >= 0),
        pot_bpjs_tk_sen        INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_tk_sen >= 0),
        pot_pph21_sen          INTEGER NOT NULL DEFAULT 0 CHECK (pot_pph21_sen >= 0),
        beban_bpjs_kes_er_sen  INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_kes_er_sen >= 0),
        beban_bpjs_tk_er_sen   INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_tk_er_sen >= 0),
        branch_id              INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1               TEXT DEFAULT NULL,
        anchor_2               TEXT DEFAULT NULL,
        created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by             TEXT DEFAULT 'system',
        updated_at             TEXT DEFAULT NULL,
        updated_by             TEXT DEFAULT NULL,
        link_01                TEXT DEFAULT NULL,
        link_02                TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```
> **Pemisahan Domain Garis Bersih (Zero Payroll Pollution):** Pada penyetoran pajak komersial, keenam kolom moneter payroll (`nominal_bruto_sen` s/d `beban_bpjs_tk_er_sen`) diisi `0`. Data komersial disimpan pada: `anchor_1` (`tax_rate_kode`), `anchor_2` (`coa_kode`), `link_01` (`journal_kode_sumber`), dan `link_02` (JSON metadata `dpp_sen`, `tax_nominal_sen`, `tle_ids`, `modul_sumber`).

#### F. Tabel `sales_invoice_line_taxes` & `purchase_invoice_line_taxes`
```sql
CREATE TABLE sales_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );

CREATE TABLE purchase_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );
```

---

## BAGIAN 2: BEDAH VERBATIM CORE PAJAK (`core/tax_helper.py`, `core/tax_policy.py`, `core/commercial_tax_settlement_service.py`)

### 2.1. Pencatatan Subledger Pajak & Resolusi Kolom `journal_kode` / `link_01`
Berkas: `core/tax_helper.py`, baris 174–241:
```python
def record_tax_ledger_entry(c, payload: Dict[str, Any], allow_offset: bool = False) -> int:
    """
    Mencatat transaksi ke dalam tax_ledger_entries untuk keperluan
    pelaporan e-SPT/e-Bupot terpisah dari Buku Besar riil.

    Args:
        c: Database cursor
        payload: Dictionary berisi:
            - no_dokumen (str)
            - modul_sumber (str)
            - partner_kode (str)
            - npwp_saat_transaksi (str)
            - dpp_sen (int)
            - tarif_bps (int)
            - tax_nominal_sen (int)
            - tax_jenis_kode (str)
            - branch_id (int, default current branch)
            - journal_kode / link_01 (str, optional)
            - link_02 (str, optional)
        allow_offset: bool, default False. Jika True, mengizinkan dpp_sen dan tax_nominal_sen bernilai negatif untuk pembalik/offset resmi.

    Returns:
        int: ID baris yang baru disisipkan.
    """
    from core.settings import get_current_branch_id
    branch_id_val = payload.get("branch_id")
    if not branch_id_val or branch_id_val == 0:
        branch_id_val = get_current_branch_id(c)
    link_01_val = payload.get("journal_kode") or payload.get("link_01") or None
    link_02_val = payload.get("link_02") or None

    dpp_sen = payload.get("dpp_sen", 0)
    tarif_bps = payload.get("tarif_bps", 0)
    tax_nominal_sen = payload.get("tax_nominal_sen", 0)

    if not allow_offset:
        if dpp_sen < 0 or tarif_bps < 0 or tax_nominal_sen < 0:
            raise ValueError("dpp_sen, tarif_bps, dan tax_nominal_sen tidak boleh negatif.")
    else:
        if tarif_bps < 0:
            raise ValueError("tarif_bps tidak boleh negatif.")

    sql = """
    INSERT INTO tax_ledger_entries (
        no_dokumen, modul_sumber, partner_kode, npwp_saat_transaksi,
        dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id, link_01, link_02, created_by
    ) VALUES (
        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
    )
    """
    created_by_val = (payload.get("created_by") or "").strip() or "system"
    params = (
        payload.get("no_dokumen", ""),
        payload.get("modul_sumber", ""),
        payload.get("partner_kode", ""),
        payload.get("npwp_saat_transaksi", ""),
        dpp_sen,
        tarif_bps,
        tax_nominal_sen,
        payload.get("tax_jenis_kode", ""),
        branch_id_val,
        link_01_val,
        link_02_val,
        created_by_val,
    )
    return c.execute(sql + " RETURNING id", params).scalar()
```
> **Temuan Kritis Jalur Data:**
> 1. Pada baris 202: `link_01_val = payload.get("journal_kode") or payload.get("link_01") or None`. Caller yang mengirim `"journal_kode"` (seperti `contractor_billing_api.py:2056` dan `customer_dp_api.py:699`) nilainya disimpan fisik ke kolom `link_01`.
> 2. **Potensi Tabrakan Prioritas:** Jika caller mengirim `"journal_kode"` DAN `"link_01"` sekaligus (seperti pada `customer_dp_api.py:712-714`), operator `or` mengevaluasi `payload.get("journal_kode")` terlebih dahulu, sehingga string yang dikirim pada key `"link_01"` diabaikan.

---

### 2.2. Reversal Subledger Non-Destructive & Pencegahan Double-Reversal
Berkas: `core/tax_helper.py`, baris 243–345:
```python
# [OVERRIDE FROZEN FILE — TIKET T-07 K-10: Append-Only Non-Destructive Tax Ledger Reversal]
def reverse_tax_ledger_entries(
    c,
    *,
    modul_sumber_in: tuple[str, ...],
    branch_id: int,
    no_dokumen: Optional[str] = None,
    link_01: Optional[str] = None,
    reversal_ref: str = "",
    created_by: str = "",
) -> List[Dict[str, Any]]:
    """
    Membatalkan baris aktif pada `tax_ledger_entries` secara non-destructive
    dengan menyisipkan entri pembalik (append-only offset) tanpa DELETE FROM.
    """
    doc_val = no_dokumen.strip() if isinstance(no_dokumen, str) else no_dokumen
    link_val = link_01.strip() if isinstance(link_01, str) else link_01
    if not doc_val and not link_val:
        raise ValueError("Minimal salah satu dari 'no_dokumen' atau 'link_01' wajib diisi.")

    allowed_moduls = {str(m).strip() for m in modul_sumber_in if str(m).strip()}
    if not allowed_moduls:
        return []

    if doc_val and link_val:
        raw_rows = c.execute(
            "SELECT * FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND link_01 = ? AND branch_id = ? "
            "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
            "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
            "ORDER BY id ASC",
            (doc_val, link_val, branch_id),
        ).fetchall()
    elif doc_val:
        raw_rows = c.execute(
            "SELECT * FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? "
            "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
            "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
            "ORDER BY id ASC",
            (doc_val, branch_id),
        ).fetchall()
    else:
        raw_rows = c.execute(
            "SELECT * FROM tax_ledger_entries "
            "WHERE link_01 = ? AND branch_id = ? "
            "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
            "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
            "ORDER BY id ASC",
            (link_val, branch_id),
        ).fetchall()

    matched_rows = [
        dict(r) for r in raw_rows if (dict(r).get("modul_sumber") or "") in allowed_moduls
    ]
    if not matched_rows:
        return []

    existing_rev_rows = c.execute(
        "SELECT link_02 FROM tax_ledger_entries "
        "WHERE branch_id = ? AND COALESCE(modul_sumber, '') LIKE '%_void'",
        (branch_id,),
    ).fetchall()
    already_reversed_ids = set()
    for rev_r in existing_rev_rows:
        raw_l2 = dict(rev_r).get("link_02")
        if raw_l2:
            try:
                parsed_l2 = json.loads(raw_l2) if isinstance(raw_l2, str) else raw_l2
                if isinstance(parsed_l2, dict) and parsed_l2.get("original_tax_entry_id") is not None:
                    already_reversed_ids.add(int(parsed_l2["original_tax_entry_id"]))
            except Exception:
                pass

    pending_rows = [te for te in matched_rows if te.get("id") not in already_reversed_ids]
    actor_val = (created_by or "").strip() or "system"

    for te in pending_rows:
        orig_doc = te.get("no_dokumen") or ""
        orig_modul = te.get("modul_sumber") or ""
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": f"REV-{orig_doc}",
                "modul_sumber": f"{orig_modul}_void",
                "partner_kode": te.get("partner_kode") or "",
                "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
                "dpp_sen": -int(te.get("dpp_sen") or 0),
                "tarif_bps": int(te.get("tarif_bps") or 0),
                "tax_nominal_sen": -int(te.get("tax_nominal_sen") or 0),
                "tax_jenis_kode": te.get("tax_jenis_kode") or "",
                "branch_id": te.get("branch_id") or branch_id,
                "link_01": reversal_ref or te.get("link_01"),
                "link_02": json.dumps({
                    "reversal_of_doc": orig_doc,
                    "original_tax_entry_id": te.get("id"),
                    "original_link_02": te.get("link_02"),
                }),
                "created_by": actor_val,
            },
            allow_offset=True,
        )

    return pending_rows
```
> **Analisis Ketahanan Double-Reversal:**
> Pada baris 300–316, fungsi memindai seluruh entri pembalik aktif pada cabang terkait dan mengekstrak `original_tax_entry_id` dari JSON `link_02`. Setiap entri asli yang ID-nya sudah tercatat dalam `already_reversed_ids` disaring keluar (`pending_rows = [te for te in matched_rows if te.get("id") not in already_reversed_ids]`). Jika fungsi dipanggil kedua kali atas dokumen yang sama, `pending_rows` bernilai kosong (`[]`), sehingga **MUTLAK AMAN DARI DOUBLE-REVERSAL**.

---

### 2.3. Resolusi Tanggal Akuntansi Subledger & Pairing Void Lintas Bulan
Berkas: `core/commercial_tax_settlement_service.py`, baris 125–300:
```python
def _resolve_ledger_entries(
    c,
    branch_id: int,
    modul_sumber_in: tuple[str, ...],
    tax_jenis_kode: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list[dict]:
    """Ambil baris tax_ledger_entries, resolve tanggal akuntansi asli & pasangkan baris void (REV-)."""
    ph = ",".join("?" for _ in modul_sumber_in)
    tax_upper = tax_jenis_kode.upper()
    query = f"""
        SELECT tle.*
        FROM tax_ledger_entries tle
        LEFT JOIN journal_header jh_l1
               ON jh_l1.branch_id = tle.branch_id
              AND jh_l1.kode = TRIM(tle.link_01)
        WHERE tle.branch_id = ?
          AND UPPER(COALESCE(tle.tax_jenis_kode, '')) = ?
          AND tle.modul_sumber IN ({ph})
    """
    params: list[Any] = [branch_id, tax_upper, *modul_sumber_in]
    if start_date and end_date:
        norm_tle = "(CASE WHEN substr(tle.no_dokumen, 1, 4) = 'REV-' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END)"
        norm_other = "(CASE WHEN substr(tle_o.no_dokumen, 1, 4) = 'REV-' THEN substr(tle_o.no_dokumen, 5) ELSE tle_o.no_dokumen END)"
        query += f"""
          AND (
              jh_l1.kode IS NULL
              OR (substr(jh_l1.tanggal, 1, 10) >= ? AND substr(jh_l1.tanggal, 1, 10) <= ?)
              OR EXISTS (
                  SELECT 1
                  FROM tax_ledger_entries tle_o
                  LEFT JOIN journal_header jh_o
                         ON jh_o.branch_id = tle_o.branch_id
                        AND jh_o.kode = TRIM(tle_o.link_01)
                  WHERE tle_o.branch_id = tle.branch_id
                    AND UPPER(COALESCE(tle_o.tax_jenis_kode, '')) = ?
                    AND tle_o.modul_sumber IN ({ph})
                    AND (jh_o.kode IS NULL OR (substr(jh_o.tanggal, 1, 10) >= ? AND substr(jh_o.tanggal, 1, 10) <= ?))
                    AND {norm_other} = {norm_tle}
              )
          )
        """
        params.extend([start_date, end_date, tax_upper, *modul_sumber_in, start_date, end_date])
    query += " ORDER BY tle.id ASC"
    raw_rows = c.execute(query, tuple(params)).fetchall()
    entries = [dict(r) for r in raw_rows]
    if not entries:
        return []

    jnl_kodes: set[str] = set()
    pi_docs: set[str] = set()
    si_docs: set[str] = set()
    pay_docs: set[str] = set()
    kw_docs: set[str] = set()

    for e in entries:
        meta = _parse_json_dict(e.get("link_02"))
        e["_meta"] = meta
        l1 = (e.get("link_01") or "").strip()
        if l1:
            jnl_kodes.add(l1)
        if meta.get("journal_kode"):
            jnl_kodes.add(str(meta["journal_kode"]).strip())
        doc = _base_doc(e.get("no_dokumen") or "")
        mb = _base_modul(e.get("modul_sumber") or "")
        if doc:
            if mb == "purchase":
                pi_docs.add(doc)
            elif mb == "sales":
                si_docs.add(doc)
            elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
                pay_docs.add(doc)
            elif mb in ("contractor_billing", "contractor_billing_retention"):
                kw_docs.add(doc)
            elif mb == "customer_dp_apply":
                if meta.get("invoice_kode"):
                    si_docs.add(str(meta["invoice_kode"]).strip())
                if meta.get("kwitansi_kode"):
                    kw_docs.add(str(meta["kwitansi_kode"]).strip())
                if meta.get("dp_kode"):
                    pay_docs.add(str(meta["dp_kode"]).strip())

    jnl_dates = _fetch_journal_dates(c, jnl_kodes, branch_id)
    pi_dates = _fetch_doc_dates(c, "purchase_invoices", pi_docs, branch_id)
    si_dates = _fetch_doc_dates(c, "sales_invoices", si_docs, branch_id)
    pay_dates = _fetch_doc_dates(c, "payment_in_header", pay_docs, branch_id)
    kw_dates = _fetch_doc_dates(c, "kwitansi", kw_docs, branch_id)

    for e in entries:
        meta = e["_meta"]
        l1 = (e.get("link_01") or "").strip()
        meta_jnl = str(meta.get("journal_kode") or "").strip()
        doc = _base_doc(e.get("no_dokumen") or "")
        mb = _base_modul(e.get("modul_sumber") or "")

        resolved_date = ""
        if l1 and l1 in jnl_dates:
            resolved_date = jnl_dates[l1]
            e["_journal_kode"] = l1
        elif meta_jnl and meta_jnl in jnl_dates:
            resolved_date = jnl_dates[meta_jnl]
            e["_journal_kode"] = meta_jnl
        else:
            e["_journal_kode"] = ""
            if mb == "purchase":
                resolved_date = pi_dates.get(doc, "")
            elif mb == "sales":
                resolved_date = si_dates.get(doc, "")
            elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
                resolved_date = pay_dates.get(doc, "")
            elif mb in ("contractor_billing", "contractor_billing_retention"):
                resolved_date = kw_dates.get(doc, "")
            elif mb == "customer_dp_apply":
                resolved_date = (
                    si_dates.get(str(meta.get("invoice_kode") or "").strip(), "")
                    or kw_dates.get(str(meta.get("kwitansi_kode") or "").strip(), "")
                    or pay_dates.get(str(meta.get("dp_kode") or "").strip(), "")
                )

        e["_tanggal"] = resolved_date
        e["_orig_doc"] = doc
        e["_base_modul"] = mb

    # Pairing non-void vs void entries di Python (termasuk void lintas bulan)
    non_voids = [e for e in entries if not _is_void_ledger_entry(e)]
    voids = [e for e in entries if _is_void_ledger_entry(e)]

    by_id = {int(e["id"]): e for e in non_voids}
    non_void_by_key: dict[tuple[str, str], list[dict]] = {}
    for oe in non_voids:
        non_void_by_key.setdefault((oe["_orig_doc"], oe["_base_modul"]), []).append(oe)

    cancelled_orig_ids: set[int] = set()
    matched_void_ids: set[int] = set()

    for ve in voids:
        meta = ve["_meta"]
        orig_id = meta.get("original_tax_entry_id")
        if orig_id is not None:
            try:
                oid = int(orig_id)
            except (TypeError, ValueError):
                oid = None
            if oid and oid in by_id and oid not in cancelled_orig_ids:
                orig_e = by_id[oid]
                if int(orig_e["tax_nominal_sen"]) + int(ve["tax_nominal_sen"]) == 0:
                    cancelled_orig_ids.add(oid)
                    matched_void_ids.add(int(ve["id"]))
                    continue

        # Fallback legacy tanpa original_tax_entry_id (indeks O(1) lookup by doc + modul)
        v_doc = ve["_orig_doc"]
        v_mb = ve["_base_modul"]
        v_nom = int(ve["tax_nominal_sen"])
        for oe in non_void_by_key.get((v_doc, v_mb), ()):
            oid = int(oe["id"])
            if oid in cancelled_orig_ids:
                continue
            if int(oe["tax_nominal_sen"]) + v_nom == 0:
                cancelled_orig_ids.add(oid)
                matched_void_ids.add(int(ve["id"]))
                break

    active_entries = [e for e in non_voids if int(e["id"]) not in cancelled_orig_ids]
    for ve in voids:
        if int(ve["id"]) not in matched_void_ids:
            active_entries.append(ve)

    # Untuk baris yang tanggalnya belum teresolusi (edge case), fallback ke created_at tanggal saja
    for e in active_entries:
        if not e["_tanggal"]:
            e["_tanggal"] = str(e.get("created_at") or "")[:10]

    return active_entries
```

---

### 2.4. Audit Implementasi `assert_commercial_tax_not_settled`
Berkas: `core/commercial_tax_settlement_service.py`, baris 1500–1579:
```python
def assert_commercial_tax_not_settled(
    c,
    branch_id: int,
    *,
    no_dokumen: str,
    tanggal: str,
    has_ppn: bool = False,
    affects_umkm: bool = False,
) -> None:
    """Tolak void dokumen hulu (HTTP 409) bila pajaknya atau masa pajak terkait sudah masuk setoran aktif."""
    clean_doc = (no_dokumen or "").strip()
    if clean_doc:
        settled_line = c.execute(
            """
            SELECT tsh.kode, tsh.status, tsh.anchor_2 AS category
            FROM tax_settlement_lines tsl
            JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
            WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
              AND tsh.branch_id = ?
              AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
              AND tsl.source_kode = ?
            LIMIT 1
            """,
            (branch_id, clean_doc),
        ).fetchone()
        if settled_line:
            raise HTTPException(
                409,
                f"Dokumen '{clean_doc}' tidak dapat dibatalkan karena pajaknya sudah masuk dalam dokumen setoran pajak "
                f"'{settled_line['kode']}' ({settled_line['category']} / {settled_line['status']}). "
                f"Batalkan (void) dokumen setoran pajak tersebut terlebih dahulu.",
            )

    periode = str(tanggal or "")[:7]
    if len(periode) == 7 and periode[4] == "-":
        if has_ppn:
            ppn_settled = c.execute(
                """
                SELECT kode, status
                FROM tax_settlement_header
                WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
                  AND UPPER(COALESCE(anchor_2, '')) = 'PPN'
                  AND branch_id = ?
                  AND periode = ?
                  AND UPPER(status) IN ('DRAFT', 'POSTED')
                LIMIT 1
                """,
                (branch_id, periode),
            ).fetchone()
            if ppn_settled:
                raise HTTPException(
                    409,
                    f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa PPN {periode} sudah memiliki "
                    f"dokumen setoran PPN aktif '{ppn_settled['kode']}' ({ppn_settled['status']}). "
                    f"Batalkan setoran PPN tersebut terlebih dahulu.",
                )

        if affects_umkm:
            regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
            if regime == "UMKM_FINAL":
                umkm_settled = c.execute(
                    """
                    SELECT kode, status
                    FROM tax_settlement_header
                    WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
                      AND UPPER(COALESCE(anchor_2, '')) = 'UMKM_FINAL'
                      AND branch_id = ?
                      AND periode = ?
                      AND UPPER(status) IN ('DRAFT', 'POSTED')
                    LIMIT 1
                    """,
                    (branch_id, periode),
                ).fetchone()
                if umkm_settled:
                    raise HTTPException(
                        409,
                        f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa pajak {periode} sudah memiliki "
                        f"dokumen setoran PPh Final UMKM aktif '{umkm_settled['kode']}' ({umkm_settled['status']}). "
                        f"Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.",
                    )
```

---

### 2.5. Integritas Jurnal Setoran Pajak Komersial & Validasi Saldo GL
Berkas: `core/commercial_tax_settlement_service.py`, baris 1263–1376:
```python
    if cat == "PPN":
        pk_sen = int(summary_meta.get("ppn_keluaran_sen") or 0)
        pm_sen = int(summary_meta.get("ppn_masukan_sen") or 0)
        grand_total_sen = pk_sen - pm_sen
        if grand_total_sen <= 0 or pk_sen <= 0:
            raise HTTPException(400, "Nominal PPN Kurang Bayar harus lebih besar dari nol.")

        akun_pk = require_setting(c, "akun_ppn_keluaran", "Akun PPN Keluaran")
        assert_tax_liability_coa(c, akun_pk, label="Akun PPN Keluaran", account_role_desc="utang PPN Keluaran")
        _, gl_pk_cr_net = _get_gl_account_net_balance_sen(c, akun_pk, doc_branch, tanggal)
        if gl_pk_cr_net < pk_sen:
            raise HTTPException(
                409,
                f"Saldo GL Utang PPN Keluaran '{akun_pk}' per {tanggal} (Rp {from_sen(gl_pk_cr_net)}) "
                f"lebih kecil daripada nilai kompensasi PPN Keluaran (Rp {from_sen(pk_sen)}).",
            )

        jnl_lines.append(
            JournalLine(
                akun_pk,
                debit=from_sen(pk_sen),
                keterangan=f"Tutup Utang PPN Keluaran Masa {header['periode']}",
            )
        )
        if pm_sen > 0:
            akun_pm = require_setting(c, "akun_ppn_masukan", "Akun PPN Masukan")
            assert_asset_coa(c, akun_pm, "Akun PPN Masukan")
            gl_pm_dr_net, _ = _get_gl_account_net_balance_sen(c, akun_pm, doc_branch, tanggal)
            if gl_pm_dr_net < pm_sen:
                raise HTTPException(
                    409,
                    f"Saldo GL PPN Masukan '{akun_pm}' per {tanggal} (Rp {from_sen(gl_pm_dr_net)}) "
                    f"lebih kecil daripada nilai PPN Masukan yang dikreditkan (Rp {from_sen(pm_sen)}).",
                )
            jnl_lines.append(
                JournalLine(
                    akun_pm,
                    kredit=from_sen(pm_sen),
                    keterangan=f"Pengkreditan PPN Masukan Masa {header['periode']}",
                )
            )

    elif cat in ("PPH_AP", "PB1"):
        coa_totals: dict[str, int] = {}
        for l in lines:
            l_meta = _parse_json_dict(l["link_02"])
            amt_sen = int(l_meta.get("tax_nominal_sen") or 0)
            coa_k = (l["anchor_2"] or "").strip()
            if amt_sen <= 0 or not coa_k:
                continue
            coa_totals[coa_k] = coa_totals.get(coa_k, 0) + amt_sen

        grand_total_sen = sum(coa_totals.values())
        if grand_total_sen <= 0:
            raise HTTPException(400, f"Total setoran {cat} harus lebih besar dari nol.")

        for coa_k in sorted(coa_totals.keys()):
            amt_sen = coa_totals[coa_k]
            if cat == "PPH_AP":
                assert_purchase_tax_liability_coa(c, coa_k, f"Akun Utang PPh ({coa_k})")
            else:
                assert_tax_liability_coa(c, coa_k, label=f"Akun Utang PB1 ({coa_k})", account_role_desc="utang pajak daerah (PB1)")
            jnl_lines.append(
                JournalLine(
                    coa_k,
                    debit=from_sen(amt_sen),
                    keterangan=f"Setoran {cat} Masa {header['periode']} ({coa_k})",
                )
            )

    else:
        # UMKM_FINAL
        grand_total_sen = sum(int(_parse_json_dict(l["link_02"]).get("tax_nominal_sen") or 0) for l in lines)
        if grand_total_sen <= 0:
            raise HTTPException(400, "Nominal setoran PPh Final UMKM harus lebih besar dari nol.")
        akun_beban_umkm = require_setting(c, "akun_beban_pph_final_umkm", "Akun Beban PPh Final UMKM")
        assert_expense_coa(c, akun_beban_umkm, "Akun Beban PPh Final UMKM", allow_hpp=False)
        jnl_lines.append(
            JournalLine(
                akun_beban_umkm,
                debit=from_sen(grand_total_sen),
                keterangan=f"Setoran PPh Final UMKM 0,5% Masa {header['periode']}",
            )
        )

    jnl_lines.append(
        JournalLine(
            bank_coa,
            kredit=from_sen(grand_total_sen),
            keterangan=f"Setor Pajak ({cat}) via {bank_acc['bank_nama']} - {bank_acc['no_rekening']}",
        )
    )

    clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
    base_ket = (header.get("keterangan") or f"Setoran Pajak Komersial ({cat}) Masa {header['periode']}").strip()
    if clean_ntpn and f"NTPN: {clean_ntpn}" not in base_ket:
        final_ket = f"{base_ket} | NTPN: {clean_ntpn}" if base_ket else f"NTPN: {clean_ntpn}"
    else:
        final_ket = base_ket

    jnl_kode = write_journal(
        c,
        JournalPayload(
            modul=SystemModule.TAX,
            tanggal=tanggal,
            no_dokumen=kode,
            keterangan=final_ket,
            source_type="commercial_tax_settlement",
            source_kode=kode,
            lines=jnl_lines,
            created_by=username,
        ),
    )
```

---

## BAGIAN 3: BEDAH VERBATIM ROUTER PAJAK & FRONTEND (`routes/tax_api.py`, `gl_engine/reports.py`, FRONTEND PAGES)

### 3.1. Endpoint Setoran Pajak Komersial di Router
Berkas: `routes/tax_api.py`, baris 979–1060:
```python
@router.get("/commercial-settlements/preview")
def get_commercial_settlement_preview_endpoint(
    periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    category: str = Query(...),
    user: dict = Depends(get_current_user),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        return get_commercial_settlement_preview(c, periode, category, branch_id)


@router.get("/commercial-settlements")
def get_commercial_settlements_list_endpoint(
    periode: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
    category: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    from fastapi.params import Param
    if isinstance(periode, Param):
        periode = periode.default
    if isinstance(category, Param):
        category = category.default
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return list_commercial_settlements(
            c, periode=periode, category=category, branch_id=branch_id, limit=limit, offset=offset
        )


@router.get("/commercial-settlements/{kode}")
def get_commercial_settlement_detail_endpoint(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        return get_commercial_settlement(c, kode, branch_id)


@router.post("/commercial-settlements")
def post_commercial_settlement_create_endpoint(
    b: CommercialTaxSettlementCreateBody,
    user: dict = Depends(get_current_user),
):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return create_commercial_settlement(c, b, username, branch_id)


@router.post("/commercial-settlements/{kode}/post")
def post_commercial_settlement_execute_endpoint(
    kode: str,
    b: CommercialTaxSettlementPostBody,
    user: dict = Depends(get_current_user),
):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return post_commercial_settlement_payment(
            c,
            kode,
            b.bank_account_kode,
            b.sumber_dana_kode,
            username,
            branch_id,
            b.tanggal,
            b.ntpn_billing,
        )


@router.post("/commercial-settlements/{kode}/void")
def post_commercial_settlement_void_endpoint(
    kode: str,
    b: CommercialTaxSettlementVoidBody,
    user: dict = Depends(get_current_user),
):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return void_commercial_settlement(c, kode, b.reason, username, branch_id)
```

---

### 3.2. Query Komprehensif Laporan Pajak Komersial (`commercial_tax_summary`)
Berkas: `gl_engine/reports.py`, baris 1313–1355:
```python
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
            "CASE WHEN tle.modul_sumber='contractor_billing' THEN 'CONTRACTOR_BILLING' ELSE 'CONTRACTOR_RETENTION' END AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode, kw.customer_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "LEFT JOIN kwitansi kw ON kw.kode=tle.no_dokumen AND kw.branch_id=tle.branch_id "
            "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
            "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), kw.customer_kode) "
            f"WHERE tle.modul_sumber IN ('contractor_billing', 'contractor_billing_retention') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
            "CASE WHEN tle.modul_sumber='contractor_billing_void' THEN 'CONTRACTOR_BILLING_VOID' ELSE 'CONTRACTOR_RETENTION_VOID' END AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber IN ('contractor_billing_void', 'contractor_billing_retention_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_APPLY_VOID' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber='customer_dp_apply_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "ORDER BY tanggal, no_invoice, source_type, kode_pajak",
```

---

### 3.3. Penyelarasan Frontend V2 Pajak
1. **Pemeriksaan Keberadaan Berkas Fisik Halaman:**
   - Direktori `frontend-v2/src/pages/` menampung arsitektur terintegrasi:
     * `RekapPajakPage.jsx` mengkonsolidasikan seluruh fungsi pelaporan (`rep/tax`), pratinjau setoran komersial (`COMMERCIAL`), dan setoran payroll statutory (`PAYROLL`).
     * Berkas dengan nama `TaxReportsPage.jsx`, `TaxSettlementPage.jsx`, dan `TaxSettlementHistoryPage.jsx` **tidak ada secara fisik sebagai berkas terpisah**, melainkan merupakan sub-komponen/tab internal yang disatukan di dalam `RekapPajakPage.jsx`.
     * `DasarPajakPage.jsx` mengelola master tarif `tax_rates`, klasifikasi `tax_jenis`, dan parameter PTKP/TER.
2. **Audit Kategori Pajak pada Frontend (`RekapPajakPage.jsx`, baris 24–36):**
```javascript
const COMMERCIAL_CATEGORIES = [
  { value: 'PPN', label: 'PPN Masa (PKP Kurang Bayar)' },
  { value: 'PPH_AP', label: 'PPh Potong/Pungut Pembelian (PPh 23 / 4(2) / 21 Vendor)' },
  { value: 'PB1', label: 'PB1 Pajak Daerah (Penjualan / POS)' },
  { value: 'UMKM_FINAL', label: 'PPh Final UMKM 0,5% (PP 55/2022)' },
];
```
3. **Audit Hardcode Tarif & Akun COA di Frontend:**
   - Tidak ditemukan formula hitung manual dengan konstanta kaku `0.11`, `0.12`, `0.005`, atau `1100` di antarmuka pengguna.
   - Pilihan akun COA pada `DasarPajakPage.jsx` (baris 60–89) disaring secara kontekstual berbasis posisi akuntansi riil (`report_type === 'BS'`, `normal_balance === 'K'`, non-ekuitas) tanpa hardcode digit kode akun.

---

## BAGIAN 4: DAFTAR TEMUAN & ANALISIS RISIKO HILIR PAJAK

### 4.1. Cacat / Anomali Nyata
1. **Cacat Asimetri Gerbang Kepatuhan NPWP Lintas Modul O2C:**
   - *Lokasi:* `routes/sales_api.py:595` dan `routes/customer_dp_api.py:478` vs `routes/contractor_billing_api.py:352`.
   - *Deskripsi:* `assert_partner_tax_compliance` pada `sales_api.py` dan `customer_dp_api.py` dipanggil tanpa parameter `force_required` (default `False`). Jika pengaturan global `npwp_customer_required = 0`, faktur penjualan komersial ber-PPN jutaan rupiah dan penerimaan uang muka ber-PPN meloloskan customer dengan NPWP kosong atau dummy (`"000000000000000"`). Sebaliknya, pada `contractor_billing_api.py:352 & 1897`, pemanggilan menyertakan `force_required=bool(ppn_enabled)`, yang menolak keras (HTTP 400 fail-closed) NPWP kosong/dummy jika transaksi ber-PPN.
   - *Dampak Fiskal/GL:* Terjadi anomali perlakuan bisnis di mana entitas yang sama bisa bertransaksi tanpa NPWP di Faktur Komersial, namun ditolak di Kwitansi Proyek. Pembuatan Faktur Pajak Standar di e-Faktur terancam ditolak DJP karena NIK/NPWP pembeli tidak tervalidasi di hulu.

2. **Ambiguitas Parameter Void Pembayaran Piutang pada `assert_commercial_tax_not_settled`:**
   - *Lokasi:* `routes/sales_api.py:1686–1706` (`void_payment_in`).
   - *Deskripsi:* Pada pembatalan pelunasan piutang, guard mengecek `tsh.anchor_2 = 'PPH_AP'`. Padahal potongan PPh oleh pelanggan pada pelunasan komersial (`sales_payment_wht`) adalah bukti potong pihak ketiga (kredit pajak bagi perusahaan), bukan utang pajak pembelian (`PPH_AP`) yang disetor perusahaan ke kas negara. Selanjutnya, pemanggilan `assert_commercial_tax_not_settled` mengirimkan `no_dokumen=""`. Karena `no_dokumen` kosong, pengecekan per-dokumen di `assert_commercial_tax_not_settled` terlewati total.
   - *Dampak Fiskal/GL:* Pengecekan `PPH_AP` menjadi mati (*dead-code*) untuk pelunasan piutang customer.

3. **Silent Drop Nilai `link_01` Saat Dikirim Bersama `journal_kode`:**
   - *Lokasi:* `core/tax_helper.py:202` vs `routes/customer_dp_api.py:712–714`.
   - *Deskripsi:* Logika `link_01_val = payload.get("journal_kode") or payload.get("link_01")` menyebabkan nilai `"link_01": dp_kode` yang dikirim oleh `customer_dp_api.py` ditimpa total oleh `jnl_kode`.
   - *Dampak Fiskal/GL:* Kolom `link_01` pada baris `customer_dp_wht` mencatat kode jurnal, bukan nomor dokumen uang muka (`dp_kode`). Untungnya sistem mitigasi menyalin `dp_kode` ke dalam JSON `link_02`, sehingga pelaporan tetap dapat merekonstruksi relasinya.

---

### 4.2. Risiko Kondisional / Edge Case
1. **Timing Distortion Void Lintas Bulan Sebelum Penyetoran Pajak:**
   - *Lokasi:* `core/commercial_tax_settlement_service.py:148–168 & 249–293`.
   - *Deskripsi:* Jika faktur bulan November di-void pada bulan Desember dan setoran Masa November belum dibuat/diposting, query `_resolve_ledger_entries` menarik pasangan `REV-` lintas bulan dan membatalkannya di memori Python. Akibatnya, pada pratinjau setoran Masa November, faktur tersebut langsung hilang (Rp 0). Sementara itu, pada Buku Besar (GL) per 30 November, jurnal pembalik baru dibukukan pada tanggal void di bulan Desember.
   - *Dampak Fiskal/GL:* Terjadi perbedaan sementara (*timing difference*) antara saldo liabilitas PPN di Neraca per 30 November dengan angka pratinjau setoran Masa November. Perbedaan ini otomatis pulih saat jurnal pembalik di bulan Desember diperhitungkan secara kumulatif.

2. **Penolakan Fail-Closed PPN Lebih Bayar:**
   - *Lokasi:* `core/commercial_tax_settlement_service.py:550–556`.
   - *Deskripsi:* Ketika PPN Masukan > PPN Keluaran (`kurang_bayar_sen < 0`), sistem menetapkan `status_ppn = 'LEBIH_BAYAR'` dan `can_settle = False` (HTTP 400). Tidak ada fasilitas kompensasi otomatis ke masa pajak berikutnya (ditunda ke DBV-88).
   - *Dampak Fiskal/GL:* Perusahaan dengan posisi Lebih Bayar tidak dapat memproses dokumen kompensasi formal di sistem, melainkan harus menunggu akumulasi masa pajak berikutnya saat posisi berbalik menjadi Kurang Bayar.

---

### 4.3. Konfirmasi Aman / Selaras
1. **Perlindungan Anti-Double-Settlement Mutlak:**
   - Terverifikasi pada `create_commercial_settlement` (`core/commercial_tax_settlement_service.py:1000–1037`). Setoran PPN dan PPh Final UMKM memvalidasi keunikan `periode` (YYYY-MM), sedangkan PPH_AP dan PB1 memvalidasi keunikan komposit `(source_kode, coa_kode)` pada baris rincian. Disertai penguncian konkurensi via `lock_transaction_key`.
2. **Kebal Double-Reversal pada Subledger Pajak:**
   - Terverifikasi pada `reverse_tax_ledger_entries` (`core/tax_helper.py:300–316`). Pemindaian `original_tax_entry_id` pada `link_02` memastikan entri pembalik tidak pernah dibuat ganda.
3. **Keseimbangan Jurnal GL Setoran Pajak:**
   - Terverifikasi pada `post_commercial_settlement_payment` (`core/commercial_tax_settlement_service.py:1263–1375`). Jurnal GL terbukti balance 100% ($\sum \text{Debit} == \sum \text{Kredit}$) dan memvalidasi batas kunci periode (`check_period_lock`) serta kecukupan saldo GL (`_get_gl_account_net_balance_sen`).
4. **Isolasi Cabang Multi-Node (Zero Leakage):**
   - Seluruh query penarikan data dan pelaporan memfilter `branch_id = ?` secara konsisten.
5. **Zero Hardcode Tarif & Akun:**
   - Antarmuka frontend `RekapPajakPage.jsx` dan `DasarPajakPage.jsx` membaca konfigurasi tarif dan akun secara dinamis dari API, bebas dari hardcode formula moneter kaku.

---

## BAGIAN 5: PENILAIAN SIMULASI LOGIKA AKUNTANSI (5 SKENARIO KONKRET)

### Simulasi 5A-1: Uji Backdate Lintas Bulan & Void Lintas Bulan pada `tax_ledger_entries` vs GL
1. **Skenario & Input Konkret:**
   - Staf menginput Faktur Komersial `SI-2611-088` dan Kwitansi Termin `KWT-2611-010` bertanggal transaksi `2026-11-28` (PPN Keluaran masing-masing Rp 1.100.000, total Rp 2.200.000) pada tanggal sistem `2026-12-02` (*backdate*).
   - Staf membatalkan (void) faktur komersial `SI-2611-015` bertanggal `2026-11-15` (PPN Keluaran Rp 550.000) pada tanggal sistem `2026-12-03`.
2. **Ekspektasi PSAK & Kepatuhan Perpajakan:**
   - Sesuai PSAK 23 / 72 dan UU PPN Pasal 11, terutangnya PPN ditentukan oleh tanggal penyerahan BKP/JKP (28 November 2026), bukan tanggal entri komputer. Transaksi wajib masuk ke SPT Masa PPN November 2026.
   - Pada Buku Besar (GL), jurnal faktur 28 Nov wajib masuk ke saldo akun `akun_ppn_keluaran` per 30 November 2026.
   - Untuk faktur 15 Nov yang di-void pada 3 Des: jurnal reversal di GL tertanggal 3 Des. Jika setoran Masa November belum dibuat, kewajiban PPN Masa November harus memperhitungkan pembatalan tersebut (netto).
3. **Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim):**
   - Transaksi Backdate:
     * DDL `tax_ledger_entries` tidak memiliki kolom `tanggal`.
     * `core/tax_helper.py:202`: `link_01_val = payload.get("journal_kode") or payload.get("link_01")`. Nilai `journal_kode` disimpan ke `link_01`.
     * `core/commercial_tax_settlement_service.py:136–168` (`_resolve_ledger_entries`): Query mengeksekusi `LEFT JOIN journal_header jh_l1 ON jh_l1.kode = TRIM(tle.link_01)`.
     * Baris 208–245: Python memetakan `e["_tanggal"] = jnl_dates[l1]`. Untuk transaksi bertanggal `2026-11-28`, `_tanggal` teresolusi menjadi `'2026-11-28'`, meskipun `created_at` bernilai `'2026-12-02'`.
     * `get_commercial_settlement_preview` (baris 525): `out_period = [e for e in out_entries if start_date <= e["_tanggal"] <= end_date]`. Karena `'2026-11-01' <= '2026-11-28' <= '2026-11-30'`, kedua transaksi backdate **MASUK SECARA TEPAT KE MASA PAJAK NOVEMBER 2026**.
     * Pada GL, `write_journal` membukukan jurnal pada tanggal transaksi (`2026-11-28`), sehingga saldo GL per 30 November sinkron 100% dengan Subledger Pajak.
   - Void Lintas Bulan:
     * Pada `2026-12-03`, `reverse_tax_ledger_entries` menyisipkan `REV-SI-2611-015` dengan `tax_nominal_sen = -55000000` dan merekam `original_tax_entry_id`.
     * Saat pratinjau Masa November diminta: klausa `OR EXISTS` pada `_resolve_ledger_entries` (baris 154–167) mendeteksi pasangan void di bulan Desember dan menarik kedua entri ke memori Python.
     * Baris 261–274: Python membatalkan entri asli dan entri reversal (`cancelled_orig_ids.add(oid)`, `matched_void_ids.add(ve["id"])`), sehingga nilai PPN faktur tersebut di Masa November menjadi Rp 0.
4. **Penilaian & Vonis:**
   - **Vonis:** `SELARAS` pada logika resolusi cut-off; dengan `RISIKO KONDISIONAL` pada perbedaan waktu pembukuan GL (*timing difference*) sebelum akhir periode Desember tercapai.

---

### Simulasi 5A-2: Rekonsiliasi Menyeluruh PPN Keluaran 6 Sumber O2C
1. **Skenario & Input Konkret:**
   - Dalam 1 masa pajak (November 2026), perusahaan membukukan 6 jenis mutasi PPN Keluaran:
     1. PPN Termin Kwitansi Proyek (`contractor_billing`): Rp 4.125.000
     2. PPN Retensi Kwitansi Proyek (`contractor_billing_retention`): Rp 300.000
     3. PPN Faktur Komersial B2B (`sales`): Rp 5.500.000
     4. PPN Kasir Eceran POS (`sales` / `DIRECT_CASH`): Rp 19.200
     5. PPN Uang Muka Pelanggan (`customer_dp`): Rp 1.100.000
     6. Offset Alokasi DP ke Faktur Penjualan (`customer_dp_apply`): -Rp 1.100.000
     7. Reversal Pembatalan 1 Faktur Komersial (`sales_void`): -Rp 550.000
2. **Ekspektasi PSAK & Kepatuhan Perpajakan:**
   - Sesuai PSAK 72 dan UU HPP, total PPN Keluaran yang terutang pada SPT Masa adalah akumulasi seluruh penyerahan kena pajak dikurangi pengembalian/pembatalan dan alokasi uang muka yang telah dipungut sebelumnya:
     $$\text{Total PPN Keluaran} = 4.125.000 + 300.000 + 5.500.000 + 19.200 + 1.100.000 - 1.100.000 - 550.000 = \text{Rp } 9.394.200$$
   - Saldo kredit berjalan akun GL `akun_ppn_keluaran` wajib tepat bernilai Rp 9.394.200.
3. **Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim):**
   - Pada `core/commercial_tax_settlement_service.py:35–36`:
     ```python
     _PPN_OUTPUT_BASE_MODULS = ("sales", "customer_dp", "customer_dp_apply", "contractor_billing", "contractor_billing_retention")
     _PPN_OUTPUT_MODULS = _PPN_OUTPUT_BASE_MODULS + tuple(f"{m}_void" for m in _PPN_OUTPUT_BASE_MODULS)
     ```
   - Seluruh 6 sumber O2C dan varian void-nya terdaftar lengkap dalam tuple `_PPN_OUTPUT_MODULS`.
   - Jalur Termin & Retensi dicatat dari `contractor_billing_api.py:2046 & 2100` dengan `tax_jenis_kode='PPN'`.
   - Jalur Faktur Komersial & POS dicatat dari `sales_api.py:1050` & `direct_sales_api.py:598` dengan `tax_jenis_kode='PPN'`.
   - Jalur Uang Muka dicatat dari `customer_dp_api.py:690` dengan `tax_jenis_kode='PPN'`.
   - Jalur Offset DP dicatat dari `customer_dp_api.py:1231` dengan nilai negatif `tax_nominal_sen = -vat_share` dan `modul_sumber='customer_dp_apply'`.
   - Reversal faktur dicatat dari `sales_api.py:1181` via `reverse_tax_ledger_entries` dengan nilai negatif dan `modul_sumber='sales_void'`.
   - `get_commercial_settlement_preview` (baris 528): `pk_sen = sum(int(e["tax_nominal_sen"] or 0) for e in out_period)`.
   - Perhitungan menjumlahkan seluruh entri:
     $$412.500.000 + 30.000.000 + 550.000.000 + 1.920.000 + 110.000.000 - 110.000.000 - 55.000.000 = 939.420.000\text{ sen } (\text{Rp } 9.394.200)$$
   - Pada GL, masing-masing router membukukan kredit/debit ke `akun_ppn_keluaran` dengan nominal yang persis sama.
4. **Penilaian & Vonis:**
   - **Vonis:** `SELARAS` (100% Rekonsiliasi antara Subledger Pajak dan Buku Besar).

---

### Simulasi 5A-3: Siklus Setoran Pajak Komersial, Anti-Double-Settlement, & Guard Void Hulu
1. **Skenario & Input Konkret:**
   - Kasus A: Perusahaan memiliki PPN Keluaran Rp 9.394.200 dan PPN Masukan Rp 5.000.000 (Kurang Bayar Rp 4.394.200).
   - Kasus B: Perusahaan memiliki PPN Keluaran Rp 3.000.000 dan PPN Masukan Rp 5.000.000 (Lebih Bayar Rp 2.000.000).
   - Pengguna mencoba membuat setoran PPN kedua kali untuk masa yang sama.
   - Pengguna mencoba membatalkan (void) faktur hulu setelah setoran berstatus `POSTED` untuk: (a) faktur komersial ber-PPN, (b) faktur ber-PB1, dan (c) pelunasan piutang ber-PPh Final Konstruksi.
2. **Ekspektasi PSAK & Kepatuhan Perpajakan:**
   - Kasus A: Setoran PPN Kurang Bayar disahkan via kas/bank dengan jurnal: Dr Utang PPN Keluaran Rp 9.394.200, Cr PPN Masukan Rp 5.000.000, Cr Kas/Bank Rp 4.394.200. Jurnal seimbang dan liabilitas tertutup.
   - Kasus B: Lebih bayar tidak boleh menghasilkan setoran uang ke kas negara. Sistem wajib menolak pembuatan setoran kas.
   - Masa pajak yang sama dilarang disetor dua kali (*anti-double-settlement*).
   - Dokumen hulu yang pajaknya sudah disetor ke kas negara dilarang keras di-void secara sepihak di hulu.
3. **Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim):**
   - Kasus A: `post_commercial_settlement_payment` (`commercial_tax_settlement_service.py:1280–1355`) menghasilkan `JournalLine`:
     * Dr `akun_pk` = Rp 9.394.200
     * Cr `akun_pm` = Rp 5.000.000
     * Cr `bank_coa` = Rp 4.394.200
     Total Debit = Rp 9.394.200, Total Kredit = Rp 9.394.200 (Balance).
   - Kasus B: Baris 550–556 menetapkan `status_ppn = "LEBIH_BAYAR"` dan `can_settle = False`. Baris 1010 menolak pembuatan dokumen setoran dengan `HTTPException(400)`.
   - Anti-Double-Settlement: Baris 1001–1007 memeriksa `_active_commercial_settlement_headers`. Jika sudah ada setoran aktif (`DRAFT` atau `POSTED`), pembuatan setoran kedua ditolak dengan `HTTPException(409)`.
   - Guard Void Hulu:
     * Faktur ber-PPN: `sales_api.py:1130` memanggil `assert_commercial_tax_not_settled(no_dokumen=inv_kode, has_ppn=True)`. Fungsi memblokir dengan `HTTPException(409)` baik berdasarkan verifikasi baris `tsl.source_kode` maupun verifikasi masa pajak `periode`.
     * Faktur ber-PB1: `sales_api.py:1130` memanggil `assert_commercial_tax_not_settled(no_dokumen=inv_kode)`. Karena saat setoran PB1 dibuat `tsl.source_kode` diisi nomor invoice (`inv_kode`), baris 1512–1531 mendeteksi baris tersebut dan memblokir void dengan `HTTPException(409)`.
     * Pelunasan ber-PPh Final Konstruksi: `void_payment_in` (`sales_api.py:1699`) memanggil `assert_commercial_tax_not_settled(no_dokumen="", has_ppn=False, affects_umkm=True)`. Karena `no_dokumen=""`, pengecekan per-dokumen terlewati. Namun karena PPh Final Konstruksi pada pelunasan dipungut oleh pihak customer (bukan utang yang disetor kontraktor), dokumen pelunasan memang tidak pernah masuk ke `tax_settlement_lines`.
4. **Penilaian & Vonis:**
   - **Vonis:** `SELARAS` (Perlindungan anti-double-settlement dan guard void hulu berfungsi kokoh fail-closed).

---

### Simulasi 5A-4: Uji Konsistensi NPWP saat `npwp_customer_required = 0` tetapi Perusahaan PKP & Transaksi Ber-PPN
1. **Skenario & Input Konkret:**
   - Pengaturan global `npwp_customer_required = 0`.
   - Perusahaan berstatus **PKP Aktif** (`status_pkp = 1`).
   - Pelanggan dengan NPWP kosong `""` atau placeholder all-zero `"000000000000000"` melakukan transaksi ber-PPN di 4 jalur:
     (a) Kwitansi Termin Proyek (`contractor_billing_api.py`)
     (b) Faktur Komersial B2B (`sales_api.py`)
     (c) Kasir Eceran POS (`direct_sales_api.py`)
     (d) Uang Muka Pelanggan (`customer_dp_api.py`)
2. **Ekspektasi PSAK & Kepatuhan Perpajakan:**
   - Berdasarkan UU PPN Pasal 13 ayat (5) dan PER-03/PJ/2022 jo. PER-11/PJ/2025, Faktur Pajak Standar yang diterbitkan oleh PKP wajib mencantumkan identitas pembeli berupa NPWP (15/16 digit) atau NIK valid.
   - Pengecualian hanya berlaku bagi pedagang eceran (POS B2C) yang diizinkan menerbitkan Faktur Pajak Digunggung tanpa identitas pembeli.
   - Sistem wajib konsisten: seluruh transaksi komersial B2B dan termin proyek ber-PPN wajib menegakkan NPWP/NIK valid saat perusahaan berstatus PKP, terlepas dari pengaturan global non-pajak.
3. **Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim):**
   - Jalur (a) Kwitansi Termin (`routes/contractor_billing_api.py:352 & 1897`):
     ```python
     assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=bool(ppn_enabled))
     ```
     Parameter `force_required` bernilai `True`. Pada `core/settings.py:585`:
     `is_required = force_required or str(npwp_required).strip().lower() in ('1', 'true')` -> bernilai `True`.
     Karakteristik dummy (`len < 15` atau `set(digits_only) == {'0'}`) terdeteksi di baris 596.
     **Hasil: DITOLAK KERAS dengan `HTTPException(400, "Customer '...' wajib memiliki NPWP/NIK valid...")`.**
   - Jalur (b) Faktur Komersial B2B (`routes/sales_api.py:595`):
     ```python
     assert_partner_tax_compliance(c, 'customer', b.customer_kode, cust_npwp)
     ```
     Parameter `force_required` TIDAK DIKIRIM (default `False`).
     Karena `npwp_customer_required = 0`, `is_required` bernilai `False`. Pengecekan dilewati total!
     **Hasil: LOLOS SECARA ANOMALI! Faktur ber-PPN jutaan rupiah diterbitkan dengan NPWP kosong/dummy.**
   - Jalur (c) Kasir POS Eceran (`routes/direct_sales_api.py:341`):
     Fungsi `assert_partner_tax_compliance` sengaja tidak dipanggil dengan komentar:
     `# Penjualan eceran POS (B2C) tidak memvalidasi NPWP pembeli (Faktur Pajak Digunggung)`.
     **Hasil: LOLOS SECARA VALID (Dikecualikan secara sadar sesuai aturan ritel).**
   - Jalur (d) Uang Muka Pelanggan (`routes/customer_dp_api.py:478 & 782`):
     ```python
     assert_partner_tax_compliance(c, "customer", b.customer_kode)
     ```
     Parameter `force_required` TIDAK DIKIRIM (default `False`).
     **Hasil: LOLOS SECARA ANOMALI! Penerimaan Uang Muka ber-PPN diterima tanpa NPWP valid.**
4. **Penilaian & Vonis:**
   - **Vonis:** `CACAT / ANOMALI NYATA` (Asimetri kebijakan kepatuhan pajak antara modul Termin Proyek vs Faktur Komersial/DP).

---

### Simulasi 5A-5: Uji Portabilitas ANSI-SQL, Isolasi Cabang Multi-Node & Perlakuan `journal_kode`
1. **Skenario & Input Konkret:**
   - Audit seluruh query SQL pada `core/commercial_tax_settlement_service.py` dan `gl_engine/reports.py` terhadap fungsi non-portabel database.
   - Uji pemisahan transaksi pajak antara Cabang A (`branch_id = 10001`) dan Cabang B (`branch_id = 10002`).
   - Penelusuran pemetaan kolom fisik saat caller menyertakan `journal_kode` pada payload `record_tax_ledger_entry`.
2. **Ekspektasi PSAK & Kepatuhan Perpajakan:**
   - Seluruh query database harus mematuhi standar ANSI-SQL agar portabel saat database dimigrasikan dari SQLite ke PostgreSQL.
   - Sesuai prinsip Node Identity ERP, transaksi dan kewajiban pajak cabang wajib terisolasi penuh; Cabang A tidak boleh melihat atau menyetor pajak milik Cabang B.
   - Data akuntansi pada Subledger Pajak wajib memiliki integritas tautan jurnal GL yang jelas tanpa data hilang diam-diam (*zero silent drop*).
3. **Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim):**
   - Portabilitas SQL:
     * Ditemukan penggunaan fungsi `substr()` pada `core/commercial_tax_settlement_service.py:148, 153, 163`:
       `substr(tle.no_dokumen, 1, 4)` dan `substr(jh_l1.tanggal, 1, 10)`.
       Meskipun PostgreSQL mendukung `substr()` sebagai alias bawaan, penulisan ANSI-SQL standar murni adalah `SUBSTRING(... FROM ... FOR ...)`.
     * Tidak ditemukan penggunaan fungsi spesifik SQLite seperti `strftime()`, `IFNULL()`, atau fungsi operator `->>` JSON SQL (parsing JSON dilakukan di lapisan Python).
   - Isolasi Cabang Multi-Node:
     * Pada `core/commercial_tax_settlement_service.py:142, 307, 325, 907, 1001, 1235`:
       Setiap klausa `WHERE` secara konsisten menyertakan filter `branch_id = ?` atau parameter bind `:branch_id`.
     * Cabang B tidak dapat membaca atau menyetor kewajiban pajak Cabang A.
   - Perlakuan `journal_kode`:
     * Tabel `tax_ledger_entries` tidak memiliki kolom fisik bernama `journal_kode`.
     * Pada `core/tax_helper.py:202`: `link_01_val = payload.get("journal_kode") or payload.get("link_01") or None`.
     * Caller yang mengirim `journal_kode` dipetakan ke kolom fisik `link_01`. Jika caller mengirim `journal_kode` dan `link_01` secara simultan, nilai `journal_kode` menang dan menimpa `link_01`.
4. **Penilaian & Vonis:**
   - **Vonis:** `SELARAS DENGAN CATATAN ARSITEKTUR`.

---

## BAGIAN 6: BUKTI INTEGRITAS AKHIR (SESUDAH AUDIT)

### 6.1. Output Terminal Mentah Verbatim SHA256 DB Production (SESUDAH)
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
> **Konfirmasi Integritas:** Nilai hash kriptografis SHA256 berkas database `dbx\coffee - REMBRANDT.db` sebelum dan sesudah audit adalah **IDENTIK 100%** (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`). Terbukti zero mutasi database produksi.

---

### 6.2. Output Terminal Mentah Verbatim `git status --short`
```text
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M Build-Server.ps1
 M "FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md"
 M MASTER_INDEX.txt
 M TEMPLATES/kwitansi_termin_kontraktor.html
 D TOOLKITs/DOC_Data_Seeding_Engine.md
 D TOOLKITs/DOC_Standalone_DB_Switcher.md
 D TOOLKITs/GITBACKUP.bat
 D TOOLKITs/README.md
 M banking/routes/bank_api_router.py
 M banking/services/import_service.py
 M config/module-registry.json
 M config/seed_inventory.json
 M config/seed_manifest.json
 M config/seed_module_registry.json
 M config/seed_settings.json
 M core/auth.py
 M core/db_adapter.py
 M core/idempotency.py
 M core/inventory_valuation.py
 M core/journal_service.py
 M core/numbering.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/settings.py
 M core/tax_helper.py
 M core/tax_policy.py
 M core/tax_settlement_service.py
 M core/utils/__init__.py
 M docs/CHANGELOG.md
 M docs/MASTER_MAP_DB.md
 M docs/MASTER_MAP_FLOW.md
 M docs/MASTER_MAP_MODULES.md
 M docs/PARKED_TASKS.md
 M frontend-v2/index.html
 M frontend-v2/package-lock.json
 M frontend-v2/package.json
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/bank_reconciliation.js
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/coa.js
 M frontend-v2/src/api/contractor_billing.js
 M frontend-v2/src/api/customer_dp.js
 M frontend-v2/src/api/payroll.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/api/tax.js
 M frontend-v2/src/components/CoaSelect.jsx
 M frontend-v2/src/components/CommercialInvoicePreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SalesReceiptPreviewModal.jsx
 M frontend-v2/src/components/settings/AccountingSettingsTab.jsx
 M frontend-v2/src/components/settings/ModulesSettingsTab.jsx
 M frontend-v2/src/components/ui/CurrencyInput.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/index.css
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/layouts/Topbar.jsx
 M frontend-v2/src/pages/AsetDaftarPage.jsx
 M frontend-v2/src/pages/BankAccountsPage.jsx
 M frontend-v2/src/pages/BankImportPage.jsx
 M frontend-v2/src/pages/BankReconciliationPage.jsx
 M frontend-v2/src/pages/COAPage.jsx
 M frontend-v2/src/pages/ContractorBillingPage.jsx
 M frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
 M frontend-v2/src/pages/DasarPajakPage.jsx
 M frontend-v2/src/pages/DbStructPage.jsx
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/EmployeesPage.jsx
 M frontend-v2/src/pages/ExecutiveProjectCashPage.jsx
 M frontend-v2/src/pages/FieldUpahPage.jsx
 M frontend-v2/src/pages/GajiKantorPage.jsx
 M frontend-v2/src/pages/GajiMingguanPage.jsx
 M frontend-v2/src/pages/ImportExportPage.jsx
 M frontend-v2/src/pages/InventoryCategoriesPage.jsx
 M frontend-v2/src/pages/InventoryItemsPage.jsx
 M frontend-v2/src/pages/InventoryLocationsPage.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M frontend-v2/src/pages/JournalPage.jsx
 M frontend-v2/src/pages/KartuHutangPage.jsx
 M frontend-v2/src/pages/KartuPiutangPage.jsx
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/KasKecilLaporanPage.jsx
 M frontend-v2/src/pages/KasKecilPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/KasMasukPage.jsx
 M frontend-v2/src/pages/LabaRugiPage.jsx
 M frontend-v2/src/pages/LaborGroupsPage.jsx
 M frontend-v2/src/pages/LaporanPajakGajiPage.jsx
 M frontend-v2/src/pages/LapRepBiayaPage.jsx
 M frontend-v2/src/pages/LapRepGrupPage.jsx
 M frontend-v2/src/pages/LapRepIndividuPage.jsx
 M frontend-v2/src/pages/LapRepKasbonPage.jsx
 M frontend-v2/src/pages/LapRepProyekPage.jsx
 M frontend-v2/src/pages/LoginPage.jsx
 M frontend-v2/src/pages/MaterialProcurementReportPage.jsx
 M frontend-v2/src/pages/NeracaPage.jsx
 M frontend-v2/src/pages/OwnerPayrollReportPage.jsx
 M frontend-v2/src/pages/PayrollPaymentsPage.jsx
 M frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx
 M frontend-v2/src/pages/ProjectLaborMatrixPage.jsx
 M frontend-v2/src/pages/ProjectLaborReportPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/RabPage.jsx
 M frontend-v2/src/pages/RekapPajakPage.jsx
 M frontend-v2/src/pages/RiwayatPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M frontend-v2/src/pages/SalesInvoicesPage.jsx
 M frontend-v2/src/pages/SalesPaymentsPage.jsx
 M frontend-v2/src/pages/SettingsPage.jsx
 M frontend-v2/src/pages/ThemeSettingsPage.jsx
 M frontend-v2/src/pages/TrialBalancePage.jsx
 M frontend-v2/src/pages/TutupBukuPage.jsx
 M frontend-v2/src/pages/UIKitDemo.jsx
 M frontend-v2/src/pages/UpahLapanganPage.jsx
 M frontend-v2/src/pages/UserGuidePage.jsx
 M frontend-v2/src/pages/VendorsPage.jsx
 M frontend-v2/src/pages/WorkersPage.jsx
 M gl_engine/policy.py
 M gl_engine/reports.py
 M gl_engine/statements.py
 M migrations/runner.py
 M models.py
 M routes/__init__.py
 M routes/admin_routes.py
 M routes/arus_kas_api.py
 M routes/asset_api.py
 M routes/auth_api.py
 M routes/client_api.py
 M routes/coa_api.py
 M routes/contractor_billing_api.py
 M routes/customer_dp_api.py
 M routes/customer_dp_print_api.py
 M routes/direct_sales_api.py
 M routes/docs_api.py
 M routes/employees_api.py
 M routes/field_api.py
 M routes/import_export_api.py
 M routes/import_routes.py
 M routes/inventory_api.py
 M routes/journal_api.py
 M routes/kas_kecil_api.py
 M routes/kas_keluar_api.py
 M routes/kas_masuk_api.py
 M routes/kasbon_api.py
 M routes/labor_groups_api.py
 M routes/partner_api.py
 M routes/payroll_api.py
 M routes/payroll_print_api.py
 M routes/payroll_tax_report_api.py
 M routes/period_routes.py
 M routes/project_api.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/purchase_report_api.py
 M routes/rab_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/sales_api.py
 M routes/settings_api.py
 M routes/tax_api.py
 M routes/trial_balance_api.py
 M routes/upah_api.py
 M routes/workers_api.py
 D tools/add_missing_indexes.py
 D tools/add_payment_in_lines_composite_fk.py
 D tools/align_coa_display_with_report_type.py
 D tools/apply_migration_fix.py
 D tools/archive/README.md
 D tools/archive/db_inspect.py
 D tools/archive/db_ops.py
 D tools/archive/dev_db.py
 D tools/archive/seed_data.py
 D tools/audit_ap_settlement.py
 D tools/audit_bank_staging.py
 D tools/audit_db_parity.py
 D tools/audit_frozen_compliance.py
 D tools/audit_kwitansi_subledger.py
 D tools/audit_line_items.py
 D tools/audit_missing_indexes.py
 D tools/audit_mutations.py
 D tools/audit_orphans.py
 D tools/audit_schema.py
 D tools/audit_unmatched_journals.py
 D tools/audit_void_impact.py
 D tools/check_all_coas.py
 D tools/check_all_tables.py
 D tools/check_auto_drain_integrity.py
 D tools/check_db_integrity.py
 D tools/check_draft_numbering_cleanliness.py
 D tools/check_entity_standards.py
 D tools/check_enum_consistency.py
 D tools/check_fk_nullability.py
 D tools/check_fk_strictness.py
 D tools/check_fts_sync.py
 D tools/check_ghost_movements.py
 D tools/check_idempotency.py
 D tools/check_integrity.py
 D tools/check_journal_balance.py
 D tools/check_negative_money.py
 D tools/check_pk_fk_consistency.py
 D tools/check_pragmas.py
 D tools/check_regression_tests.py
 D tools/check_route_standards.py
 D tools/check_schema.py
 D tools/check_schema_diff.py
 D tools/check_schema_parities.py
 D tools/check_strict_typing.py
 D tools/check_table_counts.py
 D tools/check_trigger_security.py
 D tools/check_unused_indexes.py
 D tools/clean_orphan_kas_kecil_movements.py
 D tools/cleanup_empty_folders.py
 D tools/cleanup_redundant_files.py
 D tools/cleanup_redundant_scripts.py
 D tools/compile_requirements.py
 D tools/create_sample_excel.py
 D tools/db_cleanup.py
 D tools/debug_kwitansi_balance.py
 D tools/debug_payroll_gap.py
 D tools/debug_production_anomalies.py
 D tools/deep_inspect_db.py
 D tools/deep_sql_audit.py
 D tools/diag_db.py
 D tools/diag_schema.py
 D tools/dump_clean_schema.py
 D tools/dump_schema.py
 D tools/enforce_strict_indexes.py
 D tools/export_import_sanity.py
 D tools/export_schema_ddl.py
 D tools/extract_coa_from_excel.py
 D tools/extract_tables_md.py
 D tools/fix_audit_trail_dbv73.py
 D tools/fix_bank_recon_schema.py
 D tools/fix_coas.py
 D tools/fix_db_issues.py
 D tools/fix_fixed_assets_auto_drain.py
 D tools/fix_missing_fks.py
 D tools/fix_not_null_defaults.py
 D tools/fix_partner_tax_compliance.py
 D tools/fix_ptkp_nominal.py
 D tools/fix_schema_anomalies.py
 D tools/fix_schema_issues.py
 D tools/fix_schema_parity.py
 D tools/fix_system_accounts.py
 D tools/fix_trigger_deadlocks.py
 D tools/generate_all_reports.py
 D tools/generate_sample_pdf.py
 D tools/git_backup_cli.py
 D tools/harden_production_database.py
 D tools/inspect_schema.py
 D tools/lint_pydantic_schemas.py
 D tools/migrate_db.py
 D tools/migrate_sqlite_to_pg.py
 D tools/pack_distribution.py
 D tools/rebuild_fts.py
 D tools/reconcile_all_journals.py
 D tools/refactor_full_mapper.py
 D tools/reindex_modules.py
 D tools/remediate_bank_staging_to_reconciliation.py
 D tools/remediate_kas_kecil_coa_live.py
 D tools/remediate_kas_kecil_payment_method.py
 D tools/remediate_payment_draft_status_live.py
 D tools/remediate_production_anomalies.py
 D tools/remediate_void_orphan_settlements.py
 D tools/repair_fixed_assets_numbering_seed.py
 D tools/repair_kasbon_journal_desc.py
 D tools/repair_payroll_dbv74.py
 D tools/repair_required_tax_settings.py
 D tools/repair_tax_rates.py
 D tools/restore_autodrain_descriptions.py
 D tools/restore_real_kas_kecil_transactions.py
 D tools/sample_ter_2024.csv
 D tools/sanitize_master_casing.py
 D tools/sanitize_tax_orphan_data.py
 D tools/seed_coa_anchor2_pillars.py
 D tools/seed_coa_from_excel.py
 D tools/seed_coa_taxonomy.py
 D tools/superadmin.py
 D tools/sync_dbv80.py
 D tools/sync_docs.py
 D tools/sync_numbering_db.py
 D tools/sync_period_sod_settings.py
 D tools/sync_schema_depreciation.py
 D tools/sync_schema_fixed_assets.py
 D tools/sync_sidebar.py
 D tools/test_coa.py
 D tools/test_preflight_2026_09.py
 D tools/test_t009.py
 D tools/upgrade_dbv64.py
 D tools/verify_data_integrity.py
 D tools/verify_period_checklist.py
 D tools/verify_unbalanced_journals.py
?? "20261116 - audit/"
?? AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md
?? AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md
?? AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
?? AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md
?? AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md
?? AUDIT/261123_01_OBSERVASI_TAHAP0_PRECHECK_DAN_TITIK1_DP.md
?? AUDIT/261123_02_OBSERVASI_TAHAP0_TITIK2_KWITANSI_TAGIHAN_NOL.md
?? AUDIT/261123_03_OBSERVASI_TAHAP0_TITIK3_REVISI_KONTRAK_PUT.md
?? AUDIT/261123_04_OBSERVASI_TAHAP0_TITIK4_RETENSI.md
?? AUDIT/261123_05_OBSERVASI_TAHAP0_TITIK5_VOID_JOURNAL_DAN_PPN.md
?? AUDIT/261123_06_OBSERVASI_TAHAP0_POSTCHECK_INTEGRITAS.md
?? AUDIT/261123_07_LAPORAN_EKSEKUSI_GELOMBANG_1_CONTRACTOR_BILLING.md
?? AUDIT/261123_08_LAPORAN_GELOMBANG_2_3_DAN_BLAST_RADIUS.md
?? AUDIT/2611AUDIT/
?? PANDUAN/
?? "audit bundle studio - old.pyw"
?? "audit bundle studio.pyw"
?? "audit_bundler_core - Copy/"
?? audit_bundler_core/
?? audit_reports/
?? core/commercial_tax_settlement_service.py
?? core/settings_hygiene.py
?? database.sqlite
?? docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md
?? docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md
?? docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md
?? docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md
?? docs/audit_reports/2026-11-09_ANALISIS_PEMAHAMAN_KODE_WORKSPACE.md
?? docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_RENCANA_PERBAIKAN_GUARDRAIL_VOID_DAN_PERIOD_LOCK.md
?? docs/sign_offs/2026-11-09_Audit_Kesiapan_Produksi_dan_Konsolidasi_Baseline_ERP.md
?? docs/sign_offs/2026-11-10_Bank_Import_Balance_Chain_Lock_And_Hash_Diff_Approval.md
?? docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md
?? docs/sign_offs/2026-11-13_Hardening_Import_Routes_Dan_Sync_Atomicity.md
?? docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md
?? docs/sign_offs/2026-11-16_Annual_Closing_Pribadi_SAK_EMKM.md
?? docs/sign_offs/2026-11-16_Overhaul_Halaman_Login_Dan_About_Modal.md
?? docs/sign_offs/2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md
?? docs/sign_offs/2026-11-21_Hardening_Aliran_Data_DBV87_H01_H02_H03.md
?? "dokumentasi project/"
?? frontend-v2/public/assets/
?? frontend-v2/src/api/annualClosing.js
?? frontend-v2/src/components/AboutModal.jsx
?? frontend-v2/src/components/CeplokHeroAnimation.jsx
?? frontend-v2/src/components/periods/
?? pack_from_anchor_full.bat
?? pack_from_anchor_full.py
?? tests/test_contractor_billing_closure.py
?? tests/test_contractor_billing_wave1.py
?? tests/test_counter_audit_track_a.py
?? tests/test_h01_inventory_decimal_parity.py
?? tests/test_h02_payroll_formula_and_journal_guard.py
?? tests/test_h03_period_close_subledger_recon.py
?? tests/test_t04_k07_verification.py
?? tests/test_t05_inventory_compliance.py
?? tests/test_t06_rbac_get_guards.py
?? tests/test_t07_non_destructive_void.py
?? tests/test_t08_kwitansi_ar_settlement.py
?? tests/test_t09_tax_settlement.py
?? tests/test_t10_f10_f12.py
?? tests/test_t11_kas_bank_rekon.py
?? tests/test_t12_sapu_bersih.py
?? tests/test_t13_sapu_bersih.py
?? tests/test_t14_commercial_tax_settlement.py
?? tests/test_t15_commercial_tax_summary.py
?? tests/test_t16_master_coa.py
?? tests/test_t17_worker_deactivate.py
?? tests/test_target1_contractor_contract_revision.py
?? tests/test_target2_saldo_awal_batch_guards.py
?? tests/test_wave1a_remediation.py
?? tests/test_wave1b_remediation.py
?? tests/test_wave1c_remediation.py
?? tests/test_wave2_remediation.py
?? tests/test_wave3_remediation.py
?? tests/test_wave4_remediation.py
```
Notice: Workspace remains pristine. The only modified or new file for our task is `audit_reports/blind_o2c_radius/05A_audit_hilir_pajak.md` (which is inside `audit_reports/`).
No temporary scripts or other files were left behind.

---
*Laporan Audit Tahap 7 Bagian Hilir A disahkan secara read-only tanpa mutasi basis data maupun kode aplikasi.*
