import { useState, useRef } from 'react';
import { Card, Button } from '../components/ui';
import { downloadFile } from '../api/client';

export default function ImportExportPage() {
  const [loading, setLoading] = useState({ karyawan: false, tukang: false, ter: false });
  const [message, setMessage] = useState({ type: '', text: '' });
  
  const fileInputKaryawan = useRef(null);
  const fileInputTukang = useRef(null);
  const fileInputTer = useRef(null);

  const showMessage = (type, text) => {
    setMessage({ type, text });
    setTimeout(() => setMessage({ type: '', text: '' }), 5000);
  };

  const handleImport = async (type, inputRef) => {
    const file = inputRef.current?.files[0];
    if (!file) {
      showMessage('error', `Silakan pilih file Excel untuk ${type} terlebih dahulu.`);
      return;
    }

    setLoading(prev => ({ ...prev, [type]: true }));
    const formData = new FormData();
    formData.append('file', file);

    try {
      // NOTE: We don't set Content-Type header manually, fetch does it automatically with boundary for FormData
      const res = await fetch(`/api/import/${type}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('gl_token')}`
        },
        body: formData
      });
      
      const data = await res.json();
      
      if (!res.ok) {
        throw new Error(data.detail || data.message || 'Gagal melakukan import');
      }

      showMessage('success', `Import berhasil! ${data.imported || 0} baris diimport, ${data.skipped || 0} dilewati.`);
      // Reset input
      inputRef.current.value = '';
    } catch (err) {
      showMessage('error', err.message);
    } finally {
      setLoading(prev => ({ ...prev, [type]: false }));
    }
  };

  return (
    <div className="space-y-6 p-4 max-w-5xl mx-auto">
      <div className="flex justify-between items-end border-b border-[var(--color-border)] pb-4">
        <div>
          <h2 className="text-2xl font-bold text-[var(--color-text)]">Import / Export Alat Data</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1">Sinkronisasi data master via format Excel (.xlsx)</p>
        </div>
      </div>

      {message.text && (
        <div className={`p-4 rounded-md text-sm font-semibold border ${message.type === 'error' ? 'bg-[var(--color-red-light)] text-[var(--color-red)] border-[var(--color-red)]/30' : 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30'}`}>
          {message.type === 'error' ? '❌ ' : '✅ '} {message.text}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        
        {/* Karyawan Kantor */}
        <Card className="flex flex-col h-full">
          <div className="p-4 border-b border-[var(--color-border)]">
            <h3 className="text-lg font-semibold text-[var(--color-blue)]">🏢 Karyawan Kantor</h3>
            <p className="text-xs text-[var(--color-muted)] mt-1">Master data SDM tetap</p>
          </div>
          <div className="p-4 space-y-4 flex-1">
            <div className="bg-[var(--color-bg)] p-3 rounded border border-[var(--color-border)]">
              <h4 className="text-xs font-semibold mb-2 uppercase tracking-wider text-[var(--color-muted)]">1. Unduh Format</h4>
              <div className="flex gap-2">
                <a href="/api/import/template-karyawan" className="text-sm px-3 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded hover:bg-[var(--color-bg)] transition-colors inline-block">📄 Template Kosong</a>
                <button type="button" onClick={() => downloadFile('/import/export-karyawan', 'data_karyawan.xlsx')} className="text-sm px-3 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded hover:bg-[var(--color-bg)] transition-colors inline-block cursor-pointer">📥 Export Data Saat Ini</button>
              </div>
            </div>
            
            <div className="bg-[var(--color-bg)] p-3 rounded border border-[var(--color-border)]">
              <h4 className="text-xs font-semibold mb-2 uppercase tracking-wider text-[var(--color-muted)]">2. Upload & Import</h4>
              <p className="text-[11px] text-[var(--color-muted)] mb-2">Pastikan file berformat .xlsx dan mengikuti struktur template.</p>
              <input type="file" accept=".xlsx" ref={fileInputKaryawan} className="block w-full text-sm text-[var(--color-text)] file:mr-4 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-[var(--color-blue)] file:text-white hover:file:bg-[var(--color-blue-dark)] mb-3" />
              <Button onClick={() => handleImport('karyawan', fileInputKaryawan)} loading={loading.karyawan} className="w-full">⬆️ Import Sekarang</Button>
            </div>
          </div>
        </Card>

        {/* Tukang & Mandor */}
        <Card className="flex flex-col h-full">
          <div className="p-4 border-b border-[var(--color-border)]">
            <h3 className="text-lg font-semibold text-[var(--color-amber)]">👷 Tukang & Mandor</h3>
            <p className="text-xs text-[var(--color-muted)] mt-1">Tenaga kerja lapangan harian/borongan</p>
          </div>
          <div className="p-4 space-y-4 flex-1">
            <div className="bg-[var(--color-bg)] p-3 rounded border border-[var(--color-border)]">
              <h4 className="text-xs font-semibold mb-2 uppercase tracking-wider text-[var(--color-muted)]">1. Unduh Format</h4>
              <div className="flex gap-2">
                <a href="/api/import/template-tukang" className="text-sm px-3 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded hover:bg-[var(--color-bg)] transition-colors inline-block">📄 Template Kosong</a>
                <button type="button" onClick={() => downloadFile('/import/export-tukang', 'data_tukang.xlsx')} className="text-sm px-3 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded hover:bg-[var(--color-bg)] transition-colors inline-block cursor-pointer">📥 Export Data Saat Ini</button>
              </div>
            </div>
            
            <div className="bg-[var(--color-bg)] p-3 rounded border border-[var(--color-border)]">
              <h4 className="text-xs font-semibold mb-2 uppercase tracking-wider text-[var(--color-muted)]">2. Upload & Import</h4>
              <p className="text-[11px] text-[var(--color-muted)] mb-2">Pastikan kode grup di kolom pertama valid dan sama persis dengan sistem.</p>
              <input type="file" accept=".xlsx" ref={fileInputTukang} className="block w-full text-sm text-[var(--color-text)] file:mr-4 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-[var(--color-blue)] file:text-white hover:file:bg-[var(--color-blue-dark)] mb-3" />
              <Button onClick={() => handleImport('tukang', fileInputTukang)} loading={loading.tukang} className="w-full">⬆️ Import Sekarang</Button>
            </div>
          </div>
        </Card>

        {/* Tarif TER Pajak */}
        <Card className="flex flex-col h-full">
          <div className="p-4 border-b border-[var(--color-border)]">
            <h3 className="text-lg font-semibold text-[var(--color-green)]">📋 Tarif TER Pajak</h3>
            <p className="text-xs text-[var(--color-muted)] mt-1">Tarif Efektif Rata-rata (PMK 168/2023)</p>
          </div>
          <div className="p-4 space-y-4 flex-1">
            <div className="bg-[var(--color-bg)] p-3 rounded border border-[var(--color-border)]">
              <h4 className="text-xs font-semibold mb-2 uppercase tracking-wider text-[var(--color-muted)]">1. Unduh Format</h4>
              <div className="flex gap-2">
                <a href="/api/import/template-ter" className="text-sm px-3 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded hover:bg-[var(--color-bg)] transition-colors inline-block">📄 Template Kosong</a>
                <button type="button" onClick={() => downloadFile('/import/export-ter', 'export_tarif_ter.xlsx')} className="text-sm px-3 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded hover:bg-[var(--color-bg)] transition-colors inline-block cursor-pointer">📥 Export Data Saat Ini</button>
              </div>
            </div>
            
            <div className="bg-[var(--color-bg)] p-3 rounded border border-[var(--color-border)]">
              <h4 className="text-xs font-semibold mb-2 uppercase tracking-wider text-[var(--color-muted)]">2. Upload & Import</h4>
              <p className="text-[11px] text-[var(--color-muted)] mb-2">Pastikan format kolom batas dan tarif sesuai dengan petunjuk di Excel.</p>
              <input type="file" accept=".xlsx" ref={fileInputTer} className="block w-full text-sm text-[var(--color-text)] file:mr-4 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-[var(--color-blue)] file:text-white hover:file:bg-[var(--color-blue-dark)] mb-3" />
              <Button onClick={() => handleImport('ter', fileInputTer)} loading={loading.ter} className="w-full">⬆️ Import Sekarang</Button>
            </div>
          </div>
        </Card>

      </div>
      
      <div className="mt-8 text-xs text-[var(--color-muted)] bg-[var(--color-bg)] p-4 rounded-xl border border-[var(--color-border)]">
        <strong className="block mb-2 text-[var(--color-text)]">💡 Petunjuk Keselamatan Import:</strong>
        <ul className="list-disc pl-5 space-y-1">
          <li>Untuk master anggota regu kerja, data yang sudah terdaftar akan otomatis <strong>dilewati (skipped)</strong>. Untuk master karyawan, profil yang kodenya sudah ada akan <strong>diperbarui (updated)</strong> sesuai data file impor.</li>
          <li>Pastikan ekstensi file adalah <code className="bg-[var(--color-card)] px-1 py-0.5 rounded">.xlsx</code> (bukan .xls atau .csv).</li>
          <li>Kolom dengan penanda bintang (*) pada template wajib diisi.</li>
        </ul>
      </div>
    </div>
  );
}
