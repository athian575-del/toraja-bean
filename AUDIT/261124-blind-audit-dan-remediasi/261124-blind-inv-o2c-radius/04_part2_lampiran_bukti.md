# Lampiran Bukti Mentah — Audit Observasi Tahap 04 (Strict Read-Only)

**Laporan Utama:** [04_persediaan_opname_transfer_dan_o2c_hpp.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_inv_o2c_radius/04_persediaan_opname_transfer_dan_o2c_hpp.md)  
**Catatan Integritas:** Seluruh output di bawah ini merupakan keluaran mentah utuh tanpa pemotongan (`"..."`) atau peringkasan.

---

## Bagian A — Gerbang Keselamatan Pra-Audit (Proses Lokal, SHA256 Baseline, `git status`)

### A.1 Pemeriksaan Proses Lokal + SHA256 + `git status` Mentah
Perintah:
```powershell
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|main\.py|vite|node' } | Select-Object ProcessId, Name, CommandLine | Format-List; Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:04:28+07:00
Completed At: 2026-11-24T14:04:31+07:00
Command exited with code 0.

Command output:


ProcessId   : 17984
Name        : ChatGPT.exe
CommandLine : "C:\Program Files\WindowsApps\OpenAI.Codex_26.1117.4957.0_x64__2p2nqsd0c76g0\app\ChatGPT.exe" 
              --type=utility --utility-sub-type=node.mojom.NodeService --lang=en-US --service-sandbox-type=none 
              --video-capture-use-gpu-memory-buffer --standard-schemes=app,codex-sandbox 
              --service-worker-schemes=codex-sandbox --secure-schemes=app,codex-sandbox 
              --fetch-schemes=app,codex-sandbox --cors-schemes=codex-sandbox --streaming-schemes=app,codex-sandbox 
              --code-cache-schemes=app --no-pre-read-main-dll 
              --metrics-shmem-handle=5432,i,17385353590379356387,26753924127981899,524288 
              --field-trial-handle=2388,i,5625330069167361290,18351121363971841136,262144 --enable-features=DevToolsWeb
              MCPSupport,DocumentPolicyIncludeJSCallStacksInCrashReports,ReportStuckThrottle --disable-features=ApiGlic
              Private,DropInputEventsWhilePaintHolding,OwlNativeCaret,WebUIOmniboxAimPopup,WebUIOmniboxPopup 
              --variations-seed-version --pseudonymization-salt-handle=2392,i,234900026395789207,9800214372981598427,4 
              --trace-process-track-uuid=3190708992871164437 --mojo-platform-channel-handle=5440 /prefetch:14

ProcessId   : 2208
Name        : codex.exe
CommandLine : "C:\Program Files\WindowsApps\OpenAI.Codex_26.1117.4957.0_x64__2p2nqsd0c76g0\app\resources\codex.exe" -c 
              features.code_mode_host=true app-server --analytics-default-enabled -c features.prefer_mxc=true -c 
              plugins.codex-app-tools@openai-bundled.mcp_servers.codex_app.enabled=true -c 
              features.windows_sandbox_service=true --plugin-mcp-launch-cwd unified-computer-use@openai-bundled 
              cua_repl C:\Users\athia\.codex --mcp-launch-cwd node_repl "C:\Program Files\WindowsApps\OpenAI.Codex_26.1
              117.4957.0_x64__2p2nqsd0c76g0\app\resources\cua_node\bin\node_repl.exe" C:\Users\athia\.codex 
              --mcp-launch-cwd artifact_session "C:\Program Files\WindowsApps\OpenAI.Codex_26.1117.4957.0_x64__2p2nqsd0
              c76g0\app\resources\cua_node\bin\node_repl.exe" C:\Users\athia\.codex

ProcessId   : 23956
Name        : ChatGPT.exe
CommandLine : "C:\Program Files\WindowsApps\OpenAI.Codex_26.1117.4957.0_x64__2p2nqsd0c76g0\app\ChatGPT.exe" 
              --type=utility --utility-sub-type=node.mojom.NodeService --lang=en-US --service-sandbox-type=none 
              --video-capture-use-gpu-memory-buffer --standard-schemes=app,codex-sandbox 
              --service-worker-schemes=codex-sandbox --secure-schemes=app,codex-sandbox 
              --fetch-schemes=app,codex-sandbox --cors-schemes=codex-sandbox --streaming-schemes=app,codex-sandbox 
              --code-cache-schemes=app --no-pre-read-main-dll 
              --metrics-shmem-handle=7276,i,14164040604579578191,2459419820596157672,524288 
              --field-trial-handle=2388,i,5625330069167361290,18351121363971841136,262144 --enable-features=DevToolsWeb
              MCPSupport,DocumentPolicyIncludeJSCallStacksInCrashReports,ReportStuckThrottle --disable-features=ApiGlic
              Private,DropInputEventsWhilePaintHolding,OwlNativeCaret,WebUIOmniboxAimPopup,WebUIOmniboxPopup 
              --variations-seed-version --pseudonymization-salt-handle=2392,i,234900026395789207,9800214372981598427,4 
              --trace-process-track-uuid=3190708995682289984 --mojo-platform-channel-handle=6768 /prefetch:14

ProcessId   : 18504
Name        : codex-computer-use-swift.exe
CommandLine : "C:\Program Files\WindowsApps\OpenAI.Codex_26.1117.4957.0_x64__2p2nqsd0c76g0\app\resources\cua_node\bin\n
              ode_modules\@oai\sky\bin\windows\swift\x64\codex-computer-use-swift.exe" --parent-pid 23256

ProcessId   : 20352
Name        : node.exe
CommandLine : "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\
              dependencies\node\bin\node.exe" "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_2
              6.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\@oai\artifact-tool\dist\artifact-session\h
              ost-daemon.mjs"

ProcessId   : 4388
Name        : Antigravity IDE.exe
CommandLine : "C:\Users\athia\AppData\Local\Programs\Antigravity IDE\Antigravity IDE.exe" --type=utility 
              --utility-sub-type=node.mojom.NodeService --lang=en-US --service-sandbox-type=none 
              --video-capture-use-gpu-memory-buffer --user-data-dir="C:\Users\athia\AppData\Roaming\Antigravity IDE" 
              --standard-schemes=vscode-webview,vscode-file --enable-sandbox 
              --secure-schemes=vscode-webview,vscode-file --cors-schemes=vscode-webview,vscode-file 
              --fetch-schemes=vscode-webview,vscode-file --service-worker-schemes=vscode-webview 
              --code-cache-schemes=vscode-webview,vscode-file 
              --field-trial-handle=1804,i,10859854125154044782,7870418689751751396,262144 --enable-features=DocumentPol
              icyIncludeJSCallStacksInCrashReports,EarlyEstablishGpuChannel,EnableTransparentHwndEnlargement,EstablishG
              puChannelAsync,PdfUseShowSaveFilePicker --disable-features=CalculateNativeWinOcclusion,LocalNetworkAccess
              Checks,ScreenAIOCREnabled,SpareRendererForSitePerProcess,TraceSiteInstanceGetProcessCreation 
              --variations-seed-version --trace-process-track-uuid=3190708991934122588 
              --mojo-platform-channel-handle=4592 /prefetch:14

ProcessId   : 5860
Name        : Antigravity IDE.exe
CommandLine : "C:\Users\athia\AppData\Local\Programs\Antigravity IDE\Antigravity IDE.exe" --type=utility 
              --utility-sub-type=node.mojom.NodeService --lang=en-US --service-sandbox-type=none 
              --dns-result-order=ipv4first --experimental-network-inspection --inspect-port=0 
              --video-capture-use-gpu-memory-buffer --user-data-dir="C:\Users\athia\AppData\Roaming\Antigravity IDE" 
              --standard-schemes=vscode-webview,vscode-file --enable-sandbox 
              --secure-schemes=vscode-webview,vscode-file --cors-schemes=vscode-webview,vscode-file 
              --fetch-schemes=vscode-webview,vscode-file --service-worker-schemes=vscode-webview 
              --code-cache-schemes=vscode-webview,vscode-file 
              --field-trial-handle=1804,i,10859854125154044782,7870418689751751396,262144 --enable-features=DocumentPol
              icyIncludeJSCallStacksInCrashReports,EarlyEstablishGpuChannel,EnableTransparentHwndEnlargement,EstablishG
              puChannelAsync,PdfUseShowSaveFilePicker --disable-features=CalculateNativeWinOcclusion,LocalNetworkAccess
              Checks,ScreenAIOCREnabled,SpareRendererForSitePerProcess,TraceSiteInstanceGetProcessCreation 
              --variations-seed-version --trace-process-track-uuid=3190708992871164437 
              --mojo-platform-channel-handle=4824 /prefetch:14

ProcessId   : 14744
Name        : Antigravity IDE.exe
CommandLine : "C:\Users\athia\AppData\Local\Programs\Antigravity IDE\Antigravity IDE.exe" --type=utility 
              --utility-sub-type=node.mojom.NodeService --lang=en-US --service-sandbox-type=none 
              --video-capture-use-gpu-memory-buffer --user-data-dir="C:\Users\athia\AppData\Roaming\Antigravity IDE" 
              --standard-schemes=vscode-webview,vscode-file --enable-sandbox 
              --secure-schemes=vscode-webview,vscode-file --cors-schemes=vscode-webview,vscode-file 
              --fetch-schemes=vscode-webview,vscode-file --service-worker-schemes=vscode-webview 
              --code-cache-schemes=vscode-webview,vscode-file 
              --field-trial-handle=1804,i,10859854125154044782,7870418689751751396,262144 --enable-features=DocumentPol
              icyIncludeJSCallStacksInCrashReports,EarlyEstablishGpuChannel,EnableTransparentHwndEnlargement,EstablishG
              puChannelAsync,PdfUseShowSaveFilePicker --disable-features=CalculateNativeWinOcclusion,LocalNetworkAccess
              Checks,ScreenAIOCREnabled,SpareRendererForSitePerProcess,TraceSiteInstanceGetProcessCreation 
              --variations-seed-version --trace-process-track-uuid=3190708993808206286 
              --mojo-platform-channel-handle=4200 /prefetch:14

ProcessId   : 24516
Name        : Antigravity IDE.exe
CommandLine : "C:\Users\athia\AppData\Local\Programs\Antigravity IDE\Antigravity IDE.exe" --type=utility 
              --utility-sub-type=node.mojom.NodeService --lang=en-US --service-sandbox-type=none 
              --video-capture-use-gpu-memory-buffer --user-data-dir="C:\Users\athia\AppData\Roaming\Antigravity IDE" 
              --standard-schemes=vscode-webview,vscode-file --enable-sandbox 
              --secure-schemes=vscode-webview,vscode-file --cors-schemes=vscode-webview,vscode-file 
              --fetch-schemes=vscode-webview,vscode-file --service-worker-schemes=vscode-webview 
              --code-cache-schemes=vscode-webview,vscode-file 
              --field-trial-handle=1804,i,10859854125154044782,7870418689751751396,262144 --enable-features=DocumentPol
              icyIncludeJSCallStacksInCrashReports,EarlyEstablishGpuChannel,EnableTransparentHwndEnlargement,EstablishG
              puChannelAsync,PdfUseShowSaveFilePicker --disable-features=CalculateNativeWinOcclusion,LocalNetworkAccess
              Checks,ScreenAIOCREnabled,SpareRendererForSitePerProcess,TraceSiteInstanceGetProcessCreation 
              --variations-seed-version --trace-process-track-uuid=3190708994745248135 
              --mojo-platform-channel-handle=3168 /prefetch:14

ProcessId   : 16132
Name        : Antigravity IDE.exe
CommandLine : "C:\Users\athia\AppData\Local\Programs\Antigravity IDE\Antigravity IDE.exe" 
              "c:\Users\athia\AppData\Local\Programs\Antigravity 
              IDE\resources\app\extensions\json-language-features\server\dist\node\jsonServerMain" --node-ipc 
              --clientProcessId=5860

ProcessId   : 7636
Name        : cmd.exe
CommandLine : C:\WINDOWS\system32\cmd.exe /c ""C:\Program Files\nodejs\npx.cmd" -y @modelcontextprotocol/server-github"

ProcessId   : 24708
Name        : node.exe
CommandLine : "C:\Program Files\nodejs\\node.exe"  "C:\Program Files\nodejs\\node_modules\npm\bin\npx-cli.js" -y 
              @modelcontextprotocol/server-github

ProcessId   : 20332
Name        : node.exe
CommandLine : "node"   "C:\Users\athia\AppData\Local\npm-cache\_npx\3dfbf5a9eea4a1b3\node_modules\.bin\\..\@modelcontex
              tprotocol\server-github\dist\index.js" 

ProcessId   : 10188
Name        : Antigravity IDE.exe
CommandLine : "C:\Users\athia\AppData\Local\Programs\Antigravity IDE\Antigravity IDE.exe" 
              "c:\Users\athia\AppData\Local\Programs\Antigravity 
              IDE\resources\app\extensions\markdown-language-features\dist\serverWorkerMain" --node-ipc 
              --clientProcessId=5860

ProcessId   : 25528
Name        : powershell.exe
CommandLine : C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -Command "try { $OutputEncoding = 
              [System.Text.UTF8Encoding]::new($false); [Console]::OutputEncoding = $OutputEncoding } catch {}; 
              Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|main\.py|vite|node' } | 
              Select-Object ProcessId, Name, CommandLine | Format-List; Get-FileHash \"dbx\coffee - REMBRANDT.db\" 
              -Algorithm SHA256 | Format-List; git status"





Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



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
	deleted:    PIXELARTZEN - Copy/assets/zen_sanctuary_fhd_16_9.jpg
	deleted:    PIXELARTZEN - Copy/assets/zen_sanctuary_fhd_16_9.png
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
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.570.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.590.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.610.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.630.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.675.png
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
	modified:   frontend-v2/src/pages/InventoryStocktakePage.jsx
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
```

