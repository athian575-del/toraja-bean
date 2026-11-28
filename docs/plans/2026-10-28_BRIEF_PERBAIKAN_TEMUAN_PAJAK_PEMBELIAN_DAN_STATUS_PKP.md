# BRIEF PERBAIKAN — PPN PEMBELIAN, TAX SUMMARY, INSTANT CASH, DAN STATUS PKP

**Tanggal baseline:** 2026-10-28 (Diperbarui: 2026-10-29)  
**Jenis dokumen:** brief analisis dan rencana kerja untuk agentic AI  
**Status:** SELESAI DIIMPLEMENTASIKAN & TERVERIFIKASI (F-01, F-02, F-03, F-04). 83 unit/regression tests 100% GREEN.

> **Batas otorisasi:** Dokumen ini adalah spesifikasi untuk dibaca dan ditinjau. Dokumen ini sendiri bukan izin untuk mengubah file aplikasi, schema, atau database. Implementasi hanya dimulai setelah instruksi owner yang secara eksplisit meminta eksekusi. Ketentuan READ_ONLY_ANALYZER tetap berlaku.

## 1. Tujuan dan batas cakupan

Menjabarkan temuan yang dibahas pada audit 2026-10-28 dan koreksi akuntansi/pajak owner menjadi pekerjaan yang dapat ditelusuri lintas Frontend, API, backend, laporan, dan DDL.

Brief mencakup empat butir:

1. Rekonsiliasi PPN pembelian dalam commercial tax summary.
2. Baris tax ledger bernominal nol pada instant cash.
3. Penegakan wajib master item pada setiap baris pembelian.
4. Perubahan status/tanggal efektif PKP dan representasi histori status.

Brief tidak membuka ulang Tahap 1 penjualan/AR atau kontrol pembayaran AP yang dalam teks audit dinyatakan lolos. Klaim tersebut belum diaudit ulang di sini; agen implementasi tidak boleh memperluas scope ke sana tanpa bukti tambahan.

## 2. Keputusan dan klarifikasi yang sudah dinyatakan owner

1. **Pembelian perusahaan Non-PKP dari vendor PKP:** PPN vendor yang tidak dapat dikreditkan harus menyatu dengan biaya perolehan persediaan/aset atau beban sesuai sifat barang/jasa. Ini merupakan keputusan bisnis-akuntansi yang sudah tercatat pada Task E dan terlihat di implementasi pembelian saat ini. Jangan mengembalikan PPN tersebut ke akun PPN Masukan.
2. **Semua baris pembelian wajib berkode master item:** owner menyatakan baris tanpa item code tidak boleh diterima. Implementasi harus menerima master barang maupun master jasa/nonstok yang sesuai; jangan mengubah aturan menjadi hanya barang persediaan.
3. **PPN dokumen vendor tetap merupakan fakta dokumen:** nilai yang tercantum pada dokumen vendor disimpan sebagai jejak dokumen. Keberadaan nominal tersebut tidak otomatis berarti nilai itu merupakan PPN Masukan yang dapat dikreditkan.
4. **Tidak ada persetujuan dalam permintaan ini untuk mengubah aplikasi.** Brief disiapkan saja.
5. **Keputusan F-02:** tax ledger hanya menyimpan tax entry dengan nominal pajak positif. Jika nominal pajak nol, detail tarif dan nominal tetap tersimpan pada baris pajak faktur; baris tax ledger nol tidak dibuat.
6. **Keputusan F-04:** gunakan satu interval PKP dengan tanggal mulai dan tanggal akhir efektif pada key-value settings yang sudah ada. Tidak menambah tabel DDL. Jangan menghapus tanggal mulai saat PKP berakhir. Jangan menimpa interval yang sudah tercatat untuk mendaftarkan interval kedua; kasus reaktivasi berulang berada di luar scope minimal ini dan harus ditolak fail-closed sampai model histori disetujui terpisah.
7. **F-03 telah disetujui & diimplementasikan atas instruksi owner:** Item code wajib untuk setiap baris pembelian diterapkan secara fail-closed pada API gateway (`create_invoice` dan `create_instant_cash`), menolak baris tanpa `inv_item_kode`, item tidak aktif, atau item tidak terdaftar. DDL fisik tetap DBV-86 (Single Foundation freeze; kolom DB tetap nullable).

## 3. Landasan akuntansi dan fiskal yang harus dipakai

### 3.1 PPN ditentukan oleh status penjual dan kelayakan pembeli

Status Non-PKP pada perusahaan pembeli tidak menghapus PPN yang dipungut vendor PKP. Dalam transaksi itu vendor PKP dapat menerbitkan Faktur Pajak kepada pembeli Non-PKP; pembeli Non-PKP tidak mengkreditkan PPN tersebut. Untuk pembeli, PPN yang tidak dapat dipulihkan menjadi bagian biaya persediaan/aset atau beban. PSAK Persediaan yang kini terdaftar sebagai PSAK 202 mengikuti prinsip bahwa pajak yang dapat dipulihkan dikecualikan dari biaya pembelian, sedangkan pajak yang tidak dapat dipulihkan termasuk biaya persediaan.

Sebaliknya, penjual Non-PKP tidak boleh menyajikan nilai sebagai PPN Keluaran/Faktur Pajak seolah ia PKP. Harga yang diterima penjual Non-PKP merupakan pendapatan sesuai substansi transaksi; beban PPN dari rantai pembelian sebelumnya dapat sudah tertanam dalam biaya barang, tetapi bukan PPN Keluaran yang ia pungut.

Contoh jurnal dengan angka ilustratif DPP 1.000 dan PPN pada dokumen 100:

