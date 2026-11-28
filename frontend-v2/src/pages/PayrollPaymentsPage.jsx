import { getLocalDateStr } from '../utils/date';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Button, Card, DataTable, Modal, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  createPayrollPayment,
  createAndPostPayrollPayment,
  getLaborGroups,
  getPayrollPayables,
  getPayrollPayments,
  getSumberDana,
  postPayrollPayment,
  voidPayrollPayment,
  previewPayrollDisbursement,
  printPayrollDisbursement,
} from '../api/payroll';
import { getPaymentMethods } from '../api/settings';
import { GET } from '../api/client';
import { formatRp as rp } from '../utils/format';

/* ==============================================================================
   [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS
   const rp = (v) =>
     new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(Number(v || 0));
   ============================================================================== */
const today = () => getLocalDateStr();
const inputCls =
  'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

const TIPE_LABEL = { UPAH: 'Upah Lapangan', GAJI_MINGGUAN: 'Gaji Mingguan', GAJI: 'Gaji Bulanan' };
const PAYROLL_EXCLUDED_METHODS = new Set(['POTONG_DP', 'SETTLEMENT']);

const isSourceCompatibleWithMethod = (method, source) => {
  if (!source) return false;
  if (!method) return true;
  const mKode = String(method.kode || '').toUpperCase();
  const sJenis = String(source.jenis || '').toUpperCase();
  if (PAYROLL_EXCLUDED_METHODS.has(mKode)) return false;
  if (mKode === 'TUNAI' || mKode === 'CASH' || mKode === 'KAS_KECIL') return sJenis === 'CASH';
  if (mKode === 'TRANSFER' || mKode === 'BANK_TRANSFER' || mKode === 'GIRO') {
    return sJenis === 'BANK' || sJenis === 'EWALLET' || sJenis === 'GIRO_CLEARING';
  }
  if (mKode === 'CASH_BANK') return true;
  if (typeof method.is_non_cash === 'number') {
    return method.is_non_cash === 1 ? sJenis !== 'CASH' : true;
  }
  return true;
};
const jenisLabel = (j) =>
  ({ CASH: 'Kas Tunai', BANK: 'Rekening Bank', EWALLET: 'Dompet Digital', GIRO_CLEARING: 'Giro' }[j] || j);

const TABS = [
  { key: 'KARYAWAN', label: 'Gaji Karyawan' },
  { key: 'DOKUMEN',  label: 'Upah Lapangan (Per Dokumen)' },
  { key: 'TUKANG',   label: 'Upah Lapangan (Per Tukang)' },
];

function FilterBar({ showGroup, searchFilter, setSearchFilter, groupFilter, setGroupFilter, groups, inputCls }) {
  return (
    <div className="flex flex-wrap items-end gap-3 p-3 border-b border-[var(--color-border)] bg-[var(--color-bg-subtle)]">
      <label className="text-xs flex flex-col gap-1 min-w-[200px]">
        <span className="text-[var(--color-muted)] font-medium">Cari Nama</span>
        <input
          className={inputCls}
          placeholder="Ketik nama personel…"
          value={searchFilter}
          onChange={(e) => setSearchFilter(e.target.value)}
        />
      </label>
      {showGroup && (
        <label className="text-xs flex flex-col gap-1 min-w-[180px]">
          <span className="text-[var(--color-muted)] font-medium">Kelompok Kerja</span>
          <select className={inputCls} value={groupFilter} onChange={(e) => setGroupFilter(e.target.value)}>
            <option value="">Semua kelompok</option>
            {groups.map((g) => <option key={g.id} value={String(g.id)}>{g.nama}</option>)}
          </select>
        </label>
      )}
    </div>
  );
}

