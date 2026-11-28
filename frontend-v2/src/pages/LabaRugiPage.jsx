import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, Button, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getLabaRugi, fetchLabaRugiPdfBlob, getProjectProfitability, fetchProjectProfitabilityPdfBlob } from '../api/reports';
import { getProjects } from '../api/project';
import PdfPreviewModal from '../components/PdfPreviewModal';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function LabaRugiPage() {
  const { toast } = useToast();
  
  // ── Tab State: 'entity' | 'project' ──────────────────────────────────────
  const [activeTab, setActiveTab] = useState('entity');

  // ── Entity Laba Rugi State ────────────────────────────────────────────────
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [pdfPreviewMode, setPdfPreviewMode] = useState(null); // null | 'entity' | 'project'
  
  const curDate = new Date();
  const [filter, setFilter] = useState({
    tahun: curDate.getFullYear().toString(),
    bulan: (curDate.getMonth() + 1).toString().padStart(2, '0'),
  });

  const loadEntity = useCallback(() => {
    setLoading(true);
    getLabaRugi(filter)
      .then(setData)
      .catch((e) => toast(e?.message || 'Gagal memuat laporan', 'error'))
      .finally(() => setLoading(false));
  }, [filter, toast]);

  useEffect(() => {
    if (activeTab === 'entity') {
      const timer = window.setTimeout(loadEntity, 0);
      return () => window.clearTimeout(timer);
    }
  }, [activeTab, loadEntity]);

  // ── Project Profitability State ───────────────────────────────────────────
  const [projects, setProjects]                 = useState([]);
  const [selectedProject, setSelectedProject]   = useState('');
  const [projectData, setProjectData]           = useState(null);
  const [loadingProject, setLoadingProject]     = useState(false);
  const [activeSubTab, setActiveSubTab]         = useState('breakdown'); // 'breakdown' | 'transactions'

  // Load project list once
  useEffect(() => {
    getProjects()
      .then((res) => {
        const list = Array.isArray(res) ? res : (res?.data || []);
        setProjects(list);
        if (list.length > 0) {
          // ARCHIVED: if (list.length > 0 && !selectedProject) { setSelectedProject(list[0].kode); }
          setSelectedProject(curr => curr || list[0].kode);
        }
      })
      .catch((err) => {
        console.error('Gagal mengambil daftar proyek:', err);
      });
  }, []);

  const loadProjectData = useCallback((prjKode) => {
    if (!prjKode) return;
    setLoadingProject(true);
    getProjectProfitability(prjKode)
      .then((res) => {
        setProjectData(res);
      })
      .catch((err) => {
        toast(err?.message || 'Gagal memuat laba rugi proyek', 'error');
        setProjectData(null);
      })
      .finally(() => {
        setLoadingProject(false);
      });
  }, [toast]);

  useEffect(() => {
    if (activeTab === 'project' && selectedProject) {
      // ARCHIVED: loadProjectData(selectedProject);
      const timer = window.setTimeout(() => {
        loadProjectData(selectedProject);
      }, 0);
      return () => window.clearTimeout(timer);
    }
  }, [activeTab, selectedProject, loadProjectData]);

  const projectOptions = useMemo(() => {
    return projects.map((p) => ({
      value: p.kode,
      label: `[${p.kode}] ${p.nama}${p.status ? ` • ${p.status}` : ''}${p.customer_nama ? ` (${p.customer_nama})` : ''}`,
    }));
  }, [projects]);

  const printReport = () => {
    window.print();
  };

  return (
    <div className="space-y-4">
      {/* Top Header */}
      <div className="flex items-center justify-between print:hidden">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Laba Rugi</h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">
            Laporan Kinerja Keuangan & Profitabilitas — REP-02
          </p>
        </div>
        <div className="flex gap-2">
          {activeTab === 'entity' && (
            <>
              <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
              <Button variant="primary" onClick={() => setPdfPreviewMode('entity')}>
                📄 Pratinjau PDF
              </Button>
            </>
          )}
          {activeTab === 'project' && selectedProject && (
            <Button variant="primary" onClick={() => setPdfPreviewMode('project')}>
              📄 Pratinjau PDF
            </Button>
          )}
        </div>
      </div>

      {/* Main Mode Tabs */}
      <div className="flex border-b border-[var(--color-border)] print:hidden gap-2">
        <button
          type="button"
          onClick={() => setActiveTab('entity')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition-colors ${
            activeTab === 'entity'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)] font-bold'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          🏢 Laba Rugi Perusahaan (Entitas)
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('project')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition-colors ${
            activeTab === 'project'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)] font-bold'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          🏗️ Laba Rugi Proyek (Cost Center Profitability)
        </button>
      </div>

      {/* ══════════════════════════════════════════════════════════════════════ */}
      {/* TAB 1: ENTITY LABA RUGI                                                */}
      {/* ══════════════════════════════════════════════════════════════════════ */}
      {activeTab === 'entity' && (
        <>
          <Card padding="sm" className="print:hidden">
            <div className="flex gap-3 items-center">
              <select
                className={`${inputClass} max-w-[200px]`}
                value={filter.bulan}
                onChange={(e) => setFilter(p => ({ ...p, bulan: e.target.value }))}
              >
                <option value="">Semua Bulan (Tahunan)</option>
                {Array.from({ length: 12 }, (_, i) => i + 1).map(m => (
                  <option key={m} value={m.toString().padStart(2, '0')}>Bulan {m}</option>
                ))}
              </select>
              <input
                type="number"
                min="2000"
                max="2099"
                className={`${inputClass} max-w-[100px]`}
                value={filter.tahun}
                onChange={(e) => setFilter(p => ({ ...p, tahun: e.target.value }))}
                placeholder="Tahun"
              />
              <Button variant="secondary" size="sm" onClick={loadEntity}>Tampilkan</Button>
            </div>
          </Card>

          {loading ? (
            <Card padding="lg" className="text-center text-[var(--color-muted)]">Memuat laporan...</Card>
          ) : data ? (
            <div className="bg-white text-black p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-transparent">
              <div className="text-center mb-6 border-b border-gray-300 pb-4">
                <h1 className="text-xl font-bold uppercase tracking-wide">Laporan Laba Rugi</h1>
                <p className="text-sm mt-1">
                  Periode {filter.bulan ? `Bulan ${filter.bulan} / ${filter.tahun}` : `Tahun ${filter.tahun} (Tahunan)`}
                </p>
              </div>

              <div className="space-y-6 text-sm">
                {/* Pendapatan */}
                <div>
                  <h3 className="font-bold border-b border-gray-200 pb-1 mb-2">PENDAPATAN</h3>
                  <table className="w-full">
                    <tbody>
                      {(data.pendapatan?.lines || []).map(l => (
                        <tr key={l.coa_kode}>
                          <td className="py-1 pl-4 w-24 text-gray-500 font-mono-num">{l.coa_kode}</td>
                          <td className="py-1">{l.coa_nama}</td>
                          <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200">
                    <span>Total Pendapatan</span>
                    <span className="font-mono-num">{formatRp(data.pendapatan?.total || 0)}</span>
                  </div>
                </div>

                {/* HPP */}
                <div>
                  <h3 className="font-bold border-b border-gray-200 pb-1 mb-2">HARGA POKOK PENJUALAN (HPP)</h3>
                  <table className="w-full">
                    <tbody>
                      {(data.hpp?.lines || []).map(l => (
                        <tr key={l.coa_kode}>
                          <td className="py-1 pl-4 w-24 text-gray-500 font-mono-num">{l.coa_kode}</td>
                          <td className="py-1">{l.coa_nama}</td>
                          <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200">
                    <span>Total HPP</span>
                    <span className="font-mono-num">{formatRp(data.hpp?.total || 0)}</span>
                  </div>
                </div>

                {/* Laba Kotor */}
                <div className="flex justify-between font-bold text-lg border-y-2 border-black py-2 bg-gray-50 px-2 rounded">
                  <span>LABA KOTOR</span>
                  <span className="font-mono-num">{formatRp(data.laba_kotor)}</span>
                </div>

                {/* Beban Operasional */}
                <div>
                  <h3 className="font-bold border-b border-gray-200 pb-1 mb-2">BEBAN OPERASIONAL</h3>
                  <table className="w-full">
                    <tbody>
                      {(data.beban_operasional?.lines || []).map(l => (
                        <tr key={l.coa_kode}>
                          <td className="py-1 pl-4 w-24 text-gray-500 font-mono-num">{l.coa_kode}</td>
                          <td className="py-1">{l.coa_nama}</td>
                          <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200">
                    <span>Total Beban Operasional</span>
                    <span className="font-mono-num">{formatRp(data.beban_operasional?.total || 0)}</span>
                  </div>
                </div>

                {/* Laba Bersih Operasional */}
                <div className="flex justify-between font-bold text-md border-y border-gray-400 py-2">
                  <span>LABA BERSIH OPERASIONAL</span>
                  <span className="font-mono-num">{formatRp(data.laba_bersih_operasional)}</span>
                </div>

                {/* Pendapatan Lain */}
                <div>
                  <h3 className="font-bold border-b border-gray-200 pb-1 mb-2">PENDAPATAN LAINNYA</h3>
                  <table className="w-full">
                    <tbody>
                      {(data.pendapatan_lain?.lines || []).map(l => (
                        <tr key={l.coa_kode}>
                          <td className="py-1 pl-4 w-24 text-gray-500 font-mono-num">{l.coa_kode}</td>
                          <td className="py-1">{l.coa_nama}</td>
                          <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200">
                    <span>Total Pendapatan Lainnya</span>
                    <span className="font-mono-num">{formatRp(data.pendapatan_lain?.total || 0)}</span>
                  </div>
                </div>

                {/* Beban Lain */}
                <div>
                  <h3 className="font-bold border-b border-gray-200 pb-1 mb-2">BEBAN LAINNYA</h3>
                  <table className="w-full">
                    <tbody>
                      {(data.beban_lain?.lines || []).map(l => (
                        <tr key={l.coa_kode}>
                          <td className="py-1 pl-4 w-24 text-gray-500 font-mono-num">{l.coa_kode}</td>
                          <td className="py-1">{l.coa_nama}</td>
                          <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200">
                    <span>Total Beban Lainnya</span>
                    <span className="font-mono-num">{formatRp(data.beban_lain?.total || 0)}</span>
                  </div>
                </div>

                {/* Laba Bersih */}
                <div className="flex justify-between font-bold text-xl border-y-4 border-double border-black py-3 bg-green-50 px-2 rounded">
                  <span>LABA BERSIH SEBELUM PAJAK</span>
                  <span className={`font-mono-num ${data.laba_bersih < 0 ? 'text-red-600' : 'text-green-700'}`}>
                    {formatRp(data.laba_bersih)}
                  </span>
                </div>
              </div>
            </div>
          ) : null}
        </>
      )}

      {/* ══════════════════════════════════════════════════════════════════════ */}
      {/* TAB 2: PROJECT PROFITABILITY                                           */}
      {/* ══════════════════════════════════════════════════════════════════════ */}
      {activeTab === 'project' && (
        <div className="space-y-4">
          {/* Project Selector Bar */}
          <Card padding="md" className="print:hidden">
            <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
              <div className="w-full md:w-1/2">
                <label className="block text-xs font-semibold text-[var(--color-muted)] uppercase mb-1">
                  Pilih Proyek / Cost Center
                </label>
                <SearchableSelect
                  options={projectOptions}
                  value={selectedProject}
                  onChange={(val) => setSelectedProject(val)}
                  placeholder="-- Pilih Proyek untuk Melihat Laba Rugi --"
                />
              </div>

              {projectData?.project && (
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <span className="text-xs text-[var(--color-muted)] block">Status Proyek</span>
                    <span className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-bold ${
                      projectData.project.status === 'Aktif'
                        ? 'bg-emerald-100 text-emerald-800'
                        : 'bg-gray-100 text-gray-800'
                    }`}>
                      {projectData.project.status || 'Aktif'}
                    </span>
                  </div>
                  <Button
                    variant="primary"
                    onClick={() => setPdfPreviewMode('project')}
                  >
                    📄 Pratinjau Laporan PDF
                  </Button>
                </div>
              )}
            </div>
          </Card>

          {loadingProject ? (
            <Card padding="lg" className="text-center text-[var(--color-muted)]">
              Memuat data laba rugi proyek...
            </Card>
          ) : projectData ? (
            <>
              {/* Project KPI Summary Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 print:hidden">
                <Card padding="md" className="border-l-4 border-l-blue-500">
                  <div className="text-xs text-[var(--color-muted)] font-medium">Nilai Kontrak</div>
                  <div className="text-xl font-bold font-mono-num text-[var(--color-text)] mt-1">
                    {formatRp(projectData.summary.nilai_kontrak)}
                  </div>
                  <div className="text-xs text-[var(--color-muted)] mt-1 truncate">
                    Pelanggan: {projectData.project.customer_nama}
                  </div>
                </Card>

                <Card padding="md" className="border-l-4 border-l-emerald-500">
                  <div className="text-xs text-[var(--color-muted)] font-medium">Pendapatan Diakui</div>
                  <div className="text-xl font-bold font-mono-num text-emerald-600 mt-1">
                    {formatRp(projectData.summary.total_pendapatan)}
                  </div>
                  <div className="text-xs text-[var(--color-muted)] mt-1">
                    Realisasi: <span className="font-bold text-[var(--color-text)]">{projectData.summary.realisasi_kontrak_pct}%</span> dari kontrak
                  </div>
                </Card>

                <Card padding="md" className="border-l-4 border-l-amber-500">
                  <div className="text-xs text-[var(--color-muted)] font-medium">Total Beban & Biaya</div>
                  <div className="text-xl font-bold font-mono-num text-amber-600 mt-1">
                    {formatRp(projectData.summary.total_biaya)}
                  </div>
                  <div className="text-xs text-[var(--color-muted)] mt-1">
                    HPP + Upah + Operasional
                  </div>
                </Card>

                <Card padding="md" className={`border-l-4 ${
                  projectData.summary.laba_bersih >= 0 ? 'border-l-emerald-600 bg-emerald-50/20' : 'border-l-red-600 bg-red-50/20'
                }`}>
                  <div className="text-xs text-[var(--color-muted)] font-medium">Laba Bersih Proyek</div>
                  <div className={`text-xl font-bold font-mono-num mt-1 ${
                    projectData.summary.laba_bersih >= 0 ? 'text-emerald-700' : 'text-red-600'
                  }`}>
                    {formatRp(projectData.summary.laba_bersih)}
                  </div>
                  <div className="text-xs text-[var(--color-muted)] mt-1">
                    Margin: <span className="font-bold">{projectData.summary.margin_bersih_pct}%</span>
                  </div>
                </Card>
              </div>

              {/* Sub-Tabs: Breakdown GL vs Transaksi Pendukung */}
              <div className="flex gap-2 border-b border-[var(--color-border)] print:hidden">
                <button
                  type="button"
                  onClick={() => setActiveSubTab('breakdown')}
                  className={`px-3 py-1.5 text-xs font-semibold rounded-t ${
                    activeSubTab === 'breakdown'
                      ? 'bg-[var(--color-surface)] border border-b-0 border-[var(--color-border)] text-[var(--color-primary)]'
                      : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  📊 Ringkasan Akun GL (Buku Besar)
                </button>
                <button
                  type="button"
                  onClick={() => setActiveSubTab('transactions')}
                  className={`px-3 py-1.5 text-xs font-semibold rounded-t ${
                    activeSubTab === 'transactions'
                      ? 'bg-[var(--color-surface)] border border-b-0 border-[var(--color-border)] text-[var(--color-primary)]'
                      : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  📑 Rincian Dokumen Transaksi Terkait
                </button>
              </div>

              {/* Sub-Tab 1: Breakdown Akun GL */}
              {activeSubTab === 'breakdown' && (
                <div className="bg-white text-black p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-transparent">
                  {/* Report Header */}
                  <div className="text-center mb-6 border-b border-gray-300 pb-4">
                    <h1 className="text-xl font-bold uppercase tracking-wide">
                      LAPORAN LABA RUGI KINERJA PROYEK
                    </h1>
                    <h2 className="text-md font-semibold text-gray-800 mt-1">
                      {projectData.project.nama} ({projectData.project.kode})
                    </h2>
                    <p className="text-xs text-gray-500 mt-1">
                      Pelanggan: {projectData.project.customer_nama} • Periode Proyek: {projectData.project.tgl_mulai} s/d {projectData.project.tgl_selesai} • Status: {projectData.project.status}
                    </p>
                  </div>

                  <div className="space-y-6 text-sm">
                    {/* 1. Pendapatan */}
                    <div>
                      <h3 className="font-bold border-b border-gray-200 pb-1 mb-2 text-emerald-800">
                        1. PENDAPATAN PROYEK
                      </h3>
                      <table className="w-full">
                        <tbody>
                          {(projectData.sections.pendapatan?.lines || []).length === 0 ? (
                            <tr><td colSpan={3} className="py-2 text-center text-gray-400 italic">Belum ada jurnal pendapatan tercatat untuk proyek ini</td></tr>
                          ) : (
                            projectData.sections.pendapatan.lines.map((l) => (
                              <tr key={l.coa_kode} className="border-b border-gray-50 hover:bg-gray-50">
                                <td className="py-1 pl-4 w-28 text-gray-500 font-mono-num">{l.coa_kode}</td>
                                <td className="py-1">{l.coa_nama}</td>
                                <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200 bg-emerald-50/50 px-2 py-1 rounded">
                        <span>Total Pendapatan Diakui</span>
                        <span className="font-mono-num text-emerald-700">{formatRp(projectData.sections.pendapatan?.total || 0)}</span>
                      </div>
                    </div>

                    {/* 2. HPP Material & Subkon */}
                    <div>
                      <h3 className="font-bold border-b border-gray-200 pb-1 mb-2 text-amber-800">
                        2. HARGA POKOK PENJUALAN (HPP MATERIAL & SUBKONTRAKTOR)
                      </h3>
                      <table className="w-full">
                        <tbody>
                          {(projectData.sections.hpp?.lines || []).length === 0 ? (
                            <tr><td colSpan={3} className="py-2 text-center text-gray-400 italic">Belum ada jurnal HPP tercatat untuk proyek ini</td></tr>
                          ) : (
                            projectData.sections.hpp.lines.map((l) => (
                              <tr key={l.coa_kode} className="border-b border-gray-50 hover:bg-gray-50">
                                <td className="py-1 pl-4 w-28 text-gray-500 font-mono-num">{l.coa_kode}</td>
                                <td className="py-1">{l.coa_nama}</td>
                                <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200 bg-amber-50/50 px-2 py-1 rounded">
                        <span>Total HPP Material & Subkon</span>
                        <span className="font-mono-num text-amber-700">{formatRp(projectData.sections.hpp?.total || 0)}</span>
                      </div>
                    </div>

                    {/* 3. Upah Lapangan */}
                    <div>
                      <h3 className="font-bold border-b border-gray-200 pb-1 mb-2 text-amber-800">
                        3. UPAH LANGSUNG LAPANGAN (TUKANG & PEKERJA)
                      </h3>
                      <table className="w-full">
                        <tbody>
                          {(projectData.sections.upah?.lines || []).length === 0 ? (
                            <tr><td colSpan={3} className="py-2 text-center text-gray-400 italic">Belum ada jurnal upah tercatat untuk proyek ini</td></tr>
                          ) : (
                            projectData.sections.upah.lines.map((l) => (
                              <tr key={l.coa_kode} className="border-b border-gray-50 hover:bg-gray-50">
                                <td className="py-1 pl-4 w-28 text-gray-500 font-mono-num">{l.coa_kode}</td>
                                <td className="py-1">{l.coa_nama}</td>
                                <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200 bg-amber-50/50 px-2 py-1 rounded">
                        <span>Total Upah Lapangan</span>
                        <span className="font-mono-num text-amber-700">{formatRp(projectData.sections.upah?.total || 0)}</span>
                      </div>
                    </div>

                    {/* Laba Kotor Proyek */}
                    <div className="flex justify-between font-bold text-lg border-y-2 border-black py-2.5 bg-gray-100 px-3 rounded">
                      <div>
                        <span>LABA KOTOR PROYEK (GROSS PROFIT)</span>
                        <span className="text-xs font-normal text-gray-600 block">Margin Kotor: {projectData.summary.margin_kotor_pct}%</span>
                      </div>
                      <span className="font-mono-num text-lg">{formatRp(projectData.summary.laba_kotor)}</span>
                    </div>

                    {/* 4. Beban Operasional */}
                    <div>
                      <h3 className="font-bold border-b border-gray-200 pb-1 mb-2 text-gray-700">
                        4. BIAYA OPERASIONAL PROYEK
                      </h3>
                      <table className="w-full">
                        <tbody>
                          {(projectData.sections.operasional?.lines || []).length === 0 ? (
                            <tr><td colSpan={3} className="py-2 text-center text-gray-400 italic">Belum ada biaya operasional tercatat untuk proyek ini</td></tr>
                          ) : (
                            projectData.sections.operasional.lines.map((l) => (
                              <tr key={l.coa_kode} className="border-b border-gray-50 hover:bg-gray-50">
                                <td className="py-1 pl-4 w-28 text-gray-500 font-mono-num">{l.coa_kode}</td>
                                <td className="py-1">{l.coa_nama}</td>
                                <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-2 pt-2 border-t border-gray-200 bg-gray-50 px-2 py-1 rounded">
                        <span>Total Beban Operasional</span>
                        <span className="font-mono-num">{formatRp(projectData.sections.operasional?.total || 0)}</span>
                      </div>
                    </div>

                    {/* Laba Bersih Proyek */}
                    <div className={`flex justify-between font-bold text-xl border-y-4 border-double border-black py-3 px-3 rounded ${
                      projectData.summary.laba_bersih >= 0 ? 'bg-emerald-50 text-emerald-900' : 'bg-red-50 text-red-900'
                    }`}>
                      <div>
                        <span>LABA BERSIH PROYEK (NET PROFIT)</span>
                        <span className="text-xs font-normal text-gray-600 block">
                          Margin Laba Bersih: {projectData.summary.margin_bersih_pct}% • Realisasi Kontrak: {projectData.summary.realisasi_kontrak_pct}%
                        </span>
                      </div>
                      <span className="font-mono-num text-2xl">
                        {formatRp(projectData.summary.laba_bersih)}
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {/* Sub-Tab 2: Rincian Dokumen Transaksi Terkait */}
              {activeSubTab === 'transactions' && (
                <div className="space-y-6">
                  {/* Faktur Penjualan */}
                  <Card padding="md">
                    <h3 className="font-bold text-sm text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-3">
                      Faktur Penjualan Terkait ({projectData.transactions?.sales_invoices?.length || 0})
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-[var(--color-border)] text-left text-[var(--color-muted)]">
                            <th className="py-2 px-2">No. Faktur</th>
                            <th className="py-2 px-2">Tanggal</th>
                            <th className="py-2 px-2">Faktur Pajak</th>
                            <th className="py-2 px-2">Keterangan</th>
                            <th className="py-2 px-2 text-right">Total (Rp)</th>
                            <th className="py-2 px-2 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(projectData.transactions?.sales_invoices || []).length === 0 ? (
                            <tr><td colSpan={6} className="py-3 text-center text-[var(--color-muted)]">Tidak ada faktur penjualan untuk proyek ini</td></tr>
                          ) : (
                            projectData.transactions.sales_invoices.map((inv) => (
                              <tr key={inv.kode} className="border-b border-[var(--color-border)]">
                                <td className="py-2 px-2 font-mono-num font-semibold">{inv.kode}</td>
                                <td className="py-2 px-2">{inv.tanggal}</td>
                                <td className="py-2 px-2">{inv.no_faktur_pajak || '-'}</td>
                                <td className="py-2 px-2">{inv.keterangan || '-'}</td>
                                <td className="py-2 px-2 text-right font-mono-num font-semibold text-emerald-600">{formatRp(inv.total)}</td>
                                <td className="py-2 px-2 text-center">
                                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-100 text-blue-800">
                                    {inv.status}
                                  </span>
                                </td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  </Card>

                  {/* Faktur Pembelian (Vendor Bills) */}
                  <Card padding="md">
                    <h3 className="font-bold text-sm text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-3">
                      Faktur Pembelian Material & Jasa Subkon ({projectData.transactions?.purchase_invoices?.length || 0})
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-[var(--color-border)] text-left text-[var(--color-muted)]">
                            <th className="py-2 px-2">No. Tagihan</th>
                            <th className="py-2 px-2">Tanggal</th>
                            <th className="py-2 px-2">Pemasok / Vendor</th>
                            <th className="py-2 px-2">Keterangan</th>
                            <th className="py-2 px-2 text-right">Total (Rp)</th>
                            <th className="py-2 px-2 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(projectData.transactions?.purchase_invoices || []).length === 0 ? (
                            <tr><td colSpan={6} className="py-3 text-center text-[var(--color-muted)]">Tidak ada pembelian material untuk proyek ini</td></tr>
                          ) : (
                            projectData.transactions.purchase_invoices.map((pi) => (
                              <tr key={pi.kode} className="border-b border-[var(--color-border)]">
                                <td className="py-2 px-2 font-mono-num font-semibold">{pi.kode}</td>
                                <td className="py-2 px-2">{pi.tanggal}</td>
                                <td className="py-2 px-2">{pi.vendor_nama}</td>
                                <td className="py-2 px-2">{pi.keterangan || '-'}</td>
                                <td className="py-2 px-2 text-right font-mono-num font-semibold text-amber-600">{formatRp(pi.total)}</td>
                                <td className="py-2 px-2 text-center">
                                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-gray-100 text-gray-800">
                                    {pi.status}
                                  </span>
                                </td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  </Card>

                  {/* Slip Upah Tenaga Kerja Lapangan */}
                  <Card padding="md">
                    <h3 className="font-bold text-sm text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-3">
                      Slip Upah Tenaga Kerja Lapangan ({projectData.transactions?.upah_slips?.length || 0})
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-[var(--color-border)] text-left text-[var(--color-muted)]">
                            <th className="py-2 px-2">No. Slip Upah</th>
                            <th className="py-2 px-2">Tanggal</th>
                            <th className="py-2 px-2">Grup Pekerja</th>
                            <th className="py-2 px-2">Skema Upah</th>
                            <th className="py-2 px-2 text-right">Total Bruto (Rp)</th>
                            <th className="py-2 px-2 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(projectData.transactions?.upah_slips || []).length === 0 ? (
                            <tr><td colSpan={6} className="py-3 text-center text-[var(--color-muted)]">Tidak ada slip upah untuk proyek ini</td></tr>
                          ) : (
                            projectData.transactions.upah_slips.map((u) => (
                              <tr key={u.kode} className="border-b border-[var(--color-border)]">
                                <td className="py-2 px-2 font-mono-num font-semibold">{u.kode}</td>
                                <td className="py-2 px-2">{u.tanggal}</td>
                                <td className="py-2 px-2">{u.group_nama}</td>
                                <td className="py-2 px-2">{u.tipe_upah}</td>
                                <td className="py-2 px-2 text-right font-mono-num font-semibold text-amber-600">{formatRp(u.total_bruto)}</td>
                                <td className="py-2 px-2 text-center">
                                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">
                                    {u.status}
                                  </span>
                                </td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  </Card>

                  {/* Kas Kecil Proyek */}
                  <Card padding="md">
                    <h3 className="font-bold text-sm text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-3">
                      Nota Kas Kecil Lapangan ({projectData.transactions?.petty_cash_expenses?.length || 0})
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-[var(--color-border)] text-left text-[var(--color-muted)]">
                            <th className="py-2 px-2">No. Voucher</th>
                            <th className="py-2 px-2">Tanggal Nota</th>
                            <th className="py-2 px-2">Akun COA</th>
                            <th className="py-2 px-2">Keterangan</th>
                            <th className="py-2 px-2 text-right">Nominal (Rp)</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(projectData.transactions?.petty_cash_expenses || []).length === 0 ? (
                            <tr><td colSpan={5} className="py-3 text-center text-[var(--color-muted)]">Tidak ada nota kas kecil untuk proyek ini</td></tr>
                          ) : (
                            projectData.transactions.petty_cash_expenses.map((pc, idx) => (
                              <tr key={idx} className="border-b border-[var(--color-border)]">
                                <td className="py-2 px-2 font-mono-num">{pc.petty_cash_index_id}</td>
                                <td className="py-2 px-2">{pc.tanggal_nota}</td>
                                <td className="py-2 px-2 font-mono-num">{pc.coa_kode}</td>
                                <td className="py-2 px-2">{pc.keterangan}</td>
                                <td className="py-2 px-2 text-right font-mono-num text-gray-700">{formatRp(pc.nominal)}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  </Card>
                </div>
              )}
            </>
          ) : (
            <Card padding="lg" className="text-center text-[var(--color-muted)]">
              Silakan pilih proyek di atas untuk menampilkan analisis laba rugi.
            </Card>
          )}
        </div>
      )}

      <PdfPreviewModal
        isOpen={Boolean(pdfPreviewMode)}
        onClose={() => setPdfPreviewMode(null)}
        title={
          pdfPreviewMode === 'project'
            ? `Pratinjau PDF Laba Rugi Proyek — ${selectedProject}`
            : `Pratinjau PDF Laba Rugi Entitas — ${filter.bulan ? `Bulan ${filter.bulan}/${filter.tahun}` : `Tahun ${filter.tahun}`}`
        }
        subtitle={
          pdfPreviewMode === 'project'
            ? (projectData?.project ? `${projectData.project.nama} (${projectData.project.kode})` : selectedProject)
            : `Periode ${filter.bulan ? `Bulan ${filter.bulan} / ${filter.tahun}` : `Tahun ${filter.tahun} (Tahunan)`}`
        }
        loadPdf={() => (
          pdfPreviewMode === 'project'
            ? fetchProjectProfitabilityPdfBlob(selectedProject)
            : fetchLabaRugiPdfBlob(filter)
        )}
      />
    </div>
  );
}