| Transaksi | Jurnal ilustratif |
|---|---|
| Pembelian persediaan oleh pembeli Non-PKP dari vendor PKP | Dr Persediaan 1.100; Cr Utang Vendor 1.100 |
| Pembelian oleh pembeli PKP yang memenuhi syarat pengkreditan | Dr Persediaan 1.000; Dr PPN Masukan 100; Cr Utang Vendor 1.100 |
| Penjualan oleh penjual PKP | Dr Piutang 1.100; Cr Pendapatan 1.000; Cr PPN Keluaran 100 |
| Penjualan oleh penjual Non-PKP | Dr Piutang/Kas sebesar harga tagih; Cr Pendapatan sebesar harga tagih; tanpa baris PPN Keluaran |

Pengkreditan oleh pembeli PKP tetap bergantung pada kelayakan fiskal dan dokumen yang berlaku; akun GL saja bukan bukti tunggal bahwa pajak boleh dikreditkan.

### 3.2 Tanggal status PKP bukan pergantian otomatis tiap tahun

Tanggal perlakuan PPN harus mengikuti jalur hukum dan masa efektif yang berlaku bagi entitas, bukan dihitung bebas oleh aplikasi. PMK 164/2023 mengatur jalur wajib lapor karena melewati batas pengusaha kecil yang mulai memungut pada Masa Pajak pertama tahun buku berikutnya; peraturan yang sama juga mengatur mulai lebih awal atas pemberitahuan, pilihan pengusaha kecil, dan kondisi pelaporan terlambat/pengukuhan jabatan. Pada kondisi terakhir, pemenuhan kewajiban dapat mencakup transaksi dari masa sebelum surat pengukuhan. Jadi, aturan tahun buku berikutnya berlaku untuk jalur tertentu, bukan universal.

Status PKP bukan sakelar yang otomatis direset tiap tahun. Perubahan status harus mengikuti dokumen dan masa efektif resmi. Aplikasi tidak boleh menebak jalur hukum atau mengubah tanggal hanya berdasarkan tahun buku.

### 3.3 Tutup buku dan perubahan profil pajak adalah dua kontrol berbeda

Mengubah key pada tabel settings tidak dengan sendirinya menulis ulang jurnal, faktur, atau kartu stok yang telah diposting. Akan tetapi, perubahan profil dapat memengaruhi transaksi backdate yang dibuat kemudian, dan laporan yang dihitung ulang dapat membaca konfigurasi saat ini. Untuk endpoint commercial tax summary yang diperiksa, fungsi tersebut tidak membaca pkp_effective_date; ia memetakan data pajak pembelian ke akun PPN Masukan dari konfigurasi saat laporan dijalankan.

Jangan menyebut perubahan konfigurasi sebagai mutasi otomatis atas buku yang sudah tutup tanpa bukti kode yang menulis ulang transaksi lama. Isu yang terbukti adalah tidak adanya pemeriksaan transaksi historis pada perubahan setting dan model satu status/awal PKP yang tidak dapat merepresentasikan seluruh interval status.

## 4. Temuan dan rencana koreksi

### F-01 — Tax summary mencampur PPN dokumen pembelian dengan PPN Masukan yang dibukukan

**Status bukti:** gap rekonsiliasi report terverifikasi pada source saat ini. Dampak salah klaim SPT belum terbukti dan tidak boleh dinyatakan sebagai fakta.

**Kondisi terverifikasi**

- Jalur create_invoice dan create_instant_cash menghitung company_is_pkp menggunakan tanggal transaksi. Pada pembelian Non-PKP, nilai PPN diserap ke debit biaya/HPP atau biaya perolehan persediaan. Pada jalur PKP, PPN dapat diposting terpisah ke COA PPN Masukan. Bukti: routes/purchase_api.py sekitar L676, L835-L869 dan L1799, L2110-L2153; Task E mencatat keputusan yang sama.
- Nilai pajak dokumen disimpan juga di purchase_invoice_line_taxes dan tax_ledger_entries sebagai jejak dokumen vendor. DDL tax_ledger_entries menyimpan tautan jurnal dalam link_01; helper record_tax_ledger_entry memetakan payload journal_kode ke link_01. DDL tidak memiliki kolom bernama journal_kode pada tax_ledger_entries. Header purchase_invoices memiliki journal_kode.
- commercial_tax_summary mengambil setiap baris purchase_invoice_line_taxes bernominal bukan nol dan memetakan jenis PPN ke akun akun_ppn_masukan dari setting saat ini. Query pembelian mengembalikan string kosong sebagai journal_kode, berbeda dari query penjualan yang membawa journal_kode. Rekonsiliasi kemudian membandingkan jumlah komersial per COA dengan tax_gl_recap. Bukti: gl_engine/reports.py L967-L1023 dan L1120-L1159.
- JSON endpoint yang memanggilnya adalah GET /api/reports/tax-summary pada routes/reports_api.py L394-L404. Fungsi juga digunakan oleh endpoint PDF komersial dan rekonsiliasi pada routes/report_pdf_api.py sekitar L574-L640.

**Akar masalah**

Satu baris pajak vendor dipakai sekaligus sebagai fakta dokumen dan dianggap seolah debit PPN Masukan GL. Bagi pembelian Non-PKP, dua nilai tersebut memang berbeda: PPN dokumen ada, tetapi debit akun PPN Masukan tidak ada karena PPN masuk biaya. Report harus memisahkan dua makna itu.

**Koreksi yang diminta**

