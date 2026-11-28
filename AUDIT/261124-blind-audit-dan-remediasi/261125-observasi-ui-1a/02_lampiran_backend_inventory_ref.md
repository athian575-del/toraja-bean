# Lampiran 02 — Referensi Endpoint Inventori, Master Pendukung, & Skema DDL

Berkas ini memuat bukti output pencarian endpoint valuasi/WA (`Langkah 1.5`), endpoint `routes/inventory_api.py` & `routes/project_api.py` yang relevan sebagai sumber dropdown/riwayat/guard void, serta `CREATE TABLE` fisik dari `migrations/runner.py`.

---

## 1. Hasil `Select-String` Pencarian Router & Valuasi (`Langkah 1.2` & `Langkah 1.5`)

Perintah pencarian pendaftaran router:
```powershell
Get-ChildItem -File -Filter "*.py" | Select-String -Pattern "inventory_return"
Get-ChildItem -Directory | Where-Object { $_.Name -notmatch '^\.|^tests$|^_seed_data$|^backup|^node_modules|^frontend-v2|^__pycache__' } | ForEach-Object { Get-ChildItem $_.FullName -Recurse -File -Filter "*.py" | Select-String -Pattern "inventory_return" }
```

Output eksak kecocokan berkas produksi:
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:1: # routes/inventory_return_api.py — WS-7: Project Material Return-to-Stock
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:42: router = APIRouter(prefix="/api", tags=["inventory_return"])
C:\Users\athia\Documents\00CEPLOK 1\routes\__init__.py:47: from .inventory_return_api import router as inventory_return_router  # WS-7
C:\Users\athia\Documents\00CEPLOK 1\routes\__init__.py:100:     (inventory_return_router, "M-146"),  # WS-7 project material return
C:\Users\athia\Documents\00CEPLOK 1\routes\__init__.py:377:     _attach_get_guard(inventory_return_router, Depends(require_module_view("M-146")))
```

Perintah pencarian endpoint valuasi/WA/harga OUT:
```powershell
Select-String -Path "routes\inventory_api.py","routes\inventory_return_api.py" -Pattern "@router\.|get_valuation_unit_cost_sen|harga_beli_wa|inv_valuation_balances|last_out"
```

Output mentah:
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:38:     reverse_movement_value, get_valuation_unit_cost_sen, get_branch_valuation,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:75: @router.get("/categories")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:103: @router.post("/categories")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:139: @router.get("/categories/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:147: @router.put("/categories/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:196:                     OR EXISTS (SELECT 1 FROM inv_valuation_balances vb 
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:234: @router.delete("/categories/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:266: @router.get("/locations")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:273: @router.post("/locations")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:304: @router.get("/locations/{id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:312: @router.put("/locations/{id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:352: @router.delete("/locations/{id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:384:     harga_beli_wa: Decimal | None = None
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:387:     # [FIX-AUDIT] Negative Money Exploit: harga_beli_wa tidak boleh negatif
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:388:     @field_validator('harga_beli_wa')
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:390:     def harga_beli_wa_must_be_non_negative(cls, v):
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:392:             raise ValueError('harga_beli_wa tidak boleh bernilai negatif')
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:408: @router.get("/items")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:438:         r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:442: @router.post("/items")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:452:     harga  = to_sen(body.harga_beli_wa)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:501:                 "(kode, nama, category_kode, satuan, merek, model, warna, ukuran, spesifikasi, barcode, jenis, harga_beli_wa, is_active, created_by, branch_id) "
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:515: @router.get("/items/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:542:     r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:547: @router.put("/items/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:557:     harga    = to_sen(body.harga_beli_wa)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:609:                 SELECT 1 FROM inv_valuation_balances 
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:648:             "SET nama=?, category_kode=?, satuan=?, merek=?, model=?, warna=?, ukuran=?, spesifikasi=?, barcode=?, jenis=?, harga_beli_wa=?, "
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:661: @router.delete("/items/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:691:             "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode = ? AND (qty_on_hand != 0 OR inventory_value_sen != 0) LIMIT 1", 
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:731: @router.get("/lots")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:740: @router.post("/lots")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:769: @router.get("/lots/{id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:780: @router.put("/lots/{id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:818: @router.get("/stock")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:829:             LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:843:             # Display average dari valuasi (bukan harga_beli_wa) — legacy field tidak menjadi sumber angka.
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:861:                 "harga_beli_wa": str(from_sen(display_wa)),
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:868: @router.get("/stock/{item_kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:880:             LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:934:             "harga_beli_wa": str(from_sen(display_wa)),
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1024: @router.get("/movements")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1051: @router.get("/movements/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1080: @router.post("/movements")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1153:                     "SELECT id, kode, nama, category_kode, harga_beli_wa, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1505:     # Ghost Movement berpasangan tidak pernah menyentuh inv_valuation_balances.
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1612: @router.post("/movements/{kode}/void")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1656: @router.get("/stocktakes")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1673: @router.get("/stocktakes/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1688: @router.post("/stocktakes")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1744:             harga_wa_sen = get_valuation_unit_cost_sen(c, ln.inv_item_kode, branch_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1757: @router.put("/stocktakes/{kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1827:             harga_wa_sen = get_valuation_unit_cost_sen(c, ln.inv_item_kode, branch_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2012: @router.post("/stocktakes/{kode}/post")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2036: @router.get("/valuation/reconcile")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2038:     """Memverifikasi keselarasan inv_valuation_balances dengan inv_stock_balances."""
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2061: @router.post("/stocktakes/{kode}/void")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2165: @router.get("/template-stocktake")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2234: @router.post("/import-stocktake")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2342:                 harga_wa_sen = get_valuation_unit_cost_sen(c, ln["inv_item_kode"], branch_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:5: # Valuation basis: WA cabang aktif (inv_valuation_balances) -> fallback OUT POSTED terakhir -> override berpagar PSAK 14.
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:37:     get_valuation_unit_cost_sen,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:98: @router.post("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:109:       4. apply_receipt → inv_valuation_balances (WA diperbarui)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:168:             ref_cost_sen: int = int(get_valuation_unit_cost_sen(c, item["kode"], branch_id) or 0)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:173:                 last_out = row(c.execute(
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:190:                 if last_out:
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:191:                     ref_cost_sen = int(last_out["harga_satuan"] or 0)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:365: @router.post("/inventory/project-returns/{mv_kode}/void")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:486: @router.get("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:542: @router.get("/inventory/project-returns/{mv_kode}")
```

