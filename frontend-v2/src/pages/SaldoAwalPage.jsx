import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import CoaSelect from '../components/CoaSelect';
import { useToast } from '../context/ToastContext';
import { useAppContext } from '../context/AppContext';
import { useAuth } from '../context/AuthContext';
import { GET, POST } from '../api/client';
import { getCoaList } from '../api/coa';
import { fetchMasterDataPdfBlob } from '../api/reports';
import PdfPreviewModal from '../components/PdfPreviewModal';

// ── API helpers inline untuk saldo awal (PSAK Zero-Sum Batch Contract)
const getSaldoAwal = (periode) => GET(`/saldo-awal${periode ? '?periode=' + periode : ''}`);
const saveSaldoAwalBatch = (body) => POST('/saldo-awal/batch', body);
const lockSaldoAwal = (periode) => POST(`/saldo-awal/lock?periode=${encodeURIComponent(periode)}`);
const unlockSaldoAwal = (periode, body) => POST(`/saldo-awal/unlock?periode=${encodeURIComponent(periode)}`, body);

const toSenInt = (v) => {
  if (v === null || v === undefined) return 0;
  let s = String(v).trim();
  if (!s) return 0;
  if (s.startsWith('-')) return NaN;

  let normalized = s;
  if (normalized.includes(',')) {
    // Format Indonesia: "1.250.000,50" -> "1250000.50"
    normalized = normalized.replace(/\./g, '').replace(',', '.');
  } else if ((normalized.match(/\./g) || []).length > 1) {
    // Ribuan bertitik tanpa desimal: "1.250.000" -> "1250000"
    normalized = normalized.replace(/\./g, '');
  }

  const m = normalized.match(/^(\d+)(?:\.(\d*))?$/);
  if (!m) return NaN;

  const intPart = BigInt(m[1]);
  const fracRaw = m[2] || '';
  if (fracRaw.length > 2) {
    // Jika lebih dari 2 digit desimal (mis. pembulatan presisi), bulatkan half-up ke 2 digit sen secara string murni
    const two = BigInt(fracRaw.slice(0, 2));
    const roundUp = fracRaw[2] >= '5' ? 1n : 0n;
    return Number(intPart * 100n + two + roundUp);
  }
  const fracSen = BigInt(fracRaw.padEnd(2, '0'));
  return Number(intPart * 100n + fracSen);
};

const senToDecimalStr = (sen) => (Number(sen || 0) / 100).toFixed(2);

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) => {
 *   const num = parseFloat(val ?? 0);
 *   const hasDecimals = num % 1 !== 0;
 *   return new Intl.NumberFormat('id-ID', {
 *     style: 'currency',
 *     currency: 'IDR',
 *     minimumFractionDigits: hasDecimals ? 2 : 0,
 *     maximumFractionDigits: 2,
 *   }).format(num);
 * };
 * ============================================================================== */

const currentPeriod = () => {
  return String(new Date().getFullYear());
};