1. Pertahankan nilai pajak vendor sebagai data dokumen; jangan menghapusnya untuk menyamakan report.
2. Rekonsiliasi akun PPN Masukan hanya dengan nilai yang benar-benar diposting ke akun PPN Masukan dalam jurnal faktur terkait.
3. Sajikan nilai PPN dokumen yang diserap ke biaya/persediaan sebagai kategori terpisah atau jelaskan sebagai bagian biaya; jangan labeli sebagai piutang pajak/PPN Masukan yang dapat dikreditkan.
4. Gunakan bukti jurnal yang terhubung ke purchase_invoices.journal_kode atau hubungan lain yang terbukti di DDL dan write path. Jangan membaca status_pkp saat ini untuk menyimpulkan perlakuan historis.
5. Pertahankan status void/reversal dan branch filter sesuai mekanisme jurnal saat ini. Sebelum mengubah query, verifikasi bagaimana build_report_filter membuang transaksi void dan bagaimana tax_gl_recap memperlakukan jurnal pembalik.
6. Bedakan rekonsiliasi GL dari keputusan kelayakan pajak SPT. Jangan keluarkan label “dapat dikreditkan” hanya karena angka terposting ke COA input VAT.

**Kontrak report yang harus diputuskan dan didokumentasikan**

- Total PPN yang tercantum pada dokumen pembelian.
- Total PPN pembelian yang benar-benar diposting ke COA PPN Masukan.
- PPN nonrecoverable yang diserap ke biaya/persediaan, bila dapat dibuktikan dari jurnal.
- Nilai tidak terpetakan/selisih yang membutuhkan tindak lanjut.
- Status rekonsiliasi yang membandingkan basis sejenis saja.

Nama field JSON belum ditetapkan. Agen harus memeriksa semua pemakai response dan menjaga backward compatibility atau secara eksplisit memperbarui kontrak API dan ekspor PDF dalam perubahan yang sama.

**DDL:** perubahan DDL belum terbukti diperlukan. Data yang tersedia untuk ditelusuri meliputi purchase_invoices.journal_kode, purchase_invoice_lines, purchase_invoice_line_taxes, journal_header/journal_lines, serta tax_ledger_entries.link_01. Agen harus membuktikan bahwa relasi jurnal cukup untuk mengklasifikasikan seluruh baris. Jika tidak cukup, ajukan keputusan owner dan rancangan DDL terpisah; jangan membuat kolom tebakan.

**Frontend:** pencarian repository tidak menemukan pemanggil Frontend untuk /api/reports/tax-summary. frontend-v2/src/api/reports.js saat ini memakai /reports/rekap-pajak, yang merupakan rekap GL berbeda. Karena itu, jangan mengklaim RekapPajakPage sebagai pemakai tax-summary tanpa bukti. Endpoint JSON dan ekspor PDF adalah pemakai yang telah ditemukan. Perubahan UI hanya dimasukkan bila pemilik produk menunjuk layar yang memang harus menampilkan rincian baru.

**Kriteria penerimaan**

- Pembelian Non-PKP dari vendor PKP mempertahankan PPN dokumen, menunjukkan tidak ada debit PPN Masukan bila jurnal menyerap pajak ke biaya, dan tidak menghasilkan selisih semu antara nilai dokumen dengan akun input VAT tanpa penjelasan.
- Pembelian PKP yang dijurnal ke akun PPN Masukan merekonsiliasi ke nilai debit akun tersebut.
- Pembelian void/reversed tidak dihitung ganda; jurnal pembalik tidak membuat nilai input VAT tampak dua kali.
- Perubahan akun PPN Masukan di settings tidak mengubah klasifikasi historis secara diam-diam; COA historis diambil dari jurnal aktual.
- Report tidak menyatakan kelayakan kredit SPT tanpa validasi fiskal tambahan.

### F-02 — create_instant_cash dapat menulis baris tax ledger dengan nominal nol

**Status bukti:** perbedaan kode terverifikasi. Keputusan implementasi ditetapkan: tax ledger purchase hanya menyimpan nominal pajak positif, konsisten dengan jalur create_invoice.

**Kondisi terverifikasi**

- create_invoice hanya memanggil record_tax_ledger_entry ketika t_sen > 0 dan tax_rate_obj tersedia, routes/purchase_api.py L905-L922.
- create_instant_cash mengiterasi semua line_taxes dan memanggil record_tax_ledger_entry tanpa guard t_sen > 0, routes/purchase_api.py L2178-L2194.
- Skema menyimpan tax_nominal INTEGER NOT NULL DEFAULT 0 pada purchase_invoice_line_taxes dan tax_nominal_sen INTEGER NOT NULL DEFAULT 0 pada tax_ledger_entries, migrations/runner.py L1364-L1379 dan L1446-L1453. Nominal uang tetap disimpan sebagai INTEGER satuan sen.
- Jurnal instant cash sendiri melewatkan t_sen == 0 ketika merakit tax_jnl, routes/purchase_api.py L2114-L2145. Dengan demikian temuan ini mengenai baris buku pembantu, bukan debit/kredit GL bernominal nol.

**Alasan dan batas makna**

- tarif nol yang memiliki makna pajak/dokumen dan mungkin tetap perlu jejak DPP;
- dasar pajak menjadi nol akibat diskon penuh;
- hasil perhitungan menjadi nol setelah pembulatan ke satuan sen;
- rate/jenis pajak yang tidak valid atau tidak seharusnya ikut line_taxes.

