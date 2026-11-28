# Lampiran Bukti Mentah — Audit Radius P2P Tahap 03B

Lampiran ini memuat bukti mentah utuh (tanpa pemotongan `...`) untuk mendukung laporan utama [03B_integrasi_stok_proyek_rab_dan_aset.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_p2p_radius/03B_integrasi_stok_proyek_rab_dan_aset.md).

---

## Lampiran A — Gerbang Keselamatan Pra-Audit (Langkah 1)

### A.1. Pemeriksaan Proses Aktif, SHA256 Baseline DB Production, dan `git status` Awal

Perintah yang dijalankan pada awal investigasi:
- Cek proses aktif (`uvicorn` / `main.py` / `vite` / `node` / `python`)
- `Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db"`
- `git status`
- Pemeriksaan keberadaan berkas target utama & `graphify-out\graph.json`

Output mentah utuh (`steps/2/output.txt`, baris 1–926):

```text
Created At: 2026-11-24T13:04:48+07:00
Completed At: 2026-11-24T13:04:51+07:00
Command exited with code 0.

Command output:
=== PROCESSES ===

ProcessName    Id Path                                                                                                 
-----------    -- ----                                                                                                 
node        20332 C:\Program Files\nodejs\node.exe                                                                     
node        20352 C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9...
node        24708 C:\Program Files\nodejs\node.exe                                                                     
python       1008 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    
python       1736 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    


=== SHA256 ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



=== GIT STATUS ===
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
On branch feature/pkp-declaration-dp-report
Your branch is up to date with 'origin/feature/pkp-declaration-dp-report'.

Changes not staged for commit:
  (use "git add/rm <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   Build-Server.ps1
	modified:   FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md
	modified:   FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md
	modified:   FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md
	modified:   MASTER_INDEX.txt
	deleted:    PIXELARTZEN - Copy/01_BUKA_ZEN_LOUNGE.bat
	deleted:    PIXELARTZEN - Copy/BRIEF_GEMINI_FLASH_PIXELART_MODERN.md
	deleted:    PIXELARTZEN - Copy/CHANGELOG.md
	deleted:    PIXELARTZEN - Copy/CHARACTER_SPRITE_PROMPTS.md
	deleted:    PIXELARTZEN - Copy/DESIGN_PROMPT.md
	deleted:    PIXELARTZEN - Copy/GUARDRAIL_KUALITAS_ANIMASI.md
	deleted:    PIXELARTZEN - Copy/IMAGE/Gemini_Generated_Image_fmkpwofmkpwofmkp.jpg
	deleted:    PIXELARTZEN - Copy/IMAGE/Isometric Pixel Art Tea House.png
	deleted:    PIXELARTZEN - Copy/MASTER_ZEN_ARCHITECTURE.md
	deleted:    PIXELARTZEN - Copy/PIXELARTZEN_AUDIT.md
	deleted:    PIXELARTZEN - Copy/PROJECT_STATE_BRIEF.md
	deleted:    PIXELARTZEN - Copy/PROMPT/zenbar versi 1.txt
	deleted:    PIXELARTZEN - Copy/README.md
	deleted:    PIXELARTZEN - Copy/RULES.md
	deleted:    PIXELARTZEN - Copy/SIGNOFF/2026-11-05_Kalibrasi_Kursi_Bonsai_Hover_Tooltip_Burung_Pagi_Dan_Navigasi_TopBar.md
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_ghost_maiden_live.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_hover_tooltip.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_hud_ghost_toggle.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_morning_birds.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_preview_ghost_maiden.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_sleep_ghost.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_sleep_ghost_hover.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_topbar_drawer.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/crop_topbar_ghost_btn.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/preview_ghost_maiden_lounge.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_bonsai_table2.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_dining_table1.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_ghost_maiden_live.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_hover_tooltip.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_morning_birds.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_sleep_ghost_floating.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_sleep_ghost_hover.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_tatami.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verified_topbar_drawer.png
	deleted:    PIXELARTZEN - Copy/SIGNOFF/assets/verify_day_full.png
	deleted:    PIXELARTZEN - Copy/assets/ghost_maiden_ethereal.png
	deleted:    PIXELARTZEN - Copy/assets/japandi_zen_16_10.jpg
	deleted:    PIXELARTZEN - Copy/assets/japandi_zen_16_10.png
	deleted:    PIXELARTZEN - Copy/assets/japandi_zen_2k.jpg
	deleted:    PIXELARTZEN - Copy/assets/japandi_zen_2k.png
	deleted:    PIXELARTZEN - Copy/assets/japandi_zen_fhd.jpg
	deleted:    PIXELARTZEN - Copy/assets/japandi_zen_fhd.png
	deleted:    PIXELARTZEN - Copy/assets/teahouse_diorama.jpg
	deleted:    PIXELARTZEN - Copy/assets/teahouse_diorama.png
	deleted:    PIXELARTZEN - Copy/assets/zen_sanctuary_2k_16_9.jpg
	deleted:    PIXELARTZEN - Copy/assets/zen_sanctuary_2k_16_9.png
	deleted:    PIXELARTZEN - Copy/frontend/css/style.css
	deleted:    PIXELARTZEN - Copy/frontend/index.html
	deleted:    PIXELARTZEN - Copy/frontend/js/actors.js
	deleted:    PIXELARTZEN - Copy/frontend/js/furniture.js
	deleted:    PIXELARTZEN - Copy/frontend/js/lighting.js
	deleted:    PIXELARTZEN - Copy/frontend/js/machines.js
	deleted:    PIXELARTZEN - Copy/frontend/js/main.js
	deleted:    PIXELARTZEN - Copy/frontend/js/pomodoro.js
	deleted:    PIXELARTZEN - Copy/frontend/js/soundscape.js
	deleted:    PIXELARTZEN - Copy/frontend/js/weather.js
	deleted:    PIXELARTZEN - Copy/frontend/test_theme_layers_verification.html
	deleted:    PIXELARTZEN/01_BUKA_ZEN_LOUNGE.bat
	deleted:    PIXELARTZEN/BRIEF_GEMINI_FLASH_PIXELART_MODERN.md
	deleted:    PIXELARTZEN/CHANGELOG.md
	deleted:    PIXELARTZEN/CHARACTER_SPRITE_PROMPTS.md
	deleted:    PIXELARTZEN/DESIGN_PROMPT.md
	deleted:    PIXELARTZEN/GUARDRAIL_KUALITAS_ANIMASI.md
	deleted:    PIXELARTZEN/IMAGE/Gemini_Generated_Image_fmkpwofmkpwofmkp.jpg
	deleted:    PIXELARTZEN/IMAGE/Isometric Pixel Art Tea House.png
	deleted:    PIXELARTZEN/MASTER_ZEN_ARCHITECTURE.md
	deleted:    PIXELARTZEN/PIXELARTZEN_AUDIT.md
	deleted:    PIXELARTZEN/PROJECT_STATE_BRIEF.md
	deleted:    PIXELARTZEN/PROMPT/zenbar versi 1.txt
	deleted:    PIXELARTZEN/README.md
	deleted:    PIXELARTZEN/RULES.md
	deleted:    PIXELARTZEN/SIGNOFF/2026-11-05_Kalibrasi_Kursi_Bonsai_Hover_Tooltip_Burung_Pagi_Dan_Navigasi_TopBar.md
	deleted:    PIXELARTZEN/SIGNOFF/2026-11-06_MODERN_PIXELART_UPGRADE.md
	deleted:    PIXELARTZEN/SIGNOFF/2026-11-06_Modern_Pixel_Art_Overhaul_Fase0_Fase7.md
	deleted:    PIXELARTZEN/SIGNOFF/assets/bamboo_dining_column.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/bamboo_stem_or_smoke.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/bar_counter_grid.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/bar_counter_raw.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/bonsai_active.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/bottom_table.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/clock_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/clock_right.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/counter_annotated.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/counter_area_full.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_furin1_loc.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_furin2_loc.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ghost_maiden_live.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_hover_tooltip.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_hud_ghost_toggle.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_morning_birds.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_preview_ghost_maiden.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_shishi_loc.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_sleep_ghost.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_sleep_ghost_hover.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_tokonoma_loc.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_topbar_drawer.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_topbar_ghost_btn.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_turntable_loc.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/d1_d2_active.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/d1_d2_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/debug_crop_bamboo.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/dining1_inspect.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/dining2_inspect.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.570.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.590.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.610.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.630.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.675.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/ken_bg_slice.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/lamp_exact.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/live_bar_counter.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/live_overview_seated.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/live_table1_seated.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/live_table2_seated.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/live_tatami_seated.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/lounge_active_overview.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/marked_elements_map.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/patch_smoke_check.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/preset_clear.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/preset_golden.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/preset_night.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/preset_rain.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/preset_snow.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/preview_ghost_maiden_lounge.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/smoke_base.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/sub_bg_lamp.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/t1_t2_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/tatami_active.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/tatami_inspect.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.570.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.590.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.610.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.630.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.675.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/under_smoke.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_bonsai_table2.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_dining_table1.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_ghost_maiden_live.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_hover_tooltip.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_morning_birds.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_sleep_ghost_floating.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_sleep_ghost_hover.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_tatami.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verified_topbar_drawer.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verify_day_full.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verify_edge.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/verify_modern_guests.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/view_y_0.550.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/view_y_0.570.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/view_y_0.590.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_depth_fixed_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_depth_fixed_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_fix_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_fix_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_foreground_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_foreground_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_foreground_zoom.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_legs_fixed_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_thighs_fixed_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_thighs_fixed_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_v60_perfect_crop.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_v60_perfect_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/barista_v60_perfect_zoom.png
	deleted:    PIXELARTZEN/SIGNOFF/fase8_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/guests_active_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/live_ergonomics_takeaway_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/steam_fix_screen.png
	deleted:    PIXELARTZEN/SIGNOFF/v60_fix_before_after.png
	deleted:    PIXELARTZEN/SKILL_SPATIAL_PIXEL_ANIMATOR.md
	deleted:    PIXELARTZEN/assets/ghost_maiden_ethereal.png
	deleted:    PIXELARTZEN/assets/japandi_zen_16_10.jpg
	deleted:    PIXELARTZEN/assets/japandi_zen_16_10.png
	deleted:    PIXELARTZEN/assets/japandi_zen_2k.jpg
	deleted:    PIXELARTZEN/assets/japandi_zen_2k.png
	deleted:    PIXELARTZEN/assets/japandi_zen_fhd.jpg
	deleted:    PIXELARTZEN/assets/japandi_zen_fhd.png
	deleted:    PIXELARTZEN/assets/occluders/bar_counter_edge.png
	deleted:    PIXELARTZEN/assets/occluders/bonsai_foreground.png
	deleted:    PIXELARTZEN/assets/occluders/chair_d1_front.png
	deleted:    PIXELARTZEN/assets/occluders/chair_d2_front.png
	deleted:    PIXELARTZEN/assets/occluders/chair_d3_front.png
	deleted:    PIXELARTZEN/assets/occluders/chair_d4_front.png
	deleted:    PIXELARTZEN/assets/occluders/chair_d5_front.png
	deleted:    PIXELARTZEN/assets/occluders/chair_d6_front.png
	deleted:    PIXELARTZEN/assets/occluders/monstera_foreground.png
	deleted:    PIXELARTZEN/assets/occluders/riser_step_edge.png
	deleted:    PIXELARTZEN/assets/sprites/guests_atlas.json
	deleted:    PIXELARTZEN/assets/sprites/guests_sheet.png
	deleted:    PIXELARTZEN/assets/sprites/hana_atlas.json
	deleted:    PIXELARTZEN/assets/sprites/hana_sheet.png
	deleted:    PIXELARTZEN/assets/sprites/ken_atlas.json
	deleted:    PIXELARTZEN/assets/sprites/ken_sheet.png
	deleted:    PIXELARTZEN/assets/sprites/mikan_atlas.json
	deleted:    PIXELARTZEN/assets/sprites/mikan_sheet.png
	deleted:    PIXELARTZEN/assets/sprites/ren_atlas.json
	deleted:    PIXELARTZEN/assets/sprites/ren_sheet.png
	deleted:    PIXELARTZEN/assets/teahouse_diorama.jpg
	deleted:    PIXELARTZEN/assets/teahouse_diorama.png
	deleted:    PIXELARTZEN/assets/zen_sanctuary_2k_16_9.jpg
	deleted:    PIXELARTZEN/assets/zen_sanctuary_2k_16_9.png
	deleted:    PIXELARTZEN/assets/zen_sanctuary_fhd_16_9.jpg
	deleted:    PIXELARTZEN/assets/zen_sanctuary_fhd_16_9.png
	deleted:    PIXELARTZEN/docs_kalibrasi.md
	deleted:    PIXELARTZEN/frontend/assets/ghost_maiden_ethereal.png
	deleted:    PIXELARTZEN/frontend/assets/japandi_zen_16_10.jpg
	deleted:    PIXELARTZEN/frontend/assets/japandi_zen_16_10.png
	deleted:    PIXELARTZEN/frontend/assets/japandi_zen_2k.jpg
	deleted:    PIXELARTZEN/frontend/assets/japandi_zen_2k.png
	deleted:    PIXELARTZEN/frontend/assets/japandi_zen_fhd.jpg
	deleted:    PIXELARTZEN/frontend/assets/japandi_zen_fhd.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/bar_counter_edge.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/bonsai_foreground.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/chair_d1_front.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/chair_d2_front.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/chair_d3_front.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/chair_d4_front.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/chair_d5_front.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/chair_d6_front.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/monstera_foreground.png
	deleted:    PIXELARTZEN/frontend/assets/occluders/riser_step_edge.png
	deleted:    PIXELARTZEN/frontend/assets/sprites/guests_atlas.json
	deleted:    PIXELARTZEN/frontend/assets/sprites/guests_sheet.png
	deleted:    PIXELARTZEN/frontend/assets/sprites/hana_atlas.json
	deleted:    PIXELARTZEN/frontend/assets/sprites/hana_sheet.png
	deleted:    PIXELARTZEN/frontend/assets/sprites/ken_atlas.json
	deleted:    PIXELARTZEN/frontend/assets/sprites/ken_sheet.png
	deleted:    PIXELARTZEN/frontend/assets/sprites/mikan_atlas.json
	deleted:    PIXELARTZEN/frontend/assets/sprites/mikan_sheet.png
	deleted:    PIXELARTZEN/frontend/assets/sprites/ren_atlas.json
	deleted:    PIXELARTZEN/frontend/assets/sprites/ren_sheet.png
	deleted:    PIXELARTZEN/frontend/assets/teahouse_diorama.jpg
	deleted:    PIXELARTZEN/frontend/assets/teahouse_diorama.png
	deleted:    PIXELARTZEN/frontend/assets/zen_sanctuary_2k_16_9.jpg
	deleted:    PIXELARTZEN/frontend/assets/zen_sanctuary_2k_16_9.png
	deleted:    PIXELARTZEN/frontend/assets/zen_sanctuary_fhd_16_9.jpg
	deleted:    PIXELARTZEN/frontend/assets/zen_sanctuary_fhd_16_9.png
	deleted:    PIXELARTZEN/frontend/css/style.css
	deleted:    PIXELARTZEN/frontend/index.html
	deleted:    PIXELARTZEN/frontend/js/actors.js
	deleted:    PIXELARTZEN/frontend/js/anim_system.js
	deleted:    PIXELARTZEN/frontend/js/furniture.js
	deleted:    PIXELARTZEN/frontend/js/lighting.js
	deleted:    PIXELARTZEN/frontend/js/machines.js
	deleted:    PIXELARTZEN/frontend/js/main.js
	deleted:    PIXELARTZEN/frontend/js/pathfinding.js
	deleted:    PIXELARTZEN/frontend/js/pixel_palette.js
	deleted:    PIXELARTZEN/frontend/js/pixel_sprites.js
	deleted:    PIXELARTZEN/frontend/js/pomodoro.js
	deleted:    PIXELARTZEN/frontend/js/render_layers.js
	deleted:    PIXELARTZEN/frontend/js/soundscape.js
	deleted:    PIXELARTZEN/frontend/js/sprite_data_guests.js
	deleted:    PIXELARTZEN/frontend/js/sprite_data_hana.js
	deleted:    PIXELARTZEN/frontend/js/sprite_data_ken.js
	deleted:    PIXELARTZEN/frontend/js/sprite_data_mikan.js
	deleted:    PIXELARTZEN/frontend/js/sprite_data_ren.js
	deleted:    PIXELARTZEN/frontend/js/weather.js
	deleted:    PIXELARTZEN/frontend/js/world_map.js
	deleted:    PIXELARTZEN/frontend/test_theme_layers_verification.html
	deleted:    PIXELARTZEN/scratch_counter.png
	deleted:    PIXELARTZEN/scratch_image1_counter.png
	deleted:    PIXELARTZEN/tests/test_barista_legs_visibility.mjs
	deleted:    PIXELARTZEN/tests/test_break_and_schedule.mjs
	deleted:    PIXELARTZEN/tests/test_fsm.mjs
	deleted:    PIXELARTZEN/tests/test_occluders.mjs
	deleted:    PIXELARTZEN/tests/test_paths.mjs
	deleted:    PIXELARTZEN/tests/test_sleep.mjs
	deleted:    PIXELARTZEN/tests/test_speed.mjs
	deleted:    PIXELARTZEN/tests/test_steam_presence.mjs
	deleted:    PIXELARTZEN/tests/test_takeaway_and_seating.mjs
	deleted:    PIXELARTZEN/tools/build_occluders.py
	deleted:    PIXELARTZEN/tools/counter_crop.png
	deleted:    PIXELARTZEN/tools/export_sprites_to_png.py
	deleted:    PIXELARTZEN/tools/full_counter_clean.png
	deleted:    PIXELARTZEN/tools/ken_area.png
	deleted:    PIXELARTZEN/tools/measure_baseplate.html
	deleted:    PIXELARTZEN/tools/pixelartzen_kalibrasi_2026-11-06.json
	deleted:    PIXELARTZEN/tools/ren_area.png
	deleted:    PIXELARTZEN/tools/sprite_preview.html
	modified:   TEMPLATES/kwitansi_termin_kontraktor.html
	deleted:    TOOLKITs/DOC_Data_Seeding_Engine.md
	deleted:    TOOLKITs/DOC_Standalone_DB_Switcher.md
	deleted:    TOOLKITs/GITBACKUP.bat
	deleted:    TOOLKITs/README.md
	modified:   banking/routes/bank_api_router.py
	modified:   banking/services/import_service.py
	modified:   config/module-registry.json
	modified:   config/seed_inventory.json
	modified:   config/seed_manifest.json
	modified:   config/seed_module_registry.json
	modified:   config/seed_settings.json
	modified:   core/auth.py
	modified:   core/db_adapter.py
	modified:   core/idempotency.py
	modified:   core/inventory_valuation.py
	modified:   core/journal_service.py
	modified:   core/numbering.py
	modified:   core/po_match_service.py
	modified:   core/reconciliation_service.py
	modified:   core/settings.py
	modified:   core/tax_helper.py
	modified:   core/tax_policy.py
	modified:   core/tax_settlement_service.py
	modified:   core/utils/__init__.py
	modified:   docs/CHANGELOG.md
	modified:   docs/MASTER_MAP_DB.md
	modified:   docs/MASTER_MAP_FLOW.md
	modified:   docs/MASTER_MAP_MODULES.md
	modified:   docs/PARKED_TASKS.md
	modified:   frontend-v2/index.html
	modified:   frontend-v2/package-lock.json
	modified:   frontend-v2/package.json
	modified:   frontend-v2/src/App.jsx
	modified:   frontend-v2/src/api/bank_reconciliation.js
	modified:   frontend-v2/src/api/cash.js
	modified:   frontend-v2/src/api/coa.js
	modified:   frontend-v2/src/api/contractor_billing.js
	modified:   frontend-v2/src/api/customer_dp.js
	modified:   frontend-v2/src/api/payroll.js
	modified:   frontend-v2/src/api/rab.js
	modified:   frontend-v2/src/api/tax.js
	modified:   frontend-v2/src/components/CoaSelect.jsx
	modified:   frontend-v2/src/components/CommercialInvoicePreviewModal.jsx
	modified:   frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
	modified:   frontend-v2/src/components/SalesReceiptPreviewModal.jsx
	modified:   frontend-v2/src/components/settings/AccountingSettingsTab.jsx
	modified:   frontend-v2/src/components/settings/ModulesSettingsTab.jsx
	modified:   frontend-v2/src/components/ui/CurrencyInput.jsx
	modified:   frontend-v2/src/data/menuModules.js
	modified:   frontend-v2/src/data/sidebar.json
	modified:   frontend-v2/src/index.css
	modified:   frontend-v2/src/layouts/Sidebar.jsx
	modified:   frontend-v2/src/layouts/Topbar.jsx
	modified:   frontend-v2/src/pages/AsetDaftarPage.jsx
	modified:   frontend-v2/src/pages/BankAccountsPage.jsx
	modified:   frontend-v2/src/pages/BankImportPage.jsx
	modified:   frontend-v2/src/pages/BankReconciliationPage.jsx
	modified:   frontend-v2/src/pages/COAPage.jsx
	modified:   frontend-v2/src/pages/ContractorBillingPage.jsx
	modified:   frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
	modified:   frontend-v2/src/pages/DasarPajakPage.jsx
	modified:   frontend-v2/src/pages/DbStructPage.jsx
	modified:   frontend-v2/src/pages/DirectSalesPage.jsx
	modified:   frontend-v2/src/pages/EmployeesPage.jsx
	modified:   frontend-v2/src/pages/ExecutiveProjectCashPage.jsx
	modified:   frontend-v2/src/pages/FieldUpahPage.jsx
	modified:   frontend-v2/src/pages/GajiKantorPage.jsx
	modified:   frontend-v2/src/pages/GajiMingguanPage.jsx
	modified:   frontend-v2/src/pages/InventoryCategoriesPage.jsx
	modified:   frontend-v2/src/pages/InventoryMovementsPage.jsx
	modified:    frontend-v2/src/pages/InventoryStocktakePage.jsx
	modified:   frontend-v2/src/pages/KasKecilLaporanPage.jsx
	modified:   frontend-v2/src/pages/KasKecilPage.jsx
	modified:   frontend-v2/src/pages/KasKeluarPage.jsx
	modified:   frontend-v2/src/pages/KasMasukPage.jsx
	modified:   frontend-v2/src/pages/LaporanPajakGajiPage.jsx
	modified:   frontend-v2/src/pages/LoginPage.jsx
	modified:   frontend-v2/src/pages/NeracaPage.jsx
	modified:   frontend-v2/src/pages/PayrollPaymentsPage.jsx
	modified:   frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx
	modified:   frontend-v2/src/pages/PurchaseInvoicesPage.jsx
	modified:   frontend-v2/src/pages/RekapPajakPage.jsx
	modified:   frontend-v2/src/pages/SaldoAwalPage.jsx
	modified:   frontend-v2/src/pages/SalesInvoicesPage.jsx
	modified:   frontend-v2/src/pages/SalesPaymentsPage.jsx
	modified:   frontend-v2/src/pages/SettingsPage.jsx
	modified:   frontend-v2/src/pages/TrialBalancePage.jsx
	modified:   frontend-v2/src/pages/TutupBukuPage.jsx
	modified:   frontend-v2/src/pages/UpahLapanganPage.jsx
	modified:   frontend-v2/src/pages/UserGuidePage.jsx
	modified:   frontend-v2/src/pages/WorkersPage.jsx
	modified:   frontend-v2/src/services/MutationEngine.js
	modified:   frontend-v2/src/utils/format.js
	modified:   gl_engine/policy.py
	modified:   gl_engine/reports.py
	modified:   main.py
	modified:   payroll/core/tax_calculator.py
	modified:   payroll/core/validation.py
	modified:   payroll/domain/bpjs_calculator.py
	modified:   payroll/domain/payroll_orchestrator.py
	modified:   payroll/domain/pph21_calculator.py
	modified:   payroll/repositories/employee_repo.py
	modified:   payroll/repositories/gaji_mingguan_repo.py
	modified:   payroll/repositories/member_repo.py
	modified:   payroll/repositories/payroll_payment_repo.py
	modified:   payroll/repositories/upah_repo.py
	modified:   payroll/repositories/worker_repo.py
	modified:   payroll/routes/payroll_api_router.py
	modified:   payroll/routes/payroll_payment_router.py
	modified:   payroll/routes/pdf_api_router.py
	modified:   payroll/services/employee_service.py
	modified:   payroll/services/gaji_mingguan_service.py
	modified:   payroll/services/gaji_service.py
	modified:   payroll/services/group_service.py
	modified:   payroll/services/kasbon_service.py
	modified:   payroll/services/member_service.py
	modified:   payroll/services/owner_payroll_summary_service.py
	modified:   payroll/services/payroll_payment_service.py
	modified:   payroll/services/project_labor_matrix_service.py
	modified:   payroll/services/project_labor_report_service.py
	modified:   payroll/services/upah_service.py
	modified:   payroll/services/worker_service.py
	modified:   rab/models.py
	modified:   rab/repositories.py
	modified:   rab/routes.py
	modified:   rab/services.py
	modified:   routes/__init__.py
	modified:   routes/admin_routes.py
	modified:   routes/annual_closing_routes.py
	modified:   routes/arus_kas_api.py
	modified:   routes/auth_api.py
	modified:   routes/bank_account_api.py
	modified:   routes/branches_api.py
	modified:   routes/coa_api.py
	modified:   routes/company_logo_api.py
	modified:   routes/contractor_billing_api.py
	modified:   routes/customer_dp_api.py
	modified:   routes/customer_dp_print_api.py
	modified:   routes/dashboard_api.py
	modified:   routes/direct_sales_api.py
	modified:   routes/docs_api.py
	modified:   routes/executive_project_cash_api.py
	modified:   routes/field_api.py
	modified:   routes/fixed_asset_api.py
	modified:   routes/import_routes.py
	modified:   routes/inventory_api.py
	modified:   routes/inventory_return_api.py
	modified:   routes/material_procurement_report_api.py
	modified:   routes/misc_api.py
	modified:   routes/partner_api.py
	modified:   routes/payroll_tax_report_api.py
	modified:   routes/period_routes.py
	modified:   routes/petty_cash_api.py
	modified:   routes/project_api.py
	modified:   routes/project_cash_absorption_api.py
	modified:   routes/project_profitability_api.py
	modified:   routes/purchase_api.py
	modified:   routes/purchase_order_api.py
	modified:   routes/purchase_report_api.py
	modified:   routes/report_pdf_api.py
	modified:   routes/reports_api.py
	modified:   routes/saldo_awal_api.py
	modified:   routes/sales_api.py
	modified:   routes/settings_api.py
	modified:   routes/tax_api.py
	modified:   routes/transactions_api.py
	modified:   seed_pilar_settings.py
	modified:   server_err.log.old
	deleted:    tests/audit_date_quality_sweep.py
	deleted:    tests/conftest.py
	deleted:    tests/test_accounts_payable_contract.py
	deleted:    tests/test_accounts_receivable_contract.py
	deleted:    tests/test_active_cost_center_consolidation.py
	deleted:    tests/test_annual_closing_role_delegation.py
	deleted:    tests/test_arus_kas_reversal.py
	deleted:    tests/test_aset_ui_contract.py
	deleted:    tests/test_audit_3tier_fixes.py
	deleted:    tests/test_audit_service_fail_closed.py
	deleted:    tests/test_audit_trail_parameterization.py
	deleted:    tests/test_auth_change_password.py
	deleted:    tests/test_auth_heartbeat.py
	deleted:    tests/test_auth_lockout_semantics.py
	deleted:    tests/test_auth_login_logic.py
	deleted:    tests/test_auth_sessions.py
	deleted:    tests/test_backup_authorization.py
	deleted:    tests/test_balance_sheet_contract.py
	deleted:    tests/test_bank_reconciliation_quick_adjust.py
	deleted:    tests/test_bank_reconciliation_statement.py
	deleted:    tests/test_bank_ui_contract.py
	deleted:    tests/test_banking_regressions.py
	deleted:    tests/test_branch_isolation_audit.py
	deleted:    tests/test_branch_safe_trial_balance.py
	deleted:    tests/test_brief_20261028_tax_and_pkp_fixes.py
	deleted:    tests/test_buku_besar_header_recap.py
	deleted:    tests/test_business_document_renderer.py
	deleted:    tests/test_cash_bank_disbursement_print.py
	deleted:    tests/test_cash_bank_receipt_print.py
	deleted:    tests/test_cash_outward_direction_guard.py
	deleted:    tests/test_centralized_bank_claim_invariants.py
	deleted:    tests/test_coa_delete_guard.py
	deleted:    tests/test_coa_import_export_taxonomy.py
	deleted:    tests/test_coa_parser_perf.py
	deleted:    tests/test_coa_settings_parity.py
	deleted:    tests/test_coa_taxonomy.py
	deleted:    tests/test_commercial_sales_invoice.py
	deleted:    tests/test_company_logo_single_point.py
	deleted:    tests/test_contractor_billing_flow.py
	deleted:    tests/test_contractor_billing_void_and_lock.py
	deleted:    tests/test_customer_dp_alias_consolidation.py
	deleted:    tests/test_customer_dp_proforma_flow.py
	deleted:    tests/test_customer_dp_tax_withholding.py
	deleted:    tests/test_dashboard_branch_isolation.py
	deleted:    tests/test_dashboard_neraca_arus_kas_reconciliation.py
	deleted:    tests/test_dashboard_void_exclusion.py
	deleted:    tests/test_dashboard_year_dynamic.py
	deleted:    tests/test_db_selfheal.py
	deleted:    tests/test_direct_cash_sales_flow.py
	deleted:    tests/test_document_print_audit.py
	deleted:    tests/test_domain_isolation_payments.py
	deleted:    tests/test_e2e_pt_bangun_prima_mandiri.py
	deleted:    tests/test_exe_paths.py
	deleted:    tests/test_export_auth_contract.py
	deleted:    tests/test_f01_sales_revenue_ar.py
	deleted:    tests/test_f05_inventory_valuation.py
	deleted:    tests/test_f06_period_lock_exceptions.py
	deleted:    tests/test_f07_annual_closing.py
	deleted:    tests/test_f07_unlock_guard.py
	deleted:    tests/test_f09_f08_instant_cash_purchase.py
	deleted:    tests/test_f11_payroll_report_formula.py
	deleted:    tests/test_field_portal_financial_variables.py
	deleted:    tests/test_financial_visibility_and_reconciliation.py
	deleted:    tests/test_fixed_asset_controls.py
	deleted:    tests/test_fresh_db_baseline.py
	deleted:    tests/test_general_ledger_contract.py
	deleted:    tests/test_graphify_gap_closure.py
	deleted:    tests/test_head_branch_guard_consolidation.py
	deleted:    tests/test_import_export_ui_auth.py
	deleted:    tests/test_inv_categories_items_harmonization.py
	deleted:    tests/test_inv_category_jasa_harmonization.py
	deleted:    tests/test_inv_coa_resolution_consolidation.py
	deleted:    tests/test_inv_deactivate_guard.py
	deleted:    tests/test_inv_jenis_immutability.py
	deleted:    tests/test_inv_node_identity_guards.py
	deleted:    tests/test_inventory_flow_consolidation.py
	deleted:    tests/test_invoice_void_payments_filter.py
	deleted:    tests/test_journal_subledger_validation.py
	deleted:    tests/test_journal_voucher_print.py
	deleted:    tests/test_journal_zombie_cost_center.py
	deleted:    tests/test_kasbon_as_of_date.py
	deleted:    tests/test_kasbon_bank_standardization.py
	deleted:    tests/test_kasbon_draft_lifecycle.py
	deleted:    tests/test_kasbon_export_task3.py
	deleted:    tests/test_kasbon_lifecycle.py
	deleted:    tests/test_kasbon_mutasi.py
	deleted:    tests/test_kasbon_sunken_flaws_task1.py
	deleted:    tests/test_kasbon_ui_contract.py
	deleted:    tests/test_kasbon_voucher_print.py
	deleted:    tests/test_kwitansi_tax_profile_compliance.py
	deleted:    tests/test_labor_groups_audit_r2.py
	deleted:    tests/test_labor_groups_member_wiring.py
	deleted:    tests/test_menu_module_map.py
	deleted:    tests/test_no_negative_inventory.py
	deleted:    tests/test_official_sales_receipt.py
	deleted:    tests/test_owner_payroll_summary.py
	deleted:    tests/test_payment_and_dp_bank_standardization.py
	deleted:    tests/test_payment_empty_string_fk_sanitization.py
	deleted:    tests/test_payment_out_kasbon_allocation.py
	deleted:    tests/test_payroll_disbursement_slip_task4.py
	deleted:    tests/test_payroll_payment_integrity.py
	deleted:    tests/test_payroll_payment_orphan_task2.py
	deleted:    tests/test_payroll_put_void_guard_task8.py
	deleted:    tests/test_payroll_report_outputs.py
	deleted:    tests/test_payroll_reports_contract.py
	deleted:    tests/test_payroll_require_setting_fix.py
	deleted:    tests/test_payroll_task9_hardening.py
	deleted:    tests/test_payroll_tax_report.py
	deleted:    tests/test_period_closing_readiness_rigor.py
	deleted:    tests/test_period_lock_hardening.py
	deleted:    tests/test_period_lock_sod.py
	deleted:    tests/test_permission_keys.py
	deleted:    tests/test_petty_cash_bank_standardization.py
	deleted:    tests/test_petty_cash_daily_register.py
	deleted:    tests/test_petty_cash_disable_direct.py
	deleted:    tests/test_petty_cash_dual_control.py
	deleted:    tests/test_petty_cash_expense_slip.py
	deleted:    tests/test_petty_cash_funding_voucher.py
	deleted:    tests/test_petty_cash_refund_typing.py
	deleted:    tests/test_phase6.py
	deleted:    tests/test_pk_historical_cutoff_reproduce.py
	deleted:    tests/test_pk_historical_usage_cutoff.py
	deleted:    tests/test_pkp_declaration_guard.py
	deleted:    tests/test_pkp_toggle_matrix.py
	deleted:    tests/test_po_edit_sen_conversion.py
	deleted:    tests/test_po_invoice_match.py
	deleted:    tests/test_pph21_refund_nett_task7.py
	deleted:    tests/test_pph21_withholder_matrix.py
	deleted:    tests/test_pph21_ytd_task6.py
	deleted:    tests/test_ppn_rate_sync.py
	deleted:    tests/test_profit_loss_contract.py
	deleted:    tests/test_profit_loss_integration.py
	deleted:    tests/test_project_accounting_fixes.py
	deleted:    tests/test_project_labor_matrix.py
	deleted:    tests/test_project_labor_report.py
	deleted:    tests/test_project_material_return.py
	deleted:    tests/test_project_po_deadlock_guard.py
	deleted:    tests/test_project_settlement_and_profitability.py
	deleted:    tests/test_psak14_category_reclassification_guard.py
	deleted:    tests/test_purchase_ap_voucher_register.py
	deleted:    tests/test_purchase_disbursement_slip.py
	deleted:    tests/test_purchase_instant_cash_bank_claim.py
	deleted:    tests/test_purchase_nota_fisik.py
	deleted:    tests/test_purchase_order_lifecycle.py
	deleted:    tests/test_purchase_payment_controls.py
	deleted:    tests/test_purchase_project_inventory_flow.py
	deleted:    tests/test_purchase_step1_integrity.py
	deleted:    tests/test_purchase_step3_dual_tax.py
	deleted:    tests/test_purchase_step4_tax_void.py
	deleted:    tests/test_purchase_sunken_flaws_phase2.py
	deleted:    tests/test_purchase_sunken_flaws_remediation.py
	deleted:    tests/test_purchase_valuation_wiring.py
	deleted:    tests/test_purchase_warehouse_direct_asset_journal.py
	deleted:    tests/test_rab_ui_contract.py
	deleted:    tests/test_reconciliation_quick_adjust_unmatch_void.py
	deleted:    tests/test_registry_reconcile.py
	deleted:    tests/test_remediate_kas_kecil_payment_method.py
	deleted:    tests/test_rep12_material_procurement_report.py
	deleted:    tests/test_report_dp_position.py
	deleted:    tests/test_report_policy.py
	deleted:    tests/test_role_templates.py
	deleted:    tests/test_saldo_awal_balance_guard.py
	deleted:    tests/test_saldo_awal_cross_cutting_contract.py
	deleted:    tests/test_saldo_awal_money_contract.py
	deleted:    tests/test_sales_counter_audit_fixes.py
	deleted:    tests/test_sales_invoice_lines_inventory_sync.py
	deleted:    tests/test_sales_invoice_pph_withholding.py
	deleted:    tests/test_sales_invoice_void_cascade.py
	deleted:    tests/test_sales_invoice_write_path_integrity.py
	deleted:    tests/test_sales_payment_bank_claim.py
	deleted:    tests/test_sales_payment_dp_isolation.py
	deleted:    tests/test_sales_payment_input_integrity.py
	deleted:    tests/test_sales_tax_routing_fix.py
	deleted:    tests/test_settings_audit.py
	deleted:    tests/test_setup_node_claiming.py
	deleted:    tests/test_sidebar_backup_action.py
	deleted:    tests/test_sidebar_contract.py
	deleted:    tests/test_sunken_flaw_36_petty_cash_balance.py
	deleted:    tests/test_task1_ap_pk_gl_checklist.py
	deleted:    tests/test_task1_full_verification.py
	deleted:    tests/test_task1_pk_lifecycle.py
	deleted:    tests/test_task4_kasbon_period_close_non_blocking.py
	deleted:    tests/test_task5_worker_deduction_slot.py
	deleted:    tests/test_task6_dynamic_tax_regime.py
	deleted:    tests/test_task7_bank_recon_staging_separation.py
	deleted:    tests/test_tax_api_ter_and_lock.py
	deleted:    tests/test_tax_comprehensive_audit_closure.py
	deleted:    tests/test_tax_dpp_and_rounding_alignment.py
	deleted:    tests/test_tax_ledger_offset_and_closure.py
	deleted:    tests/test_tax_profile_tier_and_lock.py
	deleted:    tests/test_tax_purchase_and_pkp_temporal_verification.py
	deleted:    tests/test_tax_remediation_fiscal_flow.py
	deleted:    tests/test_tax_remediation_strict.py
	deleted:    tests/test_tax_remediation_tasks_1_to_6.py
	deleted:    tests/test_tax_report_contract.py
	deleted:    tests/test_tax_rounding_harmonization.py
	deleted:    tests/test_tax_settlement_bank_standardization.py
	deleted:    tests/test_tax_task7_task8_streamlined.py
	deleted:    tests/test_template_matrix_fix.py
	deleted:    tests/test_trial_balance_cumulative.py
	deleted:    tests/test_tutup_buku_ui_auth.py
	deleted:    tests/test_unregistered_module_guard.py
	deleted:    tests/test_user_list_hierarchy.py
	deleted:    tests/test_void_reversal_integrity.py
	deleted:    tests/test_wizard_handover.py
	deleted:    tests/test_wp00_isolation.py
	deleted:    tests/test_ws4_customer_dp.py
	deleted:    tests/test_ws4_customer_dp_ui_wiring.py
	deleted:    tools/20260712_Perbaikan Keselarasan Frontend-Backend Payroll
	deleted:    tools/20260712_audit_schema_runner_report.md
	deleted:    tools/20260712_schema_audit_report.md
	deleted:    tools/20260713_laporan_teknis_perbaikan_kode_cacing.md
	deleted:    tools/DESIGN.md
	deleted:    tools/FRONTEND_PHASE2_BRIEF.md
	deleted:    tools/PRODUCT.md
	deleted:    tools/README.md
	deleted:    tools/Walkthrough Perbaikan Crash P0 (Banking) & Upgrade Skema (DBV-63)
	deleted:    tools/align_branch_id_to_10000.py
	deleted:    tools/apply_anti_negative_trigger.py
	deleted:    tools/apply_dbv70.py
	deleted:    tools/apply_link02.py
	deleted:    tools/apply_v55.py
	deleted:    tools/audit_branch_zero.py
	deleted:    tools/audit_dashboard_neraca_reconciliation.py
	deleted:    tools/audit_data_check.py
	deleted:    tools/audit_db_parity.py
	deleted:    tools/audit_detail_q4.py
	deleted:    tools/audit_inv_rmb_check.py
	deleted:    tools/audit_live_kas_kecil_gl.py
	deleted:    tools/audit_payroll_payment_diagnostics.py
	deleted:    tools/audit_workers_kasbon.py
	deleted:    tools/check_coa_posisi.py
	deleted:    tools/check_db_setting.py
	deleted:    tools/check_dirty_names.py
	deleted:    tools/check_legacy_coas.py
	deleted:    tools/check_password.py
	deleted:    tools/check_payroll_status.py
	deleted:    tools/check_q1.py
	deleted:    tools/check_settings_coa.py
	deleted:    tools/check_user_status.py
	deleted:    tools/clean_legacy_4digit_coa.py
	deleted:    tools/cleansing_dbv64.py
	deleted:    tools/compare_v16_db_full.py
	deleted:    tools/compile_user_guide_pdf.py
	deleted:    tools/comprehensive_production_audit.py
	deleted:    tools/dead_code_scanner.py
	deleted:    tools/debug_period_branch.py
	deleted:    tools/debug_prive.py
	deleted:    tools/deep_audit_branch_schema.py
	deleted:    tools/deep_audit_brief.py
	deleted:    tools/deep_investigation_suite.py
	deleted:    tools/diag_branch_audit.ps1
	deleted:    tools/diag_customer_dp.ps1
	deleted:    tools/diag_customer_dp_report.ps1
	deleted:    tools/diag_dp_final.ps1
	deleted:    tools/diagnostic_numbering.py
	deleted:    tools/dump_coa_for_brief.py
	deleted:    tools/encrypt_database.py
	deleted:    tools/export_seed_coa_default.py
	deleted:    tools/find_hardcoded_accounts.py
	deleted:    tools/fix_coa_branch.py
	deleted:    tools/fix_dbv56_ids.py
	deleted:    tools/fix_dbv56_sales_purchase.py
	deleted:    tools/fix_modals.py
	deleted:    tools/fix_numbering.py
	deleted:    tools/fix_period_permissions.py
	deleted:    tools/fix_runner.py
	deleted:    tools/generate_dumps_markdown.py
	deleted:    tools/generate_traceability.py
	deleted:    tools/generate_triage.py
	deleted:    tools/hot_backup_wal.py
	deleted:    tools/import_tax_ter.py
	deleted:    tools/inspect_sir.py
	deleted:    tools/laporan_audit_dbv62.md
	deleted:    tools/migrate_petty_cash_constraints.py
	deleted:    tools/patch_master_branch_id.py
	deleted:    tools/patch_runner_ddl.py
	deleted:    tools/profile_coa.py
	deleted:    tools/query_inverted_cash.py
	deleted:    tools/recon_full_mapper.py
	deleted:    tools/reindex_modules.py
	deleted:    tools/remediate_bank_staging_to_reconciliation.py
	deleted:    tools/remediate_kas_kecil_coa_live.py
	deleted:    tools/remediate_kas_kecil_payment_method.py
	deleted:    tools/remediate_payment_draft_status_live.py
	deleted:    tools/remediate_production_anomalies.py
	deleted:    tools/remediate_void_orphan_settlements.py
	deleted:    tools/repair_fixed_assets_numbering_seed.py
	deleted:    tools/repair_kasbon_journal_desc.py
	deleted:    tools/repair_payroll_dbv74.py
	deleted:    tools/repair_required_tax_settings.py
	deleted:    tools/repair_tax_rates.py
	deleted:    tools/restore_autodrain_descriptions.py
	deleted:    tools/restore_real_kas_kecil_transactions.py
	deleted:    tools/sample_ter_2024.csv
	deleted:    tools/sanitize_master_casing.py
	deleted:    tools/sanitize_tax_orphan_data.py
	deleted:    tools/seed_coa_anchor2_pillars.py
	deleted:    tools/seed_coa_from_excel.py
	deleted:    tools/seed_coa_taxonomy.py
	deleted:    tools/superadmin.py
	deleted:    tools/sync_dbv80.py
	deleted:    tools/sync_docs.py
	deleted:    tools/sync_numbering_db.py
	deleted:    tools/sync_period_sod_settings.py
	deleted:    tools/sync_schema_depreciation.py
	deleted:    tools/sync_schema_fixed_assets.py
	deleted:    tools/sync_sidebar.py
	deleted:    tools/test_coa.py
	deleted:    tools/test_preflight_2026_09.py
	deleted:    tools/test_t009.py
	deleted:    tools/upgrade_dbv64.py
	deleted:    tools/verify_data_integrity.py
	deleted:    tools/verify_period_checklist.py
	deleted:    tools/verify_unbalanced_journals.py

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	20261116 - audit/
	AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md
	AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md
	AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
	AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md
	AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md
	AUDIT/261123_01_OBSERVASI_TAHAP0_PRECHECK_DAN_TITIK1_DP.md
	AUDIT/261123_02_OBSERVASI_TAHAP0_TITIK2_KWITANSI_TAGIHAN_NOL.md
	AUDIT/261123_03_OBSERVASI_TAHAP0_TITIK3_REVISI_KONTRAK_PUT.md
	AUDIT/261123_04_OBSERVASI_TAHAP0_TITIK4_RETENSI.md
	AUDIT/261123_05_OBSERVASI_TAHAP0_TITIK5_VOID_JOURNAL_DAN_PPN.md
	AUDIT/261123_06_OBSERVASI_TAHAP0_POSTCHECK_INTEGRITAS.md
	AUDIT/261123_07_LAPORAN_EKSEKUSI_GELOMBANG_1_CONTRACTOR_BILLING.md
	AUDIT/261123_08_LAPORAN_GELOMBANG_2_3_DAN_BLAST_RADIUS.md
	AUDIT/2611AUDIT/
	PANDUAN/
	audit bundle studio - old.pyw
	audit bundle studio.pyw
	audit_bundler_core - Copy/
	audit_bundler_core/
	audit_reports/
	core/commercial_tax_settlement_service.py
	core/settings_hygiene.py
	database.sqlite
	docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md
	docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md
	docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md
	docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md
	docs/audit_reports/2026-11-09_ANALISIS_PEMAHAMAN_KODE_WORKSPACE.md
	docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md
	docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md
	docs/selfbriefs/2026-11-09_SELFBRIEF_RENCANA_PERBAIKAN_GUARDRAIL_VOID_DAN_PERIOD_LOCK.md
	docs/sign_offs/2026-11-09_Audit_Kesiapan_Produksi_dan_Konsolidasi_Baseline_ERP.md
	docs/sign_offs/2026-11-10_Bank_Import_Balance_Chain_Lock_And_Hash_Diff_Approval.md
	docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md
	docs/sign_offs/2026-11-13_Hardening_Import_Routes_Dan_Sync_Atomicity.md
	docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md
	docs/sign_offs/2026-11-16_Annual_Closing_Pribadi_SAK_EMKM.md
	docs/sign_offs/2026-11-16_Overhaul_Halaman_Login_Dan_About_Modal.md
	docs/sign_offs/2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md
	docs/sign_offs/2026-11-21_Hardening_Aliran_Data_DBV87_H01_H02_H03.md
	dokumentasi project/
	frontend-v2/public/assets/
	frontend-v2/src/api/annualClosing.js
	frontend-v2/src/components/AboutModal.jsx
	frontend-v2/src/components/CeplokHeroAnimation.jsx
	frontend-v2/src/components/periods/
	pack_from_anchor_full.bat
	pack_from_anchor_full.py
	tests/test_contractor_billing_closure.py
	tests/test_contractor_billing_wave1.py
	tests/test_counter_audit_track_a.py
	tests/test_h01_inventory_decimal_parity.py
	tests/test_h02_payroll_formula_and_journal_guard.py
	tests/test_h03_period_close_subledger_recon.py
	tests/test_t04_k07_verification.py
	tests/test_t05_inventory_compliance.py
	tests/test_t06_rbac_get_guards.py
	tests/test_t07_non_destructive_void.py
	tests/test_t08_kwitansi_ar_settlement.py
	tests/test_t09_tax_settlement.py
	tests/test_t10_f10_f12.py
	tests/test_t11_kas_bank_rekon.py
	tests/test_t12_sapu_bersih.py
	tests/test_t13_sapu_bersih.py
	tests/test_t14_commercial_tax_settlement.py
	tests/test_t15_commercial_tax_summary.py
	tests/test_t16_master_coa.py
	tests/test_t17_worker_deactivate.py
	tests/test_target1_contractor_contract_revision.py
	tests/test_target2_saldo_awal_batch_guards.py
	tests/test_wave1a_remediation.py
	tests/test_wave1b_remediation.py
	tests/test_wave1c_remediation.py
	tests/test_wave2_remediation.py
	tests/test_wave3_remediation.py
	tests/test_wave4_remediation.py

no changes added to commit (use "git add" and/or "git commit -a")
=== GRAPHIFY & FILES ===
True

routes\purchase_api.py : 2476 lines
core\inventory_valuation.py : 1338 lines
routes\inventory_api.py : 2278 lines
routes\inventory_return_api.py : 515 lines
routes\project_cash_absorption_api.py : 1131 lines
routes\project_profitability_api.py : 431 lines
routes\fixed_asset_api.py : 548 lines
FullName                                                    LastWriteTime           Length
--------                                                    -------------           ------
C:\Users\athia\Documents\00CEPLOK 1\graphify-out\graph.json 11/24/2026 10:07:40 AM 5992959
```

