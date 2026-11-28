import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { 
  getKasbon, createKasbon, updateKasbon, disburseKasbon, 
  lunasiKasbon, voidKasbon, getWorkers, getEmployees, getSumberDana,
  previewKasbonVoucher, printKasbonVoucher 
} from '../api/payroll';
import { getBankAccounts } from '../api/bank';
import { getPaymentMethods } from '../api/settings';
import { TX } from '../api/enums';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const formatInput = (val) => {
  if (!val) return '';
  return new Intl.NumberFormat('id-ID').format(val);
};

const today = () => getLocalDateStr();
const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

const STATUS_COLORS = {
  DRAFT:       'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]',
  OUTSTANDING: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
  LUNAS:       'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  VOID:        'bg-[var(--color-border)] text-[var(--color-muted)]',
};

export default function KasbonPage() {
  const { toast } = useToast();
  const [rows, setRows]         = useState([]);
  const [workers, setWorkers]   = useState([]);
  const [employees, setEmployees] = useState([]);
  const [bankAccounts, setBankAccounts] = useState([]);
  const [paymentMethods, setPaymentMethods] = useState([]);
  const [sumberDanaList, setSumberDanaList] = useState([]);
  const [masterError, setMasterError] = useState('');
  const [loading, setLoading]   = useState(true);

  // Modal Create / Edit Draft
  const [createOpen, setCreateOpen]   = useState(false);
  const [editingKode, setEditingKode] = useState(null);
  const [saving, setSaving]           = useState(false);
  const [voiding, setVoiding]         = useState(null);
  const [deletingDraft, setDeletingDraft] = useState(null);

  // Modal Disburse
  const [disburseOpen, setDisburseOpen]     = useState(false);
  const [disburseTarget, setDisburseTarget] = useState(null);
  const [disburseForm, setDisburseForm]     = useState({
    tanggal: today(),
    payment_method_kode: '',
    bank_account_kode: '',
    sumber_dana_kode: '',
  });
  const [disbursing, setDisbursing] = useState(false);
  
  // Modal Pelunasan
  const [lunasOpen, setLunasOpen] = useState(false);
  const [lunasForm, setLunasForm] = useState({ id: null, nominal: '', tanggal: today(), keterangan: '', payment_method_kode: '', bank_account_kode: '' });

  // Modal Cetak
  const [printOpen, setPrintOpen] = useState(false);
  const [printData, setPrintData] = useState(null);
  const [printing, setPrinting] = useState(false);

  // Form State
  const [form, setForm] = useState({
    tanggal: today(), nominal: '',
    target_type: 'WORKER', target_id: '', keterangan: '',
    payment_method_kode: '', bank_account_kode: '', sumber_dana_kode: '',
    is_direct_disburse: false,
  });

  const load = useCallback(() => {
    setLoading(true);
    setMasterError('');
    Promise.all([getKasbon(), getWorkers(), getEmployees(), getBankAccounts(), getPaymentMethods(), getSumberDana()])
      .then(([kb, wrk, emp, bnk, meths, sds]) => {
        setRows(Array.isArray(kb) ? kb : (kb.data || []));
        setWorkers(Array.isArray(wrk) ? wrk : (wrk.data || []));
        setEmployees(Array.isArray(emp) ? emp : (emp.data || []));
        setBankAccounts(Array.isArray(bnk) ? bnk : (bnk.data || []));
        setPaymentMethods(Array.isArray(meths) ? meths : (meths.data || []));
        setSumberDanaList(Array.isArray(sds) ? sds : (sds.data || []));
      })
      .catch((e) => {
        const msg = e?.message || 'Gagal memuat data master kasbon';
        setMasterError(msg);
        setPaymentMethods([]);
        setSumberDanaList([]);
        toast(msg, 'error');
      })
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const kasbonMethods = useMemo(() => {
    return (paymentMethods || []).filter(
      m => Number(m.is_active ?? 1) === 1 && !['POTONG_DP', 'KAS_KECIL'].includes(m.kode)
    );
  }, [paymentMethods]);

  const activeSumberDana = useMemo(() => {
    return (sumberDanaList || []).filter(s => Number(s.is_active ?? 1) === 1);
  }, [sumberDanaList]);

  const defaultMethodKode = useMemo(() => {
    return (kasbonMethods.find(m => m.kode === 'TRANSFER') || kasbonMethods[0])?.kode || '';
  }, [kasbonMethods]);

  const getSumberDanaOptions = useCallback((pmKode) => {
    if (!pmKode || pmKode === 'TRANSFER') return [];
    if (pmKode === 'CASH_BANK') return activeSumberDana;
    const nonBank = activeSumberDana.filter(s => s.jenis !== 'BANK');
    return nonBank.length > 0 ? nonBank : activeSumberDana;
  }, [activeSumberDana]);

  const getDefaultSumberDana = useCallback((pmKode) => {
    const opts = getSumberDanaOptions(pmKode);
    return opts.length === 1 ? opts[0].kode : '';
  }, [getSumberDanaOptions]);

  const findBankSumberDanaKode = useCallback((bankKode) => {
    if (!bankKode) return '';
    const match = activeSumberDana.find(s => s.bank_account_kode === bankKode);
    return match?.kode || '';
  }, [activeSumberDana]);

  const resolveMethodFromRow = useCallback((row) => {
    if (row.link_02 && kasbonMethods.some(m => m.kode === row.link_02)) {
      return row.link_02;
    }
    if (row.bank_account_kode) {
      return (kasbonMethods.find(m => m.kode === 'TRANSFER') || kasbonMethods[0])?.kode || '';
    }
    if (row.sumber_dana_kode) {
      const sd = activeSumberDana.find(s => s.kode === row.sumber_dana_kode);
      if (sd?.jenis === 'BANK') {
        return (kasbonMethods.find(m => m.kode === 'TRANSFER') || kasbonMethods[0])?.kode || '';
      }
      const nonTransfer = kasbonMethods.find(m => m.kode !== 'TRANSFER');
      return nonTransfer?.kode || kasbonMethods[0]?.kode || '';
    }
    return '';
  }, [kasbonMethods, activeSumberDana]);

  const openCreate = () => {
    setEditingKode(null);
    const initMethod = defaultMethodKode;
    setForm({
      tanggal: today(), nominal: '',
      target_type: 'WORKER', target_id: '', keterangan: '', payment_method_kode: initMethod,
      bank_account_kode: '', sumber_dana_kode: getDefaultSumberDana(initMethod), is_direct_disburse: false,
    });
    setCreateOpen(true);
  };

  const openEditDraft = (row) => {
    setEditingKode(row.kode);
    const initMethod = resolveMethodFromRow(row);
    setForm({
      tanggal: row.tanggal || today(),
      nominal: String(row.nominal || ''),
      target_type: row.worker_kode ? 'WORKER' : 'EMPLOYEE',
      target_id: row.worker_kode || row.employee_kode || '',
      keterangan: row.keterangan || '',
      payment_method_kode: initMethod,
      bank_account_kode: row.bank_account_kode || '',
      sumber_dana_kode: row.sumber_dana_kode || (row.bank_account_kode ? findBankSumberDanaKode(row.bank_account_kode) : getDefaultSumberDana(initMethod)),
      is_direct_disburse: false,
    });
    setCreateOpen(true);
  };

  const handleSave = async () => {
    if (!form.target_id || !form.nominal) {
      toast('Target dan Nominal wajib diisi', 'error'); return;
    }
    if (!form.payment_method_kode || !kasbonMethods.some(m => m.kode === form.payment_method_kode)) {
      toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
    }
    const nomVal = parseFloat(form.nominal);
    if (nomVal <= 0) {
      toast('Nominal kasbon harus lebih besar dari nol', 'error'); return;
    }
    if (form.payment_method_kode === 'TRANSFER' && !form.bank_account_kode) {
      toast('Rekening bank wajib dipilih untuk metode transfer', 'error'); return;
    }
    const selectedSd = activeSumberDana.find(s => s.kode === form.sumber_dana_kode);
    const resolvedBankKode = form.payment_method_kode === 'TRANSFER'
      ? form.bank_account_kode
      : (selectedSd?.bank_account_kode || null);
    setSaving(true);
    try {
      const tipe = form.target_type === 'WORKER' ? 'TUKANG' : 'KARYAWAN';
      const payload = {
        tanggal: form.tanggal,
        payment_method_kode: form.payment_method_kode,
        tipe: tipe,
        nominal: parseFloat(form.nominal),
        worker_kode: form.target_type === 'WORKER' ? form.target_id : null,
        employee_kode: form.target_type === 'EMPLOYEE' ? form.target_id : null,
        keterangan: form.keterangan || null,
        bank_account_kode: resolvedBankKode,
        sumber_dana_kode: form.sumber_dana_kode || null,
        is_direct_disburse: form.is_direct_disburse,
      };

      if (editingKode) {
        await updateKasbon(editingKode, payload);
        toast('Draf permohonan kasbon berhasil diperbarui', 'success');
      } else {
        await createKasbon(payload);
        toast(form.is_direct_disburse ? 'Kasbon berhasil dicairkan' : 'Permohonan kasbon (DRAFT) berhasil disimpan', 'success');
      }
      setCreateOpen(false);
      setEditingKode(null);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteDraft = async (kode) => {
    if (!window.confirm(`Hapus draf permohonan kasbon ${kode}? Dokumen dibatalkan tanpa mempengaruhi pembukuan.`)) return;
    setDeletingDraft(kode);
    try {
      await voidKasbon(kode);
      toast('Draf permohonan kasbon berhasil dihapus', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus draf kasbon', 'error');
    } finally {
      setDeletingDraft(null);
    }
  };

  const openDisburse = (row) => {
    setDisburseTarget(row);
    const initMethod = resolveMethodFromRow(row);
    setDisburseForm({
      tanggal: today(),
      payment_method_kode: initMethod,
      bank_account_kode: row.bank_account_kode || '',
      sumber_dana_kode: row.sumber_dana_kode || (row.bank_account_kode ? findBankSumberDanaKode(row.bank_account_kode) : getDefaultSumberDana(initMethod)),
    });
    setDisburseOpen(true);
  };

  const handleDisburse = async () => {
    if (!disburseTarget) return;
    if (!disburseForm.payment_method_kode || !kasbonMethods.some(m => m.kode === disburseForm.payment_method_kode)) {
      toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
    }
    if (disburseForm.payment_method_kode === 'TRANSFER' && !disburseForm.bank_account_kode) {
      toast('Rekening bank wajib dipilih untuk metode transfer', 'error'); return;
    }
    const selectedSd = activeSumberDana.find(s => s.kode === disburseForm.sumber_dana_kode);
    const resolvedBankKode = disburseForm.payment_method_kode === 'TRANSFER'
      ? disburseForm.bank_account_kode
      : (selectedSd?.bank_account_kode || null);
    setDisbursing(true);
    try {
      await disburseKasbon(disburseTarget.kode, {
        tanggal: disburseForm.tanggal,
        payment_method_kode: disburseForm.payment_method_kode,
        bank_account_kode: resolvedBankKode,
        sumber_dana_kode: disburseForm.sumber_dana_kode || null,
      });
      toast(`Kasbon ${disburseTarget.kode} berhasil dicairkan dan dicatat ke GL`, 'success');
      setDisburseOpen(false);
      setDisburseTarget(null);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal mencairkan kasbon', 'error');
    } finally {
      setDisbursing(false);
    }
  };

  const handleVoid = async (kode) => {
    if (!window.confirm('Void kasbon ini? Jurnal pembalik akan diterbitkan.')) return;
    setVoiding(kode);
    try {
      await voidKasbon(kode);
      toast('Kasbon berhasil divoid', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal void', 'error');
    } finally {
      setVoiding(null);
    }
  };

  const openLunas = (row) => {
    setLunasForm({
      kode: row.kode, nominal: String(row.saldo_outstanding ?? row.nominal),
      tanggal: today(), keterangan: 'Pelunasan Tunai', payment_method_kode: defaultMethodKode,
      bank_account_kode: '',
    });
    setLunasOpen(true);
  };

  const handlePelunasan = async () => {
    if (!lunasForm.nominal) {
      toast('Nominal wajib diisi', 'error'); return;
    }
    if (!lunasForm.payment_method_kode || !kasbonMethods.some(m => m.kode === lunasForm.payment_method_kode)) {
      toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
    }
    if (lunasForm.payment_method_kode === 'TRANSFER' && !lunasForm.bank_account_kode) {
      toast('Rekening bank wajib dipilih untuk metode transfer', 'error'); return;
    }
    const lunasVal = parseFloat(lunasForm.nominal);
    if (lunasVal <= 0) {
      toast('Nominal pelunasan harus lebih besar dari nol', 'error'); return;
    }
    setSaving(true);
    try {
      await lunasiKasbon({
        kasbon_kode: lunasForm.kode,
        tanggal: lunasForm.tanggal,
        payment_method_kode: lunasForm.payment_method_kode,
        sumber: '',
        nominal: parseFloat(lunasForm.nominal),
        keterangan: lunasForm.keterangan,
        bank_account_kode: lunasForm.bank_account_kode || null,
      });
      toast('Pelunasan berhasil dicatat', 'success');
      setLunasOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  // Filter Baris Data: DRAFT vs POSTED
  const draftRows = rows.filter(r => (r.status || '').toUpperCase() === 'DRAFT');
  const postedRows = rows.filter(r => (r.status || '').toUpperCase() !== 'DRAFT');

  // Kolom Tabel Atas: DRAFT Permohonan
  const draftColumns = [
    { key: 'tanggal', label: 'Tgl Pengajuan', width: '110px', render: (v) => formatDate(v) },
    { key: 'no_dokumen', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs font-semibold">{v}</span> },
    { key: 'target_nama', label: 'Peminjam', render: (v, row) => (
      <div>
        <span className="font-medium">{v || '-'}</span>
        <span className="text-xs text-[var(--color-muted)] ml-1">({row.target_type === 'WORKER' ? 'Lapangan' : 'Kantor'})</span>
      </div>
    )},
    { key: 'nominal', label: 'Nominal Diajukan', width: '140px', render: (v) => <span className="font-mono-num font-bold text-[var(--color-blue-dark)]">{formatRp(v)}</span> },
    { key: 'bank_account_kode', label: 'Metode / Bank', width: '150px', render: (v, row) => {
      const bnk = bankAccounts.find(b => b.kode === v);
      const sd = sumberDanaList.find(s => s.kode === row.sumber_dana_kode);
      const pm = paymentMethods.find(m => m.kode === row.link_02);
      const displayLabel = v ? (bnk?.bank_nama || v) : (sd?.nama || pm?.label || row.link_02 || '-');
      return <span className="text-xs">{displayLabel}</span>;
    }},
    { key: 'keterangan', label: 'Keterangan', render: (v) => <span className="text-xs text-[var(--color-muted)]">{v || '-'}</span> },
    {
      key: '_actions', label: '', width: '220px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button size="sm" variant="ghost" onClick={() => openEditDraft(row)} className="text-[var(--color-blue-dark)]">✏️ Edit</Button>
          <Button size="sm" variant="ghost" onClick={() => openDisburse(row)} className="text-[var(--color-green-dark)] font-semibold">💰 Cairkan</Button>
          <Button size="sm" variant="ghost" onClick={() => handleDeleteDraft(row.kode)} loading={deletingDraft === row.kode} className="text-[var(--color-red)]">Hapus</Button>
        </div>
      ),
    },
  ];

  // Kolom Tabel Bawah: POSTED Kasbon Aktif
  const postedColumns = [
    { key: 'tanggal', label: 'Tanggal Cair', width: '110px', render: (v) => formatDate(v) },
    { key: 'no_dokumen', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs">{v}</span> },
    { key: 'target_nama', label: 'Peminjam', render: (v, row) => `${v || '-'} (${row.target_type === 'WORKER' ? 'Lapangan' : 'Kantor'})` },
    { key: 'nominal', label: 'Pinjaman', width: '130px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    { key: 'saldo_outstanding', label: 'Sisa/Outstanding', width: '140px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(v)}</span> },
    { key: 'status', label: 'Status', width: '120px', render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[v] || ''}`}>{v}</span> },
    { key: 'bank_account_kode', label: 'Sumber Dana', width: '130px', render: (v, row) => {
      const bnk = bankAccounts.find(b => b.kode === v);
      const sd = sumberDanaList.find(s => s.kode === row.sumber_dana_kode);
      const pm = paymentMethods.find(m => m.kode === row.link_02);
      const displayLabel = v ? (bnk?.bank_nama || v) : (sd?.nama || pm?.label || row.link_02 || '-');
      return <span className="text-xs">{displayLabel}</span>;
    }},
    {
      key: '_actions', label: '', width: '210px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button size="sm" variant="ghost" onClick={() => { setPrintData(row); setPrintOpen(true); }} className="text-[var(--color-blue-dark)]">📄 Cetak</Button>
          {row.status === TX.OUTSTANDING && (
            <Button size="sm" variant="ghost" onClick={() => openLunas(row)} className="text-[var(--color-blue-dark)]">Pelunasan</Button>
          )}
          {(row.status === TX.OUTSTANDING || row.status === TX.LUNAS) && row.saldo_outstanding === row.nominal && (
            <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voiding === row.kode}
              className="text-[var(--color-red)]">Void</Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4 h-full flex flex-col min-h-0">
      <div className="flex items-center justify-between shrink-0">
        <div>
          <h2 className="text-2xl font-bold">Kasbon & Pinjaman</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Siklus pengajuan, persetujuan, dan pencairan kasbon — PAY-07</p>
        </div>
        <Button onClick={openCreate}>+ Ajukan Kasbon Baru</Button>
      </div>

      <div className="flex-1 flex flex-col min-h-0 gap-4 overflow-y-auto custom-scrollbar pr-1">
        {/* TABEL ATAS: Permohonan Kasbon (DRAFT) */}
        <div className="shrink-0">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <h3 className="text-base font-bold">Daftar Permohonan Kasbon (DRAFT)</h3>
              <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]">
                {draftRows.length} Dokumen
              </span>
            </div>
            <span className="text-xs text-[var(--color-muted)]">Belum diposting ke GL • Siap diedit atau dicairkan</span>
          </div>
          <Card padding="sm" className="flex flex-col">
            <DataTable columns={draftColumns} data={draftRows} loading={loading} emptyText="Tidak ada permohonan kasbon berstatus DRAFT." />
          </Card>
        </div>

        {/* TABEL BAWAH: Kasbon Aktif / Berjalan (POSTED) */}
        <div className="flex-1 min-h-[300px] flex flex-col">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <h3 className="text-base font-bold">Kasbon Aktif & Berjalan (POSTED)</h3>
              <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-[var(--color-green-light)] text-[var(--color-green-dark)]">
                {postedRows.length} Dokumen
              </span>
            </div>
            <span className="text-xs text-[var(--color-muted)]">Sudah dicairkan & masuk ke Buku Besar (GL)</span>
          </div>
          <Card padding="sm" className="flex-1 flex flex-col min-h-0 overflow-hidden">
            <div className="flex-1 min-h-0 overflow-y-auto custom-scrollbar">
              <DataTable columns={postedColumns} data={postedRows} loading={loading} emptyText="Belum ada kasbon aktif." />
            </div>
          </Card>
        </div>
      </div>

      {/* Modal Disburse (Pencairan Kasbon) */}
      <Modal isOpen={disburseOpen} onClose={() => setDisburseOpen(false)} title="Pencairan Kasbon (Disburse)" size="sm"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setDisburseOpen(false)}>Batal</Button>
            <Button 
              variant="primary" 
              onClick={handleDisburse} 
              loading={disbursing}
              disabled={disbursing || !disburseForm.payment_method_kode || (disburseForm.payment_method_kode === 'TRANSFER' && !disburseForm.bank_account_kode)}
            >
              Cairkan & Posting Jurnal
            </Button>
          </div>
        }
      >
        <fieldset disabled={disbursing} className="border-none p-0 m-0 w-full">
          <div className="space-y-3">
            <div className="p-3 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs space-y-1">
              <div className="flex justify-between">
                <span className="text-[var(--color-muted)]">No Dokumen:</span>
                <span className="font-mono-num font-semibold">{disburseTarget?.kode}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--color-muted)]">Peminjam:</span>
                <span className="font-medium">{disburseTarget?.target_nama}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--color-muted)]">Nominal:</span>
                <span className="font-mono-num font-bold text-[var(--color-green-dark)]">{formatRp(disburseTarget?.nominal)}</span>
              </div>
            </div>

            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Pencairan *</label>
              <input type="date" className={inputClass} value={disburseForm.tanggal} onChange={(e) => setDisburseForm(p => ({ ...p, tanggal: e.target.value }))} />
            </div>

            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pengeluaran Uang *</label>
              <select
                className={inputClass}
                value={disburseForm.payment_method_kode}
                onChange={(e) => {
                  const nextMethod = e.target.value;
                  setDisburseForm(p => ({
                    ...p,
                    payment_method_kode: nextMethod,
                    bank_account_kode: '',
                    sumber_dana_kode: getDefaultSumberDana(nextMethod),
                  }));
                }}
              >
                <option value="">-- Pilih Metode --</option>
                {kasbonMethods.map(m => (
                  <option key={m.kode} value={m.kode}>{m.label}</option>
                ))}
              </select>
              {kasbonMethods.length === 0 && (
                <p className="text-[11px] text-[var(--color-red)] mt-1">{masterError || 'Master metode pembayaran tidak tersedia.'}</p>
              )}
            </div>

            {disburseForm.payment_method_kode === 'TRANSFER' ? (
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Rekening Bank Pengirim *</label>
                <select
                  className={inputClass}
                  value={disburseForm.bank_account_kode}
                  onChange={(e) => {
                    const bankKode = e.target.value;
                    setDisburseForm(p => ({
                      ...p,
                      bank_account_kode: bankKode,
                      sumber_dana_kode: findBankSumberDanaKode(bankKode),
                    }));
                  }}
                >
                  <option value="">-- Pilih Rekening Bank --</option>
                  {bankAccounts.filter(a => a.is_active !== 0).map(a => (
                    <option key={a.kode} value={a.kode}>{a.bank_nama} - {a.no_rekening} ({a.nama_rekening})</option>
                  ))}
                </select>
              </div>
            ) : disburseForm.payment_method_kode && getSumberDanaOptions(disburseForm.payment_method_kode).length > 0 && (
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Sumber Dana</label>
                <select
                  className={inputClass}
                  value={disburseForm.sumber_dana_kode}
                  onChange={(e) => setDisburseForm(p => ({ ...p, sumber_dana_kode: e.target.value }))}
                >
                  <option value="">-- Pilih Sumber Dana (Opsional / Default Kas) --</option>
                  {getSumberDanaOptions(disburseForm.payment_method_kode).map(s => (
                    <option key={s.kode} value={s.kode}>{s.nama} ({s.coa_kode})</option>
                  ))}
                </select>
              </div>
            )}
          </div>
        </fieldset>
      </Modal>

      {/* Modal Cetak Voucher */}
      <Modal isOpen={printOpen} onClose={() => setPrintOpen(false)} title="Cetak Bukti Kasbon" size="sm"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setPrintOpen(false)}>Batal</Button>
            <Button 
              variant="secondary"
              onClick={async () => {
                if (!printData) return;
                setPrinting(true);
                try { await previewKasbonVoucher(printData.kode); }
                catch (e) { toast(e?.message || 'Gagal preview', 'error'); }
                finally { setPrinting(false); }
              }} 
              disabled={printing}
            >
              Lihat PDF
            </Button>
            <Button 
              variant="primary"
              onClick={async () => {
                if (!printData) return;
                setPrinting(true);
                try {
                  await printKasbonVoucher(printData.kode);
                  toast('Mencetak voucher...', 'success');
                  setPrintOpen(false);
                  load();
                } catch (e) { toast(e?.message || 'Gagal cetak', 'error'); }
                finally { setPrinting(false); }
              }} 
              loading={printing} disabled={printing}
            >
              Cetak Resmi
            </Button>
          </div>
        }
      >
        <fieldset disabled={printing} className="border-none p-0 m-0 w-full">
          <div className="space-y-3">
            <p className="text-sm text-[var(--color-muted)] mb-2">Cetak bukti pengeluaran kas (voucher) untuk ditandatangani oleh peminjam.</p>
            <p className="text-xs text-[var(--color-muted)]">Identitas pencetak dicatat otomatis dari sesi login aktif.</p>
          </div>
        </fieldset>
      </Modal>

      {/* Modal Pelunasan Tunai */}
      <Modal isOpen={lunasOpen} onClose={() => setLunasOpen(false)} title="Pelunasan Kasbon (Tunai)" size="sm"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setLunasOpen(false)}>Batal</Button>
            <Button onClick={handlePelunasan} loading={saving}
              disabled={saving || !lunasForm.payment_method_kode || (lunasForm.payment_method_kode === 'TRANSFER' && !lunasForm.bank_account_kode)}
            >Terima Pembayaran</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-3">
          <p className="text-sm text-[var(--color-muted)] mb-2">Gunakan fitur ini hanya jika peminjam membayar tunai/transfer. Jika dipotong otomatis dari upah/gaji, sistem akan melakukannya secara otomatis pada modul payroll.</p>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Terima *</label>
            <input type="date" className={inputClass} value={lunasForm.tanggal} onChange={(e) => setLunasForm(p => ({ ...p, tanggal: e.target.value }))} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pembayaran *</label>
            <select className={inputClass} value={lunasForm.payment_method_kode} onChange={(e) => setLunasForm((p) => ({ ...p, payment_method_kode: e.target.value, bank_account_kode: '' }))}>
              <option value="">-- Pilih Metode --</option>
              {kasbonMethods.map(m => (
                <option key={m.kode} value={m.kode}>{m.label}</option>
              ))}
            </select>
            {kasbonMethods.length === 0 && (
              <p className="text-[11px] text-[var(--color-red)] mt-1">{masterError || 'Master metode pembayaran tidak tersedia.'}</p>
            )}
          </div>
          {(lunasForm.payment_method_kode === 'TRANSFER' || lunasForm.payment_method_kode === 'CASH_BANK') && (
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">
              Rekening Bank Sumber {lunasForm.payment_method_kode === 'TRANSFER' && '*'}
            </label>
            <select className={inputClass} value={lunasForm.bank_account_kode} onChange={(e) => setLunasForm((p) => ({ ...p, bank_account_kode: e.target.value }))}>
              <option value="">
                {lunasForm.payment_method_kode === 'TRANSFER'
                  ? '-- Pilih Rekening Bank --'
                  : '-- Opsional: Pilih Rekening Bank (kosong = Kas Utama) --'}
              </option>
              {bankAccounts.filter(a => a.is_active !== 0).map(a => <option key={a.kode} value={a.kode}>{a.bank_nama} - {a.no_rekening} ({a.nama_rekening})</option>)}
            </select>
          </div>
          )}
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Nominal (Rp) *</label>
            <input type="text" className={`${inputClass} font-mono-num`} value={formatInput(lunasForm.nominal)} onChange={(e) => {
              const rawVal = e.target.value.replace(/\D/g, '');
              setLunasForm(p => ({ ...p, nominal: rawVal }));
            }} />
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* Modal Create & Edit Draft */}
      <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title={editingKode ? `Edit Permohonan Kasbon (${editingKode})` : "Pengajuan Kasbon Baru"} size="md" closeOnBackdrop={false}
        footer={
          <div className="flex items-center gap-4 w-full justify-end">
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>Batal</Button>
            <Button onClick={handleSave} loading={saving}
              disabled={saving || !form.payment_method_kode || (form.payment_method_kode === 'TRANSFER' && !form.bank_account_kode)}
            >
              {editingKode ? 'Simpan Perubahan' : (form.is_direct_disburse ? 'Simpan & Langsung Cairkan' : 'Simpan Draf Permohonan')}
            </Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal *</label>
              <input type="date" className={inputClass} value={form.tanggal} onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))} />
            </div>
            <div className="col-span-2 sm:col-span-1">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Rencana Metode *</label>
              <select
                className={inputClass}
                value={form.payment_method_kode}
                onChange={(e) => {
                  const nextMethod = e.target.value;
                  setForm((p) => ({
                    ...p,
                    payment_method_kode: nextMethod,
                    bank_account_kode: '',
                    sumber_dana_kode: getDefaultSumberDana(nextMethod),
                  }));
                }}
              >
                <option value="">-- Pilih Metode --</option>
                {kasbonMethods.map(m => (
                  <option key={m.kode} value={m.kode}>{m.label}</option>
                ))}
              </select>
              {kasbonMethods.length === 0 && (
                <p className="text-[11px] text-[var(--color-red)] mt-1">{masterError || 'Master metode pembayaran tidak tersedia.'}</p>
              )}
            </div>
            {form.payment_method_kode === 'TRANSFER' ? (
            <div className="col-span-2">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Rekening Bank Sumber *</label>
              <select
                className={inputClass}
                value={form.bank_account_kode}
                onChange={(e) => {
                  const bankKode = e.target.value;
                  setForm((p) => ({
                    ...p,
                    bank_account_kode: bankKode,
                    sumber_dana_kode: findBankSumberDanaKode(bankKode),
                  }));
                }}
              >
                <option value="">-- Pilih Rekening Bank --</option>
                {bankAccounts.filter(a => a.is_active !== 0).map(a => <option key={a.kode} value={a.kode}>{a.bank_nama} - {a.no_rekening} ({a.nama_rekening})</option>)}
              </select>
            </div>
            ) : form.payment_method_kode && getSumberDanaOptions(form.payment_method_kode).length > 0 && (
            <div className="col-span-2">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Sumber Dana</label>
              <select
                className={inputClass}
                value={form.sumber_dana_kode}
                onChange={(e) => setForm((p) => ({ ...p, sumber_dana_kode: e.target.value }))}
              >
                <option value="">-- Pilih Sumber Dana (Opsional / Default Kas) --</option>
                {getSumberDanaOptions(form.payment_method_kode).map(s => <option key={s.kode} value={s.kode}>{s.nama} ({s.coa_kode})</option>)}
              </select>
            </div>
            )}
            <div className="col-span-2">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Nominal (Rp) *</label>
              <input type="text" className={`${inputClass} font-mono-num text-[var(--color-red)] font-bold`} value={formatInput(form.nominal)} onChange={(e) => {
                const rawVal = e.target.value.replace(/\D/g, '');
                setForm(p => ({ ...p, nominal: rawVal }));
              }} />
            </div>
          </div>
          
          <div className="border-t border-[var(--color-border)] pt-3 mt-1 grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tipe Peminjam</label>
              <select className={inputClass} value={form.target_type} onChange={(e) => setForm(p => ({ ...p, target_type: e.target.value, target_id: '' }))}>
                <option value="WORKER">Pekerja Lapangan (Tukang/Mandor)</option>
                <option value="EMPLOYEE">Karyawan Kantor (Staff)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Pilih Peminjam *</label>
              <select className={inputClass} value={form.target_id} onChange={(e) => setForm(p => ({ ...p, target_id: e.target.value }))}>
                <option value="">-- Pilih --</option>
                {form.target_type === 'WORKER' && workers.map(w => <option key={w.kode} value={w.kode}>{w.nama}</option>)}
                {form.target_type === 'EMPLOYEE' && employees.map(e => <option key={e.kode} value={e.kode}>{e.nama}</option>)}
              </select>
            </div>
            <div className="col-span-2">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan / Alasan</label>
              <input type="text" className={inputClass} value={form.keterangan} onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))} />
            </div>
          </div>

          {!editingKode && (
            <div className="pt-2 border-t border-[var(--color-border)]">
              <label className="flex items-center gap-2 cursor-pointer text-xs">
                <input 
                  type="checkbox" 
                  checked={form.is_direct_disburse} 
                  onChange={(e) => setForm(p => ({ ...p, is_direct_disburse: e.target.checked }))}
                  className="rounded border-[var(--color-border)] text-[var(--color-blue-dark)] focus:ring-[var(--color-blue-light)]"
                />
                <span className="font-medium text-[var(--color-text)]">Langsung Cairkan Uang & Posting ke GL (Bypass Antrean Draft)</span>
              </label>
            </div>
          )}
        </div>
        </fieldset>
      </Modal>
    </div>
  );
}
