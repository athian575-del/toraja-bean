# LAPORAN EKSEKUSI TAHAP C (GELOMBANG 1) — HARDENING VOID, PAJAK RETENSI, & KEPATUHAN NPWP MODUL KWITANSI KONTRAKTOR

- **Tanggal Eksekusi:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`)
- **Tahap:** Eksekusi Terotorisasi Tahap C — Gelombang 1 dari 3
- **Referensi Seri Sebelumnya:** `AUDIT/261123_01_...` s/d `AUDIT/261123_06_OBSERVASI_TAHAP0_POSTCHECK_INTEGRITAS.md`

---

## 1. RINGKASAN EKSEKUSI & KEPATUHAN SKOP FILE

### A. Cakupan File Terotorisasi
1. **Diedit:**
   - [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py) — Penambahan parameter opsional `reversal_date: Optional[str] = None` pada `void_journal(...)` (100% backward-compatible untuk caller eksisting).
   - [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) — Eksekusi tepat 4 item Gelombang 1 (`void_contractor_billing` hardening + pemanggilan `void_journal` & `reverse_tax_ledger_entries`, perbaikan `journal_kode` tax ledger pada `post_retention_claim`, dan penutupan bypass NPWP/NIK saat PPN nonaktif di `_calculate_kwitansi_monetary`, `post_contractor_billing`, serta `post_retention_claim`).
2. **Dibuat:**
   - [tests/test_contractor_billing_wave1.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_contractor_billing_wave1.py) — 8 skenario uji integrasi terisolasi (DB sementara via `tmp_path`, tidak menyentuh DB produksi).
3. **File Terlarang (Terkonfirmasi Zero-Touch):**
   - `routes/project_api.py` (FROZEN) — Tidak disentuh.
   - `routes/settings_api.py` (FROZEN) — Tidak disentuh.
   - Frontend (`frontend-v2/`), skema/DDL DB (`migrations/runner.py`), serta file modul dan tes eksisting lainnya — Tidak disentuh.

---

## 2. VERIFIKASI KESELAMATAN DB PRODUKSI (`dbx\coffee - REMBRANDT.db`)

### A. Output Mentah SHA256 SEBELUM Eksekusi
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### B. Output Mentah SHA256 SESUDAH Eksekusi
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Status Integritas:** **IDENTIK 100%** dengan baseline wajib (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

---

## 3. VERIFIKASI `git diff --stat`

> **Catatan Konteks Working Tree:** Repositori sudah memiliki sejumlah perubahan pra-eksekusi yang belum di-commit (`502 files changed, 99999 insertions(+), 140923 deletions(-)` terhadap `HEAD`). Pada sesi Gelombang 1 ini, hanya 2 file eksisting terotorisasi dan 1 file uji baru yang diubah/ditambahkan.

Output mentah `git diff --stat -- core/journal_service.py routes/contractor_billing_api.py tests/test_contractor_billing_wave1.py`:
```text
warning: in the working copy of 'routes/contractor_billing_api.py', LF will be replaced by CRLF the next time Git touches it
 core/journal_service.py          |  192 +++-
 routes/contractor_billing_api.py | 1880 ++++++++++++++++++++++++--------------
 2 files changed, 1338 insertions(+), 734 deletions(-)
```
File baru (untracked di working tree): `tests/test_contractor_billing_wave1.py`.

---

## 4. RINCIAN PERUBAHAN PER ITEM (SURGICAL)

### [ITEM 1] `core/journal_service.py` — Dukungan Opsional `reversal_date` pada `void_journal`
- **Lokasi:** [core/journal_service.py:77-279](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L77-L279)
- **Detail Perubahan:**
  1. Menambahkan parameter opsional `reversal_date: Optional[str] = None` di akhir signature `void_journal(...)` agar 100% backward-compatible untuk seluruh caller eksisting.
  2. Jika `reversal_date` terisi (non-empty string setelah `.strip()`):
     - Divalidasi ketat ke format `YYYY-MM-DD` melalui `datetime.strptime(rev_date_clean, "%Y-%m-%d").strftime("%Y-%m-%d")`; format tidak valid ditolak fail-closed dengan **HTTP 400**.
     - Validasi urutan kronologis: jika `eff_date < str(orig_header['tanggal'])[:10]`, ditolak fail-closed dengan **HTTP 400** (`Tanggal pembatalan ({eff_date}) tidak boleh mendahului tanggal jurnal asli ({orig_tanggal}).`).
  3. Jika `reversal_date` `None` atau kosong, `eff_date = get_current_date_str()` tetap digunakan persis seperti perilaku sebelumnya.
  4. `eff_date` digunakan konsisten untuk:
     - Pemeriksaan lintas tahun fiskal PSAK 25 (`orig_year != eff_date[:4]` -> **HTTP 403** bila `cross_year_approved=False`),
     - Penegakan `_check_period_lock(c, str(orig_header['tanggal'])[:10])` dan `_check_period_lock(c, eff_date)`,
     - Pembentukan `JournalPayload(tanggal=eff_date, ...)`.

### [ITEM 2] `routes/contractor_billing_api.py` — Hardening `void_contractor_billing`
- **Lokasi:** [routes/contractor_billing_api.py:38-39](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L38-L39) dan [routes/contractor_billing_api.py:1998-2285](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1998-L2285)
- **Detail Perubahan:**
  1. **Import Gateway Resmi (`L38-39`):** Menambahkan `void_journal` dari `core.journal_service` dan `reverse_tax_ledger_entries` dari `core.tax_helper`.
  2. **2A. Guard Integritas Awal (`L2044-2110`):**
     - Fail-closed **HTTP 400** bila `inv.get("journal_kode")` kosong pada dokumen `POSTED` (mencegah void tanpa jurnal sumber).
     - Mempertahankan guard pelunasan bank / `KWITANSI_DP_APPLY` aktif (**HTTP 400**), mutasi `bank_statements` (**HTTP 400**), dan `assert_commercial_tax_not_settled` (**HTTP 409**).
     - Memvalidasi format `body.tanggal_void` bila diisi (`YYYY-MM-DD`, gagal -> **HTTP 400**), menyiapkan `reversal_date_arg = tgl_void` jika diisi atau `None` jika kosong.
  3. **2B. Cabang RETENSI (`inv["tipe"] == "RETENSI"`, `L2113-2175`):**
     - Menghapus penyusunan `reversal_lines` manual, `write_journal` manual, dan `UPDATE journal_header SET is_void = 1` manual.
     - Memanggil `void_journal(c, no_dokumen=orig_journal_kode, reason=..., void_by=actor, cross_year_approved=False, reversal_date=reversal_date_arg)` sehingga seluruh guard PSAK 25, period lock, zero-sum, guard-before-write `journal_header`, dan prefix `REV-` terpusat di gateway resmi.
     - Mengganti loop manual `tax_ledger_entries` dengan `reverse_tax_ledger_entries(c, modul_sumber_in=("contractor_billing_retention",), branch_id=branch_id, no_dokumen=kode, reversal_ref=rev_jnl_kode, created_by=actor)`.
     - Mempertahankan pembaruan `kwitansi` menjadi `VOID`, pemulihan `is_retensi_claimed = 0` pada `source_kw_kode`, dan pencatatan `write_audit(...)`.
  4. **2C. Cabang TERMIN / LANGSUNG (`L2177-2285`):**
     - **[HIGH-1 Guard VOID]:** Menghapus pembungkus `if int(inv.get("is_retensi_claimed") or 0) == 1:` — query dokumen `RETENSI` aktif (`source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'`) selalu dijalankan tanpa bergantung pada flag; bila ditemukan -> **HTTP 400**.
     - **[CRITICAL-1b Guard DP RESOLVED/VOID sebelum `void_journal`]:** Menjalankan query `SELECT DISTINCT ph.kode, ph.status, ph.anchor_2 FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode ...` sebelum menulis jurnal pembalik. Jika ada satu saja DP terkait dengan `status == 'VOID'` atau `anchor_2 == 'RESOLVED'`, langsung ditolak **HTTP 409** dengan menyebutkan kode DP terkait agar tidak memicu saldo hantu.
     - Menghapus dead query `existing_dp_tax_entries`, dead loop `customer_dp_apply_void`, penyusunan `reversal_lines` manual, `write_journal` manual, serta `UPDATE journal_header` manual.
     - Memanggil `void_journal(...)` lalu memperbarui `kwitansi` menjadi `VOID`, memulihkan `anchor_2 = 'OPEN'` pada `affected_headers`, memanggil `reverse_tax_ledger_entries(c, modul_sumber_in=("contractor_billing",), ...)`, dan mempertahankan struktur respons JSON serta `write_audit(...)`.

