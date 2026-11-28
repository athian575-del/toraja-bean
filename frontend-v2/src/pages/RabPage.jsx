import { formatRp } from '../utils/format';
// import { CurrencyInput } from '../components/ui'; // ARCHIVED: unused
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getRabProjects,
  createRabProject,
  updateRabProject,
  deleteRabProject,
  getRabVersions,
  createRabVersion,
  approveRabVersion,
  previewRabPdf,
  printRabPdf,
} from '../api/rab';
import { getProjects } from '../api/project';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

// ── Detail Drawer (Daftar Versi RAB satu proyek) ─────────────────────
function RabDetailDrawer({ project, onClose }) {
  const { toast } = useToast();
  const [versions, setVersions] = useState([]);
  const [loading, setLoading]   = useState(true);
  const [addOpen, setAddOpen]   = useState(false);
  const [saving, setSaving]     = useState(false);
  const [form, setForm] = useState({ label: '', catatan: '' });

  // Approval State
  const [approveTarget, setApproveTarget] = useState(null);
  const [approveCatatan, setApproveCatatan] = useState('');
  const [approving, setApproving]         = useState(false);

  // Print State
  const [printOpen, setPrintOpen] = useState(false);
  const [printData, setPrintData] = useState(null);
  // const [isPrinting, setIsPrinting] = useState(false); // ARCHIVED: unused (digantikan documentAction)
  const [documentAction, setDocumentAction] = useState(null);

  const load = useCallback(() => {
    setLoading(true);
    getRabVersions(project.kode)
      .then((r) => setVersions(Array.isArray(r) ? r : (r.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat versi RAB', 'error'))
      .finally(() => setLoading(false));
  }, [project.kode, toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const handleAddVersion = async () => {
    if (!form.label) {
      toast('Label versi wajib diisi', 'error'); return;
    }
    setSaving(true);
    try {
      await createRabVersion(project.kode, {
        label: form.label,
        catatan: form.catatan,
      });
      toast('Versi RAB ditambahkan', 'success');
      setAddOpen(false);
      setForm({ label: '', catatan: '' });
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async () => {
    if (!approveTarget?.kode) return;
    setApproving(true);
    try {
      await approveRabVersion(approveTarget.kode, { catatan: approveCatatan || null });
      toast(`Versi RAB ${approveTarget.kode} berhasil disetujui (APPROVED)`, 'success');
      setApproveTarget(null);
      setApproveCatatan('');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyetujui versi RAB', 'error');
    } finally {
      setApproving(false);
    }
  };

  const handlePrintClick = (row) => {
    setPrintData(row);
    setPrintOpen(true);
  };

  const handleDocument = async (kind) => {
    if (!printData?.kode) return;
    // setIsPrinting(true);
    setDocumentAction(kind);
    try {
      if (kind === 'preview') await previewRabPdf(printData.kode);
      else await printRabPdf(printData.kode);
      toast(kind === 'preview' ? 'Preview berhasil diunduh' : 'Dokumen berhasil dicetak', 'success');
      if (kind === 'print') setPrintOpen(false);
    } catch (error) {
      toast(error?.message || 'Gagal memproses dokumen PDF', 'error');
    } finally {
      // setIsPrinting(false);
      setDocumentAction(null);
    }
  };

  const columns = [
    { key: 'kode', label: 'Kode Versi', width: '130px', render: (v) => <span className="font-mono-num text-xs">{v}</span> },
    { key: 'nomor_versi', label: 'No', width: '50px', render: (v) => <span className="font-mono-num">{v}</span> },
    { key: 'label', label: 'Label', render: (v, row) => <div><div className="font-medium">{v}</div><div className="text-[10px] text-[var(--color-muted)]">{row.catatan || '-'}</div></div> },
    {
      key: 'status', label: 'Status', width: '100px',
      render: (v) => (
        <span className={`px-2 py-0.5 rounded text-xs font-bold ${v === 'APPROVED' ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/30' : 'bg-[var(--color-border)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}>
          {v}
        </span>
      ),
    },
    { key: 'total_rab', label: 'Total RAB', width: '140px', render: (v) => <span className="font-mono-num font-bold text-[var(--color-primary)]">{formatRp(v ? v / 100 : 0)}</span> },
    {
      key: '_actions', label: '', width: '160px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          {row.status === 'DRAFT' && (
            <Button size="sm" variant="secondary" className="text-xs border-[var(--color-green-light)] text-[var(--color-green-dark)] hover:bg-[var(--color-green-light)]"
              onClick={() => { setApproveTarget(row); setApproveCatatan(''); }}
            >
              Setujui
            </Button>
          )}
          {row.status === 'APPROVED' && (
            <Button size="sm" variant="ghost" onClick={() => handlePrintClick(row)}>
              🖨️ Cetak
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <Button size="sm" variant="ghost" onClick={onClose} className="mb-1">← Kembali</Button>
          <h3 className="text-lg font-bold">{project.nama || project.nama_proyek}</h3>
          <p className="text-xs text-[var(--color-muted)]">
            <span className="font-mono-num font-medium">{project.kode}</span>
            {project.cost_center ? ` • Proyek: ${project.cost_center} (${project.cost_center_nama || ''})` : ' • Dokumen Simulasi (Tanpa Proyek)'}
            {project.customer_nama ? ` • Klien: ${project.customer_nama}` : ''}
          </p>
        </div>
        <div className="text-right">
          <Button size="sm" onClick={() => setAddOpen(true)} className="mt-1">+ Versi RAB Baru</Button>
        </div>
      </div>

      <Card padding="sm">
        <DataTable columns={columns} data={versions} loading={loading} emptyText="Belum ada versi RAB untuk proyek ini." />
      </Card>

      <Modal isOpen={addOpen} onClose={() => setAddOpen(false)} title="Tambah Versi RAB" size="sm" closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setAddOpen(false)}>Batal</Button>
            <Button onClick={handleAddVersion} loading={saving} disabled={saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-3">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Label Versi *</label>
            <input type="text" className={inputClass} value={form.label} placeholder="Contoh: Estimasi Awal, Revisi 1"
              onChange={(e) => setForm((p) => ({ ...p, label: e.target.value }))} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Catatan</label>
            <textarea className={`${inputClass} min-h-[60px] resize-none`} value={form.catatan} placeholder="Opsional"
              onChange={(e) => setForm((p) => ({ ...p, catatan: e.target.value }))} />
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* Modal Cetak RAB */}
      <Modal isOpen={printOpen} onClose={() => setPrintOpen(false)} title="Cetak Dokumen RAB" size="sm">
        <div className="space-y-4">
          <div className="bg-black/5 dark:bg-white/5 p-4 rounded-lg border border-[var(--color-border)]/50">
            <div className="text-xs text-[var(--color-muted)] uppercase tracking-wider mb-1 font-bold">Dokumen</div>
            <div className="font-medium text-sm">RAB - {printData?.label}</div>
            <div className="font-mono-num text-xs mt-1 text-[var(--color-muted)]">{printData?.kode}</div>
          </div>
          
          <p className="text-sm text-[var(--color-muted)]">
            Cetak dokumen resmi untuk RAB ini? Identitas pencetak dicatat otomatis dari sesi login aktif.
          </p>
          
          <div className="flex gap-2 justify-end mt-4 pt-4 border-t border-[var(--color-border)]">
            <Button variant="secondary" onClick={() => handleDocument('preview')} loading={documentAction === 'preview'}>Preview PDF</Button>
            <Button onClick={() => handleDocument('print')} loading={documentAction === 'print'}>Cetak Resmi</Button>
          </div>
        </div>
      </Modal>

      {/* Modal Approve RAB */}
      <Modal isOpen={!!approveTarget} onClose={() => { if (!approving) setApproveTarget(null); }} title="Persetujuan Versi RAB" size="sm">
        <div className="space-y-4">
          <div className="bg-black/5 dark:bg-white/5 p-4 rounded-lg border border-[var(--color-border)]/50">
            <div className="text-xs text-[var(--color-muted)] uppercase tracking-wider mb-1 font-bold">Versi RAB</div>
            <div className="font-medium text-sm">{approveTarget?.label} ({approveTarget?.kode})</div>
            <div className="font-mono-num text-xs mt-1 text-[var(--color-primary)] font-bold">
              Total: {formatRp(approveTarget?.total_rab ? approveTarget.total_rab / 100 : 0)}
            </div>
          </div>
          <p className="text-sm text-[var(--color-text)]">
            Persetujuan (Approve) akan mengunci seluruh rincian komponen RAB ini secara permanen sebagai baseline resmi proyek. Anda yakin?
          </p>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Catatan Persetujuan (Opsional)</label>
            <input
              type="text"
              className={inputClass}
              value={approveCatatan}
              placeholder="Misal: Disetujui oleh Direksi / Owner"
              onChange={(e) => setApproveCatatan(e.target.value)}
            />
          </div>
          <div className="flex gap-2 justify-end mt-4 pt-4 border-t border-[var(--color-border)]">
            <Button variant="secondary" onClick={() => setApproveTarget(null)} disabled={approving}>Batal</Button>
            <Button onClick={handleApprove} loading={approving} disabled={approving}>Ya, Setujui RAB</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════
//  MAIN PAGE
// ═══════════════════════════════════════════════════════════════════
export default function RabPage() {
  const { toast } = useToast();
  const [rows, setRows]           = useState([]);
  const [loading, setLoading]     = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [editRow, setEditRow]     = useState(null);
  const [deleting, setDeleting]   = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [projectsList, setProjectsList]       = useState([]);
  const [form, setForm] = useState({
    nama: '',
    kode: '',
    cost_center: '',
    tipe_bangunan: '',
    alamat: '',
    keterangan: '',
  });

  const load = useCallback(() => {
    setLoading(true);
    getRabProjects()
      .then((r) => setRows(Array.isArray(r) ? r : (r.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat RAB', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    getProjects()
      .then((data) => setProjectsList(Array.isArray(data) ? data : (data?.data || [])))
      .catch(() => {});
    return () => window.clearTimeout(timer);
  }, [load]);

  const openAdd = () => {
    setEditRow(null);
    setForm({
      nama: '',
      kode: '',
      cost_center: '',
      tipe_bangunan: '',
      alamat: '',
      keterangan: '',
    });
    setModalOpen(true);
  };

  const openEdit = (row) => {
    setEditRow(row);
    setForm({
      nama: row.nama || row.nama_proyek || '',
      kode: row.kode || '',
      cost_center: row.cost_center || '',
      tipe_bangunan: row.tipe_bangunan || '',
      alamat: row.alamat || '',
      keterangan: row.keterangan || '',
    });
    setModalOpen(true);
  };

  const handleSave = async () => {
    const namaRAB = form.nama?.trim();
    if (!namaRAB) {
      toast('Nama dokumen RAB wajib diisi', 'error');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        nama_proyek: namaRAB,
        cost_center: form.cost_center ? form.cost_center.trim() : null,
        tipe_bangunan: form.tipe_bangunan ? form.tipe_bangunan.trim() : null,
        alamat: form.alamat ? form.alamat.trim() : null,
        keterangan: form.keterangan ? form.keterangan.trim() : null,
      };
      if (editRow) {
        await updateRabProject(editRow.kode, payload);
      } else {
        if (form.kode?.trim()) payload.kode = form.kode.trim();
        await createRabProject(payload);
      }
      toast('Dokumen RAB berhasil disimpan', 'success');
      setModalOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (row) => {
    const displayName = row.nama || row.nama_proyek || row.kode;
    if (!window.confirm(`Hapus dokumen RAB "${displayName}"?`)) return;
    setDeleting(row.kode);
    try {
      await deleteRabProject(row.kode);
      toast('Dokumen RAB berhasil dihapus', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus', 'error');
    } finally {
      setDeleting(null);
    }
  };

  if (selectedProject) {
    return <RabDetailDrawer project={selectedProject} onClose={() => { setSelectedProject(null); load(); }} />;
  }

  const columns = [
    {
      key: 'kode',
      label: 'Kode RAB',
      width: '130px',
      render: (v) => <span className="font-mono-num text-xs font-semibold text-[var(--color-primary)]">{v || '-'}</span>,
    },
    {
      key: 'nama',
      label: 'Nama Dokumen RAB',
      render: (v, row) => (
        <div>
          <button
            className="text-[var(--color-blue)] hover:underline font-medium text-left text-sm"
            onClick={() => setSelectedProject(row)}
          >
            {v || row.nama_proyek}
          </button>
          {row.tipe_bangunan && (
            <div className="text-[11px] text-[var(--color-muted)]">{row.tipe_bangunan}</div>
          )}
        </div>
      ),
    },
    {
      key: 'cost_center',
      label: 'Proyek / Cost Center',
      width: '230px',
      render: (v, row) => {
        if (!v) {
          return (
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-amber-50 text-amber-700 border border-amber-200">
              Simulasi (Tanpa Proyek)
            </span>
          );
        }
        return (
          <div>
            <div className="font-mono-num text-xs font-bold text-[var(--color-text)]">{v}</div>
            <div className="text-xs text-[var(--color-muted)] truncate max-w-[210px]" title={row.cost_center_nama || ''}>
              {row.cost_center_nama || '-'}
            </div>
          </div>
        );
      },
    },
    {
      key: 'customer_nama',
      label: 'Klien / Pelanggan',
      width: '180px',
      render: (v, row) => {
        if (!row.cost_center) return <span className="text-xs text-[var(--color-muted)]">-</span>;
        return (
          <span className="text-xs text-[var(--color-text)]" title={v || row.customer_kode || '-'}>
            {v || row.customer_kode || '-'}
          </span>
        );
      },
    },
    {
      key: 'total_rab',
      label: 'Total RAB',
      width: '150px',
      render: (v) => (v != null ? <span className="font-mono-num font-medium">{formatRp(v ? v / 100 : 0)}</span> : '-'),
    },
    {
      key: '_actions',
      label: '',
      width: '130px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button size="sm" variant="ghost" onClick={() => setSelectedProject(row)}>Versi</Button>
          <Button size="sm" variant="ghost" onClick={() => openEdit(row)}>Edit</Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => handleDelete(row)}
            loading={deleting === row.kode}
            className="text-[var(--color-red)]"
          >
            ×
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Estimasi RAB</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Rencana Anggaran Biaya & Dokumen Estimasi — RAB-01</p>
        </div>
        <Button onClick={openAdd}>+ Dokumen RAB Baru</Button>
      </div>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada dokumen RAB." />
      </Card>

      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editRow ? 'Edit Dokumen RAB' : 'Dokumen RAB Baru'}
        size="md"
        closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
          <div className="space-y-3.5">
            <div>
              <label className="block text-xs font-medium text-[var(--color-text)] mb-1">
                Proyek / Cost Center Terkait
              </label>
              <select
                className={inputClass}
                value={form.cost_center}
                onChange={(e) => setForm((p) => ({ ...p, cost_center: e.target.value }))}
              >
                <option value="">— Tanpa Proyek (Dokumen Simulasi / Pra-Tender) —</option>
                {projectsList.map((cc) => (
                  <option key={cc.kode} value={cc.kode}>
                    {cc.kode} - {cc.nama} {cc.customer_kode ? `(Klien: ${cc.customer_kode})` : ''}
                  </option>
                ))}
              </select>
              {form.cost_center ? (
                (() => {
                  const sel = projectsList.find((p) => p.kode === form.cost_center);
                  return (
                    <p className="text-xs text-[var(--color-blue)] mt-1">
                      ℹ️ Terhubung ke Proyek: <strong>{sel?.nama}</strong>
                      {sel?.customer_kode && ` • Klien: ${sel?.customer_kode}`}
                    </p>
                  );
                })()
              ) : (
                <p className="text-xs text-[var(--color-muted)] mt-1">
                  Pilih Proyek jika RAB ini sudah memiliki SPK / Proyek fisik. Kosongkan jika masih berupa simulasi atau penawaran harga.
                </p>
              )}
            </div>

            <div>
              <label className="block text-xs font-medium text-[var(--color-text)] mb-1">Nama Dokumen RAB *</label>
              <input
                type="text"
                className={inputClass}
                value={form.nama}
                placeholder="Contoh: Estimasi Pembangunan Ruko Tahap 1"
                onChange={(e) => setForm((p) => ({ ...p, nama: e.target.value }))}
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-[var(--color-text)] mb-1">Tipe Bangunan / Pekerjaan</label>
                <input
                  type="text"
                  className={inputClass}
                  value={form.tipe_bangunan}
                  placeholder="Contoh: Ruko 3 Lantai, Renovasi"
                  onChange={(e) => setForm((p) => ({ ...p, tipe_bangunan: e.target.value }))}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[var(--color-text)] mb-1">Lokasi / Alamat</label>
                <input
                  type="text"
                  className={inputClass}
                  value={form.alamat}
                  placeholder="Lokasi proyek"
                  onChange={(e) => setForm((p) => ({ ...p, alamat: e.target.value }))}
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-[var(--color-text)] mb-1">Catatan / Keterangan</label>
              <textarea
                className={`${inputClass} min-h-[60px] resize-none`}
                value={form.keterangan}
                placeholder="Catatan tambahan untuk dokumen RAB ini..."
                onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
              />
            </div>
          </div>
        </fieldset>
      </Modal>
    </div>
  );
}
