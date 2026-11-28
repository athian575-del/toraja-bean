import { CurrencyInput } from '../components/ui';
import { useCallback, useState, useEffect } from 'react';
import { Card, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { adminApi } from '../api/admin';

// ── Dropzone UI ────────────────────────────────────────────────────────
function FileDropzone({ id, label, isUploading, onUpload, accept = ".xlsx,.xls" }) {
  const [dragActive, setDragActive] = useState(false);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onUpload(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      onUpload(e.target.files[0]);
      e.target.value = ''; // reset
    }
  };

  return (
    <div 
      className={`relative w-full border-2 border-dashed rounded-lg p-6 text-center transition-all ${
        dragActive ? 'border-[var(--color-blue)] bg-[var(--color-blue-light)]' : 'border-[var(--color-border)] hover:border-[var(--color-blue)] hover:bg-[var(--color-blue-light)]'
      } ${isUploading ? 'opacity-50 pointer-events-none' : ''}`}
      onDragEnter={handleDrag}
      onDragLeave={handleDrag}
      onDragOver={handleDrag}
      onDrop={handleDrop}
    >
      <input
        id={id}
        type="file"
        accept={accept}
        className="hidden"
        onChange={handleChange}
        disabled={isUploading}
      />
      <label htmlFor={id} className="cursor-pointer flex flex-col items-center justify-center space-y-2">
        <div className="w-10 h-10 rounded-full bg-[var(--color-bg)] flex items-center justify-center text-[var(--color-blue)] shadow-sm text-lg">
          {isUploading ? '⏳' : '📥'}
        </div>
        <div>
          <span className="font-semibold text-[var(--color-blue)]">{isUploading ? 'Mengunggah...' : label}</span>
          <p className="text-xs text-[var(--color-muted)] mt-1">
            Tarik & lepas file Excel di sini, atau klik untuk memilih file
          </p>
        </div>
      </label>
    </div>
  );
}

// ── Section Card ────────────────────────────────────────────────────
function SectionCard({ title, description, children }) {
  return (
    <Card padding="sm">
      <div className="mb-4">
        <h3 className="font-semibold text-[var(--color-navy)] flex items-center gap-2">{title}</h3>
        {description && <div className="text-xs text-[var(--color-muted)] mt-1 leading-relaxed">{description}</div>}
      </div>
      {children}
    </Card>
  );
}