### [ITEM 3] `routes/contractor_billing_api.py` — Perbaikan `journal_kode` Tax Ledger Retensi (`post_retention_claim`)
- **Lokasi:** [routes/contractor_billing_api.py:2841-2856](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2841-L2856)
- **Detail Perubahan:**
  - Pada pemanggilan `record_tax_ledger_entry` di `post_retention_claim`, mengganti `"link_01": retention_kode` menjadi `"journal_kode": jnl_kode` (sehingga `core/tax_helper.py` mengisi `tax_ledger_entries.link_01 = jnl_kode`) dan menambahkan `"created_by": actor`, selaras dengan `post_contractor_billing`.
  - Perilaku `is_retensi_claimed` tidak diubah pada Gelombang 1 (retensi parsial dijadwalkan di Gelombang 3).

### [ITEM 4] `routes/contractor_billing_api.py` — Tutup Bypass NPWP/NIK saat PPN Off
- **Pra-syarat Kontrak:** Telah membaca `assert_partner_tax_compliance` di [core/settings.py:575-602](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L575-L602). Parameter `force_required=True` memaksa validasi NPWP/NIK minimal 15 digit valid; bila `force_required=False`, validasi tunduk pada `require_setting(c, "npwp_customer_required", "NPWP Customer Wajib")` (`'1'`/`'true'` -> wajib, `'0'` -> opsional).
- **Detail Perubahan pada 3 Titik:**
  1. `_calculate_kwitansi_monetary` ([L347-353](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L347-L353)): Memindahkan pengambilan `npwp_val` (menghormati `fetch_cust_npwp`) dan pemanggilan `assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=bool(ppn_enabled))` ke luar cabang `if ppn_enabled:` sehingga berlaku saat `POST` draf maupun `PUT` draf walau PPN nonaktif.
  2. `post_contractor_billing` ([L1801-1810](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1801-L1810)): Memindahkan query `cust_npwp` dan pemanggilan `assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(ppn_sen > 0))` ke luar cabang `if ppn_sen > 0:`, sambil menjaga `cust_npwp` tetap tersedia untuk `record_tax_ledger_entry`.
  3. `post_retention_claim` ([L2752-2755](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2752-L2755)): Memanggil `assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(ppn_sen > 0))` di luar cabang `if ppn_sen > 0:`, sambil menjaga `cust_npwp` tetap tersedia untuk `record_tax_ledger_entry`.

---

## 5. KODE VERBATIM BERNOMOR BARIS UTUH (0 PEMOTONGAN)

### A. [core/settings.py:575-602](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L575-L602) — `assert_partner_tax_compliance`
```python
575: def assert_partner_tax_compliance(c, partner_type: str, partner_kode: str, existing_npwp: str = None, force_required: bool = False) -> None:
576:     """
577:     Validasi kepatuhan NPWP mitra (vendor/customer) fail-closed.
578:     partner_type: 'vendor' atau 'customer'.
579:     force_required: Jika True, paksa validasi NPWP terlepas dari setting npwp_{partner_type}_required.
580:     """
581:     p_type = str(partner_type).strip().lower()
582:     setting_key = f"npwp_{p_type}_required"
583:     label = f"NPWP {p_type.capitalize()} Wajib"
584:     npwp_required = require_setting(c, setting_key, label)
585:     is_required = force_required or str(npwp_required).strip().lower() in ('1', 'true')
586:     if is_required:
587:         npwp_val = existing_npwp
588:         if npwp_val is None:
589:             table = "vendors" if p_type == "vendor" else "customers"
590:             row = c.execute(f"SELECT npwp FROM {table} WHERE kode = ?", (partner_kode,)).fetchone()
591:             npwp_val = row["npwp"] if row else None
592:         # Pengetatan NPWP dummy:
593:         # Karakter strip '-', string kosong, placeholder tanpa digit, atau digit kurang dari 15
594:         # (standar format NPWP 15 digit atau NIK 16 digit DJP) serta all-zeros ditolak fail-closed.
595:         digits_only = re.sub(r'\D', '', str(npwp_val or ''))
596:         is_dummy = not digits_only or len(digits_only) < 15 or set(digits_only) == {'0'}
597:         if is_dummy:
598:             entity_label = "Vendor" if p_type == "vendor" else "Customer"
599:             raise HTTPException(
600:                 400,
601:                 f"{entity_label} '{partner_kode}' wajib memiliki NPWP/NIK valid berdasarkan pengaturan sistem."
602:             )
```

