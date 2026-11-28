// frontend-v2/src/pages/ArusKasPage.jsx
// Laporan Arus Kas — REP-04
// Metode Langsung (Direct Method) berbasis GL akun kas/bank

import { useState, useEffect, useCallback } from 'react';
import { Card, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getArusKas } from '../api/reports';
import { formatRupiah as fmt } from '../utils/format';

/* ==============================================================================
   [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS
   const fmt = (val) =>
     new Intl.NumberFormat('id-ID', {
       style: 'currency', currency: 'IDR',
       minimumFractionDigits: 0, maximumFractionDigits: 0,
     }).format(parseFloat(val ?? 0));
   ============================================================================== */

const signClass = (val) => {
  const n = parseFloat(val ?? 0);
  if (n > 0) return 'text-[var(--color-success)]';
  if (n < 0) return 'text-[var(--color-error)]';
  return '';
};

// ── Sub-komponen: satu seksi arus kas ───────────────────────────────────────
function CashFlowSection({ title, icon, data, colorClass }) {
  const total = parseFloat(data?.total ?? 0);
  return (
    <div className="mb-6">
      <div className={`flex items-center gap-2 font-bold text-base border-b-2 pb-1 mb-2 ${colorClass}`}>
        <span>{icon}</span>
        <span className="uppercase tracking-wide">{title}</span>
      </div>

      {(!data?.lines || data.lines.length === 0) ? (
        <p className="text-sm text-[var(--color-muted)] italic pl-2">Tidak ada transaksi pada periode ini.</p>
      ) : (
        <table className="w-full text-sm mb-1">
          <tbody>
            {data.lines.map((line, i) => (
              <tr key={i} className="border-b border-[var(--color-border)] last:border-0 hover:bg-[var(--color-hover)]">
                <td className="py-1.5 pl-3 text-[var(--color-text)]">{line.label}</td>
                <td className={`py-1.5 pr-2 text-right font-mono-num font-medium ${signClass(line.jumlah)}`}>
                  {fmt(line.jumlah)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <div className={`flex justify-between font-semibold text-sm mt-1 pt-1 border-t border-[var(--color-border)] px-1 ${colorClass}`}>
        <span>Total {title}</span>
        <span className={`font-mono-num ${signClass(total)}`}>{fmt(total)}</span>
      </div>
    </div>
  );
}

// ── Komponen utama ───────────────────────────────────────────────────────────
export default function ArusKasPage() {
  const { toast } = useToast();
  const now = new Date();
  const [filter, setFilter] = useState({
    tahun: now.getFullYear().toString(),
    bulan: (now.getMonth() + 1).toString().padStart(2, '0'),
  });
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [showAkun, setShowAkun] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    setData(null);
    getArusKas(filter)
      .then(setData)
      .catch((e) => toast(e?.message || 'Gagal memuat laporan arus kas', 'error'))
      .finally(() => setLoading(false));
  }, [filter, toast]);

  useEffect(() => {
    const t = setTimeout(load, 0);
    return () => clearTimeout(t);
  }, [load]);

  const kenaikan = parseFloat(data?.kenaikan_kas_bersih ?? 0);
  const awal     = parseFloat(data?.saldo_kas_awal ?? 0);
  const akhir    = parseFloat(data?.saldo_kas_akhir ?? 0);

  return (
    <div className="space-y-4">

      {/* ── Header ── */}
      <div className="flex items-center justify-between print:hidden">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Laporan Arus Kas</h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">
            Cash Flow Statement (Metode Langsung) — REP-04
          </p>
        </div>
        <Button variant="secondary" onClick={() => window.print()}>🖨️ Cetak</Button>
      </div>

      {/* ── Filter ── */}
      <Card padding="sm" className="print:hidden">
        <div className="flex flex-wrap gap-3 items-center">
          <div className="flex items-center gap-2">
            <label className="text-sm text-[var(--color-muted)] whitespace-nowrap">Bulan</label>
            <select
              className="px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm"
              value={filter.bulan}
              onChange={(e) => setFilter(p => ({ ...p, bulan: e.target.value }))}
            >
              <option value="">Setahun Penuh (Tahunan)</option>
              {Array.from({ length: 12 }, (_, i) => i + 1).map(m => (
                <option key={m} value={m.toString().padStart(2, '0')}>
                  {new Date(2000, m - 1).toLocaleString('id-ID', { month: 'long' })}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-sm text-[var(--color-muted)]">Tahun</label>
            <input
              type="number" min="2020" max="2040"
              className="w-24 px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm"
              value={filter.tahun}
              onChange={(e) => setFilter(p => ({ ...p, tahun: e.target.value }))}
            />
          </div>
          <Button variant="secondary" size="sm" onClick={load}>Tampilkan</Button>
        </div>
      </Card>

      {loading ? (
        <Card padding="lg" className="text-center text-[var(--color-muted)]">Memuat laporan...</Card>
      ) : data ? (
        <div className="bg-[var(--color-card)] text-[var(--color-text)] p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none">

          {/* ── Judul Laporan ── */}
          <div className="text-center mb-8 border-b border-[var(--color-border)] pb-4">
            <h1 className="text-xl font-bold uppercase tracking-wide">Laporan Arus Kas</h1>
            <p className="text-sm text-[var(--color-muted)] mt-1">
              Periode: {data.periode_label} &nbsp;·&nbsp; {data.start_date} s/d {data.end_date}
            </p>
          </div>

          {/* ── Konten dua kolom ── */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">

            {/* Kolom kiri: tiga seksi */}
            <div className="lg:col-span-2 space-y-2">

              <CashFlowSection
                title="Arus Kas dari Aktivitas Operasional"
                icon="🔄"
                data={data.operasional}
                colorClass="border-[var(--color-blue-light)] text-[var(--color-info)]"
              />

              <CashFlowSection
                title="Arus Kas dari Aktivitas Investasi"
                icon="🏗️"
                data={data.investasi}
                colorClass="border-[var(--color-border)] text-[var(--color-text)]"
              />

              <CashFlowSection
                title="Arus Kas dari Aktivitas Pendanaan"
                icon="💰"
                data={data.pendanaan}
                colorClass="border-[var(--color-border)] text-[var(--color-text)]"
              />

            </div>

            {/* Kolom kanan: ringkasan & verifikasi */}
            <div className="space-y-4">

              {/* Ringkasan Saldo Kas */}
              <div className="rounded-lg border border-[var(--color-border)] overflow-hidden">
                <div className="bg-[var(--color-blue-light)] px-4 py-2 font-semibold text-sm text-[var(--color-info)]">
                  Ringkasan Posisi Kas
                </div>
                <table className="w-full text-sm">
                  <tbody>
                    <tr className="border-b border-[var(--color-border)]">
                      <td className="px-4 py-2 text-[var(--color-muted)]">Saldo Kas Awal</td>
                      <td className="px-4 py-2 text-right font-mono-num font-medium">{fmt(awal)}</td>
                    </tr>
                    <tr className="border-b border-[var(--color-border)]">
                      <td className="px-4 py-2 text-[var(--color-muted)]">
                        {kenaikan >= 0 ? '+ Kenaikan Kas Bersih' : '− Penurunan Kas Bersih'}
                      </td>
                      <td className={`px-4 py-2 text-right font-mono-num font-medium ${signClass(kenaikan)}`}>
                        {fmt(kenaikan)}
                      </td>
                    </tr>
                    <tr className="bg-[var(--color-hover)]">
                      <td className="px-4 py-3 font-bold">Saldo Kas Akhir</td>
                      <td className="px-4 py-3 text-right font-mono-num font-bold text-base">{fmt(akhir)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              {/* Verifikasi dengan Neraca */}
              <div className={`rounded-lg border p-4 text-sm ${
                data.is_verified
                  ? 'border-[var(--color-success)] bg-[var(--color-success-light,#f0fdf4)]'
                  : 'border-[var(--color-error)] bg-[var(--color-red-light)]'
              }`}>
                <div className={`font-semibold mb-2 ${data.is_verified ? 'text-[var(--color-success)]' : 'text-[var(--color-error)]'}`}>
                  {data.is_verified ? '✅ Terverifikasi' : '⚠️ Perlu Dicek'}
                </div>
                <div className="space-y-1 text-[var(--color-text)]">
                  <div className="flex justify-between">
                    <span className="text-[var(--color-muted)]">Arus Kas (hitung)</span>
                    <span className="font-mono-num">{fmt(akhir)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--color-muted)]">Saldo Neraca</span>
                    <span className="font-mono-num">{fmt(data.neraca_kas_akhir)}</span>
                  </div>
                  {!data.is_verified && (
                    <div className="flex justify-between font-semibold text-[var(--color-error)] pt-1 border-t border-[var(--color-error)]">
                      <span>Selisih</span>
                      <span className="font-mono-num">{fmt(data.selisih_verifikasi)}</span>
                    </div>
                  )}
                </div>
                {data.is_verified && (
                  <p className="text-xs text-[var(--color-muted)] mt-2">
                    Saldo akhir arus kas cocok dengan saldo kas/bank di Neraca.
                  </p>
                )}
                {!data.is_verified && (
                  <p className="text-xs text-[var(--color-error)] mt-2">
                    Ada selisih antara arus kas dan Neraca. Kemungkinan ada jurnal manual yang 
                    menyentuh akun kas tanpa source_type standar.
                  </p>
                )}
              </div>

              {/* Daftar Akun Kas */}
              <div className="rounded-lg border border-[var(--color-border)] overflow-hidden print:hidden">
                <button
                  className="w-full flex items-center justify-between px-4 py-2 bg-[var(--color-hover)] text-sm font-medium hover:bg-[var(--color-border)] transition-colors"
                  onClick={() => setShowAkun(v => !v)}
                >
                  <span>🏦 Akun Kas/Bank yang Dipantau ({data.akun_kas?.length || 0})</span>
                  <span>{showAkun ? '▲' : '▼'}</span>
                </button>
                {showAkun && (
                  <div className="divide-y divide-[var(--color-border)]">
                    {(data.akun_kas || []).map((ak, i) => (
                      <div key={i} className="px-4 py-2 text-xs">
                        <span className="font-mono text-[var(--color-muted)]">{ak.coa_kode}</span>
                        {' · '}
                        <span>{ak.coa_nama}</span>
                        {ak.keterangan && (
                          <span className="text-[var(--color-muted)]"> — {ak.keterangan}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

            </div>
          </div>

        </div>
      ) : (
        <Card padding="lg" className="text-center text-[var(--color-muted)]">
          Pilih periode lalu klik Tampilkan.
        </Card>
      )}
    </div>
  );
}