### A.2 Pemeriksaan Proses Lokal Spesifik (`uvicorn|main\.py|vite`) & Verifikasi Hash
Perintah:
```powershell
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|main\.py|vite' } | Select-Object ProcessId, Name, CommandLine | Format-List; Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; Get-ChildItem "audit_reportslind_inv_o2c_radius" -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:04:36+07:00
Completed At: 2026-11-24T14:04:39+07:00
Command exited with code 1.

Command output:


ProcessId   : 192
Name        : powershell.exe
CommandLine : C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -Command "try { $OutputEncoding = 
              [System.Text.UTF8Encoding]::new($false); [Console]::OutputEncoding = $OutputEncoding } catch {}; 
              Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|main\.py|vite' } | 
              Select-Object ProcessId, Name, CommandLine | Format-List; Get-FileHash \"dbx\coffee - REMBRANDT.db\" 
              -Algorithm SHA256 | Format-List; Get-ChildItem \"audit_reports\blind_inv_o2c_radius\" -ErrorAction 
              SilentlyContinue | Select-Object Name, Length, LastWriteTime"





Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## Bagian B — Peta Pemanggil (Caller Map) & Referensi Simbol Persediaan/O2C

### B.1 Caller Map Fungsi Bersama (`core/inventory_valuation.py` & `_void_movement_core`)
Perintah:
```powershell
$dirs = @("core", "routes", "services") | Where-Object { Test-Path $_ }; Get-ChildItem -Path $dirs -Recurse -Filter "*.py" | Select-String -Pattern "execute_invoice_inventory_flow|issue_value|apply_issue|reverse_movement_value|reconcile_valuation_balances|_void_movement_core|receive_value" | ForEach-Object { "$($_.Path.Replace((Get-Location).Path + '', '')):$($_.LineNumber):$($_.Line.Trim())" }
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:04:53+07:00
Completed At: 2026-11-24T14:04:56+07:00
Command exited with code 0.