### B. [core/journal_service.py:77-279](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L77-L279) — `void_journal`
```python
77: def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
78:     """
79:     Void a journal by writing an append-only reversing entry (REV-<kode>).
80: 
81:     Phase 3 hardening:
82:     - Missing document raises HTTP 404 (was: silent return "") — KECUALI
83:       require_journal=False untuk caller yang mengelola dokumen yang sah
84:       memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
85:       stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
86:     - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
87:       nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
88:     - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
89:     - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
90:     - Intra-year voids unchanged.
91:     """
92:     # 1. Anti-Reversing-Reversal Guard
93:     if no_dokumen.startswith('REV-'):
94:         raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")
95: 
96:     # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
97:     rev_dokumen = f"REV-{no_dokumen}"
98: 
99:     # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
100:     c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
101:     orig_header = c.fetchone()
102:     if not orig_header:
103:         if require_journal:
104:             raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
105:         # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
106:         # dibalik di GL; caller melanjutkan void subledger.
107:         return ""
108: 
109:     if orig_header['is_void']:
110:         raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
111: 
112:     # 3b. Bank Reconciliation Guard
113:     c.execute(
114:         "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
115:         (no_dokumen,)
116:     )
117:     locked_bs = c.fetchone()
118:     if locked_bs:
119:         raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
120: 
121:     # 4. Double Reversal Guard
122:     c.execute("SELECT kode FROM journal_header WHERE kode = ?", (rev_dokumen,))
123:     check_rev = c.fetchone()
124:     if check_rev:
125:         raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah pernah dibatalkan oleh '{rev_dokumen}'.")
126: 
127:     # 5. Fetch original lines — jurnal nol baris = no-op (F1)
128:     c.execute("SELECT * FROM journal_lines WHERE header_kode = ?", (orig_header['kode'],))
129:     orig_lines = c.fetchall()
130:     if not orig_lines:
131:         # F1: jurnal nol baris bersifat nihil secara double-entry — tidak ada
132:         # yang dibalik. Selalu no-op (bukan error), tanpa tergantung flag.
133:         return ""
134: 
135:     # 6. Phase 3.3 — Cross-fiscal-year guard (PSAK 25 prior-period adjustment)
136:     rev_date_clean = (reversal_date or "").strip() if reversal_date is not None else ""
137:     if rev_date_clean:
138:         try:
139:             eff_date = datetime.strptime(rev_date_clean, "%Y-%m-%d").strftime("%Y-%m-%d")
140:         except ValueError:
141:             raise HTTPException(
142:                 400,
143:                 f"Format tanggal pembatalan tidak valid: '{reversal_date}'. Gunakan format YYYY-MM-DD."
144:             )
145:         orig_tanggal = str(orig_header['tanggal'])[:10]
146:         if eff_date < orig_tanggal:
147:             raise HTTPException(
148:                 400,
149:                 f"Tanggal pembatalan ({eff_date}) tidak boleh mendahului tanggal jurnal asli ({orig_tanggal})."
150:             )
151:     else:
152:         eff_date = get_current_date_str()
153: 
154:     orig_year = str(orig_header['tanggal'])[:4]
155:     current_year = eff_date[:4]
156:     cross_year = (orig_year != current_year)
157: 
158:     if cross_year and not cross_year_approved:
159:         raise HTTPException(
160:             403,
161:             f"Void lintas tahun fiskal memerlukan otorisasi manajerial "
162:             f"(PSAK 25 - Koreksi Periode Sebelumnya). "
163:             f"Dokumen '{no_dokumen}' berasal dari tahun {orig_year}, "
164:             f"tahun berjalan {current_year}."
165:         )
166: 
167:     # 7. Enforce Period Lock on Both Original Document and Effective Reversal Date
168:     _check_period_lock(c, str(orig_header['tanggal'])[:10])
169:     _check_period_lock(c, eff_date)
170: 
171:     # 8. Build Reversal Lines
172:     # For cross-year void: PL lines are rerouted through Retained Earnings (PSAK 25).
173:     # BS lines are reversed as-is in both cases. Intra-year: all lines reversed as-is.
174:     if cross_year and cross_year_approved:
175:         from core.settings import get_entity_legal_type, require_setting, assert_leaf_coa
176:         entity_legal_type = get_entity_legal_type(c)
177:         if entity_legal_type == 'PRIBADI':
178:             re_kode = require_setting(c, 'akun_modal_pemilik', 'Modal Pemilik')
179:             assert_leaf_coa(c, re_kode, 'Modal Pemilik')
180:         else:
181:             re_kode = require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')
182:             assert_leaf_coa(c, re_kode, 'Laba Ditahan')
183: 
184:         # Get report_type for all unique COA codes in the original lines
185:         unique_coa = list({l['coa_kode'] for l in orig_lines})
186:         placeholders = ','.join(['?'] * len(unique_coa))
187:         coa_rows = c.execute(
188:             f"SELECT c.kode, cat.report_type "
189:             f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
190:             f"WHERE c.kode IN ({placeholders})",
191:             tuple(unique_coa)
192:         ).fetchall()
193:         report_type_map = {r['kode']: r['report_type'] for r in coa_rows}
194: 
195:         rev_lines = []
196:         for l in orig_lines:
197:             rt = report_type_map.get(l['coa_kode'])
198:             if rt is None:
199:                 # D3: fail-closed — unknown/inactive COA must not silently route as BS.
200:                 raise HTTPException(
201:                     400,
202:                     f"Void lintas tahun: COA '{l['coa_kode']}' tidak ditemukan atau tidak aktif "
203:                     f"di master akun cabang ini. Tidak dapat menentukan jenis laporan (BS/PL). "
204:                     f"Hubungi Admin untuk memeriksa master akun sebelum melanjutkan."
205:                 )
206:             if rt == 'PL':
207:                 # PSAK 25: PL side goes through Retained Earnings; dimension fields zeroed
208:                 rev_lines.append(JournalLine(
209:                     coa_kode=re_kode,
210:                     debit=from_sen(l['kredit']),
211:                     kredit=from_sen(l['debit']),
212:                     keterangan=f"[KOREKSI TAHUN SEBELUMNYA] {l['keterangan'] or ''} (Ref: {no_dokumen} COA:{l['coa_kode']})",
213:                     cost_center='',
214:                     customer_kode='',
215:                     vendor_kode='',
216:                     employee_kode='',
217:                     worker_kode=''
218:                 ))
219:             else:
220:                 # BS: reversed as-is
221:                 rev_lines.append(JournalLine(
222:                     coa_kode=l['coa_kode'],
223:                     debit=from_sen(l['kredit']),
224:                     kredit=from_sen(l['debit']),
225:                     keterangan=l['keterangan'],
226:                     cost_center=l['cost_center'],
227:                     customer_kode=l['customer_kode'],
228:                     vendor_kode=l['vendor_kode'],
229:                     employee_kode=l['employee_kode'],
230:                     worker_kode=l['worker_kode']
231:                 ))
232:     else:
233:         # Intra-year: all lines reversed as-is (existing correct behavior — unchanged)
234:         rev_lines = []
235:         for l in orig_lines:
236:             rev_lines.append(JournalLine(
237:                 coa_kode=l['coa_kode'],
238:                 debit=from_sen(l['kredit']),
239:                 kredit=from_sen(l['debit']),
240:                 keterangan=l['keterangan'],
241:                 cost_center=l['cost_center'],
242:                 customer_kode=l['customer_kode'],
243:                 vendor_kode=l['vendor_kode'],
244:                 employee_kode=l['employee_kode'],
245:                 worker_kode=l['worker_kode']
246:             ))
247: 
248:     rev_payload = JournalPayload(
249:         tanggal=eff_date,
250:         no_dokumen=rev_dokumen,
251:         modul=orig_header['modul'],
252:         lines=rev_lines,
253:         keterangan=f"[REVERSAL] {reason} (Ref: {no_dokumen})",
254:         source_type='reversal',
255:         source_kode=orig_header['kode'],
256:         created_by=void_by,
257:         reversal_of_kode=orig_header['kode']
258:     )
259: 
260:     # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
261:     # Eliminates orphan-reversal hazard (was: write first, then update).
262:     # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
263:     # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
264:     # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
265:     # dan kueri sistem lain tetap menganggap jurnal aktif selamanya.
266:     now = get_current_time_str()
267:     c.execute(
268:         "UPDATE journal_header "
269:         "SET is_void=1, void_at=?, void_by=?, void_reason=? "
270:         "WHERE kode=? AND is_void=0",
271:         (now, void_by, reason, no_dokumen),
272:     )
273:     if c.rowcount != 1:
274:         raise HTTPException(400, f"Jurnal '{no_dokumen}' tidak dapat ditandai void atau sudah di-void.")
275: 
276:     # 10. Write Reversal (passes through _validate and _insert) — LAST
277:     rev_hid = write_journal(c, rev_payload)
278: 
279:     return rev_hid
```