---

## 2. `routes/inventory_api.py` — Endpoint Lokasi, Item, Stok/Valuasi, Mutasi, & Guard Void

### `GET /inv/locations` (Baris 266–271)

```python
 266: @router.get("/locations")
 267: def get_locations(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
 268:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
 269:     with db() as c:
 270:         res = c.execute("SELECT * FROM inv_locations ORDER BY kode LIMIT ? OFFSET ?", (limit, offset)).fetchall()
 271:         return rows(res)
```

### `GET /inv/items` (Baris 408–439)

```python
 408: @router.get("/items")
 409: def list_items(
 410:     q: str = Query("", max_length=100),
 411:     limit: int = Query(1000, ge=1, le=1000),
 412:     location_kode: Optional[str] = Query(None, max_length=100),
 413: ):
 414:     with db() as c:
 415:         branch_id = get_current_branch_id(c)
 416:         search = f"%{q.strip()}%"
 417:         loc_clean = (location_kode or "").strip()
 418:         if loc_clean:
 419:             c.execute("""
 420:                 SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
 421:                 FROM inv_items i 
 422:                 LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? AND s.location_kode = ?
 423:                 WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
 424:                 GROUP BY i.kode 
 425:                 ORDER BY i.kode LIMIT ?
 426:             """, (branch_id, loc_clean, q.strip(), search, search, limit))
 427:         else:
 428:             c.execute("""
 429:                 SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
 430:                 FROM inv_items i 
 431:                 LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? 
 432:                 WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
 433:                 GROUP BY i.kode 
 434:                 ORDER BY i.kode LIMIT ?
 435:             """, (branch_id, q.strip(), search, search, limit))
 436:         result = rows(c.fetchall())
 437:     for r in result:
 438:         r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
 439:     return result
```

### `GET /inv/stock` dan `GET /inv/stock/{item_kode}` (Baris 818–937)