---

## Lampiran B — Hasil Pencarian Pemanggil (Caller Map) & Peta Fitur Terkait

### B.1. Pencarian `execute_invoice_inventory_flow`, `apply_receipt`, `apply_issue`, `reverse_movement_value`, `_void_movement_core`, `is_inventory_enabled`, `require_inventory_enabled`, `validate_placement`, `project-returns`, `project-cash-absorption`, `project-profitability`, `fixed-assets`, `rab_komponen`, `inv_enabled`

Output mentah utuh (`steps/23/output.txt`, baris 1–249):

```text
Created At: 2026-11-24T13:05:23+07:00
Completed At: 2026-11-24T13:05:28+07:00
Command exited with code 0.

Command output:
=== PATTERN: execute_invoice_inventory_flow ===
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:984: def execute_invoice_inventory_flow(
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:14: #   - Pemotongan stok fisik & valuasi via execute_invoice_inventory_flow (direction='OUT')
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:47: from core.inventory_valuation import execute_invoice_inventory_flow
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:403: execute_invoice_inventory_flow(
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:35: from core.inventory_valuation import apply_receipt, execute_invoice_inventory_flow
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:788: # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:898: execute_invoice_inventory_flow(
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2152: # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2252: execute_invoice_inventory_flow(
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:31: from core.inventory_valuation import issue_value, get_valuation_unit_cost_sen, execute_invoice_inventory_flow
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:779: # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:859: execute_invoice_inventory_flow(
=== PATTERN: apply_receipt ===
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:380: def apply_receipt(c, item_kode: str, branch_id: int, qty: float, total_cost_sen: int) -> dict:
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:1000: 4. Integrasi Valuasi Moving Weighted Average (PSAK 14) via apply_receipt / issue_value.
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:1064: apply_receipt(
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:37: apply_receipt, apply_issue, issue_value, reconcile_valuation_balances,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1199: apply_receipt(c, item_kode=item["kode"], branch_id=branch_id, qty=incoming_qty, total_cost_sen=line_total_sen)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:31: apply_receipt,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:94: 4. apply_receipt → inv_valuation_balances (WA diperbarui)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:270: # Valuator: apply_receipt (WS-2 wiring — receive_value → WA update)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:271: apply_receipt(c, item_kode=item_kode, branch_id=branch_id, qty=qty, total_cost_sen=total_sen)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:35: from core.inventory_valuation import apply_receipt, execute_invoice_inventory_flow
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:801: #     apply_receipt(
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2161: #     apply_receipt(
=== PATTERN: apply_issue ===
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:401: def apply_issue(c, item_kode: str, branch_id: int, qty: float) -> dict:
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:37: apply_receipt, apply_issue, issue_value, reconcile_valuation_balances,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1224: val_res = apply_issue(c, item_kode=item["kode"], branch_id=branch_id, qty=qty_needed)
=== PATTERN: reverse_movement_value ===
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:314: def reverse_movement_value(c, original_movement_kode: str, actor: str = 'system'):
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:38: reverse_movement_value, get_valuation_unit_cost_sen, get_branch_valuation,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1429: reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2011: reverse_movement_value(c, original_movement_kode=mv["kode"], actor=actor)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:32: reverse_movement_value,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:322: 2. reverse_movement_value → valuation dikembalikan
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:386: reverse_movement_value(c, original_movement_kode=mv_kode, actor=actor)
=== PATTERN: _void_movement_core ===
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:48: from routes.inventory_api import _void_movement_core
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:905: - Mengembalikan stok fisik & valuasi persediaan (_void_movement_core).
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:965: _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1357: def _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1526: _void_movement_core(c, movement_kode=kode, void_reason=body.void_reason, branch_id=branch_id, void_by=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:30: from routes.inventory_api import _void_movement_core
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1105: # Guard Blok A removed because _void_movement_core cascade-voids movements and their auto-generated
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1107: # from being voided. Physical stock availability is strictly enforced by _void_movement_core and Guard Blok B.
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1145: # _void_movement_core kini mewajibkan branch_id (drift antar file
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1147: _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:27: from routes.inventory_api import _void_movement_core
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1166: # FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1169: _void_movement_core(
=== PATTERN: is_inventory_enabled ===
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:22: is_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:1006: if not is_inventory_enabled(c):
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:98: from core.settings import is_inventory_enabled, get_current_branch_id
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:100: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\core\settings.py:42: def is_inventory_enabled(c) -> bool:
C:\Users\athia\Documents\00CEPLOK 1\core\settings.py:66: if not is_inventory_enabled(c):
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:39: is_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:267: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:27: is_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:16: from core.settings import get_current_branch_id, get_head_branch_id, get_setting, is_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:690: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:25: from core.settings import require_setting, get_setting, get_current_branch_id, assert_leaf_coa, assert_partner_tax_compliance, assert_active_cost_center, resolve_inventory_item_coa, resolve_inventory_item_accounts, assert_pkp_effective_for_date, is_pkp_effective_for_date, is_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:560: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:670: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:786: if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1913: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1991: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2150: if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:22: from core.settings import require_setting, get_current_branch_id, assert_leaf_coa, assert_tax_withholding_coa, assert_tax_liability_coa, get_setting, assert_pkp_effective_for_date, assert_partner_tax_compliance, resolve_inventory_item_coa, resolve_inventory_item_accounts, is_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:572: inv_enabled = is_inventory_enabled(c)
=== PATTERN: require_inventory_enabled ===
C:\Users\athia\Documents\00CEPLOK 1\core\settings.py:64: def require_inventory_enabled(c) -> None:
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:28: require_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:287: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:328: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:355: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:731: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:772: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1073: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1524: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1591: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1660: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1742: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1916: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1965: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2150: require_inventory_enabled(_chk)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:21: from core.settings import get_setting, get_current_branch_id, resolve_inventory_item_accounts, require_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:102: require_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:332: require_inventory_enabled(c)
=== PATTERN: validate_placement ===
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:86: def validate_placement(c, location_kode: Optional[str], lines: List[Any],
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:34: from core.po_match_service import validate_po_link, validate_placement, sync_po_status  # [PO-MATCH F3]
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:538: #   2. validate_po_link + validate_placement sebelum posting (ValueError → HTTP 422)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:567: validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1918: validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
=== PATTERN: project-returns ===
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:83: @router.post("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:312: @router.post("/inventory/project-returns/{mv_kode}/void")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:426: @router.get("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:482: @router.get("/inventory/project-returns/{mv_kode}")
=== PATTERN: project-cash-absorption ===
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:958: @router.get("/api/reports/project-cash-absorption")
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\ProjectCashAbsorptionPage.jsx:114: const res = await GET('/reports/project-cash-absorption');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\App.jsx:259: <Route path="rep/project-cash-absorption" element={<RequireModuleRoute moduleKey="reports"><ProjectCashAbsorptionPage /></RequireModuleRoute>} />
=== PATTERN: project-profitability ===
C:\Users\athia\Documents\00CEPLOK 1\routes\project_profitability_api.py:313: @router.get("/project-profitability/{cost_center}")
C:\Users\athia\Documents\00CEPLOK 1\routes\project_profitability_api.py:320: @router.get("/project-profitability/{cost_center}/pdf")
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:109: GET(`/reports/project-profitability/${encodeURIComponent(costCenter)}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:112: downloadFile(`/reports/project-profitability/${encodeURIComponent(costCenter)}/pdf`, `Laba_Rugi_Proyek_${costCenter}.pdf`);
=== PATTERN: fixed-assets ===
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:150: @router.get("/api/fixed-assets")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:194: @router.post("/api/fixed-assets")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:231: @router.put("/api/fixed-assets/{asset_id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:267: @router.delete("/api/fixed-assets/{asset_id}")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:332: @router.get("/api/fixed-assets/{asset_id}/precheck")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:355: @router.get("/api/fixed-assets/{asset_id}/schedule")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:369: @router.post("/api/fixed-assets/{asset_id}/generate-schedule")
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:480: @router.post("/api/fixed-assets/{asset_id}/post-depreciation")
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:11: export const getAssets          = ()           => GET('/fixed-assets');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:12: export const getAsset           = (kode)       => GET(`/fixed-assets/${kode}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:13: export const createAsset        = (body)       => POST('/fixed-assets', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:14: export const updateAsset        = (kode, body) => PUT(`/fixed-assets/${kode}`, body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:15: export const deleteAsset        = (kode)       => DEL(`/fixed-assets/${kode}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:16: export const precheckAsset      = (kode)       => GET(`/fixed-assets/${kode}/precheck`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:17: export const getAssetSchedule   = (kode)       => GET(`/fixed-assets/${kode}/schedule`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:18: export const generateAssetSchedule = (kode, umurTahun) => POST(`/fixed-assets/${kode}/generate-schedule?umur_tahun=${umurTahun || 1}`, {});
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\asset.js:19: export const postAssetDepreciation = (kode, periode)   => POST(`/fixed-assets/${kode}/post-depreciation?periode=${periode}`, {});
=== PATTERN: rab_komponen ===
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:145: rab_komp = _get(ln, 'rab_komponen_kode')
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:304: _RAB_KOMPONEN_APPROVED_CTE = """
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:305: SELECT rk2.kode FROM rab_komponen rk2
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:318: Per rab_komponen pada versi RAB APPROVED milik proyek:
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:319: pagu                 = rab_komponen.total (rencana)
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:342: FROM rab_komponen rk
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:356: SELECT pol.rab_komponen_kode AS k,
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:362: AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:363: GROUP BY pol.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:371: SELECT pil.rab_komponen_kode AS k,
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:378: AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:379: GROUP BY pil.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:387: SELECT pl.rab_komponen_kode AS k,
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:392: JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:411: AND pl.rab_komponen_kode IS NOT NULL
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:412: GROUP BY pl.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:72: # [OVERRIDE FROZEN FUNCTION: PettyCashLineModel — T-04 K-07 Persistensi rab_komponen_kode]
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:80: rab_komponen_kode: Optional[str] = None
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:83: @field_validator('cost_center', 'rab_komponen_kode', mode='before')
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:366: "pl.cost_center,cc.nama AS cost_center_nama,pl.rab_komponen_kode "
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:387: line["cost_center_nama"], line["rab_komponen_kode"],
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:398: "rab_komponen_kode": line["rab_komponen_kode"],
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1308: if line.rab_komponen_kode:
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1312: f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1317: FROM rab_komponen rk
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1330: "komponen_kode": line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1338: f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1404: "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1409: line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1468: "rab_komponen_kode": l.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1490: "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1495: line['rab_komponen_kode'], line['rab_ref_meta'], actor, ptjwb_id,
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1714: "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, link_02) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:64: rab_komponen_kode: Optional[str] = None
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:67: @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:772: "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:775: nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1596: "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1740: "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1751: original.get('rab_komponen_kode'),
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2121: "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2136: line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:140: inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:144: line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:225: inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:229: line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_models.py:17: rab_komponen_kode: Optional[str] = None
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_models.py:21: @field_validator('cost_center', 'coa_kode', 'inv_item_kode', 'rab_komponen_kode', 'link_02', mode='before')
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1285: FROM rab_komponen rkp
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:44: tanggal_nota: defaultDate || today(), no_nota: '--', keterangan: '', nominal: '', coa_kode: '', cost_center: '', rab_komponen_kode: '', rab_ref_meta: '', item_kode: '', is_ops: false,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:454: return { ...line, cost_center: value, rab_komponen_kode: '', rab_ref_meta: '' };
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:572: rab_komponen_kode: l.rab_komponen_kode || '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:624: rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:625: rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:671: rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:672: rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:2585: value={line.rab_komponen_kode || ''}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:2586: onChange={(e) => setSettlementLine(index, 'rab_komponen_kode', e.target.value)}
=== PATTERN: inv_enabled ===
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:22: is_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:1006: if not is_inventory_enabled(c):
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:98: from core.settings import is_inventory_enabled, get_current_branch_id
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:100: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\core\settings.py:42: def is_inventory_enabled(c) -> bool:
C:\Users\athia\Documents\00CEPLOK 1\core\settings.py:66: if not is_inventory_enabled(c):
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:39: is_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:267: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:27: is_inventory_enabled,
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:16: from core.settings import get_current_branch_id, get_head_branch_id, get_setting, is_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:690: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:25: from core.settings import require_setting, get_setting, get_current_branch_id, assert_leaf_coa, assert_partner_tax_compliance, assert_active_cost_center, resolve_inventory_item_coa, resolve_inventory_item_accounts, assert_pkp_effective_for_date, is_pkp_effective_for_date, is_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:560: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:670: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:786: if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1913: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1991: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2150: if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:22: from core.settings import require_setting, get_current_branch_id, assert_leaf_coa, assert_tax_withholding_coa, assert_tax_liability_coa, get_setting, assert_pkp_effective_for_date, assert_partner_tax_compliance, resolve_inventory_item_coa, resolve_inventory_item_accounts, is_inventory_enabled
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:572: inv_enabled = is_inventory_enabled(c)
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:619: if not inv_enabled:
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:622: "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:708: if not inv_enabled:
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:777: if inv_enabled and line.inv_item_kode is not None:
C:\Users\athia\Documents\00CEPLOK 1\routes\settings_api.py:67: _FLAG_KEYS = {'status_pkp', 'status_pemotong_pph21', 'tax_profile_locked', 'inv_enabled'}
C:\Users\athia\Documents\00CEPLOK 1\routes\settings_api.py:111: 'inv_enabled', 'inv_coa_persediaan', 'inv_coa_hpp',
C:\Users\athia\Documents\00CEPLOK 1\routes\settings_api.py:166: "company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled",
C:\Users\athia\Documents\00CEPLOK 1\routes\settings_api.py:296: if 'inv_enabled' in data and user.get('role') not in ('owner', 'admin'):
C:\Users\athia\Documents\00CEPLOK 1\routes\settings_api.py:299: "Pengubahan status manajemen stok & gudang (inv_enabled) hanya boleh dilakukan oleh owner atau admin."
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\ModulesSettingsTab.jsx:159: {String(form['inv_enabled'] ?? '0').trim() === '1'
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\ModulesSettingsTab.jsx:168: checked={String(form['inv_enabled'] ?? '0').trim() === '1'}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\ModulesSettingsTab.jsx:169: onChange={(e) => setSettingValue('inv_enabled', e.target.checked ? '1' : '0')}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\layouts\Sidebar.jsx:146: const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\layouts\Sidebar.jsx:267: // Inventory Mode (inv_enabled = 0): Sembunyikan operasional gudang, pertahankan Katalog (INV-01 & INV-02)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:81: const invActive = String(settingsRes?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:109: }, [appSettings?.inv_enabled]);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:247: const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:85: const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:276: if (String(st?.inv_enabled ?? '0').trim() === '1') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:70: const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:148: if (String(st?.inv_enabled ?? '0').trim() === '1') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\App.jsx:121: const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\App.jsx:128: <strong>Mode Inventori Nonaktif (inv_enabled = 0)</strong> — Akses Baca Historis Saja. Penambahan, perubahan, mutasi, dan opname stok dikunci oleh sistem.
```

### B.2. Pencarian `fixed_assets`, `asset_categories`, `rab_komponen`, `project-returns`

Output mentah utuh (`steps/50/output.txt`, baris 1–135):

```text
Created At: 2026-11-24T13:06:03+07:00
Completed At: 2026-11-24T13:06:06+07:00
Command exited with code 0.

Command output:
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:145: rab_komp = _get(ln, 'rab_komponen_kode')
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:304: _RAB_KOMPONEN_APPROVED_CTE = """
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:305: SELECT rk2.kode FROM rab_komponen rk2
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:318: Per rab_komponen pada versi RAB APPROVED milik proyek:
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:319: pagu                 = rab_komponen.total (rencana)
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:330: "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?",
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:342: FROM rab_komponen rk
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:356: SELECT pol.rab_komponen_kode AS k,
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:362: AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:363: GROUP BY pol.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:371: SELECT pil.rab_komponen_kode AS k,
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:378: AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:379: GROUP BY pil.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:387: SELECT pl.rab_komponen_kode AS k,
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:392: JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:411: AND pl.rab_komponen_kode IS NOT NULL
C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py:412: GROUP BY pl.rab_komponen_kode
C:\Users\athia\Documents\00CEPLOK 1\core\settings_hygiene.py:224: ("asset_categories", "SELECT COUNT(*) FROM asset_categories WHERE coa_kode=? OR coa_akumulasi=? OR coa_beban=?", (kode_clean, kode_clean, kode_clean)),
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:618: c.execute("SELECT id, nama, coa_kode, coa_akumulasi, coa_beban, metode, is_active FROM asset_categories ORDER BY id")
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:619: asset_categories_data = rows(c.fetchall())
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:895: for ac in asset_categories_data:
C:\Users\athia\Documents\00CEPLOK 1\routes\coa_api.py:411: # 14. asset_categories (coa_kode, coa_akumulasi, coa_beban)
C:\Users\athia\Documents\00CEPLOK 1\routes\coa_api.py:413: SELECT COUNT(*) as cnt FROM asset_categories
C:\Users\athia\Documents\00CEPLOK 1\routes\coa_api.py:420: SELECT COUNT(*) as cnt FROM asset_categories
C:\Users\athia\Documents\00CEPLOK 1\routes\coa_api.py:426: blocking_refs["asset_categories"] = ac_total
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:30: cat = row(c.execute("SELECT * FROM asset_categories WHERE id=? AND is_active=1 AND branch_id=?", (cat_id_val, head_branch_id)).fetchone())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:35: cat = row(c.execute("SELECT * FROM asset_categories WHERE id=? AND is_active=1 AND branch_id=?", (int(cat_kode_val), head_branch_id)).fetchone())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:38: cat = row(c.execute("SELECT * FROM asset_categories WHERE nama=? AND is_active=1 AND branch_id=?", (str(cat_kode_val), head_branch_id)).fetchone())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:47: fa = c.execute("SELECT id FROM fixed_assets WHERE id=? AND branch_id=?", (int(identifier), get_current_branch_id(c))).fetchone()
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:50: fa = c.execute("SELECT id FROM fixed_assets WHERE kode=? AND branch_id=?", (str(identifier), get_current_branch_id(c))).fetchone()
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:58: def get_asset_categories():
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:60: res = rows(c.execute("SELECT * FROM asset_categories WHERE is_active=1 AND branch_id=? ORDER BY nama", (get_head_branch_id(c),)).fetchall())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:84: "INSERT INTO asset_categories(nama,coa_kode,coa_akumulasi,coa_beban,metode,is_active,created_by,branch_id) VALUES(?,?,?,?,?,1,?,?) RETURNING id",
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:87: write_audit(c, table='asset_categories', record_id=str(new_id), action='INSERT', new_value=b.dict(), user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:113: "UPDATE asset_categories SET nama=?,coa_kode=?,coa_akumulasi=?,coa_beban=?,metode=?,updated_by=? WHERE id=? AND branch_id=?",
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:116: write_audit(c, table='asset_categories', record_id=str(cid), action='UPDATE', new_value=b.dict(), user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:126: c.execute("SELECT COUNT(*) FROM fixed_assets WHERE category_id=?", (cid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:131: c.execute("UPDATE asset_categories SET is_active=0, updated_by=? WHERE id=? AND branch_id=?", (user["username"], cid, head_branch_id))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:132: write_audit(c, table='asset_categories', record_id=str(cid), action='UPDATE', user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:139: category = c.execute("SELECT id FROM asset_categories WHERE id=? AND branch_id=?", (cid, get_head_branch_id(c))).fetchone()
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:142: c.execute("SELECT COUNT(*) FROM fixed_assets WHERE category_id=?", (cid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:151: def get_fixed_assets(
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:159: "FROM fixed_assets fa JOIN asset_categories ac ON ac.id=fa.category_id "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:169: f"FROM depreciation_schedule "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:205: kode = generate_kode(c, 'fixed_assets', b.nama, tanggal_beli)
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:207: if c.execute("SELECT 1 FROM fixed_assets WHERE kode=?", (kode,)).fetchone():
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:218: "INSERT INTO fixed_assets(kode,nama,category_id,nomor_seri,inv_location_kode,"
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:227: write_audit(c, table='fixed_assets', record_id=kode, action='INSERT', new_value=b.dict(), user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:237: "SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'", (aid,)
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:255: "UPDATE fixed_assets SET nama=?,category_id=?,nomor_seri=?,inv_location_kode=?,"
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:263: fa = c.execute("SELECT kode FROM fixed_assets WHERE id=?", (aid,)).fetchone()
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:264: write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', new_value=b.dict(), user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:272: fa = row(c.execute("SELECT * FROM fixed_assets WHERE id=?", (aid,)).fetchone())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:277: c.execute("UPDATE depreciation_schedule SET status='VOID', updated_by=? WHERE asset_id=? AND status='PENDING'", (user["username"], aid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:278: c.execute("UPDATE fixed_assets SET status='DISPOSED', updated_by=? WHERE id=? AND status != 'DISPOSED'", (user["username"], aid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:284: "SELECT COALESCE(SUM(beban_penyusutan),0) FROM depreciation_schedule "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:294: cat = row(c.execute("SELECT * FROM asset_categories WHERE id=?", (fa['category_id'],)).fetchone())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:328: write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', old_value=fa, user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:336: fa = row(c.execute("SELECT * FROM fixed_assets WHERE id=?", (aid,)).fetchone())
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:341: c.execute("SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'",  (aid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:344: c.execute("SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='PENDING'", (aid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:356: def get_depreciation_schedule(asset_id: str):
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:360: "SELECT * FROM depreciation_schedule WHERE asset_id=? AND status != 'VOID' ORDER BY periode", (aid,)
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:376: "SELECT fa.*, ac.metode, ac.coa_beban FROM fixed_assets fa "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:377: "JOIN asset_categories ac ON ac.id=fa.category_id WHERE fa.id=?",
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:392: c.execute("UPDATE depreciation_schedule SET status='VOID', updated_by=? WHERE asset_id=? AND status='PENDING'", (user["username"], aid,))
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:395: "SELECT COALESCE(SUM(beban_penyusutan),0), COUNT(*) FROM depreciation_schedule "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:424: "SELECT MAX(periode) FROM depreciation_schedule WHERE asset_id=? AND status != 'VOID'", (aid,)
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:472: "INSERT INTO depreciation_schedule"
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:476: write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', new_value={"generated": len(schedules)}, user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:487: "SELECT fa.*, ac.coa_beban, ac.coa_akumulasi FROM fixed_assets fa "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:488: "JOIN asset_categories ac ON ac.id=fa.category_id WHERE fa.id=?",
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:497: "SELECT * FROM depreciation_schedule WHERE asset_id=? AND periode=? AND status='PENDING'",
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:509: "SELECT COALESCE(SUM(beban_penyusutan),0) FROM depreciation_schedule "
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:541: c.execute("UPDATE depreciation_schedule SET status='POSTED',journal_kode=?,updated_by=? WHERE id=? AND status='PENDING'",
C:\Users\athia\Documents\00CEPLOK 1\routes\fixed_asset_api.py:545: write_audit(c, table='fixed_assets', record_id=fa['kode'], action='UPDATE', new_value={"periode": periode, "journal": jh_kode}, user=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:83: @router.post("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:312: @router.post("/inventory/project-returns/{mv_kode}/void")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:426: @router.get("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:482: @router.get("/inventory/project-returns/{mv_kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:262: SELECT id, kode, nama FROM fixed_assets
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:268: SELECT asset_id, status FROM depreciation_schedule
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:72: # [OVERRIDE FROZEN FUNCTION: PettyCashLineModel — T-04 K-07 Persistensi rab_komponen_kode]
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:80: rab_komponen_kode: Optional[str] = None
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:83: @field_validator('cost_center', 'rab_komponen_kode', mode='before')
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:366: "pl.cost_center,cc.nama AS cost_center_nama,pl.rab_komponen_kode "
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:387: line["cost_center_nama"], line["rab_komponen_kode"],
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:398: "rab_komponen_kode": line["rab_komponen_kode"],
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1308: if line.rab_komponen_kode:
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1312: f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1317: FROM rab_komponen rk
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1322: JOIN rab_project rp ON rp.kode = rv.project_kode
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1330: "komponen_kode": line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1338: f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1404: "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1409: line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1468: "rab_komponen_kode": l.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1490: "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1495: line['rab_komponen_kode'], line['rab_ref_meta'], actor, ptjwb_id,
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1714: "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, link_02) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:64: rab_komponen_kode: Optional[str] = None
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:67: @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:772: "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:775: nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1596: "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1740: "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1751: original.get('rab_komponen_kode'),
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2121: "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:2136: line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:140: inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:144: line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:225: inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:229: line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_models.py:17: rab_komponen_kode: Optional[str] = None
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_models.py:21: @field_validator('cost_center', 'coa_kode', 'inv_item_kode', 'rab_komponen_kode', 'link_02', mode='before')
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1245: JOIN rab_project p ON v.project_kode = p.kode
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1285: FROM rab_komponen rkp
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2115: "table": "fixed_assets",
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2117: "select": "SELECT fa.*, ac.nama AS kategori_nama FROM fixed_assets fa LEFT JOIN asset_categories ac ON ac.id = fa.category_id",
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\NumberingSettingsTab.jsx:180: ['rab', 'cost_center', 'project_contract_addendum', 'fixed_assets'].includes(entity_name)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:44: tanggal_nota: defaultDate || today(), no_nota: '--', keterangan: '', nominal: '', coa_kode: '', cost_center: '', rab_komponen_kode: '', rab_ref_meta: '', item_kode: '', is_ops: false,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:454: return { ...line, cost_center: value, rab_komponen_kode: '', rab_ref_meta: '' };
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:572: rab_komponen_kode: l.rab_komponen_kode || '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:624: rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:625: rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:671: rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:672: rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:2585: value={line.rab_komponen_kode || ''}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:2586: onChange={(e) => setSettlementLine(index, 'rab_komponen_kode', e.target.value)}
```

---

## Lampiran C — Skema DDL Aktual (`sqlite_master`) & Jumlah Baris DB Production

Query pada `file:dbx/coffee - REMBRANDT.db?mode=ro` (`steps/66/output.txt`, baris 1–795):

```sql
=== DDL (sqlite_master) ===
--- table: asset_categories ---
CREATE TABLE asset_categories (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        nama          TEXT NOT NULL,
        coa_kode      TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        coa_akumulasi TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        coa_beban     TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        metode        TEXT DEFAULT 'SL',
        is_active     INTEGER DEFAULT 1,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        link_01       TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL
    )
--- table: branches ---
CREATE TABLE branches (
        branch_id       INTEGER PRIMARY KEY,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        alamat          TEXT DEFAULT '',
        kota            TEXT DEFAULT '',
        telp            TEXT DEFAULT '',
        hp              TEXT DEFAULT '',
        pic_employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
        zona_waktu      TEXT DEFAULT 'Asia/Jakarta',
        keterangan      TEXT DEFAULT '',
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        version         INTEGER NOT NULL DEFAULT 1,
        anchor_1        TEXT DEFAULT NULL,
        anchor_2        TEXT DEFAULT NULL,
        link_01         TEXT DEFAULT NULL,
        link_02         TEXT DEFAULT NULL,
        CHECK (branch_id = 0 OR (branch_id BETWEEN 10000 AND 99999))
    )
--- table: coa ---
CREATE TABLE coa (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        kode        TEXT UNIQUE NOT NULL,
        nama        TEXT NOT NULL,
        category_id INTEGER NOT NULL REFERENCES coa_categories(id),
        parent_id   INTEGER DEFAULT NULL REFERENCES coa(id),
        is_leaf     INTEGER DEFAULT 1,
        is_contra   INTEGER NOT NULL DEFAULT 0,
        is_active   INTEGER DEFAULT 1,
        keterangan  TEXT    DEFAULT '',
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        version     INTEGER NOT NULL DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        branch_id   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01     TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL
    )
--- table: coa_categories ---
CREATE TABLE coa_categories (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        kode           TEXT UNIQUE NOT NULL,
        nama           TEXT NOT NULL,
        normal_balance TEXT NOT NULL CHECK (normal_balance IN ('D','K')),
        report_type    TEXT NOT NULL CHECK (report_type IN ('BS','PL')),
        urutan         INTEGER DEFAULT 0,
        is_active      INTEGER DEFAULT 1,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        link_01        TEXT DEFAULT NULL,
        link_02        TEXT DEFAULT NULL
    )
--- table: cost_centers ---
CREATE TABLE cost_centers (
        kode          TEXT PRIMARY KEY NOT NULL,
        nama          TEXT NOT NULL,
        keterangan    TEXT DEFAULT '',
        status        TEXT DEFAULT 'Aktif',
        tgl_mulai     TEXT DEFAULT '',
        tgl_selesai   TEXT DEFAULT '',
        nilai_kontrak INTEGER DEFAULT 0,
        tipe          TEXT DEFAULT '',
        customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
        lokasi        TEXT DEFAULT '',
        no_ref_eksternal  TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER DEFAULT 1,
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01       TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL
    )
--- table: depreciation_schedule ---
CREATE TABLE depreciation_schedule (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id         INTEGER NOT NULL REFERENCES fixed_assets(id),
        periode          TEXT NOT NULL,
        nilai_buku_awal  INTEGER NOT NULL DEFAULT 0,
        beban_penyusutan INTEGER NOT NULL DEFAULT 0,
        akumulasi        INTEGER NOT NULL DEFAULT 0,
        nilai_buku_akhir INTEGER NOT NULL DEFAULT 0,
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
        status           TEXT DEFAULT 'PENDING',
        created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by       TEXT DEFAULT 'system',
        updated_at       TEXT DEFAULT NULL,
        updated_by       TEXT DEFAULT NULL,
        version          INTEGER NOT NULL DEFAULT 1,
        is_active        INTEGER DEFAULT 1,
        anchor_1         TEXT DEFAULT NULL,
        anchor_2         TEXT DEFAULT NULL,
        branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01          TEXT DEFAULT NULL,
        link_02          TEXT DEFAULT NULL
    )
--- table: fixed_assets ---
CREATE TABLE fixed_assets (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        category_id     INTEGER NOT NULL REFERENCES asset_categories(id),
        nomor_seri      TEXT DEFAULT '',
        inv_location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode) ON DELETE SET NULL,
        pic_employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
        tanggal_beli    TEXT NOT NULL,
        nilai_perolehan INTEGER NOT NULL DEFAULT 0 CHECK(nilai_perolehan >= 0),
        nilai_residu    INTEGER NOT NULL DEFAULT 0 CHECK(nilai_residu >= 0),
        akumulasi_awal  INTEGER DEFAULT 0 CHECK(akumulasi_awal >= 0),
        umur_ekonomis   INTEGER NOT NULL DEFAULT 1,
        tanggal_awal    TEXT DEFAULT '',
        status          TEXT DEFAULT 'AKTIF' CHECK(status IN ('AKTIF', 'DISPOSED')),
        keterangan      TEXT DEFAULT '',
        journal_kode      TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        version         INTEGER NOT NULL DEFAULT 1,
        is_active       INTEGER DEFAULT 1,
        anchor_1        TEXT DEFAULT NULL,
        anchor_2        TEXT DEFAULT NULL,
        branch_id       INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01         TEXT DEFAULT NULL,
        link_02         TEXT DEFAULT NULL
    )
--- table: inv_categories ---
CREATE TABLE inv_categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            nama         TEXT    NOT NULL,
            coa_persediaan_kode       TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
            coa_hpp_kode              TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
            is_active    INTEGER NOT NULL DEFAULT 1,
            version      INTEGER NOT NULL DEFAULT 1,
            coa_penjualan_barang_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
            anchor_1       TEXT DEFAULT NULL,
            anchor_2       TEXT DEFAULT NULL,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        )
--- table: inv_items ---
CREATE TABLE inv_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            nama         TEXT    NOT NULL,
            barcode      TEXT    DEFAULT '',
            merek        TEXT    DEFAULT '',
            model        TEXT    DEFAULT '',
            warna        TEXT    DEFAULT '',
            ukuran       TEXT    DEFAULT '',
            spesifikasi  TEXT    DEFAULT '{}',
            jenis        TEXT    DEFAULT 'FISIK' CHECK (jenis IN ('FISIK','JASA','RAKITAN')),
            category_kode TEXT   REFERENCES inv_categories(kode),
            satuan       TEXT    NOT NULL,
            harga_beli_wa INTEGER NOT NULL DEFAULT 0 CHECK (harga_beli_wa >= 0),
            is_active    INTEGER NOT NULL DEFAULT 1,
            version      INTEGER NOT NULL DEFAULT 1,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        )
--- table: inv_locations ---
CREATE TABLE inv_locations (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            nama         TEXT    NOT NULL,
            jenis_lokasi TEXT    DEFAULT 'GUDANG_UTAMA',
            keterangan   TEXT,
            is_active    INTEGER NOT NULL DEFAULT 1,
            version      INTEGER NOT NULL DEFAULT 1,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        )
--- table: inv_lots ---
CREATE TABLE inv_lots (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            inv_item_kode TEXT   NOT NULL REFERENCES inv_items(kode),
            no_lot       TEXT    NOT NULL,
            expired_date TEXT,
            qty_awal     REAL    NOT NULL DEFAULT 0,
            qty_sisa     REAL    NOT NULL DEFAULT 0,
            version      INTEGER NOT NULL DEFAULT 1,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL,
            UNIQUE (inv_item_kode, no_lot)
        )
--- table: inv_movement_lines ---
CREATE TABLE inv_movement_lines (
            header_kode  TEXT NOT NULL REFERENCES inv_movements(kode) ON DELETE CASCADE,
            id           INTEGER NOT NULL,
            inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
            lot_id       INTEGER REFERENCES inv_lots(id),
            qty          REAL    NOT NULL,
            harga_satuan INTEGER NOT NULL DEFAULT 0,
            total        INTEGER NOT NULL DEFAULT 0,
            keterangan   TEXT,
            rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
            rab_ref_meta  TEXT DEFAULT '',
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02 TEXT DEFAULT NULL,
            PRIMARY KEY (header_kode, id)
        )
--- table: inv_movements ---
CREATE TABLE inv_movements (
            kode          TEXT PRIMARY KEY NOT NULL,
            tgl_transaksi TEXT    NOT NULL,
            jenis         TEXT    NOT NULL,
            ref_dokumen   TEXT,
            status        TEXT    NOT NULL DEFAULT 'POSTED',
            cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
            keterangan    TEXT,
            void_reason   TEXT,
            void_at       TEXT,
            void_by       TEXT,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
            created_by    TEXT    NOT NULL DEFAULT 'system',
            is_synced     INTEGER NOT NULL DEFAULT 0,
            synced_at     TEXT    DEFAULT NULL,
            updated_at    TEXT    DEFAULT NULL,
            updated_by    TEXT    DEFAULT NULL,
            version       INTEGER NOT NULL DEFAULT 1,
            is_active     INTEGER DEFAULT 1,
            anchor_1      TEXT DEFAULT NULL,
            anchor_2      TEXT DEFAULT NULL,
            branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01       TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02       TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
        )
--- table: inv_stock_balances ---
CREATE TABLE inv_stock_balances (
            inv_item_kode   TEXT NOT NULL REFERENCES inv_items(kode),
            location_kode   TEXT NOT NULL REFERENCES inv_locations(kode),
            branch_id       INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            stok_qty        REAL NOT NULL DEFAULT 0,
            stok_booking    REAL NOT NULL DEFAULT 0,
            updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            version         INTEGER NOT NULL DEFAULT 1,
            created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by      TEXT DEFAULT 'system',
            updated_by      TEXT DEFAULT NULL,
            anchor_1        TEXT DEFAULT NULL,
            anchor_2        TEXT DEFAULT NULL,
            link_01         TEXT DEFAULT NULL,
            link_02         TEXT DEFAULT NULL,
            PRIMARY KEY (inv_item_kode, location_kode, branch_id)
        )
--- table: inv_stocktake_lines ---
CREATE TABLE inv_stocktake_lines (
            header_kode  TEXT NOT NULL REFERENCES inv_stocktakes(kode) ON DELETE CASCADE,
            id           INTEGER NOT NULL,
            inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
            lot_id       INTEGER REFERENCES inv_lots(id),
            qty_sistem   REAL    NOT NULL DEFAULT 0,
            qty_fisik    REAL    NOT NULL DEFAULT 0,
            harga_wa     INTEGER NOT NULL DEFAULT 0,
            keterangan   TEXT,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02 TEXT DEFAULT NULL,
            PRIMARY KEY (header_kode, id)
        )
--- table: inv_stocktakes ---
CREATE TABLE inv_stocktakes (
            kode         TEXT PRIMARY KEY NOT NULL,
            tgl_stocktake TEXT   NOT NULL,
            status       TEXT    NOT NULL DEFAULT 'DRAFT',
            keterangan   TEXT,
            void_reason  TEXT,
            void_at      TEXT,
            void_by      TEXT,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            is_synced    INTEGER NOT NULL DEFAULT 0,
            synced_at    TEXT    DEFAULT NULL,
            updated_at   TEXT    DEFAULT NULL,
            updated_by   TEXT    DEFAULT NULL,
            version      INTEGER NOT NULL DEFAULT 1,
            is_active    INTEGER DEFAULT 1,
            anchor_1     TEXT DEFAULT NULL,
            anchor_2     TEXT DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02      TEXT DEFAULT NULL
        )
--- table: inv_valuation_balances ---
CREATE TABLE inv_valuation_balances (
            inv_item_kode        TEXT NOT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
            branch_id            INTEGER NOT NULL REFERENCES branches(branch_id),
            qty_on_hand          REAL NOT NULL DEFAULT 0 CHECK (qty_on_hand >= 0),
            inventory_value_sen  INTEGER NOT NULL DEFAULT 0 CHECK (inventory_value_sen >= 0),
            version              INTEGER NOT NULL DEFAULT 1,
            created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by           TEXT DEFAULT 'system',
            updated_at           TEXT DEFAULT NULL,
            updated_by           TEXT DEFAULT NULL,
            anchor_1             TEXT DEFAULT NULL,
            anchor_2             TEXT DEFAULT NULL,
            link_01              TEXT DEFAULT NULL,
            link_02              TEXT DEFAULT NULL,
            PRIMARY KEY (inv_item_kode, branch_id)
        )
--- table: journal_header ---
CREATE TABLE journal_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        modul       TEXT NOT NULL,
        keterangan  TEXT DEFAULT '',
        created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        is_void     INTEGER DEFAULT 0,
        void_at     TEXT DEFAULT '',
        void_by     TEXT DEFAULT '',
        void_reason TEXT DEFAULT '',
        approved_by TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced   INTEGER NOT NULL DEFAULT 0,
        synced_at   TEXT DEFAULT NULL,
        source_type TEXT DEFAULT '',
        source_kode TEXT DEFAULT '',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        no_ref_eksternal TEXT NOT NULL DEFAULT '',
        reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
        version     INTEGER NOT NULL DEFAULT 1,
        is_active   INTEGER DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- table: journal_lines ---
CREATE TABLE journal_lines (
        header_kode   TEXT NOT NULL REFERENCES journal_header(kode)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL    REFERENCES coa(kode)             ON DELETE RESTRICT,
        debit         INTEGER NOT NULL DEFAULT 0,
        kredit        INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode)   ON DELETE RESTRICT,
        customer_kode TEXT DEFAULT NULL REFERENCES customers(kode)      ON DELETE RESTRICT,
        vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE RESTRICT,
        employee_kode TEXT DEFAULT NULL REFERENCES employees(kode)       ON DELETE RESTRICT,
        worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode)         ON DELETE RESTRICT,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- table: payment_out_header ---
CREATE TABLE payment_out_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
        status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
                           CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- table: payment_out_lines ---
CREATE TABLE payment_out_lines (
        header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
        id                   INTEGER NOT NULL,
        purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
        kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
        nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
        keterangan           TEXT DEFAULT '',
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- table: purchase_invoice_line_taxes ---
CREATE TABLE purchase_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
    )
--- table: purchase_invoice_lines ---
CREATE TABLE purchase_invoice_lines (
        header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal       INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan    TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- table: purchase_invoices ---
CREATE TABLE purchase_invoices (
        kode                  TEXT PRIMARY KEY NOT NULL,
        tanggal               TEXT NOT NULL,
        tanggal_jatuh         TEXT DEFAULT '',
        vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
        cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode        TEXT DEFAULT 'IDR',
        kurs                  TEXT NOT NULL DEFAULT '1.00',
        total_before_tax      INTEGER NOT NULL DEFAULT 0,
        total_tax             INTEGER NOT NULL DEFAULT 0,
        total                 INTEGER NOT NULL DEFAULT 0,
        status                TEXT DEFAULT 'OUTSTANDING',
        location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
        keterangan            TEXT DEFAULT '',
        journal_kode          TEXT DEFAULT '',
        no_surat_jalan        TEXT DEFAULT '',
        no_ref_eksternal      TEXT DEFAULT '',
        no_faktur_pajak       TEXT DEFAULT '',
        po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
        nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
                              CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
        nota_fisik_catatan    TEXT,
        created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by            TEXT DEFAULT 'system',
        updated_at            TEXT DEFAULT NULL,
        updated_by            TEXT DEFAULT NULL,
        version               INTEGER NOT NULL DEFAULT 1,
        is_active             INTEGER DEFAULT 1,
        anchor_1              TEXT DEFAULT NULL,
        anchor_2              TEXT DEFAULT NULL,
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01               TEXT DEFAULT NULL,
        is_synced             INTEGER NOT NULL DEFAULT 0,
        synced_at             TEXT DEFAULT NULL,
        link_02               TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- table: purchase_order_lines ---
CREATE TABLE purchase_order_lines (
        header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
        id          INTEGER NOT NULL,
        keterangan  TEXT DEFAULT '',
        harga       INTEGER DEFAULT 0,
        coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- table: purchase_orders ---
CREATE TABLE purchase_orders (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        tanggal_target_kirim TEXT DEFAULT '',
        alamat_pengiriman TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        total         INTEGER NOT NULL DEFAULT 0,
        status        TEXT DEFAULT 'DRAFT',
        keterangan    TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- table: rab_fase ---
CREATE TABLE rab_fase (
        kode           TEXT PRIMARY KEY NOT NULL,
        version_kode   TEXT NOT NULL REFERENCES rab_version(kode) ON DELETE CASCADE,
        fase_master_id INTEGER REFERENCES rab_fase_master(id),
        nama           TEXT NOT NULL,
        urutan         INTEGER NOT NULL DEFAULT 0,
        subtotal       INTEGER NOT NULL DEFAULT 0,
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    )
--- table: rab_item ---
CREATE TABLE rab_item (
        kode          TEXT PRIMARY KEY NOT NULL,
        kelompok_kode TEXT NOT NULL REFERENCES rab_kelompok(kode) ON DELETE CASCADE,
        ahs_master_id INTEGER REFERENCES rab_ahs_master(id),
        uraian        TEXT NOT NULL,
        satuan_id     INTEGER NOT NULL REFERENCES rab_satuan(id),
        volume        REAL NOT NULL DEFAULT 0,
        harga_satuan  INTEGER NOT NULL DEFAULT 0,
        mode_biaya    TEXT NOT NULL DEFAULT 'GABUNGAN' CHECK(mode_biaya IN ('BAHAN','JASA','GABUNGAN')),
        total_harga   INTEGER NOT NULL DEFAULT 0,
        urutan        INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT,
        created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by    INTEGER NOT NULL REFERENCES users(id),
        updated_at    TEXT,
        updated_by    INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    )
--- table: rab_kelompok ---
CREATE TABLE rab_kelompok (
        kode               TEXT PRIMARY KEY NOT NULL,
        fase_kode          TEXT NOT NULL REFERENCES rab_fase(kode) ON DELETE CASCADE,
        kelompok_master_id INTEGER REFERENCES rab_kelompok_master(id),
        nama               TEXT NOT NULL,
        urutan             INTEGER NOT NULL DEFAULT 0,
        subtotal           INTEGER NOT NULL DEFAULT 0,
        created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by         INTEGER NOT NULL REFERENCES users(id),
        updated_at         TEXT,
        updated_by         INTEGER REFERENCES users(id),
        version            INTEGER NOT NULL DEFAULT 1,
        is_active          INTEGER DEFAULT 1,
        anchor_1           TEXT DEFAULT NULL,
        anchor_2           TEXT DEFAULT NULL,
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01            TEXT DEFAULT NULL,
        link_02            TEXT DEFAULT NULL
    )
--- table: rab_komponen ---
CREATE TABLE rab_komponen (
        kode          TEXT PRIMARY KEY NOT NULL,
        item_kode     TEXT NOT NULL REFERENCES rab_item(kode) ON DELETE CASCADE,
        tipe          TEXT NOT NULL CHECK(tipe IN ('BAHAN','JASA','ALAT')),
        source_worker_kode TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
        snapshot_rate    INTEGER DEFAULT NULL,
        is_overridden    INTEGER NOT NULL DEFAULT 0 CHECK(is_overridden IN (0,1)),
        override_reason  TEXT DEFAULT NULL,
        uraian        TEXT NOT NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        satuan_id     INTEGER NOT NULL REFERENCES rab_satuan(id),
        koefisien     REAL NOT NULL DEFAULT 0,
        harga_satuan  INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT,
        rab_ref_meta  TEXT DEFAULT '',
        created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by    INTEGER NOT NULL REFERENCES users(id),
        updated_at    TEXT,
        updated_by    INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    )
--- table: rab_project ---
CREATE TABLE rab_project (
        kode           TEXT PRIMARY KEY NOT NULL,
        nama_proyek    TEXT NOT NULL,
        cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode),
        tipe_bangunan  TEXT,
        jumlah_lantai  INTEGER,
        luas_bangunan  INTEGER,
        luas_tanah     INTEGER,
        alamat         TEXT,
        keterangan     TEXT,
        status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','CLOSED')),
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    )
--- table: rab_version ---
CREATE TABLE rab_version (
        kode           TEXT PRIMARY KEY NOT NULL,
        parent_version_kode TEXT REFERENCES rab_version(kode) ON DELETE SET NULL,
        project_kode   TEXT NOT NULL REFERENCES rab_project(kode),
        nomor_versi    INTEGER NOT NULL DEFAULT 1,
        label          TEXT,
        status         TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','APPROVED')),
        total_rab      INTEGER NOT NULL DEFAULT 0,
        approved_by    INTEGER REFERENCES users(id),
        approved_at    TEXT,
        catatan        TEXT,
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        version        INTEGER NOT NULL DEFAULT 1,
        is_active      INTEGER DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        branch_id      INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01        TEXT DEFAULT NULL,
        link_02        TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT '',
        CONSTRAINT unique_project_versi UNIQUE(project_kode, nomor_versi)
    )
--- table: settings ---
CREATE TABLE settings (
        key        TEXT PRIMARY KEY NOT NULL,
        value      TEXT NOT NULL DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )

=== INDEXES ===
branches.sqlite_autoindex_branches_1: None
coa.idx_coa_category: CREATE INDEX idx_coa_category ON coa(category_id)
coa.idx_coa_contra: CREATE INDEX idx_coa_contra   ON coa(is_contra)
coa.idx_coa_leaf: CREATE INDEX idx_coa_leaf     ON coa(is_leaf)
coa.idx_coa_parent: CREATE INDEX idx_coa_parent   ON coa(parent_id)
coa.sqlite_autoindex_coa_1: None
coa_categories.sqlite_autoindex_coa_categories_1: None
cost_centers.sqlite_autoindex_cost_centers_1: None
fixed_assets.sqlite_autoindex_fixed_assets_1: None
inv_categories.sqlite_autoindex_inv_categories_1: None
inv_items.sqlite_autoindex_inv_items_1: None
inv_locations.sqlite_autoindex_inv_locations_1: None
inv_lots.sqlite_autoindex_inv_lots_1: None
inv_movement_lines.sqlite_autoindex_inv_movement_lines_1: None
inv_movements.sqlite_autoindex_inv_movements_1: None
inv_stock_balances.sqlite_autoindex_inv_stock_balances_1: None
inv_stocktake_lines.sqlite_autoindex_inv_stocktake_lines_1: None
inv_stocktakes.sqlite_autoindex_inv_stocktakes_1: None
inv_valuation_balances.sqlite_autoindex_inv_valuation_balances_1: None
journal_header.idx_jh_ext_ref: CREATE UNIQUE INDEX idx_jh_ext_ref
        ON journal_header(no_ref_eksternal)
        WHERE no_ref_eksternal != ''
journal_header.idx_jh_source: CREATE UNIQUE INDEX idx_jh_source
        ON journal_header(source_type, source_kode)
        WHERE source_type != '' AND source_kode != ''
journal_header.idx_jh_tgl: CREATE INDEX idx_jh_tgl ON journal_header(tanggal)
journal_header.sqlite_autoindex_journal_header_1: None
journal_lines.idx_jl_coa: CREATE INDEX idx_jl_coa        ON journal_lines(coa_kode)
journal_lines.idx_jl_header: CREATE INDEX idx_jl_header     ON journal_lines(header_kode)
journal_lines.sqlite_autoindex_journal_lines_1: None
payment_out_header.sqlite_autoindex_payment_out_header_1: None
payment_out_lines.sqlite_autoindex_payment_out_lines_1: None
purchase_invoice_line_taxes.sqlite_autoindex_purchase_invoice_line_taxes_1: None
purchase_invoice_lines.sqlite_autoindex_purchase_invoice_lines_1: None
purchase_invoices.sqlite_autoindex_purchase_invoices_1: None
purchase_order_lines.sqlite_autoindex_purchase_order_lines_1: None
purchase_orders.sqlite_autoindex_purchase_orders_1: None
rab_fase.sqlite_autoindex_rab_fase_1: None
rab_item.sqlite_autoindex_rab_item_1: None
rab_kelompok.sqlite_autoindex_rab_kelompok_1: None
rab_komponen.sqlite_autoindex_rab_komponen_1: None
rab_project.sqlite_autoindex_rab_project_1: None
rab_version.sqlite_autoindex_rab_version_1: None
rab_version.sqlite_autoindex_rab_version_2: None
settings.sqlite_autoindex_settings_1: None

=== TABLE ROW COUNTS ===
settings: 102
branches: 2
coa: 186
coa_categories: 6
cost_centers: 4
inv_categories: 17
inv_items: 91
inv_locations: 3
inv_lots: 0
inv_stock_balances: 9
inv_valuation_balances: 0
inv_movements: 20
inv_movement_lines: 20
inv_stocktakes: 0
inv_stocktake_lines: 0
purchase_orders: 0
purchase_order_lines: 0
purchase_invoices: 4
purchase_invoice_lines: 10
purchase_invoice_line_taxes: 0
payment_out_header: 39
payment_out_lines: 3
rab_project: 0
rab_version: 0
rab_fase: 0
rab_kelompok: 0
rab_item: 0
rab_komponen: 0
asset_categories: 4
fixed_assets: 0
depreciation_schedule: 0
journal_header: 151
journal_lines: 403
```

---

## Lampiran D — Data Aktual DB Production (`mode=ro`)

### D.1. COA Kunci, Ringkasan GL per Cost Center, Faktur Pembelian, Pelunasan AP, dan Jurnal Pembelian (`steps/125/output.txt`, baris 5–1388)

Output mentah utuh query JSON (baris 5–700):

```json
{
  "coa_categories": [
    {
      "id": 1,
      "kode": "1",
      "nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1
    },
    {
      "id": 2,
      "kode": "2",
      "nama": "Liabilitas",
      "normal_balance": "K",
      "report_type": "BS",
      "is_active": 1
    },
    {
      "id": 3,
      "kode": "3",
      "nama": "Ekuitas",
      "normal_balance": "K",
      "report_type": "BS",
      "is_active": 1
    },
    {
      "id": 4,
      "kode": "4",
      "nama": "Pendapatan",
      "normal_balance": "K",
      "report_type": "PL",
      "is_active": 1
    },
    {
      "id": 5,
      "kode": "5",
      "nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1
    },
    {
      "id": 6,
      "kode": "6",
      "nama": "Beban Operasional",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1
    }
  ],
  "coa_key_accounts": [
    {
      "kode": "1140010",
      "nama": "Persediaan Material Workshop",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_INVENTORY",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "1140012",
      "nama": "Persediaan Material di Lapangan/Site",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_INVENTORY",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "1140013",
      "nama": "Persediaan Barang Dagangan & Perlengkapan Retail",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_INVENTORY",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "1140014",
      "nama": "Persediaan Produk Jadi (Furniture Lepas & Standar)",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_INVENTORY",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "1150010",
      "nama": "Uang Muka Vendor (Supplier & Subkon)",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_PREPAYMENT_VENDOR",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "1150012",
      "nama": "PPN Masukan (Pajak Dibayar Dimuka)",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_TAX_PREPAID",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "1160010",
      "nama": "Peralatan & Mesin Workshop",
      "category_id": 1,
      "cat_nama": "Aset",
      "normal_balance": "D",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_FIXED_ASSET",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "2200010",
      "nama": "Hutang Usaha",
      "category_id": 2,
      "cat_nama": "Liabilitas",
      "normal_balance": "K",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_PAYABLE_TRADE",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "2230012",
      "nama": "Hutang PPh 23 \u2014 Jasa",
      "category_id": 2,
      "cat_nama": "Liabilitas",
      "normal_balance": "K",
      "report_type": "BS",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_TAX_PAYABLE",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "5500010",
      "nama": "Beban Material Proyek",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_BAHAN",
      "branch_id": 10000
    },
    {
      "kode": "5500011",
      "nama": "Beban Upah Tukang Harian",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "branch_id": 10000
    },
    {
      "kode": "5500012",
      "nama": "Beban Jasa Subkontraktor",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_SUBKON",
      "branch_id": 10000
    },
    {
      "kode": "5500013",
      "nama": "Beban Transportasi Material Proyek",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5500014",
      "nama": "Beban Sewa Alat Proyek",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_SUBKON",
      "branch_id": 10000
    },
    {
      "kode": "5500015",
      "nama": "Beban Mobilisasi & Demobilisasi",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5500016",
      "nama": "Beban K3 & Keselamatan Kerja",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5500017",
      "nama": "Beban Perizinan Proyek (IMB/PBG)",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5500018",
      "nama": "Beban Upah Borongan Proyek",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "branch_id": 10000
    },
    {
      "kode": "5500019",
      "nama": "Beban BPJS TK Pekerja Lapangan",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "branch_id": 10000
    },
    {
      "kode": "5500020",
      "nama": "Beban Akomodasi, Transportasi & Konsumsi Tim Proyek",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5500025",
      "nama": "Beban OPS proyek",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5510010",
      "nama": "Beban Material Workshop (HPL, Kayu)",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_BAHAN",
      "branch_id": 10000
    },
    {
      "kode": "5510011",
      "nama": "Beban Tenaga Kerja Workshop",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "branch_id": 10000
    },
    {
      "kode": "5510012",
      "nama": "Beban Finishing & Aksesoris",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_BAHAN",
      "branch_id": 10000
    },
    {
      "kode": "5510013",
      "nama": "Beban Listrik, Air & Internet Workshop",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "branch_id": 10000
    },
    {
      "kode": "5510014",
      "nama": "HPP Perkakas & Material Retail Terjual",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": null,
      "branch_id": 10000
    },
    {
      "kode": "5510015",
      "nama": "HPP Furniture Lepas & Produk Standar Terjual",
      "category_id": 5,
      "cat_nama": "HPP / Beban Pokok",
      "normal_balance": "D",
      "report_type": "PL",
      "is_active": 1,
      "is_leaf": 1,
      "anchor_1": "ROLE_COGS",
      "anchor_2": null,
      "branch_id": 10000
    }
  ],
  "gl_by_cost_center_and_report_type": [
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "D",
      "coa_kode": "1110010",
      "coa_nama": "Bank Operasional 1270290350",
      "anchor_1": "ROLE_BANK_ACCOUNT",
      "line_cnt": 81,
      "sum_d": 9250058957,
      "sum_k": 7932355121,
      "net_dk": 1317703836
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "D",
      "coa_kode": "1125010",
      "coa_nama": "Piutang Kasbon (Karyawan & Tukang)",
      "anchor_1": "ROLE_ADVANCE_EMPLOYEE",
      "line_cnt": 21,
      "sum_d": 345000000,
      "sum_k": 300000000,
      "net_dk": 45000000
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "D",
      "coa_kode": "1125020",
      "coa_nama": "Dana Kerja / Uang Muka Operasional",
      "anchor_1": "ROLE_ADVANCE_EMPLOYEE",
      "line_cnt": 33,
      "sum_d": 969800000,
      "sum_k": 689092800,
      "net_dk": 280707200
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "anchor_1": "ROLE_PAYABLE_TRADE",
      "line_cnt": 3,
      "sum_d": 34000000,
      "sum_k": 0,
      "net_dk": 34000000
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "2220010",
      "coa_nama": "Uang Muka Pelanggan",
      "anchor_1": "ROLE_CUSTOMER_DP",
      "line_cnt": 1,
      "sum_d": 0,
      "sum_k": 8600000000,
      "net_dk": -8600000000
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "2240010",
      "coa_nama": "Hutang Gaji Karyawan",
      "anchor_1": "ROLE_PAYROLL_PAYABLE",
      "line_cnt": 23,
      "sum_d": 748000000,
      "sum_k": 693000000,
      "net_dk": 55000000
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "2240016",
      "coa_nama": "Hutang Upah Pekerja Lapangan",
      "anchor_1": "ROLE_WAGE_PAYABLE",
      "line_cnt": 105,
      "sum_d": 5848350000,
      "sum_k": 5700350000,
      "net_dk": 148000000
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "3300010",
      "coa_nama": "Modal Pemilik",
      "anchor_1": "ROLE_EQUITY_CAPITAL",
      "line_cnt": 1,
      "sum_d": 0,
      "sum_k": 8333354,
      "net_dk": -8333354
    },
    {
      "cc": "<NULL>",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "3310010",
      "coa_nama": "PRIVE CASH",
      "anchor_1": "ROLE_EQUITY_PRIVE",
      "line_cnt": 3,
      "sum_d": 450000000,
      "sum_k": 0,
      "net_dk": 450000000
    },
    {
      "cc": "<NULL>",
      "report_type": "PL",
      "normal_balance": "K",
      "coa_kode": "4420010",
      "coa_nama": "Pendapatan Bunga Bank",
      "anchor_1": "ROLE_REVENUE_OTHER",
      "line_cnt": 1,
      "sum_d": 0,
      "sum_k": 25603,
      "net_dk": -25603
    },
    {
      "cc": "<NULL>",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5510013",
      "coa_nama": "Beban Listrik, Air & Internet Workshop",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 1,
      "sum_d": 20300000,
      "sum_k": 0,
      "net_dk": 20300000
    },
    {
      "cc": "<NULL>",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "6620010",
      "coa_nama": "Gaji Staf Kantor & Desainer",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "line_cnt": 12,
      "sum_d": 624750000,
      "sum_k": 123250000,
      "net_dk": 501500000
    },
    {
      "cc": "<NULL>",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "6630013",
      "coa_nama": "Beban Telepon & Komunikasi",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "line_cnt": 1,
      "sum_d": 10000000,
      "sum_k": 0,
      "net_dk": 10000000
    },
    {
      "cc": "<NULL>",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "6660011",
      "coa_nama": "Beban Administrasi Bank",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "line_cnt": 6,
      "sum_d": 4400000,
      "sum_k": 0,
      "net_dk": 4400000
    },
    {
      "cc": "<NULL>",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "6660015",
      "coa_nama": "Beban PPh Final Bunga Bank",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "line_cnt": 1,
      "sum_d": 5121,
      "sum_k": 0,
      "net_dk": 5121
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "BS",
      "normal_balance": "K",
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "anchor_1": "ROLE_PAYABLE_TRADE",
      "line_cnt": 4,
      "sum_d": 0,
      "sum_k": 46050000,
      "net_dk": -46050000
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 10,
      "sum_d": 46050000,
      "sum_k": 0,
      "net_dk": 46050000
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 36,
      "sum_d": 3962400000,
      "sum_k": 163000000,
      "net_dk": 3799400000
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500015",
      "coa_nama": "Beban Mobilisasi & Demobilisasi",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 3,
      "sum_d": 50000000,
      "sum_k": 170000000,
      "net_dk": -120000000
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500020",
      "coa_nama": "Beban Akomodasi, Transportasi & Konsumsi Tim Proyek",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 2,
      "sum_d": 120000000,
      "sum_k": 7250000,
      "net_dk": 112750000
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500025",
      "coa_nama": "Beban OPS proyek",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 2,
      "sum_d": 50000000,
      "sum_k": 0,
      "net_dk": 50000000
    },
    {
      "cc": "PRYRMB-GLC001",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "6630012",
      "coa_nama": "Beban Alat Tulis & Perlengkapan",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "line_cnt": 1,
      "sum_d": 1642800,
      "sum_k": 0,
      "net_dk": 1642800
    },
    {
      "cc": "PRYRMB-SEK003",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 7,
      "sum_d": 648700000,
      "sum_k": 0,
      "net_dk": 648700000
    },
    {
      "cc": "PRYRMB-STR002",
      "report_type": "PL",
      "normal_balance": "D",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "line_cnt": 10,
      "sum_d": 1249250000,
      "sum_k": 0,
      "net_dk": 1249250000
    }
  ],
```

Lanjutan utuh query `steps/125/output.txt` (baris 700–1388):

```json
  "all_purchase_invoices": [
    {
      "kode": "INVRMB-2610-001",
      "tanggal": "2026-10-08",
      "vendor_kode": "SUPRMB-HID002",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 4000000,
      "total_tax": 0,
      "total": 4000000,
      "status": "LUNAS",
      "location_kode": "LOCRMB-XXX003",
      "journal_kode": "INVRMB-2610-001",
      "po_kode": null,
      "branch_id": 10000,
      "link_01": null
    },
    {
      "kode": "NOTA SISWANTO",
      "tanggal": "2026-09-14",
      "vendor_kode": "SUPRMB-CAS006",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 18000000,
      "total_tax": 0,
      "total": 18000000,
      "status": "LUNAS",
      "location_kode": "LOCRMB-XXX003",
      "journal_kode": "NOTA SISWANTO",
      "po_kode": null,
      "branch_id": 10000,
      "link_01": null
    },
    {
      "kode": "INVRMB-2609-001",
      "tanggal": "2026-09-15",
      "vendor_kode": "SUPRMB-CAS006",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 12000000,
      "total_tax": 0,
      "total": 12000000,
      "status": "LUNAS",
      "location_kode": "LOCRMB-XXX003",
      "journal_kode": "INVRMB-2609-001",
      "po_kode": null,
      "branch_id": 10000,
      "link_01": null
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "vendor_kode": "SUPRMB-CAS006",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 12050000,
      "total_tax": 0,
      "total": 12050000,
      "status": "OUTSTANDING",
      "location_kode": "LOCRMB-XXX003",
      "journal_kode": "INVRMB-2609-002",
      "po_kode": null,
      "branch_id": 10000,
      "link_01": null
    }
  ],
  "all_purchase_invoice_lines": [
    {
      "header_kode": "INVRMB-2609-001",
      "id": 1,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 12000000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0014",
      "lot_id": null,
      "qty": 100.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2609-002",
      "id": 1,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 1800000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0023",
      "lot_id": null,
      "qty": 1.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2609-002",
      "id": 2,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 1000000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0029",
      "lot_id": null,
      "qty": 1.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2609-002",
      "id": 3,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 2000000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0030",
      "lot_id": null,
      "qty": 1.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2609-002",
      "id": 4,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 1750000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0024",
      "lot_id": null,
      "qty": 1.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2609-002",
      "id": 5,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 3000000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0025",
      "lot_id": null,
      "qty": 2.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2609-002",
      "id": 6,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 2500000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0022",
      "lot_id": null,
      "qty": 5.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2610-001",
      "id": 1,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 2500000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0009",
      "lot_id": null,
      "qty": 1.0,
      "satuan": "bh",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "INVRMB-2610-001",
      "id": 2,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 1500000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0010",
      "lot_id": null,
      "qty": 1.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    },
    {
      "header_kode": "NOTA SISWANTO",
      "id": 1,
      "coa_kode": "5500010",
      "cost_center": "PRYRMB-GLC001",
      "nominal": 18000000,
      "nominal_diskon": 0,
      "inv_item_kode": "ITMRMB-XXX0014",
      "lot_id": null,
      "qty": 150.0,
      "satuan": "pcs",
      "rab_komponen_kode": null,
      "branch_id": 10000
    }
  ],
  "all_payment_out_for_pi": [
    {
      "pay_kode": "PAYRMB-2609-008",
      "tanggal": "2026-09-14",
      "vendor_kode": "SUPRMB-CAS006",
      "payment_method_kode": "KAS_KECIL",
      "nominal_total": 18000000,
      "status": "POSTED",
      "purchase_invoice_kode": "NOTA SISWANTO",
      "nominal_alokasi": 18000000
    },
    {
      "pay_kode": "PAYRMB-2609-009",
      "tanggal": "2026-09-15",
      "vendor_kode": "SUPRMB-CAS006",
      "payment_method_kode": "KAS_KECIL",
      "nominal_total": 12000000,
      "status": "POSTED",
      "purchase_invoice_kode": "INVRMB-2609-001",
      "nominal_alokasi": 12000000
    },
    {
      "pay_kode": "PAYRMB-2610-005",
      "tanggal": "2026-10-08",
      "vendor_kode": "SUPRMB-HID002",
      "payment_method_kode": "KAS_KECIL",
      "nominal_total": 4000000,
      "status": "POSTED",
      "purchase_invoice_kode": "INVRMB-2610-001",
      "nominal_alokasi": 4000000
    }
  ],
  "payment_in_summary": [
    {
      "anchor_1": "DP",
      "status": "POSTED",
      "cnt": 1,
      "sum_nominal": 8600000000
    }
  ],
  "kwitansi_by_cc": [
    {
      "cc": "PRYRMB-STR002",
      "tipe": "TERMIN",
      "status": "DRAFT",
      "cnt": 1,
      "bruto": 7600000000,
      "dpp": 7600000000,
      "tagihan": 7600000000,
      "cair": 7600000000
    }
  ],
  "sales_invoices_by_cc": [],
  "upah_header_by_cc": [
    {
      "cc": "PRYRMB-GLC001",
      "status": "Draft",
      "payment_status": "Unpaid",
      "cnt": 1
    },
    {
      "cc": "PRYRMB-GLC001",
      "status": "Posted",
      "payment_status": "Paid",
      "cnt": 20
    },
    {
      "cc": "PRYRMB-GLC001",
      "status": "Void",
      "payment_status": "Unpaid",
      "cnt": 1
    },
    {
      "cc": "PRYRMB-SEK003",
      "status": "Draft",
      "payment_status": "Unpaid",
      "cnt": 1
    },
    {
      "cc": "PRYRMB-SEK003",
      "status": "Posted",
      "payment_status": "Paid",
      "cnt": 4
    },
    {
      "cc": "PRYRMB-STR002",
      "status": "Draft",
      "payment_status": "Unpaid",
      "cnt": 3
    },
    {
      "cc": "PRYRMB-STR002",
      "status": "Posted",
      "payment_status": "Paid",
      "cnt": 2
    }
  ],
  "petty_cash_by_cc": [
    {
      "tipe": "KELUAR",
      "status": "LUNAS",
      "cc": "<NULL>",
      "cnt": 1,
      "sum_nominal": 4000000
    },
    {
      "tipe": "KELUAR",
      "status": "LUNAS",
      "cc": "PRYRMB-GLC001",
      "cnt": 3,
      "sum_nominal": 216000000
    },
    {
      "tipe": "KELUAR",
      "status": "OUTSTANDING",
      "cc": "<NULL>",
      "cnt": 14,
      "sum_nominal": null
    },
    {
      "tipe": "KELUAR",
      "status": "PARTIAL",
      "cc": "<NULL>",
      "cnt": 2,
      "sum_nominal": 30000000
    },
    {
      "tipe": "KELUAR",
      "status": "PARTIAL",
      "cc": "PRYRMB-GLC001",
      "cnt": 2,
      "sum_nominal": 5642800
    },
    {
      "tipe": "KELUAR",
      "status": "PENDING",
      "cc": "<NULL>",
      "cnt": 2,
      "sum_nominal": null
    },
    {
      "tipe": "KELUAR",
      "status": "VOID",
      "cc": "<NULL>",
      "cnt": 6,
      "sum_nominal": null
    },
    {
      "tipe": "PERTANGGUNGJAWABAN",
      "status": "LUNAS",
      "cc": "<NULL>",
      "cnt": 4,
      "sum_nominal": null
    },
    {
      "tipe": "PERTANGGUNGJAWABAN",
      "status": "VOID",
      "cc": "<NULL>",
      "cnt": 3,
      "sum_nominal": null
    }
  ],
  "purchase_related_journals": [
    {
      "kode": "NOTA SISWANTO",
      "tanggal": "2026-09-14",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "NOTA SISWANTO",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 18000000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "NOTA SISWANTO",
      "tanggal": "2026-09-14",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "NOTA SISWANTO",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 0,
      "kredit": 18000000,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "PAYRMB-2609-008",
      "tanggal": "2026-09-14",
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "source_kode": "PAYRMB-2609-008",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "1125020",
      "coa_nama": "Dana Kerja / Uang Muka Operasional",
      "debit": 0,
      "kredit": 18000000,
      "line_cc": null,
      "vendor_kode": null
    },
    {
      "kode": "PAYRMB-2609-008",
      "tanggal": "2026-09-14",
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "source_kode": "PAYRMB-2609-008",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 18000000,
      "kredit": 0,
      "line_cc": null,
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-001",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-001",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 12000000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-001",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-001",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 0,
      "kredit": 12000000,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 1800000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 1000000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 3,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 2000000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 4,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 1750000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 5,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 3000000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 6,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 2500000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2609-002",
      "is_void": 0,
      "is_active": 1,
      "line_id": 7,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 0,
      "kredit": 12050000,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "PAYRMB-2609-009",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "source_kode": "PAYRMB-2609-009",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "1125020",
      "coa_nama": "Dana Kerja / Uang Muka Operasional",
      "debit": 0,
      "kredit": 12000000,
      "line_cc": null,
      "vendor_kode": null
    },
    {
      "kode": "PAYRMB-2609-009",
      "tanggal": "2026-09-15",
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "source_kode": "PAYRMB-2609-009",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 12000000,
      "kredit": 0,
      "line_cc": null,
      "vendor_kode": "SUPRMB-CAS006"
    },
    {
      "kode": "INVRMB-2610-001",
      "tanggal": "2026-10-08",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2610-001",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 2500000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-HID002"
    },
    {
      "kode": "INVRMB-2610-001",
      "tanggal": "2026-10-08",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2610-001",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "debit": 1500000,
      "kredit": 0,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-HID002"
    },
    {
      "kode": "INVRMB-2610-001",
      "tanggal": "2026-10-08",
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "source_kode": "INVRMB-2610-001",
      "is_void": 0,
      "is_active": 1,
      "line_id": 3,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 0,
      "kredit": 4000000,
      "line_cc": "PRYRMB-GLC001",
      "vendor_kode": "SUPRMB-HID002"
    },
    {
      "kode": "PAYRMB-2610-005",
      "tanggal": "2026-10-08",
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "source_kode": "PAYRMB-2610-005",
      "is_void": 0,
      "is_active": 1,
      "line_id": 1,
      "coa_kode": "1125020",
      "coa_nama": "Dana Kerja / Uang Muka Operasional",
      "debit": 0,
      "kredit": 4000000,
      "line_cc": null,
      "vendor_kode": null
    },
    {
      "kode": "PAYRMB-2610-005",
      "tanggal": "2026-10-08",
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "source_kode": "PAYRMB-2610-005",
      "is_void": 0,
      "is_active": 1,
      "line_id": 2,
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "debit": 4000000,
      "kredit": 0,
      "line_cc": null,
      "vendor_kode": "SUPRMB-HID002"
    }
  ]
}
```

### D.2. Settings Inventori/Aset/Pajak, Kategori Inventori, Lokasi, Ringkasan Item, Saldo Stok, Mutasi Ghost Movement, Kategori Aset, dan Jumlah Baris RAB/PO/FA (`steps/165/output.txt`, baris 5–826)

Output mentah utuh (bagian 1, baris 5–450):

```json
{
  "settings_inv_asset_tax": [
    {
      "key": "akun_hutang",
      "value": "2200010"
    },
    {
      "key": "akun_piutang",
      "value": "1120010"
    },
    {
      "key": "akun_rugi_pelepasan_aset",
      "value": "6670014"
    },
    {
      "key": "akun_tk_borongan",
      "value": "5500018"
    },
    {
      "key": "akun_tk_langsung",
      "value": "5500011"
    },
    {
      "key": "current_branch_id",
      "value": "10000"
    },
    {
      "key": "head_branch_id",
      "value": "10000"
    },
    {
      "key": "inv_allow_negative",
      "value": "0"
    },
    {
      "key": "inv_coa_hpp",
      "value": "5510010"
    },
    {
      "key": "inv_coa_persediaan",
      "value": "1140010"
    },
    {
      "key": "inv_enabled",
      "value": "0"
    },
    {
      "key": "modul_aset_aktif",
      "value": "1"
    },
    {
      "key": "modul_invoice_aktif",
      "value": "1"
    },
    {
      "key": "pkp_effective_date",
      "value": ""
    },
    {
      "key": "status_pkp",
      "value": "0"
    }
  ],
  "cost_centers": [
    {
      "kode": "KANTOR",
      "nama": "Kantor Pusat",
      "nilai_kontrak": 0,
      "status": "Aktif",
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "kode": "PRYRMB-GLC001",
      "nama": "GLCC - SERPONG",
      "nilai_kontrak": 21500000000,
      "status": "Aktif",
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "kode": "PRYRMB-SEK003",
      "nama": "SEKAT PARTISI",
      "nilai_kontrak": 3300000000,
      "status": "Aktif",
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "kode": "PRYRMB-STR002",
      "nama": "STRUKTUR LIFT",
      "nilai_kontrak": 38000000000,
      "status": "Aktif",
      "is_active": 1,
      "branch_id": 10000
    }
  ],
  "inv_categories": [
    {
      "kode": "KATRMB-XXX001",
      "nama": "ALAT KERJA DAN PERKAKAS KECIL (PROYEK)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX002",
      "nama": "PERLENGKAPAN HABIS PAKAI (PROYEK)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400011"
    },
    {
      "kode": "KATRMB-XXX003",
      "nama": "ALAT KERJA DAN PERKAKAS KECIL (WORKSHOP)",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4410010"
    },
    {
      "kode": "KATRMB-XXX004",
      "nama": "PERLENGKAPAN HABIS PAKAI (WORKSHOP)",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400012"
    },
    {
      "kode": "KATRMB-XXX005",
      "nama": "SEWA PERALATAN",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500014",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX006",
      "nama": "JASA & SUBKONTRAKTOR",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500012",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX007",
      "nama": "KONSUMSI LAPANGAN",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500020",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX008",
      "nama": "OPS PROYEK",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500025",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX009",
      "nama": "MATERIAL SITE PROYEK (SANITASI - AIR - PEMIPAAN)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX010",
      "nama": "MATERIAL SITE PROYEK (LISTRIK - KABEL - MCB - DAN SEJENISNYA)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX011",
      "nama": "MATERIAL SITE PROYEK (PEK. GYPSUM DAN SEJENIS)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX012",
      "nama": "MATERIAL SITE (PEKERJAAN CAT DAN SEJENIS)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "KATRMB-XXX013",
      "nama": "RETAIL (PERKAKAS/MATERIAL)",
      "coa_persediaan_kode": "1140013",
      "coa_hpp_kode": "5510014",
      "coa_penjualan_barang_kode": "4410012"
    },
    {
      "kode": "KATRMB-XXX014",
      "nama": "RETAIL FURNITURE JADI (STANDAR/LEPAS)",
      "coa_persediaan_kode": "1140014",
      "coa_hpp_kode": "5510015",
      "coa_penjualan_barang_kode": "4410013"
    },
    {
      "kode": "MAT-SITE",
      "nama": "MATERIAL SITE/PROYEK (BAHAN BANGUNAN)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "coa_penjualan_barang_kode": "4400010"
    },
    {
      "kode": "MAT-WS",
      "nama": "MATERIAL WORKSHOP",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "5510010",
      "coa_penjualan_barang_kode": "4410010"
    },
    {
      "kode": "UMUM",
      "nama": "UMUM",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "6630012",
      "coa_penjualan_barang_kode": "4420011"
    }
  ],
  "inv_locations": [
    {
      "kode": "LOCRMB-XXX001",
      "nama": "GUDANG WORKSHOP",
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "kode": "LOCRMB-XXX002",
      "nama": "GUDANG KANTOR",
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "kode": "LOCRMB-XXX003",
      "nama": "SITE WAREHOUSE",
      "is_active": 1,
      "branch_id": 10000
    }
  ],
  "inv_items_summary": [
    {
      "jenis": "FISIK",
      "is_active": 1,
      "cnt": 82,
      "has_wa": 0
    },
    {
      "jenis": "JASA",
      "is_active": 1,
      "cnt": 9,
      "has_wa": 0
    }
  ],
  "inv_stock_balances": [
    {
      "inv_item_kode": "ITMRMB-XXX0009",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-08 05:38:32",
      "version": 1,
      "created_at": "2026-10-08 05:38:32",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0010",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-08 05:38:32",
      "version": 1,
      "created_at": "2026-10-08 05:38:32",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0014",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-11 12:41:26",
      "version": 1,
      "created_at": "2026-10-11 12:41:26",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0022",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-19 03:44:08",
      "version": 1,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0023",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-19 03:44:08",
      "version": 1,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0024",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-19 03:44:08",
      "version": 1,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0025",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-19 03:44:08",
      "version": 1,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0029",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-19 03:44:08",
      "version": 1,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "inv_item_kode": "ITMRMB-XXX0030",
      "location_kode": "LOCRMB-XXX003",
      "branch_id": 10000,
      "stok_qty": 0.0,
      "stok_booking": 0.0,
      "updated_at": "2026-10-19 03:44:08",
      "version": 1,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "updated_by": null,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    }
  ],
  "inv_valuation_balances_cnt": [
    {
      "cnt": 0
    }
  ],
  "inv_lots_cnt": [
    {
      "cnt": 0
    }
  ],
  "inv_movements_and_lines": [
    {
      "kode": "IVMRMB-2609-00001",
      "tgl_transaksi": "2026-09-14",
      "jenis": "IN",
      "ref_dokumen": "INV-NOTA SISWANTO",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "qty": 150.0,
      "harga_satuan": 120000,
      "total": 18000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00002",
      "tgl_transaksi": "2026-09-14",
      "jenis": "OUT",
      "ref_dokumen": "INV-NOTA SISWANTO",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "qty": 150.0,
      "harga_satuan": 120000,
      "total": 18000000,
      "line_loc": null
    },
```

Output mentah utuh (bagian 2, `steps/165/output.txt` baris 451–826):

```json
    {
      "kode": "IVMRMB-2609-00003",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "qty": 100.0,
      "harga_satuan": 120000,
      "total": 12000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00004",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "qty": 100.0,
      "harga_satuan": 120000,
      "total": 12000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00005",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0023",
      "qty": 1.0,
      "harga_satuan": 1800000,
      "total": 1800000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00006",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0023",
      "qty": 1.0,
      "harga_satuan": 1800000,
      "total": 1800000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00007",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 2,
      "inv_item_kode": "ITMRMB-XXX0029",
      "qty": 1.0,
      "harga_satuan": 1000000,
      "total": 1000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00008",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 2,
      "inv_item_kode": "ITMRMB-XXX0029",
      "qty": 1.0,
      "harga_satuan": 1000000,
      "total": 1000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00009",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 3,
      "inv_item_kode": "ITMRMB-XXX0030",
      "qty": 1.0,
      "harga_satuan": 2000000,
      "total": 2000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00010",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 3,
      "inv_item_kode": "ITMRMB-XXX0030",
      "qty": 1.0,
      "harga_satuan": 2000000,
      "total": 2000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00011",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 4,
      "inv_item_kode": "ITMRMB-XXX0024",
      "qty": 1.0,
      "harga_satuan": 1750000,
      "total": 1750000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00012",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 4,
      "inv_item_kode": "ITMRMB-XXX0024",
      "qty": 1.0,
      "harga_satuan": 1750000,
      "total": 1750000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00013",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 5,
      "inv_item_kode": "ITMRMB-XXX0025",
      "qty": 2.0,
      "harga_satuan": 1500000,
      "total": 3000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00014",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 5,
      "inv_item_kode": "ITMRMB-XXX0025",
      "qty": 2.0,
      "harga_satuan": 1500000,
      "total": 3000000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00015",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 6,
      "inv_item_kode": "ITMRMB-XXX0022",
      "qty": 5.0,
      "harga_satuan": 500000,
      "total": 2500000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2609-00016",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 6,
      "inv_item_kode": "ITMRMB-XXX0022",
      "qty": 5.0,
      "harga_satuan": 500000,
      "total": 2500000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2610-00001",
      "tgl_transaksi": "2026-10-08",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0009",
      "qty": 1.0,
      "harga_satuan": 2500000,
      "total": 2500000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2610-00002",
      "tgl_transaksi": "2026-10-08",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 1,
      "inv_item_kode": "ITMRMB-XXX0009",
      "qty": 1.0,
      "harga_satuan": 2500000,
      "total": 2500000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2610-00003",
      "tgl_transaksi": "2026-10-08",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 2,
      "inv_item_kode": "ITMRMB-XXX0010",
      "qty": 1.0,
      "harga_satuan": 1500000,
      "total": 1500000,
      "line_loc": null
    },
    {
      "kode": "IVMRMB-2610-00004",
      "tgl_transaksi": "2026-10-08",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "hdr_loc": "LOCRMB-XXX003",
      "created_by": "system",
      "line_id": 2,
      "inv_item_kode": "ITMRMB-XXX0010",
      "qty": 1.0,
      "harga_satuan": 1500000,
      "total": 1500000,
      "line_loc": null
    }
  ],
  "asset_categories": [
    {
      "id": 1,
      "nama": "Peralatan & Mesin",
      "coa_kode": "1160010",
      "coa_akumulasi": "1160011",
      "coa_beban": "6650010",
      "metode": "SL",
      "is_active": 1,
      "created_at": "2026-09-20 00:08:39",
      "created_by": "seed_coa_v13",
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "branch_id": 10000,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 2,
      "nama": "Kendaraan",
      "coa_kode": "1160020",
      "coa_akumulasi": "1160021",
      "coa_beban": "6650011",
      "metode": "SL",
      "is_active": 1,
      "created_at": "2026-09-20 00:08:39",
      "created_by": "seed_coa_v13",
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "branch_id": 10000,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 3,
      "nama": "Inventaris Kantor",
      "coa_kode": "1160030",
      "coa_akumulasi": "1160031",
      "coa_beban": "6650012",
      "metode": "SL",
      "is_active": 1,
      "created_at": "2026-09-20 00:08:39",
      "created_by": "seed_coa_v13",
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "branch_id": 10000,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 4,
      "nama": "Software & Lisensi",
      "coa_kode": "1165010",
      "coa_akumulasi": "1165011",
      "coa_beban": "6650013",
      "metode": "SL",
      "is_active": 1,
      "created_at": "2026-09-20 00:08:39",
      "created_by": "seed_coa_v13",
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "branch_id": 10000,
      "anchor_1": null,
      "anchor_2": null,
      "link_01": null,
      "link_02": null
    }
  ],
  "rab_and_po_counts": {
    "rab_project": 0,
    "rab_version": 0,
    "rab_fase": 0,
    "rab_kelompok": 0,
    "rab_item": 0,
    "rab_komponen": 0,
    "purchase_orders": 0,
    "purchase_order_lines": 0,
    "fixed_assets": 0,
    "depreciation_schedule": 0
  }
}
```

### D.3. Reproduksi Angka Profitabilitas Proyek, Serapan Kas Proyek, Unpaid AP, dan DP Terbuka

Output mentah utuh query JSON (`gl_prof`, `unpaid_pi`, `incurred_gl`, `dp_rows`):

```json
{
  "gl_prof": [
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "2200010",
      "coa_nama": "Hutang Usaha",
      "anchor_1": "ROLE_PAYABLE_TRADE",
      "anchor_2": "",
      "normal_balance": "K",
      "category_kode": "2",
      "report_type": "BS",
      "debit_sen": 0,
      "kredit_sen": 46050000
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_BAHAN",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 46050000,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 3962400000,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500015",
      "coa_nama": "Beban Mobilisasi & Demobilisasi",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 50000000,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500020",
      "coa_nama": "Beban Akomodasi, Transportasi & Konsumsi Tim Proyek",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 120000000,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500025",
      "coa_nama": "Beban OPS proyek",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 50000000,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "6630012",
      "coa_nama": "Beban Alat Tulis & Perlengkapan",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "anchor_2": "PILAR_OPS",
      "normal_balance": "D",
      "category_kode": "6",
      "report_type": "PL",
      "debit_sen": 1642800,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-SEK003",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 648700000,
      "kredit_sen": 0
    },
    {
      "cost_center": "PRYRMB-STR002",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "normal_balance": "D",
      "category_kode": "5",
      "report_type": "PL",
      "debit_sen": 1249250000,
      "kredit_sen": 0
    }
  ],
  "unpaid_pi": [
    {
      "kode": "INVRMB-2609-002",
      "header_cc": "PRYRMB-GLC001",
      "total": 12050000,
      "paid_sen": 0
    }
  ],
  "incurred_gl": [
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500010",
      "coa_nama": "Beban Material Proyek",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_BAHAN",
      "cat_kode": "5",
      "d": 46050000,
      "k": 0,
      "net_d": 46050000
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "cat_kode": "5",
      "d": 3962400000,
      "k": 0,
      "net_d": 3962400000
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500015",
      "coa_nama": "Beban Mobilisasi & Demobilisasi",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "cat_kode": "5",
      "d": 50000000,
      "k": 0,
      "net_d": 50000000
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500020",
      "coa_nama": "Beban Akomodasi, Transportasi & Konsumsi Tim Proyek",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "cat_kode": "5",
      "d": 120000000,
      "k": 0,
      "net_d": 120000000
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "5500025",
      "coa_nama": "Beban OPS proyek",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_OPS",
      "cat_kode": "5",
      "d": 50000000,
      "k": 0,
      "net_d": 50000000
    },
    {
      "cost_center": "PRYRMB-GLC001",
      "coa_kode": "6630012",
      "coa_nama": "Beban Alat Tulis & Perlengkapan",
      "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
      "anchor_2": "PILAR_OPS",
      "cat_kode": "6",
      "d": 1642800,
      "k": 0,
      "net_d": 1642800
    },
    {
      "cost_center": "PRYRMB-SEK003",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "cat_kode": "5",
      "d": 648700000,
      "k": 0,
      "net_d": 648700000
    },
    {
      "cost_center": "PRYRMB-STR002",
      "coa_kode": "5500011",
      "coa_nama": "Beban Upah Tukang Harian",
      "anchor_1": "ROLE_COGS",
      "anchor_2": "PILAR_UPAH",
      "cat_kode": "5",
      "d": 1249250000,
      "k": 0,
      "net_d": 1249250000
    }
  ],
  "dp_rows": [
    {
      "kode": "DPRMB-2609-0001",
      "tanggal": "2026-09-12",
      "customer_kode": "CLNRMB-GRA001",
      "nominal_total": 8600000000,
      "status": "POSTED",
      "anchor_1": "DP",
      "anchor_2": "OPEN",
      "link_01": null
    }
  ]
}
```