### C. [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) — Seluruh Blok yang Diubah

#### C.1. Import (`L38-L39`)
```python
38: from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
39: from core.tax_helper import verify_journal_balance, record_tax_ledger_entry, reverse_tax_ledger_entries, calc_effective_bps
```

#### C.2. `_calculate_kwitansi_monetary` (`L298-L362`)
```python
298: def _calculate_kwitansi_monetary(
299:     c,
300:     tanggal: str,
301:     cust_kode: str,
302:     project_kode: Optional[str],
303:     branch_id: int,
304:     cust_npwp: Optional[str],
305:     bruto_sen: int,
306:     dp_deduction_sen: int,
307:     retention_sen: int,
308:     ppn_enabled: bool,
309:     ppn_tarif_bp_override: Optional[int],
310:     fetch_cust_npwp: bool = False,
311: ) -> tuple[int, int, int, int, int, int]:
312:     """
313:     Menghitung (dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share) termin konstruksi.
314:     Pemotongan DP mengikuti pembayaran DP yang benar-benar sudah diterima dan diakui (pokok pada akun_dp
315:     & PPN DP pada akun_ppn_keluaran) agar tidak memotong/mengenakan PPN dua kali dan tetap patuh pada
316:     constraint DDL kwitansi: nominal_tagihan_sen == dpp_sen + ppn_sen.
317:     """
318:     dp_base_share = 0
319:     dp_vat_share = 0
320:     if dp_deduction_sen > 0:
321:         akun_dp = _resolve_dp_coa(c, required=False)
322:         if akun_dp:
323:             dp_plan = _plan_dp_amortization_splits(
324:                 c, cust_kode, project_kode, branch_id, dp_deduction_sen, akun_dp
325:             )
326:             dp_base_share = int(dp_plan["total_base_share"])
327:             dp_vat_share = int(dp_plan["total_vat_share"])
328:         else:
329:             dp_base_share = dp_deduction_sen
330: 
331:     if dp_vat_share > 0 and not ppn_enabled and is_pkp_effective_for_date(c, tanggal):
332:         raise HTTPException(
333:             400,
334:             "Potongan uang muka berasal dari DP ber-PPN (Faktur Pajak DP telah diterbitkan). "
335:             "Selama perusahaan berstatus PKP aktif pada tanggal penagihan, kwitansi termin wajib mengenakan PPN "
336:             "(ppn_enabled=True) dan saklar PPN tidak dapat dinonaktifkan.",
337:         )
338: 
339:     dpp_sen = bruto_sen - dp_base_share - retention_sen
340:     if dpp_sen <= 0:
341:         raise HTTPException(
342:             400,
343:             f"Dasar Pengenaan Pajak ({from_sen(dpp_sen):,.2f}) tidak boleh nol atau negatif. "
344:             "Periksa kembali potongan DP dan retensi.",
345:         )
346: 
347:     npwp_val = cust_npwp
348:     if fetch_cust_npwp:
349:         cust_check = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
350:         npwp_val = cust_check.get("npwp") if cust_check else None
351:     # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi NPWP pelanggan (wajib jika PPN aktif atau npwp_customer_required aktif)
352:     assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=bool(ppn_enabled))
353: 
354:     ppn_tarif_bp = int(ppn_tarif_bp_override or _resolve_company_ppn_tarif_bp(c, tanggal))
355:     if ppn_enabled:
356:         assert_pkp_effective_for_date(c, tanggal)
357:         ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
358:     else:
359:         ppn_sen = 0
360: 
361:     total_billing_sen = dpp_sen + ppn_sen
362:     return dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share
```

#### C.3. `post_contractor_billing` — Blok NPWP (`L1801-L1810`)
```python
1801:         # e. Akun Utang PPN Keluaran (hanya jika kwitansi mengenakan PPN)
1802:         akun_ppn = None
1803:         cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
1804:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
1805:         # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi kepatuhan NPWP pelanggan sebelum posting GL
1806:         assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(ppn_sen > 0))
1807:         if ppn_sen > 0:
1808:             akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
1809:             assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
1810:             assert_pkp_effective_for_date(c, inv["tanggal"])
```

