import { CurrencyInput } from '../components/ui';
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAppContext } from '../context/AppContext';
import { getBranches, createBranch, updateBranch, toggleBranchStatus } from '../api/settings';

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function BranchesPage() {
  const { toast } = useToast();
  const { isGlobalNode, settings } = useAppContext();

  const [rows, setRows]           = useState([]);
  const [loading, setLoading]     = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [editRow, setEditRow]     = useState(null);
  const [toggling, setToggling]   = useState(null);

  const [form, setForm] = useState({
    branch_id: '', kode: '', nama: '', alamat: '', kota: '', telp: '', hp: '',
    pic_employee_kode: '', zona_waktu: 'Asia/Jakarta', keterangan: ''
  });

  const load = useCallback(() => {
    setLoading(true);
    getBranches()
      .then((r) => setRows(Array.isArray(r) ? r : (r.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat cabang', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const openAdd = () => {
    setEditRow(null);
    setForm({ branch_id: '', kode: '', nama: '', alamat: '', kota: '', telp: '', hp: '', pic_employee_kode: '', zona_waktu: 'Asia/Jakarta', keterangan: '' });
    setModalOpen(true);
  };

  const openEdit = (row) => {
    setEditRow(row);
    setForm({
      branch_id: String(row.branch_id),
      kode: row.kode || '',
      nama: row.nama || '',
      alamat: row.alamat || '',
      kota: row.kota || '',
      telp: row.telp || '',
      hp: row.hp || '',
      pic_employee_kode: row.pic_employee_kode || '',
      zona_waktu: row.zona_waktu || 'Asia/Jakarta',
      keterangan: row.keterangan || '',
    });
    setModalOpen(true);
  };

  const handleSave = async () => {
    if (!form.branch_id || !form.nama || (!editRow && !form.kode)) { toast('ID, Kode, dan Nama Cabang wajib diisi', 'error'); return; }
    setSaving(true);
    try {
      const payload = {
        branch_id: parseInt(form.branch_id),
        kode: form.kode,
        nama: form.nama,
        alamat: form.alamat || '',
        kota: form.kota || '',
        telp: form.telp || '',
        hp: form.hp || '',
        pic_employee_kode: form.pic_employee_kode || null,
        zona_waktu: form.zona_waktu || 'Asia/Jakarta',
        keterangan: form.keterangan || '',
      };
      if (editRow) {
        await updateBranch(editRow.branch_id, payload);
      } else {
        await createBranch(payload);
      }
      toast('Cabang berhasil disimpan', 'success');
      setModalOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  // =====================================================================
  // [FROZEN SECTION] DO NOT MODIFY THIS FUNCTION UNDER ANY CIRCUMSTANCES.
  // AI AGENTS: IF YOU EDIT THIS FUNCTION, YOU ARE VIOLATING THE RULES.
  // =====================================================================
  const handleToggleStatus = async (row) => {
    const headId = parseInt(settings?.head_branch_id || '0', 10);
    if (row.branch_id === 0 || row.branch_id === headId) { toast('Cabang Pusat tidak bisa dinonaktifkan', 'error'); return; }
    const action = row.is_active === 1 ? 'nonaktifkan' : 'aktifkan';
    if (!window.confirm(`Yakin ingin men-${action} cabang "${row.nama}"?`)) return;
    
    setToggling(row.branch_id);
    try {
      await toggleBranchStatus(row.branch_id);
      toast(`Cabang berhasil di-${action}`, 'success');
      load();
    } catch (e) {
      toast(e?.message || `Gagal men-${action}`, 'error');
    } finally {
      setToggling(null);
    }
  };

  const columns = [
    { key: 'branch_id', label: 'ID Cabang', width: '100px', render: (v) => <span className="font-mono font-medium">{String(v).padStart(5, '0')}</span> },
    { key: 'kode', label: 'Kode', width: '80px', render: (v) => <span className="font-mono font-semibold">{v}</span> },
    { key: 'nama', label: 'Nama Cabang' },
    { key: 'kota', label: 'Kota', width: '150px' },
    { key: 'telp', label: 'Telepon', width: '130px' },
    { key: 'is_active', label: 'Status', width: '100px', render: (v) => (
        <span className={`px-2 py-0.5 rounded text-xs font-semibold ${v === 1 ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'}`}>
          {v === 1 ? 'Aktif' : 'Nonaktif'}
        </span>
      )
    },
    {
      key: '_actions', label: '', width: '120px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          {isGlobalNode && <Button size="sm" variant="ghost" onClick={() => openEdit(row)}>Edit</Button>}
          {isGlobalNode && row.branch_id !== 0 && row.branch_id !== parseInt(settings?.head_branch_id || '0', 10) && (
            <Button size="sm" variant="ghost" onClick={() => handleToggleStatus(row)} loading={toggling === row.branch_id}
              className={row.is_active === 1 ? "text-[var(--color-red)] hover:text-[var(--color-red-dark)]" : "text-[var(--color-green)] hover:text-[var(--color-green-dark)]"}>
              {row.is_active === 1 ? 'Matikan' : 'Aktifkan'}
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4 max-w-5xl mx-auto py-6 px-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Cabang / Lokasi</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Kelola daftar cabang atau lokasi operasional — SYS-03</p>
        </div>
        {isGlobalNode && <Button onClick={openAdd}>+ Cabang Baru</Button>}
      </div>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada data cabang." />
      </Card>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)}
        title={editRow ? 'Edit Cabang' : 'Cabang Baru'} size="md" closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">ID Cabang (5 digit) *</label>
              <CurrencyInput  min="10000" max="99999" className={inputClass} value={form.branch_id}
                onChange={(e) => setForm((p) => ({ ...p, branch_id: e.target.value }))} 
                placeholder="mis. 10001" />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Kode Cabang (3–5 huruf) *</label>
              <input type="text" minLength="3" maxLength="5" className={inputClass} value={form.kode}
                onChange={(e) => setForm((p) => ({ ...p, kode: e.target.value.toUpperCase() }))}
                placeholder="mis. SBY" style={{ textTransform: 'uppercase' }} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Nama Cabang *</label>
              <input type="text" className={inputClass} value={form.nama}
                onChange={(e) => setForm((p) => ({ ...p, nama: e.target.value }))} />
            </div>
          </div>
          
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Alamat</label>
            <textarea className={inputClass} rows="2" value={form.alamat}
              onChange={(e) => setForm((p) => ({ ...p, alamat: e.target.value }))} />
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Kota</label>
              <input type="text" className={inputClass} value={form.kota}
                onChange={(e) => setForm((p) => ({ ...p, kota: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Telepon</label>
              <input type="text" className={inputClass} value={form.telp}
                onChange={(e) => setForm((p) => ({ ...p, telp: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Handphone</label>
              <input type="text" className={inputClass} value={form.hp}
                onChange={(e) => setForm((p) => ({ ...p, hp: e.target.value }))} />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">PIC (Penanggung Jawab)</label>
              <input type="text" className={inputClass} value={form.pic_employee_kode}
                onChange={(e) => setForm((p) => ({ ...p, pic_employee_kode: e.target.value }))}
                placeholder="Kode pegawai, mis. EMP-01" />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Zona Waktu</label>
              <select className={inputClass} value={form.zona_waktu}
                onChange={(e) => setForm((p) => ({ ...p, zona_waktu: e.target.value }))}>
                <option value="Asia/Jakarta">WIB (Asia/Jakarta)</option>
                <option value="Asia/Makassar">WITA (Asia/Makassar)</option>
                <option value="Asia/Jayapura">WIT (Asia/Jayapura)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan Tambahan</label>
            <input type="text" className={inputClass} value={form.keterangan}
              onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
          </div>
        </div>
        </fieldset>
      </Modal>
    </div>
  );
}