```python
 818: @router.get("/stock")
 819: def get_stock_summary():
 820:     with db() as c:
 821:         branch_id = get_current_branch_id(c)
 822:         items = c.execute("""
 823:             SELECT i.kode AS item_kode, i.kode, i.nama, i.satuan, i.merek, i.model, i.warna, i.ukuran, i.spesifikasi, 
 824:                    COALESCE(SUM(s.stok_qty), 0) as stok_qty,
 825:                    COALESCE(v.inventory_value_sen, 0) AS inventory_value_sen,
 826:                    COALESCE(v.qty_on_hand, 0) AS val_qty_on_hand
 827:             FROM inv_items i 
 828:             LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
 829:             LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
 830:             WHERE i.is_active = 1 
 831:             GROUP BY i.kode
 832:             ORDER BY i.kode ASC
 833:         """, (branch_id, branch_id)).fetchall()
 834:         
 835:         result = []
 836:         for item in rows(items):
 837:             qty = item["stok_qty"] if item["stok_qty"] is not None else 0.0
 838:             if qty == int(qty):
 839:                 qty = int(qty)
 840:                 
 841:             total_value_sen = int(item["inventory_value_sen"] or 0)
 842:             val_qty = item["val_qty_on_hand"] or 0
 843:             # Display average dari valuasi (bukan harga_beli_wa) — legacy field tidak menjadi sumber angka.
 844:             display_wa = 0
 845:             if val_qty and float(val_qty) > 0:
 846:                 display_wa = int((Decimal(total_value_sen) / Decimal(str(val_qty))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
 847:             stok_min = 0.0 # stok_min was removed from dbv-59, keeping logic backward compatible
 848:                 
 849:             result.append({
 850:                 "item_kode": item["item_kode"],
 851:                 "kode": item["kode"],
 852:                 "nama": item["nama"],
 853:                 "satuan": item["satuan"],
 854:                 "merek": item["merek"],
 855:                 "model": item["model"],
 856:                 "warna": item["warna"],
 857:                 "ukuran": item["ukuran"],
 858:                 "spesifikasi": item["spesifikasi"],
 859:                 "stok_qty": qty,
 860:                 "stok_min": stok_min,
 861:                 "harga_beli_wa": str(from_sen(display_wa)),
 862:                 "total_value": str(from_sen(total_value_sen)),
 863:                 "warning": qty <= stok_min
 864:             })
 865:         return result
 866: 
 867: 
 868: @router.get("/stock/{item_kode}")
 869: def get_stock_detail(item_kode: str):
 870:     with db() as c:
 871:         branch_id = get_current_branch_id(c)
 872:         item_row = c.execute("""
 873:             SELECT i.kode AS item_kode, i.kode, i.nama, i.satuan, i.merek, i.model, i.warna, i.ukuran, i.spesifikasi, 
 874:                    COALESCE(SUM(s.stok_qty), 0) as stok_qty,
 875:                    COALESCE(v.inventory_value_sen, 0) AS inventory_value_sen,
 876:                    COALESCE(v.qty_on_hand, 0) AS val_qty_on_hand,
 877:                    i.is_active as aktif 
 878:             FROM inv_items i
 879:             LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
 880:             LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
 881:             WHERE i.kode = ?
 882:             GROUP BY i.kode
 883:         """, (branch_id, branch_id, item_kode)).fetchone()
 884:         
 885:         if not item_row:
 886:             raise HTTPException(status_code=404, detail="Item tidak ditemukan")
 887:             
 888:         item = row(item_row)
 889:         if item["aktif"] == 0:
 890:             raise HTTPException(status_code=404, detail="Item tidak aktif")
 891:             
 892:         lots_rows = c.execute(
 893:             "SELECT id AS lot_id, no_lot, expired_date, qty_sisa "
 894:             "FROM inv_lots "
 895:             "WHERE inv_item_kode = ? AND qty_sisa > 0 AND branch_id = ? "
 896:             "ORDER BY CASE WHEN expired_date IS NULL OR expired_date = '' THEN 1 ELSE 0 END, expired_date ASC",
 897:             (item["kode"], branch_id)
 898:         ).fetchall()
 899:         
 900:         lots = []
 901:         for l in rows(lots_rows):
 902:             qty_sisa = l["qty_sisa"]
 903:             if qty_sisa == int(qty_sisa):
 904:                 qty_sisa = int(qty_sisa)
 905:                 
 906:             lots.append({
 907:                 "lot_id": l["lot_id"],
 908:                 "no_lot": l["no_lot"],
 909:                 "expired_date": l["expired_date"] if l["expired_date"] else None,
 910:                 "qty_sisa": qty_sisa
 911:             })
 912:             
 913:         qty = item["stok_qty"] if item["stok_qty"] is not None else 0.0
 914:         if qty == int(qty):
 915:             qty = int(qty)
 916:             
 917:         total_value_sen = int(item["inventory_value_sen"] or 0)
 918:         val_qty = item["val_qty_on_hand"] or 0
 919:         display_wa = 0
 920:         if val_qty and float(val_qty) > 0:
 921:             display_wa = int((Decimal(total_value_sen) / Decimal(str(val_qty))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
 922:             
 923:         return {
 924:             "item_kode": item["item_kode"],
 925:             "kode": item["kode"],
 926:             "nama": item["nama"],
 927:             "satuan": item["satuan"],
 928:             "merek": item["merek"],
 929:             "model": item["model"],
 930:             "warna": item["warna"],
 931:             "ukuran": item["ukuran"],
 932:             "spesifikasi": item["spesifikasi"],
 933:             "stok_qty": qty,
 934:             "harga_beli_wa": str(from_sen(display_wa)),
 935:             "total_value": str(from_sen(total_value_sen)),
 936:             "lots": lots
 937:         }
```