#### C.4. `void_contractor_billing` Utuh (`L1998-L2285`)
```python
1998: @router.post("/api/sales/contractor-billings/{kode}/void")
1999: def void_contractor_billing(
2000:     kode: str,
2001:     body: VoidContractorBillingBody,
2002:     user: dict = Depends(get_current_user),
2003: ):
2004:     """
2005:     Membatalkan (VOID) kwitansi termin resmi (POSTED) dan membukukan jurnal pembalik komposit PSAK 72 pada tabel kwitansi.
2006:     - Menolak void jika ada pembayaran kas/bank aktif di payment_in_lines
2007:     - Memverifikasi period lock untuk tanggal void
2008:     - Membukukan Jurnal Pembalik Multilateral PSAK 72:
2009:         (Debet) Pendapatan Proyek (bruto)
2010:         (Kredit) Piutang Usaha Netto
2011:         (Kredit) Titipan Uang Muka (jika ada pemotongan DP)
2012:         (Kredit) Piutang Retensi (jika ada retensi)
2013:     - Memulihkan saldo subledger DP Klien di payment_in_lines & payment_in_header
2014:     - Memperbarui status kwitansi menjadi 'VOID' dan mencatat audit trail
2015:     """
2016:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
2017:     with db() as c:
2018:         c.lock_transaction_key(f"kwt_lock_{kode}")
2019:         branch_id = get_current_branch_id(c)
2020: 
2021:         # 1. Fetch dokumen kwitansi
2022:         inv = row(c.execute(
2023:             "SELECT * FROM kwitansi WHERE kode = ?",
2024:             (kode,),
2025:         ).fetchone())
2026: 
2027:         if not inv:
2028:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
2029: 
2030:         if inv["branch_id"] != branch_id:
2031:             raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")
2032: 
2033:         # Guard: Sudah di-void
2034:         if inv["status"] == "VOID" or inv["status"] == TransactionStatus.VOID.value:
2035:             raise HTTPException(400, f"Kwitansi termin '{kode}' sudah dibatalkan (VOID) sebelumnya.")
2036: 
2037:         if inv["status"] != "POSTED":
2038:             raise HTTPException(
2039:                 400,
2040:                 f"Hanya kwitansi termin resmi berstatus 'POSTED' yang dapat dibatalkan via VOID (Status: {inv['status']}). "
2041:                 "Untuk draf sementara (DFT-...), gunakan menu Hapus Draf.",
2042:             )
2043: 
2044:         orig_journal_kode = (inv.get("journal_kode") or "").strip()
2045:         if not orig_journal_kode:
2046:             raise HTTPException(
2047:                 400,
2048:                 f"Kwitansi termin '{kode}' berstatus POSTED tetapi tidak memiliki journal_kode sumber. "
2049:                 "Pembatalan ditolak (fail-closed)."
2050:             )
2051: 
2052:         # 2. Guard: Cek pelunasan kas/bank aktif dan alokasi DP lanjutan
2053:         active_settlement = c.execute(
2054:             """SELECT COUNT(*) as cnt FROM payment_in_lines pl
2055:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2056:                WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
2057:                  AND ph.branch_id = ?
2058:                  AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
2059:                  AND NOT (
2060:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2061:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
2062:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2063:                  )""",
2064:             (kode, kode, branch_id),
2065:         ).fetchone()["cnt"]
2066: 
2067:         if active_settlement > 0:
2068:             raise HTTPException(
2069:                 400,
2070:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki transaksi pembayaran/pelunasan bank atau alokasi DP lanjutan yang aktif. "
2071:                 "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
2072:             )
2073: 
2074:         # Guard: Mutasi Bank (Bank Statements)
2075:         bank_stmt_count = c.execute(
2076:             "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ? AND branch_id = ?",
2077:             (kode, branch_id),
2078:         ).fetchone()["cnt"]
2079:         if bank_stmt_count > 0:
2080:             raise HTTPException(
2081:                 400,
2082:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
2083:                 "Batalkan pelunasan Bank terlebih dahulu.",
2084:             )
2085: 
2086:         # Guard Setoran Pajak Komersial (T-14 / K-17)
2087:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
2088:         assert_commercial_tax_not_settled(
2089:             c,
2090:             branch_id,
2091:             no_dokumen=kode,
2092:             tanggal=str(inv.get("tanggal") or ""),
2093:             has_ppn=(int(inv.get("ppn_sen") or 0) > 0),
2094:             affects_umkm=(str(inv.get("tipe") or "").upper() in ("TERMIN", "LANGSUNG")),
2095:         )
2096: 
2097:         # 3. Validasi tanggal void (format YYYY-MM-DD jika diisi; period lock & PSAK 25 ditegakkan di void_journal)
2098:         raw_tgl_void = (body.tanggal_void or "").strip()
2099:         if raw_tgl_void:
2100:             try:
2101:                 tgl_void = datetime.strptime(raw_tgl_void, "%Y-%m-%d").strftime("%Y-%m-%d")
2102:             except ValueError:
2103:                 raise HTTPException(
2104:                     400,
2105:                     f"Format tanggal_void tidak valid: '{body.tanggal_void}'. Gunakan format YYYY-MM-DD."
2106:                 )
2107:             reversal_date_arg: Optional[str] = tgl_void
2108:         else:
2109:             tgl_void = get_current_date_str()
2110:             reversal_date_arg = None
2111: 
2112:         # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
2113:         if inv["tipe"] == "RETENSI":
2114:             source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""
2115: 
2116:             # Bukukan Jurnal Pembalik via gateway resmi void_journal (PSAK 25 + period lock + guard-before-write)
2117:             rev_jnl_kode = void_journal(
2118:                 c,
2119:                 no_dokumen=orig_journal_kode,
2120:                 reason=f"Pembatalan (VOID) Klaim Retensi {kode} — {body.alasan.strip()}",
2121:                 void_by=actor,
2122:                 cross_year_approved=False,
2123:                 reversal_date=reversal_date_arg,
2124:             )
2125: 
2126:             # Update kwitansi status menjadi VOID
2127:             c.execute(
2128:                 """UPDATE kwitansi
2129:                    SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
2130:                        void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
2131:                        updated_at = CURRENT_TIMESTAMP, updated_by = ?
2132:                    WHERE kode = ? AND status = 'POSTED'""",
2133:                 (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
2134:             )
2135:             if c.rowcount != 1:
2136:                 raise HTTPException(409, f"Klaim retensi '{kode}' sudah dibatalkan secara konkuren.")
2137: 
2138:             # Reversal audit trail subledger pajak saat klaim retensi di-void (non-destructive)
2139:             reverse_tax_ledger_entries(
2140:                 c,
2141:                 modul_sumber_in=("contractor_billing_retention",),
2142:                 branch_id=branch_id,
2143:                 no_dokumen=kode,
2144:                 reversal_ref=rev_jnl_kode,
2145:                 created_by=actor,
2146:             )
2147: 
2148:             # Pulihkan status kwitansi termin induk sumber agar dapat dicairkan kembali
2149:             if source_kw_kode:
2150:                 c.execute(
2151:                     "UPDATE kwitansi SET is_retensi_claimed = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
2152:                     (actor, source_kw_kode),
2153:                 )
2154: 
2155:             write_audit(
2156:                 c,
2157:                 table="kwitansi",
2158:                 record_id=kode,
2159:                 action="UPDATE",
2160:                 old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
2161:                 new_value={"status": "VOID", "reversal_journal_kode": rev_jnl_kode, "void_reason": body.alasan.strip()},
2162:                 user=actor,
2163:             )
2164: 
2165:             return {
2166:                 "status": "success",
2167:                 "message": (
2168:                     f"Dokumen pencairan retensi '{kode}' berhasil dibatalkan (VOID). "
2169:                     f"Saldo retensi pada kwitansi termin '{source_kw_kode}' telah dipulihkan."
2170:                 ),
2171:                 "kode": kode,
2172:                 "status_billing": "VOID",
2173:                 "reversal_journal_kode": rev_jnl_kode,
2174:                 "source_invoice_kode": source_kw_kode,
2175:             }
2176: 
2177:         # ── CABANG 2: Dokumen adalah Kwitansi Termin Biasa ('TERMIN' / 'LANGSUNG') ──
2178:         # [HIGH-1 Guard VOID]: Selalu cek dokumen RETENSI aktif tanpa bergantung pada flag is_retensi_claimed
2179:         active_ret_claim = c.execute(
2180:             "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
2181:             (kode, branch_id),
2182:         ).fetchone()
2183:         if active_ret_claim:
2184:             ret_claim_kode = active_ret_claim["kode"]
2185:             raise HTTPException(
2186:                 400,
2187:                 f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena retensinya telah dicairkan "
2188:                 f"pada dokumen '{ret_claim_kode}'. "
2189:                 f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
2190:             )
2191: 
2192:         # [CRITICAL-1b Guard DP RESOLVED/VOID — WAJIB SEBELUM void_journal]
2193:         affected_dp_rows = rows(c.execute(
2194:             """SELECT DISTINCT ph.kode, ph.status, ph.anchor_2
2195:                FROM payment_in_lines pl
2196:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2197:                WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
2198:                  AND ph.branch_id = ?
2199:                  AND ph.anchor_1 = 'DP'
2200:                  AND (
2201:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2202:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
2203:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2204:                  )""",
2205:             (kode, kode, branch_id),
2206:         ).fetchall())
2207: 
2208:         for dp_row in affected_dp_rows:
2209:             dp_status = str(dp_row.get("status") or "").strip().upper()
2210:             dp_anchor2 = str(dp_row.get("anchor_2") or "").strip().upper()
2211:             if dp_status == "VOID" or dp_anchor2 == "RESOLVED":
2212:                 raise HTTPException(
2213:                     409,
2214:                     f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena dokumen uang muka (DP) terkait "
2215:                     f"'{dp_row['kode']}' berstatus '{dp_status}' / '{dp_anchor2}'. "
2216:                     "Membatalkan kwitansi ini dapat memicu saldo hantu pada subledger DP."
2217:                 )
2218: 
2219:         # 5. Bukukan Jurnal Pembalik ke GL via void_journal (PSAK 25 + period lock + guard-before-write)
2220:         rev_jnl_kode = void_journal(
2221:             c,
2222:             no_dokumen=orig_journal_kode,
2223:             reason=f"Pembatalan (VOID) Kwitansi Termin {kode} — {body.alasan.strip()}",
2224:             void_by=actor,
2225:             cross_year_approved=False,
2226:             reversal_date=reversal_date_arg,
2227:         )
2228: 
2229:         # 6. Update Status Dokumen Kwitansi menjadi 'VOID'
2230:         c.execute(
2231:             """UPDATE kwitansi
2232:                SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
2233:                    void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
2234:                    updated_at = CURRENT_TIMESTAMP, updated_by = ?
2235:                WHERE kode = ? AND status = 'POSTED'""",
2236:             (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
2237:         )
2238:         if c.rowcount != 1:
2239:             raise HTTPException(409, f"Kwitansi '{kode}' sudah dibatalkan secara konkuren.")
2240: 
2241:         # 7. Pemulihan Subledger Uang Muka (DP) Klien (seluruhnya sudah dijamin non-VOID & non-RESOLVED)
2242:         affected_headers = [r["kode"] for r in affected_dp_rows]
2243:         if affected_headers:
2244:             # Pertahankan baris payment_in_lines sebagai jejak audit non-destructive;
2245:             # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
2246:             for dp_hdr_kode in affected_headers:
2247:                 c.execute(
2248:                     "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
2249:                     "WHERE kode = ? AND branch_id = ? AND UPPER(COALESCE(status, '')) <> 'VOID' AND UPPER(COALESCE(anchor_2, '')) <> 'RESOLVED'",
2250:                     (dp_hdr_kode, branch_id),
2251:                 )
2252: 
2253:         # 8. Reversal audit trail subledger pajak saat kwitansi termin di-void (non-destructive)
2254:         reverse_tax_ledger_entries(
2255:             c,
2256:             modul_sumber_in=("contractor_billing",),
2257:             branch_id=branch_id,
2258:             no_dokumen=kode,
2259:             reversal_ref=rev_jnl_kode,
2260:             created_by=actor,
2261:         )
2262: 
2263:         # 9. Audit Trail
2264:         write_audit(
2265:             c,
2266:             table="kwitansi",
2267:             record_id=kode,
2268:             action="UPDATE",
2269:             old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
2270:             new_value={
2271:                 "status": "VOID",
2272:                 "reversal_journal_kode": rev_jnl_kode,
2273:                 "reason": body.alasan.strip(),
2274:                 "void_date": tgl_void,
2275:             },
2276:             user=actor,
2277:         )
2278: 
2279:         return {
2280:             "status": "success",
2281:             "message": f"Kwitansi termin '{kode}' berhasil dibatalkan (VOID). Jurnal pembalik '{rev_jnl_kode}' telah dibukukan ke GL dan saldo DP Klien telah dipulihkan.",
2282:             "kode": kode,
2283:             "status_billing": "VOID",
2284:             "reversal_journal_kode": rev_jnl_kode,
2285:         }
```