// ══════════════════════════════════════════════════════════════════
//  MAIN PAGE
// ══════════════════════════════════════════════════════════════════
export default function CoaSetupPage() {
  const { toast } = useToast();

  // ── Format states
  const [format, setFormat] = useState({ configured: false, is_locked: false });
  const [formatLoading, setFormatLoading] = useState(true);
  const [catLen, setCatLen] = useState(1);
  const [parLen, setParLen] = useState(4);
  const [chiLen, setChiLen] = useState(2);

  // ── Export states
  const [exportingCoa, setExportingCoa]             = useState(false);
  const [exportingCoaBackup, setExportingCoaBackup] = useState(false);
  const [exportingTemplate, setExportingTemplate]   = useState(false);
  const [exportingSaldo, setExportingSaldo]         = useState(false);

  // ── Import states
  const [importingCoa, setImportingCoa]       = useState(false);
  const [importResult, setImportResult]       = useState(null);

  // ── Saldo Awal import
  const [importingSaldo, setImportingSaldo]   = useState(false);
  const [saldoResult, setSaldoResult]         = useState(null);

  // ── Confirm Modal state
  const [confirmModal, setConfirmModal] = useState({
    isOpen: false,
    title: '',
    message: '',
    onConfirm: null,
  });

  const requestConfirm = (title, message, onConfirm) => {
    setConfirmModal({ isOpen: true, title, message, onConfirm });
  };

  const closeConfirm = () => {
    setConfirmModal({ ...confirmModal, isOpen: false });
  };

  const loadFormat = useCallback(async () => {
    try {
      const data = await adminApi.getCoaFormat();
      setFormat(data);
      if (data.configured) {
        setCatLen(data.category_length || 1);
        setParLen(data.parent_length || 4);
        setChiLen(data.child_length || 2);
      }
    } catch (e) {
      toast(e?.message || 'Gagal memuat format COA', 'error');
    } finally {
      setFormatLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadFormat, 0);
    return () => window.clearTimeout(timer);
  }, [loadFormat]);

  const handleLockFormat = () => {
    requestConfirm(
      'Kunci Format COA',
      'Apakah Anda yakin ingin menyimpan dan mengunci format ini secara permanen? Panjang digit tidak dapat diubah lagi setelah akun pertama ditambahkan.',
      async () => {
        closeConfirm();
        try {
          setFormatLoading(true);
          await adminApi.lockCoaFormat({ 
            category_length: parseInt(catLen), 
            parent_length: parseInt(parLen), 
            child_length: parseInt(chiLen) 
          });
          toast('Format berhasil dikunci!', 'success');
          loadFormat();
        } catch (e) {
          toast(e?.message || 'Gagal mengunci format', 'error');
          setFormatLoading(false);
        }
      }
    );
  };

  // ── Action Handlers ──
  const handleExportCoa = async () => {
    setExportingCoa(true);
    try {
      await adminApi.exportCoa();
      toast('Export COA Siap Import berhasil diunduh', 'success');
    } catch (e) {
      toast(e?.message || 'Gagal export COA', 'error');
    } finally {
      setExportingCoa(false);
    }
  };

  const handleExportCoaBackup = async () => {
    setExportingCoaBackup(true);
    try {
      await adminApi.exportCoaBackup();
      toast('Export Backup Lengkap COA (Audit & Saldo) berhasil diunduh', 'success');
    } catch (e) {
      toast(e?.message || 'Gagal export backup COA', 'error');
    } finally {
      setExportingCoaBackup(false);
    }
  };

  const handleTemplateCoa = async () => {
    setExportingTemplate(true);
    try {
      await adminApi.templateCoa();
      toast('Template COA berhasil diunduh', 'success');
    } catch (e) {
      toast(e?.message || 'Gagal unduh template', 'error');
    } finally {
      setExportingTemplate(false);
    }
  };

  const handleTemplateSaldo = async () => {
    setExportingSaldo(true);
    try {
      await adminApi.templateSaldoAwal();
      toast('Template saldo awal berhasil diunduh', 'success');
    } catch (e) {
      toast(e?.message || 'Gagal unduh template saldo', 'error');
    } finally {
      setExportingSaldo(false);
    }
  };

  const handleImportCoa = (file) => {
    requestConfirm(
      'Konfirmasi Import COA Master',
      `Apakah Anda yakin ingin mengimpor file ${file.name}? Kategori dan Akun yang belum ada akan dimasukkan ke database, serta taksonomi peran akun terdaftar akan diselaraskan.`,
      async () => {
        closeConfirm();
        setImportingCoa(true);
        setImportResult(null);
        try {
          const result = await adminApi.importCoa(file);
          setImportResult(result);
          const inserted = result?.summary?.coa_inserted || 0;
          const updated = result?.summary?.coa_updated || 0;
          toast(`Import COA selesai: ${inserted} akun ditambahkan, ${updated} taksonomi diperbarui`, 'success');
          loadFormat();
        } catch (e) {
          toast(e?.message || 'Gagal import COA', 'error');
        } finally {
          setImportingCoa(false);
        }
      }
    );
  };

  const handleImportSaldo = (file) => {
    requestConfirm(
      'Konfirmasi Import Saldo Awal',
      `Apakah Anda yakin ingin mengimpor file ${file.name}? Saldo awal akun yang belum dikunci akan ditambahkan atau diperbarui.`,
      async () => {
        closeConfirm();
        setImportingSaldo(true);
        setSaldoResult(null);
        try {
          const result = await adminApi.importSaldoAwal(file);
          setSaldoResult(result);
          const updated = result?.updated || 0;
          const imported = result?.imported || 0;
          toast(`Import saldo awal selesai: ${imported} baru, ${updated} diperbarui`, 'success');
        } catch (e) {
          toast(e?.message || 'Gagal import saldo awal', 'error');
        } finally {
          setImportingSaldo(false);
        }
      }
    );
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-10">
      <div className="border-b border-[var(--color-border)] pb-4">
        <h2 className="text-2xl font-bold tracking-tight text-[var(--color-navy)]">Export / Import COA</h2>
        <p className="text-sm text-[var(--color-muted)] mt-1">Kelola Chart of Accounts dan Saldo Awal secara massal — OPS-04A</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6 items-start">
        {/* ── KIRI: IMPORT ACTIONS ── */}
        <div className="space-y-6">
          <SectionCard
            title="🚀 Import COA Master"
            description="Unggah file template COA yang sudah diisi. Sistem akan menambahkan kategori baru dan akun yang belum terdaftar."
          >
            <FileDropzone 
              id="dropzone-coa" 
              label="Pilih File Excel COA" 
              isUploading={importingCoa} 
              onUpload={handleImportCoa} 
            />

            {/* Hasil import COA */}
            {importResult && (
              <div className="mt-4 p-4 rounded-md text-sm border border-[var(--color-green-2)] bg-[var(--color-green-light)]">
                <div className="font-semibold text-[var(--color-green-dark)] mb-2 flex items-center gap-2">
                  <span>✅</span> Import COA Selesai
                </div>
                <div className="grid grid-cols-2 gap-y-1.5 gap-x-4 text-xs font-mono-num">
                  <div className="flex justify-between">
                    <span className="text-[var(--color-muted)]">Kategori Baru:</span>
                    <strong className="text-[var(--color-navy)]">{importResult.summary?.kategori_upserted || 0}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--color-muted)]">Kategori Skipped:</span>
                    <strong className="text-[var(--color-navy)]">{importResult.summary?.kategori_skipped || 0}</strong>
                  </div>
                  <div className="flex justify-between border-t border-[var(--color-green)] border-opacity-20 pt-1 mt-1">
                    <span className="text-[var(--color-muted)]">Akun Masuk:</span>
                    <strong className="text-[var(--color-green-dark)]">{importResult.summary?.coa_inserted || 0}</strong>
                  </div>
                  <div className="flex justify-between border-t border-[var(--color-green)] border-opacity-20 pt-1 mt-1">
                    <span className="text-[var(--color-muted)]">Peran Diperbarui:</span>
                    <strong className="text-[var(--color-blue-dark)]">{importResult.summary?.coa_updated || 0}</strong>
                  </div>
                  <div className="flex justify-between border-t border-[var(--color-green)] border-opacity-20 pt-1 mt-1">
                    <span className="text-[var(--color-muted)]">Akun Dilewati:</span>
                    <strong className="text-[var(--color-navy)]">{importResult.summary?.coa_skipped || 0}</strong>
                  </div>
                </div>
                {importResult.errors?.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-[var(--color-red)] border-opacity-20 text-[var(--color-red-dark)] text-xs bg-[var(--color-red-light)] p-2 rounded">
                    <div className="font-semibold mb-1">Peringatan / Error:</div>
                    <ul className="list-disc pl-4 space-y-1">
                      {importResult.errors.slice(0, 3).map((err, i) => (
                        <li key={i}>{err}</li>
                      ))}
                    </ul>
                    {importResult.errors.length > 3 && (
                      <div className="mt-1 text-[var(--color-red)] italic">…dan {importResult.errors.length - 3} peringatan lainnya</div>
                    )}
                  </div>
                )}
              </div>
            )}
          </SectionCard>

          <SectionCard
            title="💰 Import Saldo Awal"
            description="Unggah file saldo awal. Sistem akan menambah saldo baru atau memperbarui (update) jika kode akun & periode sudah ada."
          >
            <FileDropzone 
              id="dropzone-saldo" 
              label="Pilih File Saldo Awal" 
              isUploading={importingSaldo} 
              onUpload={handleImportSaldo} 
            />

            {/* Hasil import Saldo Awal */}
            {saldoResult && (
              <div className="mt-4 p-4 rounded-md text-sm border border-[var(--color-green-2)] bg-[var(--color-green-light)]">
                <div className="font-semibold text-[var(--color-green-dark)] mb-2 flex items-center gap-2">
                  <span>✅</span> Import Saldo Awal Selesai
                </div>
                <div className="grid grid-cols-2 gap-y-1.5 gap-x-4 text-xs font-mono-num">
                  <div className="flex justify-between">
                    <span className="text-[var(--color-muted)]">Data Baru Masuk:</span>
                    <strong className="text-[var(--color-green-dark)]">{saldoResult.imported || 0}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--color-muted)]">Data Diperbarui:</span>
                    <strong className="text-[var(--color-blue-dark)]">{saldoResult.updated || 0}</strong>
                  </div>
                  <div className="flex justify-between border-t border-[var(--color-green)] border-opacity-20 pt-1 mt-1">
                    <span className="text-[var(--color-muted)]">Data Skipped:</span>
                    <strong className="text-[var(--color-navy)]">{saldoResult.skipped || 0}</strong>
                  </div>
                </div>
                {saldoResult.errors?.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-[var(--color-red)] border-opacity-20 text-[var(--color-red-dark)] text-xs bg-[var(--color-red-light)] p-2 rounded">
                    <div className="font-semibold mb-1">Peringatan / Error:</div>
                    <ul className="list-disc pl-4 space-y-1">
                      {saldoResult.errors.slice(0, 3).map((err, i) => (
                        <li key={i}>{err}</li>
                      ))}
                    </ul>
                    {saldoResult.errors.length > 3 && (
                      <div className="mt-1 text-[var(--color-red)] italic">…dan {saldoResult.errors.length - 3} peringatan lainnya</div>
                    )}
                  </div>
                )}
              </div>
            )}
          </SectionCard>
        </div>

        {/* ── KANAN: FORMAT & EXPORT ── */}
        <div className="space-y-6">
          <SectionCard
            title={<>⚙️ Format Kode COA</>}
            description={format.is_locked ? "Format telah terkunci dan tidak dapat diubah karena sudah ada data COA." : "Tentukan panjang digit untuk setiap bagian kode COA."}
          >
            {formatLoading ? (
              <div className="text-center p-4 text-xs text-[var(--color-muted)]">Memuat format...</div>
            ) : format.is_locked ? (
              <div className="flex items-center justify-between p-3 bg-[var(--color-bg)] rounded border border-[var(--color-border)]">
                <div className="flex items-center gap-3 font-mono-num font-bold text-[var(--color-navy)] text-lg tracking-widest">
                  <span>{'X'.repeat(format.category_length)}</span>
                  <span className="text-[var(--color-muted)]">-</span>
                  <span>{'X'.repeat(format.parent_length)}</span>
                  <span className="text-[var(--color-muted)]">-</span>
                  <span>{'X'.repeat(format.child_length)}</span>
                </div>
                <div className="text-lg" title="Terkunci">🔒</div>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-2">
                  <div>
                    <label className="text-xs font-semibold text-[var(--color-navy)] block mb-1">Kategori</label>
                    <CurrencyInput  min="1" max="5" value={catLen} onChange={(e)=>setCatLen(e.target.value)} className="w-full px-2 py-1.5 text-sm border border-[var(--color-border)] rounded focus:border-[var(--color-blue)] outline-none" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-[var(--color-navy)] block mb-1">Induk</label>
                    <CurrencyInput  min="1" max="5" value={parLen} onChange={(e)=>setParLen(e.target.value)} className="w-full px-2 py-1.5 text-sm border border-[var(--color-border)] rounded focus:border-[var(--color-blue)] outline-none" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-[var(--color-navy)] block mb-1">Sub/Child</label>
                    <CurrencyInput  min="1" max="5" value={chiLen} onChange={(e)=>setChiLen(e.target.value)} className="w-full px-2 py-1.5 text-sm border border-[var(--color-border)] rounded focus:border-[var(--color-blue)] outline-none" />
                  </div>
                </div>
                <Button variant="primary" onClick={handleLockFormat} loading={formatLoading} className="w-full">
                  💾 Simpan & Kunci Format
                </Button>
              </div>
            )}
          </SectionCard>

          <SectionCard
            title="📥 Unduh Data & Template"
            description="Unduh data COA aktif sebagai template/backup, atau unduh template Excel kosong (format terbaru) untuk menyiapkan proses import massal."
          >
            <div className="flex flex-col gap-2.5">
              <Button variant="secondary" onClick={handleExportCoa} loading={exportingCoa} className="justify-start w-full">
                <span className="w-6 text-center">📊</span> Export COA Siap Import (Excel)
              </Button>
              <Button variant="secondary" onClick={handleExportCoaBackup} loading={exportingCoaBackup} className="justify-start w-full">
                <span className="w-6 text-center">💾</span> Export Backup Lengkap COA (Audit & Saldo)
              </Button>
              <div className="h-px bg-[var(--color-border)] w-full my-1"></div>
              <Button variant="secondary" onClick={handleTemplateCoa} loading={exportingTemplate} className="justify-start w-full">
                <span className="w-6 text-center">📑</span> Template COA Kosong (v2)
              </Button>
              <Button variant="secondary" onClick={handleTemplateSaldo} loading={exportingSaldo} className="justify-start w-full">
                <span className="w-6 text-center">💰</span> Template Saldo Awal
              </Button>
            </div>
          </SectionCard>

          <Card padding="sm" className="bg-[var(--color-blue-light)] border border-[var(--color-blue)] border-opacity-20 shadow-none">
            <div className="flex gap-3">
              <div className="text-[var(--color-blue)] font-bold text-lg mt-0.5">ℹ️</div>
              <div className="text-xs text-[var(--color-navy-3)] space-y-2">
                <div className="font-semibold text-[var(--color-blue-dark)]">Petunjuk Sinkronisasi COA</div>
                <ul className="list-decimal pl-4 space-y-1">
                  <li>Unduh <strong>Template COA Kosong</strong> dan isi sheet wajib: KATEGORI & COA_MASTER.</li>
                  <li>Sertakan kolom <strong>anchor_1</strong> untuk peran struktural (ROLE_CASH_PHYSICAL, ROLE_BANK_ACCOUNT, ROLE_HEADER, dll).</li>
                  <li>Jika akun sudah terdaftar di database, kolom <strong>anchor_1</strong> pada akun tersebut akan diselaraskan otomatis.</li>
                  <li>Gunakan <strong>Export Backup Lengkap COA</strong> untuk audit keuangan 5-sheet: rincian saldo buku besar, audit taksonomi, serta cetak biru posisi akun aktif di menu Pengaturan & seluruh modul operasional.</li>
                </ul>
              </div>
            </div>
          </Card>
        </div>
      </div>

      <Modal
        isOpen={confirmModal.isOpen}
        onClose={closeConfirm}
        title={confirmModal.title}
        footer={
          <>
            <Button variant="secondary" onClick={closeConfirm}>Batal</Button>
            <Button variant="primary" onClick={confirmModal.onConfirm}>Ya, Lanjutkan</Button>
          </>
        }
      >
        <p className="text-sm text-[var(--color-navy)]">{confirmModal.message}</p>
      </Modal>
    </div>
  );
}