Command output:
core\inventory_valuation.py:190:def receive_value(c, item_kode: str, branch_id: int, qty: Any, total_value_sen: int,
core\inventory_valuation.py:256:def issue_value(c, item_kode: str, branch_id: int, qty: Any,
core\inventory_valuation.py:314:def reverse_movement_value(c, original_movement_kode: str, actor: str = 'system'):
core\inventory_valuation.py:381:"""Wrapper untuk backward compatibility dengan receive_value."""
core\inventory_valuation.py:382:res = receive_value(c, item_kode, branch_id, qty, total_cost_sen)
core\inventory_valuation.py:401:def apply_issue(c, item_kode: str, branch_id: int, qty: float) -> dict:
core\inventory_valuation.py:402:"""Wrapper untuk backward compatibility dengan issue_value."""
core\inventory_valuation.py:403:val_sen = issue_value(c, item_kode, branch_id, qty)
core\inventory_valuation.py:445:cogs_sen = issue_value(c, item_kode, branch_id, abs(diff_qty))
core\inventory_valuation.py:475:def reconcile_valuation_balances(c, branch_id: Optional[int] = None) -> List[Dict[str, Any]]:
core\inventory_valuation.py:984:def execute_invoice_inventory_flow(
core\inventory_valuation.py:1000:4. Integrasi Valuasi Moving Weighted Average (PSAK 14) via apply_receipt / issue_value.
core\inventory_valuation.py:1283:hpp_line = issue_value(c, item["kode"], branch_id, qty_out, source_type="sales", source_kode=invoice_kode, actor=actor)
routes\direct_sales_api.py:14:#   - Pemotongan stok fisik & valuasi via execute_invoice_inventory_flow (direction='OUT')
routes\direct_sales_api.py:47:from core.inventory_valuation import execute_invoice_inventory_flow
routes\direct_sales_api.py:48:from routes.inventory_api import _void_movement_core
routes\direct_sales_api.py:403:execute_invoice_inventory_flow(
routes\direct_sales_api.py:905:- Mengembalikan stok fisik & valuasi persediaan (_void_movement_core).
routes\direct_sales_api.py:965:_void_movement_core(
routes\inventory_api.py:37:apply_receipt, apply_issue, issue_value, reconcile_valuation_balances,
routes\inventory_api.py:38:reverse_movement_value, get_valuation_unit_cost_sen, get_branch_valuation,
routes\inventory_api.py:1224:val_res = apply_issue(c, item_kode=item["kode"], branch_id=branch_id, qty=qty_needed)
routes\inventory_api.py:1357:def _void_movement_core(
routes\inventory_api.py:1429:reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)
routes\inventory_api.py:1526:_void_movement_core(c, movement_kode=kode, void_reason=body.void_reason, branch_id=branch_id, void_by=user["username"])
routes\inventory_api.py:1846:amount_sen = issue_value(
routes\inventory_api.py:1952:discrepancies = reconcile_valuation_balances(c, bid)
routes\inventory_api.py:2011:reverse_movement_value(c, original_movement_kode=mv["kode"], actor=actor)
routes\inventory_return_api.py:32:reverse_movement_value,
routes\inventory_return_api.py:270:# Valuator: apply_receipt (WS-2 wiring — receive_value → WA update)
routes\inventory_return_api.py:322:2. reverse_movement_value → valuation dikembalikan
routes\inventory_return_api.py:386:reverse_movement_value(c, original_movement_kode=mv_kode, actor=actor)
routes\purchase_api.py:30:from routes.inventory_api import _void_movement_core
routes\purchase_api.py:35:from core.inventory_valuation import apply_receipt, execute_invoice_inventory_flow
routes\purchase_api.py:788:# [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
routes\purchase_api.py:898:execute_invoice_inventory_flow(
routes\purchase_api.py:1105:# Guard Blok A removed because _void_movement_core cascade-voids movements and their auto-generated
routes\purchase_api.py:1107:# from being voided. Physical stock availability is strictly enforced by _void_movement_core and Guard Blok B.
routes\purchase_api.py:1145:# _void_movement_core kini mewajibkan branch_id (drift antar file
routes\purchase_api.py:1147:_void_movement_core(
routes\purchase_api.py:2152:# [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
routes\purchase_api.py:2252:execute_invoice_inventory_flow(
routes\sales_api.py:27:from routes.inventory_api import _void_movement_core
routes\sales_api.py:31:from core.inventory_valuation import issue_value, get_valuation_unit_cost_sen, execute_invoice_inventory_flow
routes\sales_api.py:779:# [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
routes\sales_api.py:825:# hpp_line = issue_value(c, item["kode"], get_current_branch_id(c), qty_out, source_type="sales", source_kode=no_inv, actor=actor_id)
routes\sales_api.py:859:execute_invoice_inventory_flow(
routes\sales_api.py:1166:# FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
routes\sales_api.py:1169:_void_movement_core(
```

### B.2 Pengecekan Pemanggil `apply_stocktake`
Perintah:
```powershell
$dirs = @("core", "routes", "services") | Where-Object { Test-Path $_ }; Get-ChildItem -Path $dirs -Recurse -Filter "*.py" | Select-String -Pattern "apply_stocktake" | ForEach-Object { "$($_.Path.Replace((Get-Location).Path + '', '')):$($_.LineNumber):$($_.Line.Trim())" }
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:06:50+07:00
Completed At: 2026-11-24T14:06:53+07:00
Command exited with code 0.

No output from the command.
```

### B.3 Referensi `inv_lots`, `lot_id`, `inv_stocktakes`, `inv_valuation_balances`, `inv_stock_balances`
Perintah:
```powershell
$dirs = @("core", "routes", "services") | Where-Object { Test-Path $_ }; Get-ChildItem -Path $dirs -Recurse -Filter "*.py" | Select-String -Pattern "inv_lots|lot_id|inv_stocktakes|inv_valuation_balances|inv_stock_balances" | ForEach-Object { "$($_.Path.Replace((Get-Location).Path + '', '')):$($_.LineNumber):$($_.Line.Trim())" }
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:05:11+07:00
Completed At: 2026-11-24T14:05:14+07:00
Command exited with code 0.

Command output:
core\inventory_valuation.py:4:# (sen) backed by `inv_valuation_balances`.
core\inventory_valuation.py:112:"SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
core\inventory_valuation.py:124:"SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
core\inventory_valuation.py:145:"FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
core\inventory_valuation.py:150:"INSERT INTO inv_valuation_balances "
core\inventory_valuation.py:158:"FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
core\inventory_valuation.py:172:"SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
core\inventory_valuation.py:228:"UPDATE inv_valuation_balances SET "
core\inventory_valuation.py:300:"UPDATE inv_valuation_balances SET "
core\inventory_valuation.py:308:# [FIX-AUDIT] Nilai WA per cabang dipertahankan murni di inv_valuation_balances, jangan cemari tabel master global.
core\inventory_valuation.py:362:"UPDATE inv_valuation_balances SET "
core\inventory_valuation.py:504:FROM inv_valuation_balances
core\inventory_valuation.py:509:FROM inv_stock_balances
core\inventory_valuation.py:551:FROM inv_stock_balances s
core\inventory_valuation.py:580:FROM inv_valuation_balances v
core\inventory_valuation.py:626:LEFT JOIN inv_stock_balances s
core\inventory_valuation.py:629:LEFT JOIN inv_valuation_balances v
core\inventory_valuation.py:863:Mutasi saldo stok fisik per lokasi di inv_stock_balances menggunakan aritmetika Decimal
core\inventory_valuation.py:870:"SELECT stok_qty FROM inv_stock_balances "
core\inventory_valuation.py:892:"INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty, updated_at) "
core\inventory_valuation.py:900:"INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
core\inventory_valuation.py:912:lot_id: int,
core\inventory_valuation.py:923:Mutasi sisa kuota lot di inv_lots menggunakan aritmetika Decimal terkuantisasi 6 desimal
core\inventory_valuation.py:927:c.lock_transaction_key(f"inventory-lot:{branch_id}:{lot_id}")
core\inventory_valuation.py:930:"SELECT id, no_lot, qty_awal, qty_sisa FROM inv_lots WHERE id = ? AND branch_id = ?",
core\inventory_valuation.py:931:(lot_id, branch_id),
core\inventory_valuation.py:936:missing_detail or f"Lot ID {lot_id} tidak ditemukan pada cabang {branch_id}.",
core\inventory_valuation.py:945:or f"Sisa kuota lot '{lot['no_lot']}' (ID {lot_id}) tidak mencukupi. Tersedia: {old_sisa}, Diminta: {abs(delta)}",
core\inventory_valuation.py:954:insufficient_detail or f"Kuota awal lot '{lot['no_lot']}' (ID {lot_id}) tidak boleh negatif.",
core\inventory_valuation.py:957:"UPDATE inv_lots SET qty_awal = ?, qty_sisa = ?, expired_date = COALESCE(?, expired_date) "
core\inventory_valuation.py:959:(float(new_awal), float(new_sisa), expired_date, lot_id, branch_id),
core\inventory_valuation.py:963:"UPDATE inv_lots SET qty_sisa = ?, expired_date = COALESCE(?, expired_date) "
core\inventory_valuation.py:965:(float(new_sisa), expired_date, lot_id, branch_id),
core\inventory_valuation.py:972:Update saldo fisik persediaan di inv_stock_balances (UPSERT) berbasis Decimal.
core\inventory_valuation.py:998:2. Pergerakan FISIK normal (IN/OUT) dengan upsert/update inv_stock_balances dan inv_lots.
core\inventory_valuation.py:1034:lot_id = line.get("lot_id")
core\inventory_valuation.py:1101:(header_kode, id, inv_item_kode, lot_id,
core\inventory_valuation.py:1104:(no_mv, line_id, item["kode"], lot_id,
core\inventory_valuation.py:1108:# 7. Update stok_qty di inv_stock_balances
core\inventory_valuation.py:1117:# 8. Update qty_sisa di inv_lots jika lot_id ada
core\inventory_valuation.py:1118:if lot_id is not None:
core\inventory_valuation.py:1121:lot_id=lot_id,
core\inventory_valuation.py:1147:(header_kode, id, inv_item_kode, lot_id,
core\inventory_valuation.py:1150:(no_mv_in, line_id, item["kode"], lot_id,
core\inventory_valuation.py:1160:if lot_id is not None:
core\inventory_valuation.py:1163:lot_id=lot_id,
core\inventory_valuation.py:1184:(header_kode, id, inv_item_kode, lot_id,
core\inventory_valuation.py:1187:(no_mv_out, line_id, item["kode"], lot_id,
core\inventory_valuation.py:1198:if lot_id is not None:
core\inventory_valuation.py:1201:lot_id=lot_id,
core\inventory_valuation.py:1230:lot_id = line.get("lot_id")
core\inventory_valuation.py:1236:"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
core\inventory_valuation.py:1289:(header_kode, id, inv_item_kode, lot_id,
core\inventory_valuation.py:1292:(no_mv, line_id, item["kode"], lot_id,
core\inventory_valuation.py:1296:# 8. Update stok_qty di inv_stock_balances (Anti-TOCTOU Concurrency Guard berbasis Decimal)
core\inventory_valuation.py:1309:if lot_id is not None:
core\inventory_valuation.py:1312:lot_id=lot_id,
core\inventory_valuation.py:1316:insufficient_detail=f"Sisa kuota lot ID {lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
core\inventory_valuation.py:1318:missing_detail=f"Sisa kuota lot ID {lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
core\database\verifier.py:40:"sales_invoice_lines": ["inv_item_kode", "lot_id", "qty", "satuan"], # DBV-80
core\database\verifier.py:55:"inv_valuation_balances": ["inv_item_kode", "branch_id", "qty_on_hand", "inventory_value_sen"], # DBV-81
routes\annual_closing_routes.py:217:(SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT')
routes\direct_sales_api.py:397:"lot_id": getattr(p_line["line"], "lot_id", None),
routes\inventory_api.py:193:EXISTS (SELECT 1 FROM inv_stock_balances sb
routes\inventory_api.py:196:OR EXISTS (SELECT 1 FROM inv_valuation_balances vb
routes\inventory_api.py:416:LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
routes\inventory_api.py:507:LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
routes\inventory_api.py:518:SELECT 1 FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) UNION ALL
routes\inventory_api.py:519:SELECT 1 FROM inv_lots WHERE inv_item_kode = ? UNION ALL
routes\inventory_api.py:591:SELECT 1 FROM inv_stock_balances
routes\inventory_api.py:594:SELECT 1 FROM inv_valuation_balances
routes\inventory_api.py:615:SELECT 1 FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) UNION ALL
routes\inventory_api.py:616:SELECT 1 FROM inv_lots WHERE inv_item_kode = ? UNION ALL
routes\inventory_api.py:666:"SELECT stok_qty, stok_booking FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) LIMIT 1",
routes\inventory_api.py:676:"SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode = ? AND (qty_on_hand != 0 OR inventory_value_sen != 0) LIMIT 1",
routes\inventory_api.py:686:"SELECT COALESCE(SUM(qty_sisa), 0) FROM inv_lots WHERE inv_item_kode = ?",
routes\inventory_api.py:713:#  inv_lots
routes\inventory_api.py:721:c.execute("SELECT * FROM inv_lots WHERE branch_id = ? ORDER BY id LIMIT ? OFFSET ?", (branch_id, limit, offset))
routes\inventory_api.py:739:"INSERT INTO inv_lots "
routes\inventory_api.py:758:c.execute("SELECT * FROM inv_lots WHERE id = ? AND branch_id = ?", (id, branch_id))
routes\inventory_api.py:774:c.execute("SELECT id FROM inv_lots WHERE id = ? AND branch_id = ?", (id, branch_id))
routes\inventory_api.py:784:"UPDATE inv_lots "
routes\inventory_api.py:813:LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
routes\inventory_api.py:814:LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
routes\inventory_api.py:864:LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
routes\inventory_api.py:865:LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
routes\inventory_api.py:878:"SELECT id AS lot_id, no_lot, expired_date, qty_sisa "
routes\inventory_api.py:879:"FROM inv_lots "
routes\inventory_api.py:892:"lot_id": l["lot_id"],
routes\inventory_api.py:1048:"SELECT ml.id, ml.inv_item_kode, ml.lot_id, ml.qty, "
routes\inventory_api.py:1053:"LEFT JOIN inv_lots il  ON il.id = ml.lot_id "
routes\inventory_api.py:1151:"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\inventory_api.py:1160:"SELECT SUM(stok_qty) as total FROM inv_stock_balances WHERE inv_item_kode = ? AND branch_id = ?",
routes\inventory_api.py:1174:"SELECT id, qty_awal, qty_sisa, branch_id FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ?",
routes\inventory_api.py:1183:lot_id=lot["id"],
routes\inventory_api.py:1189:lot_id = lot["id"]
routes\inventory_api.py:1191:lot_id = c.execute(
routes\inventory_api.py:1192:"INSERT INTO inv_lots (inv_item_kode, no_lot, expired_date, qty_awal, qty_sisa, created_at, created_by, branch_id) "
routes\inventory_api.py:1203:"INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
routes\inventory_api.py:1205:(movement_kode, line_id_counter, item["kode"], lot_id, float(line.qty), harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
routes\inventory_api.py:1229:"SELECT id, no_lot, qty_sisa FROM inv_lots WHERE inv_item_kode = ? AND branch_id = ? AND qty_sisa > 0 "
routes\inventory_api.py:1253:lot_id=lot["id"],
routes\inventory_api.py:1262:"INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
routes\inventory_api.py:1302:"INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
routes\inventory_api.py:1417:c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", (ln["inv_item_kode"], header_location_kode, branch_id))
routes\inventory_api.py:1422:if ln["lot_id"]:
routes\inventory_api.py:1423:c.execute("SELECT qty_sisa FROM inv_lots WHERE id = ? AND branch_id = ?", (ln["lot_id"], branch_id))
routes\inventory_api.py:1426:raise HTTPException(status_code=400, detail=f"Stok lot {ln['lot_id']} tidak cukup untuk reversal void")
routes\inventory_api.py:1445:if ln["lot_id"]:
routes\inventory_api.py:1448:lot_id=ln["lot_id"],
routes\inventory_api.py:1452:insufficient_detail=f"Race condition: Stok lot {ln['lot_id']} tidak cukup untuk reversal void",
routes\inventory_api.py:1454:missing_detail=f"Race condition: Stok lot {ln['lot_id']} tidak cukup untuk reversal void",
routes\inventory_api.py:1466:if ln["lot_id"]:
routes\inventory_api.py:1469:lot_id=ln["lot_id"],
routes\inventory_api.py:1487:c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", (ln["inv_item_kode"], target_loc, branch_id))
routes\inventory_api.py:1537:lot_id: int | None = None
routes\inventory_api.py:1569:c.execute("SELECT * FROM inv_stocktakes WHERE branch_id = ? ORDER BY tgl_stocktake DESC, created_at DESC LIMIT 500", (branch_id,))
routes\inventory_api.py:1577:c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
routes\inventory_api.py:1607:"INSERT INTO inv_stocktakes "
routes\inventory_api.py:1626:"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\inventory_api.py:1632:if ln.lot_id:
routes\inventory_api.py:1634:"SELECT id, qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
routes\inventory_api.py:1635:(ln.lot_id, ln.inv_item_kode, branch_id)
routes\inventory_api.py:1639:raise HTTPException(status_code=404, detail=f"lot_id {ln.lot_id} tidak valid untuk item {ln.inv_item_kode}")
routes\inventory_api.py:1648:"(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
routes\inventory_api.py:1650:(stocktake_kode, index, item["kode"], ln.lot_id, qty_sistem,
routes\inventory_api.py:1671:c.execute("SELECT kode, status FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
routes\inventory_api.py:1680:"SELECT version FROM inv_stocktakes WHERE kode=? AND branch_id=?",
routes\inventory_api.py:1685:"UPDATE inv_stocktakes SET tgl_stocktake=?, keterangan=?, location_kode=?, "
routes\inventory_api.py:1709:"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\inventory_api.py:1715:if ln.lot_id:
routes\inventory_api.py:1717:"SELECT id, qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
routes\inventory_api.py:1718:(ln.lot_id, ln.inv_item_kode, branch_id),
routes\inventory_api.py:1722:raise HTTPException(status_code=404, detail=f"lot_id {ln.lot_id} tidak valid untuk item {ln.inv_item_kode}")
routes\inventory_api.py:1731:"(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
routes\inventory_api.py:1733:(kode, index, item["kode"], ln.lot_id, qty_sistem,
routes\inventory_api.py:1767:lot_id = ln.get("lot_id")
routes\inventory_api.py:1769:line_key = (item_kode, lot_id)
routes\inventory_api.py:1771:raise HTTPException(status_code=400, detail=f"Baris stocktake duplikat untuk item '{item_kode}' dan lot '{lot_id}'")
routes\inventory_api.py:1774:mode = "LOT" if lot_id is not None else "ITEM"
routes\inventory_api.py:1793:if lot_id is not None:
routes\inventory_api.py:1795:"SELECT qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
routes\inventory_api.py:1796:(lot_id, item_kode, branch_id),
routes\inventory_api.py:1799:raise HTTPException(status_code=404, detail=f"lot_id {lot_id} tidak valid untuk item {item_kode}")
routes\inventory_api.py:1803:"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\inventory_api.py:1833:plans.append((ln, item_kode, lot_id, qty_out, coa_persediaan, coa_selisih))
routes\inventory_api.py:1845:for movement_line_id, (ln, item_kode, lot_id, qty_out, coa_persediaan, coa_selisih) in enumerate(plans, start=1):
routes\inventory_api.py:1848:source_type="inv_stocktakes", source_kode=st["kode"],
routes\inventory_api.py:1853:"INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
routes\inventory_api.py:1855:(movement_kode, movement_line_id, item_kode, lot_id, float(qty_out), display_unit_sen,
routes\inventory_api.py:1872:if lot_id is not None:
routes\inventory_api.py:1875:lot_id=lot_id,
routes\inventory_api.py:1879:insufficient_detail=f"Stok lot {lot_id} berubah atau tidak mencukupi saat posting",
routes\inventory_api.py:1881:missing_detail=f"Stok lot {lot_id} berubah atau tidak mencukupi saat posting",
routes\inventory_api.py:1897:source_type="inv_stocktakes",
routes\inventory_api.py:1902:"UPDATE inv_stocktakes SET status='POSTED', updated_at=?, updated_by=?, version=version+1 "
routes\inventory_api.py:1922:"SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
routes\inventory_api.py:1938:"""Memverifikasi keselarasan inv_valuation_balances dengan inv_stock_balances."""
routes\inventory_api.py:1970:c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
routes\inventory_api.py:1985:"UPDATE inv_stocktakes SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
routes\inventory_api.py:1991:write_audit(c, "inv_stocktakes", kode, "UPDATE", old_value={"status": "DRAFT"}, new_value={"status": "VOID", "void_reason": body.void_reason.strip()}, user=actor)
routes\inventory_api.py:2030:if ln["lot_id"] is not None:
routes\inventory_api.py:2033:lot_id=ln["lot_id"],
routes\inventory_api.py:2037:missing_detail=f"Lot {ln['lot_id']} tidak ditemukan saat void",
routes\inventory_api.py:2050:"UPDATE inv_stocktakes SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
routes\inventory_api.py:2058:write_audit(c, "inv_stocktakes", kode, "UPDATE", old_value={"status": "POSTED"}, new_value={"status": "VOID", "void_reason": body.void_reason.strip()}, user=actor)
routes\inventory_api.py:2214:"INSERT INTO inv_stocktakes "
routes\inventory_api.py:2237:"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\inventory_api.py:2246:"(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
routes\inventory_api.py:2260:"SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
routes\inventory_return_api.py:93:3. UPDATE inv_stock_balances (stok bertambah)
routes\inventory_return_api.py:94:4. apply_receipt → inv_valuation_balances (WA diperbarui)
routes\inventory_return_api.py:255:#     "INSERT INTO inv_stock_balances "
routes\inventory_return_api.py:323:3. inv_stock_balances dikurangi kembali
routes\inventory_return_api.py:372:"SELECT stok_qty FROM inv_stock_balances "
routes\material_procurement_report_api.py:29:FROM inv_stock_balances
routes\period_routes.py:201:c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
routes\period_routes.py:693:SELECT 1 FROM inv_valuation_balances
routes\period_routes.py:696:SELECT 1 FROM inv_stock_balances
routes\period_routes.py:739:OR (jo.source_type = 'inv_stocktakes' AND jo.source_kode = mv.ref_dokumen)
routes\purchase_api.py:61:lot_id  : int | None = None
routes\purchase_api.py:772:"(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
routes\purchase_api.py:775:nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
routes\purchase_api.py:792:#     "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\purchase_api.py:831:#            (header_kode, id, inv_item_kode, lot_id,
routes\purchase_api.py:834:#     (no_mv, index, item["kode"], line.lot_id,
routes\purchase_api.py:838:#     "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?) "
routes\purchase_api.py:842:# if line.lot_id is not None:
routes\purchase_api.py:844:#         "UPDATE inv_lots SET qty_sisa = qty_sisa + ? WHERE id = ?",
routes\purchase_api.py:845:#         (qty_in, line.lot_id)
routes\purchase_api.py:881:#                (header_kode, id, inv_item_kode, lot_id,
routes\purchase_api.py:884:#         (no_mv_out, index, item["kode"], line.lot_id,
routes\purchase_api.py:888:#         "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
routes\purchase_api.py:892:#     if line.lot_id is not None:
routes\purchase_api.py:894:#             "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ?",
routes\purchase_api.py:895:#             (qty_in, line.lot_id)
routes\purchase_api.py:908:"lot_id": line.lot_id,
routes\purchase_api.py:1115:AND iml_out.lot_id IN (
routes\purchase_api.py:1116:SELECT iml_in.lot_id
routes\purchase_api.py:1120:AND iml_in.lot_id IS NOT NULL
routes\purchase_api.py:2121:"(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
routes\purchase_api.py:2133:line.lot_id,
routes\purchase_api.py:2188:#            (header_kode, id, inv_item_kode, lot_id,
routes\purchase_api.py:2191:#     (no_mv, index, item["kode"], line.lot_id,
routes\purchase_api.py:2195:#     "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?) "
routes\purchase_api.py:2199:# if line.lot_id is not None:
routes\purchase_api.py:2201:#         "UPDATE inv_lots SET qty_sisa = qty_sisa + ? WHERE id = ?",
routes\purchase_api.py:2202:#         (qty_in, line.lot_id)
routes\purchase_api.py:2235:#                (header_kode, id, inv_item_kode, lot_id,
routes\purchase_api.py:2238:#         (no_mv_out, index, item["kode"], line.lot_id,
routes\purchase_api.py:2242:#         "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
routes\purchase_api.py:2246:#     if line.lot_id is not None:
routes\purchase_api.py:2248:#             "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ?",
routes\purchase_api.py:2249:#             (qty_in, line.lot_id)
routes\purchase_api.py:2262:"lot_id": line.lot_id,
routes\purchase_order_api.py:140:inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
routes\purchase_order_api.py:144:line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
routes\purchase_order_api.py:225:inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
routes\purchase_order_api.py:229:line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
routes\purchase_order_models.py:14:lot_id: Optional[int] = None
routes\report_pdf_api.py:1537:FROM inv_stocktakes s
routes\sales_api.py:51:lot_id  : int | None = None
routes\sales_api.py:760:"(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, branch_id) "
routes\sales_api.py:765:line.inv_item_kode, line.lot_id, line.qty, line.satuan or '',
routes\sales_api.py:791:#     "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
routes\sales_api.py:829:#            (header_kode, id, inv_item_kode, lot_id,
routes\sales_api.py:832:#     (no_mv, index, item["kode"], line.lot_id,
routes\sales_api.py:836:#     "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
routes\sales_api.py:845:# if line.lot_id is not None:
routes\sales_api.py:847:#         "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ? AND qty_sisa >= ?",
routes\sales_api.py:848:#         (qty_out, line.lot_id, qty_out)
routes\sales_api.py:853:#             f"Sisa kuota lot ID {line.lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard)."
routes\sales_api.py:869:"lot_id": line.lot_id,
```

---

## Bagian C — DDL Aktual Tabel O2C & Persediaan (`dbx\coffee - REMBRANDT.db`, `mode=ro`)

Perintah:
```python
import sqlite3, json
conn = sqlite3.connect('file:dbx/coffee - REMBRANDT.db?mode=ro', uri=True)
conn.row_factory = sqlite3.Row
cur = conn.cursor()
# Query sqlite_master DDL + ringkasan kwitansi, purchase_invoices, journal_header, saldo_awal
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:06:37+07:00
Completed At: 2026-11-24T14:06:40+07:00
Command exited with code 0.

Command output:
=== DDL_START ===
-- inv_categories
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
        );

-- inv_locations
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
        );

-- inv_items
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
        );

-- inv_lots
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
        );

-- inv_movements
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
        );

-- inv_movement_lines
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
        );

-- inv_stock_balances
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
        );

-- inv_valuation_balances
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
        );

-- inv_stocktakes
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
        );

-- inv_stocktake_lines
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
        );

-- sales_invoices
CREATE TABLE sales_invoices (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode TEXT DEFAULT 'IDR',
        kurs          TEXT NOT NULL DEFAULT '1.00',
        total_before_tax INTEGER NOT NULL DEFAULT 0,
        total_tax     INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        status        TEXT DEFAULT 'OUTSTANDING',
        location_kode TEXT DEFAULT '',
        keterangan    TEXT DEFAULT '',
        journal_kode  TEXT DEFAULT '',
        no_surat_jalan TEXT DEFAULT '',
        no_ref_eksternal TEXT DEFAULT '',
        no_faktur_pajak  TEXT DEFAULT '',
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
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

-- sales_invoice_lines
CREATE TABLE sales_invoice_lines (
        header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
        id          INTEGER NOT NULL,
        coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal     INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan  TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
        lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
        qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
        satuan       TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

-- sales_invoice_line_taxes
CREATE TABLE sales_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );

-- payment_in_header
CREATE TABLE payment_in_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

-- payment_in_lines
CREATE TABLE payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        link_01            TEXT DEFAULT NULL,
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

=== EXTRA_JSON_START ===
{
  "kwitansi_count": 1,
  "kwitansi_sample": [
    {
      "kode": "DFT-KWT-2611-001",
      "tanggal": "2026-11-22",
      "tipe": "TERMIN",
      "status": "DRAFT",
      "customer_kode": "CLNRMB-GER002",
      "cost_center": "PRYRMB-STR002",
      "dpp_sen": 7600000000,
      "ppn_sen": 0,
      "potongan_pph_sen": 0,
      "nominal_tagihan_sen": 7600000000,
      "journal_kode": null
    }
  ],
  "purchase_inv_summary": [
    {
      "status": "LUNAS",
      "cnt": 3,
      "total_sen": 34000000
    },
    {
      "status": "OUTSTANDING",
      "cnt": 1,
      "total_sen": 12050000
    }
  ],
  "journal_modul_summary": [
    {
      "modul": "GAJI_MINGGUAN",
      "source_type": "gaji_mingguan_header",
      "is_void": 0,
      "cnt": 10
    },
    {
      "modul": "GAJI_MINGGUAN",
      "source_type": "gaji_mingguan_header",
      "is_void": 1,
      "cnt": 2
    },
    {
      "modul": "GAJI_MINGGUAN",
      "source_type": "reversal",
      "is_void": 0,
      "cnt": 2
    },
    {
      "modul": "JU",
      "source_type": "bank_statements",
      "is_void": 0,
      "cnt": 5
    },
    {
      "modul": "KASBON",
      "source_type": "kasbon",
      "is_void": 0,
      "cnt": 6
    },
    {
      "modul": "KASBON",
      "source_type": "kasbon",
      "is_void": 1,
      "cnt": 2
    },
    {
      "modul": "KASBON",
      "source_type": "reversal",
      "is_void": 0,
      "cnt": 2
    },
    {
      "modul": "KASKECIL",
      "source_type": "petty_cash",
      "is_void": 0,
      "cnt": 22
    },
    {
      "modul": "KASKECIL",
      "source_type": "petty_cash",
      "is_void": 1,
      "cnt": 8
    },
    {
      "modul": "KASKECIL",
      "source_type": "reversal",
      "is_void": 0,
      "cnt": 8
    },
    {
      "modul": "KK",
      "source_type": "reversal",
      "is_void": 0,
      "cnt": 3
    },
    {
      "modul": "KK",
      "source_type": "transactions_api",
      "is_void": 0,
      "cnt": 5
    },
    {
      "modul": "KK",
      "source_type": "transactions_api",
      "is_void": 1,
      "cnt": 3
    },
    {
      "modul": "KM",
      "source_type": "transactions_api",
      "is_void": 0,
      "cnt": 1
    },
    {
      "modul": "PAYROLL_PAYMENT",
      "source_type": "payment_out_header",
      "is_void": 0,
      "cnt": 34
    },
    {
      "modul": "PAYROLL_PAYMENT",
      "source_type": "payment_out_header",
      "is_void": 1,
      "cnt": 1
    },
    {
      "modul": "PAYROLL_PAYMENT",
      "source_type": "reversal",
      "is_void": 0,
      "cnt": 1
    },
    {
      "modul": "PURCHASE",
      "source_type": "purchase_invoices",
      "is_void": 0,
      "cnt": 4
    },
    {
      "modul": "PURCHASE_PAYMENT",
      "source_type": "payment_out_header",
      "is_void": 0,
      "cnt": 3
    },
    {
      "modul": "SALES_RECEIPT",
      "source_type": "payment_in_header",
      "is_void": 0,
      "cnt": 1
    },
    {
      "modul": "UPAH",
      "source_type": "reversal",
      "is_void": 0,
      "cnt": 1
    },
    {
      "modul": "UPAH",
      "source_type": "upah_header",
      "is_void": 0,
      "cnt": 26
    },
    {
      "modul": "UPAH",
      "source_type": "upah_header",
      "is_void": 1,
      "cnt": 1
    }
  ],
  "saldo_awal_inv": []
}
```

---

## Bagian D — Dump Data Aktual DB Production (`dbx\coffee - REMBRANDT.db`, `mode=ro`)

### D.1 Dump JSON Utuh Tabel Persediaan, Penjualan, Pembayaran Masuk, dan Jurnal O2C/INV
Output mentah utuh:
```json
Created At: 2026-11-24T14:06:05+07:00
Completed At: 2026-11-24T14:06:08+07:00
Command exited with code 0.

Command output:
{
  "tables": [
    "branches",
    "coa",
    "coa_categories",
    "cost_centers",
    "inv_categories",
    "inv_items",
    "inv_locations",
    "inv_lots",
    "inv_movement_lines",
    "inv_movements",
    "inv_stock_balances",
    "inv_stocktake_lines",
    "inv_stocktakes",
    "inv_valuation_balances",
    "journal_attachment_links",
    "journal_header",
    "journal_lines",
    "payment_in_header",
    "payment_in_lines",
    "sales_invoice_line_taxes",
    "sales_invoice_lines",
    "sales_invoices",
    "sales_order_lines",
    "sales_orders",
    "settings"
  ],
  "settings_inv_o2c": [
    {
      "key": "akun_beban_selisih_persediaan",
      "value": "6670024"
    },
    {
      "key": "akun_kas",
      "value": "1100010"
    },
    {
      "key": "akun_pendapatan_lain",
      "value": "4420011"
    },
    {
      "key": "akun_pendapatan_utama",
      "value": "4400010"
    },
    {
      "key": "akun_piutang",
      "value": "1120010"
    },
    {
      "key": "akun_ppn_keluaran",
      "value": "2230010"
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
      "key": "pkp_effective_date",
      "value": ""
    },
    {
      "key": "status_pkp",
      "value": "0"
    }
  ],
  "inv_categories": [
    {
      "id": 4,
      "kode": "KATRMB-XXX001",
      "nama": "ALAT KERJA DAN PERKAKAS KECIL (PROYEK)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 6,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-01 15:32:43",
      "created_by": "1",
      "updated_at": "2026-10-09 16:54:35",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 5,
      "kode": "KATRMB-XXX002",
      "nama": "PERLENGKAPAN HABIS PAKAI (PROYEK)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 5,
      "coa_penjualan_barang_kode": "4400011",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-01 16:10:12",
      "created_by": "1",
      "updated_at": "2026-10-09 16:55:20",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 6,
      "kode": "KATRMB-XXX003",
      "nama": "ALAT KERJA DAN PERKAKAS KECIL (WORKSHOP)",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 3,
      "coa_penjualan_barang_kode": "4410010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-01 16:11:44",
      "created_by": "1",
      "updated_at": "2026-10-09 16:55:59",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 7,
      "kode": "KATRMB-XXX004",
      "nama": "PERLENGKAPAN HABIS PAKAI (WORKSHOP)",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 5,
      "coa_penjualan_barang_kode": "4400012",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-01 16:12:36",
      "created_by": "1",
      "updated_at": "2026-10-09 16:57:51",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 8,
      "kode": "KATRMB-XXX005",
      "nama": "SEWA PERALATAN",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500014",
      "is_active": 1,
      "version": 3,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-07 10:19:32",
      "created_by": "1",
      "updated_at": "2026-10-08 04:39:57",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 9,
      "kode": "KATRMB-XXX006",
      "nama": "JASA & SUBKONTRAKTOR",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500012",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-07 10:21:15",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 10,
      "kode": "KATRMB-XXX007",
      "nama": "KONSUMSI LAPANGAN",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500020",
      "is_active": 1,
      "version": 5,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-07 15:34:52",
      "created_by": "1",
      "updated_at": "2026-10-13 08:49:26",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 11,
      "kode": "KATRMB-XXX008",
      "nama": "OPS PROYEK",
      "coa_persediaan_kode": null,
      "coa_hpp_kode": "5500025",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-08 17:05:34",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 12,
      "kode": "KATRMB-XXX009",
      "nama": "MATERIAL SITE PROYEK (SANITASI - AIR - PEMIPAAN)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-13 08:47:27",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 13,
      "kode": "KATRMB-XXX010",
      "nama": "MATERIAL SITE PROYEK (LISTRIK - KABEL - MCB - DAN SEJENISNYA)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-13 08:48:28",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 14,
      "kode": "KATRMB-XXX011",
      "nama": "MATERIAL SITE PROYEK (PEK. GYPSUM DAN SEJENIS)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-17 01:46:14",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 15,
      "kode": "KATRMB-XXX012",
      "nama": "MATERIAL SITE (PEKERJAAN CAT DAN SEJENIS)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-10-17 02:03:58",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 16,
      "kode": "KATRMB-XXX013",
      "nama": "RETAIL (PERKAKAS/MATERIAL)",
      "coa_persediaan_kode": "1140013",
      "coa_hpp_kode": "5510014",
      "is_active": 1,
      "version": 1,
      "coa_penjualan_barang_kode": "4410012",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-11-03 11:02:44",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 17,
      "kode": "KATRMB-XXX014",
      "nama": "RETAIL FURNITURE JADI (STANDAR/LEPAS)",
      "coa_persediaan_kode": "1140014",
      "coa_hpp_kode": "5510015",
      "is_active": 1,
      "version": 2,
      "coa_penjualan_barang_kode": "4410013",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-11-03 11:06:58",
      "created_by": "1",
      "updated_at": "2026-11-03 11:07:21",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 3,
      "kode": "MAT-SITE",
      "nama": "MATERIAL SITE/PROYEK (BAHAN BANGUNAN)",
      "coa_persediaan_kode": "1140012",
      "coa_hpp_kode": "5500010",
      "is_active": 1,
      "version": 5,
      "coa_penjualan_barang_kode": "4400010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-09-20 00:08:39",
      "created_by": "seed_coa_v13",
      "updated_at": "2026-10-13 08:48:54",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 2,
      "kode": "MAT-WS",
      "nama": "MATERIAL WORKSHOP",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "5510010",
      "is_active": 1,
      "version": 5,
      "coa_penjualan_barang_kode": "4410010",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-09-20 00:08:39",
      "created_by": "seed_coa_v13",
      "updated_at": "2026-10-09 16:57:07",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 1,
      "kode": "UMUM",
      "nama": "UMUM",
      "coa_persediaan_kode": "1140010",
      "coa_hpp_kode": "6630012",
      "is_active": 0,
      "version": 2,
      "coa_penjualan_barang_kode": "4420011",
      "anchor_1": null,
      "anchor_2": null,
      "created_at": "2026-09-19 06:26:39",
      "created_by": "1",
      "updated_at": "2026-10-07 10:26:53",
      "updated_by": "1",
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    }
  ],
  "inv_locations": [
    {
      "id": 1,
      "kode": "LOCRMB-XXX001",
      "nama": "GUDANG WORKSHOP",
      "jenis_lokasi": "GUDANG_UTAMA",
      "keterangan": "PASAR KEMIS, TANGERANG",
      "is_active": 1,
      "version": 1,
      "created_at": "2026-09-28 14:44:13",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 2,
      "kode": "LOCRMB-XXX002",
      "nama": "GUDANG KANTOR",
      "jenis_lokasi": "GUDANG_UTAMA",
      "keterangan": "KANTOR CITIWALK",
      "is_active": 1,
      "version": 1,
      "created_at": "2026-09-28 14:44:59",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    },
    {
      "id": 3,
      "kode": "LOCRMB-XXX003",
      "nama": "SITE WAREHOUSE",
      "jenis_lokasi": "GUDANG_PROYEK",
      "keterangan": "GUDANG LOKASI PROYEK BERJALAN",
      "is_active": 1,
      "version": 1,
      "created_at": "2026-10-08 02:03:19",
      "created_by": "1",
      "updated_at": null,
      "updated_by": null,
      "branch_id": 10000,
      "link_01": null,
      "link_02": null
    }
  ],
  "inv_items": [
    {
      "id": 1,
      "kode": "ITMRMB-XXX0001",
      "nama": "[C] PEKERJAAN KONSTRUKSI & FIT-OUT (TERMIN / PROGRESS)",
      "jenis": "JASA",
      "category_kode": "MAT-SITE",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 2,
      "kode": "ITMRMB-XXX0002",
      "nama": "[C] JASA PENGAWASAN & MANAJEMEN PROYEK",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX006",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 3,
      "kode": "ITMRMB-XXX0003",
      "nama": "[C] PENGADAAN FURNITUR KUSTOM",
      "jenis": "JASA",
      "category_kode": "MAT-WS",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 4,
      "kode": "ITMRMB-XXX0004",
      "nama": "[C] JASA DESAIN ARSITEKTUR & PERENCANAAN",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX006",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 5,
      "kode": "ITMRMB-XXX0005",
      "nama": "HOLLO GALVANIS 2X4 - 0.4",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "btg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 6,
      "kode": "ITMRMB-XXX0006",
      "nama": "AKSESORIES (ROOFING) - PEK. GYPSUM",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 7,
      "kode": "ITMRMB-XXX0007",
      "nama": "SEWA PERALATAN KERJA PROYEK",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX005",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 8,
      "kode": "ITMRMB-XXX0008",
      "nama": "GYPSUM 12MM UK. 120 CM X 240 CM",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 9,
      "kode": "ITMRMB-XXX0009",
      "nama": "SAMPOLAC",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 10,
      "kode": "ITMRMB-XXX0010",
      "nama": "MATA GRINDA GOSOK",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 11,
      "kode": "ITMRMB-XXX0011",
      "nama": "[OPS] KEAMANAN DAN LINGKUNGAN",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX008",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 12,
      "kode": "ITMRMB-XXX0012",
      "nama": "[OPS] BUANG PUING - SAMPAH KEBERSIHAN",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX008",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 13,
      "kode": "ITMRMB-XXX0013",
      "nama": "[OPS] KONSUMSI DAN UANG ROKOK DLL NON TUKANG",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX008",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 14,
      "kode": "ITMRMB-XXX0014",
      "nama": "KARUNG (BUANGAN PUING-SAMPAH)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 15,
      "kode": "ITMRMB-XXX0015",
      "nama": "SEKRUP 8 X 2",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "dus",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 16,
      "kode": "ITMRMB-XXX0016",
      "nama": "ROCK WOOL (PER LEMBAR)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "lbr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 17,
      "kode": "ITMRMB-XXX0017",
      "nama": "HOLLO GALVANIS  4 X 4 - 0.4",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "lbr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 18,
      "kode": "ITMRMB-XXX0018",
      "nama": "BAJA RINGAN C - 0.65",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 19,
      "kode": "ITMRMB-XXX0019",
      "nama": "ROLLER CAT KECIL",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX001",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 20,
      "kode": "ITMRMB-XXX0020",
      "nama": "BAK CAT",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX001",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 21,
      "kode": "ITMRMB-XXX0021",
      "nama": "OUTLET LISTRIK",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 22,
      "kode": "ITMRMB-XXX0022",
      "nama": "MATA GERINDA POTONG",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 23,
      "kode": "ITMRMB-XXX0023",
      "nama": "MATA GERGAJI BESI (SANFLEX)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 24,
      "kode": "ITMRMB-XXX0024",
      "nama": "KEBERSIHAN (SAPU - PENGKI DLL)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 25,
      "kode": "ITMRMB-XXX0025",
      "nama": "MATA DRIVER",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 26,
      "kode": "ITMRMB-XXX0026",
      "nama": "PIPA AIR 1\" (RUCIKA DAN SETARA)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "btg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 27,
      "kode": "ITMRMB-XXX0027",
      "nama": "KNEE 1\"",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX009",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 28,
      "kode": "ITMRMB-XXX0028",
      "nama": "MAKAN MINUM KONSUMSI",
      "jenis": "JASA",
      "category_kode": "KATRMB-XXX007",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 29,
      "kode": "ITMRMB-XXX0029",
      "nama": "STEKER (LISTRIK)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 30,
      "kode": "ITMRMB-XXX0030",
      "nama": "STOP KONTAK",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 31,
      "kode": "ITMRMB-XXX0031",
      "nama": "MATA GERINDA GOSOK",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 32,
      "kode": "ITMRMB-XXX0032",
      "nama": "MATA BOR KAYU",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 33,
      "kode": "ITMRMB-XXX0033",
      "nama": "MATA BOR BESI - BAJA",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 34,
      "kode": "ITMRMB-XXX0034",
      "nama": "MATA BOR BETON",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 35,
      "kode": "ITMRMB-XXX0035",
      "nama": "MATA BOR KACA",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 36,
      "kode": "ITMRMB-XXX0036",
      "nama": "PRINT - CETAKKAN FOTOCOPY",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "lb",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 37,
      "kode": "ITMRMB-XXX0037",
      "nama": "ATK - PROYEK",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 38,
      "kode": "ITMRMB-XXX0038",
      "nama": "U RUNNER 76 T 0.65",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "btg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 39,
      "kode": "ITMRMB-XXX0039",
      "nama": "KOMPON   PER ZAK",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "zak",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 40,
      "kode": "ITMRMB-XXX0040",
      "nama": "SEMEN KOMPON - COMPON SEJENIS (SERVISAN)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "kg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 41,
      "kode": "ITMRMB-XXX0041",
      "nama": "ROCK WOOL 2\" 80K ISI 6 LBR",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "ball",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 42,
      "kode": "ITMRMB-XXX0042",
      "nama": "SKRUP GYPSUM 6X1\"",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "dus",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 43,
      "kode": "ITMRMB-XXX0043",
      "nama": "KAIN KASSA GYPSUM",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "roll",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 44,
      "kode": "ITMRMB-XXX0044",
      "nama": "PAKU BETON 4CM (DUS)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "dus",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 45,
      "kode": "ITMRMB-XXX0045",
      "nama": "PAKU 7 CM (KG)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "kg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 46,
      "kode": "ITMRMB-XXX0046",
      "nama": "PAKU 10\" (KG)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "kg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 47,
      "kode": "ITMRMB-XXX0047",
      "nama": "KUAS 3\"",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 48,
      "kode": "ITMRMB-XXX0048",
      "nama": "FISCHER DAN SEJENISNYA S6 (DUS)",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "dus",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 49,
      "kode": "ITMRMB-XXX0049",
      "nama": "SKRUP GYPSUM 5CM (2\") PER BH",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 50,
      "kode": "ITMRMB-XXX0050",
      "nama": "SKRUP GYPSUM 5M (2\") PER KOTAK /KG",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "dus",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 51,
      "kode": "ITMRMB-XXX0051",
      "nama": "KAIN SPUNBOND METERAN 75GSM",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX011",
      "satuan": "m",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 52,
      "kode": "ITMRMB-XXX0052",
      "nama": "TRIPLEK 18MM",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 53,
      "kode": "ITMRMB-XXX0053",
      "nama": "TRIPLEK 12MM",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "lb",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 54,
      "kode": "ITMRMB-XXX0054",
      "nama": "LEM PUTIH FOX SETARA",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "klg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 55,
      "kode": "ITMRMB-XXX0055",
      "nama": "MATA DRIVER M",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 56,
      "kode": "ITMRMB-XXX0056",
      "nama": "PLASTIK COR 100X08",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "kg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 57,
      "kode": "ITMRMB-XXX0057",
      "nama": "HPL HZ 2007 SM",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "lbr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 58,
      "kode": "ITMRMB-XXX0058",
      "nama": "HPL HZ 359 D8",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "lbr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 59,
      "kode": "ITMRMB-XXX0059",
      "nama": "LEM APE (BLEK)",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "blek",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 60,
      "kode": "ITMRMB-XXX0060",
      "nama": "PVC HUBEN PL-02 SHEET BLACK",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 61,
      "kode": "ITMRMB-XXX0061",
      "nama": "TRIPLEK PLYWOOD 12MM 4X8 MC",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "lbr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 62,
      "kode": "ITMRMB-XXX0062",
      "nama": "TRIPLEK PLYWOOD 6MM 4X8 MC",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "lbr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 63,
      "kode": "ITMRMB-XXX0063",
      "nama": "THINNER HG (LITER)",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "ltr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 64,
      "kode": "ITMRMB-XXX0064",
      "nama": "KABEL UTP CAT 6 - METER",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "mtr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 65,
      "kode": "ITMRMB-XXX0065",
      "nama": "KABEL TELPON 2 METERAN",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "mtr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 66,
      "kode": "ITMRMB-XXX0066",
      "nama": "ADAPTOR 5A 12V",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 67,
      "kode": "ITMRMB-XXX0067",
      "nama": "DYNABOLT HOOK L 8X50",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 68,
      "kode": "ITMRMB-XXX0068",
      "nama": "TERMINAL BLOCK GROUNDING GREEN - 18 POLE M4",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 69,
      "kode": "ITMRMB-XXX0069",
      "nama": "KABEL LISTRIK NYA  1X10 (METERAN)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "mtr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 70,
      "kode": "ITMRMB-XXX0070",
      "nama": "HEAT SHRINK CABLE TUBE 6MM (METER)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "mtr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 71,
      "kode": "ITMRMB-XXX0071",
      "nama": "KABEL LISTRIK NYM 2X1.5 (METERAN)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "mtr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 72,
      "kode": "ITMRMB-XXX0072",
      "nama": "CABLE TIES / KABEL TIES 30CM",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 73,
      "kode": "ITMRMB-XXX0073",
      "nama": "MCB 32A 3P",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 74,
      "kode": "ITMRMB-XXX0074",
      "nama": "MCB 40A 3P",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "bh",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 75,
      "kode": "ITMRMB-XXX0075",
      "nama": "SISIR 3P",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 76,
      "kode": "ITMRMB-XXX0076",
      "nama": "PIPA AIR   1/2\" AW (METERAN)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX009",
      "satuan": "mtr",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 77,
      "kode": "ITMRMB-XXX0077",
      "nama": "PIPA AIR 1/2\"  (BATANG)",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX009",
      "satuan": "btg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 78,
      "kode": "ITMRMB-XXX0078",
      "nama": "KNEE 1/2\" AW",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX009",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 79,
      "kode": "ITMRMB-XXX0079",
      "nama": "TEE 1/2' AW",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX009",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 80,
      "kode": "ITMRMB-XXX0080",
      "nama": "KAIN HITAM - KAIN LAP SEJENIS",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "ls",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 81,
      "kode": "ITMRMB-XXX0081",
      "nama": "PAKU CACING 1,2 CM",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "bks",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 82,
      "kode": "ITMRMB-XXX0082",
      "nama": "MATA ROUTER 6MM BIASA",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX004",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 83,
      "kode": "ITMRMB-XXX0083",
      "nama": "HANDLE TANAM 537-160 HITAM",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 84,
      "kode": "ITMRMB-XXX0084",
      "nama": "DOUBLE TAPE",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX002",
      "satuan": "roll",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 85,
      "kode": "ITMRMB-XXX0085",
      "nama": "SEALENT HITAM",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "btl",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 86,
      "kode": "ITMRMB-XXX0086",
      "nama": "SEALENT MAXBOND",
      "jenis": "FISIK",
      "category_kode": "MAT-SITE",
      "satuan": "btl",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 87,
      "kode": "ITMRMB-XXX0087",
      "nama": "LAMPU MR16 7W (WARM WHITE) DIMMER TUSUK 3000K",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "pcs",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 88,
      "kode": "ITMRMB-XXX0088",
      "nama": "RODA SLIDING TWIN 80",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "set",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 89,
      "kode": "ITMRMB-XXX0089",
      "nama": "REL SLIDING - SIKU BRACKET TWIN 80-3M",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "set",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 90,
      "kode": "ITMRMB-XXX0090",
      "nama": "ENGSEL CROSS HINGE (M) CHROME",
      "jenis": "FISIK",
      "category_kode": "MAT-WS",
      "satuan": "psg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    },
    {
      "id": 91,
      "kode": "ITMRMB-XXX0091",
      "nama": "RUMAH LAMPU LED KOTAK BLACK TWIN 3M",
      "jenis": "FISIK",
      "category_kode": "KATRMB-XXX010",
      "satuan": "btg",
      "harga_beli_wa": 0,
      "is_active": 1,
      "branch_id": 10000
    }
  ],
  "inv_lots": [],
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
  "inv_valuation_balances": [],
  "inv_movements": [
    {
      "kode": "IVMRMB-2609-00001",
      "tgl_transaksi": "2026-09-14",
      "jenis": "IN",
      "ref_dokumen": "INV-NOTA SISWANTO",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice NOTA SISWANTO",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-11 12:41:26",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00002",
      "tgl_transaksi": "2026-09-14",
      "jenis": "OUT",
      "ref_dokumen": "INV-NOTA SISWANTO",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-11 12:41:26",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00003",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-001",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-12 15:05:09",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00004",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-12 15:05:09",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00005",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-002",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00006",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00007",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-002",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00008",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00009",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-002",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00010",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00011",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-002",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00012",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00013",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-002",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00014",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00015",
      "tgl_transaksi": "2026-09-15",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2609-002",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2609-00016",
      "tgl_transaksi": "2026-09-15",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2609-002",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-19 03:44:08",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2610-00001",
      "tgl_transaksi": "2026-10-08",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2610-001",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-08 05:38:32",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2610-00002",
      "tgl_transaksi": "2026-10-08",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-08 05:38:32",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2610-00003",
      "tgl_transaksi": "2026-10-08",
      "jenis": "IN",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto dari invoice INVRMB-2610-001",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-08 05:38:32",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    },
    {
      "kode": "IVMRMB-2610-00004",
      "tgl_transaksi": "2026-10-08",
      "jenis": "OUT",
      "ref_dokumen": "INV-INVRMB-2610-001",
      "status": "POSTED",
      "cost_center": "PRYRMB-GLC001",
      "keterangan": "Auto issue ke Proyek PRYRMB-GLC001 (Ghost)",
      "void_reason": null,
      "void_at": null,
      "void_by": null,
      "created_at": "2026-10-08 05:38:32",
      "created_by": "system",
      "is_synced": 0,
      "synced_at": null,
      "updated_at": null,
      "updated_by": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "branch_id": 10000,
      "link_01": null,
      "location_kode": "LOCRMB-XXX003",
      "link_02": null,
      "print_count": 0,
      "last_printed_at": ""
    }
  ],
  "inv_movement_lines": [
    {
      "header_kode": "IVMRMB-2609-00001",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "lot_id": null,
      "qty": 150.0,
      "harga_satuan": 120000,
      "total": 18000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00002",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "lot_id": null,
      "qty": 150.0,
      "harga_satuan": 120000,
      "total": 18000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00003",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "lot_id": null,
      "qty": 100.0,
      "harga_satuan": 120000,
      "total": 12000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00004",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0014",
      "lot_id": null,
      "qty": 100.0,
      "harga_satuan": 120000,
      "total": 12000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00005",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0023",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1800000,
      "total": 1800000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00006",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0023",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1800000,
      "total": 1800000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00007",
      "id": 2,
      "inv_item_kode": "ITMRMB-XXX0029",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1000000,
      "total": 1000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00008",
      "id": 2,
      "inv_item_kode": "ITMRMB-XXX0029",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1000000,
      "total": 1000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00009",
      "id": 3,
      "inv_item_kode": "ITMRMB-XXX0030",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 2000000,
      "total": 2000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00010",
      "id": 3,
      "inv_item_kode": "ITMRMB-XXX0030",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 2000000,
      "total": 2000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00011",
      "id": 4,
      "inv_item_kode": "ITMRMB-XXX0024",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1750000,
      "total": 1750000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00012",
      "id": 4,
      "inv_item_kode": "ITMRMB-XXX0024",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1750000,
      "total": 1750000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00013",
      "id": 5,
      "inv_item_kode": "ITMRMB-XXX0025",
      "lot_id": null,
      "qty": 2.0,
      "harga_satuan": 1500000,
      "total": 3000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00014",
      "id": 5,
      "inv_item_kode": "ITMRMB-XXX0025",
      "lot_id": null,
      "qty": 2.0,
      "harga_satuan": 1500000,
      "total": 3000000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00015",
      "id": 6,
      "inv_item_kode": "ITMRMB-XXX0022",
      "lot_id": null,
      "qty": 5.0,
      "harga_satuan": 500000,
      "total": 2500000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2609-00016",
      "id": 6,
      "inv_item_kode": "ITMRMB-XXX0022",
      "lot_id": null,
      "qty": 5.0,
      "harga_satuan": 500000,
      "total": 2500000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2610-00001",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0009",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 2500000,
      "total": 2500000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2610-00002",
      "id": 1,
      "inv_item_kode": "ITMRMB-XXX0009",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 2500000,
      "total": 2500000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2610-00003",
      "id": 2,
      "inv_item_kode": "ITMRMB-XXX0010",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1500000,
      "total": 1500000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    },
    {
      "header_kode": "IVMRMB-2610-00004",
      "id": 2,
      "inv_item_kode": "ITMRMB-XXX0010",
      "lot_id": null,
      "qty": 1.0,
      "harga_satuan": 1500000,
      "total": 1500000,
      "keterangan": "",
      "rab_komponen_kode": null,
      "rab_ref_meta": "",
      "branch_id": 10000,
      "link_01": null,
      "location_kode": null,
      "link_02": null
    }
  ],
  "inv_stocktakes": [],
  "inv_stocktake_lines": [],
  "sales_invoices": [],
  "sales_invoice_lines": [],
  "sales_invoice_line_taxes": [],
  "payment_in_header_sales": [],
  "payment_in_lines_sales": [],
  "o2c_inv_journals": [
    {
      "kode": "DPRMB-2609-0001",
      "tanggal": "2026-09-12",
      "modul": "SALES_RECEIPT",
      "keterangan": "Terima DP: DP 1 RENOVASI GLCC SERPONG 40%",
      "created_at": "2026-09-30 02:28:24",
      "created_by": "ADMIN01",
      "is_void": 0,
      "void_at": "",
      "void_by": "",
      "void_reason": "",
      "approved_by": "",
      "branch_id": 10000,
      "link_01": null,
      "is_synced": 0,
      "synced_at": null,
      "source_type": "payment_in_header",
      "source_kode": "DPRMB-2609-0001",
      "updated_at": null,
      "updated_by": null,
      "no_ref_eksternal": "",
      "reversal_of_kode": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "link_02": null,
      "print_count": 0,
      "last_printed_at": "",
      "line_id": 1,
      "coa_kode": "1110010",
      "coa_nama": "Bank Operasional 1270290350",
      "debit": 8600000000,
      "kredit": 0,
      "line_ket": "Terima DP DPRMB-2609-0001 — DP 1 RENOVASI GLCC SERPONG 40%",
      "line_cc": null,
      "line_cust": "CLNRMB-GRA001"
    },
    {
      "kode": "DPRMB-2609-0001",
      "tanggal": "2026-09-12",
      "modul": "SALES_RECEIPT",
      "keterangan": "Terima DP: DP 1 RENOVASI GLCC SERPONG 40%",
      "created_at": "2026-09-30 02:28:24",
      "created_by": "ADMIN01",
      "is_void": 0,
      "void_at": "",
      "void_by": "",
      "void_reason": "",
      "approved_by": "",
      "branch_id": 10000,
      "link_01": null,
      "is_synced": 0,
      "synced_at": null,
      "source_type": "payment_in_header",
      "source_kode": "DPRMB-2609-0001",
      "updated_at": null,
      "updated_by": null,
      "no_ref_eksternal": "",
      "reversal_of_kode": null,
      "version": 1,
      "is_active": 1,
      "anchor_1": null,
      "anchor_2": null,
      "link_02": null,
      "print_count": 0,
      "last_printed_at": "",
      "line_id": 2,
      "coa_kode": "2220010",
      "coa_nama": "Uang Muka Pelanggan",
      "debit": 0,
      "kredit": 8600000000,
      "line_ket": "Uang Muka Pelanggan DPRMB-2609-0001",
      "line_cc": null,
      "line_cust": "CLNRMB-GRA001"
    }
  ]
}
```

### D.2 Ringkasan Mutasi, COA Persediaan/HPP/Pendapatan, dan `cost_centers`
Output mentah utuh:
```json
Created At: 2026-11-24T14:06:27+07:00
Completed At: 2026-11-24T14:06:30+07:00
Command exited with code 0.

Command output:
{
  "inv_movements_summary": [
    {
      "jenis": "IN",
      "status": "POSTED",
      "cnt": 10,
      "in_cnt": 10
    },
    {
      "jenis": "OUT",
      "status": "POSTED",
      "cnt": 10,
      "in_cnt": 0
    }
  ],
  "inv_stock_balances_nonzero": [],
  "inv_valuation_balances_nonzero": [],
  "coa_persediaan": [
    {
      "kode": "1140010",
      "nama": "Persediaan Material Workshop",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_INVENTORY",
      "cat_kode": "1",
      "report_type": "BS",
      "normal_balance": "D"
    },
    {
      "kode": "1140012",
      "nama": "Persediaan Material di Lapangan/Site",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_INVENTORY",
      "cat_kode": "1",
      "report_type": "BS",
      "normal_balance": "D"
    },
    {
      "kode": "1140013",
      "nama": "Persediaan Barang Dagangan & Perlengkapan Retail",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_INVENTORY",
      "cat_kode": "1",
      "report_type": "BS",
      "normal_balance": "D"
    },
    {
      "kode": "1140014",
      "nama": "Persediaan Produk Jadi (Furniture Lepas & Standar)",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_INVENTORY",
      "cat_kode": "1",
      "report_type": "BS",
      "normal_balance": "D"
    },
    {
      "kode": "4400010",
      "nama": "Pendapatan Konstruksi / Fit-Out",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_MAIN",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "4400011",
      "nama": "Pendapatan Jasa Desain Arsitektur",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_MAIN",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "4400012",
      "nama": "Pendapatan Jasa Pengawasan (Supervisi)",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_MAIN",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "4410010",
      "nama": "Penjualan Kabinet & Furniture Custom",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_MAIN",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "4410012",
      "nama": "Penjualan Perkakas, Material & Perlengkapan Retail",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_MAIN",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "4410013",
      "nama": "Penjualan Furniture Lepas & Produk Standar",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_MAIN",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "4420011",
      "nama": "Pendapatan Lain-lain",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_REVENUE_OTHER",
      "cat_kode": "4",
      "report_type": "PL",
      "normal_balance": "K"
    },
    {
      "kode": "5500010",
      "nama": "Beban Material Proyek",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_COGS",
      "cat_kode": "5",
      "report_type": "PL",
      "normal_balance": "D"
    },
    {
      "kode": "5510010",
      "nama": "Beban Material Workshop (HPL, Kayu)",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_COGS",
      "cat_kode": "5",
      "report_type": "PL",
      "normal_balance": "D"
    },
    {
      "kode": "5510014",
      "nama": "HPP Perkakas & Material Retail Terjual",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_COGS",
      "cat_kode": "5",
      "report_type": "PL",
      "normal_balance": "D"
    },
    {
      "kode": "5510015",
      "nama": "HPP Furniture Lepas & Produk Standar Terjual",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_COGS",
      "cat_kode": "5",
      "report_type": "PL",
      "normal_balance": "D"
    },
    {
      "kode": "6670024",
      "nama": "Selisih Persediaan / Pembulatan Stock Opname",
      "is_leaf": 1,
      "is_active": 1,
      "anchor_1": "ROLE_EXPENSE_OTHER",
      "cat_kode": "6",
      "report_type": "PL",
      "normal_balance": "D"
    }
  ],
  "gl_persediaan_summary": [],
  "cost_centers": [
    {
      "kode": "KANTOR",
      "nama": "Kantor Pusat",
      "status": "Aktif",
      "is_active": 1,
      "customer_kode": null,
      "branch_id": 10000
    },
    {
      "kode": "PRYRMB-GLC001",
      "nama": "GLCC - SERPONG",
      "status": "Aktif",
      "is_active": 1,
      "customer_kode": "CLNRMB-GRA001",
      "branch_id": 10000
    },
    {
      "kode": "PRYRMB-SEK003",
      "nama": "SEKAT PARTISI",
      "status": "Aktif",
      "is_active": 1,
      "customer_kode": "CLNRMB-GER002",
      "branch_id": 10000
    },
    {
      "kode": "PRYRMB-STR002",
      "nama": "STRUKTUR LIFT",
      "status": "Aktif",
      "is_active": 1,
      "customer_kode": "CLNRMB-GER002",
      "branch_id": 10000
    }
  ]
}
```

### D.3 Konfigurasi `numbering_rules` Aktual (`inv_movement`, `inv_stocktake`, `sales_invoice`, `purchase_invoice`, `payment`)
Output mentah utuh:
```json
Created At: 2026-11-24T14:07:18+07:00
Completed At: 2026-11-24T14:07:20+07:00
Command exited with code 0.

Command output:
core\inventory_valuation.py:416:def apply_stocktake(c, item_kode: str, branch_id: int, physical_qty: float, coa_adjustment_override: Optional[str] = None) -> dict:
```

---

## Bagian E — Gerbang Keselamatan Pasca-Audit (SHA256 & `git status`)

Perintah:
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status
```
Output mentah utuh:
```text
Created At: 2026-11-24T14:12:44+07:00
Completed At: 2026-11-24T14:12:47+07:00
Command exited with code 0.

Command output:


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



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
	deleted:    PIXELARTZEN - Copy/assets/zen_sanctuary_fhd_16_9.jpg
	deleted:    PIXELARTZEN - Copy/assets/zen_sanctuary_fhd_16_9.png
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
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.570.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.590.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.610.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.630.png
	deleted:    PIXELARTZEN/SIGNOFF/assets/crop_ken_0.675.png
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
	modified:   frontend-v2/src/pages/InventoryStocktakePage.jsx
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
```