#### C.5. `post_retention_claim` — Blok NPWP (`L2752-L2763`) & Blok Tax Ledger (`L2841-L2856`)
```python
2752:         cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
2753:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
2754:         assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(ppn_sen > 0))
2755:         if ppn_sen > 0:
2756:             journal_lines.append(
2757:                 JournalLine(
2758:                     coa_kode=ppn_out_coa,
2759:                     kredit=from_sen(ppn_sen),
2760:                     keterangan=f"{ket_base} — PPN Keluaran",
2761:                     customer_kode=inv["customer_kode"],
2762:                 )
2763:             )
```
```python
2841:         # 10. Rekam di Tax Ledger (PPN Keluaran atas Retensi)
2842:         if ppn_sen > 0:
2843:             record_tax_ledger_entry(c, {
2844:                 "no_dokumen": retention_kode,
2845:                 "modul_sumber": "contractor_billing_retention",
2846:                 "partner_kode": inv.get("customer_kode") or "",
2847:                 "npwp_saat_transaksi": cust_npwp,
2848:                 "dpp_sen": dpp_sen,
2849:                 "tarif_bps": ppn_tarif_bp,
2850:                 "tax_nominal_sen": ppn_sen,
2851:                 "tax_jenis_kode": "PPN",
2852:                 "branch_id": branch_id,
2853:                 "journal_kode": jnl_kode,
2854:                 "link_02": json.dumps({"source_invoice": kode}),
2855:                 "created_by": actor,
2856:             })
```

---

## 6. SKENARIO PENGUJIAN & OUTPUT MENTAH PENUH `pytest`

### A. Ringkasan 8 Skenario di [tests/test_contractor_billing_wave1.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_contractor_billing_wave1.py)
Seluruh tes berjalan pada DB SQLite terisolasi sementara (`tmp_path` + `DATABASE_URL`):
- **(a) `test_a_void_termin_blocked_when_dp_resolved_409`:** VOID termin dengan DP terkait berstatus `anchor_2 = 'RESOLVED'` ditolak **HTTP 409**, jurnal asli tetap `is_void = 0`, nol jurnal `REV-`, `kwitansi.status == 'POSTED'`, dan `payment_in_header.anchor_2 == 'RESOLVED'`.
- **(b) `test_b_void_termin_blocked_when_dp_void_409`:** VOID termin dengan DP terkait berstatus `status = 'VOID'` ditolak **HTTP 409**, nol mutasi.
- **(c) `test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary`:** VOID retensi & VOID termin dalam tahun yang sama menggunakan `void_journal()`, jurnal asli `is_void = 1`, jurnal balik berkode `REV-<jnl_kode>`, `reversal_of_kode == jnl_kode`, total Debit == Kredit, subledger DP pulih ke `'OPEN'`, `tax_ledger_entries` terbalik non-destructive (`REV-...`, `link_01 == REV-<jnl_kode>`), dan `commercial_tax_summary` menghasilkan PPN bersih `0` (`is_reconciled == True`).
- **(d) `test_d_void_termin_cross_fiscal_year_rejected_403`:** VOID termin lintas tahun fiskal (dokumen 2025, `tanggal_void` 2026) ditolak **HTTP 403** oleh guard PSAK 25 `void_journal`, nol mutasi.
- **(e) `test_e_void_termin_before_doc_date_rejected_400`:** VOID termin dengan `tanggal_void < tanggal dokumen` ditolak **HTTP 400**, nol mutasi.
- **(f) `test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag`:** VOID termin ketika terdapat dokumen `RETENSI` aktif padahal `is_retensi_claimed = 0` tetap ditolak **HTTP 400**.
- **(g) `test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement`:** `post_retention_claim` ber-PPN mengisi `tax_ledger_entries.link_01 == jnl_kode` (dan `created_by == actor`), sehingga `get_commercial_settlement_preview` menghasilkan `journal_kode_sumber == jnl_kode`.
- **(h) `test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required`:** Saat `npwp_customer_required = '1'` dan pelanggan tanpa NPWP/NIK valid dengan `ppn_enabled=False`, `POST` draf (`create_contractor_billing`), `PUT` draf (`update_contractor_billing_draft`), `POST` sahkan GL (`post_contractor_billing`), dan `POST` klaim retensi (`post_retention_claim`) semuanya ditolak **HTTP 400**; saat `npwp_customer_required = '0'` dan `ppn_enabled=False`, keempatnya lolos.