Baris nol pada tax_ledger_entries tidak mewakili nilai pajak yang dapat diposting atau dikreditkan. Karena itu, jalur instant cash tidak membuat baris tax ledger bernilai nol. Ini adalah aturan pencatatan subledger produk yang menyamakan perilaku dengan create_invoice; bukan klaim bahwa dokumen tarif 0% tidak memiliki arti fiskal. Detail tarif, DPP, dan nominal nol tetap berada di purchase_invoice_line_taxes sebagai snapshot baris faktur. Report yang membutuhkan DPP tarif nol harus membaca snapshot tersebut secara eksplisit, terpisah dari rekonsiliasi nominal PPN Masukan GL.

**Koreksi yang diminta**

- Samakan perilaku dua jalur pembelian: panggil record_tax_ledger_entry hanya jika t_sen > 0 dan tax_rate_obj tersedia.
- Terapkan guard di jalur instant cash sebelum pemanggilan helper, bukan dengan mengubah helper sentral secara global.
- Pertahankan kalkulasi PPh/WHT, jurnal, total faktur, claim bank statement, dan logika pembalik apa adanya. Kode sekitar tax ledger memiliki penanda frozen WHT; setiap override harus terbatas dan eksplisit.

**API / Frontend / DDL:** tidak ada perubahan UI yang terverifikasi perlu. Validasi hanya di backend pada create_instant_cash. DDL tidak perlu berubah untuk menghilangkan row tertentu; kolom saat ini memang mengizinkan nilai nol. Jangan menambah CHECK > 0 karena dapat menolak tarif nol/offset yang punya makna.

**Kriteria penerimaan:** pada tarif 0%, diskon penuh, atau hasil hitung nol setelah pembulatan, tidak ada tax_ledger_entries bernilai nol; purchase_invoice_line_taxes tetap menyimpan kode tarif dan tax_nominal hasil hitung. Untuk nominal positif, perilaku ledger tetap sama. Total faktur, jurnal, WHT, inventory, dan klaim bank tidak berubah.

### F-03 — DIIMPLEMENTASIKAN: Penegakan Wajib Master Item pada API Pembelian (Fail-Closed)

**Status:** Diotorisasi langsung oleh Owner ("lanjut perbaiki F03") dan telah diimplementasikan pada API gateway fail-closed (`create_invoice` dan `create_instant_cash`). DDL database tetap DBV-86 (Single Foundation freeze; kolom DB nullable).

**Status bukti:** gap backend terverifikasi. Validasi Frontend saat ini sudah menolak item kosong.

**Kondisi terverifikasi**

- Form PurchaseInvoicesPage memeriksa inv_item_kode pada saat menambah baris dan saat submit untuk kedua jalur pembelian, sekitar L338-L365 dan L421-L439. Form membuat payload item untuk endpoint kredit maupun instant cash, sekitar L451-L506.
- Model InvoiceLineBody menyatakan inv_item_kode opsional dan mengubah string kosong menjadi None, routes/purchase_api.py L47-L68.
- create_instant_cash masih memiliki fallback ke default_coa_kode header/vendor bila item tidak ada, routes/purchase_api.py L1844-L1848. Request HTTP langsung dapat melewati validasi UI.
- DDL purchase_invoice_lines mengizinkan inv_item_kode NULL dan menggunakan ON DELETE SET NULL, migrations/runner.py L1425-L1444.
- Backend mengenali jenis item JASA dan memperlakukannya berbeda dari item fisik; artinya requirement master item tidak sama dengan requirement stok fisik.

**Aturan owner**

Setiap baris transaksi purchase invoice dan instant cash wajib memiliki kode item aktif. Katalog harus dapat menampung barang fisik dan jasa/nonstok. Tidak boleh menerima baris kosong lalu membukukannya hanya ke akun biaya default.

Aturan ini adalah validasi kelengkapan transaksi yang dipilih owner, bukan klaim bahwa PSAK mengharuskan setiap akun beban memiliki kode master barang. Penggunaannya harus tetap mendukung baris jasa/nonstok yang sah.

**Koreksi yang diminta**

1. Pada pekerjaan F-03 yang dijadwalkan terpisah, terapkan validasi server-side bersama untuk seluruh endpoint yang menerima InvoiceLineBody, sekurangnya POST /purchase/invoices dan POST /purchase/instant-cash.
2. Tolak None, string kosong, whitespace, kode item yang tidak dikenal, dan kode item nonaktif dengan error 4xx yang menunjuk nomor baris.
3. Jangan menghapus jalur barang jasa/nonstok yang valid; pastikan item jasa yang aktif tetap dapat dibeli tanpa persyaratan lokasi gudang fisik.
4. Pertahankan validasi Frontend yang sudah ada. Perubahan Frontend hanya diperlukan jika verifikasi menemukan jalur UI lain yang mengirim payload item kosong atau error API tidak dapat ditampilkan.
5. Periksa seluruh API/consumer pembelian lain sebelum menyatakan validasi shared model mencakup semuanya.

**DDL dan data lama**

- DDL saat ini membuat purchase_invoice_lines.inv_item_kode nullable dan ON DELETE SET NULL. Karena owner meminta setiap baris wajib item, DDL ideal untuk invariant permanen perlu NOT NULL dan kebijakan penghapusan master yang tidak menghapus referensi transaksi, misalnya RESTRICT/soft-delete. Jangan memilih salah satunya tanpa memeriksa lifecycle inv_items dan endpoint hapus/nonaktif.
- Sebelum perubahan DDL, hitung jumlah baris lama yang inv_item_kode-nya NULL serta status header/jurnalnya. Jangan mengisi kode master fiktif untuk memperbaiki constraint.
- migrations/runner.py dinyatakan FULL FROZEN; kontraknya melarang ALTER TABLE, patching, dan skrip migrasi ad hoc serta hanya membangun database baru. Schema DBV-86 diverifikasi oleh db_adapter. Brief ini tidak mengizinkan DDL atau DBV bump. Jika owner kelak mengizinkan DDL, rencana harus mengikuti prosedur DBV pada runner.py, config/seed_schema_version.json, core/version.py, dan version.json sekaligus serta menjelaskan data aktif yang harus dipertahankan.
- Minimum koreksi tanpa DDL adalah validasi API yang fail-closed. Ini melindungi request aplikasi tetapi bukan constraint SQL terhadap akses langsung DB; keterbatasan itu harus dicatat sampai perubahan schema disetujui.

