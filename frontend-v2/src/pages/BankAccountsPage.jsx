// [FULL FROZEN FILE] - KUNCIMODUL 2026-07-25 (Zero-Trust Validation)
import { useState, useEffect, useMemo } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getBankAccounts, createBankAccount, updateBankAccount, deleteBankAccount, reactivateBankAccount } from '../api/bank';
import { getSumberDana, createSumberDana, updateSumberDana } from '../api/payroll';
import { getCoaList } from '../api/coa';
import { exportMasterDataPdf } from '../api/reports';

const JENIS_SUMBER_DANA = [
  { value: 'CASH', label: 'Kas Tunai (CASH)' },
  { value: 'BANK', label: 'Rekening Bank (BANK)' },
  { value: 'EWALLET', label: 'Dompet Digital (EWALLET)' },
  { value: 'GIRO_CLEARING', label: 'Kliring / Giro (GIRO_CLEARING)' },
];

export default function BankAccountsPage() {
  const [accounts, setAccounts] = useState([]);
  const [sources, setSources] = useState([]);
  const [coaOptions, setCoaOptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editTarget, setEditTarget] = useState(null); // null = mode tambah
  const [hideInactive, setHideInactive] = useState(false);

  const [showSdModal, setShowSdModal] = useState(false);
  const [editSdTarget, setEditSdTarget] = useState(null);
  const emptySdForm = {
    kode: '', nama: '', jenis: 'CASH', coa_kode: '', bank_account_kode: '', is_active: 1
  };
  const [sdForm, setSdForm] = useState(emptySdForm);

  const emptyForm = {
    kode: '', bank_nama: '', no_rekening: '', nama_rekening: '', coa_kode: ''
  };
  const [form, setForm] = useState(emptyForm);
  const { toast } = useToast();

  useEffect(() => {
    Promise.all([
      getBankAccounts(true),
      getCoaList({ include_inactive: false }),
      getSumberDana(true),
    ])
    .then(([accs, coas, sds]) => {
      setAccounts(accs);
      setCoaOptions(coas.filter(c => c.is_leaf === 1));
      setSources(sds || []);
    })
    .catch(() => toast('Gagal memuat data.', 'error'))
    .finally(() => setLoading(false));
  }, [toast]);

  const reloadAccounts = () => {
    setLoading(true);
    Promise.all([getBankAccounts(true), getSumberDana(true)])
      .then(([accs, sds]) => {
        setAccounts(accs);
        setSources(sds || []);
      })
      .catch(() => toast('Gagal memuat data.', 'error'))
      .finally(() => setLoading(false));
  };

  const displayAccounts = hideInactive
    ? accounts.filter(a => a.is_active === 1)
    : accounts;

  const displaySources = hideInactive
    ? sources.filter(s => s.is_active === 1)
    : sources;

  const activeBanks = useMemo(
    () => accounts.filter(a => a.is_active === 1),
    [accounts]
  );

  const assetCoaOptions = useMemo(
    () => coaOptions.filter(c => (!c.report_type || c.report_type === 'BS') && (!c.normal_balance || c.normal_balance === 'D') && !c.is_contra),
    [coaOptions]
  );

  const bankCoaOptions = useMemo(
    () => assetCoaOptions.filter(c => c.anchor_1 !== 'ROLE_CASH_PHYSICAL'),
    [assetCoaOptions]
  );

  const sdCoaOptions = useMemo(() => {
    if (sdForm.jenis === 'CASH') {
      return assetCoaOptions.filter(c => c.anchor_1 !== 'ROLE_BANK_ACCOUNT' && c.anchor_1 !== 'ROLE_CLEARING_BANK');
    }
    if (sdForm.jenis === 'BANK') {
      return bankCoaOptions;
    }
    return assetCoaOptions;
  }, [sdForm.jenis, assetCoaOptions, bankCoaOptions]);

  const handleAdd = () => {
    setEditTarget(null);
    setForm(emptyForm);
    setShowModal(true);
  };

  const handleEdit = (row) => {
    setEditTarget(row);
    setForm({
      kode: row.kode,
      bank_nama: row.bank_nama,
      no_rekening: row.no_rekening,
      nama_rekening: row.nama_rekening,
      coa_kode: row.coa_kode ?? ''
    });
    setShowModal(true);
  };

  const handleSubmit = () => {
    if (!form.bank_nama || !form.no_rekening || !form.nama_rekening || !form.coa_kode) {
      toast('Nama bank, no rekening, atas nama, dan COA terkait wajib diisi.', 'error');
      return;
    }

    if (editTarget) {
      updateBankAccount(editTarget.kode, {
        bank_nama: form.bank_nama,
        no_rekening: form.no_rekening,
        nama_rekening: form.nama_rekening,
        coa_kode: form.coa_kode || null
      }).then(() => {
        toast('Rekening berhasil diupdate.', 'success');
        setShowModal(false);
        reloadAccounts();
      }).catch(e => toast(e?.message || 'Gagal mengupdate rekening', 'error'));
    } else {
      createBankAccount({
        kode: form.kode,
        bank_nama: form.bank_nama,
        no_rekening: form.no_rekening,
        nama_rekening: form.nama_rekening,
        coa_kode: form.coa_kode || null
      }).then(() => {
        toast('Rekening baru berhasil ditambahkan.', 'success');
        setShowModal(false);
        reloadAccounts();
      }).catch(e => toast(e?.message || 'Gagal menambah rekening', 'error'));
    }
  };

  const handleVoid = (row) => {
    if (window.confirm(`Nonaktifkan rekening ${row.kode} — ${row.bank_nama}?`)) {
      deleteBankAccount(row.kode)
        .then(() => {
          toast('Rekening berhasil dinonaktifkan.', 'success');
          reloadAccounts();
        })
        .catch(e => toast(e?.message || 'Gagal menonaktifkan rekening', 'error'));
    }
  };

  const handleReactivate = (row) => {
    if (window.confirm(`Aktifkan kembali rekening ${row.kode} — ${row.bank_nama}?`)) {
      reactivateBankAccount(row.kode)
        .then(() => {
          toast('Rekening berhasil diaktifkan.', 'success');
          reloadAccounts();
        })
        .catch(e => toast(e?.message || 'Gagal mengaktifkan rekening', 'error'));
    }
  };

  const handleAddSd = () => {
    setEditSdTarget(null);
    setSdForm(emptySdForm);
    setShowSdModal(true);
  };

  const handleEditSd = (row) => {
    setEditSdTarget(row);
    setSdForm({
      kode: row.kode,
      nama: row.nama,
      jenis: row.jenis,
      coa_kode: row.coa_kode || '',
      bank_account_kode: row.bank_account_kode || '',
      is_active: row.is_active ?? 1,
    });
    setShowSdModal(true);
  };

  const handleSubmitSd = () => {
    if (!sdForm.kode.trim() || !sdForm.nama.trim() || !sdForm.coa_kode) {
      toast('Kode, nama, dan COA terkait sumber dana wajib diisi.', 'error');
      return;
    }
    if ((sdForm.jenis === 'BANK' || sdForm.jenis === 'EWALLET') && !sdForm.bank_account_kode) {
      toast('Sumber dana BANK / EWALLET wajib memilih Rekening Bank terkait.', 'error');
      return;
    }
    const payload = {
      kode: sdForm.kode.trim().toUpperCase(),
      nama: sdForm.nama.trim(),
      jenis: sdForm.jenis,
      coa_kode: sdForm.coa_kode,
      bank_account_kode: sdForm.jenis === 'CASH' ? null : (sdForm.bank_account_kode || null),
      is_active: Number(sdForm.is_active ?? 1),
    };
    const req = editSdTarget
      ? updateSumberDana(editSdTarget.kode, payload)
      : createSumberDana(payload);
    req.then(() => {
      toast(editSdTarget ? 'Sumber dana berhasil diperbarui.' : 'Sumber dana baru berhasil ditambahkan.', 'success');
      setShowSdModal(false);
      reloadAccounts();
    }).catch(e => toast(e?.message || 'Gagal menyimpan sumber dana', 'error'));
  };

  const handleToggleSdStatus = (row) => {
    const nextActive = row.is_active === 1 ? 0 : 1;
    const actionLabel = nextActive === 1 ? 'Aktifkan kembali' : 'Nonaktifkan';
    if (!window.confirm(`${actionLabel} sumber dana ${row.kode} — ${row.nama}?`)) return;
    updateSumberDana(row.kode, {
      kode: row.kode,
      nama: row.nama,
      jenis: row.jenis,
      coa_kode: row.coa_kode,
      bank_account_kode: row.jenis === 'CASH' ? null : (row.bank_account_kode || null),
      is_active: nextActive,
    }).then(() => {
      toast(`Sumber dana berhasil ${nextActive === 1 ? 'diaktifkan' : 'dinonaktifkan'}.`, 'success');
      reloadAccounts();
    }).catch(e => toast(e?.message || 'Gagal mengubah status sumber dana', 'error'));
  };

  const coaLabelByKode = (kode) => {
    if (!kode) return '-';
    const found = coaOptions.find(c => c.kode === kode);
    return found ? `${found.kode_display || found.kode} — ${found.nama}` : kode;
  };

  const sourceColumns = [
    { key: 'kode', label: 'Kode', style: { fontWeight: 'bold' } },
    {
      key: 'nama',
      label: 'Nama Sumber Dana',
      render: (val, row) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span>{val}</span>
          {row.is_active === 0 && (
            <span style={{
              fontSize: '0.75rem',
              padding: '2px 6px',
              borderRadius: '4px',
              backgroundColor: 'var(--color-muted)',
              color: 'var(--color-bg)',
            }}>Tidak Aktif</span>
          )}
        </div>
      ),
    },
    { key: 'jenis', label: 'Jenis' },
    { key: 'bank_account_kode', label: 'Rekening Bank', render: val => val || '-' },
    { key: 'coa_kode', label: 'COA Terkait', render: val => coaLabelByKode(val) },
    {
      key: 'aksi',
      label: 'Aksi',
      render: (_, row) => (
        <div style={{ display: 'flex', gap: '8px' }}>
          <Button variant="secondary" size="sm" onClick={() => handleEditSd(row)}>Edit</Button>
          <Button
            variant="ghost"
            size="sm"
            style={{ color: row.is_active === 1 ? 'var(--color-amber)' : 'var(--color-green)' }}
            onClick={() => handleToggleSdStatus(row)}
          >
            {row.is_active === 1 ? 'Nonaktifkan' : 'Aktifkan'}
          </Button>
        </div>
      ),
    },
  ];

  const columns = [
    { key: 'kode', label: 'Kode' },
    { 
      key: 'bank_nama', 
      label: 'Bank',
      render: (val, row) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {val}
          {row.is_active === 0 && (
            <span style={{
              fontSize: '0.75rem',
              padding: '2px 6px',
              borderRadius: '4px',
              backgroundColor: 'var(--color-muted)',
              color: 'var(--color-bg)'
            }}>Tidak Aktif</span>
          )}
        </div>
      )
    },
    { key: 'no_rekening', label: 'No. Rekening' },
    { key: 'nama_rekening', label: 'Atas Nama' },
    { key: 'coa_nama', label: 'COA Terkait', render: (val, row) => val || row.coa_kode || '-' },
    { 
      key: 'aksi', 
      label: 'Aksi',
      render: (_, row) => {
        if (row.is_active === 1) {
          return (
            <div style={{ display: 'flex', gap: '8px' }}>
              <Button variant="secondary" size="sm" onClick={() => handleEdit(row)}>Edit</Button>
              <Button variant="ghost" size="sm" style={{ color: 'var(--color-amber)' }} onClick={() => handleVoid(row)}>Nonaktifkan</Button>
            </div>
          );
        }
        return (
          <Button variant="ghost" size="sm" style={{ color: 'var(--color-green)' }} onClick={() => handleReactivate(row)}>Aktifkan</Button>
        );
      }
    }
  ];

  const rowStyle = (row) => row.is_active === 0 ? { opacity: 0.45, color: 'var(--color-muted)', fontStyle: 'italic' } : {};

  return (
    <div className="page-container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
        <h2>Master Rekening Bank</h2>
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <Button variant="secondary" onClick={async () => {
            try {
              await exportMasterDataPdf('bank-account');
            } catch (err) {
              toast(err?.message || 'Gagal mengekspor PDF', 'error');
            }
          }}>📄 Ekspor Rekening Bank</Button>
          <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
            <input 
              type="checkbox" 
              checked={hideInactive} 
              onChange={e => setHideInactive(e.target.checked)} 
            />
            Sembunyikan tidak aktif
          </label>
          <Button variant="primary" onClick={handleAdd}>+ Tambah Rekening</Button>
        </div>
      </div>

      <Card>
        <DataTable
          columns={columns}
          data={displayAccounts}
          loading={loading}
          emptyText="Belum ada rekening bank."
          rowStyle={rowStyle}
        />
      </Card>

      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title={editTarget ? 'Edit Rekening' : 'Tambah Rekening Baru'}
        footer={
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem' }}>
            <Button variant="secondary" onClick={() => setShowModal(false)}>Batal</Button>
            <Button variant="primary" onClick={handleSubmit}>Simpan</Button>
          </div>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {!editTarget ? (
            <div>
              <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Kode (Opsional)</label>
              <input 
                type="text" 
                maxLength={50}
                value={form.kode} 
                onChange={e => setForm({ ...form, kode: e.target.value.toUpperCase() })} 
                placeholder="Kosongkan untuk generate otomatis"
                style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
              />
            </div>
          ) : (
            <div>
              <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Kode</label>
              <div style={{ padding: '0.5rem', backgroundColor: 'var(--color-card)', border: '1px solid var(--color-border)', borderRadius: '4px' }}>
                {form.kode}
              </div>
            </div>
          )}
          
          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Bank</label>
            <input 
              type="text" 
              required
              maxLength={50}
              value={form.bank_nama} 
              onChange={e => setForm({ ...form, bank_nama: e.target.value.toUpperCase() })} 
              style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>No. Rekening</label>
            <input 
              type="text" 
              required
              maxLength={50}
              value={form.no_rekening} 
              onChange={e => setForm({ ...form, no_rekening: e.target.value })} 
              style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Atas Nama</label>
            <input 
              type="text" 
              required
              maxLength={100}
              value={form.nama_rekening} 
              onChange={e => setForm({ ...form, nama_rekening: e.target.value.toUpperCase() })} 
              style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>COA Terkait</label>
            <select 
              value={form.coa_kode} 
              onChange={e => setForm({ ...form, coa_kode: e.target.value })}
              style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
            >
              <option value="">-- Pilih COA (Wajib) --</option>
              {bankCoaOptions.map(c => (
                <option key={c.kode} value={c.kode}>
                  {c.kode_display} — {c.nama}
                </option>
              ))}
            </select>
            <div style={{ fontSize: '0.75rem', color: 'var(--color-muted)', marginTop: '0.25rem' }}>
              Hanya COA tipe akun (tidak punya sub-akun)
            </div>
          </div>
        </div>
      </Modal>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '2rem', marginBottom: '1rem' }}>
        <div>
          <h2>Master Sumber Dana Pembayaran</h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--color-muted)', margin: 0 }}>
            Kelola sumber dana Kas Tunai, Bank, E-Wallet, atau Kliring yang dipakai di Pembayaran Payroll. Sumber SD-KAS dan SD-BNK disinkronkan otomatis.
          </p>
        </div>
        <Button variant="primary" onClick={handleAddSd}>+ Tambah Sumber Dana</Button>
      </div>

      <Card>
        <DataTable
          columns={sourceColumns}
          data={displaySources}
          loading={loading}
          emptyText="Belum ada sumber dana terdaftar."
          rowStyle={rowStyle}
        />
      </Card>

      <Modal
        isOpen={showSdModal}
        onClose={() => setShowSdModal(false)}
        title={editSdTarget ? `Edit Sumber Dana: ${editSdTarget.kode}` : 'Tambah Sumber Dana Baru'}
        footer={
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem' }}>
            <Button variant="secondary" onClick={() => setShowSdModal(false)}>Batal</Button>
            <Button variant="primary" onClick={handleSubmitSd}>Simpan</Button>
          </div>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Kode Sumber Dana</label>
            <input
              type="text"
              required
              maxLength={30}
              disabled={Boolean(editSdTarget)}
              placeholder="Contoh: SD-GOPAY atau SD-KAS-B"
              value={sdForm.kode}
              onChange={e => setSdForm({ ...sdForm, kode: e.target.value.toUpperCase() })}
              style={{
                width: '100%',
                padding: '0.5rem',
                border: '1px solid var(--color-border)',
                borderRadius: '4px',
                backgroundColor: editSdTarget ? 'var(--color-bg-hover)' : undefined,
              }}
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Nama Sumber Dana</label>
            <input
              type="text"
              required
              maxLength={100}
              placeholder="Contoh: GoPay Operasional"
              value={sdForm.nama}
              onChange={e => setSdForm({ ...sdForm, nama: e.target.value })}
              style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>Jenis Sumber Dana</label>
            <select
              value={sdForm.jenis}
              onChange={e => {
                const nextJenis = e.target.value;
                setSdForm({
                  ...sdForm,
                  jenis: nextJenis,
                  bank_account_kode: nextJenis === 'CASH' ? '' : sdForm.bank_account_kode,
                  coa_kode: nextJenis === 'CASH' ? '' : sdForm.coa_kode,
                });
              }}
              style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
            >
              {JENIS_SUMBER_DANA.map(opt => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>

          {sdForm.jenis !== 'CASH' && (
            <div>
              <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>
                Rekening Bank Terkait {sdForm.jenis === 'GIRO_CLEARING' ? '(Opsional)' : '(Wajib)'}
              </label>
              <select
                value={sdForm.bank_account_kode}
                onChange={e => {
                  const bankKode = e.target.value;
                  const bank = activeBanks.find(b => b.kode === bankKode);
                  setSdForm({
                    ...sdForm,
                    bank_account_kode: bankKode,
                    coa_kode: bank ? bank.coa_kode : (sdForm.jenis === 'GIRO_CLEARING' ? sdForm.coa_kode : ''),
                  });
                }}
                style={{ width: '100%', padding: '0.5rem', border: '1px solid var(--color-border)', borderRadius: '4px' }}
              >
                <option value="">-- Pilih Rekening Bank --</option>
                {activeBanks.map(b => (
                  <option key={b.kode} value={b.kode}>
                    {b.kode} — {b.bank_nama} ({b.no_rekening})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 500 }}>COA Terkait</label>
            <select
              value={sdForm.coa_kode}
              disabled={Boolean(sdForm.jenis !== 'CASH' && sdForm.bank_account_kode)}
              onChange={e => setSdForm({ ...sdForm, coa_kode: e.target.value })}
              style={{
                width: '100%',
                padding: '0.5rem',
                border: '1px solid var(--color-border)',
                borderRadius: '4px',
                backgroundColor: sdForm.jenis !== 'CASH' && sdForm.bank_account_kode ? 'var(--color-bg-hover)' : undefined,
              }}
            >
              <option value="">-- Pilih COA (Wajib) --</option>
              {sdCoaOptions.map(c => (
                <option key={c.kode} value={c.kode}>
                  {c.kode_display || c.kode} — {c.nama}
                </option>
              ))}
            </select>
            <div style={{ fontSize: '0.75rem', color: 'var(--color-muted)', marginTop: '0.25rem' }}>
              {sdForm.jenis !== 'CASH' && sdForm.bank_account_kode
                ? 'COA mengikuti rekening bank yang dipilih secara otomatis.'
                : 'Hanya COA aset aktif yang bukan sub-induk.'}
            </div>
          </div>
        </div>
      </Modal>
    </div>
  );
}
