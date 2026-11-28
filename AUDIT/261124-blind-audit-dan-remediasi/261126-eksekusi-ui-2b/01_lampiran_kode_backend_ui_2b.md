# Lampiran 01: Kode Akhir Backend & Template (Verbatim) — Eksekusi UI-2B

Semua kutipan di bawah ini adalah isi akhir aktual pasca-eksekusi dengan nomor baris eksak. Tidak ada baris yang dipotong; rentang baris yang tidak berurutan dipisahkan menjadi blok kode tersendiri.

---

## 1. `routes\purchase_api.py` [FROZEN L40, BERIZIN]

### 1.1 Helper Normalisasi Nota Fisik, `InvoiceBody`, & `UpdateNotaFisikRequest` (baris 105–177)

```python
105: _VALID_NOTA_FISIK_STATUSES = ('BELUM', 'ADA', 'HILANG')
106: 
107: 
108: def _normalize_nota_fisik_status_or_default(v: Any) -> str:
109:     if v is None:
110:         return 'BELUM'
111:     v_clean = str(v).strip().upper()
112:     if not v_clean:
113:         return 'BELUM'
114:     if v_clean not in _VALID_NOTA_FISIK_STATUSES:
115:         raise ValueError("Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'")
116:     return v_clean
117: 
118: 
119: def _normalize_nota_fisik_catatan(v: Any) -> str:
120:     if v is None:
121:         return ''
122:     return str(v).strip()
123: 
124: 
125: class InvoiceBody(BaseModel):
126:     no_invoice: str
127:     tanggal: str
128:     tanggal_jatuh: str = ''
129:     vendor_kode: str
130:     mata_uang_kode: str = 'IDR'
131:     kurs: str = '1.00'
132:     cost_center: Optional[str] = None
133:     default_coa_kode: str = ''
134:     keterangan: str = ''
135:     no_surat_jalan: str = ''
136:     no_ref_eksternal: str = ''
137:     no_faktur_pajak: str = ''
138:     location_kode: Optional[str] = None
139:     nota_fisik_status: str = 'BELUM'
140:     nota_fisik_catatan: str = ''
141:     po_kode: Optional[str] = None  # [PO-MATCH F3] soft-link opsional ke purchase_orders
142:     lines: List[InvoiceLineBody]
143: 
144:     @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
145:     @classmethod
146:     def empty_str_to_none(cls, v):
147:         if isinstance(v, str) and not v.strip():
148:             return None
149:         return v
150: 
151:     @field_validator('nota_fisik_status', mode='before')
152:     @classmethod
153:     def validate_nota_fisik_status(cls, v):
154:         return _normalize_nota_fisik_status_or_default(v)
155: 
156:     @field_validator('nota_fisik_catatan', mode='before')
157:     @classmethod
158:     def clean_nota_fisik_catatan(cls, v):
159:         return _normalize_nota_fisik_catatan(v)
160: 
161:     @model_validator(mode='after')
162:     def validate_nota_fisik_hilang_catatan(self):
163:         if self.nota_fisik_status == 'HILANG' and not self.nota_fisik_catatan:
164:             raise ValueError("Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")
165:         return self
166: 
167: class UpdateNotaFisikRequest(BaseModel):
168:     status: str
169:     catatan: str = ''
170: 
171:     @field_validator('status')
172:     @classmethod
173:     def validate_status(cls, v: str) -> str:
174:         v_clean = (v or '').strip().upper()
175:         if v_clean not in ('BELUM', 'ADA', 'HILANG'):
176:             raise ValueError("Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'")
177:         return v_clean
```

### 1.2 `InstantCashBody` dengan Validator Nota Fisik (baris 245–293)

