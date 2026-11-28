# MANUAL BOOK TEKNIS — BAB C-17: BLOK SYS & MIG (SISTEM, KEAMANAN, MIGRASI)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18 | 80 endpoint
*Sumber: `routes/settings_api.py` (21, FROZEN setup-node), `admin_routes.py` (20), `auth_api.py` (9), `branches_api.py` (4), `misc_api.py` (5), `health_api.py` (3), `import_routes.py` (13), `annual_closing_routes.py` (7), `core/numbering.py`, `core/permissions.py`, `core/auth.py`, `migrations/runner.py`.*

## C-17.1 — auth_api (9 EP, di luar guard get_current_user by design)
`GET app-status`, `POST bootstrap`, `POST login`, `POST override-admin`,
`POST refresh-token`, `POST heartbeat`, `GET me`, `POST logout`,
`POST change-password`. Session table + lockout + device binding (DBV-84).
Login menolak username `TPL:` (pseudo-user) tanpa menyentuh counter lockout.

## C-17.2 — settings_api (21 EP, module `settings`)
`GET/PUT /api/settings`; **FROZEN**: `POST /api/setup-node` (identitas node,
±baris 114–180); `GET /api/numbering-rules`, `GET /api/numbering/defaults`,
`PUT /api/numbering-rules/{entity_name}`, `POST /api/numbering-rules/bulk-reset`;
pajak dasar: `GET /api/tax-base/ptkp`, `PUT ptkp/{kode}`, `GET brackets`,
`PUT brackets/{tier}`; `GET/POST settings/db-config`, `GET settings/db-info`,
`GET settings/browse`, `POST settings/ensure-folder`,
`GET settings/payment-methods`; `GET /api/module-registry`,
`PUT module-registry/{module_key}`; `GET/POST settings/ui`.

## C-17.3 — admin_routes (20 EP, module `admin`)
`GET next-number`; template/impor/ekspor COA (`template-coa`, `import-coa`,
`export-coa`); saldo awal massal (`template/import/export-saldo-awal`);
`GET status`; `GET db-audit/data`, `GET db-audit/download`,
`POST db-audit/apply-patch` (destruktif — dijaga reserved-role);
users: `GET /users`, `POST /users`, `PUT /users/{user_id}`,
`POST /users/{user_id}/reset-password`; role template:
`GET /templates`, `POST /templates`, `PUT /templates/{name}/matrix`,
`PUT /templates/{name}/rename`, `DELETE /templates/{name}`.
Guard ganda: `require_module('admin')` (router) + `_require_reserved_role`
(handler; reserved = owner/admin, `core/permissions.py`).

## C-17.4 — branches / misc / health / import / annual closing
- `branches_api` (4): CRUD cabang — `SYS-03` (ID 5 digit, kode, nama, kota, telp, status).
- `misc_api` (5): `POST /api/log/client` (telemetri, di-guard), `GET ping`,
  `GET version` (SAI version-check, anti-cache), `GET /api/backup`
  (role check `admin` saja — BUG-01; file menumpuk — BUG-02; copy DB hidup — BUG-03;
  `datetime.now()` — OBS-T4), `GET /api/seed-manifest` (tanpa guard — LOW-01).
- `health_api` (3): liveness/readiness, tanpa guard (wajar).
- `import_routes` (13): template/impor/ekspor karyawan, tukang, TER;
  `export-coa`, `export-bulk`, `export-sync` (GET terbuka utk ter-autentikasi),
  `POST import-sync` (wajib izin tulis `admin` — catatan P3).
- `annual_closing_routes` (7, prefix `/api/annual-closing`): `GET ""`, `GET "/"`,
  `GET /{fiscal_year}`, `POST /request` (`annual_closing_request`),
  `POST /{fiscal_year}/approve` (`annual_closing_approve`),
  `POST /{fiscal_year}/reopen-request` (`annual_reopen_request`),
  `POST /{fiscal_year}/reopen-approve` (`annual_reopen_approve`) —
  tutup buku tahunan `CLS-###` (tabel `annual_closings`).

## C-17.5 — core/numbering.py (mesin penomoran, FULL FROZEN)
`generate_kode` (atomic UPDATE + scan 50 baris), `get_next_preview` (tanpa
increment), `get_all_rules`, `get_valid_entities`, `validate_kode_format`
(relaksasi prefix), `_get_db_max_seq`. Sumber seed tunggal:
`config/numbering_defaults.json` → `migrations/runner._seed_numbering_rules`
(`INSERT OR IGNORE`). Aturan emas 4 poin di header file.

## C-17.6 — core/permissions.py (role template)
Konstanta: `TEMPLATE_PREFIX='TPL:'`, `RESERVED_ROLES={'owner','admin'}`
(case-sensitive), `LOCKED_TEMPLATE='Owner'`, 6 FLAGS + `FLAG_FOR_METHOD`
(POST→create, PUT/PATCH→edit, DELETE→delete). Fungsi:
`template_username`, `is_reserved_role`, `get_actionable_module_keys`
(dari GL_ROUTERS, bukan module_registry), `load_template_matrix`,
`get_effective_matrix` (reserved → `'*'`), `matrix_is_subset`,
+ validasi/delegasi di admin_routes. Kunci kasus: inventori = `M-146`
(OBS-T1); kas kecil menempel `kasbon` (OBS-T2); master data menempel
`admin` (OBS-T3).

## C-17.7 — migrations/runner.py (Single Foundation)
Blueprint penuh (CREATE only; tanpa ALTER/patching — kontrak MASTER_INDEX),
`schema_version = 84` (DBV-84), `_assert_schema_compatible` menolak DB dengan
versi ≠ 84. Seed: users, module_registry, numbering_rules (dari JSON),
role templates (`role_templates_seeded` flag), branches. DB terenkripsi
SQLCipher (`PRAGMA key` + `cipher_version` check di db_adapter).

## C-17.8 — Diagram alur sistem
```
auth_api (login/refresh/heartbeat) ─► sessions ─► get_current_user
require_module / require_permission ◄─ user_permissions ◄─ TPL templates (admin_routes)
settings_api ─► settings + numbering_rules + module_registry
admin_routes ─► users + templates + import/export + db-audit
annual_closing ─► annual_closings (CLS) ─► period lock tahunan
```
