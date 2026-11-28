# TIKET T-14 — TAHAP A & B (STRICT READ-ONLY): RISET & DESAIN SETORAN PAJAK KOMERSIAL (PPN, PPh 23/4(2)/UMKM, PB1 — LANJUTAN F-53)

- **Tanggal Audit / Riset:** 2026-11-19
- **Mode Sesi:** `STRICT READ-ONLY` (0 perubahan kode, 0 perubahan test, 0 perubahan log, 0 mutasi DB Production)
- **Target Artefak Tunggal:** `C:\Users\athia\Documents\00CEPLOK 1\AUDIT\2611AUDIT\T14_TAHAP_A_B_SETORAN_PAJAK_KOMERSIAL_READONLY.md`
- **Baseline & Verifikasi Integritas DB Production (`dbx\coffee - REMBRANDT.db`):**
  - Proses server `run_coffee.pyw` / `uvicorn`: **MATI** (satu-satunya proses Python aktif hanyalah `run-jedi-language-server.py` PID `18716`).
  - **SHA256 Awal:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` (identik 100% dengan baseline).
  - **SHA256 Akhir:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` (identik 100%, 0 byte mutasi).

---

## DAFTAR STATUS `frozen_list.txt` BERKAS TERKAIT

Berdasarkan pembacaan langsung `00_SYSTEMATRIBUT/frozen_list.txt` (baris 1–94):

| Berkas | Status `frozen_list.txt` | Baris di `frozen_list.txt` | Catatan |
|---|---|---|---|
| `migrations/runner.py` | **FROZEN** | L7 | Single Foundation `DBV-87` (Zero DDL Change) |
| `core/numbering.py` | **FROZEN** | L6 | Mesin penomoran dokumen |
| `core/tax_helper.py` | **FROZEN** | L38 | Helper pencatatan & reversal `tax_ledger_entries` |
| `routes/tax_api.py` | **FROZEN** | L31 | Endpoint master pajak & settlement |
| `gl_engine/reports.py` | **FROZEN** | L43 | `commercial_tax_summary`, `compute_canonical_turnover_and_tax_base` |
| `routes/reports_api.py` | **FROZEN** | L42 | `/api/reports/rekap-pajak`, `/api/reports/tax-summary` |
| `routes/period_routes.py` | **FROZEN** | L44 | Guard `draft_tax_settlements` saat Tutup Buku |
| `routes/settings_api.py` | **FROZEN** | L79 | Whitelist & validasi `_COA_KEYS` / `_ALLOWED_SETTINGS_KEYS` |
| `routes/purchase_api.py` | **FROZEN** | L40 | Produsen `tax_ledger_entries` sisi AP & `void_purchase_invoice` |
| `routes/sales_api.py` | **FROZEN** | L39 | Produsen `tax_ledger_entries` sisi AR & `void_invoice` / `void_payment_in` |
| `frontend-v2/src/pages/DasarPajakPage.jsx` | **FROZEN** | L57 | UI master jenis & tarif pajak (`TAX-01`) |
| `core/tax_policy.py` | **NON-FROZEN** | — | Kebijakan klasifikasi pajak komersial & statutory |
| `core/tax_settlement_service.py` | **NON-FROZEN** | — | Service setoran pajak Payroll (PPh 21 & BPJS) |
| `core/settings.py` | **NON-FROZEN** | — | Helper setting & validasi COA |
| `core/auth.py` | **NON-FROZEN** | — | Dependency guard RBAC |
| `routes/__init__.py` | **NON-FROZEN** | — | Registrasi router & `_apply_t06_get_guards` |
| `routes/direct_sales_api.py` | **NON-FROZEN** | — | Produsen `tax_ledger_entries` POS & `void_direct_cash_sale` |
| `routes/customer_dp_api.py` | **NON-FROZEN** | — | Produsen/offset `tax_ledger_entries` DP & `_void_dp_core` |
| `routes/contractor_billing_api.py` | **NON-FROZEN** | — | Produsen `tax_ledger_entries` Kwitansi & `void_contractor_billing` |
| `frontend-v2/src/pages/RekapPajakPage.jsx` | **NON-FROZEN** | — | UI `REP-07` Setoran Pajak & Rekap Pajak |
| `frontend-v2/src/api/tax.js` | **NON-FROZEN** | — | Client API `/api/tax/*` |
| `frontend-v2/src/components/settings/AccountingSettingsTab.jsx` | **NON-FROZEN** | — | UI konfigurasi `tax_regime` & COA pajak |
| `frontend-v2/src/App.jsx` & `menuModules.js` | **NON-FROZEN** | — | Routing & pemetaan izin menu |

---

## TAHAP A — BUKTI VERBATIM EKSISTING

### 1. DDL Skema Pajak & Penomoran (`migrations/runner.py`)

Hasil pemeriksaan `INDEX` di `migrations/runner.py`: **tidak ditemukan** `CREATE INDEX` untuk tabel `tax_jenis`, `tax_rates`, `tax_ledger_entries`, `tax_settlement_header`, `tax_settlement_lines`, maupun `numbering_rules`.

#### 1.1 `numbering_rules` (`migrations/runner.py:167-184`)
```sql
    CREATE TABLE IF NOT EXISTS numbering_rules (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_name      TEXT    NOT NULL UNIQUE,
        label            TEXT    NOT NULL DEFAULT '',
        prefix           TEXT    NOT NULL,
        sequence_padding INTEGER NOT NULL DEFAULT 3,
        period_type      TEXT    NOT NULL, -- 'daily', 'monthly', 'none'
        table_name       TEXT    NOT NULL, -- For uniqueness scan
        column_name      TEXT    NOT NULL, -- For uniqueness scan
        current_sequence INTEGER NOT NULL DEFAULT 0,
        last_period      TEXT    NOT NULL DEFAULT '',
        is_active        INTEGER NOT NULL DEFAULT 1,
        created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by       TEXT DEFAULT 'system',
        updated_at       TEXT DEFAULT NULL,
        updated_by       TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```

Entry `tax_settlement` pada `config/numbering_defaults.json:381-389`:
```json
        {
            "entity_name": "tax_settlement",
            "label": "Penyetoran Pajak & BPJS",
            "prefix": "TS",
            "sequence_padding": 3,
            "period_type": "monthly",
            "table_name": "tax_settlement_header",
            "column_name": "kode"
        }
```