### B. Output Mentah Penuh `py -m pytest tests/test_contractor_billing_wave1.py -v` (8 passed)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 8 items

tests/test_contractor_billing_wave1.py::test_a_void_termin_blocked_when_dp_resolved_409 PASSED [ 12%]
tests/test_contractor_billing_wave1.py::test_b_void_termin_blocked_when_dp_void_409 PASSED [ 25%]
tests/test_contractor_billing_wave1.py::test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary PASSED [ 37%]
tests/test_contractor_billing_wave1.py::test_d_void_termin_cross_fiscal_year_rejected_403 PASSED [ 50%]
tests/test_contractor_billing_wave1.py::test_e_void_termin_before_doc_date_rejected_400 PASSED [ 62%]
tests/test_contractor_billing_wave1.py::test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag PASSED [ 75%]
tests/test_contractor_billing_wave1.py::test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement PASSED [ 87%]
tests/test_contractor_billing_wave1.py::test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 8 passed, 1070 warnings in 5.58s =======================
```

### C. Output Mentah Penuh `py -m pytest tests/test_t07_non_destructive_void.py tests/test_t08_kwitansi_ar_settlement.py tests/test_t09_tax_settlement.py tests/test_t14_commercial_tax_settlement.py tests/test_t15_commercial_tax_summary.py tests/test_target1_contractor_contract_revision.py -v` (41 passed, 1 failed)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 42 items

tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [  2%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [  4%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [  7%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [  9%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 11%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 14%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 16%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 19%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 21%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 23%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 26%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 28%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 30%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 33%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 35%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 38%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 40%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 42%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 45%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 47%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 50%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 52%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 54%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 57%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 59%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 61%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 64%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 66%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 69%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn FAILED [ 71%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 73%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 76%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 78%]
tests/test_target1_contractor_contract_revision.py::test_contract_revision_down_allows_100pct_completion_and_guards_master_update PASSED [ 80%]
tests/test_target1_contractor_contract_revision.py::test_post_draft_revalidates_active_contract_ceiling_and_active_dp PASSED [ 83%]
tests/test_target1_contractor_contract_revision.py::test_exact_remaining_bruto_closes_non_round_contract_revision_and_retention_blocks_close PASSED [ 85%]
tests/test_target1_contractor_contract_revision.py::test_contract_revision_up_draft_update_gl_balance_and_dp_project_isolation PASSED [ 88%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_bruto_wins_without_progres_persen_and_tight_mismatch_guard PASSED [ 90%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_retention_derives_visual_percent_and_guards_over_bruto PASSED [ 92%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_retention_omits_persen_and_guards_100pct_and_whitespace_keterangan PASSED [ 95%]
tests/test_target1_contractor_contract_revision.py::test_project_billing_context_open_drafts_isolation_and_post_transition PASSED [ 97%]
tests/test_target1_contractor_contract_revision.py::test_inactive_kwitansi_draft_and_posted_excluded_from_plafon_and_context PASSED [100%]

================================== FAILURES ===================================
_______________ test_t15_04_contractor_retention_claim_with_ppn _______________

env = (<starlette.testclient.TestClient object at 0x00000195C659B350>, {'Authorization': 'Bearer gl-eyJ1IjoiYm9zc19hZG1pbiIs...zODgxYmVjMiJ9.b409c7159f4916b432fb30cf8fb465d572f66de842f4d8aac65e204cf5aa2547', 'X-Requested-With': 'XMLHttpRequest'})

    def test_t15_04_contractor_retention_claim_with_ppn(env):
        client, headers = env
        # Kontrak 10.000.000 Rp, retensi 5% = 500.000 Rp -> termin DPP 9.500.000 (PPN 1.045.000), retensi DPP 500.000 (PPN 55.000)
        cb = client.post(
            "/api/sales/contractor-billings",
            headers=headers,
            json={
                "tanggal": "2026-10-10",
                "project_kode": "PRJ-T15",
                "customer_kode": "CUST-SYN",
                "progres_persen": 100.0,
                "dp_deduction_mode": "NONE",
                "dp_deduction_sen": 0,
                "retention_enabled": True,
                "retention_persen": 5.0,
                "retention_sen": 50_000_000,
                "ppn_enabled": True,
            },
        )
        assert cb.status_code == 200, cb.text
        cb_post = client.post(f"/api/sales/contractor-billings/{cb.json()['kode']}/post", headers=headers, json={})
        assert cb_post.status_code == 200, cb_post.text
        kw_kode = cb_post.json()["kode"]
    
        ret_res = client.post(
            f"/api/sales/contractor-billings/{kw_kode}/retention-claim",
            headers=headers,
            json={
                "tanggal": "2026-10-25",
                "sumber_invoice_kode": kw_kode,
                "nominal_retensi_sen": 50_000_000,
                "ppn_enabled": True,
                "keterangan": "Cair retensi 5%",
            },
        )
        assert ret_res.status_code == 200, ret_res.text
        ret_kode = ret_res.json()["retention_kode"]
    
        with db() as c:
            tle_ret = c.execute(
                "SELECT link_01 FROM tax_ledger_entries WHERE no_dokumen=? AND modul_sumber='contractor_billing_retention'",
                (ret_kode,),
            ).fetchone()
>           assert tle_ret is not None and tle_ret["link_01"] == ret_kode
E           AssertionError: assert ({'link_01': 'JRNT15-2610-002'} is not None and 'JRNT15-2610-002' == 'KWTT15-2610-0002'
E             
E             - KWTT15-2610-0002
E             ? ^^^           -
E             + JRNT15-2610-002
E             ? ^^^)

tests\test_t15_commercial_tax_summary.py:454: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'SYN-AR-RET' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_t15_commercial_tax_summary.py", line 454, in test_t15_04_contractor_retention_claim_with_ppn
    assert tle_ret is not None and tle_ret["link_01"] == ret_kode
AssertionError: assert ({'link_01': 'JRNT15-2610-002'} is not None and 'JRNT15-2610-002' == 'KWTT15-2610-0002'
  
  - KWTT15-2610-0002
  ? ^^^           -
  + JRNT15-2610-002
  ? ^^^)
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 1605 warnings
tests/test_t15_commercial_tax_summary.py: 3745 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 1613 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
tests/test_t15_commercial_tax_summary.py: 3789 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
tests/test_t15_commercial_tax_summary.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================ 1 failed, 41 passed, 10822 warnings in 57.16s ================
```