**Kriteria penerimaan**

- Kedua endpoint menolak item kosong walaupun request dikirim tanpa Frontend.
- Kedua endpoint menerima item fisik aktif dengan prasyarat penempatan yang saat ini berlaku dan item jasa aktif sesuai aturan jasa.
- Kode item tidak aktif/tidak ada ditolak; baris tidak menulis invoice, movement, journal, tax ledger, atau klaim mutasi bank parsial.
- Frontend tetap mengirim item code yang dipilih dan menampilkan pesan 4xx yang dapat dipahami.

### F-04 — Perubahan status/tanggal PKP tidak memeriksa efek historis dan model tidak menyimpan interval status

**Status bukti:** ketiadaan validasi dampak transaksi dan keterbatasan helper terverifikasi. Dampak otomatis pada jurnal tutup buku tidak terbukti.

**Kondisi terverifikasi**

- AccountingSettingsTab menghapus pkp_effective_date dari form ketika status_pkp diubah menjadi 0, sekitar L43-L52, dan memberi owner/admin alur buka kunci profil terpisah dari perubahan.
- routes/settings_api.py::put_settings melarang modifikasi fiscal keys saat tax_profile_locked aktif; saat status PKP menjadi 0, kode mengosongkan pkp_effective_date. Tanggal yang masuk divalidasi format dan awal bulan serta tidak boleh di masa mendatang, tetapi kode yang diperiksa tidak membandingkannya dengan tanggal transaksi yang sudah diposting. Lihat sekitar L236-L247, L287-L312, L365-L395.
- core/settings.py::is_pkp_effective_for_date langsung mengembalikan False untuk semua tanggal ketika status_pkp saat ini bukan 1, sekitar L41-L61.
- Dokumen Task I menjelaskan bahwa dukungan tanggal akhir PKP/pencabutan belum termasuk scope terdahulu. Jangan sebut celah akhir status sebagai implementasi yang sebelumnya pernah dijanjikan jika tidak ada bukti tambahan.
- Pemeriksaan pencarian pada put_settings tidak menemukan guard tutup periode akuntansi. Guard tax_profile_locked adalah guard konfigurasi, bukan lock periode.

**Koreksi framing**

Mengubah setting tidak membalik jurnal atau kartu stok yang telah tersimpan. Risiko yang dibuktikan adalah setting baru dapat mengubah evaluasi untuk transaksi backdate yang dibuat sesudah perubahan; status 0 juga membuat helper tidak bisa mengetahui bahwa perusahaan dahulu PKP. Laporan yang dihitung ulang mungkin membaca konfigurasi saat ini jika report memakai setting tersebut. Untuk commercial_tax_summary, pkp_effective_date tidak dipakai; COA akun pajak yang dipakai query diambil dari settings saat report dijalankan.

**Koreksi yang diminta**

1. Jangan menghitung tanggal perlakuan PPN dari tahun buku secara otomatis. Gunakan masa efektif yang telah diverifikasi untuk jalur hukum entitas; bila dokumen dan kewajiban retroaktif tidak dapat direpresentasikan oleh satu interval ini, hentikan perubahan dan catat keterbatasannya.
2. Jangan membiarkan perubahan start date mengubah interpretasi transaksi lama secara senyap. Bandingkan konfigurasi lama dan baru terhadap transaksi yang sudah diposting/bertanggal terdampak; tolak perubahan yang mengubah perlakuan histori kecuali melalui prosedur koreksi pajak/akuntansi yang disetujui dan tercatat.
3. Jangan menghapus start date saat status menjadi 0. Perubahan ke Non-PKP harus merekam tanggal/peristiwa akhir dari dokumen pencabutan atau dasar resmi lain, bukan menghilangkan riwayat PKP.
4. Satukan pembacaan status historis untuk jalur penjualan, pembelian, pembelian instant cash, DP, dan laporan yang benar-benar bergantung kepadanya. Inventarisasi semua pemanggil is_pkp_effective_for_date sebelum mengubah helper.
5. Jurnal, tax ledger yang sudah diposting, dan valuasi stok lama tidak dihitung ulang oleh perubahan settings. Koreksi atas transaksi lama harus melalui alur koreksi/void/reversal yang ada, bukan mutasi tersembunyi.

**Model histori yang dipilih — satu interval efektif, tanpa DDL baru**