function SelectionBar({ selectedCount, total, minDate, onClear }) {
  if (selectedCount <= 0) return null;
  return (
    <div className="mx-3 mt-3 flex items-center justify-between gap-3 px-4 py-2.5 bg-[var(--color-blue-light)]/10 border border-[var(--color-blue-light)]/30 rounded-lg text-sm">
      <span className="text-[var(--color-muted)]">
        <span className="font-semibold text-[var(--color-fg)]">{selectedCount}</span> kewajiban dipilih
        {minDate && (
          <span className="ml-2 px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300">
            Tgl Akrual Maks: {minDate}
          </span>
        )}
        {' '}&mdash; Total:{' '}
        <span className="font-semibold font-mono-num text-[var(--color-fg)]">{rp(total)}</span>
      </span>
      <Button size="sm" variant="ghost" onClick={onClear}>Batal Pilih Semua</Button>
    </div>
  );
}

function StatusBadge({ v }) {
  const cfg = {
    DRAFT:  { cls: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-300', label: 'Draft' },
    POSTED: { cls: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-300',     label: 'Posted' },
    VOID:   { cls: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300',             label: 'Void' },
  }[v] || { cls: 'bg-[var(--color-bg-subtle)] text-[var(--color-muted)]', label: v };
  return <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${cfg.cls}`}>{cfg.label}</span>;
}

export default function PayrollPaymentsPage() {
  const { toast } = useToast();

  const [payables, setPayables] = useState([]);
  const [payments, setPayments] = useState([]);
  const [sources,  setSources]  = useState([]);
  const [methods,  setMethods]  = useState([]);
  const [groups,   setGroups]   = useState([]);
  const [periods,  setPeriods]  = useState([]);
  const [loading,  setLoading]  = useState(true);

  const [viewMode,     setViewMode]     = useState('KARYAWAN');
  const [groupFilter,  setGroupFilter]  = useState('');
  const [searchFilter, setSearchFilter] = useState('');

  const [selected,         setSelected]         = useState([]);
  const [payToForeman,     setPayToForeman]     = useState(false);
  const [nominalOverrides, setNominalOverrides] = useState({});

  const [open,             setOpen]             = useState(false);
  const [saving,           setSaving]           = useState(false);
  const [savingAndPosting, setSavingAndPosting] = useState(false);
  const [form, setForm] = useState({
    tanggal: today(), sumber_dana_kode: '', payment_method_kode: '',
    bank_account_kode: '', no_ref_eksternal: '', keterangan: '',
  });

  const [printOpen, setPrintOpen] = useState(false);
  const [printData, setPrintData] = useState(null);
  const [printing,  setPrinting]  = useState(false);

  /* load */
  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [openLines, docs, dana, metode, workGroups, periodsRes] = await Promise.all([
        getPayrollPayables(), getPayrollPayments(), getSumberDana(),
        getPaymentMethods(), getLaborGroups(),
        GET('/periods').catch(() => ({ data: [] })),
      ]);
      setPayables(Array.isArray(openLines)  ? openLines  : []);
      setPayments(Array.isArray(docs)       ? docs       : []);
      setSources (Array.isArray(dana)       ? dana       : []);
      setMethods (Array.isArray(metode)     ? metode     : []);
      setGroups  (Array.isArray(workGroups) ? workGroups : []);
      const rawPeriods = periodsRes?.data || (Array.isArray(periodsRes) ? periodsRes : []);
      setPeriods(Array.isArray(rawPeriods)  ? rawPeriods : []);
    } catch (err) {
      toast(err.message || 'Gagal memuat pembayaran payroll', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    // ARCHIVED: load();
    const timer = window.setTimeout(() => {
      load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  /* derived */
  const source         = useMemo(() => sources.find((s) => s.kode === form.sumber_dana_kode), [sources, form.sumber_dana_kode]);
  const selectedMethod = useMemo(() => methods.find((m) => m.kode === form.payment_method_kode), [methods, form.payment_method_kode]);

  const payrollMethods = useMemo(
    () => methods.filter((m) => !PAYROLL_EXCLUDED_METHODS.has(String(m.kode || '').toUpperCase())),
    [methods]
  );

  const sourceOptions = useMemo(
    () => sources.filter((s) => isSourceCompatibleWithMethod(selectedMethod, s)),
    [sources, selectedMethod]
  );

  const isPeriodLocked = useCallback((tanggal) => {
    if (!tanggal) return false;
    const p = String(tanggal).slice(0, 7);
    const found = periods.find((item) => item.periode === p);
    return Boolean(found && (found.status === 'LOCKED' || found.status === 'PENDING_APPROVAL'));
  }, [periods]);

  const nominalKey     = (item) => `${item.upah_header_kode || item.gaji_header_kode || item.gaji_mingguan_header_kode}_${item.line_id}`;
  const getNominal     = (item) => nominalOverrides[nominalKey(item)] !== undefined ? Number(nominalOverrides[nominalKey(item)]) : Number(item.sisa || 0);
  const minDate        = useMemo(() => selected.reduce((max, s) => (s.tanggal && s.tanggal > max ? s.tanggal : max), ''), [selected]);
  const paymentLocked  = Boolean(form.tanggal && isPeriodLocked(form.tanggal));
  const dateInvalid    = Boolean((minDate && form.tanggal && form.tanggal < minDate) || paymentLocked);
  const nominalInvalid = selected.some((item) => { const n = getNominal(item); return n <= 0 || n > Number(item.sisa || 0); });
  const formInvalid    = !selected.length || !form.sumber_dana_kode || !form.payment_method_kode || !form.tanggal || dateInvalid || nominalInvalid;
  const total          = selected.reduce((sum, item) => sum + getNominal(item), 0);

  /* filtered rows per tab */
  const karyawanRows = useMemo(() => {
    const s = searchFilter.toLowerCase();
    return payables.filter((item) => {
      if (item.tipe === 'UPAH') return false;
      if (s && !item.nama_personel?.toLowerCase().includes(s)) return false;
      return true;
    });
  }, [payables, searchFilter]);

  const tukangRows = useMemo(() => {
    const s = searchFilter.toLowerCase();
    return payables.filter((item) => {
      if (item.tipe !== 'UPAH') return false;
      if (groupFilter && String(item.kelompok_kerja_id) !== groupFilter) return false;
      if (s && !item.nama_personel?.toLowerCase().includes(s)) return false;
      return true;
    });
  }, [payables, groupFilter, searchFilter]);

  const documentRows = useMemo(() => {
    const map = new Map();
    payables
      .filter((item) => item.tipe === 'UPAH' && (!groupFilter || String(item.kelompok_kerja_id) === groupFilter))
      .forEach((item) => {
        const key = item.upah_header_kode;
        if (!map.has(key)) {
          map.set(key, { dokumen: key, tanggal: item.tanggal, kelompok_kerja: item.kelompok_kerja, mandor_nama: item.mandor_nama, lines: [], sisa: 0 });
        }
        const doc = map.get(key);
        doc.lines.push(item);
        doc.sisa += Number(item.sisa || 0);
      });
    return Array.from(map.values()).map((doc) => ({ ...doc, jumlah_tukang: doc.lines.length }));
  }, [payables, groupFilter]);

  const collectiveForeman = useMemo(() => {
    if (!selected.length || selected.some((item) => item.tipe !== 'UPAH')) return null;
    const groupIds = new Set(selected.map((item) => String(item.kelompok_kerja_id || '')));
    if (groupIds.size !== 1) return null;
    const first = selected[0];
    return first.mandor_worker_kode ? first : null;
  }, [selected]);

  /* mode change */
  const changeMode = (mode) => {
    setViewMode(mode);
    setSelected([]);
    setGroupFilter('');
    setSearchFilter('');
  };

  /* selection */
  const toggle = (item) => {
    setSelected((prev) => prev.includes(item) ? prev.filter((x) => x !== item) : [...prev, item]);
  };

  const toggleDocument = (doc) => {
    const all = doc.lines.every((l) => selected.includes(l));
    setSelected((prev) => {
      return all
        ? prev.filter((x) => !doc.lines.includes(x))
        : [...prev.filter((x) => !doc.lines.includes(x)), ...doc.lines];
    });
  };

  /* actions */
  const newDraft = () => {
    setPayToForeman(Boolean(collectiveForeman));
    setNominalOverrides({});
    const t = today();
    const defaultDate = minDate && t < minDate ? minDate : t;
    setForm({ tanggal: defaultDate, sumber_dana_kode: '', payment_method_kode: '', bank_account_kode: '', no_ref_eksternal: '', keterangan: '' });
    setOpen(true);
  };

  const _buildPayload = () => ({
    ...form,
    penerima_worker_kode: payToForeman && collectiveForeman ? collectiveForeman.mandor_worker_kode : null,
    bank_account_kode: source?.bank_account_kode || null,
    lines: selected.map((item) => ({
      gaji_header_kode: item.gaji_header_kode || null,
      upah_header_kode: item.upah_header_kode || null,
      gaji_mingguan_header_kode: item.gaji_mingguan_header_kode || null,
      line_id: item.line_id,
      nominal: getNominal(item),
      keterangan: '',
    })),
  });

  const save = async () => {
    if (!selected.length || !form.sumber_dana_kode || !form.payment_method_kode)
      return toast('Pilih kewajiban, sumber dana, dan metode.', 'error');
    setSaving(true);
    try {
      const result = await createPayrollPayment(_buildPayload());
      toast(`Draft ${result.kode} dibuat.`, 'success');
      setSelected([]); setNominalOverrides({}); setOpen(false);
      await load();
    } catch (err) {
      toast(err.message || 'Gagal membuat draft', 'error');
    } finally { setSaving(false); }
  };

  const saveAndPost = async () => {
    if (!selected.length || !form.sumber_dana_kode || !form.payment_method_kode)
      return toast('Pilih kewajiban, sumber dana, dan metode.', 'error');
    setSavingAndPosting(true);
    try {
      const result = await createAndPostPayrollPayment(_buildPayload());
      toast(`Pembayaran ${result.kode} berhasil diposting. Kas/bank telah dipotong.`, 'success');
      setSelected([]); setNominalOverrides({}); setOpen(false);
      await load();
    } catch (err) {
      toast(err.message || 'Gagal posting pembayaran', 'error');
    } finally { setSavingAndPosting(false); }
  };

  const action = async (fn, kode) => {
    const isPost = fn === postPayrollPayment;
    if (!window.confirm(
      isPost
        ? `Posting pembayaran ${kode}? Jurnal akan dibuat dan kas/bank berkurang.`
        : `Batalkan (void) pembayaran ${kode}? Jurnal terkait akan dibalik.`
    )) return;
    setSaving(true);
    try { await fn(kode); toast('Status pembayaran diperbarui.', 'success'); await load(); }
    catch (err) { toast(err.message || 'Gagal memperbarui pembayaran', 'error'); }
    finally { setSaving(false); }
  };

  /* column: shared pilih button for line-level rows */
  const selectLineCol = {
    key: 'pilih', label: 'Pilih', width: '100px',
    render: (_, row) => {
      const isSel = selected.includes(row);
      return (
        <Button
          size="sm"
          variant={isSel ? 'primary' : 'secondary'}
          onClick={() => toggle(row)}
        >
          {isSel ? '✓ Terpilih' : 'Pilih'}
        </Button>
      );
    },
  };

  const karyawanCols = [
    {
      key: 'tipe', label: 'Jenis', width: '130px',
      render: (v) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
          v === 'GAJI'
            ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300'
            : 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-300'
        }`}>
          {TIPE_LABEL[v] || v}
        </span>
      ),
    },
    { key: 'dokumen',       label: 'Dokumen Payroll', render: (_, row) => row.gaji_header_kode || row.gaji_mingguan_header_kode || '—' },
    { key: 'nama_personel', label: 'Nama Karyawan' },
    { key: 'tanggal',       label: 'Tgl Dokumen' },
    { key: 'sisa',          label: 'Sisa Hutang', render: (v) => <span className="font-mono-num">{rp(v)}</span> },
    selectLineCol,
  ];

  const tukangCols = [
    { key: 'upah_header_kode', label: 'Dokumen Upah' },
    { key: 'nama_personel',    label: 'Nama Tukang' },
    { key: 'kelompok_kerja',   label: 'Kelompok Kerja' },
    { key: 'mandor_nama',      label: 'Mandor', render: (v) => v || '—' },
    { key: 'tanggal',          label: 'Tgl Dokumen' },
    { key: 'sisa',             label: 'Sisa Hutang', render: (v) => <span className="font-mono-num">{rp(v)}</span> },
    selectLineCol,
  ];

  const dokumenCols = [
    { key: 'dokumen',        label: 'Dokumen Upah' },
    { key: 'tanggal',        label: 'Tgl Dokumen' },
    { key: 'kelompok_kerja', label: 'Kelompok Kerja' },
    { key: 'mandor_nama',    label: 'Mandor', render: (v) => v || '—' },
    { key: 'jumlah_tukang',  label: 'Jumlah Tukang', width: '110px' },
    { key: 'sisa',           label: 'Total Sisa Hutang', render: (v) => <span className="font-mono-num">{rp(v)}</span> },
    {
      key: 'rincian', label: 'Rincian', width: '130px',
      render: (_, row) => (
        <details>
          <summary className="cursor-pointer text-xs text-[var(--color-muted)] hover:text-[var(--color-fg)] select-none">
            Lihat tukang ({row.lines.length})
          </summary>
          <ul className="text-xs mt-1 space-y-0.5">
            {row.lines.map((l) => (
              <li key={l.line_id} className="flex justify-between gap-2">
                <span>{l.nama_personel}</span>
                <span className="font-mono-num">{rp(l.sisa)}</span>
              </li>
            ))}
          </ul>
        </details>
      ),
    },
    {
      key: 'pilih', label: 'Bayar Dokumen', width: '130px',
      render: (_, row) => {
        const allSel = row.lines.every((l) => selected.includes(l));
        return (
          <Button
            size="sm"
            variant={allSel ? 'primary' : 'secondary'}
            onClick={() => toggleDocument(row)}
          >
            {allSel ? '✓ Terpilih' : 'Pilih Dokumen'}
          </Button>
        );
      },
    },
  ];

  /* kewajiban card filter & selection */
  return (
    <div className="space-y-4">
      {/* page header */}
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold">Pembayaran Payroll</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Pelunasan hutang gaji dan upah yang telah diposting.</p>
        </div>
        <Button
          onClick={newDraft}
          disabled={!selected.length}
          title={selected.length ? 'Buat draft dari kewajiban yang dipilih' : 'Centang minimal satu kewajiban payroll terlebih dahulu'}
        >
          Buat Draft Pembayaran
        </Button>
      </div>

      {/* kewajiban card */}
      <Card padding="sm">
        {/* tab nav */}
        <div className="flex flex-wrap gap-2 p-3 border-b border-[var(--color-border)]">
          {TABS.map(({ key, label }) => (
            <Button key={key} size="sm" variant={viewMode === key ? 'primary' : 'secondary'} onClick={() => changeMode(key)}>
              {label}
            </Button>
          ))}
        </div>

        {/* filter bar */}
        {viewMode === 'KARYAWAN' && (
          <FilterBar
            showGroup={false}
            searchFilter={searchFilter}
            setSearchFilter={setSearchFilter}
            groupFilter={groupFilter}
            setGroupFilter={setGroupFilter}
            groups={groups}
            inputCls={inputCls}
          />
        )}
        {viewMode === 'TUKANG' && (
          <FilterBar
            showGroup={true}
            searchFilter={searchFilter}
            setSearchFilter={setSearchFilter}
            groupFilter={groupFilter}
            setGroupFilter={setGroupFilter}
            groups={groups}
            inputCls={inputCls}
          />
        )}
        {viewMode === 'DOKUMEN'  && (
          <div className="flex flex-wrap items-end gap-3 p-3 border-b border-[var(--color-border)] bg-[var(--color-bg-subtle)]">
            <label className="text-xs flex flex-col gap-1 min-w-[180px]">
              <span className="text-[var(--color-muted)] font-medium">Kelompok Kerja</span>
              <select className={inputCls} value={groupFilter} onChange={(e) => setGroupFilter(e.target.value)}>
                <option value="">Semua kelompok</option>
                {groups.map((g) => <option key={g.id} value={String(g.id)}>{g.nama}</option>)}
              </select>
            </label>
          </div>
        )}

        {/* selection summary */}
        <SelectionBar
          selectedCount={selected.length}
          total={total}
          minDate={minDate}
          onClear={() => setSelected([])}
        />

        {/* tables */}
        {viewMode === 'KARYAWAN' && (
          <DataTable loading={loading} emptyText="Tidak ada kewajiban gaji karyawan yang dapat dibayar." data={karyawanRows} columns={karyawanCols} />
        )}
        {viewMode === 'TUKANG' && (
          <DataTable loading={loading} emptyText="Tidak ada kewajiban upah tukang yang dapat dibayar." data={tukangRows} columns={tukangCols} />
        )}
        {viewMode === 'DOKUMEN' && (
          <DataTable loading={loading} emptyText="Tidak ada dokumen upah lapangan yang dapat dibayar." data={documentRows} columns={dokumenCols} />
        )}
      </Card>

      {/* riwayat pembayaran */}
      <div>
        <h3 className="text-base font-semibold mb-2">Riwayat Pembayaran Payroll</h3>
        <Card padding="sm">
          <DataTable
            loading={loading}
            emptyText="Belum ada dokumen pembayaran payroll."
            data={payments}
            columns={[
              { key: 'kode',    label: 'Kode Pembayaran' },
              { key: 'tanggal', label: 'Tanggal' },
              {
                key: 'sumber_dana_nama', label: 'Sumber Dana',
                render: (v, row) => v
                  ? `${v}${row.sumber_dana_jenis ? ` (${jenisLabel(row.sumber_dana_jenis)})` : ''}`
                  : (row.sumber_dana_kode || '—'),
              },
              { key: 'journal_kode',         label: 'No. Jurnal',        render: (v) => <span className="font-mono-num text-xs">{v || '—'}</span> },
              { key: 'penerima_transfer_nama', label: 'Penerima Transfer', render: (v) => v || '—' },
              { key: 'nominal_total',          label: 'Nominal',           render: (v) => <span className="font-mono-num">{rp(v)}</span> },
              { key: 'status', label: 'Status', render: (v) => <StatusBadge v={v} /> },
              {
                key: 'aksi', label: 'Aksi',
                render: (_, row) => (
                  <div className="flex gap-2">
                    {row.status === 'DRAFT' && (
                      <Button size="sm" disabled={saving} onClick={() => action(postPayrollPayment, row.kode)}>Post</Button>
                    )}
                    {row.status !== 'VOID' && (() => {
                      const locked = row.status !== 'DRAFT' && isPeriodLocked(row.tanggal);
                      return (
                        <span title={locked ? `Periode ${row.tanggal ? row.tanggal.slice(0, 7) : ''} sudah ditutup (LOCKED). Pembatalan dokumen dilarang; gunakan Jurnal Penyesuaian.` : undefined}>
                          <Button
                            size="sm"
                            variant="secondary"
                            disabled={saving || locked}
                            onClick={() => action(voidPayrollPayment, row.kode)}
                          >
                            Void
                          </Button>
                        </span>
                      );
                    })()}
                    {row.status === 'POSTED' && (
                      <Button size="sm" variant="ghost" className="text-[var(--color-blue-dark)]" onClick={() => { setPrintData(row); setPrintOpen(true); }}>
                        Cetak
                      </Button>
                    )}
                  </div>
                ),
              },
            ]}
          />
        </Card>
      </div>

      {/* modal: buat draft */}
      <Modal
        isOpen={open}
        onClose={() => setOpen(false)}
        title="Buat Draft Pembayaran Payroll"
        size="md"
        closeOnBackdrop={false}
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setOpen(false)}>Batal</Button>
            <Button variant="secondary" loading={saving} disabled={saving || savingAndPosting || formInvalid} onClick={save}>Simpan Draft</Button>
            <Button loading={savingAndPosting} disabled={saving || savingAndPosting || formInvalid} onClick={saveAndPost}>Simpan &amp; Posting</Button>
          </div>
        }
      >
        <div className="space-y-3">
          {/* tabel kewajiban terpilih */}
          <div className="rounded border border-[var(--color-border)] max-h-52 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-[var(--color-bg-subtle)] border-b border-[var(--color-border)]">
                <tr>
                  <th className="p-2 text-left font-medium">Personel</th>
                  <th className="p-2 text-right font-medium">Sisa Hutang</th>
                  <th className="p-2 text-right font-medium w-36">Nominal Bayar</th>
                </tr>
              </thead>
              <tbody>
                {selected.map((item) => {
                  const key  = nominalKey(item);
                  const maxN = Number(item.sisa || 0);
                  const curN = getNominal(item);
                  const err  = curN <= 0 || curN > maxN;
                  return (
                    <tr key={key} className="border-b border-[var(--color-border)] last:border-0">
                      <td className="p-2 max-w-[160px] truncate">{item.nama_personel}</td>
                      <td className="p-2 text-right font-mono-num">{rp(item.sisa)}</td>
                      <td className="p-2">
                        <input
                          id={`nominal-${key}`}
                          type="number" min={1} max={maxN} value={curN}
                          onChange={(e) => {
                            const v = Math.floor(Number(e.target.value) || 0);
                            setNominalOverrides((prev) => ({ ...prev, [key]: Math.min(Math.max(1, v), maxN) }));
                          }}
                          className={`w-full px-2 py-1 text-right bg-[var(--color-bg)] border rounded text-xs font-mono-num ${err ? 'border-red-500' : 'border-[var(--color-border)]'}`}
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
              <tfoot className="border-t border-[var(--color-border)] bg-[var(--color-bg-subtle)] font-medium">
                <tr>
                  <td className="p-2 text-right" colSpan={2}>Total Dibayar</td>
                  <td className="p-2 text-right font-mono-num">{rp(total)}</td>
                </tr>
              </tfoot>
            </table>
          </div>

          {!collectiveForeman && selected.length > 0 && selected.every((s) => s.tipe === 'UPAH') && (
            <p className="text-xs text-[var(--color-muted)]">
              Transfer kolektif ke Mandor hanya tersedia jika semua dokumen berasal dari satu kelompok kerja yang memiliki Mandor.
            </p>
          )}
          {collectiveForeman && (
            <label className="flex items-start gap-2 rounded border border-[var(--color-border)] p-3 text-sm">
              <input className="mt-1" type="checkbox" checked={payToForeman} onChange={(e) => setPayToForeman(e.target.checked)} />
              <span>
                <span className="font-medium">Transfer kolektif ke Mandor: {collectiveForeman.mandor_nama}</span>
                <br />
                <span className="text-xs text-[var(--color-muted)]">Kelompok {collectiveForeman.kelompok_kerja}. Kewajiban dan pajak tetap tercatat per tukang.</span>
              </span>
            </label>
          )}

          <div className="grid grid-cols-2 gap-3">
            <label className="text-xs">
              Tanggal <span className="text-red-600">*</span>
              <input
                className={inputCls} type="date" min={minDate || undefined}
                value={form.tanggal} onChange={(e) => setForm({ ...form, tanggal: e.target.value })}
              />
              {minDate && form.tanggal && form.tanggal < minDate && (
                <span className="text-red-600 block mt-0.5">Tanggal tidak boleh sebelum {minDate} (tanggal dokumen payroll).</span>
              )}
              {paymentLocked && (
                <span className="text-red-600 block mt-0.5">
                  Periode {form.tanggal.slice(0, 7)} sudah ditutup. Pilih tanggal pembayaran pada periode yang masih terbuka.
                </span>
              )}
            </label>
            <label className="text-xs">
              Metode Pembayaran <span className="text-red-600">*</span>
              <select
                className={inputCls} value={form.payment_method_kode}
                onChange={(e) => {
                  const code = e.target.value;
                  const m    = payrollMethods.find((x) => x.kode === code);
                  const ok   = !m || sources.some((s) =>
                    s.kode === form.sumber_dana_kode && isSourceCompatibleWithMethod(m, s)
                  );
                  setForm({ ...form, payment_method_kode: code, sumber_dana_kode: ok ? form.sumber_dana_kode : '' });
                }}
              >
                <option value="">Pilih metode</option>
                {payrollMethods.map((m) => <option key={m.kode} value={m.kode}>{m.label}</option>)}
              </select>
            </label>
          </div>

          <label className="text-xs block">
            Sumber Dana <span className="text-red-600">*</span>
            <SearchableSelect
              value={form.sumber_dana_kode}
              onChange={(value) => setForm({ ...form, sumber_dana_kode: value })}
              placeholder={form.payment_method_kode ? 'Pilih sumber dana' : 'Pilih metode pembayaran dahulu'}
              options={sourceOptions.map((s) => ({ value: s.kode, label: `${s.nama} (${jenisLabel(s.jenis)})` }))}
            />
            {source && (
              <span className="block mt-1 text-[var(--color-muted)]">
                {source.jenis === 'CASH' ? 'Dibayar dari kas tunai.' : `Dibayar dari rekening: ${source.bank_account_kode || '—'}.`}
              </span>
            )}
          </label>

          <label className="text-xs block">
            No. Bukti / Referensi Bank
            <input className={inputCls} value={form.no_ref_eksternal} onChange={(e) => setForm({ ...form, no_ref_eksternal: e.target.value })} />
          </label>

          <label className="text-xs block">
            Keterangan
            <input className={inputCls} value={form.keterangan} onChange={(e) => setForm({ ...form, keterangan: e.target.value })} />
          </label>
        </div>
      </Modal>

      {/* modal: cetak */}
      <Modal
        isOpen={printOpen}
        onClose={() => setPrintOpen(false)}
        title="Cetak Bukti Pencairan Payroll"
        size="sm"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setPrintOpen(false)}>Batal</Button>
            <Button
              disabled={printing}
              onClick={async () => {
                if (!printData) return;
                setPrinting(true);
                try { await previewPayrollDisbursement(printData.kode); }
                catch (err) { toast(err.message || 'Gagal preview', 'error'); }
                finally { setPrinting(false); }
              }}
            >
              Preview PDF
            </Button>
            <Button
              loading={printing} disabled={printing}
              onClick={async () => {
                if (!printData) return;
                setPrinting(true);
                try {
                  await printPayrollDisbursement(printData.kode);
                  toast('Dokumen berhasil dicetak', 'success');
                  setPrintOpen(false);
                  await load();
                } catch (err) {
                  toast(err.message || 'Gagal mencetak', 'error');
                } finally { setPrinting(false); }
              }}
            >
              Cetak Dokumen
            </Button>
          </div>
        }
      >
        <div className="space-y-4">
          <p className="text-xs text-[var(--color-muted)]">Identitas pencetak dicatat otomatis dari sesi login aktif.</p>
        </div>
      </Modal>
    </div>
  );
}