### D. Output Mentah Penuh `py -m pytest tests/test_t12_sapu_bersih.py tests/test_t13_sapu_bersih.py tests/test_counter_audit_track_a.py tests/test_h03_period_close_subledger_recon.py tests/test_wave1c_remediation.py tests/test_wave3_remediation.py tests/test_wave4_remediation.py -v` (52 passed)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 52 items

tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [  1%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [  3%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [  5%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [  7%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [  9%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 11%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 13%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 15%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 17%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 19%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 21%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 23%]
tests/test_counter_audit_track_a.py::test_t1_1_saldo_awal_zero_sum_lock_and_delete PASSED [ 25%]
tests/test_counter_audit_track_a.py::test_t1_2_inventory_stock_card_location_closing_balance PASSED [ 26%]
tests/test_counter_audit_track_a.py::test_t1_3_payroll_orchestrator_negative_bruto_guard PASSED [ 28%]
tests/test_counter_audit_track_a.py::test_t1_4_fixed_asset_ddb_remaining_months_and_put_guard PASSED [ 30%]
tests/test_counter_audit_track_a.py::test_t2_1_customer_dp_void_anchor_guard PASSED [ 32%]
tests/test_counter_audit_track_a.py::test_t2_2_petty_cash_summary_cte PASSED [ 34%]
tests/test_counter_audit_track_a.py::test_t2_3_draft_gaji_mingguan_kode_sequence PASSED [ 36%]
tests/test_counter_audit_track_a.py::test_t2_4_get_or_create_valuation_idempotent PASSED [ 38%]
tests/test_counter_audit_track_a.py::test_t3_1_rab_atomic_approve_and_negative_ahs_guard PASSED [ 40%]
tests/test_counter_audit_track_a.py::test_t3_2_report_pdf_rab_status_and_slip_klip_cap PASSED [ 42%]
tests/test_counter_audit_track_a.py::test_t3_3_annual_closing_light_check_and_period_range PASSED [ 44%]
tests/test_counter_audit_track_a.py::test_t3_4_labor_matrix_fail_closed_and_material_report_posted_only PASSED [ 46%]
tests/test_counter_audit_track_a.py::test_t4_1_contractor_billing_pydantic_guards PASSED [ 48%]
tests/test_counter_audit_track_a.py::test_t4_1b_contractor_billing_list_over_500_chunk_250 PASSED [ 50%]
tests/test_counter_audit_track_a.py::test_t4_1c_contractor_billing_retention_and_dp_authoritative_guards PASSED [ 51%]
tests/test_counter_audit_track_a.py::test_t4_2_update_foto_removes_old_file_and_keeps_same_file PASSED [ 53%]
tests/test_counter_audit_track_a.py::test_t4_3_inventory_negative_total_line_and_stock_value_limit PASSED [ 55%]
tests/test_counter_audit_track_a.py::test_t5_1_fixed_asset_disposal_no_name_error PASSED [ 57%]
tests/test_counter_audit_track_a.py::test_t5_2_delete_tax_rate_no_name_error PASSED [ 59%]
tests/test_h03_period_close_subledger_recon.py::test_01_normal_inventory_and_payroll_lifecycle_reconciles_clean_and_can_lock PASSED [ 61%]
tests/test_h03_period_close_subledger_recon.py::test_02_inventory_manual_gl_drift_blocks_period_close PASSED [ 63%]
tests/test_h03_period_close_subledger_recon.py::test_03_payroll_manual_gl_drift_blocks_period_close PASSED [ 65%]
tests/test_h03_period_close_subledger_recon.py::test_04_historical_cutoff_post_period_void_and_inv_disabled_bypass PASSED [ 67%]
tests/test_wave1c_remediation.py::test_k05_k06_t03_customer_dp_negative_pph_and_draft_delete_guard PASSED [ 69%]
tests/test_wave1c_remediation.py::test_k06_customer_dp_draft_delete_with_lock PASSED [ 71%]
tests/test_wave1c_remediation.py::test_k14_s28_contractor_billing_negative_and_retention_cap PASSED [ 73%]
tests/test_wave1c_remediation.py::test_k18_k02_k04_saldo_awal_period_scoped_lock_and_import[asyncio] PASSED [ 75%]
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock PASSED [ 76%]
tests/test_wave1c_remediation.py::test_k07_k22_k23_petty_cash_hq_bank_fixed_asset_and_same_cc_transfer PASSED [ 78%]
tests/test_wave3_remediation.py::test_helpers_chunk_and_normalize PASSED [ 80%]
tests/test_wave3_remediation.py::test_unchunked_in_above_1000_items PASSED [ 82%]
tests/test_wave3_remediation.py::test_lock_contention_t32_s33_s34 PASSED [ 84%]
tests/test_wave3_remediation.py::test_unbounded_lists_pagination PASSED  [ 86%]
tests/test_wave3_remediation.py::test_t28_commercial_tax_cross_month_void PASSED [ 88%]
tests/test_wave3_remediation.py::test_n_plus_1_eliminations_constant_queries PASSED [ 90%]
tests/test_wave3_remediation.py::test_t34_gaji_and_upah_batched_calculate_lines PASSED [ 92%]
tests/test_wave4_remediation.py::test_s07_s09_s18_draft_allowed_in_locked_period_while_direct_post_blocked PASSED [ 94%]
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports PASSED [ 96%]
tests/test_wave4_remediation.py::test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500 PASSED [ 98%]
tests/test_wave4_remediation.py::test_s05_s10_s11_s15_s30_s32_s36_r02_r08_wave4 PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t12_sapu_bersih.py: 18 warnings
tests/test_wave1c_remediation.py: 9 warnings
tests/test_wave4_remediation.py: 9 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t12_sapu_bersih.py: 6 warnings
tests/test_wave1c_remediation.py: 3 warnings
tests/test_wave4_remediation.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:109: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    project = svc.create_project(conn, b.dict(), user['id'], user['branch_id'])

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:177: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    version = svc.create_version(conn, project_kode, b.dict(), user['id'], user['branch_id'])

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 52 passed, 1122 warnings in 38.64s ======================
```

---

## 7. TEMUAN SAMPINGAN (TIDAK DISENTUH KARENA ATURAN SKOP TERKUNCI)

- **[tests/test_t15_commercial_tax_summary.py:454](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_t15_commercial_tax_summary.py#L454) (`test_t15_04_contractor_retention_claim_with_ppn`):** Asersi lama `assert tle_ret is not None and tle_ret["link_01"] == ret_kode` gagal karena setelah perbaikan **[ITEM 3]** pada `post_retention_claim`, kolom `tax_ledger_entries.link_01` kini terisi dengan nomor jurnal GL (`JRNT15-2610-002`) dan bukan lagi kode dokumen kwitansi retensi (`KWTT15-2610-0002`). Asersi tes lama tersebut belum diperbarui karena file di luar skop Gelombang 1 dilarang disentuh.