### `GET /inv/movements`, `GET /inv/movements/{kode}`, & Guard Void `RETURN-*` (Baris 1024–1077, 1403–1435)

```python
1024: @router.get("/movements")
1025: def list_movements(
1026:     from_: str = Query(None, alias="from"),
1027:     to:    str = Query(None),
1028:     jenis: str = Query(None),
1029: ):
1030:     with db() as c:
1031:         branch_id = get_current_branch_id(c)
1032:         sql = (
1033:             "SELECT kode, tgl_transaksi, jenis, location_kode, "
1034:             "cost_center, keterangan, status, ref_dokumen "
1035:             "FROM inv_movements WHERE branch_id = ?"
1036:         )
1037:         params: list = [branch_id]
1038:         if from_:
1039:             sql += " AND tgl_transaksi >= ?"
1040:             params.append(from_)
1041:         if to:
1042:             sql += " AND tgl_transaksi <= ?"
1043:             params.append(to)
1044:         if jenis:
1045:             sql += " AND jenis = ?"
1046:             params.append(jenis)
1047:         sql += " ORDER BY tgl_transaksi DESC, created_at DESC LIMIT 500"
1048:         return rows(c.execute(sql, params).fetchall())
1049: 
1050: 
1051: @router.get("/movements/{kode}")
1052: def get_movement(
1053:     kode: str,
1054: ):
1055:     with db() as c:
1056:         branch_id = get_current_branch_id(c)
1057:         mv = row(c.execute(
1058:             "SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (kode, branch_id)
1059:         ).fetchone())
1060:         if not mv:
1061:             raise HTTPException(404, "Movement tidak ditemukan")
1062:         raw_lines = rows(c.execute(
1063:             "SELECT ml.id, ml.inv_item_kode, ml.lot_id, ml.qty, "
1064:             "ml.harga_satuan, ml.total, ml.keterangan, "
1065:             "ii.nama AS item_nama, il.no_lot "
1066:             "FROM inv_movement_lines ml "
1067:             "LEFT JOIN inv_items ii ON ii.kode = ml.inv_item_kode "
1068:             "LEFT JOIN inv_lots il  ON il.id = ml.lot_id "
1069:             "WHERE ml.header_kode = ? AND ml.branch_id = ?",
1070:             (kode, branch_id),
1071:         ).fetchall())
1072:         # [FIX-AUDIT] 100x Multiplier Bug: konversi harga_satuan & total dari sen ke Rupiah
1073:         for ln in raw_lines:
1074:             ln["harga_satuan"] = str(from_sen(ln["harga_satuan"] or 0))
1075:             ln["total"]        = str(from_sen(ln["total"] or 0))
1076:         mv["lines"] = raw_lines
1077:         return mv
```

```python
1403: def _void_movement_core(
1404:     c,
1405:     movement_kode: str,
1406:     void_reason: str,
1407:     branch_id: int,
1408:     void_by: str = 'system',
1409:     allow_source_cascade: bool = False,
1410: ) -> None:
1411:     now = get_current_time_str()
1412:     c.lock_transaction_key(f"inv-movement:{movement_kode}")
1413: 
1414:     c.execute("SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (movement_kode, branch_id))
1415:     mv = row(c.fetchone())
1416:     if not mv:
1417:         raise HTTPException(status_code=404, detail="Movement tidak ditemukan")
1418: 
1419:     if not allow_source_cascade and mv.get("ref_dokumen"):
1420:         ref = str(mv["ref_dokumen"]).strip()
1421:         st_row = c.execute(
1422:             "SELECT kode FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
1423:             (ref, branch_id),
1424:         ).fetchone()
1425:         if st_row:
1426:             raise HTTPException(
1427:                 status_code=409,
1428:                 detail=f"Movement ini dihasilkan oleh Stock Opname '{ref}'. Lakukan pembatalan melalui modul Stock Opname.",
1429:             )
1430:         if ref == f"RETURN-{mv['kode']}" or ref.startswith("RETURN-"):
1431:             raise HTTPException(
1432:                 status_code=409,
1433:                 detail=f"Movement ini dihasilkan oleh Pengembalian Material Proyek '{ref}'. Lakukan pembatalan melalui modul Pengembalian Material Proyek.",
1434:             )
```