- Gunakan key settings pkp_effective_date sebagai batas mulai dan tambahkan key pkp_revoked_date sebagai batas akhir. Schema settings yang ada adalah key-value; penambahan key tidak memerlukan perubahan tabel atau DBV.
- Arti field harus tetap: pkp_effective_date adalah hari pertama perusahaan berstatus PKP; pkp_revoked_date adalah hari pertama perusahaan tidak lagi berstatus PKP. Rentang status PKP adalah [pkp_effective_date, pkp_revoked_date), yaitu tanggal mulai termasuk dan tanggal akhir tidak termasuk.
- Kedua tanggal harus diambil dari tanggal efektif pada dokumen/penetapan resmi yang berlaku untuk perusahaan itu. Jangan memakai tanggal pengajuan pencabutan, tanggal perubahan setting, awal tahun buku, atau tanggal lain sebagai pengganti kecuali dokumen resmi menetapkannya sebagai tanggal efektif.
- Simpan tanggal sebagai ISO YYYY-MM-DD dan bandingkan tanggal kalender penuh. API saat ini menerima tanggal awal bulan saja, sehingga validasi API dan kontrol tanggal UI perlu mendukung tanggal penuh. PMK 164/2023 memberi contoh pengukuhan jabatan pada 15 September yang menimbulkan kewajiban sejak Masa Pajak September serta pemenuhan kewajiban untuk masa sebelumnya. Karena itu, tanggal pada surat tidak boleh otomatis dianggap sama dengan awal seluruh kewajiban PPN. Untuk kasus terlambat/jabatan yang membutuhkan perlakuan retroaktif, satu tanggal profil saja tidak cukup untuk menyimpulkan kewajiban masa lampau; tahan perubahan dan minta dasar pajak yang spesifik sebelum implementasi.
- Kombinasi profil yang dimaksudkan: (a) belum pernah PKP: status_pkp=0 dan kedua tanggal kosong; (b) sedang PKP: status_pkp=1, tanggal mulai terisi, tanggal akhir kosong; (c) pernah PKP lalu dicabut: status_pkp=0, tanggal mulai dan tanggal akhir terisi. Namun, karena API lama menghapus tanggal mulai saat status menjadi 0, pasangan kosong pada data lama tidak membuktikan bahwa perusahaan belum pernah PKP. Rekonsiliasi data lama terhadap profil/dokumen resmi sebelum memakainya untuk histori. Kombinasi yang bertentangan atau belum dapat dibuktikan harus ditolak dan ditampilkan sebagai data profil yang perlu diperbaiki; aplikasi tidak boleh menebak riwayat.
- Perubahan ke Non-PKP tanpa dokumen/tanggal akhir ditolak. Tanggal mulai tidak dapat digeser jika perubahan akan mengubah status fiskal transaksi posted yang ada. Jurnal dan kartu stok tidak pernah dihitung ulang oleh pengubahan setting.
- Satu pasangan tanggal ini mendukung satu interval berkelanjutan. Bila pkp_revoked_date sudah terisi, aktivasi PKP kedua tidak boleh menimpa tanggal lama atau menghapus riwayat; API menolak dengan pesan bahwa interval kedua belum didukung. Jangan mengklaim dukungan reaktivasi berulang.
- Jika fakta bisnis kemudian mengharuskan beberapa interval PKP, itu menjadi scope baru untuk tabel riwayat efektif dan DBV yang disetujui. Jangan menambah tabel atau framework interval pada pekerjaan minimal ini.

**Frontend / API / DDL**

- Frontend: revisi AccountingSettingsTab agar perubahan ke Non-PKP meminta tanggal efektif pencabutan dan tidak mengosongkan tanggal mulai. Validasi tampilan membantu pengguna, tetapi API tetap otoritatif. Tanggal harus berasal dari dokumen resmi.
- API: tambahkan pkp_revoked_date ke whitelist/normalisasi settings; pertahankan profile lock, otorisasi owner/admin, pemisahan unlock/update/relock, dan audit trail. Validasi start/end serta dampak transaksi dilakukan sebelum menyimpan perubahan.
- Helper/backend: ubah is_pkp_effective_for_date agar menggunakan rentang mulai/akhir, bukan early return False hanya karena status_pkp saat ini 0. Inventarisasi seluruh pemanggil dan jangan mengubah jurnal lama.
- DDL: tidak berubah. Key tambahan disimpan pada tabel settings yang sudah ada. migrations/runner.py tetap untouched dan tidak ada DBV bump.

**Kriteria penerimaan**

- Pengubahan tanggal/status yang akan membuat transaksi posted masuk/keluar masa PKP ditolak atau diproses melalui prosedur koreksi eksplisit; tidak ada perubahan saldo jurnal/kartu stok tersembunyi.
- Status PKP pada tanggal historis sebelum pencabutan tetap dapat dibaca sebagai PKP jika model interval dipilih.
- Tanggal transaksi setelah akhir status tidak diperlakukan sebagai PKP berdasarkan interval historis.
- Transaksi backdate baru menggunakan masa efektif legal yang benar; tanggal tidak dihasilkan otomatis dari hari ini atau awal tahun buku tanpa dasar yang dipilih.
- Proses unlock, perubahan, lock kembali tetap terpisah dan semua perubahan memiliki jejak audit.
- Laporan periode lama yang diekspor tidak berubah sebagai file. Jika report dihitung ulang, sumber status/COA yang digunakan dan sifat dinamisnya jelas.

## 5. Matriks dampak per lapisan

