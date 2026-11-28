import { useState, useEffect, useMemo, useCallback } from 'react';
import { useToast } from '../../context/ToastContext';
import { adminApi } from '../../api/admin';
import { Card, Button, Modal } from '../ui';

const FLAGS = [
  { key: 'can_view', label: 'Lihat' },
  { key: 'can_create', label: 'Buat' },
  { key: 'can_edit', label: 'Edit' },
  { key: 'can_delete', label: 'Hapus' },
  { key: 'can_post', label: 'Posting' },
  { key: 'can_void', label: 'Batal' },
];

export default function UsersTemplatesTab() {
  const { toast } = useToast();
  // Hierarki visibilitas list pengguna (owner-ratified 2026-09-18):
  // `can_manage` dari backend = role reserved 'owner'/'admin' (level tertinggi)
  // -> akses penuh manajemen. Selain itu hanya daftar bawahan read-only
  // (filter strict-subset dilakukan backend).
  const [canManage, setCanManage] = useState(false);

  // Data states
  const [loading, setLoading] = useState(true);
  const [templates, setTemplates] = useState([]);
  const [moduleKeys, setModuleKeys] = useState([]);
  const [users, setUsers] = useState([]);
  const [workers, setWorkers] = useState([]);

  // Selection & Matrix editor state (derived pattern — no setState inside effect)
  const [selectedTemplateName, setSelectedTemplateName] = useState('');
  const [matrixOverrides, setMatrixOverrides] = useState(null);
  const [matrixSaving, setMatrixSaving] = useState(false);

  // User search & filters
  const [userSearch, setUserSearch] = useState('');

  // Modals state
  const [createTemplateOpen, setCreateTemplateOpen] = useState(false);
  const [newTemplateName, setNewTemplateName] = useState('');
  const [newTemplateBase, setNewTemplateBase] = useState('');
  const [creatingTemplate, setCreatingTemplate] = useState(false);

  const [renameTemplateOpen, setRenameTemplateOpen] = useState(false);
  const [targetTemplate, setTargetTemplate] = useState('');
  const [newRename, setNewRename] = useState('');
  const [renamingTemplate, setRenamingTemplate] = useState(false);

  const [createUserOpen, setCreateUserOpen] = useState(false);
  const [newUserData, setNewUserData] = useState({
    username: '',
    nama: '',
    template_name: '',
    worker_kode: '',
    password: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [creatingUser, setCreatingUser] = useState(false);

  const [resetPasswordOpen, setResetPasswordOpen] = useState(false);
  const [targetUser, setTargetUser] = useState(null);
  const [tempPassword, setTempPassword] = useState('');
  const [showResetPassword, setShowResetPassword] = useState(false);
  const [resettingPassword, setResettingPassword] = useState(false);

  const [linkWorkerOpen, setLinkWorkerOpen] = useState(false);
  const [targetLinkUser, setTargetLinkUser] = useState(null);
  const [selectedWorkerKode, setSelectedWorkerKode] = useState('');
  const [savingLinkWorker, setSavingLinkWorker] = useState(false);

  // Async data loader — SATU sumber kebenaran: GET /api/admin/users
  // mengembalikan { users, can_manage }. Template hanya diambil bila
  // can_manage (endpoint template reserved-only) agar tidak ada 403 sia-sia.
  const loadData = useCallback(async (preferredSelection = null) => {
    try {
      const uRes = await adminApi.listUsers();
      const canManageNow = !!uRes?.can_manage;
      // Toleran dua bentuk kontrak: objek { users } (kontrak baru) atau array.
      const uList = Array.isArray(uRes) ? uRes : (uRes?.users || []);
      setCanManage(canManageNow);
      setUsers(uList);

      let tplList = [];
      let mKeys = [];
      if (canManageNow) {
        const [tplRes, wRes] = await Promise.all([
          adminApi.listTemplates(),
          adminApi.getWorkersLookup().catch(() => []),
        ]);
        tplList = tplRes?.templates || [];
        mKeys = tplRes?.module_keys || [];
        setWorkers(wRes || []);
      }
      setTemplates(tplList);
      setModuleKeys(mKeys);

      setSelectedTemplateName((prev) => {
        if (preferredSelection) return preferredSelection;
        if (prev && tplList.some((t) => t.name === prev)) return prev;
        const defaultTpl = tplList.find((t) => t.name === 'Owner') || tplList[0];
        return defaultTpl ? defaultTpl.name : '';
      });
    } catch (err) {
      toast(err?.message || 'Gagal memuat data pengguna dan template peran', 'error');
    }
  }, [toast]);

  // Initial load — pemanggilan loadData ditunda ke microtask agar tidak ada
  // setState sinkron di body effect (aturan react-hooks/set-state-in-effect).
  useEffect(() => {
    let ignore = false;
    Promise.resolve()
      .then(() => loadData())
      .catch(() => {})
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [loadData]);

  // Derived selected template
  const selectedTemplate = useMemo(() => {
    return templates.find((t) => t.name === selectedTemplateName) || null;
  }, [templates, selectedTemplateName]);

  // Derived effective matrix state: uses overrides if modified, otherwise pristine template matrix
  const matrixState = useMemo(() => {
    if (matrixOverrides !== null) {
      return matrixOverrides;
    }
    const tplMatrix = selectedTemplate?.matrix || {};
    const result = {};
    moduleKeys.forEach(({ module_key }) => {
      const existing = tplMatrix[module_key] || {};
      result[module_key] = {
        can_view: existing.can_view ? 1 : 0,
        can_create: existing.can_create ? 1 : 0,
        can_edit: existing.can_edit ? 1 : 0,
        can_delete: existing.can_delete ? 1 : 0,
        can_post: existing.can_post ? 1 : 0,
        can_void: existing.can_void ? 1 : 0,
      };
    });
    return result;
  }, [matrixOverrides, selectedTemplate, moduleKeys]);

  const matrixDirty = matrixOverrides !== null;

  // Handle template selection
  const handleSelectTemplate = (name) => {
    if (name === selectedTemplateName) return;
    if (matrixDirty) {
      if (!window.confirm('Terdapat perubahan matriks yang belum disimpan. Pindah template lain?')) {
        return;
      }
    }
    setMatrixOverrides(null);
    setSelectedTemplateName(name);
  };

  // Handle flag toggle in matrix editor
  const handleToggleFlag = (modKey, flagKey) => {
    if (selectedTemplate?.locked) return;

    const row = matrixState[modKey] || {};
    const nextVal = row[flagKey] === 1 ? 0 : 1;
    setMatrixOverrides({
      ...matrixState,
      [modKey]: {
        ...row,
        [flagKey]: nextVal,
      },
    });
  };

  // Toggle all flags for a single row/module
  const handleToggleModuleRow = (modKey) => {
    if (selectedTemplate?.locked) return;

    const row = matrixState[modKey] || {};
    const allChecked = FLAGS.every((f) => row[f.key] === 1);
    const nextVal = allChecked ? 0 : 1;
    const updatedRow = {};
    FLAGS.forEach((f) => {
      updatedRow[f.key] = nextVal;
    });

    setMatrixOverrides({
      ...matrixState,
      [modKey]: updatedRow,
    });
  };

  // Toggle one flag across all modules (column toggle)
  const handleToggleColumnFlag = (flagKey) => {
    if (selectedTemplate?.locked) return;

    const allChecked = moduleKeys.every((m) => (matrixState[m.module_key]?.[flagKey] || 0) === 1);
    const nextVal = allChecked ? 0 : 1;
    const updated = { ...matrixState };
    moduleKeys.forEach(({ module_key }) => {
      updated[module_key] = {
        ...(updated[module_key] || {}),
        [flagKey]: nextVal,
      };
    });

    setMatrixOverrides(updated);
  };

  // Save matrix
  const handleSaveMatrix = async () => {
    if (!selectedTemplate || selectedTemplate.locked) return;

    setMatrixSaving(true);
    try {
      const payloadMatrix = {};
      Object.entries(matrixState).forEach(([modKey, flags]) => {
        const hasAny = FLAGS.some((f) => flags[f.key] === 1);
        if (hasAny) {
          payloadMatrix[modKey] = flags;
        }
      });

      await adminApi.updateTemplateMatrix(selectedTemplate.name, { matrix: payloadMatrix });
      toast(`Matriks izin template '${selectedTemplate.name}' berhasil disimpan.`, 'success');
      setMatrixOverrides(null);
      await loadData(selectedTemplate.name);
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan matriks izin', 'error');
    } finally {
      setMatrixSaving(false);
    }
  };

  // Template creation
  const handleOpenCreateTemplate = () => {
    setNewTemplateName('');
    setNewTemplateBase('');
    setCreateTemplateOpen(true);
  };

  const handleSubmitCreateTemplate = async (e) => {
    e.preventDefault();
    const cleanName = newTemplateName.trim();
    if (!cleanName) {
      toast('Nama template tidak boleh kosong.', 'error');
      return;
    }

    setCreatingTemplate(true);
    try {
      await adminApi.createTemplate({ name: cleanName, base_template: newTemplateBase });
      toast(`Template '${cleanName}' berhasil dibuat.`, 'success');
      setCreateTemplateOpen(false);
      setMatrixOverrides(null);
      await loadData(cleanName);
    } catch (err) {
      toast(err?.message || 'Gagal membuat template peran', 'error');
    } finally {
      setCreatingTemplate(false);
    }
  };

  // Template rename
  const handleOpenRename = (tplName) => {
    setTargetTemplate(tplName);
    setNewRename(tplName);
    setRenameTemplateOpen(true);
  };

  const handleSubmitRename = async (e) => {
    e.preventDefault();
    const cleanName = newRename.trim();
    if (!cleanName || cleanName === targetTemplate) {
      setRenameTemplateOpen(false);
      return;
    }

    setRenamingTemplate(true);
    try {
      const res = await adminApi.renameTemplate(targetTemplate, { new_name: cleanName });
      toast(res?.message || `Template berhasil diubah namanya menjadi '${cleanName}'.`, 'success');
      setRenameTemplateOpen(false);
      setMatrixOverrides(null);
      const nextSelection = selectedTemplateName === targetTemplate ? cleanName : selectedTemplateName;
      await loadData(nextSelection);
    } catch (err) {
      toast(err?.message || 'Gagal mengubah nama template', 'error');
    } finally {
      setRenamingTemplate(false);
    }
  };

  // Template deletion
  const handleDeleteTemplate = async (tpl) => {
    if (tpl.locked) {
      toast('Template bawaan sistem tidak dapat dihapus.', 'info');
      return;
    }

    if (tpl.users_count > 0) {
      toast(`Template '${tpl.name}' masih digunakan oleh ${tpl.users_count} pengguna. Pindahkan pengguna terlebih dahulu.`, 'error');
      return;
    }

    if (!window.confirm(`Yakin ingin menghapus template peran '${tpl.name}'? Tindakan ini tidak dapat dibatalkan.`)) {
      return;
    }

    try {
      await adminApi.deleteTemplate(tpl.name);
      toast(`Template '${tpl.name}' berhasil dihapus.`, 'success');
      setMatrixOverrides(null);
      const nextSelection = selectedTemplateName === tpl.name ? 'Owner' : selectedTemplateName;
      await loadData(nextSelection);
    } catch (err) {
      toast(err?.message || 'Gagal menghapus template peran', 'error');
    }
  };

  // User creation
  const handleOpenCreateUser = () => {
    const selectable = templates.filter((t) => !t.locked);
    const defaultTpl = selectable[0]?.name || templates[0]?.name || '';
    setNewUserData({
      username: '',
      nama: '',
      template_name: defaultTpl,
      worker_kode: '',
      password: '',
    });
    setShowPassword(false);
    setCreateUserOpen(true);
  };

  const handleSubmitCreateUser = async (e) => {
    e.preventDefault();
    const uname = newUserData.username.trim();
    const nama = newUserData.nama.trim();
    const tpl = newUserData.template_name.trim();
    const pwd = newUserData.password;
    const workerKode = newUserData.worker_kode ? newUserData.worker_kode.trim() : null;

    if (!uname || uname.length < 3) {
      toast('Username minimal 3 karakter.', 'error');
      return;
    }
    if (!nama || nama.length < 3) {
      toast('Nama lengkap minimal 3 karakter.', 'error');
      return;
    }
    if (!tpl) {
      toast('Pilih salah satu template peran.', 'error');
      return;
    }
    if (tpl === 'Mandor Lapangan' && !workerKode) {
      toast('Pengguna dengan peran Mandor Lapangan wajib ditautkan ke profil Mandor/Tukang.', 'error');
      return;
    }
    if (!pwd || pwd.length < 8) {
      toast('Kata sandi sementara minimal 8 karakter.', 'error');
      return;
    }

    setCreatingUser(true);
    try {
      await adminApi.createUser({
        username: uname,
        nama: nama,
        template_name: tpl,
        password: pwd,
        worker_kode: workerKode,
      });
      toast(`Pengguna '${uname}' berhasil didaftarkan.`, 'success');
      setCreateUserOpen(false);
      await loadData(selectedTemplateName);
    } catch (err) {
      toast(err?.message || 'Gagal mendaftarkan pengguna baru', 'error');
    } finally {
      setCreatingUser(false);
    }
  };

  const handleSaveWorkerLink = async () => {
    if (!targetLinkUser) return;
    setSavingLinkWorker(true);
    try {
      await adminApi.updateUser(targetLinkUser.id, {
        worker_kode: selectedWorkerKode || '',
      });
      toast(`Tautan mandor untuk '${targetLinkUser.username}' berhasil diperbarui.`, 'success');
      setLinkWorkerOpen(false);
      await loadData(selectedTemplateName);
    } catch (err) {
      toast(err?.message || 'Gagal memperbarui tautan mandor', 'error');
    } finally {
      setSavingLinkWorker(false);
    }
  };

  // Inline user template change
  const handleChangeUserTemplate = async (user, nextTpl) => {
    if (user.role === nextTpl) return;

    try {
      await adminApi.updateUser(user.id, { template_name: nextTpl });
      toast(`Peran pengguna '${user.username}' diubah menjadi '${nextTpl}'.`, 'success');
      await loadData(selectedTemplateName);
    } catch (err) {
      toast(err?.message || 'Gagal mengubah peran pengguna', 'error');
    }
  };

  // Toggle active/inactive user
  const handleToggleUserStatus = async (user) => {
    const willActive = user.is_active === 1 ? 0 : 1;
    const actionLabel = willActive === 1 ? 'mengaktifkan' : 'menonaktifkan';

    if (!window.confirm(`Yakin ingin ${actionLabel} akun pengguna '${user.username}'?`)) {
      return;
    }

    try {
      await adminApi.updateUser(user.id, { is_active: willActive });
      toast(`Pengguna '${user.username}' berhasil di${willActive === 1 ? 'aktifkan' : 'nonaktifkan'}.`, 'success');
      await loadData(selectedTemplateName);
    } catch (err) {
      toast(err?.message || `Gagal ${actionLabel} pengguna`, 'error');
    }
  };

  // Reset password modal
  const handleOpenResetPassword = (u) => {
    setTargetUser(u);
    setTempPassword('');
    setShowResetPassword(false);
    setResetPasswordOpen(true);
  };

  const handleSubmitResetPassword = async (e) => {
    e.preventDefault();
    if (!targetUser) return;
    if (!tempPassword || tempPassword.length < 8) {
      toast('Kata sandi baru minimal 8 karakter.', 'error');
      return;
    }

    setResettingPassword(true);
    try {
      await adminApi.resetUserPassword(targetUser.id, { temp_password: tempPassword });
      toast(`Kata sandi untuk '${targetUser.username}' berhasil diperbarui. Sesi aktif user telah dicabut.`, 'success');
      setResetPasswordOpen(false);
      await loadData(selectedTemplateName);
    } catch (err) {
      toast(err?.message || 'Gagal mereset kata sandi', 'error');
    } finally {
      setResettingPassword(false);
    }
  };

  // Filter users
  const filteredUsers = useMemo(() => {
    const q = userSearch.toLowerCase().trim();
    if (!q) return users;
    return users.filter(
      (u) =>
        (u.username || '').toLowerCase().includes(q) ||
        (u.nama || '').toLowerCase().includes(q) ||
        (u.role || '').toLowerCase().includes(q)
    );
  }, [users, userSearch]);

  if (loading) {
    return (
      <div className="p-12 text-center text-[var(--color-muted)] animate-pulse flex flex-col items-center justify-center space-y-3">
        <svg className="w-8 h-8 animate-spin text-[var(--color-primary)]" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
        </svg>
        <span className="text-sm font-medium">Memuat data pengguna dan template peran...</span>
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-16">
      {/* 12-Column Grid Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        
        {/* ========================================================= */}
        {/* LEFT PANE: ROLE TEMPLATES & MATRIX (level tertinggi saja) */}
        {/* ========================================================= */}
        {canManage && (
        <div className="lg:col-span-6 space-y-6">
          <Card
            title="Template Peran (Hak Akses RBAC)"
            actions={
              <Button
                size="sm"
                variant="primary"
                onClick={handleOpenCreateTemplate}
                className="flex items-center gap-1.5"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
                </svg>
                Template Baru
              </Button>
            }
          >
            <p className="text-xs text-[var(--color-muted)] mb-4">
              Pilih template peran untuk mengonfigurasi matriks kewenangan operasi pada modul-modul sistem. Pengguna yang terikat akan otomatis mewarisi izin ini.
            </p>

            {/* Template List Selector */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
              {templates.map((tpl) => {
                const isSelected = tpl.name === selectedTemplateName;
                return (
                  <div
                    key={tpl.name}
                    onClick={() => handleSelectTemplate(tpl.name)}
                    className={`p-3.5 rounded-xl border transition-all cursor-pointer flex flex-col justify-between ${
                      isSelected
                        ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)] shadow-sm'
                        : 'bg-[var(--color-bg-hover)] border-[var(--color-border)] hover:border-[var(--color-primary)]/40'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-semibold text-sm text-[var(--color-text)] flex items-center gap-1.5">
                          {tpl.name}
                          {tpl.locked && (
                            <span className="text-[10px] uppercase font-bold text-amber-600 dark:text-amber-400 bg-amber-100 dark:bg-amber-950/50 px-1.5 py-0.5 rounded">
                              Terkunci
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-[var(--color-muted)] mt-0.5">
                          {tpl.locked
                            ? `Cerminan hak akses penuh pemilik sistem — ${tpl.users_count} pengguna terikat`
                            : `${tpl.users_count} pengguna terikat`}
                        </div>
                      </div>

                      {/* Rename / Delete for custom templates */}
                      {!tpl.locked && (
                        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                          <button
                            type="button"
                            title="Ubah Nama Template"
                            onClick={() => handleOpenRename(tpl.name)}
                            className="p-1 text-[var(--color-muted)] hover:text-[var(--color-text)] rounded hover:bg-[var(--color-border)]/50 transition-colors"
                          >
                            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                            </svg>
                          </button>
                          <button
                            type="button"
                            title="Hapus Template"
                            onClick={() => handleDeleteTemplate(tpl)}
                            className="p-1 text-[var(--color-muted)] hover:text-red-500 rounded hover:bg-red-500/10 transition-colors"
                          >
                            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                            </svg>
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Matrix Editor Sub-Card */}
            <div className="border-t border-[var(--color-border)] pt-4 mt-4">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
                <div>
                  <h4 className="font-semibold text-sm text-[var(--color-text)] flex items-center gap-2">
                    Matriks Izin: <span className="text-[var(--color-primary)]">{selectedTemplateName}</span>
                    {selectedTemplate?.locked && (
                      <span className="text-xs font-normal text-[var(--color-muted)]">
                        (Hak akses penuh bawaan sistem)
                      </span>
                    )}
                  </h4>
                </div>

                {!selectedTemplate?.locked && (
                  <div className="flex items-center gap-2">
                    {matrixDirty && (
                      <span className="text-xs text-amber-500 font-medium">Belum disimpan</span>
                    )}
                    <Button
                      size="sm"
                      variant="primary"
                      onClick={handleSaveMatrix}
                      loading={matrixSaving}
                      disabled={!matrixDirty || matrixSaving}
                    >
                      Simpan Matriks
                    </Button>
                  </div>
                )}
              </div>

              {/* Static Hint Box */}
              <div className="p-3 bg-[var(--color-blue-light)]/40 dark:bg-indigo-950/30 border border-[var(--color-info)]/30 rounded-xl mb-4 text-xs text-[var(--color-text)] flex items-start gap-2.5">
                <svg className="w-4 h-4 text-[var(--color-info)] shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>
                  <strong>Petunjuk Modul:</strong> Modul <code>admin</code> juga membuka halaman Master Data & alat Admin Tools.
                </span>
              </div>

              {/* Matrix Table */}
              <div className="overflow-x-auto rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)]/50">
                <table className="w-full text-xs text-left border-collapse">
                  <thead className="bg-[var(--color-bg-hover)] text-[var(--color-text)] border-b border-[var(--color-border)]">
                    <tr>
                      <th className="p-2.5 font-semibold">Modul Aplikasi</th>
                      {FLAGS.map((f) => (
                        <th
                          key={f.key}
                          className="p-2.5 font-semibold text-center whitespace-nowrap cursor-pointer hover:text-[var(--color-primary)]"
                          title={`Klik untuk centang/hapus semua kolom ${f.label}`}
                          onClick={() => handleToggleColumnFlag(f.key)}
                        >
                          {f.label}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--color-border)]">
                    {moduleKeys.map((m) => {
                      const modRow = matrixState[m.module_key] || {};
                      const isLocked = selectedTemplate?.locked;
                      return (
                        <tr
                          key={m.module_key}
                          className="hover:bg-[var(--color-bg-hover)]/60 transition-colors"
                        >
                          <td className="p-2.5 font-medium text-[var(--color-text)]">
                            <div
                              className="cursor-pointer hover:underline"
                              title="Klik untuk centang semua izin modul ini"
                              onClick={() => handleToggleModuleRow(m.module_key)}
                            >
                              {m.label}
                              <span className="text-[10px] text-[var(--color-muted)] block font-mono">
                                {m.module_key}
                              </span>
                            </div>
                          </td>
                          {FLAGS.map((f) => {
                            const isChecked = modRow[f.key] === 1;
                            return (
                              <td key={f.key} className="p-2.5 text-center">
                                <input
                                  type="checkbox"
                                  disabled={isLocked}
                                  checked={isLocked ? true : isChecked}
                                  onChange={() => handleToggleFlag(m.module_key, f.key)}
                                  className="w-4 h-4 rounded text-[var(--color-primary)] border-[var(--color-border)] focus:ring-[var(--color-primary)] cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
                                />
                              </td>
                            );
                          })}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </Card>
        </div>
        )}

        {/* ========================================================= */}
        {/* RIGHT PANE: USERS MANAGEMENT (bawahan untuk non-reserved) */}
        {/* ========================================================= */}
        <div className={`${canManage ? 'lg:col-span-6' : 'lg:col-span-12'} space-y-6`}>
          <Card
            title="Daftar Pengguna Sistem"
            actions={
              canManage ? (
                <Button
                  size="sm"
                  variant="primary"
                  onClick={handleOpenCreateUser}
                  className="flex items-center gap-1.5"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M18 9v3m0 0v3m0-3h3m-3 0h-3m-2-5a4 4 0 11-8 0 4 4 0 018 0zM3 20a6 6 0 0112 0v1H3v-1z" />
                  </svg>
                  Tambah Pengguna
                </Button>
              ) : undefined
            }
          >
            <p className="text-xs text-[var(--color-muted)] mb-4">
              {canManage
                ? 'Kelola akun staf operasional, kaitkan ke template peran, ubah kata sandi, serta kontrol status aktifasi login.'
                : 'Anda melihat daftar pengguna di bawah level Anda (read-only). Pengaturan akun dilakukan oleh level tertinggi (Owner/Admin).'}
            </p>

            {/* Search Box */}
            <div className="mb-4">
              <input
                type="text"
                placeholder="Cari berdasarkan nama, username, atau peran..."
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
                className="w-full text-xs px-3.5 py-2.5 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] placeholder-[var(--color-muted)] focus:outline-none focus:border-[var(--color-primary)]"
              />
            </div>

            {/* Users Table */}
            <div className="overflow-x-auto rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)]/50">
              <table className="w-full text-xs text-left border-collapse">
                <thead className="bg-[var(--color-bg-hover)] text-[var(--color-text)] border-b border-[var(--color-border)]">
                  <tr>
                    <th className="p-2.5 font-semibold">Pengguna</th>
                    <th className="p-2.5 font-semibold">Template Peran</th>
                    <th className="p-2.5 font-semibold text-center">Status</th>
                    <th className="p-2.5 font-semibold text-right">Aksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {filteredUsers.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="p-6 text-center text-[var(--color-muted)]">
                        {userSearch
                          ? 'Tidak ada pengguna yang cocok dengan kriteria pencarian.'
                          : canManage
                            ? 'Belum ada pengguna terdaftar.'
                            : 'Belum ada pengguna di bawah level Anda yang dapat ditampilkan.'}
                      </td>
                    </tr>
                  ) : (
                    filteredUsers.map((u) => {
                      // Identitas pemilik sistem: role reserved ('owner'/'admin')
                      // — konsisten dengan RESERVED_ROLES di backend. Akun ini
                      // ditampilkan sebagai IDENTITAS (badge terkunci), bukan
                      // sebagai template peran yang bisa diubah.
                      const roleLc = (u.role || '').trim().toLowerCase();
                      const isReservedUser =
                        roleLc === 'owner' || roleLc === 'admin' || (u.username || '').toLowerCase() === 'admin';
                      return (
                        <tr key={u.id} className="hover:bg-[var(--color-bg-hover)]/60 transition-colors">
                          <td className="p-2.5">
                            <div className="font-medium text-[var(--color-text)]">{u.nama}</div>
                            <div className="text-[10px] text-[var(--color-muted)] font-mono">@{u.username}</div>
                            {u.worker_kode && (
                              <div className="mt-1 inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 font-medium">
                                <span>👷 Mandor:</span>
                                <span>{u.worker_nama ? `${u.worker_nama} (${u.worker_kode})` : u.worker_kode}</span>
                              </div>
                            )}
                          </td>
                          <td className="p-2.5">
                            {isReservedUser ? (
                              <span
                                className="font-semibold text-amber-600 dark:text-amber-400 bg-amber-100 dark:bg-amber-950/50 px-2 py-0.5 rounded text-[11px]"
                                title="Akun pemilik sistem — hak akses penuh, tidak dapat diubah"
                              >
                                🔒 Pemilik Sistem
                              </span>
                            ) : canManage ? (
                              <select
                                value={u.role || ''}
                                onChange={(e) => handleChangeUserTemplate(u, e.target.value)}
                                className="text-xs bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg px-2 py-1 text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)] cursor-pointer"
                              >
                                {templates
                                  .filter((t) => !t.locked)
                                  .map((t) => (
                                    <option key={t.name} value={t.name}>
                                      {t.name}
                                    </option>
                                  ))}
                              </select>
                            ) : (
                              <span className="text-xs text-[var(--color-text)]">{u.role}</span>
                            )}
                          </td>
                          <td className="p-2.5 text-center">
                            {u.is_active === 1 ? (
                              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400">
                                Aktif
                              </span>
                            ) : (
                              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400">
                                Nonaktif
                              </span>
                            )}
                          </td>
                          <td className="p-2.5 text-right whitespace-nowrap">
                            {canManage ? (
                              <div className="inline-flex items-center gap-1.5">
                                {!isReservedUser && (
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setTargetLinkUser(u);
                                      setSelectedWorkerKode(u.worker_kode || '');
                                      setLinkWorkerOpen(true);
                                    }}
                                    className="px-2 py-1 text-[11px] font-medium rounded-lg bg-[var(--color-bg-hover)] border border-[var(--color-border)] text-[var(--color-text)] hover:border-amber-500 hover:text-amber-600 transition-colors"
                                    title="Tautkan profil Mandor/Tukang"
                                  >
                                    👷 {u.worker_kode ? 'Ubah Mandor' : 'Tautkan Mandor'}
                                  </button>
                                )}

                                <button
                                  type="button"
                                  onClick={() => handleOpenResetPassword(u)}
                                  className="px-2 py-1 text-[11px] font-medium rounded-lg bg-[var(--color-bg-hover)] border border-[var(--color-border)] text-[var(--color-text)] hover:border-[var(--color-primary)] hover:text-[var(--color-primary)] transition-colors"
                                >
                                  Reset Sandi
                                </button>

                                {!isReservedUser && (
                                  <button
                                    type="button"
                                    onClick={() => handleToggleUserStatus(u)}
                                    className={`px-2 py-1 text-[11px] font-medium rounded-lg border transition-colors ${
                                      u.is_active === 1
                                        ? 'text-red-600 dark:text-red-400 border-red-200 dark:border-red-900/50 hover:bg-red-50 dark:hover:bg-red-950/30'
                                        : 'text-emerald-600 dark:text-emerald-400 border-emerald-200 dark:border-emerald-900/50 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'
                                    }`}
                                  >
                                    {u.is_active === 1 ? 'Nonaktifkan' : 'Aktifkan'}
                                  </button>
                                )}
                              </div>
                            ) : (
                              <span className="text-[var(--color-muted)]">—</span>
                            )}
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>

      {/* ========================================================= */}
      {/* MODAL: CREATE TEMPLATE */}
      {/* ========================================================= */}
      <Modal
        isOpen={createTemplateOpen}
        onClose={() => setCreateTemplateOpen(false)}
        title="Buat Template Peran Baru"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setCreateTemplateOpen(false)}>
              Batal
            </Button>
            <Button
              variant="primary"
              onClick={handleSubmitCreateTemplate}
              loading={creatingTemplate}
            >
              Simpan Template
            </Button>
          </div>
        }
      >
        <form onSubmit={handleSubmitCreateTemplate} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Nama Template <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              placeholder="Contoh: Kasir Cabang, Auditor Internal, Staff Gudang"
              value={newTemplateName}
              onChange={(e) => setNewTemplateName(e.target.value)}
              className="w-full px-3.5 py-2.5 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
              autoFocus
              required
            />
            <p className="text-[11px] text-[var(--color-muted)] mt-1">
              Nama tidak boleh diawali dengan <code>TPL:</code> dan tidak boleh menggunakan nama sistem khusus (admin, owner).
            </p>
          </div>
          <div className="mb-3">
            <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
              Buat berdasarkan posisi template (opsional)
            </label>
            <select
              value={newTemplateBase}
              onChange={(e) => setNewTemplateBase(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] text-sm text-[var(--color-text)]"
            >
              <option value="">Kosong (atur sendiri dari nol)</option>
              {templates.filter((t) => !t.locked).map((t) => (
                <option key={t.name} value={t.name}>{t.name}</option>
              ))}
            </select>
          </div>
        </form>
      </Modal>

      {/* ========================================================= */}
      {/* MODAL: RENAME TEMPLATE */}
      {/* ========================================================= */}
      <Modal
        isOpen={renameTemplateOpen}
        onClose={() => setRenameTemplateOpen(false)}
        title="Ubah Nama Template Peran"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setRenameTemplateOpen(false)}>
              Batal
            </Button>
            <Button
              variant="primary"
              onClick={handleSubmitRename}
              loading={renamingTemplate}
            >
              Simpan Perubahan
            </Button>
          </div>
        }
      >
        <form onSubmit={handleSubmitRename} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Nama Baru untuk '{targetTemplate}' <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={newRename}
              onChange={(e) => setNewRename(e.target.value)}
              className="w-full px-3.5 py-2.5 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
              autoFocus
              required
            />
            <p className="text-[11px] text-[var(--color-muted)] mt-1">
              Mengubah nama template akan otomatis memperbarui peran seluruh pengguna yang sedang terikat ke template ini.
            </p>
          </div>
        </form>
      </Modal>

      {/* ========================================================= */}
      {/* MODAL: CREATE USER */}
      {/* ========================================================= */}
      <Modal
        isOpen={createUserOpen}
        onClose={() => setCreateUserOpen(false)}
        title="Daftarkan Pengguna Baru"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setCreateUserOpen(false)}>
              Batal
            </Button>
            <Button
              variant="primary"
              onClick={handleSubmitCreateUser}
              loading={creatingUser}
            >
              Buat Pengguna
            </Button>
          </div>
        }
      >
        <form onSubmit={handleSubmitCreateUser} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Username <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              placeholder="Contoh: kasir_jkt, budi.santoso"
              value={newUserData.username}
              onChange={(e) => setNewUserData({ ...newUserData, username: e.target.value })}
              className="w-full px-3.5 py-2 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
              required
            />
            <p className="text-[10px] text-[var(--color-muted)] mt-0.5">
              Minimal 3 karakter, alfanumerik.
            </p>
          </div>

          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Nama Lengkap <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              placeholder="Contoh: Budi Santoso"
              value={newUserData.nama}
              onChange={(e) => setNewUserData({ ...newUserData, nama: e.target.value })}
              className="w-full px-3.5 py-2 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
              required
            />
          </div>

          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Template Peran <span className="text-red-500">*</span>
            </label>
            <select
              value={newUserData.template_name}
              onChange={(e) => setNewUserData({ ...newUserData, template_name: e.target.value })}
              className="w-full px-3.5 py-2 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
              required
            >
              {templates
                .filter((t) => !t.locked)
                .map((t) => (
                  <option key={t.name} value={t.name}>
                    {t.name}
                  </option>
                ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Tautkan Mandor / Tukang {newUserData.template_name === 'Mandor Lapangan' ? <span className="text-red-500">* (Wajib untuk Mandor Lapangan)</span> : <span className="text-[var(--color-muted)] font-normal">(Opsional)</span>}
            </label>
            <select
              value={newUserData.worker_kode}
              onChange={(e) => setNewUserData({ ...newUserData, worker_kode: e.target.value })}
              className="w-full px-3.5 py-2 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
            >
              <option value="">-- Tidak Ditautkan (Bukan Mandor Lapangan) --</option>
              {workers.map((w) => (
                <option key={w.kode} value={w.kode}>
                  {w.nama} ({w.kode}) {w.keahlian ? `- ${w.keahlian}` : ''}
                </option>
              ))}
            </select>
            <p className="text-[10px] text-[var(--color-muted)] mt-0.5">
              Khusus akun Mandor Lapangan, penautan ini memastikan mandor hanya dapat melihat kelompok tukang yang dipimpinnya.
            </p>
          </div>

          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Kata Sandi Sementara <span className="text-red-500">*</span>
            </label>
            <div className="relative">
              <input
                type={showPassword ? 'text' : 'password'}
                placeholder="Minimal 8 karakter"
                value={newUserData.password}
                onChange={(e) => setNewUserData({ ...newUserData, password: e.target.value })}
                className="w-full px-3.5 py-2 pr-10 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute inset-y-0 right-0 px-3 flex items-center text-[var(--color-muted)] hover:text-[var(--color-text)]"
              >
                {showPassword ? (
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                  </svg>
                ) : (
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                )}
              </button>
            </div>
          </div>
        </form>
      </Modal>

      {/* ========================================================= */}
      {/* MODAL: RESET PASSWORD */}
      {/* ========================================================= */}
      <Modal
        isOpen={resetPasswordOpen}
        onClose={() => setResetPasswordOpen(false)}
        title="Reset Kata Sandi Pengguna"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setResetPasswordOpen(false)}>
              Batal
            </Button>
            <Button
              variant="primary"
              onClick={handleSubmitResetPassword}
              loading={resettingPassword}
            >
              Simpan Kata Sandi Baru
            </Button>
          </div>
        }
      >
        <form onSubmit={handleSubmitResetPassword} className="space-y-4 text-xs">
          <div className="p-3 bg-[var(--color-bg-hover)] rounded-xl border border-[var(--color-border)]">
            <div className="text-[var(--color-muted)] text-[11px]">Pengguna Target:</div>
            <div className="font-semibold text-sm text-[var(--color-text)]">{targetUser?.nama}</div>
            <div className="text-[11px] text-[var(--color-muted)] font-mono">@{targetUser?.username}</div>
          </div>

          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Kata Sandi Baru <span className="text-red-500">*</span>
            </label>
            <div className="relative">
              <input
                type={showResetPassword ? 'text' : 'password'}
                placeholder="Minimal 8 karakter"
                value={tempPassword}
                onChange={(e) => setTempPassword(e.target.value)}
                className="w-full px-3.5 py-2 pr-10 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
                autoFocus
                required
              />
              <button
                type="button"
                onClick={() => setShowResetPassword(!showResetPassword)}
                className="absolute inset-y-0 right-0 px-3 flex items-center text-[var(--color-muted)] hover:text-[var(--color-text)]"
              >
                {showResetPassword ? (
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                  </svg>
                ) : (
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                )}
              </button>
            </div>
            <p className="text-[11px] text-[var(--color-muted)] mt-1">
              Mereset kata sandi akan otomatis mencabut seluruh sesi login aktif pengguna ini demi keamanan.
            </p>
          </div>
        </form>
      </Modal>

      {/* ========================================================= */}
      {/* MODAL: LINK WORKER / MANDOR */}
      {/* ========================================================= */}
      <Modal
        isOpen={linkWorkerOpen}
        onClose={() => setLinkWorkerOpen(false)}
        title="Tautkan Profil Mandor / Tukang"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setLinkWorkerOpen(false)}>
              Batal
            </Button>
            <Button
              variant="primary"
              onClick={handleSaveWorkerLink}
              loading={savingLinkWorker}
            >
              Simpan Tautan
            </Button>
          </div>
        }
      >
        <div className="space-y-4 text-xs">
          <div className="p-3 bg-[var(--color-bg-hover)] rounded-xl border border-[var(--color-border)]">
            <div className="text-[var(--color-muted)] text-[11px]">Pengguna Target:</div>
            <div className="font-semibold text-sm text-[var(--color-text)]">{targetLinkUser?.nama}</div>
            <div className="text-[11px] text-[var(--color-muted)] font-mono">
              @{targetLinkUser?.username} — Peran: {targetLinkUser?.role}
            </div>
          </div>

          <div>
            <label className="block font-semibold text-[var(--color-text)] mb-1">
              Pilih Profil Mandor / Tukang
            </label>
            <select
              value={selectedWorkerKode}
              onChange={(e) => setSelectedWorkerKode(e.target.value)}
              className="w-full px-3.5 py-2.5 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-xl text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
            >
              <option value="">-- Tidak Ditautkan (Bukan Mandor Lapangan) --</option>
              {workers.map((w) => (
                <option key={w.kode} value={w.kode}>
                  {w.nama} ({w.kode}) {w.keahlian ? `- ${w.keahlian}` : ''}
                </option>
              ))}
            </select>
            <p className="text-[11px] text-[var(--color-muted)] mt-1.5">
              Penautan ini menentukan grup pekerja mana yang dapat dilihat dan dicatat kehadirannya saat pengguna membuka Mode Lapangan.
            </p>
          </div>
        </div>
      </Modal>
    </div>
  );
}