```python
245: class InstantCashBody(BaseModel):
246:     no_invoice: str
247:     tanggal: str
248:     tanggal_jatuh: str = ''
249:     vendor_kode: str
250:     mata_uang_kode: str = 'IDR'
251:     kurs: str = '1.00'
252:     cost_center: Optional[str] = None
253:     default_coa_kode: str = ''
254:     keterangan: str = ''
255:     no_surat_jalan: str = ''
256:     no_ref_eksternal: str = ''
257:     no_faktur_pajak: str = ''
258:     po_kode: Optional[str] = None
259:     location_kode: Optional[str] = None
260:     nota_fisik_status: str = 'BELUM'
261:     nota_fisik_catatan: str = ''
262:     lines: List[InvoiceLineBody]
263:     payment_method_kode: str = 'TRANSFER'
264:     tanggal_bayar: str
265:     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 4] FIX pre-existing
266:     # crash 500: handler memakai b.ref_bank_index (validasi "wajib diisi", lookup
267:     # bank_statements STAGING, INSERT payments, claim_bank_statement) tetapi field
268:     # tidak pernah ada di model → AttributeError di SEMUA request instant-cash.
269:     # Additive + default '' agar backward compatible.
270:     ref_bank_index: str = ''
271: 
272:     @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
273:     @classmethod
274:     def empty_str_to_none(cls, v):
275:         if isinstance(v, str) and not v.strip():
276:             return None
277:         return v
278: 
279:     @field_validator('nota_fisik_status', mode='before')
280:     @classmethod
281:     def validate_nota_fisik_status(cls, v):
282:         return _normalize_nota_fisik_status_or_default(v)
283: 
284:     @field_validator('nota_fisik_catatan', mode='before')
285:     @classmethod
286:     def clean_nota_fisik_catatan(cls, v):
287:         return _normalize_nota_fisik_catatan(v)
288: 
289:     @model_validator(mode='after')
290:     def validate_nota_fisik_hilang_catatan(self):
291:         if self.nota_fisik_status == 'HILANG' and not self.nota_fisik_catatan:
292:             raise ValueError("Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")
293:         return self
```

---

## 2. `routes\report_pdf_api.py` [FROZEN L81, BERIZIN]

### 2.1 `_purchase_slip_klip_context` (baris 3260–3331)

```python
3260:     items = []
3261:     total_aktif_sen = 0
3262:     active_count = 0
3263:     void_count = 0
3264:     ada_count = 0
3265:     hilang_count = 0
3266:     belum_count = 0
3267: 
3268:     for r in rows:
3269:         is_void = (r.get("status") == "VOID")
3270:         nota_status = r.get("nota_fisik_status") or "BELUM"
3271:         if is_void:
3272:             void_count += 1
3273:             total_sen = 0
3274:         else:
3275:             active_count += 1
3276:             total_sen = int(r.get("total") or 0)
3277:             total_aktif_sen += total_sen
3278:             if nota_status == "ADA":
3279:                 ada_count += 1
3280:             elif nota_status == "HILANG":
3281:                 hilang_count += 1
3282:             else:
3283:                 belum_count += 1
3284: 
3285:         items.append({
3286:             "kode": r["kode"],
3287:             "tanggal": r["tanggal"],
3288:             "no_ref_eksternal": r.get("no_ref_eksternal") or "",
3289:             "vendor_nama": r.get("vendor_nama") or r.get("vendor_kode") or "-",
3290:             "keterangan": r.get("keterangan") or "",
3291:             "cost_center": r.get("cost_center") or "",
3292:             "total_sen": total_sen,
3293:             "nota_fisik_status": nota_status,
3294:             "nota_fisik_catatan": r.get("nota_fisik_catatan") or "",
3295:             "is_void": is_void,
3296:             "void_reason": r.get("void_reason") or "",
3297:         })
3298: 
3299:     number_range = "KOSONG"
3300:     if items:
3301:         first_k = items[0]["kode"]
3302:         last_k = items[-1]["kode"]
3303:         number_range = f"{first_k} s/d {last_k}" if first_k != last_k else first_k
3304: 
3305:     return {
3306:         "branch": branch_ctx,
3307:         "document": {
3308:             "type": "SLIP_KLIP_NOTA",
3309:             "title": "Slip Rekap Bukti Klip Nota",
3310:             "number": number_range,
3311:             "number_range": number_range,
3312:             "date": get_current_date_str(),
3313:             "status": "POSTED",
3314:         },
3315:         "items": items,
3316:         "active_count": active_count,
3317:         "void_count": void_count,
3318:         "total_aktif_sen": total_aktif_sen,
3319:         "ada_count": ada_count,
3320:         "hilang_count": hilang_count,
3321:         "belum_count": belum_count,
3322:         "columns": [],
3323:         "rows": [],
3324:         "signatures": [
3325:             {"role": "Dibuat / Dicatat", "name": generated_by or "Staf Administrasi"},
3326:             {"role": "Verifikasi Fisik", "name": ""},
3327:             {"role": "Disetujui / Kasir", "name": ""},
3328:         ],
3329:         "generated_by": generated_by or "Staf Administrasi",
3330:         "generated_at": get_current_time_str(),
3331:     }
```