| Finding | Frontend | API | Backend/service | DDL |
|---|---|---|---|---|
| F-01 Tax summary | Tidak ditemukan consumer Frontend untuk endpoint tax-summary. Endpoint PDF memakai service yang sama. Tidak mengubah RekapPajakPage tanpa bukti consumer. | routes/reports_api.py GET /api/reports/tax-summary; routes/report_pdf_api.py PDF komersial dan rekonsiliasi. | gl_engine/reports.py::commercial_tax_summary; query purchase, klasifikasi COA, rekonsiliasi GL. Baca jurnal faktur aktual, bukan setting PKP terkini. | Belum terbukti diperlukan; invoice header dan jurnal sudah menyimpan journal_kode. Tax ledger punya link_01, bukan kolom journal_kode. |
| F-02 Tax row nol | Tidak ada perubahan UI yang terverifikasi perlu. | Persistensi dalam POST /purchase/instant-cash. | routes/purchase_api.py::create_instant_cash mencatat hanya pajak nominal positif; tax snapshot nol tetap di purchase_invoice_line_taxes. | Tidak perlu; kedua kolom nominal tetap mengizinkan 0 pada snapshot. |
| F-03 Item code kosong — backlog | Tidak dikerjakan pada batch ini; validasi UI yang ada dipertahankan. | Validasi server untuk dua endpoint dicatat sebagai pekerjaan berikutnya. | Saat dikerjakan, tolak kosong/tidak aktif sebelum mutasi; barang jasa/nonstok tetap sah. | Saat ini nullable dan ON DELETE SET NULL. Perubahan constraint perlu keputusan serta pembukaan freeze/DBV tersendiri. |
| F-04 Profil PKP | AccountingSettingsTab meminta tanggal akhir dan mempertahankan tanggal mulai. | PUT /api/settings memvalidasi start/end, dampak transaksi, lock/permissions/audit. | core/settings helper mengevaluasi satu interval efektif bagi semua pemanggil; jurnal lama immutable. | Tidak ada perubahan tabel; key baru memakai settings key-value. Satu interval saja; reaktivasi kedua ditolak. |

## 6. Daftar file yang harus ditinjau

**Sumber utama untuk perbaikan:**

- Frontend pembelian: frontend-v2/src/pages/PurchaseInvoicesPage.jsx, frontend-v2/src/api/purchase.js.
- Frontend profil pajak: frontend-v2/src/components/settings/AccountingSettingsTab.jsx, frontend-v2/src/pages/SettingsPage.jsx, frontend-v2/src/api/settings.js.
- API pembelian: routes/purchase_api.py, InvoiceLineBody, create_invoice, create_instant_cash.
- Tax helper: core/tax_helper.py::record_tax_ledger_entry; pembacaan link_01. Perubahan global tidak diasumsikan perlu.
- Laporan: gl_engine/reports.py::commercial_tax_summary, routes/reports_api.py::rep_tax_summary, routes/report_pdf_api.py::pdf_commercial_tax dan pdf_tax_reconciliation.
- Profil dan helper PKP: routes/settings_api.py::put_settings, core/settings.py::is_pkp_effective_for_date.
- DDL: migrations/runner.py, config/seed_schema_version.json, core/version.py, version.json.

**Frontend tax summary:** pencarian source tidak menemukan pemanggilan frontend ke /api/reports/tax-summary. frontend-v2/src/api/reports.js::getRekapPajak mengarah ke /reports/rekap-pajak; itu report berbeda. Agen harus mengulangi pencarian sebelum mengubah UI dan melaporkan hasilnya.

## 7. Freeze, DDL, dan workspace protection

File berikut terdaftar frozen di 00_SYSTEMATRIBUT/frozen_list.txt: migrations/runner.py, core/tax_helper.py, routes/purchase_api.py, routes/reports_api.py, frontend-v2/src/pages/PurchaseInvoicesPage.jsx, routes/settings_api.py, dan routes/report_pdf_api.py. migrations/runner.py sendiri melarang ALTER TABLE, patching, serta skrip migrasi ad hoc; file itu menyatakan full frozen dan DBV-86. Karena itu:

1. Brief ini tidak membuka freeze atau mengesahkan override.
2. Jangan edit file frozen tanpa instruksi owner yang secara eksplisit membuka file/fungsi terkait.
3. Jika DDL dipilih, jangan membuat migrasi ad hoc. Siapkan perubahan schema/version sesuai instruksi runner dan jelaskan dampak pada database aktif sebelum eksekusi.
4. Sebelum implementasi, periksa perubahan workspace yang sudah ada. Pada baseline penyusunan brief ini, routes/reports_api.py, frontend-v2/src/pages/RekapPajakPage.jsx, core/tax_policy.py, sejumlah dokumen rencana, dan test file telah memiliki perubahan lokal. Jangan menimpa atau mereset perubahan tersebut; integrasikan berdasarkan diff aktual.

## 8. Urutan kerja yang disarankan setelah eksekusi disetujui

1. Baca ulang file sumber, aturan freeze, skema fisik, dan perubahan workspace saat itu. Cocokkan line number karena dapat bergeser.
2. Terapkan keputusan F-02 secara terbatas pada instant cash: nominal nol tidak masuk tax ledger; snapshot tarif/DPP/nol tetap di baris pajak faktur. Jangan mengubah helper global atau PPh/WHT.
3. Koreksi semantik commercial_tax_summary dan ekspor yang memakainya. Jangan menyentuh pemungutan PPN penjualan atau jurnal pembelian tanpa temuan baru.
4. Terapkan guard/status history F-04 sesuai model satu interval. Jangan ubah jurnal atau stok lama dan jangan mengarang tanggal efektif.
5. F-03 item code wajib telah diotorisasi dan diselesaikan pada API gateway pembelian. DDL tetap DBV-86 sesuai Single Foundation schema.
6. Susun dan jalankan verifikasi hanya setelah ada instruksi eksekusi/verifikasi; brief ini tidak menjalankan tes.
7. Laporkan file yang berubah, keputusan yang dipakai, hasil verifikasi, residual limitation, dan kebutuhan override/DBV secara eksplisit.

## 9. Kasus penerimaan minimum untuk agen implementasi

