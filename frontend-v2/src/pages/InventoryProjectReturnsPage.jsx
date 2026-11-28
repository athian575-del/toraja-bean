import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal, SearchableSelect, CurrencyInput } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useUnsaved } from '../context/UnsavedContext';
import { useAppContext } from '../context/AppContext';
import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRupiah, formatNumber } from '../utils/format';
import {
  getProjectMaterialReturns,
  getProjectMaterialReturn,
  createProjectMaterialReturn,
  voidProjectMaterialReturn,
  getInventoryItems,
  getInventoryLocations,
  getStockSummary,
} from '../api/inventory';
import { getProjects } from '../api/project';
import { TX, INV_JENIS } from '../api/enums';

const today = () => getLocalDateStr();

const inputBase = [
  'w-full px-2.5 py-1.5 rounded-md text-sm',
  'bg-[var(--color-card)] border border-[var(--color-border)]',
  'text-[var(--color-text)] placeholder:text-[var(--color-disabled)]',
  'focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)]',
  'transition-all duration-150',
].join(' ');

const STATUS_COLORS = {
  [TX.POSTED]: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  [TX.VOID]: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

const emptyLine = () => ({ inv_item_kode: '', qty: '', harga_satuan: '', keterangan: '' });

const createInitialForm = () => ({
  tanggal: today(),
  cost_center: '',
  location_kode: '',
  keterangan: '',
  lines: [emptyLine()],
});

export default function InventoryProjectReturnsPage() {
  const { toast } = useToast();
  const { settings } = useAppContext();
  const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';

  const [rows, setRows] = useState([]);
  const [items, setItems] = useState([]);
  const [locations, setLocations] = useState([]);
  const [projects, setProjects] = useState([]);
  const [stockList, setStockList] = useState([]);
  const [loading, setLoading] = useState(true);

  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [costCenterFilter, setCostCenterFilter] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState(createInitialForm);
  const { isDirty, setIsDirty } = useUnsaved();

  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailData, setDetailData] = useState(null);

  const [voidModalOpen, setVoidModalOpen] = useState(false);
  const [voidRow, setVoidRow] = useState(null);
  const [voidReason, setVoidReason] = useState('');
  const [voiding, setVoiding] = useState(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (modalOpen) {
        setIsDirty(JSON.stringify(form) !== JSON.stringify(createInitialForm()));
      } else {
        setIsDirty(false);
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [form, modalOpen, setIsDirty]);

  const loadMasterData = useCallback(() => {
    getInventoryItems()
      .then((r) => setItems(Array.isArray(r) ? r : (r?.data || [])))
      .catch(() => {});
    getInventoryLocations()
      .then((r) => setLocations(Array.isArray(r) ? r : (r?.data || [])))
      .catch(() => {});
    getProjects()
      .then((r) => setProjects(Array.isArray(r) ? r : (r?.data || [])))
      .catch(() => {});
    getStockSummary()
      .then((r) => setStockList(Array.isArray(r) ? r : (r?.data || [])))
      .catch(() => {});
  }, []);

  const load = useCallback(() => {
    setLoading(true);
    const params = {};
    if (fromDate) params.from_date = fromDate;
    if (toDate) params.to_date = toDate;
    if (costCenterFilter) params.cost_center = costCenterFilter;

    getProjectMaterialReturns(params)
      .then((res) => setRows(Array.isArray(res) ? res : (res?.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat riwayat retur material proyek', 'error'))
      .finally(() => setLoading(false));
  }, [fromDate, toDate, costCenterFilter, toast]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadMasterData();
      load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadMasterData, load]);

  const activeProjects = useMemo(
    () => projects.filter((p) => p.is_active !== 0),
    [projects]
  );
  const activeLocations = useMemo(
    () => locations.filter((l) => l.is_active !== 0),
    [locations]
  );
  const physicalItems = useMemo(
    () => items.filter((i) => i.is_active !== 0 && i.jenis !== INV_JENIS.JASA),
    [items]
  );

  const projectMap = useMemo(
    () => Object.fromEntries(projects.map((p) => [p.kode, p])),
    [projects]
  );
  const locMap = useMemo(
    () => Object.fromEntries(locations.map((l) => [l.kode, l])),
    [locations]
  );
  const itemMap = useMemo(
    () => Object.fromEntries(items.map((i) => [String(i.kode), i])),
    [items]
  );
  const stockMap = useMemo(
    () => Object.fromEntries(stockList.map((s) => [String(s.item_kode || s.kode), s])),
    [stockList]
  );

  const setLine = (idx, field, val) =>
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.map((l, i) => (i === idx ? { ...l, [field]: val } : l)),
    }));

  const addLine = () =>
    setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));

  const removeLine = (idx) =>
    setForm((p) => {
      if (p.lines.length <= 1) return p;
      return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
    });

  const openCreate = () => {
    if (!invEnabled) return;
    setForm(createInitialForm());
    setModalOpen(true);
  };

  const handleSave = async () => {
    if (!invEnabled) {
      toast('Modul Inventori & Logistik saat ini dinonaktifkan.', 'error');
      return;
    }
    if (!form.tanggal) {
      toast('Tanggal retur wajib diisi', 'error');
      return;
    }
    if (!form.cost_center) {
      toast('Proyek sumber pengembalian wajib dipilih', 'error');
      return;
    }
    if (!form.location_kode) {
      toast('Gudang tujuan wajib dipilih', 'error');
      return;
    }
    if (!form.lines.length) {
      toast('Minimal satu baris item harus disertakan', 'error');
      return;
    }

    const invalidLine = form.lines.some((l) => {
      const qtyNum = parseFloat(l.qty);
      if (!l.inv_item_kode || !l.qty || Number.isNaN(qtyNum) || qtyNum <= 0) {
        return true;
      }
      if (l.harga_satuan !== '' && l.harga_satuan !== null && l.harga_satuan !== undefined) {
        const priceNum = parseFloat(l.harga_satuan);
        if (Number.isNaN(priceNum) || priceNum <= 0) {
          return true;
        }
      }
      return false;
    });

    if (invalidLine) {
      toast('Setiap baris wajib memilih item, mengisi kuantitas > 0, dan harga satuan > 0 bila diisi', 'error');
      return;
    }

    setSaving(true);
    try {
      const payload = {
        tanggal: form.tanggal,
        cost_center: form.cost_center,
        location_kode: form.location_kode,
        keterangan: (form.keterangan || '').trim(),
        lines: form.lines.map((l) => {
          const hasPrice = l.harga_satuan !== '' && l.harga_satuan !== null && l.harga_satuan !== undefined;
          return {
            inv_item_kode: String(l.inv_item_kode),
            qty: parseFloat(l.qty),
            ...(hasPrice ? { harga_satuan: String(l.harga_satuan) } : {}),
            keterangan: (l.keterangan || '').trim(),
          };
        }),
      };

      const res = await createProjectMaterialReturn(payload);
      toast(`Retur material proyek ${res?.movement_kode || ''} berhasil dicatat`, 'success');
      setModalOpen(false);
      load();
      loadMasterData();
    } catch (e) {
      toast(e?.message || 'Gagal mencatat retur material proyek', 'error');
    } finally {
      setSaving(false);
    }
  };

  const openDetailModal = async (row) => {
    setDetailData(null);
    setDetailModalOpen(true);
    setDetailLoading(true);
    try {
      const detail = await getProjectMaterialReturn(row.kode);
      setDetailData(detail);
    } catch (e) {
      toast(e?.message || 'Gagal memuat detail retur material proyek', 'error');
      setDetailModalOpen(false);
    } finally {
      setDetailLoading(false);
    }
  };

  const openVoidModal = (row) => {
    if (!invEnabled) return;
    setVoidRow(row);
    setVoidReason('');
    setVoidModalOpen(true);
  };

  const handleVoidConfirm = async () => {
    const cleanReason = voidReason.trim();
    if (!cleanReason) {
      toast('Alasan pembatalan wajib diisi', 'error');
      return;
    }
    if (!voidRow) return;
    setVoiding(voidRow.kode);
    setVoidModalOpen(false);
    try {
      await voidProjectMaterialReturn(voidRow.kode, { void_reason: cleanReason });
      toast(`Retur ${voidRow.kode} berhasil dibatalkan`, 'success');
      load();
      loadMasterData();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan retur material proyek', 'error');
    } finally {
      setVoiding(null);
    }
  };

  const columns = [
    {
      key: 'tgl_transaksi',
      label: 'Tanggal',
      width: '110px',
      render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span>,
    },
    {
      key: 'kode',
      label: 'No. Retur',
      width: '140px',
      render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v || '—'}</span>,
    },
    {
      key: 'cost_center',
      label: 'Proyek Sumber',
      width: '210px',
      render: (v) => {
        const proj = projectMap[v];
        return (
          <div className="text-xs">
            <span className="inline-flex items-center px-1.5 py-0.5 rounded font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] font-mono-num">
              {v || '—'}
            </span>
            {proj?.nama && <div className="text-[var(--color-muted)] mt-0.5 truncate max-w-[190px]">{proj.nama}</div>}
          </div>
        );
      },
    },
    {
      key: 'location_kode',
      label: 'Gudang Tujuan',
      width: '170px',
      render: (v) => {
        const loc = locMap[v];
        return (
          <span className="text-xs font-medium text-[var(--color-text)]">
            {loc?.nama ? `${v} — ${loc.nama}` : (v || '—')}
          </span>
        );
      },
    },
    {
      key: 'total_value',
      label: 'Total Nilai',
      width: '140px',
      render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-text)]">{formatRupiah(v)}</span>,
    },
    {
      key: 'status',
      label: 'Status',
      width: '95px',
      render: (v) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${STATUS_COLORS[v] || ''}`}>
          {v}
        </span>
      ),
    },
    {
      key: 'keterangan',
      label: 'Keterangan',
      render: (v) => <span className="text-sm text-[var(--color-muted)]">{v || '—'}</span>,
    },
    {
      key: '_actions',
      label: '',
      width: '165px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button
            size="sm"
            variant="ghost"
            onClick={() => openDetailModal(row)}
            className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)]"
          >
            Detail
          </Button>
          {row.status === TX.POSTED && invEnabled && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => openVoidModal(row)}
              loading={voiding === row.kode}
              className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] hover:text-[var(--color-red-dark)]"
            >
              Batalkan
            </Button>
          )}
        </div>
      ),
    },
  ];

  const detailTotalRupiah = useMemo(() => {
    if (!detailData?.lines?.length) return 0;
    return detailData.lines.reduce((acc, ln) => acc + Number(ln.total_display || 0), 0);
  }, [detailData]);

  return (
    <div className="space-y-5">
      {/* ── Header ── */}
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Retur Material Proyek</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">
            Pengembalian sisa material utuh dari proyek ke gudang — INV-06
          </p>
        </div>
        <Button onClick={openCreate} disabled={!invEnabled} className="shadow-md hover:shadow-lg transition-shadow">
          + Catat Retur Proyek
        </Button>
      </div>

      {/* ── Filter Bar & Riwayat ── */}
      <Card padding="none" className="border border-[var(--color-border)] shadow-sm overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--color-border)] flex-wrap bg-[var(--color-bg)]">
          <div className="flex items-center gap-2">
            <label className="text-xs font-semibold text-[var(--color-muted)]">Dari Tanggal:</label>
            <input
              type="date"
              className={inputBase}
              style={{ width: 145 }}
              value={fromDate}
              onChange={(e) => setFromDate(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <label className="text-xs font-semibold text-[var(--color-muted)]">Sampai Tanggal:</label>
            <input
              type="date"
              className={inputBase}
              style={{ width: 145 }}
              value={toDate}
              onChange={(e) => setToDate(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <label className="text-xs font-semibold text-[var(--color-muted)]">Proyek:</label>
            <select
              className={inputBase}
              style={{ width: 220 }}
              value={costCenterFilter}
              onChange={(e) => setCostCenterFilter(e.target.value)}
            >
              <option value="">Semua Proyek</option>
              {activeProjects.map((p) => (
                <option key={p.kode} value={p.kode}>
                  {p.kode} - {p.nama}
                </option>
              ))}
            </select>
          </div>
          {(fromDate || toDate || costCenterFilter) && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setFromDate('');
                setToDate('');
                setCostCenterFilter('');
              }}
            >
              Reset Filter
            </Button>
          )}
          <span className="text-xs text-[var(--color-muted)] ml-auto font-medium">
            {rows.length} retur ditemukan
          </span>
        </div>
        <DataTable
          columns={columns}
          data={rows}
          loading={loading}
          emptyText="Belum ada data retur material proyek pada periode ini."
        />
      </Card>

      {/* ── Modal Detail Retur ── */}
      <Modal
        isOpen={detailModalOpen}
        onClose={() => setDetailModalOpen(false)}
        title={`Detail Retur Material Proyek${detailData?.kode ? ` — ${detailData.kode}` : ''}`}
        size="lg"
        closeOnBackdrop
        closeOnEscape
        footer={
          <div className="flex justify-end w-full">
            <Button variant="secondary" onClick={() => setDetailModalOpen(false)}>Tutup</Button>
          </div>
        }
      >
        {detailLoading ? (
          <div className="py-10 text-center text-sm text-[var(--color-muted)]">Memuat detail transaksi retur...</div>
        ) : detailData ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-3.5 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] text-xs">
              <div>
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">No. Retur</div>
                <div className="font-mono-num font-bold text-[var(--color-primary)]">{detailData.kode}</div>
              </div>
              <div>
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">Tanggal</div>
                <div className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(detailData.tgl_transaksi)}</div>
              </div>
              <div>
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">No. Referensi</div>
                <div className="font-mono-num font-medium text-[var(--color-text)]">{detailData.ref_dokumen || '—'}</div>
              </div>
              <div>
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">Status</div>
                <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${STATUS_COLORS[detailData.status] || ''}`}>
                  {detailData.status}
                </span>
              </div>
              <div className="col-span-2">
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">Proyek Sumber</div>
                <div className="font-medium text-[var(--color-text)]">
                  {detailData.cost_center}
                  {projectMap[detailData.cost_center]?.nama ? ` — ${projectMap[detailData.cost_center].nama}` : ''}
                </div>
              </div>
              <div className="col-span-2">
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">Gudang Tujuan</div>
                <div className="font-medium text-[var(--color-text)]">
                  {detailData.location_kode}
                  {locMap[detailData.location_kode]?.nama ? ` — ${locMap[detailData.location_kode].nama}` : ''}
                </div>
              </div>
              <div>
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">Dibuat Oleh</div>
                <div className="font-medium text-[var(--color-text)]">{detailData.created_by || '—'}</div>
              </div>
              <div className="col-span-3">
                <div className="text-[var(--color-muted)] font-semibold mb-0.5">Keterangan</div>
                <div className="text-[var(--color-text)]">{detailData.keterangan || '—'}</div>
              </div>
            </div>

            {detailData.status === TX.VOID && (
              <div className="p-3 rounded-lg border border-red-200 dark:border-red-800/60 bg-[var(--color-red-light)] text-[var(--color-red-dark)] text-xs space-y-1">
                <div className="font-bold uppercase tracking-wider">Informasi Pembatalan (VOID)</div>
                <div>Alasan: <span className="font-semibold">{detailData.void_reason || '—'}</span></div>
                <div className="flex flex-wrap gap-4">
                  <span>Dibatalkan Oleh: <strong>{detailData.void_by || '—'}</strong></span>
                  <span>Waktu Pembatalan: <strong>{detailData.void_at || '—'}</strong></span>
                </div>
              </div>
            )}

            <div className="overflow-x-auto rounded border border-[var(--color-border)]">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Qty</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Harga Satuan</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Total</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Keterangan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {(detailData.lines || []).map((ln) => (
                    <tr key={ln.id}>
                      <td className="px-3 py-2 text-xs">
                        <div className="font-mono-num font-bold text-[var(--color-text)]">{ln.inv_item_kode}</div>
                        <div className="text-[var(--color-muted)]">{ln.item_nama || '—'}</div>
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num text-xs">
                        {formatNumber(ln.qty)} {ln.satuan || ''}
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num text-xs">
                        {formatRupiah(ln.harga_satuan_display)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num text-xs font-semibold">
                        {formatRupiah(ln.total_display)}
                      </td>
                      <td className="px-3 py-2 text-xs text-[var(--color-muted)]">
                        {ln.keterangan || '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="bg-[var(--color-bg)] border-t border-[var(--color-border)]">
                  <tr>
                    <td colSpan={3} className="px-3 py-2 text-right text-xs font-bold uppercase text-[var(--color-muted)]">
                      Total Nilai Retur
                    </td>
                    <td className="px-3 py-2 text-right font-mono-num text-sm font-bold text-[var(--color-text)]">
                      {formatRupiah(detailTotalRupiah)}
                    </td>
                    <td />
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        ) : null}
      </Modal>

      {/* ── Modal Catat Retur Baru ── */}
      <Modal
        isOpen={modalOpen}
        onClose={() => {
          if (isDirty && !window.confirm('Ada perubahan yang belum disimpan. Yakin ingin menutup?')) return;
          setModalOpen(false);
        }}
        title="Catat Retur Material Proyek"
        size="xl"
        closeOnBackdrop={false}
        closeOnEscape={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button
              variant="secondary"
              onClick={() => {
                if (isDirty && !window.confirm('Ada perubahan yang belum disimpan. Yakin ingin menutup?')) return;
                setModalOpen(false);
              }}
              disabled={saving}
            >
              Batal
            </Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>
              Simpan &amp; Posting Retur
            </Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 border-b border-[var(--color-border)] pb-4">
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Tanggal Retur <span className="text-[var(--color-error)]">*</span>
                </label>
                <input
                  type="date"
                  className={inputBase}
                  value={form.tanggal}
                  onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Proyek Sumber <span className="text-[var(--color-error)]">*</span>
                </label>
                <select
                  className={inputBase}
                  value={form.cost_center}
                  onChange={(e) => setForm((p) => ({ ...p, cost_center: e.target.value }))}
                >
                  <option value="">-- Pilih Proyek Sumber --</option>
                  {activeProjects.map((p) => (
                    <option key={p.kode} value={p.kode}>
                      {p.kode} - {p.nama}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Gudang Tujuan <span className="text-[var(--color-error)]">*</span>
                </label>
                <select
                  className={inputBase}
                  value={form.location_kode}
                  onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}
                >
                  <option value="">-- Pilih Gudang Tujuan --</option>
                  {activeLocations.map((l) => (
                    <option key={l.kode} value={l.kode}>
                      {l.kode} - {l.nama}
                    </option>
                  ))}
                </select>
              </div>
              <div className="md:col-span-3">
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Keterangan
                </label>
                <input
                  type="text"
                  className={inputBase}
                  value={form.keterangan}
                  placeholder="Catatan pengembalian material proyek..."
                  onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <div>
                  <span className="text-sm font-semibold text-[var(--color-text)]">Daftar Item Material Fisik</span>
                  <span className="ml-2 text-[11px] font-medium text-[var(--color-primary)] bg-[var(--color-primary-light)] px-2 py-0.5 rounded">
                    Item JASA otomatis disaring
                  </span>
                </div>
                <Button size="sm" variant="secondary" onClick={addLine}>+ Tambah Baris</Button>
              </div>

              <div className="overflow-x-auto rounded border border-[var(--color-border)]">
                <table className="w-full text-sm">
                  <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
                    <tr>
                      <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">
                        Item <span className="text-[var(--color-error)]">*</span>
                      </th>
                      <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 120 }}>
                        Qty <span className="text-[var(--color-error)]">*</span>
                      </th>
                      <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 250 }}>
                        Harga Satuan (Rp)
                      </th>
                      <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">
                        Keterangan Baris
                      </th>
                      <th className="px-2 py-2 border-b border-[var(--color-border)]" style={{ width: 40 }} />
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--color-border)]">
                    {form.lines.map((line, idx) => {
                      const selItem = itemMap[String(line.inv_item_kode)];
                      const stockInfo = line.inv_item_kode ? stockMap[String(line.inv_item_kode)] : null;
                      const waNum = Number(stockInfo?.harga_beli_wa || 0);

                      return (
                        <tr key={idx} className="align-top hover:bg-[var(--color-bg)] transition-colors">
                          <td className="px-2 py-2">
                            <SearchableSelect
                              value={line.inv_item_kode || ''}
                              onChange={(val) => setLine(idx, 'inv_item_kode', val)}
                              options={physicalItems.map((i) => ({
                                value: String(i.kode),
                                label: `${i.kode} - ${i.nama} (${i.stok_qty ?? 0} ${i.satuan || ''})`,
                              }))}
                              placeholder="-- Pilih Item Fisik --"
                            />
                          </td>
                          <td className="px-2 py-2">
                            <div className="relative">
                              <CurrencyInput
                                allowDecimal
                                className={`${inputBase} text-right font-mono-num ${selItem?.satuan ? 'pr-10' : ''}`}
                                value={line.qty}
                                placeholder="0"
                                onChange={(e) => setLine(idx, 'qty', e.target.value)}
                              />
                              {selItem?.satuan && (
                                <span className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[10px] text-[var(--color-muted)] pointer-events-none">
                                  {selItem.satuan}
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-2 py-2">
                            <CurrencyInput
                              allowDecimal
                              className={`${inputBase} text-right font-mono-num`}
                              value={line.harga_satuan}
                              placeholder="Otomatis (WA / OUT terakhir)"
                              onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
                            />
                            {line.inv_item_kode && (
                              <p className={`text-[10px] mt-1 leading-snug ${waNum > 0 ? 'text-[var(--color-muted)]' : 'text-amber-700 dark:text-amber-300'}`}>
                                {waNum > 0
                                  ? `WA Cabang: ${formatRupiah(waNum)} (kosongkan agar otomatis, atau isi ≤ WA)`
                                  : 'WA Cabang Rp 0 — isi manual jika item Ghost Movement tanpa riwayat OUT gudang'}
                              </p>
                            )}
                          </td>
                          <td className="px-2 py-2">
                            <input
                              type="text"
                              className={inputBase}
                              placeholder="Catatan baris (opsional)..."
                              value={line.keterangan || ''}
                              onChange={(e) => setLine(idx, 'keterangan', e.target.value)}
                            />
                          </td>
                          <td className="px-2 py-2 text-center">
                            {form.lines.length > 1 && (
                              <button
                                type="button"
                                className="text-[var(--color-red)] opacity-50 hover:opacity-100 hover:bg-[var(--color-red-light)] p-1.5 rounded-md transition-all"
                                onClick={() => removeLine(idx)}
                                title="Hapus baris"
                              >
                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                                </svg>
                              </button>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <p className="text-[11px] text-[var(--color-muted)] mt-2">
                Jika Harga Satuan dikosongkan, sistem otomatis memakai biaya rata-rata cabang (WA) atau riwayat harga keluar terakhir. Nilai override tidak boleh melebihi biaya historis cabang.
              </p>
            </div>
          </div>
        </fieldset>
      </Modal>

      {/* ── Modal Konfirmasi Void ── */}
      <Modal
        isOpen={voidModalOpen}
        onClose={() => setVoidModalOpen(false)}
        title="Konfirmasi Pembatalan Retur Proyek"
        size="sm"
        closeOnBackdrop={false}
        closeOnEscape={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setVoidModalOpen(false)}>Kembali</Button>
            <Button
              variant="danger"
              onClick={handleVoidConfirm}
            >
              Ya, Batalkan Retur
            </Button>
          </div>
        }
      >
        <div className="space-y-4">
          <p className="text-sm text-[var(--color-text)]">
            Anda akan membatalkan retur material proyek{' '}
            <span className="font-mono-num font-bold">{voidRow?.kode}</span>. Aksi ini akan mengurangi kembali stok gudang dan membalikkan jurnal terkait secara permanen.
          </p>
          <div>
            <label className="block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider">
              Alasan Pembatalan <span className="text-[var(--color-error)]">*</span>
            </label>
            <input
              type="text"
              className={inputBase}
              value={voidReason}
              placeholder="Harap masukkan alasan pembatalan..."
              onChange={(e) => setVoidReason(e.target.value)}
              autoFocus
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}