#### 1.2 `tax_jenis` dan `tax_rates` (`migrations/runner.py:1308-1339`)
```sql
    CREATE TABLE IF NOT EXISTS tax_jenis (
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

    CREATE TABLE IF NOT EXISTS tax_rates (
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

#### 1.3 `tax_ledger_entries` (`migrations/runner.py:1364-1379`)
```sql
    CREATE TABLE IF NOT EXISTS tax_ledger_entries (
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

#### 1.4 `tax_settlement_header` dan `tax_settlement_lines` (`migrations/runner.py:2666-2710`)
```sql
    CREATE TABLE IF NOT EXISTS tax_settlement_header (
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

    CREATE TABLE IF NOT EXISTS tax_settlement_lines (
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

---

### 2. Backend Eksisting (Verbatim Lengkap dengan Nomor Baris)

#### 2.1 `core/tax_helper.py` (`L174-345` — `record_tax_ledger_entry` & `reverse_tax_ledger_entries`)
Status: `[FULL FROZEN FILE]` (`L1-173` berisi validator `is_valid_npwp`, `calculate_wht`, `calc_effective_bps`, `generate_tax_journal_lines`, dan `verify_journal_balance`). Berikut kutipan penuh fungsi subledger pajak `L174-345`:

```python
174: def record_tax_ledger_entry(c, payload: Dict[str, Any], allow_offset: bool = False) -> int:
175:     """
176:     Mencatat transaksi ke dalam tax_ledger_entries untuk keperluan
177:     pelaporan e-SPT/e-Bupot terpisah dari Buku Besar riil.
178: 
179:     Args:
180:         c: Database cursor
181:         payload: Dictionary berisi:
182:             - no_dokumen (str)
183:             - modul_sumber (str)
184:             - partner_kode (str)
185:             - npwp_saat_transaksi (str)
186:             - dpp_sen (int)
187:             - tarif_bps (int)
188:             - tax_nominal_sen (int)
189:             - tax_jenis_kode (str)
190:             - branch_id (int, default current branch)
191:             - journal_kode / link_01 (str, optional)
192:             - link_02 (str, optional)
193:         allow_offset: bool, default False. Jika True, mengizinkan dpp_sen dan tax_nominal_sen bernilai negatif untuk pembalik/offset resmi.
194: 
195:     Returns:
196:         int: ID baris yang baru disisipkan.
197:     """
198:     from core.settings import get_current_branch_id
199:     branch_id_val = payload.get("branch_id")
200:     if not branch_id_val or branch_id_val == 0:
201:         branch_id_val = get_current_branch_id(c)
202:     link_01_val = payload.get("journal_kode") or payload.get("link_01") or None
203:     link_02_val = payload.get("link_02") or None
204: 
205:     dpp_sen = payload.get("dpp_sen", 0)
206:     tarif_bps = payload.get("tarif_bps", 0)
207:     tax_nominal_sen = payload.get("tax_nominal_sen", 0)
208: 
209:     if not allow_offset:
210:         if dpp_sen < 0 or tarif_bps < 0 or tax_nominal_sen < 0:
211:             raise ValueError("dpp_sen, tarif_bps, dan tax_nominal_sen tidak boleh negatif.")
212:     else:
213:         if tarif_bps < 0:
214:             raise ValueError("tarif_bps tidak boleh negatif.")
215: 
216:     sql = """
217:     INSERT INTO tax_ledger_entries (
218:         no_dokumen, modul_sumber, partner_kode, npwp_saat_transaksi,
219:         dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id, link_01, link_02, created_by
220:     ) VALUES (
221:         ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
222:     )
223:     """
224:     created_by_val = (payload.get("created_by") or "").strip() or "system"
225:     params = (
226:         payload.get("no_dokumen", ""),
227:         payload.get("modul_sumber", ""),
228:         payload.get("partner_kode", ""),
229:         payload.get("npwp_saat_transaksi", ""),
230:         dpp_sen,
231:         tarif_bps,
232:         tax_nominal_sen,
233:         payload.get("tax_jenis_kode", ""),
234:         branch_id_val,
235:         link_01_val,
236:         link_02_val,
237:         created_by_val,
238:     )
239:     return c.execute(sql + " RETURNING id", params).scalar()
240: 
241: 
242: # [OVERRIDE FROZEN FILE — TIKET T-07 K-10: Append-Only Non-Destructive Tax Ledger Reversal]
243: def reverse_tax_ledger_entries(
244:     c,
245:     *,
246:     modul_sumber_in: tuple[str, ...],
247:     branch_id: int,
248:     no_dokumen: Optional[str] = None,
249:     link_01: Optional[str] = None,
250:     reversal_ref: str = "",
251:     created_by: str = "",
252: ) -> List[Dict[str, Any]]:
253:     """
254:     Membatalkan baris aktif pada `tax_ledger_entries` secara non-destructive
255:     dengan menyisipkan entri pembalik (append-only offset) tanpa DELETE FROM.
256:     """
257:     doc_val = no_dokumen.strip() if isinstance(no_dokumen, str) else no_dokumen
258:     link_val = link_01.strip() if isinstance(link_01, str) else link_01
259:     if not doc_val and not link_val:
260:         raise ValueError("Minimal salah satu dari 'no_dokumen' atau 'link_01' wajib diisi.")
261: 
262:     allowed_moduls = {str(m).strip() for m in modul_sumber_in if str(m).strip()}
263:     if not allowed_moduls:
264:         return []
265: 
266:     if doc_val and link_val:
267:         raw_rows = c.execute(
268:             "SELECT * FROM tax_ledger_entries "
269:             "WHERE no_dokumen = ? AND link_01 = ? AND branch_id = ? "
270:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
271:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
272:             "ORDER BY id ASC",
273:             (doc_val, link_val, branch_id),
274:         ).fetchall()
275:     elif doc_val:
276:         raw_rows = c.execute(
277:             "SELECT * FROM tax_ledger_entries "
278:             "WHERE no_dokumen = ? AND branch_id = ? "
279:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
280:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
281:             "ORDER BY id ASC",
282:             (doc_val, branch_id),
283:         ).fetchall()
284:     else:
285:         raw_rows = c.execute(
286:             "SELECT * FROM tax_ledger_entries "
287:             "WHERE link_01 = ? AND branch_id = ? "
288:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
289:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
290:             "ORDER BY id ASC",
291:             (link_val, branch_id),
292:         ).fetchall()
293: 
294:     matched_rows = [
295:         dict(r) for r in raw_rows if (dict(r).get("modul_sumber") or "") in allowed_moduls
296:     ]
297:     if not matched_rows:
298:         return []
299: 
300:     existing_rev_rows = c.execute(
301:         "SELECT link_02 FROM tax_ledger_entries "
302:         "WHERE branch_id = ? AND COALESCE(modul_sumber, '') LIKE '%_void'",
303:         (branch_id,),
304:     ).fetchall()
305:     already_reversed_ids = set()
306:     for rev_r in existing_rev_rows:
307:         raw_l2 = dict(rev_r).get("link_02")
308:         if raw_l2:
309:             try:
310:                 parsed_l2 = json.loads(raw_l2) if isinstance(raw_l2, str) else raw_l2
311:                 if isinstance(parsed_l2, dict) and parsed_l2.get("original_tax_entry_id") is not None:
312:                     already_reversed_ids.add(int(parsed_l2["original_tax_entry_id"]))
313:             except Exception:
314:                 pass
315: 
316:     pending_rows = [te for te in matched_rows if te.get("id") not in already_reversed_ids]
317:     actor_val = (created_by or "").strip() or "system"
318: 
319:     for te in pending_rows:
320:         orig_doc = te.get("no_dokumen") or ""
321:         orig_modul = te.get("modul_sumber") or ""
322:         record_tax_ledger_entry(
323:             c,
324:             {
325:                 "no_dokumen": f"REV-{orig_doc}",
326:                 "modul_sumber": f"{orig_modul}_void",
327:                 "partner_kode": te.get("partner_kode") or "",
328:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
329:                 "dpp_sen": -int(te.get("dpp_sen") or 0),
330:                 "tarif_bps": int(te.get("tarif_bps") or 0),
331:                 "tax_nominal_sen": -int(te.get("tax_nominal_sen") or 0),
332:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "",
333:                 "branch_id": te.get("branch_id") or branch_id,
334:                 "link_01": reversal_ref or te.get("link_01"),
335:                 "link_02": json.dumps({
336:                     "reversal_of_doc": orig_doc,
337:                     "original_tax_entry_id": te.get("id"),
338:                     "original_link_02": te.get("link_02"),
339:                 }),
340:                 "created_by": actor_val,
341:             },
342:             allow_offset=True,
343:         )
344: 
345:     return pending_rows
```
*(Catatan `L1-173` `core/tax_helper.py`: berisi validator NPWP `is_valid_npwp` (`L26-31`), `calculate_wht` (`L36-57`), `calc_effective_bps` (`L60-67`), `generate_tax_journal_lines` (`L72-149`), dan `verify_journal_balance` (`L152-167`)).*

#### 2.2 `core/tax_policy.py` (`L126-183` & `L283-417` — klasifikasi pajak komersial & resolver)
Status: Non-Frozen.

```python
126: def domain_for_rate(jenis: str, kode: str) -> str:
127:     jenis = (jenis or "").strip().upper()
128:     base = get_statutory_base_code(kode)
129:     return "PAYROLL" if jenis == "BPJS" or base in PAYROLL_LEGACY_CODES or base in PPH21_STATUTORY_CODES else "COMMERCIAL"
130: 
131: 
132: def is_commercial_rate(rate: Mapping) -> bool:
133:     kode = str(rate.get("kode") or "")
134:     if is_statutory_code(kode):
135:         return False
136:     return domain_for_rate(str(rate.get("jenis") or ""), kode) == "COMMERCIAL"
137: 
138: 
139: def classify_commercial_tax_nature(jenis: str) -> str:
140:     """Klasifikasi eksplisit jenis pajak komersial menjadi PPN, PB1, atau PPH (fail-closed)."""
141:     j = str(jenis or "").strip().upper()
142:     if j in {"PPN", "PB1", "PPH"}:
143:         return j
144:     raise ValueError(f"Jenis pajak komersial '{j}' tidak didukung untuk faktur.")
145: 
146: 
147: def coa_policy_for_rate(jenis: str, kode: str) -> str:
148:     base = get_statutory_base_code(kode)
149:     jenis_upper = (jenis or "").strip().upper()
150:     if domain_for_rate(jenis, kode) == "PAYROLL" or base in COMMERCIAL_STATUTORY_CODES or jenis_upper == "PPN":
151:         return "NONE"
152:     if jenis_upper == "PB1":
153:         return "SALES_LIABILITY_REQUIRED_FOR_AR"
154:     return "PURCHASE_LIABILITY_REQUIRED_FOR_AP"
```

```python
283: _PPH_JENIS_UMKM_ALIASES = frozenset({"PPH_FINAL_UMKM", "UMKM_FINAL", "PPH_UMKM", "UMKM"})
284: _PPH_JENIS_KONSTRUKSI_ALIASES = frozenset({"PPH_FINAL", "PPH_FINAL_KONSTRUKSI", "KONSTRUKSI_FINAL"})
285: 
286: 
287: def normalize_pph_jenis(raw_jenis: str | None) -> str:
288:     """Kanonisasi label jenis potongan PPh pada pelunasan.
289: 
290:     Alias UMKM -> 'PPH_FINAL_UMKM'; alias konstruksi -> 'PPH_FINAL'; selainnya (mis. 'PPH_23')
291:     dikembalikan apa adanya (uppercase). Label yang disimpan ke metadata dengan begitu selalu
292:     sama dengan perlakuan akun yang dipakai jurnal.
293:     """
294:     jenis = (raw_jenis or "").strip().upper()
295:     if jenis in _PPH_JENIS_UMKM_ALIASES:
296:         return "PPH_FINAL_UMKM"
297:     if jenis in _PPH_JENIS_KONSTRUKSI_ALIASES:
298:         return "PPH_FINAL"
299:     return jenis
```

`core/tax_policy.py` (`L319-410`):
```python
319: def classify_commercial_pph_treatment(rate_kode: str, tax_regime: str | None = None) -> str:
320:     """
321:     Klasifikasi perlakuan akuntansi tarif PPh komersial yang didukung engine.
322:     Ditentukan HANYA oleh kode tarif pada transaksi (bukan setelan profil perusahaan):
323:     - 'PPH_FINAL': Beban PPh Final Konstruksi (Laba Rugi)
324:     - 'PPH_FINAL_UMKM': Beban PPh Final UMKM (Laba Rugi)
325:     - 'PPH_23': Uang Muka PPh 23 (Aset Lancar / Neraca)
326: 
327:     `tax_regime` dipertahankan sebagai parameter agar pemanggil lama tidak rusak,
328:     tetapi DIABAIKAN: rezim usaha tidak boleh membajak akun transaksi
329:     (mis. sewa alat berobjek PPh 23 pada kontraktor).
330:     """
331:     norm_code = normalize_tax_code(rate_kode)
332:     base_code = get_statutory_base_code(norm_code)
333: 
334:     # 1. PPh Final UMKM (PP 55/2022) — kode statutori, versi ikut dikenali
335:     if base_code == "PPH_FINAL_UMKM":
336:         return "PPH_FINAL_UMKM"
337: 
338:     # 2. PPh Final Jasa Konstruksi (PP 9/2021) — kode persis atau berversi
339:     if _construction_final_base(norm_code):
340:         return "PPH_FINAL"
341: 
342:     # 3. Default PPh Withholding komersial (PPh 23 Jasa/Sewa)
343:     return "PPH_23"
344: 
345: 
346: 
347: def get_commercial_tax_rate(
348:     c,
349:     tax_kode: str,
350:     transaction_date: str,
351:     context: str = "PURCHASE"
352: ) -> dict:
353:     """
354:     Satu pintu pembacaan tarif pajak komersial AP/AR dengan penegakan tanggal efektif dan proteksi domain:
355:     - Validasi keberadaan tarif aktif di database tax_rates (LEFT JOIN tax_jenis tj).
356:     - Memastikan tarif berdomain komersial (bukan parameter payroll/BPJS).
357:     - Menolak transaksi jika tanggal transaksi mendahului tanggal berlaku_mulai tarif.
358:     - Konteks PURCHASE (AP):
359:         * Memastikan tarif PPh telah memiliki coa_kode (utang pemotongan pembelian).
360:     - Konteks SALES (AR):
361:         * Menolak pemungutan PPN jika status_pkp perusahaan belum aktif (HTTP 400).
362:         * Memvalidasi batas masa pajak PKP via assert_pkp_effective_for_date (PMK 164/2023).
363:     """
364:     t = row(c.execute(
365:         "SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr "
366:         "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
367:         "WHERE tr.kode=? AND tr.is_active=1", (tax_kode,)
368:     ).fetchone())
369:     if not t:
370:         raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
371:     if not is_commercial_rate(t):
372:         ctx_upper = (context or "PURCHASE").strip().upper()
373:         module_label = "invoice penjualan" if ctx_upper in ("SALES", "AR", "PENJUALAN") else "invoice pembelian"
374:         raise HTTPException(400, f"Kode {tax_kode} adalah parameter payroll/BPJS dan tidak boleh digunakan pada {module_label}")
375:     if t['berlaku_mulai'] > transaction_date:
376:         raise HTTPException(400, f"Tarif {t['nama']} belum berlaku pada {transaction_date}")
377: 
378:     try:
379:         tax_nature = classify_commercial_tax_nature(t.get('jenis'))
380:     except ValueError as exc:
381:         raise HTTPException(400, str(exc)) from exc
382: 
383:     ctx_upper = (context or "PURCHASE").strip().upper()
384:     coa_to_use = (t.get('coa_kode') or t.get('default_coa_kode') or '').strip()
385:     if ctx_upper in ("SALES", "AR", "PENJUALAN"):
386:         if tax_nature == 'PPN':
387:             assert_pkp_effective_for_date(c, transaction_date)
388:         elif tax_nature == 'PB1':
389:             if not coa_to_use:
390:                 raise HTTPException(
391:                     400,
392:                     f"Tarif {tax_kode} (PB1) belum memiliki COA utang pajak daerah pada Master Tarif atau Jenis Pajak. "
393:                     "Lengkapi master tarif sebelum transaksi penjualan."
394:                 )
395:             assert_tax_liability_coa(
396:                 c,
397:                 coa_to_use,
398:                 label=f"Akun Utang Pajak Daerah ({tax_kode})",
399:                 account_role_desc="utang pajak daerah (PB1)",
400:             )
401:             t['coa_kode'] = coa_to_use
402:     else:
403:         if tax_nature == 'PPH' and not coa_to_use:
404:             raise HTTPException(
405:                 400,
406:                 f"Tarif {tax_kode} belum memiliki COA utang pemotongan pembelian. Lengkapi master tarif sebelum posting."
407:             )
408:         if not t.get('coa_kode') and coa_to_use and tax_nature == 'PPH':
409:             t['coa_kode'] = coa_to_use
410:     return t
```
*(Catatan `core/tax_policy.py:1-125`: konstanta `BPJS_CODES`, `PPH21_STATUTORY_CODES`, `COMMERCIAL_STATUTORY_CODES = {"PPH_FINAL_UMKM", "PPH_UMKM_PRIBADI_THRESHOLD", "PPH_UMKM_PLAFON_OMZET"}`, `resolve_statutory_rate`, `value_kind_for_code`.)*

#### 2.3 `core/tax_settlement_service.py` (Kontrak Eksisting Payroll)
Status: Non-Frozen (`L1-1050`).

1. **Header & Helper (`L1-145`):**
   - `_validate_periode_bounds(periode)` (`L18-33`): validasi `YYYY-MM`, mengembalikan `(start_date, next_month_start)`.
   - `_validate_iso_date(tanggal, label)` (`L36-45`): validasi `YYYY-MM-DD`.
   - `_generate_settlement_kode(c, tanggal)` (`L48-85`): delegasi ke `core.numbering.generate_kode(c, "tax_settlement", transaction_date=eff_date)` bila `rule_prefix != default_prefix` (di DB Production `TSRMB != TS`), fallback scan `tax_settlement_header` bila belum teraktivasi.
   - `validate_bank_account(c, bank_account_kode, branch_id)` (`L88-115`): isolasi `branch_id` (`403`), wajib `is_active=1` (`400`), wajib punya `coa_kode` (`400`).

2. **`get_settlement_preview(c, periode, branch_id)` (`L148-366`):**
   - Hanya mengueri `gaji_lines` (`gaji_header` `POSTED`) dan `upah_lines` (`upah_header` `POSTED`) yang belum terdaftar di `tax_settlement_lines` ber-header `DRAFT` atau `POSTED`:
     ```sql
217:           AND NOT EXISTS (
218:               SELECT 1 FROM tax_settlement_lines tsl
219:               JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
220:               WHERE tsl.source_type = 'GAJI'
221:                 AND tsl.source_kode = gh.kode
222:                 AND tsl.person_kode = gl.employee_kode
223:                 AND (tsh.branch_id = :branch_id OR :branch_id = 0)
224:                 AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
225:           )
     ```
   - Sama sekali tidak membaca `tax_ledger_entries` atau `tax_regime` komersial.

3. **`list_settlements(c, periode, branch_id)` (`L369-433`) & `get_settlement(c, kode, branch_id)` (`L436-521`):**
   - **PENTING:** Saat ini `list_settlements` (`L396-420`) melakukan `FROM tax_settlement_header tsh LEFT JOIN bank_accounts ... LEFT JOIN tax_settlement_lines tsl ON tsl.header_kode = tsh.kode` **TANPA memfilter `tsh.anchor_1`**, dan mengagregasi `pot_pph21_sen`, `pot_bpjs_kes_sen + beban_bpjs_kes_er_sen`, `pot_bpjs_tk_sen + beban_bpjs_tk_er_sen` langsung!
   - `get_settlement` (`L444-521`) juga membaca langsung `tax_settlement_header` tanpa filter `anchor_1` dan mengasumsikan `tsl.kat_emp = 'EMPLOYEE'` vs `workers`/`labor_members`.

4. **`create_settlement(c, payload, username, branch_id)` (`L524-698`):**
   - Kunci konkurensi: `c.lock_transaction_key(f"tax-settlement:{branch_id}:{periode}")` (`L535`).
   - `check_period_lock(c, tanggal)` (`L533`).
   - Nomor selalu dari `_generate_settlement_kode(c, tanggal)` (`L546`).
   - Validasi baris terhadap `candidate_map` server, tolak `409` jika sudah ada di `tax_settlement_lines` ber-header `DRAFT`/`POSTED` (`L590-609`).
   - Insert header (`status='Draft'`, `link_01=clean_ntpn`) dan lines (`L627-688`), lalu bila `payload.is_direct_post` memanggil `post_settlement_payment` (`L692-696`).

5. **`post_settlement_payment(...)` (`L851-990`) & `void_settlement(...)` (`L993-1050`):**
   - `post_settlement_payment`: kunci `tax-settlement-doc:{kode}`, cek `status == 'Draft'`, `validate_bank_account`, debit `akun_pph21`, `akun_hutang_bpjs_kes`, `_resolve_bpjs_tk_settlement_debits`, kredit `bank_coa`, panggil `write_journal(..., modul=SystemModule.TAX, source_type="tax_settlement", source_kode=kode, ...)`, update header `status = 'Posted', tanggal = tanggal` (`L940-965`), `write_audit`.
   - `void_settlement`: cek `reason` wajib non-kosong (`400`), jika `Posted` cek `check_period_lock` dan wajib punya `journal_ref_posting_kode` (`409`) lalu panggil `void_journal`, update header `status = 'Void'` (`L1039`), `write_audit`.

#### 2.4 `routes/tax_api.py` (`L602-778` — Endpoint Settlement Eksisting)
Status: `[FULL FROZEN FILE]` (di-override di T-09 & T-10).
- Master endpoint: `GET/POST/PUT/DELETE /api/tax/rates`, `POST /api/tax/rates/{id}/reactivate`, `GET/POST/PUT/DELETE /api/tax/jenis`, `POST /api/tax/jenis/{kode}/reactivate`, `GET /api/tax/ter-rates`.
- Settlement endpoint (`L726-778`):
  - `GET /api/tax/settlements/preview` (`periode` regex `^\d{4}-\d{2}$`)
  - `GET /api/tax/settlements` (`periode` opsional)
  - `GET /api/tax/settlements/{kode}`
  - `POST /api/tax/settlements` (`TaxSettlementCreateBody`)
  - `POST /api/tax/settlements/{kode}/post` (`TaxSettlementPostPaymentBody`)
  - `POST /api/tax/settlements/{kode}/void` (`TaxSettlementVoidBody`)

#### 2.5 `gl_engine/reports.py` (`commercial_tax_summary` `L966-1413` & `compute_canonical_turnover_and_tax_base` `L1448-1762`)
Status: `[FULL FROZEN FILE]`.
- `commercial_tax_summary` (`L966-1413`):
  - Membaca **3 sumber** via `UNION ALL` (`L1138-1180`):
    1. `purchase_invoices` + `purchase_invoice_lines` + `purchase_invoice_line_taxes` + `tax_rates` + `tax_jenis` (`source_type = 'PURCHASE'`). Membuktikan posting jurnal aktual via `_get_purchase_journal_tax_proof` (`L1095-1124`) untuk memisahkan `TERPOSTING_PPN_MASUKAN` vs `DISERAP_BIAYA` (Non-PKP) vs `BELUM_DIPOSTING` vs `SELISIH_JURNAL`; PB1 AP selalu `DISERAP_BIAYA` (`L1312-1317`); PPh AP berstatus `POTONGAN_WHT` dengan COA dari `COALESCE(tr.coa_kode, tj.default_coa_kode, '')`.
    2. `sales_invoices` + `sales_invoice_lines` + `sales_invoice_line_taxes` + `tax_rates` + `tax_jenis` (`source_type = 'SALES'`). PPN memakai `akun_ppn_keluaran`; PB1 memverifikasi COA kredit jurnal via `_posted_pb1_credit_coas` (`L1056-1078`); PPh memakai `classify_commercial_pph_treatment` (`PPH_FINAL` -> `akun_beban_pph_final_konstruksi`, `PPH_FINAL_UMKM` -> `akun_beban_pph_final_umkm`, `PPH_23` -> `akun_pph_dibayar_dimuka`) & memverifikasi debit jurnal via `_posted_pph_debit_coas`.
    3. `tax_ledger_entries` (`tle.modul_sumber = 'sales_payment_wht'`) `JOIN payment_in_header ph ON ph.kode = tle.link_01` (`source_type = 'SALES_PAYMENT'`, `L1168-1178`) — membaca `pph_jenis` dan `pph_coa_kode` dari JSON `tle.link_02` (`L1255-1275`).
    - *Catatan:* `commercial_tax_summary` **BELUM** membaca baris `tax_ledger_entries` dari `customer_dp`, `customer_dp_wht`, `customer_dp_apply`, `contractor_billing`, maupun `contractor_billing_retention`!
    - Pada `L1357`: `commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + tax_sen` (pertahankan tanda berarah, perbaikan `T-09` `F-53`), namun perhatikan `L1370`: `gl_by_coa` memakai `abs(int((record["debit"] - record["kredit"]) * 100))` saat membandingkan terhadap `tax_gl_recap`.
- `compute_canonical_turnover_and_tax_base` (`L1600-1762`) & `_query_period_turnover_components` (`L1448-1546`):
  - Mengagregasi omzet dari `kwitansi`, `sales_invoices` (`POSTED`/`OUTSTANDING`/`PARTIAL`/`PAID`/`LUNAS`), dan `gl_standalone_sen` (`ROLE_REVENUE_MAIN` non-subledger).
  - Saat `regime == "UMKM_FINAL"`: mengambil `rate_bp = resolve_statutory_rate(c, "PPH_FINAL_UMKM", end_date)` (50 bp = 0,5%) dan `threshold_sen = resolve_statutory_rate(c, "PPH_UMKM_PRIBADI_THRESHOLD", end_date)` bila `entity_legal_type == "PRIBADI"`, lalu menghasilkan `metode_default_legal` (`NETTO_AKRUAL_GL`) dan `metode_rekonsiliasi_bruto` (`BRUTO_REKONSILIASI`).

#### 2.6 `routes/reports_api.py` (`L121-511`) & `routes/period_routes.py` (`L663-674`, `L832-833`)
Status: Keduanya `[FULL FROZEN FILE]`.
- `routes/reports_api.py`:
  - `GET /api/reports/rekap-pajak` (`rep_pajak`, `L121-372`): memanggil `tax_gl_recap` atas `akun_ppn_masukan`, `akun_ppn_keluaran`, `akun_pph` (`akun_pph21`, `akun_pph23`, `akun_pph_dibayar_dimuka`, `akun_pph2529`, `akun_pph_badan`, `akun_pph_final_umkm`, `akun_beban_pph_final_konstruksi`, `akun_hutang_pph_final_konstruksi` + COA dari `tax_jenis`/`tax_rates`), dan `pb1_coas`, serta `compute_canonical_turnover_and_tax_base`.
  - Perhatikan `L297-300` pada `rep_pajak`:
    ```python
297:             if akun_pph_final_umkm:
298:                 umkm_row = next((x for x in pph if x['coa_kode'] == akun_pph_final_umkm), None)
299:                 if umkm_row:
300:                     pph_final_umkm_dibayar = umkm_row['debit']
    ```
    Baris ini membaca `umkm_row['debit']` pada `akun_pph_final_umkm` (`2230016` = Hutang PPh Final UMKM) sebagai `pph_final_umkm_dibayar`. Jadi bila setoran PPh Final UMKM menjurnal `Dr 2230016 / Cr Bank` (jika diakrualkan) atau `Dr 6660020 / Cr Bank` (jika direct expense), tampilan `pph_final_umkm_dibayar` di `rep_pajak` harus diperhatikan konsistensinya!
  - `GET /api/reports/tax-summary` (`rep_tax_summary`, `L374-511`): memanggil `commercial_tax_summary` + `compute_canonical_turnover_and_tax_base` + `panel_rekonsiliasi_pph23` + deteksi anomali `KWITANSI_TERMIN`.
- `routes/period_routes.py` (`L663-674` & `L832-833`):
  ```python
663:     # 5. Berkas Penyelesaian Pajak Draft — TASK M-006-4 (Tax Compliance / DJP)
664:     c.execute(
665:         "SELECT COUNT(*) FROM tax_settlement_header "
666:         "WHERE periode = ? AND branch_id = ? AND UPPER(status) = 'DRAFT'",
667:         (periode, branch_id)
668:     )
669:     draft_tax_settlements = c.fetchone_raw()[0]
670:     if draft_tax_settlements > 0:
671:         blockers.append(
672:             f"Prosedur Perpajakan: Terdapat {draft_tax_settlements} berkas penyelesaian pajak "
673:             f"(Tax Settlement) berstatus Draft. Posting atau batalkan terlebih dahulu."
674:         )
  ```
  Guard ini **sudah mencakup seluruh baris `tax_settlement_header`** berstatus `DRAFT` untuk `periode` dan `branch_id` terkait (tanpa filter `anchor_1`), sehingga jika setoran komersial memakai `tax_settlement_header`, Tutup Buku otomatis menjaga berkas Draft komersial tanpa menyentuh `period_routes.py`!

#### 2.7 `core/settings.py` & `routes/settings_api.py`
- `core/settings.py` (Non-Frozen): menyediakan `get_pkp_declaration`, `is_pph21_withholder`, `is_pkp_effective_for_date` (`L74-114`), `assert_pkp_effective_for_date` (`L117-157`), `assert_expense_coa` (`L297-343`), `assert_asset_coa` (`L373-409`), `assert_tax_withholding_coa` (`L463-511`), `assert_tax_liability_coa` (`L514-561`), `assert_purchase_tax_liability_coa` (`L564-571`).
- `routes/settings_api.py` (`[FULL FROZEN FILE]`):
  - `_COA_KEYS` (`L35-62`) dan `_ALLOWED_SETTINGS_KEYS` (`L76-123`) sudah me-whitelist lengkap key pajak komersial:
    - Profil: `status_pkp`, `pkp_effective_date`, `pkp_revoked_date`, `ppn_rate`, `status_pemotong_pph21`, `tax_regime`, `tax_tier`, `tax_profile_locked`, `entity_legal_type`
    - COA: `akun_ppn_masukan`, `akun_ppn_keluaran`, `akun_pph21`, `akun_pph23`, `akun_pph_dibayar_dimuka`, `akun_pph2529`, `akun_pph_badan`, `akun_pph_final_umkm`, `akun_beban_pph_final_umkm`, `akun_beban_pph_final_konstruksi`, `akun_hutang_pph_final_konstruksi`
  - Catatan validasi `put_settings` (`L562-580`): untuk key pajak di `_COA_KEYS`, `put_settings` saat ini hanya memeriksa `assert_leaf_coa` (belum ada cabang validasi khusus `assert_tax_liability_coa` / `assert_expense_coa` untuk `akun_ppn_*`, `akun_pph_*`, `akun_beban_pph_final_umkm`).

#### 2.8 `routes/__init__.py` (`L44`, `L97`, `L297-319` — Registrasi & RBAC `tax_router`)
Status: Non-Frozen.
```python
297:     # 3. Pajak, Bank, Kas Kecil, & Periode
298:     _tax_settlement_paths = {
299:         "/api/tax/settlements/preview",
300:         "/api/tax/settlements",
301:         "/api/tax/settlements/{kode}",
302:         "/api/tax/settlements/{kode}/post",
303:         "/api/tax/settlements/{kode}/void",
304:     }
305:     _attach_get_guard(
306:         tax_router,
307:         Depends(require_any_module_view("admin", "reports", "payroll", block_field_mandor=True)),
308:         include_paths=_tax_settlement_paths,
309:     )
310:     _attach_write_guard(
311:         tax_router,
312:         Depends(require_any_module_write("admin", "payroll", block_field_mandor=True)),
313:         include_paths=_tax_settlement_paths,
314:     )
315:     _attach_write_guard(
316:         tax_router,
317:         Depends(require_module("admin")),
318:         exclude_paths=_tax_settlement_paths,
319:     )
```

#### 2.9 Peta Produsen & Reverser `tax_ledger_entries` Seluruh Repositori (Hasil Grep Empiris)
Seluruh pemanggil `record_tax_ledger_entry` dan `reverse_tax_ledger_entries` di repositori aktif:

| File & Baris | `modul_sumber` | `tax_jenis_kode` | Isi `link_01` & `link_02` | Sifat Akuntansi / Arah GL |
|---|---|---|---|---|
| `routes/purchase_api.py:993-1003` (`create_invoice`) & `L2316-2326` (`create_instant_cash`) | `"purchase"` | `tr.jenis` (`"PPN"` \| `"PPH"`) *(PB1 & PPN Non-PKP dilewati)* | `link_01 = jnl_kode`, `link_02 = None` | **PPN**: Aset PPN Masukan (`Dr akun_ppn_masukan`). **PPH**: Utang PPh Potong Vendor (`Cr tr.coa_kode`) — **Wajib Setor** |
| `routes/purchase_api.py:1118-1125` (`void_purchase_invoice`) | `"purchase_void"` (`REV-...`) | sama | `link_01 = rev_jnl_kode`, `link_02 = JSON{original_tax_entry_id}` | Pembalik AP (`T-07`) |
| `routes/sales_api.py:999-1009` (`create_invoice`) | `"sales"` | `tr.jenis` (`"PPN"` \| `"PB1"` \| `"PPH"`) | `link_01 = jnl_kode`, `link_02 = None` | **PPN**: Utang PPN Keluaran (`Cr akun_ppn_keluaran`). **PB1**: Utang PB1 (`Cr tr.coa_kode`). **PPH**: Aset/Beban Dipotong Pelanggan (`Dr`) — **BUKAN Kewajiban Setor** |
| `routes/sales_api.py:1111-1126` (`void_invoice`) | `"sales_void"` & `"customer_dp_apply_void"` | sama | `link_01 = rev_jnl_kode`, `link_02 = JSON{original_tax_entry_id}` | Pembalik AR (`T-07`) |
| `routes/sales_api.py:1509-1526` (`_create_payment_in_core`) | `"sales_payment_wht"` | `"PPH"` | `link_01 = pay_kode`, `link_02 = JSON{pph_jenis, pph_coa_kode, ...}` | Aset/Beban PPh Dipotong Pelanggan saat lunas (`Dr`) — **BUKAN Kewajiban Setor** |
| `routes/sales_api.py:1611-1618` (`void_payment_in`) | `"sales_payment_wht_void"` | `"PPH"` | `link_01 = rev_jnl_kode`, `link_02 = JSON{original_tax_entry_id}` | Pembalik WHT pelunasan AR (`T-07`) |
| `routes/direct_sales_api.py:584-594` (`create_direct_cash_sale`) | `"sales"` | `tr.jenis` (`"PPN"` \| `"PB1"` \| `"PPH"`) | `link_01 = jnl_kode`, `link_02 = None` | Sama seperti `sales_api` |
| `routes/direct_sales_api.py:946-953` (`void_direct_cash_sale`) | `"sales_void"` | sama | `link_01 = rev_jnl_kode`, `link_02 = JSON{original_tax_entry_id}` | Pembalik POS (`T-07`) |
| `routes/customer_dp_api.py:608-633, 839-864` (terima DP) | `"customer_dp"` / `"customer_dp_wht"` | `"PPN"` / `"PPH"` | `customer_dp`: `link_01=jnl_kode, link_02=None`; `customer_dp_wht`: `link_01=dp_kode` | **PPN**: Utang PPN Keluaran DP (`Cr`). **PPH**: Dipotong pelanggan (`Dr`) |
| `routes/customer_dp_api.py:1140-1162, 1506-1526` (`_apply_dp_core` / `_resolve_dp_core`) | `"customer_dp_apply"` | `"PPN"` | `dpp_sen = -base_share`, `tax_nominal_sen = -vat_share`, `link_01 = target_kode / dp_kode` | **Offset negatif PPN DP** (`-PPN`) saat dialokasikan ke faktur/kwitansi |
| `routes/customer_dp_api.py:1198-1211` (`_void_dp_tax_ledger_reversal`) | `*_void` | `"PPN"` / `"PPH"` | `link_01 = target_jnl`, `link_02 = JSON{original_tax_entry_id}` | Pembalik DP |
| `routes/contractor_billing_api.py:1712-1722` (`post_contractor_billing`) & `L2754-2766` (`post_retention_claim`) | `"contractor_billing"` / `"contractor_billing_retention"` | `"PPN"` | `link_01 = jnl_kode / retention_kode`, `link_02 = None / JSON` | Utang PPN Keluaran Termin/Retensi (`Cr akun_ppn_keluaran`) |
| `routes/contractor_billing_api.py:1969-1982, 2215-2228, 2246-2259` (`void_contractor_billing`) | `*_void` | `"PPN"` | `link_01 = rev_jnl_kode`, `link_02 = JSON{original_tax_entry_id}` | Pembalik Kwitansi & DP apply |

*Pemeriksaan tambahan `vendor_contract_billings`:* Grep ke seluruh backend menunjukkan `vendor_contract_billings` baru memiliki definisi DDL (`migrations/runner.py:2871`) dan entry `core/database/verifier.py:63`; belum ada endpoint atau produsen pajak subkontraktor di `routes/`.

---

### 3. Frontend Eksisting (Verbatim)

#### 3.1 `frontend-v2/src/pages/RekapPajakPage.jsx` (`L1-1155`)
Status: Non-Frozen.
- **RBAC UI (`L26-34`):**
  ```jsx
26:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
27:   const effPerms = user?.effective_permissions;
28:   const canWriteSettlement = useMemo(() => {
29:     if (isReserved || effPerms === '*') return true;
30:     if (!effPerms || typeof effPerms !== 'object') return false;
31:     return ['admin', 'payroll'].some(
32:       (mod) => Array.isArray(effPerms[mod]) && effPerms[mod].includes('create')
33:     );
34:   }, [isReserved, effPerms]);
  ```
- **Struktur Tab (`L19, L349-361`):** hanya memiliki 2 tab: `'settlement'` (*Setoran PPh 21 & BPJS (Payroll)*) dan `'rekap'` (*Laporan PPN & PPh*).
- **State & Modal (`L40-81`, `L756-1152`):**
  - `createModal` memanggil `getSettlementPreview(currentPeriode)` dan `createSettlement(payload)`, menampilkan 4 kartu metric Payroll (`Personel`, `Total PPh 21`, `BPJS Kesehatan`, `BPJS Ketenagakerjaan`).
  - `execModal` memanggil `postSettlementPayment(kode, { bank_account_kode, tanggal, ntpn_billing })`.
  - `detailModal` memanggil `getSettlementDetail(kode)`, merender kolom Payroll (`Personel`, `Kategori`, `Bruto`, `PPh 21`, `BPJS Kes`, `BPJS TK`, `Total Setor`).
  - `voidModal` memanggil `voidSettlement(kode, reason)`.
  - Tab `'rekap'` memanggil `GET('/reports/rekap-pajak?...')`, merender kartu PPN Masukan/Keluaran/Kurang-Lebih, Omzet UMKM + PPh Final Terutang/Disetor, PPh Final Konstruksi, serta Detail PPN & Detail PPh.
- **Route & Menu (`App.jsx:248` & `menuModules.js:75`):**
  - `App.jsx:248`: `<Route path="rep/tax" element={<RequireModuleRoute moduleKey={['reports', 'admin', 'payroll']}><RekapPajakPage /></RequireModuleRoute>} />`
  - `menuModules.js:75`: `"REP-07": ["reports", "admin", "payroll"]`

#### 3.2 `frontend-v2/src/api/tax.js` (`L1-13` — utuh)
Status: Non-Frozen.
```javascript
1: // import { GET, POST, PUT, DEL } from './client';
2: import { GET, POST } from './client'; // PUT, DEL diarsipkan (unused)
3: 
4: export const getTaxRates = () => GET('/tax/rates');
5: export const getTaxJenis = () => GET('/tax/jenis');
6: export const getTaxPtkpList = () => GET('/tax-base/ptkp');
7: 
8: export const getSettlementPreview = (periode) => GET(`/tax/settlements/preview?periode=${periode}`);
9: export const getSettlements = (periode) => GET(periode ? `/tax/settlements?periode=${periode}` : '/tax/settlements');
10: export const getSettlementDetail = (kode) => GET(`/tax/settlements/${kode}`);
11: export const createSettlement = (data) => POST('/tax/settlements', data);
12: export const postSettlementPayment = (kode, data) => POST(`/tax/settlements/${kode}/post`, data);
13: export const voidSettlement = (kode, reason) => POST(`/tax/settlements/${kode}/void`, { reason });
```
*(Client lain: `frontend-v2/src/api/reports.js:83-86` `getRekapPajak` memanggil `GET('/reports/rekap-pajak')`, dan `frontend-v2/src/api/purchase.js:140` memanggil `GET('/tax/rates')`.)*

#### 3.3 `frontend-v2/src/pages/DasarPajakPage.jsx` & `AccountingSettingsTab.jsx`
- `DasarPajakPage.jsx` (`[FULL FROZEN FILE]`):
  - Tab `jenis` (`L893-985`): mengelola `tax_jenis` (`label`, `requires_pkp`, `default_coa_kode`). Untuk `PB1` dan `PPH`, memilih COA via `withholdingCoaOptions` (`report_type === 'BS' && normal_balance === 'K' && !/modal|ekuitas|equity/i`); untuk `PPN` dan `BPJS`, COA dikunci karena dikelola di Pengaturan Akuntansi.
  - Tab `rates` (`L987-1506`): mengelola `tax_rates` (`kode`, `nama`, `jenis`, `tarif_bp`, `coa_kode`, `berlaku_mulai`). Untuk `PPH` non-payroll & `PB1`, menggunakan `withholdingCoaOptions`; untuk `PPN`, COA tidak diisi di tarif.
- `AccountingSettingsTab.jsx` (Non-Frozen, `L436-524`): mengelola `tax_regime` (`CORPORATE_NORMAL`, `UMKM_FINAL`, `KONSTRUKSI_FINAL`), `akun_ppn_masukan`, `akun_ppn_keluaran`, `akun_pph23`, `akun_pph_dibayar_dimuka`, `akun_beban_pph_final_umkm`, `akun_pph_final_umkm`, `akun_beban_pph_final_konstruksi`, `akun_hutang_pph_final_konstruksi`, `akun_pph2529`, `akun_pph_badan`, dan `akun_pph21`.

---

### 4. Observasi Read-Only DB Production (`dbx\coffee - REMBRANDT.db`)

*(Query dijalankan 100% read-only via SQLite URI `mode=ro`; data riil DB Production adalah DATA observasi, bukan kontrak kode).*

#### 4.1 `settings` Terkait Pajak (22 baris)
| `key` | `value` | `updated_at` |
|---|---|---|
| `akun_beban_pph21` | `6660010` | `2026-09-20 00:06:06` |
| `akun_beban_pph_final_konstruksi` | `6660018` | `2026-10-07 07:16:31` |
| `akun_beban_pph_final_umkm` | `6660020` | `NULL` |
| `akun_hutang_pph_final_konstruksi` | `2230013` | `2026-10-07 07:16:31` |
| `akun_pph21` | `2230011` | `2026-09-20 00:06:06` |
| `akun_pph23` | `2230012` | `2026-09-24 08:13:58` |
| `akun_pph2529` | `1150013` | `2026-09-20 00:06:06` |
| `akun_pph_badan` | `2230014` | `2026-09-26 03:40:13` |
| `akun_pph_dibayar_dimuka` | `1150017` | `2026-10-21 15:49:16` |
| `akun_pph_final_umkm` | `2230016` | `2026-10-07 07:17:32` |
| `akun_ppn_keluaran` | `2230010` | `2026-10-21 15:49:16` |
| `akun_ppn_masukan` | `1150012` | `2026-10-21 15:49:16` |
| `dasar_pengenaan_pph` | `["gaji_pokok","tunj_jabatan","tunj_makan","tunj_transport","lembur","tunj_lain"]` | `2026-09-19 06:30:36` |
| `dasar_pengenaan_pph_upah` | `["upah_pokok","lembur","uang_makan","uang_transport","uang_lain"]` | `NULL` |
| `pajak_resto_aktif` | `0` | `NULL` |
| `pkp_effective_date` | `""` | `NULL` |
| `ppn_rate` | `11` | `NULL` |
| `status_pemotong_pph21` | `0` | `2026-09-26 14:05:12` |
| `status_pkp` | `0` | `2026-10-07 05:26:10` |
| `tax_profile_locked` | `1` | `2026-11-03 06:51:27` |
| `tax_regime` | `UMKM_FINAL` | `2026-10-07 07:17:32` |
| `tax_tier` | `TIER_NON_PKP` | `NULL` |

#### 4.2 `tax_jenis` (4 baris) & `tax_rates` (31 baris)
- `tax_jenis`: `BPJS` (`requires_pkp=0`, `default_coa_kode=NULL`), `PB1` (`requires_pkp=0`, `default_coa_kode=NULL`), `PPH` (`requires_pkp=0`, `default_coa_kode=NULL`), `PPN` (`requires_pkp=1`, `default_coa_kode=NULL`).
- `tax_rates` komersial & statutory komersial yang aktif:
  - `id=1`: `PPN` (`PPN 11%`, `jenis='PPN'`, `tarif_bp=1100`, `coa_kode=NULL`, `berlaku_mulai='2022-04-01'`, `branch_id=10000`)
  - `id=2`: `PPH21-VENDOR` (`PPh 21 Vendor / Tenaga Ahli 5%`, `jenis='PPH'`, `tarif_bp=500`, `coa_kode='2230015'`, `berlaku_mulai='2024-01-01'`, `branch_id=10000`)
  - `id=18`: `PPH23-JASA` (`PPh 23 Jasa 2%`, `jenis='PPH'`, `tarif_bp=200`, `coa_kode='2230012'`, `berlaku_mulai='2026-01-01'`, `branch_id=10000`)
  - `id=19`: `PPH4A2-KONSTR-KECIL` (`PPh Final Konstruksi 1.75%`, `jenis='PPH'`, `tarif_bp=175`, `coa_kode='2230013'`, `berlaku_mulai='2026-01-01'`, `branch_id=10000`)
  - `id=20`: `PPH4A2-KONSTR-NON` (`PPh 4(2) Konstruksi Non-Kualifikasi 4%...`, `jenis='PPH'`, `tarif_bp=400`, `coa_kode='2230013'`, `berlaku_mulai='2026-01-01'`, `branch_id=10000`)
  - `id=22`: `PB1-10` (`PB1 Restoran 10%`, `jenis='PB1'`, `tarif_bp=1000`, `coa_kode=NULL`, `berlaku_mulai='2024-01-01'`, `branch_id=0`)
  - `id=48`: `PPH_FINAL_UMKM` (`PPh Final UMKM PP 23/2018 (0.5%)`, `jenis='PPH'`, `tarif_bp=50`, `coa_kode=NULL`, `berlaku_mulai='2018-07-01'`, `branch_id=0`)
  - `id=105`: `PPH_UMKM_PRIBADI_THRESHOLD` (`50000000000` sen = Rp 500jt)
  - `id=135`: `PPH_UMKM_PLAFON_OMZET` (`480000000000` sen = Rp 4,8M)
  - *(Sisanya 22 baris adalah parameter `BPJS` dan `PPH21_*` Payroll)*.

#### 4.3 `numbering_rules` (43 entri)
Seluruh entri aktif (`is_active=1`) telah ber-prefix cabang `RMB`. Entri pajak:
- `entity_name='tax_settlement'`, `label='Penyetoran Pajak & BPJS'`, `prefix='TSRMB'`, `sequence_padding=3`, `period_type='monthly'`, `table_name='tax_settlement_header'`, `column_name='kode'`, `current_sequence=0`, `last_period=''`.

#### 4.4 Ringkasan Tabel Transaksi Pajak & GL Pajak
- `tax_ledger_entries`: **0 baris**
- `tax_settlement_header`: **0 baris**
- `tax_settlement_lines`: **0 baris**
- `purchase_invoice_line_taxes`: **0 baris** | `sales_invoice_line_taxes`: **0 baris** | `kwitansi`: **0 baris** | `vendor_contract_billings`: **0 baris**
- Mutasi GL pada seluruh akun pajak (`ROLE_TAX_PAYABLE`, `ROLE_TAX_PREPAID`, `6660010/13/15/18/20`): hanya **1 transaksi** di `6660015` (*Beban PPh Final Bunga Bank*) sebesar `5121` sen (Rp 51,21).

#### 4.5 Daftar `coa` Terkait Pajak di DB Production
- **Aset (`BS/D`, `ROLE_TAX_PREPAID`):** `1150012` (PPN Masukan), `1150013` (PPh 25 Dibayar Dimuka), `1150017` (PPh 23 Dibayar Dimuka).
- **Liabilitas (`BS/K`, `ROLE_TAX_PAYABLE`):** `2230010` (Hutang PPN Keluaran), `2230011` (Hutang PPh 21 Karyawan), `2230012` (Hutang PPh 23 Jasa), `2230013` (Hutang PPh 4(2) Konstruksi), `2230014` (Hutang PPh Badan PPh 29), `2230015` (Hutang PPh 21 Vendor/Tenaga Ahli), `2230016` (Hutang PPh Final UMKM PP 55/2022). *(Belum ada COA khusus PB1 di DB Production).*
- **Beban (`PL/D`, `ROLE_EXPENSE_OPERATIONAL`):** `6660010` (Beban PPh 21 Ditanggung Prsh), `6660013` (Beban PPh Badan), `6660015` (Beban PPh Final Bunga Bank), `6660018` (Beban PPh Final Jasa Konstruksi), `6660020` (Beban PPh Final UMKM PP 55/2022).
- **Rekening Bank Aktif (`bank_accounts`):** `BNKRMB-BCA001` (`BCA PROYEK`, `1270290350`, `coa_kode='1110010'`, `branch_id=10000`).
- **Matriks `module_registry` & `user_permissions`:** Tidak ada `module_key` khusus `tax`; modul yang relevan adalah `admin`, `reports`, `settings`, `purchase`, `sales`, `payroll`. Pada template bawaan DB Prod: `TPL:Mandor Lapangan` hanya memegang `payroll` (`can_view=1, can_create=1`); `TPL:Kasir` memegang `reports.can_view=1` (`can_create=0`); `TPL:Viewer` memegang `can_view=1` (`can_create=0`); `TPL:Manajer` memegang `reports.can_view=1, admin.can_view=1, settings.can_view=1` (`can_create=0`) serta `payroll`/`purchase`/`sales` penuh; `TPL:Owner` memegang semua modul penuh.

---

## KANDIDAT TEMUAN BARU (PASCA `T-13` / `F-69`)

1. **`F-70` *(Kandidat Temuan — `DDL-DBV87`)* — `migrations/runner.py:2666-2710`:** `tax_settlement_lines` didesain eksklusif untuk Payroll (`person_kode`, `kat_emp`, `nominal_bruto_sen`, `pot_bpjs_kes_sen`, `pot_bpjs_tk_sen`, `pot_pph21_sen`, `beban_bpjs_kes_er_sen`, `beban_bpjs_tk_er_sen`, seluruhnya `CHECK >= 0`) dan tidak memiliki kolom `tax_jenis_kode`, `tax_rate_kode`, `coa_kode`, maupun kolom nominal pajak komersial bertipe `INTEGER`.
2. **`F-71` *(Kandidat Temuan — `KODE-VALID`)* — `routes/purchase_api.py:993-1003, 2316-2326`, `routes/sales_api.py:999-1009`, `routes/direct_sales_api.py:584-594`, `routes/contractor_billing_api.py:1712-1722, 2754-2766`:** `record_tax_ledger_entry` hanya menyimpan `tax_jenis_kode` (`'PPN'`, `'PPH'`, `'PB1'`) dan mengisi `link_02 = NULL`, tanpa menyimpan `tax_rate_kode` ataupun `coa_kode` transaksi (berbeda dengan `sales_payment_wht`). Akibatnya, resolusi COA akun utang PPh AP (PPh 23 vs PPh 4(2) vs PPh 21 Vendor) dan PB1 saat setoran tidak dapat dilakukan hanya dari `tax_ledger_entries` tanpa men-JOIN `purchase_invoice_line_taxes` / `sales_invoice_line_taxes` + `tax_rates` + `journal_lines`.
3. **`F-72` *(Kandidat Temuan — `ISOLASI-DOMAIN` & `PSAK-AUDIT`)* — `core/tax_settlement_service.py:369-521` & router hulu (`purchase_api.py`, `sales_api.py`, `direct_sales_api.py`, `customer_dp_api.py`, `contractor_billing_api.py`):** (a) `list_settlements` & `get_settlement` tidak memfilter `anchor_1` pada `tax_settlement_header`; (b) belum ada guard `HTTP 409` saat void dokumen hulu apabila entri `tax_ledger_entries`-nya (atau masa PPN-nya) sudah masuk setoran aktif (`Draft`/`Posted`); (c) `commercial_tax_summary` di `gl_engine/reports.py:1138-1180` belum mengikutsertakan `customer_dp*` dan `contractor_billing*` dari `tax_ledger_entries`.
4. **`F-73` *(Kandidat Temuan — `KONSISTENSI-AKUN` & `DATA-DB`)* — `routes/reports_api.py:297-300` & DB Production (`tax_rates`):** (a) `rep_pajak` membaca `pph_final_umkm_dibayar` dari kolom `debit` pada `akun_pph_final_umkm` (`2230016` = Liabilitas), bukan `akun_beban_pph_final_umkm` (`6660020`); (b) di DB Production, `PB1-10` aktif tanpa COA (`coa_kode=NULL`, `default_coa_kode=NULL`); (c) `vendor_contract_billings` (`DBV-87`) belum memiliki router/service di kode aplikasi.

---

## TAHAP B — ANALISIS ARSITEKTUR & OPSI KEPUTUSAN

### 1. Klasifikasi Alur Akuntansi per Jenis Pajak Komersial (PSAK)

#### A. PPN (Hanya PKP — `is_pkp_effective_for_date` / Masa Pajak PKP)
- **Basis Data & Perhitungan Masa Pajak (`YYYY-MM`):**
  - **PPN Keluaran (`OUT` — Liabilitas `akun_ppn_keluaran`):** Agregasi neto `tax_nominal_sen` dari `tax_ledger_entries` dengan `tax_jenis_kode = 'PPN'` dan `modul_sumber IN ('sales', 'sales_void', 'customer_dp', 'customer_dp_void', 'customer_dp_apply', 'customer_dp_apply_void', 'contractor_billing', 'contractor_billing_void', 'contractor_billing_retention', 'contractor_billing_retention_void')` pada `branch_id` dan periode tanggal dokumen terkait (`<= akhir bulan` atau masa pajak `YYYY-MM`).
  - **PPN Masukan (`IN` — Aset Lancar `akun_ppn_masukan`):** Agregasi neto `tax_nominal_sen` dari `tax_ledger_entries` dengan `tax_jenis_kode = 'PPN'` dan `modul_sumber IN ('purchase', 'purchase_void')` (sudah dijamin bebas Non-PKP oleh `purchase_api.py:988` dan `F-13`).
  - **Rekonsiliasi Awal Terhadap Saldo GL:** Sebelum posting, wajib verifikasi bahwa saldo akun `akun_ppn_keluaran` (kredit neto) >= `pk_net_sen` dan saldo akun `akun_ppn_masukan` (debit neto) >= `pm_net_sen` apabila ingin dikompensasi penuh, agar jurnal setoran tidak membuat akun aset/liabilitas berbalik saldo secara diam-diam.
- **Perlakuan Kurang Bayar vs Lebih Bayar:**
  - **Kurang Bayar (`pk_net_sen > pm_net_sen`):**
    - `kurang_bayar_sen = pk_net_sen - pm_net_sen` (`> 0`).
    - Jurnal GL (`SystemModule.TAX`, `source_type = 'commercial_tax_settlement'`):
      - `Dr akun_ppn_keluaran` = `pk_net_sen`
      - `Cr akun_ppn_masukan` = `pm_net_sen` *(hanya jika `pm_net_sen > 0`)*
      - `Cr bank_accounts.coa_kode` = `kurang_bayar_sen`
  - **Nihil / Lebih Bayar (`pk_net_sen <= pm_net_sen`):**
    - **Tidak ada pembayaran kas ke negara (`kas_keluar = 0`).**
    - Dalam SPT Masa PPN, kelebihan PPN Masukan dikompensasikan ke masa pajak berikutnya (atau restitusi). Namun di `DBV-87` tanpa tabel carry-forward lintas masa, kompensasi lintas masa tidak boleh ditebak secara implisit; untuk `DBV-87`, status Lebih Bayar ditampilkan sebagai status informatif non-payable (*"Lebih Bayar — Tidak Ada Setoran Kas"*).

#### B. PPh Potong/Pungut Sisi AP (PPh 23, PPh 4(2) Konstruksi, PPh 21 Vendor) vs Kredit Pajak Sisi AR
- **Pemisahan Mutlak Kewajiban Setor (AP) vs Hak/Beban Pemotongan oleh Pihak Lain (AR):**
  - **Sisi AP (`modul_sumber IN ('purchase', 'purchase_void')`, `tax_jenis_kode = 'PPH'`):** Perusahaan bertindak sebagai **Pemotong Pajak** vendor. Saldo pada `tax_rates.coa_kode` (misal `2230012`, `2230013`, `2230015`) bersaldo normal **Kredit (Liabilitas)**. **WAJIB DISETOR.**
  - **Sisi AR (`modul_sumber IN ('sales', 'sales_void', 'sales_payment_wht', 'sales_payment_wht_void', 'customer_dp_wht', 'customer_dp_wht_void')`):** Pelanggan bertindak sebagai pemotong terhadap tagihan kita (`akun_pph_dibayar_dimuka` `1150017` atau `akun_beban_pph_final_*`). **HARAM** muncul dalam daftar kewajiban setor pajak!
- **Jurnal Setoran PPh AP:**
  - Dikelompokkan per `coa_kode` (atau per jenis kode pajak / NTPN billing karena kode billing PPh 23 vs PPh 4(2) vs PPh 21 Vendor terpisah di DJP):
    - `Dr coa_kode` (masing-masing akun liabilitas PPh AP yang ter-resolve) = `subtotal_pph_coa_sen`
    - `Cr bank_accounts.coa_kode` = `total_setor_sen`

#### C. PB1 (Pajak Daerah Penjualan / POS)
- **Basis Data & Arah:**
  - **Hanya dari sisi penjualan (`modul_sumber IN ('sales', 'sales_void')`, `tax_jenis_kode = 'PB1'`).** Sisi AP PB1 tidak pernah masuk `tax_ledger_entries` (diserap ke biaya/persediaan).
  - Akun Liabilitas `coa_kode` di-resolve dari `sales_invoice_line_taxes -> tax_rates / tax_jenis` dan dibuktikan di `journal_lines`.
- **Jurnal Setoran PB1:**
  - `Dr coa_kode` (akun Utang Pajak Daerah PB1) = `total_pb1_sen`
  - `Cr bank_accounts.coa_kode` = `total_pb1_sen`

#### D. PPh Final UMKM (`UMKM_FINAL` — 0,5% Omzet PP 55/2022)
- **Basis Perhitungan Saat Ini:**
  - Dihitung oleh `compute_canonical_turnover_and_tax_base()` di `gl_engine/reports.py:1600-1762` (memakai sumber omzet kanonik `metode_default_legal` [`NETTO_AKRUAL_GL`] sekaligus menyajikan `metode_rekonsiliasi_bruto`, serta memperhitungkan fasilitas bebas pajak Rp 500jt untuk `entity_legal_type = 'PRIBADI'`).
  - **Decision-Blind:** Perhitungan di `compute_canonical_turnover_and_tax_base()` murni informatif dan tidak pernah menulis jurnal otomatis ke GL.
- **Alur Akuntansi Setoran & Potongan Pihak Lain:**
  - **Pola Utama (Setor Langsung Bulanan — tanpa akrual sebelumnya):**
    - `Dr akun_beban_pph_final_umkm` (`6660020`, Beban PL/Debet) = `nominal_setor_sen`
    - `Cr bank_accounts.coa_kode` = `nominal_setor_sen`
    - *(Catatan konsistensi `F-73`: jika memakai pola direct expense ke `akun_beban_pph_final_umkm`, maka `rep_pajak` di `reports_api.py:297-300` perlu membaca juga dari `akun_beban_pph_final_umkm` atau hanya saat ada akrual di `akun_pph_final_umkm`; sebaliknya bila memakai `akun_pph_final_umkm` sebagai akun perantara/setoran, wajib ada saldo akrual kredit terlebih dahulu agar akun Liabilitas `2230016` tidak bersaldo debit minus! Oleh karena itu, secara PSAK tanpa akrual bulanan, **jurnal direct expense `Dr akun_beban_pph_final_umkm` adalah yang paling sah dan bersih**, dan bila perusahaan sudah mencatat akrual kredit di `akun_pph_final_umkm` untuk masa tersebut, user dapat memilih opsi pelunasan akrual atau di-resolve eksplisit jika saldo kredit `akun_pph_final_umkm > 0` — tanpa fallback diam-diam).*
  - **Pengurang PPh Final yang Sudah Dipotong Pelanggan (Pemungut Pajak):**
    - Jika pada masa `YYYY-MM` terdapat transaksi AR yang sudah dipotong PPh Final UMKM oleh pemotong (`akun_beban_pph_final_umkm` sudah didebitkan oleh faktur/pelunasan AR dengan `tax_rate` ber-treatment `PPH_FINAL_UMKM`), porsi tersebut telah disetor oleh pemotong. Preview wajib menampilkan: `PPh Final Terutang Omzet`, `Sudah Dipotong Pelanggan (Bukti Potong)`, dan `Sisa Setor Sendiri = max(0, terutang - dipotong_pelanggan)`.
  - **Anti-Double-Settlement per Masa Pajak:**
    - Kunci `lock_transaction_key(f"tax-settlement-comm:{branch_id}:UMKM_FINAL:{periode}")` dan blokir pembuatan draft/posting baru (`HTTP 409`) jika sudah ada dokumen setoran `UMKM_FINAL` berstatus `Draft` atau `Posted` pada `(branch_id, periode)` yang sama.

---

### 2. Audit Kelayakan Skema `DBV-87` (Zero DDL Change)

Evaluasi objektif berdasarkan DDL fisik `migrations/runner.py:1364-1379, 2666-2710`:

1. **Yang 100% Bisa & Bersih di `DBV-87`:**
   - `tax_settlement_header` dapat menampung dokumen setoran pajak komersial secara bersih karena tidak ada `CHECK` constraint pada `anchor_1`, `anchor_2`, `status`, maupun `link_02`:
     - `anchor_1 = 'COMMERCIAL'` (membedakan secara mutlak dari Payroll yang ber-`anchor_1 IS NULL` atau `'PAYROLL'`).
     - `anchor_2 = <TAX_CATEGORY>` (`'PPN'`, `'PPH_AP'`, `'PB1'`, `'UMKM_FINAL'`).
     - `link_01 = ntpn_billing`.
     - `link_02 = JSON` ringkasan header (misal `{"category": "PPN", "ppn_keluaran_sen": ..., "ppn_masukan_sen": ..., "total_setor_sen": ..., "coa_summary": [...]}`).
     - `bank_account_kode`, `sumber_dana_kode`, `journal_ref_posting_kode`, `branch_id`, `periode`, `tanggal`, `status` (`Draft` / `Posted` / `Void`).
   - `period_routes.py:665` (`draft_tax_settlements`) otomatis memblokir Tutup Buku bila ada dokumen komersial berstatus `Draft`, tanpa mengedit `period_routes.py`.
   - `numbering_rules` entri `tax_settlement` (`TSRMB-...`) sudah terpasang pada `table_name='tax_settlement_header', column_name='kode'`.

2. **Constraint DDL pada `tax_settlement_lines` (`F-70`) & Batas Bersihnya:**
   - `tax_settlement_lines` memiliki kolom wajib `NOT NULL`: `header_kode`, `id`, `source_type`, `source_kode`, `person_kode`, `kat_emp`, serta 6 kolom moneter Payroll `CHECK (... >= 0)`.
   - **Cara Bersih Tanpa Hack/Polusi di `DBV-87`:**
     - DILARANG mengisi `pot_pph21_sen` dengan nominal PPN/PPh23/PPh4(2)/PB1/UMKM.
     - Jika menggunakan `tax_settlement_lines` di `DBV-87`, seluruh 6 kolom Payroll (`nominal_bruto_sen`, `pot_bpjs_kes_sen`, `pot_bpjs_tk_sen`, `pot_pph21_sen`, `beban_bpjs_kes_er_sen`, `beban_bpjs_tk_er_sen`) **diisi `0`**, sehingga `CHECK (>= 0)` terpenuhi dan agregasi Payroll tidak pernah tercemar.
     - Kolom identitas baris dipakai secara terstruktur sebagai pengunci anti-double-settlement:
       - `source_type`: `'TAX_LEDGER'` (untuk PPN / PPh AP / PB1 yang berdasar dokumen `tax_ledger_entries`) atau `'UMKM_FINAL'` (untuk PPh Final UMKM per masa).
       - `source_kode`: `no_dokumen` asli (atau `str(tle_id)` / `f"{periode}:UMKM_FINAL"`).
       - `person_kode`: `partner_kode` (atau `'NEGARA'` bila kosong/UMKM).
       - `kat_emp`: kategori pajak (`'PPN_OUT'`, `'PPN_IN'`, `'PPH_AP'`, `'PB1'`, `'UMKM_FINAL'`).
       - `anchor_1`: `tax_rate_kode` / `tax_jenis_kode`.
       - `anchor_2`: `coa_kode` (akun liabilitas/beban yang didebit/dikredit).
       - `link_01`: `journal_kode` sumber (atau `no_dokumen` asal).
       - `link_02`: JSON rincian moneter (`{"tle_ids": [...], "dpp_sen": ..., "tax_nominal_sen": ..., "modul_sumber": ...}`).
   - **Apa yang TIDAK BISA dikerjakan bersih di `DBV-87` (harus dibatasi/ditunda ke `DBV-88`):**
     1. **Kompensasi Carry-Forward PPN Lebih Bayar lintas masa pajak** secara otomatis antar-periode (karena tidak ada kolom/tabel saldo kompensasi PPN LB per masa di `DBV-87`; penyetoran PPN di `DBV-87` dibatasi hanya untuk masa **Kurang Bayar** dalam 1 masa pajak).
     2. **Skema relasional murni bertipe `INTEGER`** untuk nominal pajak komersial di tabel baris (di `DBV-87` nominal baris berada di `link_02` JSON dan `journal_lines`, sementara kolom `INTEGER` di `tax_settlement_lines` khusus Payroll).

---

### 3. Anti-Double-Settlement & Guard Void Hulu

1. **Pencegahan Double-Settlement:**
   - **PPh AP & PB1:** Agregasi `tax_ledger_entries` dikelompokkan per dokumen sumber aktif (menyatukan baris asli + baris pembalik `REV-...` sehingga faktur yang sudah di-void menghasilkan neto `0` dan otomatis tereliminasi). Hanya dokumen dengan `net_tax_sen > 0` yang **belum** ada di `tax_settlement_lines` ber-header `anchor_1 = 'COMMERCIAL'` dan `UPPER(tsh.status) IN ('DRAFT', 'POSTED')` yang muncul di preview.
   - **PPN & UMKM Final:** Sifatnya periodik per masa pajak (`YYYY-MM`). Diwajibkan `NOT EXISTS` dokumen `tax_settlement_header` ber-`anchor_1 = 'COMMERCIAL'`, `anchor_2 = 'PPN'` (atau `'UMKM_FINAL'`), `periode = :periode`, `branch_id = :branch_id`, `UPPER(status) IN ('DRAFT', 'POSTED')`.
   - **Concurrency Lock:** `c.lock_transaction_key(f"tax-settlement-comm:{branch_id}:{category}:{periode}")` saat create dan `c.lock_transaction_key(f"tax-settlement-doc:{kode}")` saat post/void.

2. **Penanganan Baris Reversal `REV-...` (`T-07`):**
   - Query preview wajib menghitung `SUM(tax_nominal_sen)` dengan mengelompokkan dokumen asal (`CASE WHEN COALESCE(tle.no_dokumen, '') LIKE 'REV-%' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END` atau via `link_02->>'original_tax_entry_id'`) sehingga:
     - Faktur `INV-001` (`+200.000`) + `REV-INV-001` (`-200.000`) = `0` -> **tidak muncul** sebagai tagihan setor.
     - DP `DP-001` (`PPN +110.000`) + `customer_dp_apply` ke `SI-001` (`PPN -110.000`) + `SI-001` (`PPN +110.000`) = neto `+110.000` -> **tidak double-count** PPN Keluaran!

3. **Guard Void Hulu (`HTTP 409`):**
   - Pada `void_purchase_invoice` (`purchase_api.py`), `void_invoice` (`sales_api.py`), `void_direct_cash_sale` (`direct_sales_api.py`), `_void_dp_core` (`customer_dp_api.py`), dan `void_contractor_billing` (`contractor_billing_api.py`):
     - Tambahkan helper terpusat (misal `assert_tax_not_settled(c, branch_id, no_dokumen=..., tanggal=..., tax_types=...)` di `core/tax_helper.py` atau service baru):
       1. Cek apakah `no_dokumen` (atau `tle.id` miliknya) terikat pada `tax_settlement_lines` aktif (`anchor_1='COMMERCIAL'`, `status IN ('DRAFT','POSTED')`).
       2. Cek untuk dokumen ber-PPN (`PPN` > 0) atau ber-omzet pada rezim `UMKM_FINAL` yang telah memiliki berkas setoran `PPN` / `UMKM_FINAL` aktif pada masa `tanggal[:7]`: tolak `HTTP 409` agar setoran terkait di-void terlebih dahulu (mencegah pembatalan hulu merusak SPT Masa yang sudah disetor!).

---

### 4. Konfigurasi COA & *Zero Silent Fallback*

| Kategori Pajak | Sumber Resolusi COA Debit (Utang / Beban Pajak) | Sumber Resolusi COA Kredit | Guard / Error Jika Kosong |
|---|---|---|---|
| **PPN Kurang Bayar** | `require_setting(c, 'akun_ppn_keluaran', ...)` | `require_setting(c, 'akun_ppn_masukan', ...)` (offset PM jika `> 0`) + `bank_accounts.coa_kode` | `HTTP 400` via `require_setting` + `assert_tax_liability_coa` / `assert_asset_coa` / `validate_bank_account` |
| **PPh Potong/Pungut (AP)** | JOIN `purchase_invoice_line_taxes` -> `tax_rates` -> `tax_jenis`: `COALESCE(NULLIF(tr.coa_kode, ''), tj.default_coa_kode)` *(serta simpan `tax_rate_kode` & `coa_kode` ke `link_02` pada `purchase_api.py` untuk transaksi baru)*, diverifikasi ke `journal_lines` kredit faktur | `bank_accounts.coa_kode` | `HTTP 400` eksplisit jika `coa_kode` kosong atau gagal `assert_purchase_tax_liability_coa` (**0 fallback** ke `akun_pph23`) |
| **PB1 (AR/POS)** | JOIN `sales_invoice_line_taxes` -> `tax_rates` -> `tax_jenis`: `COALESCE(NULLIF(tr.coa_kode, ''), tj.default_coa_kode)` *(serta simpan ke `link_02` pada `sales_api.py`/`direct_sales_api.py` untuk transaksi baru)*, diverifikasi ke `journal_lines` kredit faktur | `bank_accounts.coa_kode` | `HTTP 400` eksplisit jika `coa_kode` kosong (`PB1-10` di DB Prod wajib diisi dulu di `TAX-01`) + `assert_tax_liability_coa` |
| **PPh Final UMKM** | `require_setting(c, 'akun_beban_pph_final_umkm', ...)` (untuk setor langsung beban masa berjalan) | `bank_accounts.coa_kode` | `HTTP 400` eksplisit + `assert_expense_coa(..., allow_hpp=False)` (**0 fallback** ke `akun_pph_final_umkm` atau sebaliknya) |

---

### 5. Kontrak RBAC (`user_permissions`) & Pemisahan UI

1. **RBAC Backend (`routes/__init__.py` & `core/auth.py` — 100% berbasis `user_permissions`):**
   - Setoran Pajak Komersial **TIDAK** boleh dibuka untuk izin `"payroll"` (karena menyentuh omzet perusahaan, PPN, dan PPh Badan/UMKM) maupun untuk `Mandor Lapangan`.
   - Kontrak untuk endpoint `/api/tax/commercial-settlements*`:
     - **`GET` (preview, list, detail):** `require_any_module_view("admin", "reports", block_field_mandor=True)`
     - **`POST` (create, post, void):** `require_any_module_write("admin", "reports", block_field_mandor=True)` *(atau bila diinginkan lebih restriktif hanya `admin` + `settings`, sesuaikan dengan matriks `user_permissions`; catatan pada DB Production: baik `TPL:Kasir`, `TPL:Viewer`, maupun `TPL:Manajer` semuanya memiliki `reports.can_create = 0` dan `admin.can_create = 0`, sehingga tidak ada kebocoran ke Kasir/Viewer/Mandor dan Owner/Admin/Staf Pajak berizin `create` pada `reports`/`admin` dapat mengakses bersih)*.
   - **Kontrak Payroll Tetap Utuh:** Endpoint `/api/tax/settlements*` tetap menggunakan guard `T-09` (`admin`, `reports`, `payroll` untuk view; `admin`, `payroll` untuk write).

2. **Pemisahan UI (`frontend-v2/src/pages/RekapPajakPage.jsx`):**
   - Pisahkan tegas menjadi **3 tab** independen:
     1. `Setoran PPh 21 & BPJS (Payroll)` — tampil bila user punya view `admin`/`payroll`/`reports`; tombol tulis cek `canWritePayrollSettlement` (`admin`/`payroll`).
     2. `Setoran Pajak Komersial (PPN / PPh / PB1 / UMKM)` — tampil bila user punya view `admin`/`reports`; tombol tulis cek `canWriteCommercialSettlement` (`admin`/`reports`).
     3. `Laporan PPN & PPh` — tab rekapitulasi informatif eksisting.
   - Tab Setoran Pajak Komersial menyediakan pemilih kategori pajak (`PPN`, `PPh Potong/Pungut (AP)`, `PB1 (Pajak Daerah)`, `PPh Final UMKM`), preview kalkulasi otomatis dari server (termasuk peringatan Non-PKP untuk PPN atau non-UMKM untuk UMKM Final), pilihan Rekening Bank Penyetor, NTPN/Billing, tanggal bayar dengan guard `isPeriodLocked`, rincian baris, dan modal Void non-destructive.

---

### 6. Opsi Keputusan Terstruktur (Untuk Penetapan `K-17` Sebelum Tahap C)

| Aspek | **Opsi A (Rekomendasi Utama — `DBV-87` Clean Reuse `tax_settlement_header` + Lock Lines Terisolasi)** | **Opsi B (Upgrade DDL `DBV-88` — Tabel Setoran Pajak Komersial Terpisah)** | **Opsi C (`DBV-87` Minimalis — Hanya Setoran Periodik PPN & UMKM tanpa `tax_settlement_lines`)** |
|---|---|---|---|
| **Kepatuhan Zero DDL Change (`DBV-87`)** | **YA (100% Zero DDL Change)** | **TIDAK** (wajib tambah tabel/kolom baru & upgrade DB Prod) | **YA** |
| **Pemisahan Payroll vs Komersial** | Terpisah total via `tsh.anchor_1 = 'COMMERCIAL'`, service terpisah (`commercial_tax_settlement_service.py`), endpoint terpisah (`/api/tax/commercial-settlements*`), kolom Payroll di `tsl` diisi `0` | Terpisah secara tabel fisik (`commercial_tax_settlement_*`) | Terpisah di header, namun tidak ada penguncian per faktur di `tsl` |
| **Cakupan Jenis Pajak** | Lengkap 4 jenis: **PPN (Kurang Bayar)**, **PPh Potong AP (23/4(2)/21 Vendor)**, **PB1 (AR/POS)**, **PPh Final UMKM** | Lengkap 4 jenis + **Carry-Forward PPN Lebih Bayar lintas masa** | Hanya PPN & UMKM (PPh AP & PB1 tidak ter-lock per dokumen) |
| **Guard Tutup Buku (`period_routes.py`)** | Otomatis terproteksi (`draft_tax_settlements` di `L665`) tanpa ubah `period_routes.py` | Wajib modifikasi `[FULL FROZEN FILE]` `period_routes.py` | Otomatis terproteksi di `tax_settlement_header` |
| **Risiko / Trade-Off** | Nominal pajak per baris disimpan di `link_02` JSON & `journal_lines` (bukan kolom `INTEGER` komersial); kompensasi PPN Lebih Bayar lintas masa ditunda | Memerlukan unlock `migrations/runner.py` + migrasi DB Production + update `verifier.py` | PPh 23/4(2) AP & PB1 tetap tidak bisa disetor lewat sistem |

#### Daftar Berkas Target Jika **Opsi A** Disetujui Menjadi `K-17`:
1. **File Baru (Non-Frozen):**
   - `core/commercial_tax_settlement_service.py` (engine preview, create, post, void, & helper `assert_commercial_tax_not_settled`)
   - `tests/test_t14_commercial_tax_settlement.py`
2. **File Non-Frozen Eksisting:**
   - `core/tax_settlement_service.py` (isolasi Payroll: filter `COALESCE(tsh.anchor_1, 'PAYROLL') = 'PAYROLL'` di `list_settlements`, `get_settlement`, `post_settlement_payment`, `void_settlement`)
   - `routes/__init__.py` (guard RBAC terpisah untuk `/api/tax/commercial-settlements*`: view `("admin", "reports")`, write `("admin", "reports")`, `block_field_mandor=True`)
   - `routes/direct_sales_api.py` (simpan `tax_rate_kode` & `coa_kode` di `link_02` pada `record_tax_ledger_entry`, + guard `assert_commercial_tax_not_settled` saat void)
   - `routes/customer_dp_api.py` (+ guard `assert_commercial_tax_not_settled` saat void DP ber-PPN)
   - `routes/contractor_billing_api.py` (+ guard `assert_commercial_tax_not_settled` saat void kwitansi/retensi ber-PPN atau rezim UMKM)
   - `frontend-v2/src/api/tax.js` (fungsi client `/tax/commercial-settlements*`)
   - `frontend-v2/src/pages/RekapPajakPage.jsx` (tambah Tab `Setoran Pajak Komersial`, pisah `canWriteCommercialSettlement` vs `canWritePayrollSettlement`)
3. **File `[FULL FROZEN FILE]` yang Memerlukan Otorisasi `OVERRIDE FROZEN FILE` di Tahap C:**
   - `routes/tax_api.py` (registrasi endpoint Pydantic `/api/tax/commercial-settlements*`)
   - `routes/purchase_api.py` (simpan `tax_rate_kode` & `coa_kode` di `link_02` saat `record_tax_ledger_entry`, + guard `assert_commercial_tax_not_settled` di `void_purchase_invoice`)
   - `routes/sales_api.py` (simpan `tax_rate_kode` & `coa_kode` di `link_02` saat `record_tax_ledger_entry`, + guard `assert_commercial_tax_not_settled` di `void_invoice`)
   - `routes/reports_api.py` *(opsional bila disetujui untuk menyelaraskan `pph_final_umkm_dibayar` `L297-300` agar membaca `akun_beban_pph_final_umkm` atau keduanya)*
   - *(Zero-Touch)*: `migrations/runner.py`, `period_routes.py`, `DasarPajakPage.jsx`, `gl_engine/reports.py`, `core/numbering.py`, `core/tax_helper.py` **tidak perlu disentuh**.