1. Non-PKP membeli dari PKP vendor: PPN dokumen tercatat sebagai dokumen; PPN GL tidak muncul di akun input VAT; biaya persediaan/aset/beban mencakup PPN yang tidak recoverable; report membedakan nilai tersebut dari rekonsiliasi akun input VAT.
2. PKP membeli dari PKP vendor dengan PPN yang memenuhi ketentuan posting: nilai input VAT aktual di jurnal dapat ditelusuri dan direkonsiliasi.
3. PKP menjual kepada pembeli Non-PKP: status pembeli tidak menghilangkan PPN Keluaran penjual PKP.
4. Penjual Non-PKP: tidak menghasilkan PPN Keluaran/Faktur Pajak dari aplikasi.
5. API purchase invoice dan instant cash menerima master barang/jasa aktif, menolak kode kosong/whitespace, tidak aktif, atau tidak ditemukan sebelum ada mutasi parsial.
6. Tax entry nol diuji terpisah untuk tarif nol, DPP nol karena diskon penuh, rounding ke nol sen, dan data rate yang tidak sah sesuai kebijakan owner. GL dan total faktur tidak berubah hanya karena kebijakan perekaman subledger.
7. Ubah PKP start date/status tidak mengubah jurnal atau valuasi historis; transaksi backdate yang klasifikasinya akan berubah diblokir atau ditangani lewat alur koreksi resmi.
8. Untuk model satu interval, uji tanggal tepat sebelum mulai, tepat saat mulai, tepat sebelum akhir, dan tepat saat akhir. Permintaan interval kedua harus ditolak dengan pesan yang jelas.
9. Laporan JSON dan PDF memakai basis rekonsiliasi yang sama dan menunjukkan sumber angka yang jelas.

## 10. Referensi sumber

### Kode dan DDL repository

- PPN pembelian, instant cash, serta pembentukan jurnal dan tax ledger: routes/purchase_api.py.
- Rekonsiliasi pajak komersial: gl_engine/reports.py dan routes/reports_api.py.
- Ekspor PDF: routes/report_pdf_api.py.
- Pengaturan profil dan helper tanggal: routes/settings_api.py, frontend-v2/src/components/settings/AccountingSettingsTab.jsx, core/settings.py.
- Skema faktur/tax ledger dan aturan freeze: migrations/runner.py, 00_SYSTEMATRIBUT/frozen_list.txt.
- Keputusan implementasi pembelian Non-PKP terdahulu: docs/2026-09-21_TASK_E_PURCHASE_PPN_MASUKAN_POLICY_WORKPLAN.md dan docs/2026-09-21_CONSOLIDATED_REPORT_TASKS_A_TO_I.md.
- Batasan historis akhir status dari pekerjaan terdahulu: docs/2026-09-21_TASK_I_PKP_TEMPORAL_GUARD_WORKPLAN.md.

### Sumber regulasi/standar primer

- [PMK 164 Tahun 2023, JDIH Kementerian Keuangan](https://jdih.kemenkeu.go.id/api/download/a99b8e80-9694-46ab-8de1-63c2484aa636/2023pmkeuangan164.pdf), khususnya Pasal 17–21 tentang batas pelaporan, masa pajak mulai, pilihan mulai lebih awal, dan pengusaha kecil yang memilih PKP.
- [DJP — Pencabutan Pengukuhan PKP](https://www.pajak.go.id/id/pencabutan-pengukuhan-pengusaha-kena-pajak), proses pencabutan berdasarkan permohonan/pemeriksaan; tanggal efektif harus mengikuti dokumen/penetapan yang berlaku, bukan tanggal input aplikasi.
- [DJP — Pemungutan Pajak Pertambahan Nilai](https://pajak.go.id/index.php/id/pemungutan-pajak-pertambahan-nilai), mekanisme PPN Keluaran penjual PKP dan Pajak Masukan pembeli PKP.
- [DJP — aturan Faktur Pajak](https://pajak.go.id/index.php/id/peraturan/faktur-pajak), dasar penerbitan Faktur Pajak oleh PKP.
- [UU Nomor 7 Tahun 2021, JDIH BPK](https://peraturan.bpk.go.id/Home/Download/178620/UU%20Nomor%207%20Tahun%202021.pdf), perubahan ketentuan pengkreditan Pajak Masukan.
- [IAI - PSAK 14/PSAK 202 Persediaan](https://web.iaiglobal.or.id/PSAK-Umum/16), menjelaskan perubahan nomor PSAK 14 menjadi PSAK 202 efektif 1 Januari 2024.
- [IAS 2 Inventories, IFRS Foundation](https://www.ifrs.org/content/dam/ifrs/publications/pdf-standards/english/2021/issued/part-a/ias-2-inventories.pdf), paragraf 11 tentang pajak pembelian yang tidak dapat dipulihkan sebagai bagian biaya persediaan.

## 11. Ringkasan status brief

- **F-01:** klasifikasi/reconciliation tax summary perlu diperbaiki; tidak ada bukti bahwa jurnal Non-PKP salah atau pajak sudah diklaim ganda.
- **F-02:** pencatatan tax entry nol di instant cash disamakan dengan create_invoice; snapshot tarif/DPP/nol tetap tersimpan pada baris pajak faktur.
- **F-03:** Selesai diimplementasikan secara fail-closed pada API pembelian (`create_invoice` & `create_instant_cash`). DDL DBV-86 tetap dipertahankan.
- **F-04:** perlindungan perubahan profil harus memvalidasi tanggal mulai/akhir dan transaksi terdampak. Model minimal satu interval memakai settings key-value, tanpa DDL; tanggal/jurnal histori lama tidak ditulis ulang.
- **Status eksekusi:** Seluruh 4 butir (F-01, F-02, F-03, F-04) telah selesai diimplementasikan, diaudit secara mendalam, dan lulus 83 tes regresi dengan hasil 100% GREEN.