---

## 3. `routes/project_api.py` — `GET /api/cost-centers` (Baris 27–42)

```python
  27: router = APIRouter(prefix="/api", tags=["project"])
  28: 
  29: class CCStatusBody(BaseModel):
  30:     status: str  # Standardized to 'Aktif' / 'Non-Aktif'
  31: 
  32: # ── Cost Centers ──────────────────────────────────────────────────────────────
  33: 
  34: @router.get("/cost-centers")
  35: def get_cc(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
  36:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
  37:     with db() as c:
  38:         ccs = rows(c.execute("SELECT * FROM cost_centers WHERE is_active=1 ORDER BY kode LIMIT ? OFFSET ?", (limit, offset)).fetchall())
  39:         for cc in ccs:
  40:             if 'nilai_kontrak' in cc:
  41:                 cc['nilai_kontrak'] = float(from_sen(cc['nilai_kontrak']))
  42:         return ccs
```

---

## 4. `migrations/runner.py` — DDL Tabel Terkait (Read-Only Cross-Check)

### `cost_centers` (Baris 451–474)
```sql
 451:     CREATE TABLE IF NOT EXISTS cost_centers (
 452:         kode          TEXT PRIMARY KEY NOT NULL,
 453:         nama          TEXT NOT NULL,
 454:         keterangan    TEXT DEFAULT '',
 455:         status        TEXT DEFAULT 'Aktif',
 456:         tgl_mulai     TEXT DEFAULT '',
 457:         tgl_selesai   TEXT DEFAULT '',
 458:         nilai_kontrak INTEGER DEFAULT 0,
 459:         tipe          TEXT DEFAULT '',
 460:         customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
 461:         lokasi        TEXT DEFAULT '',
 462:         no_ref_eksternal  TEXT DEFAULT '',
 463:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
 464:         created_by    TEXT DEFAULT 'system',
 465:         updated_at    TEXT DEFAULT NULL,
 466:         updated_by    TEXT DEFAULT NULL,
 467:         version       INTEGER NOT NULL DEFAULT 1,
 468:         is_active     INTEGER DEFAULT 1,
 469:         anchor_1      TEXT DEFAULT NULL,
 470:         anchor_2      TEXT DEFAULT NULL,
 471:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
 472:         link_01       TEXT DEFAULT NULL,
 473:         link_02       TEXT DEFAULT NULL
 474:     );
```

### `inv_locations`, `inv_items`, `inv_movements`, `inv_movement_lines`, `inv_valuation_balances` (Baris 2151–2291)
```sql
2151:         CREATE TABLE IF NOT EXISTS inv_locations (
2152:             id           INTEGER PRIMARY KEY AUTOINCREMENT,
2153:             kode         TEXT    NOT NULL UNIQUE,
2154:             nama         TEXT    NOT NULL,
2155:             jenis_lokasi TEXT    DEFAULT 'GUDANG_UTAMA',
2156:             keterangan   TEXT,
2157:             is_active    INTEGER NOT NULL DEFAULT 1,
2158:             version      INTEGER NOT NULL DEFAULT 1,
2159:             created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
2160:             created_by   TEXT    DEFAULT 'system',
2161:             updated_at   TEXT,
2162:             updated_by   TEXT    DEFAULT NULL,
2163:             branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2164:             link_01      TEXT DEFAULT NULL,
2165:             link_02 TEXT DEFAULT NULL
2166:         );
2167: 
2168:         CREATE TABLE IF NOT EXISTS inv_items (
2169:             id           INTEGER PRIMARY KEY AUTOINCREMENT,
2170:             kode         TEXT    NOT NULL UNIQUE,
2171:             nama         TEXT    NOT NULL,
2172:             barcode      TEXT    DEFAULT '',
2173:             merek        TEXT    DEFAULT '',
2174:             model        TEXT    DEFAULT '',
2175:             warna        TEXT    DEFAULT '',
2176:             ukuran       TEXT    DEFAULT '',
2177:             spesifikasi  TEXT    DEFAULT '{}',
2178:             jenis        TEXT    DEFAULT 'FISIK' CHECK (jenis IN ('FISIK','JASA','RAKITAN')),
2179:             category_kode TEXT   REFERENCES inv_categories(kode),
2180:             satuan       TEXT    NOT NULL,
2181:             harga_beli_wa INTEGER NOT NULL DEFAULT 0 CHECK (harga_beli_wa >= 0),
2182:             is_active    INTEGER NOT NULL DEFAULT 1,
2183:             version      INTEGER NOT NULL DEFAULT 1,
2184:             created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
2185:             created_by   TEXT    DEFAULT 'system',
2186:             updated_at   TEXT,
2187:             updated_by   TEXT    DEFAULT NULL,
2188:             branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2189:             link_01      TEXT DEFAULT NULL,
2190:             link_02 TEXT DEFAULT NULL
2191:         );
```