export default function SaldoAwalPage() {
  const { toast } = useToast();
  const { settings } = useAppContext() || {};
  const { user } = useAuth() || {};

  const [rows, setRows]           = useState([]);
  const [savedRows, setSavedRows] = useState([]);
  const [hasUnsaved, setHasUnsaved] = useState(false);
  const [isLocked, setIsLocked]   = useState(false);
  const [coaMap, setCoaMap]       = useState({});
  const [loading, setLoading]     = useState(true);
  const [periode, setPeriode]     = useState(currentPeriod());
  const [periodeInput, setPeriodeInput] = useState(currentPeriod());

  // ── Modal: tambah / edit baris saldo dalam draf lokal (disimpan seimbang via batch)
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [editRow, setEditRow]     = useState(null);    // null = mode tambah baru
  const [form, setForm] = useState({ coa_kode: '', debit: '', kredit: '', periode: currentPeriod() });

  // ── Lock & Unlock
  const [locking, setLocking]     = useState(false);
  const [unlockModalOpen, setUnlockModalOpen] = useState(false);
  const [unlockReason, setUnlockReason] = useState('');
  const [unlocking, setUnlocking] = useState(false);
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);

  const canShowUnlock = useMemo(() => {
    const rawPerm = settings?.permission_period_unlock;
    if (typeof rawPerm === 'string' && rawPerm.trim() !== '') {
      try {
        const parsed = JSON.parse(rawPerm);
        if (Array.isArray(parsed)) {
          return Boolean(user?.role && parsed.includes(user.role));
        }
      } catch {
        return true;
      }
    } else if (Array.isArray(rawPerm)) {
      return Boolean(user?.role && rawPerm.includes(user.role));
    }
    return true;
  }, [settings?.permission_period_unlock, user?.role]);

  useEffect(() => {
    let active = true;
    getCoaList({ is_leaf: 1, is_active: 1 })
      .then((res) => {
        if (!active) return;
        const list = Array.isArray(res) ? res : (res?.data || []);
        const map = {};
        for (const item of list) {
          if (item?.kode) map[item.kode] = item.nama || item.kode;
        }
        setCoaMap(map);
      })
      .catch(() => {});
    return () => { active = false; };
  }, []);

  const loadRows = useCallback(() => {
    setLoading(true);
    getSaldoAwal(periode)
      .then((r) => {
        const list = Array.isArray(r) ? r : (r?.data || r?.items || []);
        const activeList = list.filter((item) => toSenInt(item.debit) > 0 || toSenInt(item.kredit) > 0);
        setSavedRows(activeList);
        setRows(activeList);
        setIsLocked(Boolean(!Array.isArray(r) && r?.locked));
        setHasUnsaved(false);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat saldo awal', 'error'))
      .finally(() => setLoading(false));
  }, [periode, toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadRows, 0);
    return () => window.clearTimeout(timer);
  }, [loadRows]);

  const handlePeriodeInputChange = (nextVal) => {
    setPeriodeInput(nextVal);
    const trimmed = String(nextVal || '').trim();
    if (/^\d{4}$/.test(trimmed) && trimmed !== periode) {
      if (hasUnsaved && !window.confirm(`Anda memiliki perubahan draf saldo awal tahun ${periode} yang belum disimpan. Buang draf dan muat tahun ${trimmed}?`)) {
        setPeriodeInput(periode);
        return;
      }
      setPeriode(trimmed);
    }
  };

  const handleManualLoad = () => {
    const trimmed = String(periodeInput || '').trim();
    if (!/^\d{4}$/.test(trimmed)) {
      toast('Tahun buku harus berupa 4 digit angka (contoh: 2026).', 'warning');
      return;
    }
    if (hasUnsaved && !window.confirm(`Anda memiliki perubahan draf saldo awal yang belum disimpan. Muat ulang data tahun ${trimmed} dan buang draf saat ini?`)) {
      setPeriodeInput(periode);
      return;
    }
    if (trimmed !== periode) {
      setPeriode(trimmed);
    } else {
      loadRows();
    }
  };

  const handleLock = async () => {
    if (isLocked) return;
    if (hasUnsaved) {
      toast('Simpan seluruh perubahan saldo awal terlebih dahulu sebelum mengunci periode.', 'warning');
      return;
    }
    if (!window.confirm(`Kunci Saldo Awal untuk tahun buku ${periode}? Setelah dikunci, saldo awal periode ini tidak dapat diubah lagi.`)) return;
    setLocking(true);
    try {
      await lockSaldoAwal(periode);
      toast(`Saldo Awal tahun buku ${periode} berhasil dikunci`, 'success');
      loadRows();
    } catch (e) {
      toast(e?.message || 'Gagal mengunci saldo awal', 'error');
    } finally {
      setLocking(false);
    }
  };

  const openUnlockModal = () => {
    if (!isLocked || !canShowUnlock) return;
    setUnlockReason('');
    setUnlockModalOpen(true);
  };

  const handleUnlockConfirm = async () => {
    const trimmedReason = unlockReason.trim();
    if (trimmedReason.length < 10) {
      toast('Alasan pembukaan kunci wajib diisi minimal 10 karakter non-spasi.', 'error');
      return;
    }
    setUnlocking(true);
    try {
      const res = await unlockSaldoAwal(periode, { unlock_reason: trimmedReason });
      setUnlockModalOpen(false);
      setUnlockReason('');
      toast(res?.message || `Kunci saldo awal tahun ${periode} berhasil dibuka.`, 'success');
      loadRows();
    } catch (e) {
      toast(e?.message || 'Gagal membuka kunci saldo awal', 'error');
    } finally {
      setUnlocking(false);
    }
  };

  // ── Open modal
  const openAdd = () => {
    if (isLocked) return;
    setEditRow(null);
    setForm({ coa_kode: '', debit: '', kredit: '', periode });
    setModalOpen(true);
  };

  const openEdit = (row) => {
    if (isLocked) return;
    setEditRow(row);
    setForm({
      coa_kode: row.coa_kode,
      debit: toSenInt(row.debit) > 0 ? String(row.debit) : '',
      kredit: toSenInt(row.kredit) > 0 ? String(row.kredit) : '',
      periode: row.periode || periode,
    });
    setModalOpen(true);
  };

  const closeModal = () => setModalOpen(false);

  const handleApplyRowDraft = () => {
    if (isLocked) return;
    if (!form.coa_kode || !periode) {
      toast('Akun COA dan tahun buku wajib diisi', 'error');
      return;
    }
    const debitSen = toSenInt(form.debit);
    const kreditSen = toSenInt(form.kredit);
    if (isNaN(debitSen) || isNaN(kreditSen) || debitSen < 0 || kreditSen < 0) {
      toast('Nominal debit dan kredit tidak boleh minus atau tidak valid', 'error');
      return;
    }
    if (debitSen > 0 && kreditSen > 0) {
      toast('Satu akun tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.', 'error');
      return;
    }
    if (debitSen === 0 && kreditSen === 0) {
      toast('Isi salah satu nominal Debit atau Kredit lebih dari 0 (atau gunakan tombol Hapus pada tabel).', 'error');
      return;
    }

    const nextRow = {
      ...(editRow || {}),
      coa_kode: form.coa_kode,
      coa_nama: editRow?.coa_nama || coaMap[form.coa_kode] || form.coa_kode,
      periode,
      debit: senToDecimalStr(debitSen),
      kredit: senToDecimalStr(kreditSen),
    };

    if (editRow) {
      setRows((prev) => prev.map((r) => (r.coa_kode === editRow.coa_kode ? nextRow : r)));
    } else {
      if (rows.some((r) => r.coa_kode === form.coa_kode)) {
        toast(`Akun ${form.coa_kode} sudah ada di daftar. Gunakan tombol Edit pada baris tersebut.`, 'warning');
        return;
      }
      setRows((prev) => [...prev, nextRow]);
    }
    setHasUnsaved(true);
    closeModal();
  };

  const handleRemoveRowDraft = (row) => {
    if (isLocked) return;
    setRows((prev) => prev.filter((r) => r.coa_kode !== row.coa_kode));
    setHasUnsaved(true);
  };

  const handleDiscardDraft = () => {
    setRows(savedRows);
    setHasUnsaved(false);
  };

  const handleSaveBatch = async () => {
    if (isLocked) return;
    const activeCodes = new Set(rows.map((r) => r.coa_kode));
    const items = rows.map((r) => ({
      coa_kode: r.coa_kode,
      debit: senToDecimalStr(toSenInt(r.debit)),
      kredit: senToDecimalStr(toSenInt(r.kredit)),
    }));
    // Sertakan baris tersimpan yang dihapus oleh user sebagai 0/0 agar saldo tabel tetap seimbang atomik
    for (const prevRow of savedRows) {
      if (!activeCodes.has(prevRow.coa_kode)) {
        items.push({
          coa_kode: prevRow.coa_kode,
          debit: '0.00',
          kredit: '0.00',
        });
      }
    }
    if (items.length === 0) {
      toast('Tidak ada perubahan saldo awal untuk disimpan.', 'info');
      return;
    }
    if (totalDebitSen !== totalKreditSen) {
      toast(
        `Saldo awal belum seimbang (selisih ${formatRp(selisih)}). Seimbangkan Total Debit dan Total Kredit terlebih dahulu.`,
        'error'
      );
      return;
    }

    setSaving(true);
    try {
      await saveSaldoAwalBatch({ periode, items });
      toast('Seluruh saldo awal berhasil disimpan secara seimbang.', 'success');
      loadRows();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan saldo awal', 'error');
    } finally {
      setSaving(false);
    }
  };

  const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

  const columns = [
    { key: 'coa_kode', label: 'Kode COA', width: '140px', render: (v) => <span className="font-mono-num">{v}</span> },
    { key: 'coa_nama', label: 'Nama Akun' },
    { key: 'periode',  label: 'Periode', width: '100px' },
    {
      key: 'debit', label: 'Debit (Rp)', width: '140px',
      render: (v) => <span className="font-mono-num font-medium text-[var(--color-blue-dark)]">{formatRp(v)}</span>,
    },
    {
      key: 'kredit', label: 'Kredit (Rp)', width: '140px',
      render: (v) => <span className="font-mono-num font-medium text-[var(--color-orange-dark)]">{formatRp(v)}</span>,
    },
    {
      key: '_actions', label: '', width: '110px',
      render: (_, row) => (
        <div className="flex gap-1">
          <Button size="sm" variant="ghost" onClick={() => openEdit(row)} disabled={saving || isLocked}>Edit</Button>
          <Button size="sm" variant="ghost" onClick={() => handleRemoveRowDraft(row)} disabled={saving || isLocked}
            className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">
            Hapus
          </Button>
        </div>
      ),
    },
  ];

  const totalDebitSen  = rows.reduce((acc, r) => acc + (toSenInt(r.debit) || 0), 0);
  const totalKreditSen = rows.reduce((acc, r) => acc + (toSenInt(r.kredit) || 0), 0);
  const selisihSen     = Math.abs(totalDebitSen - totalKreditSen);
  const totalDebit     = totalDebitSen / 100;
  const totalKredit    = totalKreditSen / 100;
  const selisih        = selisihSen / 100;
  const isDraftBalanced = selisihSen === 0 && (rows.length > 0 || savedRows.length > 0);
  const isBalanced     = rows.length > 0 && selisihSen === 0 && totalDebitSen > 0;
  const existingCoaSet = new Set(rows.map((r) => r.coa_kode));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Saldo Awal & Koreksi</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Konfigurasi saldo awal per-COA per-periode — FIN-04</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {hasUnsaved && !isLocked && (
            <>
              <Button variant="secondary" onClick={handleDiscardDraft} disabled={saving}>
                Batalkan Draf
              </Button>
              <Button
                onClick={handleSaveBatch}
                loading={saving}
                disabled={saving || isLocked || !isDraftBalanced}
                title={isDraftBalanced ? 'Simpan seluruh baris saldo awal seimbang' : 'Seimbangkan Total Debit dan Total Kredit terlebih dahulu'}
              >
                Simpan Saldo Awal
              </Button>
            </>
          )}
          {!hasUnsaved && isBalanced && !isLocked && (
            <Button
              variant="secondary"
              onClick={handleLock}
              loading={locking}
              disabled={locking || isLocked}
              className="border-[var(--color-green-light)] text-[var(--color-green-dark)] hover:bg-[var(--color-green-light)]"
            >
              🔒 Kunci Saldo Awal
            </Button>
          )}
          {isLocked && (
            <>
              <span className="px-3 py-1.5 rounded-md text-xs font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 flex items-center gap-1.5">
                🔒 Periode {periode} Terkunci
              </span>
              {canShowUnlock && (
                <Button
                  variant="secondary"
                  onClick={openUnlockModal}
                  disabled={unlocking || loading}
                  className="border-[var(--color-red)]/40 text-[var(--color-red)] hover:bg-[var(--color-red-light)]"
                >
                  🔓 Buka Kunci
                </Button>
              )}
            </>
          )}
          <Button variant="secondary" onClick={() => setPdfPreviewOpen(true)}>📄 Pratinjau PDF</Button>
          <Button onClick={openAdd} disabled={saving || isLocked}>+ Tambah Baris Akun</Button>
        </div>
      </div>

      {/* Filter periode */}
      <Card padding="sm">
        <div className="flex items-end gap-3">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Tahun buku (YYYY)</label>
            <input
              type="number"
              min="2000"
              max="2100"
              step="1"
              className={inputClass}
              style={{ width: 180 }}
              value={periodeInput}
              onChange={(e) => handlePeriodeInputChange(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleManualLoad();
              }}
            />
          </div>
          <Button variant="secondary" onClick={handleManualLoad}>Tampilkan</Button>
        </div>
      </Card>

      {isLocked && (
        <div className="p-3 rounded-md border border-[var(--color-amber)] bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] text-xs flex items-center justify-between gap-3">
          <div>
            <strong>Saldo Awal Terkunci:</strong> Saldo awal tahun buku <strong>{periode}</strong> sedang terkunci (hanya-baca: Tambah, Edit, Hapus, Simpan, dan Kunci dinonaktifkan) dan hanya dapat dibuka kembali dengan alasan audit tertulis apabila belum ada periode bulanan yang terkunci atau tutup buku tahunan aktif.
          </div>
        </div>
      )}

      {hasUnsaved && (
        <div className="p-3 rounded-md border border-[var(--color-blue)] bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] text-xs flex items-center justify-between gap-3">
          <div>
            <strong>Perubahan Draf Belum Tersimpan:</strong> Susun seluruh akun Debit dan Kredit hingga seimbang (selisih Rp 0), lalu klik <strong>Simpan Saldo Awal</strong> untuk menyimpan seluruh baris secara sekaligus.
          </div>
        </div>
      )}

      {(rows.length > 0 || savedRows.length > 0) && selisihSen > 0 && (
        <div className="p-3 rounded-md border border-[var(--color-red)] bg-[var(--color-red-light)] text-[var(--color-red-dark)] text-xs flex items-center justify-between gap-3">
          <div>
            <strong>Saldo Awal Belum Seimbang:</strong> Total Debit ({formatRp(totalDebit)}) tidak sama dengan Total Kredit ({formatRp(totalKredit)}). Terdapat selisih sebesar <strong>{formatRp(selisih)}</strong>. Seimbangkan seluruh baris akun sebelum menyimpan dan mengunci periode.
          </div>
        </div>
      )}

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText={`Belum ada saldo awal untuk periode ${periode}.`} />
        {rows.length > 0 && (
          <div className="mt-4 pt-3 border-t border-[var(--color-border)] flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="flex items-center gap-4">
              <div>
                <span className="text-[var(--color-muted)]">Total Debit: </span>
                <span className="font-mono-num font-bold text-[var(--color-blue-dark)]">{formatRp(totalDebit)}</span>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Total Kredit: </span>
                <span className="font-mono-num font-bold text-[var(--color-orange-dark)]">{formatRp(totalKredit)}</span>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Selisih: </span>
                <span className={`font-mono-num font-bold ${selisih < 0.01 ? 'text-[var(--color-green)]' : 'text-[var(--color-red)]'}`}>
                  {formatRp(selisih)}
                </span>
              </div>
            </div>
            <div>
              <span className={`px-2.5 py-1 rounded-full font-bold text-xs ${isBalanced ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/30' : 'bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)]/30'}`}>
                {isBalanced ? '✓ SEIMBANG (BALANCE)' : '⚠ BELUM SEIMBANG'}
              </span>
            </div>
          </div>
        )}
      </Card>

      {/* Modal Tambah / Edit */}
      <Modal
        isOpen={modalOpen}
        onClose={closeModal}
        title={editRow ? 'Edit Saldo Awal' : 'Tambah Saldo Awal'}
        size="md"
        closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={closeModal}>Batal</Button>
            <Button onClick={handleApplyRowDraft} disabled={saving || isLocked}>
              {editRow ? 'Terapkan ke Draf' : 'Masukkan ke Daftar'}
            </Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-4">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Akun COA *</label>
            {editRow ? (
              <input type="text" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed`}
                value={`${form.coa_kode}`} readOnly />
            ) : (
              <CoaSelect
                value={form.coa_kode}
                excludeSet={existingCoaSet}
                onChange={(v) => setForm((p) => ({ ...p, coa_kode: v }))}
              />
            )}
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Tahun buku (YYYY) *</label>
            <input type="number" min="2000" max="2100" step="1" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed`}
              value={periode} readOnly disabled />
          </div>
          <div className="flex gap-4">
            <div className="flex-1">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Debit (Rp)</label>
              <CurrencyInput allowDecimal={true} min="0" step="any" className={`${inputClass} font-mono-num`}
                value={form.debit} placeholder="0"
                onChange={(e) => {
                  const val = e.target.value;
                  setForm((p) => ({ ...p, debit: val, kredit: toSenInt(val) > 0 ? '' : p.kredit }));
                }} />
            </div>
            <div className="flex-1">
              <label className="block text-xs text-[var(--color-muted)] mb-1">Kredit (Rp)</label>
              <CurrencyInput allowDecimal={true} min="0" step="any" className={`${inputClass} font-mono-num`}
                value={form.kredit} placeholder="0"
                onChange={(e) => {
                  const val = e.target.value;
                  setForm((p) => ({ ...p, kredit: val, debit: toSenInt(val) > 0 ? '' : p.debit }));
                }} />
            </div>
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* Modal Konfirmasi Buka Kunci Saldo Awal */}
      <Modal
        isOpen={unlockModalOpen}
        onClose={() => { if (!unlocking) setUnlockModalOpen(false); }}
        title={`🔓 Buka Kunci Saldo Awal — Tahun ${periode}`}
        size="md"
        closeOnBackdrop={false}
        closeOnEscape={!unlocking}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button
              variant="secondary"
              onClick={() => setUnlockModalOpen(false)}
              disabled={unlocking}
            >
              Batal
            </Button>
            <Button
              variant="danger"
              loading={unlocking}
              disabled={unlocking || unlockReason.trim().length < 10}
              onClick={handleUnlockConfirm}
            >
              Konfirmasi Buka Kunci
            </Button>
          </div>
        }
      >
        <fieldset disabled={unlocking} className="border-none p-0 m-0 w-full">
          <div className="space-y-4">
            <div className="p-3 rounded-lg border border-[var(--color-amber)]/40 bg-[var(--color-amber-light)] text-xs text-[var(--color-amber-dark)]">
              Membuka kunci saldo awal adalah tindakan berisiko tinggi yang dicatat ke jejak audit, dan akan ditolak sistem jika sudah ada bulan berstatus LOCKED/PENDING_APPROVAL atau tutup buku tahunan aktif pada tahun tersebut.
            </div>
            <div>
              <label className="block text-xs font-bold text-[var(--color-text)] mb-1.5">
                Alasan Resmi Audit *
              </label>
              <textarea
                rows={3}
                className={inputClass}
                placeholder="Contoh: Koreksi saldo awal akun kas/piutang sesuai berita acara audit internal..."
                value={unlockReason}
                onChange={(e) => setUnlockReason(e.target.value)}
                autoFocus
              />
              <p className={`mt-1 text-xs ${unlockReason.trim().length >= 10 ? 'text-[var(--color-green)]' : 'text-[var(--color-muted)]'}`}>
                Minimal 10 karakter non-spasi ({unlockReason.trim().length}/10)
              </p>
            </div>
          </div>
        </fieldset>
      </Modal>

      <PdfPreviewModal
        isOpen={pdfPreviewOpen}
        onClose={() => setPdfPreviewOpen(false)}
        title={`Pratinjau PDF Daftar Saldo Awal — Tahun ${periode}`}
        subtitle={`Daftar Saldo Awal COA (FIN-04)`}
        loadPdf={() => fetchMasterDataPdfBlob('saldo-awal')}
      />
    </div>
  );
}
