import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getAssetCategories, createAssetCategory, updateAssetCategory, deleteAssetCategory } from '../api/asset';
import { getCoaList } from '../api/coa';

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

const METODE_OPTIONS = ['GARIS_LURUS', 'SALDO_MENURUN'];

export default function AsetKategoriPage() {
  const { toast } = useToast();

  const [rows, setRows]           = useState([]);
  const [coaList, setCoaList]     = useState([]);
  const [loading, setLoading]     = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [editRow, setEditRow]     = useState(null);
  const [deleting, setDeleting]   = useState(null);

  const [form, setForm] = useState({
    nama: '', metode_depresiasi: 'GARIS_LURUS',
    coa_aset: '', coa_akumulasi: '', coa_beban: '',
  });

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([getAssetCategories(), getCoaList({ include_inactive: false }).catch(() => [])])
      .then(([r, coas]) => {
        setRows(Array.isArray(r) ? r : (r.data || []));
        setCoaList(Array.isArray(coas) ? coas.filter((c) => c.is_leaf === 1) : []);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat kategori aset', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const openAdd = () => {
    setEditRow(null);
    setForm({ nama: '', metode_depresiasi: 'GARIS_LURUS', coa_aset: '', coa_akumulasi: '', coa_beban: '' });
    setModalOpen(true);
  };

  const openEdit = (row) => {
    setEditRow(row);
    setForm({
      nama: row.nama || '',
      metode_depresiasi: row.metode_depresiasi || 'GARIS_LURUS',
      coa_aset: row.coa_aset || '',
      coa_akumulasi: row.coa_akumulasi || '',
      coa_beban: row.coa_beban || '',
    });
    setModalOpen(true);
  };

  const handleSave = async () => {
    if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }
    setSaving(true);
    try {
      const payload = {
        nama: form.nama,
        metode_depresiasi: form.metode_depresiasi,
        coa_aset: form.coa_aset || null,
        coa_akumulasi: form.coa_akumulasi || null,
        coa_beban: form.coa_beban || null,
      };
      if (editRow) {
        await updateAssetCategory(editRow.kode, payload);
      } else {
        await createAssetCategory(payload);
      }
      toast('Kategori aset berhasil disimpan', 'success');
      setModalOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (row) => {
    if (!window.confirm(`Hapus kategori "${row.nama}"?`)) return;
    setDeleting(row.kode);
    try {
      await deleteAssetCategory(row.kode);
      toast('Kategori berhasil dihapus', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus', 'error');
    } finally {
      setDeleting(null);
    }
  };

  const columns = [
    { key: 'nama', label: 'Nama Kategori' },
    { key: 'metode_depresiasi', label: 'Metode', width: '150px', render: (v) => v?.replace('_', ' ') || '-' },
    { key: 'coa_aset',      label: 'COA Aset', width: '120px', render: (v) => <span className="font-mono-num text-xs">{v || '-'}</span> },
    { key: 'coa_akumulasi', label: 'COA Akum.',  width: '120px', render: (v) => <span className="font-mono-num text-xs">{v || '-'}</span> },
    { key: 'coa_beban',     label: 'COA Beban',  width: '120px', render: (v) => <span className="font-mono-num text-xs">{v || '-'}</span> },
    {
      key: '_actions', label: '', width: '100px',
      render: (_, row) => (
        <div className="flex gap-1">
          <Button size="sm" variant="ghost" onClick={() => openEdit(row)}>Edit</Button>
          <Button size="sm" variant="ghost" onClick={() => handleDelete(row)} loading={deleting === row.kode}
            className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">Hapus</Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Kategori Aset Tetap</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Konfigurasi jenis & metode depresiasi — AST-02</p>
        </div>
        <Button onClick={openAdd}>+ Kategori Baru</Button>
      </div>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada kategori aset." />
      </Card>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)}
        title={editRow ? 'Edit Kategori Aset' : 'Kategori Aset Baru'} size="md" closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-3">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Nama Kategori *</label>
            <input type="text" className={inputClass} value={form.nama}
              onChange={(e) => setForm((p) => ({ ...p, nama: e.target.value }))} />
          </div>
          <div className="grid grid-cols-1 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Depresiasi</label>
              <select className={inputClass} value={form.metode_depresiasi}
                onChange={(e) => setForm((p) => ({ ...p, metode_depresiasi: e.target.value }))}>
                {METODE_OPTIONS.map((m) => <option key={m} value={m}>{m.replace('_', ' ')}</option>)}
              </select>
            </div>
          </div>
          <div className="text-xs text-[var(--color-muted)] font-medium pt-1">Mapping Akun COA</div>
          <div className="space-y-3">
            {[
              { field: 'coa_aset', label: 'COA Aset Tetap', hint: 'Akun neraca aset' },
              { field: 'coa_akumulasi', label: 'COA Akumulasi Penyusutan', hint: 'Akun kontra-aset' },
              { field: 'coa_beban', label: 'COA Beban Depresiasi', hint: 'Akun beban laba rugi' }
            ].map(({ field, label, hint }) => (
              <div key={field}>
                <div className="flex justify-between items-center mb-1">
                  <label className="block text-xs text-[var(--color-muted)]">{label}</label>
                  <span className="text-[10px] text-[var(--color-muted)]">{hint}</span>
                </div>
                <select
                  className={inputClass}
                  value={form[field]}
                  onChange={(e) => setForm((p) => ({ ...p, [field]: e.target.value }))}
                >
                  <option value="">-- Pilih Akun COA --</option>
                  {form[field] && !coaList.some((c) => c.kode === form[field]) && (
                    <option value={form[field]}>{form[field]} (Kode Tersimpan)</option>
                  )}
                  {coaList.map((c) => (
                    <option key={c.kode} value={c.kode}>
                      {c.kode_display || c.kode} — {c.nama} {c.category_nama ? `(${c.category_nama})` : ''}
                    </option>
                  ))}
                </select>

              </div>
            ))}
          </div>
        </div>
        </fieldset>
      </Modal>
    </div>
  );
}