---

## 3. `templates\slip_klip_nota_a5.html` [TERBUKA]

### 3.1 Style `.chk-hilang` (baris 158–181)

```html
158:     .chk-cell {
159:       font-size: 11pt;
160:       line-height: 1;
161:       font-weight: 700;
162:       text-align: center;
163:       width: 48px;
164:     }
165:     .chk-ada {
166:       color: #16a34a;
167:     }
168:     .chk-belum {
169:       color: #475569;
170:     }
171:     .chk-hilang {
172:       display: inline-block;
173:       color: #b91c1c;
174:       background: #fee2e2;
175:       border: 0.5px solid #ef4444;
176:       font-size: 6.5pt;
177:       font-weight: 800;
178:       padding: 0.4mm 1.2mm;
179:       border-radius: 0.8mm;
180:       letter-spacing: 0.3px;
181:     }
```

### 3.2 Render `HILANG` + `nota_fisik_catatan` & Ringkasan `hilang_count` (baris 325–365)

```html
325:           <td>
326:             <strong>{{ row.vendor_nama or '-' }}</strong>
327:             {% if row.keterangan %}<div style="font-size: 6.8pt; color: #475569;">{{ row.keterangan }}</div>{% endif %}
328:             {% if row.nota_fisik_status == 'HILANG' and row.nota_fisik_catatan %}
329:               <div style="font-size: 6.5pt; color: #b91c1c; margin-top: 0.3mm;"><strong>Catatan Hilang:</strong> {{ row.nota_fisik_catatan }}</div>
330:             {% endif %}
331:           </td>
332:           <td>{{ row.cost_center or '-' }}</td>
333:           <td class="align-right"><strong>{{ row.total_sen|format_sen }}</strong></td>
334:           <!-- KOLOM CHECKBOX SIMPEL TANPA 2 HALAMAN -->
335:           <td class="align-center chk-cell">
336:             {% if row.nota_fisik_status == 'ADA' %}
337:               <span class="chk-ada" title="Fisik sudah lengkap">&#9745;</span>
338:             {% elif row.nota_fisik_status == 'HILANG' %}
339:               <span class="chk-hilang" title="{{ row.nota_fisik_catatan or 'Nota fisik dinyatakan hilang' }}">HILANG</span>
340:             {% else %}
341:               <span class="chk-belum" title="Centang manual saat fisik diklip">&#9744;</span>
342:             {% endif %}
343:           </td>
344:         </tr>
345:         {% endif %}
346:       {% else %}
347:       <tr>
348:         <td colspan="8" class="align-center">Tidak ada transaksi yang dipilih</td>
349:       </tr>
350:       {% endfor %}
351: 
352:       <!-- BARIS TOTAL AKHIR (HANYA MENGHITUNG TRANSAKSI AKTIF, VOID = 0) -->
353:       <tr class="rekap-total-row">
354:         <td colspan="6" class="align-right">
355:           TOTAL REKAP ({{ active_count }} Nota Sah{% if void_count > 0 %}, {{ void_count }} Nomor VOID{% endif %}) :
356:         </td>
357:         <td class="align-right" style="color: #0f172a; font-size: 8.5pt;">
358:           Rp {{ total_aktif_sen|format_sen }}
359:         </td>
360:         <td class="align-center" style="font-size: 7pt; font-weight: 700; color: #1e3a8a;">
361:           {{ ada_count }}/{{ active_count }} Ada
362:           {% if hilang_count|default(0) > 0 %}
363:             <div style="font-size: 6.5pt; color: #b91c1c; font-weight: 800;">{{ hilang_count }} Hilang</div>
364:           {% endif %}
365:         </td>
```
