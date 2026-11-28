import { formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
// [FULL FROZEN FILE]
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getAssets, createAsset, updateAsset, deleteAsset, getAssetCategories, getAssetSchedule, generateAssetSchedule, postAssetDepreciation } from '../api/asset';
import { getEmployees } from '../api/payroll';
import { getInventoryLocations } from '../api/inventory';
import { exportMasterDataPdf } from '../api/reports';
import { ASSET_STATUS, DEP_STATUS } from '../api/enums';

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

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

const STATUS_COLORS = {
  AKTIF:    'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  DISPOSED: 'bg-[var(--color-border)] text-[var(--color-muted)]',
  FULLY_DEPRECIATED: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
};

export default function AsetDaftarPage() {
  const { toast } = useToast();

  const [rows, setRows]           = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [editRow, setEditRow]     = useState(null);
  const [deleting, setDeleting]   = useState(null);

  const [schedModalOpen, setSchedModalOpen] = useState(false);
  const [selectedAsset, setSelectedAsset]   = useState(null);
  const [schedules, setSchedules]           = useState([]);
  const [schedLoading, setSchedLoading]     = useState(false);
  const [postingPeriode, setPostingPeriode] = useState('');

  const [employees, setEmployees] = useState([]);
  const [invLocations, setInvLocations] = useState([]);
  const [form, setForm] = useState({
    nama: '', kode: '', category_kode: '', tanggal_perolehan: '',
    nilai_perolehan: '', keterangan: '', umur_ekonomis: '',
    pic_employee_kode: '', inv_location_kode: '',
    nilai_residu: '', akumulasi_awal: '', nomor_seri: '', tanggal_awal: ''
  });

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([
      getAssets(),
      getAssetCategories(),
      getEmployees().catch(() => []),
      getInventoryLocations().catch(() => []),
    ])
      .then(([asets, cats, emps, invLocs]) => {
        setRows(Array.isArray(asets) ? asets : (asets.data || []));
        setCategories(Array.isArray(cats) ? cats : (cats.data || []));
        setEmployees(Array.isArray(emps) ? emps : (emps.data || []));
        setInvLocations(Array.isArray(invLocs) ? invLocs : (invLocs.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data aset', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const openAdd = () => {
    setEditRow(null);
    setForm({ 
      nama: '', kode: '', category_kode: '', tanggal_perolehan: '', 
      nilai_perolehan: '', keterangan: '', umur_ekonomis: '',
      pic_employee_kode: '', inv_location_kode: '',
      nilai_residu: '', akumulasi_awal: '', nomor_seri: '', tanggal_awal: ''
    });
    setModalOpen(true);
  };

  const openEdit = (row) => {
    setEditRow(row);
    setForm({
      nama: row.nama || '',
      kode: row.kode || '',
      category_kode: row.category_kode || '',
      tanggal_perolehan: row.tanggal_perolehan || '',
      nilai_perolehan: row.nilai_perolehan ? String(row.nilai_perolehan) : '',
      keterangan: row.keterangan || '',
      umur_ekonomis: row.umur_ekonomis ? String(row.umur_ekonomis) : '',
      pic_employee_kode: row.pic_employee_kode || '',
      inv_location_kode: row.inv_location_kode || '',
      nilai_residu: row.nilai_residu != null ? String(row.nilai_residu) : '',
      akumulasi_awal: row.akumulasi_awal != null ? String(row.akumulasi_awal) : '',
      nomor_seri: row.nomor_seri || '',
      tanggal_awal: row.tanggal_awal || '',
    });
    setModalOpen(true);
  };

  const handleSave = async () => {
    if (!form.nama || !form.category_kode || !form.tanggal_perolehan || !form.nilai_perolehan) {
      toast('Nama, kategori, tanggal perolehan, dan nilai wajib diisi', 'error');
      return;
    }
    if (parseFloat(form.nilai_perolehan) < 0) {
      toast('Nilai perolehan tidak boleh negatif', 'error');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        nama: form.nama,
        category_kode: form.category_kode || null,
        tanggal_perolehan: form.tanggal_perolehan,
        nilai_perolehan: parseFloat(form.nilai_perolehan),
        keterangan: form.keterangan,
        umur_ekonomis: form.umur_ekonomis ? parseInt(form.umur_ekonomis) : null,
        pic_employee_kode: form.pic_employee_kode || null,
        inv_location_kode: form.inv_location_kode || null,
        nilai_residu: form.nilai_residu ? parseFloat(form.nilai_residu) : 0,
        akumulasi_awal: form.akumulasi_awal ? parseFloat(form.akumulasi_awal) : 0,
        nomor_seri: form.nomor_seri || '',
        tanggal_awal: form.tanggal_awal || null,
      };
      if (editRow) {
        await updateAsset(editRow.kode, payload);
      } else {
        if (form.kode) payload.kode = form.kode;
        await createAsset(payload);
      }
      toast('Aset berhasil disimpan', 'success');
      setModalOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan aset', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDispose = async (row) => {
    if (!window.confirm(`Tandai aset "${row.nama}" sebagai Disposed?`)) return;
    setDeleting(row.kode);
    try {
      await deleteAsset(row.kode);
      toast('Aset berhasil ditandai Disposed', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal dispose aset', 'error');
    } finally {
      setDeleting(null);
    }
  };

  const openSchedule = async (row) => {
    setSelectedAsset(row);
    setSchedModalOpen(true);
    setSchedLoading(true);
    try {
      const data = await getAssetSchedule(row.kode);
      setSchedules(Array.isArray(data) ? data : (data.data || []));
    } catch (err) {
      toast('Gagal memuat jadwal: ' + err.message, 'error');
      setSchedules([]);
    } finally {
      setSchedLoading(false);
    }
  };

  const handleGenerateSchedule = async () => {
    if (!selectedAsset) return;
    setSchedLoading(true);
    try {
      await generateAssetSchedule(selectedAsset.kode, selectedAsset.umur_ekonomis || 4);
      toast('Jadwal berhasil dibuat', 'success');
      const data = await getAssetSchedule(selectedAsset.kode);
      setSchedules(Array.isArray(data) ? data : (data.data || []));
      load();
    } catch (err) {
      toast('Gagal membuat jadwal: ' + err.message, 'error');
    } finally {
      setSchedLoading(false);
    }
  };

  const handlePostDepreciation = async (periode) => {
    if (!selectedAsset) return;
    setPostingPeriode(periode);
    try {
      const res = await postAssetDepreciation(selectedAsset.kode, periode);
      toast(`Jurnal berhasil diposting (${res.no_dokumen || ''})`, 'success');
      const data = await getAssetSchedule(selectedAsset.kode);
      setSchedules(Array.isArray(data) ? data : (data.data || []));
      load();
    } catch (err) {
      toast('Gagal posting penyusutan: ' + err.message, 'error');
    } finally {
      setPostingPeriode('');
    }
  };

  const schedColumns = [
    { key: 'periode', label: 'Periode', width: '100px', render: (v) => <span className="font-mono-num text-xs font-semibold">{v}</span> },
    { key: 'nilai_buku_awal', label: 'Nilai Buku Awal', width: '140px', render: (v) => <span className="font-mono-num text-xs">{formatRp(v)}</span> },
    { key: 'beban_penyusutan', label: 'Beban Penyusutan', width: '140px', render: (v) => <span className="font-mono-num text-xs text-[var(--color-blue-dark)] font-medium">{formatRp(v)}</span> },
    { key: 'akumulasi', label: 'Akumulasi', width: '140px', render: (v) => <span className="font-mono-num text-xs">{formatRp(v)}</span> },
    { key: 'nilai_buku_akhir', label: 'Nilai Buku Akhir', width: '140px', render: (v) => <span className="font-mono-num text-xs">{formatRp(v)}</span> },
    {
      key: 'status', label: 'Status', width: '100px',
      render: (v) => {
        const s = (v || DEP_STATUS.PENDING).toUpperCase();
        const color = s === DEP_STATUS.POSTED ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' :
                      s === DEP_STATUS.VOID ? 'bg-[var(--color-border)] text-[var(--color-muted)]' :
                      'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]';
        return <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${color}`}>{s}</span>;
      }
    },
    { key: 'journal_kode', label: 'No. Jurnal', width: '130px', render: (v) => <span className="font-mono-num text-xs">{v || '-'}</span> },
    {
      key: '_actions', label: '', width: '90px',
      render: (_, row) => (
        <div>
          {row.status === DEP_STATUS.PENDING && selectedAsset?.status !== ASSET_STATUS.DISPOSED && (
            <Button size="sm" variant="ghost"
              onClick={() => handlePostDepreciation(row.periode)}
              loading={postingPeriode === row.periode}
              className="text-[var(--color-blue)] hover:text-[var(--color-blue-dark)] font-semibold">
              Posting
            </Button>
          )}
        </div>
      )
    }
  ];

  const columns = [
    { key: 'kode',  label: 'Kode', width: '110px', render: (v) => <span className="font-mono-num text-xs">{v || '-'}</span> },
    { key: 'nama',  label: 'Nama Aset' },
    { key: 'category_nama', label: 'Kategori', width: '150px', render: (v, row) => v || row.category_kode || '-' },
    { key: 'tanggal_perolehan', label: 'Tgl Perolehan', width: '120px', render: (v) => formatDate(v) },
    {
      key: 'nilai_perolehan', label: 'Nilai Perolehan', width: '150px',
      render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
    },
    {
      key: 'nilai_buku', label: 'Nilai Buku', width: '140px',
      render: (v) => <span className="font-mono-num">{v != null ? formatRp(v) : '-'}</span>,
    },
    {
      key: 'status', label: 'Status', width: '110px',
      render: (v) => {
        const s = v || ASSET_STATUS.AKTIF;
        return (
          <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[s] || 'bg-[var(--color-border)] text-[var(--color-muted)]'}`}>
            {s}
          </span>
        );
      },
    },
    {
      key: 'is_active', label: 'Aktif', width: '80px',
      render: (v) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${v ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' : 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]'}`}>
          {v ? 'YA' : 'TIDAK'}
        </span>
      )
    },
    { key: 'version', label: 'Ver.', width: '70px', render: (v) => <span className="font-mono-num text-xs text-[var(--color-muted)]">v{v || 1}</span> },
    {
      key: '_actions', label: '', width: '180px',
      render: (_, row) => (
        <div className="flex gap-1 items-center">
          <Button size="sm" variant="ghost" onClick={() => openSchedule(row)} className="text-[var(--color-blue)] font-medium">Jadwal</Button>
          {row.status !== ASSET_STATUS.DISPOSED && (
            <>
              <Button size="sm" variant="ghost" onClick={() => openEdit(row)}>Edit</Button>
              <Button size="sm" variant="ghost" onClick={() => handleDispose(row)} loading={deleting === row.kode}
                className="text-[var(--color-amber)] hover:text-[var(--color-amber-dark)]">Dispose</Button>
            </>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Daftar Aset Tetap</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Registrasi & nilai buku aset — AST-01</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={async () => {
            try {
              await exportMasterDataPdf('fixed-asset');
            } catch (err) {
              toast(err?.message || 'Gagal mengekspor PDF', 'error');
            }
          }}>📄 Ekspor Aset</Button>
          <Button onClick={openAdd}>+ Aset Baru</Button>
        </div>
      </div>

      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Pengingat SOP Aset Tetap:</span> Pencatatan di daftar Aset Tetap belum otomatis menjurnal perolehan ke Buku Besar (GL); pastikan jurnal/faktur perolehan aset sudah dibukukan dengan nominal yang sama.
      </div>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada data aset tetap." />
      </Card>

      {/* Modal Tambah / Edit */}
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)}
        title={editRow ? 'Edit Aset' : 'Registrasi Aset Baru'} size="md" closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="space-y-3 border-none p-0 m-0 w-full">
          {!editRow && (
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Kode (opsional)</label>
              <input type="text" className={inputClass} value={form.kode} placeholder="[Otomatis]"
                onChange={(e) => setForm((p) => ({ ...p, kode: e.target.value }))} />
            </div>
          )}
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Nama Aset *</label>
            <input type="text" className={inputClass} value={form.nama}
              onChange={(e) => setForm((p) => ({ ...p, nama: e.target.value }))} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Kategori *</label>
            <select className={inputClass} value={form.category_kode}
              onChange={(e) => setForm((p) => ({ ...p, category_kode: e.target.value }))}>
              <option value="">-- Pilih Kategori --</option>
              {categories.map((c) => (
                <option key={c.kode} value={c.kode}>{c.nama}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Perolehan *</label>
              <input type="date" className={inputClass} value={form.tanggal_perolehan}
                onChange={(e) => setForm((p) => ({ ...p, tanggal_perolehan: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Nilai Perolehan (Rp) *</label>
              <CurrencyInput  min="0" step="any" className={`${inputClass} font-mono-num`}
                value={form.nilai_perolehan} placeholder="0"
                onChange={(e) => setForm((p) => ({ ...p, nilai_perolehan: e.target.value }))} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Nilai Residu (Rp)</label>
              <CurrencyInput  min="0" step="any" className={`${inputClass} font-mono-num`}
                value={form.nilai_residu} placeholder="0"
                onChange={(e) => setForm((p) => ({ ...p, nilai_residu: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Akumulasi Awal (Rp)</label>
              <CurrencyInput  min="0" step="any" className={`${inputClass} font-mono-num`}
                value={form.akumulasi_awal} placeholder="0"
                onChange={(e) => setForm((p) => ({ ...p, akumulasi_awal: e.target.value }))} />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Nomor Seri</label>
              <input type="text" className={inputClass} value={form.nomor_seri}
                onChange={(e) => setForm((p) => ({ ...p, nomor_seri: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tgl Pemakaian</label>
              <input type="date" className={inputClass} value={form.tanggal_awal}
                onChange={(e) => setForm((p) => ({ ...p, tanggal_awal: e.target.value }))} />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Umur Ekonomis (thn)</label>
              <CurrencyInput  min="0" className={inputClass} value={form.umur_ekonomis}
                onChange={(e) => setForm((p) => ({ ...p, umur_ekonomis: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">PIC / Penanggung Jawab</label>
              <select className={inputClass} value={form.pic_employee_kode}
                onChange={(e) => setForm((p) => ({ ...p, pic_employee_kode: e.target.value }))}>
                <option value="">-- Pilih Karyawan --</option>
                {employees.map((e) => (
                  <option key={e.kode} value={e.kode}>{e.nama}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Lokasi (Warehouse)</label>
              <select className={inputClass} value={form.inv_location_kode}
                onChange={(e) => setForm((p) => ({ ...p, inv_location_kode: e.target.value }))}>
                <option value="">-- Pilih Lokasi --</option>
                {invLocations.map((c) => (
                  <option key={c.kode} value={c.kode}>{c.nama}</option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan</label>
            <input type="text" className={inputClass} value={form.keterangan}
              onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
          </div>
        </fieldset>
      </Modal>

      <Modal isOpen={schedModalOpen} onClose={() => setSchedModalOpen(false)} title={`Jadwal Penyusutan Aset: ${selectedAsset?.nama || ''} (${selectedAsset?.kode || ''})`} width="max-w-5xl">
        <div className="space-y-4">
          <div className="grid grid-cols-4 gap-4 bg-[var(--color-border-light)] p-3 rounded-md text-xs">
            <div>
              <div className="text-[var(--color-muted)]">Nilai Perolehan</div>
              <div className="font-mono-num font-semibold text-sm">{formatRp(selectedAsset?.nilai_perolehan)}</div>
            </div>
            <div>
              <div className="text-[var(--color-muted)]">Akumulasi Awal</div>
              <div className="font-mono-num font-semibold text-sm">{formatRp(selectedAsset?.akumulasi_awal)}</div>
            </div>
            <div>
              <div className="text-[var(--color-muted)]">Total Akumulasi</div>
              <div className="font-mono-num font-semibold text-sm">{formatRp(selectedAsset?.akumulasi_total)}</div>
            </div>
            <div>
              <div className="text-[var(--color-muted)]">Nilai Buku Saat Ini</div>
              <div className="font-mono-num font-semibold text-sm text-[var(--color-blue-dark)]">{formatRp(selectedAsset?.nilai_buku)}</div>
            </div>
          </div>
          <div className="flex justify-between items-center">
            <div className="text-xs text-[var(--color-muted)]">
              Daftar periode depresiasi (PSAK 16 - Garis Lurus / Saldo Menurun).
            </div>
            {selectedAsset?.status !== ASSET_STATUS.DISPOSED && (
              <Button size="sm" onClick={handleGenerateSchedule} loading={schedLoading} className="bg-[var(--color-blue)] text-white hover:bg-[var(--color-blue-dark)]">
                Generate / Reset Jadwal ({selectedAsset?.umur_ekonomis || 1} Thn)
              </Button>
            )}
          </div>
          <DataTable columns={schedColumns} data={schedules} loading={schedLoading} emptyText="Belum ada jadwal penyusutan untuk aset ini. Klik tombol Generate / Reset Jadwal di atas." />
        </div>
      </Modal>
    </div>
  );
}