```sql
2211:         CREATE TABLE IF NOT EXISTS inv_movements (
2212:             kode          TEXT PRIMARY KEY NOT NULL,
2213:             tgl_transaksi TEXT    NOT NULL,
2214:             jenis         TEXT    NOT NULL,
2215:             ref_dokumen   TEXT,
2216:             status        TEXT    NOT NULL DEFAULT 'POSTED',
2217:             cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
2218:             keterangan    TEXT,
2219:             void_reason   TEXT,
2220:             void_at       TEXT,
2221:             void_by       TEXT,
2222:             created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
2223:             created_by    TEXT    NOT NULL DEFAULT 'system',
2224:             is_synced     INTEGER NOT NULL DEFAULT 0,
2225:             synced_at     TEXT    DEFAULT NULL,
2226:             updated_at    TEXT    DEFAULT NULL,
2227:             updated_by    TEXT    DEFAULT NULL,
2228:             version       INTEGER NOT NULL DEFAULT 1,
2229:             is_active     INTEGER DEFAULT 1,
2230:             anchor_1      TEXT DEFAULT NULL,
2231:             anchor_2      TEXT DEFAULT NULL,
2232:             branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2233:             link_01       TEXT DEFAULT NULL,
2234:             location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
2235:             link_02       TEXT DEFAULT NULL,
2236:         print_count INTEGER DEFAULT 0,
2237:         last_printed_at TEXT DEFAULT ''
2238:         );
2239: 
2240:         CREATE TABLE IF NOT EXISTS inv_movement_lines (
2241:             header_kode  TEXT NOT NULL REFERENCES inv_movements(kode) ON DELETE CASCADE,
2242:             id           INTEGER NOT NULL,
2243:             inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
2244:             lot_id       INTEGER REFERENCES inv_lots(id),
2245:             qty          REAL    NOT NULL,
2246:             harga_satuan INTEGER NOT NULL DEFAULT 0,
2247:             total        INTEGER NOT NULL DEFAULT 0,
2248:             keterangan   TEXT,
2249:             rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
2250:             rab_ref_meta  TEXT DEFAULT '',
2251:             branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2252:             link_01      TEXT DEFAULT NULL,
2253:             location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
2254:             link_02 TEXT DEFAULT NULL,
2255:             PRIMARY KEY (header_kode, id)
2256:         );
```

```sql
2276:         CREATE TABLE IF NOT EXISTS inv_valuation_balances (
2277:             inv_item_kode        TEXT NOT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
2278:             branch_id            INTEGER NOT NULL REFERENCES branches(branch_id),
2279:             qty_on_hand          REAL NOT NULL DEFAULT 0 CHECK (qty_on_hand >= 0),
2280:             inventory_value_sen  INTEGER NOT NULL DEFAULT 0 CHECK (inventory_value_sen >= 0),
2281:             version              INTEGER NOT NULL DEFAULT 1,
2282:             created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
2283:             created_by           TEXT DEFAULT 'system',
2284:             updated_at           TEXT DEFAULT NULL,
2285:             updated_by           TEXT DEFAULT NULL,
2286:             anchor_1             TEXT DEFAULT NULL,
2287:             anchor_2             TEXT DEFAULT NULL,
2288:             link_01              TEXT DEFAULT NULL,
2289:             link_02              TEXT DEFAULT NULL,
2290:             PRIMARY KEY (inv_item_kode, branch_id)
2291:         );
```
