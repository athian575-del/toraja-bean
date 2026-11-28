# Lampiran 02 — Peta Frontend, Status FROZEN/IsReadOnly, AuthContext, & `SaldoAwalPage.jsx`

Berkas ini memuat output `Select-String` di `frontend-v2/src/`, cek `00_SYSTEMATRIBUT\frozen_list.txt` & atribut `IsReadOnly`, kutipan `AuthContext.jsx` & `auth.js`, cuplikan pola modal unlock di `TutupBukuPage.jsx`, serta isi utuh verbatim `frontend-v2/src/pages/SaldoAwalPage.jsx` (baris 1–515, tanpa `...`).

---

## 1. Output `Select-String` (`Langkah 2.1`)

### Pencarian `"saldo-awal"` di `frontend-v2/src/`
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\App.jsx:204:           <Route path="saldo-awal" element={<RequireModuleRoute moduleKey="coa_saldo_awal"><SaldoAwalPage /></RequireModuleRoute>} />
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\admin.js:11:   templateSaldoAwal: () => downloadFile('/admin/template-saldo-awal', 'template_saldo_awal.xlsx'),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\admin.js:12:   importSaldoAwal: (file) => uploadFile('/admin/import-saldo-awal', file),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\data\sidebar.json:877:           "nav_id": "nav-saldo-awal",
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\data\sidebar.json:881:               "saldo-awal"
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:12: const getSaldoAwal = (periode) => GET(`/saldo-awal${periode ? '?periode=' + periode : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:13: const saveSaldoAwalBatch = (body) => POST('/saldo-awal/batch', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:14: const lockSaldoAwal = (periode) => POST(`/saldo-awal/lock?periode=${encodeURIComponent(periode)}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:369:               await exportMasterDataPdf('saldo-awal');
```

### Pencarian `"period_unlock"` di `frontend-v2/src/`
```text
(kosong — 0 kecocokan)
```

### Pencarian `"permission_|period_lock|unlock"` di `frontend-v2/src/`
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\AccountingSettingsTab.jsx:70:       const confirmUnlock = window.confirm(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\AccountingSettingsTab.jsx:73:       if (!confirmUnlock) return;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:20:   const [unlockModal, setUnlockModal] = useState({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:150:     // actionStr: 'lock', 'approve', 'unlock'
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:151:     const reasonToSend = customReason !== null ? customReason : unlockModal.reason;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:153:     if (actionStr === 'unlock' && !reasonToSend.trim()) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:175:         body: actionStr === 'unlock' ? JSON.stringify({ unlock_reason: reasonToSend }) : '{}'
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:213:       } else if (actionStr === 'unlock') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:228:       if (actionStr === 'unlock') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:229:         setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:538:                     {p.unlocked_by && (
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:540:                         Dibuka ulang: <strong>{p.unlocked_by}</strong>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:598:                               onClick={() => setUnlockModal({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:632:                             onClick={() => setUnlockModal({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:946:         isOpen={unlockModal.isOpen}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:947:         onClose={() => setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' })}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:948:         title={unlockModal.status === 'PENDING_APPROVAL' ? `❌ Tolak Pengajuan: Periode ${unlockModal.periode}` : `🔓 Buka Kembali: Periode ${unlockModal.periode}`}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:953:             {unlockModal.status === 'PENDING_APPROVAL' 
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:966:               value={unlockModal.reason}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:967:               onChange={e => setUnlockModal(prev => ({ ...prev, reason: e.target.value }))}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:975:               onClick={() => setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' })}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:981:               disabled={!unlockModal.reason.trim() || actionLoading != null}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:982:               loading={actionLoading === `unlock-${unlockModal.periode}`}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:983:               onClick={() => handleAction(unlockModal.periode, 'unlock', unlockModal.reason)}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:985:               {unlockModal.status === 'PENDING_APPROVAL' ? 'Konfirmasi Tolak Pengajuan' : 'Konfirmasi Buka Kembali'}
```

---

## 2. Status `FROZEN` & `IsReadOnly` (`Langkah 2.2`)

### Pencarian `00_SYSTEMATRIBUT\frozen_list.txt`
```text
C:\Users\athia\Documents\00CEPLOK 1\00_SYSTEMATRIBUT\frozen_list.txt:32: routes\coa_api.py
C:\Users\athia\Documents\00CEPLOK 1\00_SYSTEMATRIBUT\frozen_list.txt:34: frontend-v2\src\pages\TutupBukuPage.jsx
C:\Users\athia\Documents\00CEPLOK 1\00_SYSTEMATRIBUT\frozen_list.txt:86: routes\saldo_awal_api.py
```

### Pengecekan Atribut OS `IsReadOnly`
```text
routes\saldo_awal_api.py | EXISTS | IsReadOnly=False
frontend-v2\src\pages\SaldoAwalPage.jsx | EXISTS | IsReadOnly=False
frontend-v2\src\context\AuthContext.jsx | EXISTS | IsReadOnly=False
```

---

## 3. `AuthContext.jsx`, `auth.js`, `reports.js` (Ekspor PDF), & Pola `TutupBukuPage.jsx`

### `frontend-v2/src/context/AuthContext.jsx` (Baris 1–125, Utuh)

```jsx
   1: import { createContext, useContext, useState, useEffect, useCallback } from 'react';
   2: import {
   3:   me, login as apiLogin, logout as apiLogout,
   4:   overrideAdmin as apiOverrideAdmin, refreshTokenSession as apiRefreshToken,
   5:   heartbeat as apiHeartbeat,
   6: } from '../api/auth';
   7: import { EventBus, EVENTS } from '../services/EventBus';
   8: 
   9: const AuthContext = createContext(null);
  10: 
  11: export function AuthProvider({ children }) {
  12:   const [user, setUser] = useState(null);
  13:   const [token, setToken] = useState(localStorage.getItem('gl_token') || null);
  14:   const [loading, setLoading] = useState(true);
  15:   const [sessionExpired, setSessionExpired] = useState(false);
  16: 
  17:   useEffect(() => {
  18:     async function checkAuth() {
  19:       const storedToken = localStorage.getItem('gl_token');
  20:       if (storedToken) {
  21:         try {
  22:           const userData = await me();
  23:           setUser(userData);
  24:           setToken(storedToken);
  25:         } catch {
  26:           apiLogout();
  27:           setUser(null);
  28:           setToken(null);
  29:         }
  30:       }
  31:       setLoading(false);
  32:     }
  33:     checkAuth();
  34:   }, []);
  35: 
  36:   // Listen to honest 401 failure: show session overlay without page reload
  37:   useEffect(() => {
  38:     const unsub = EventBus.on(EVENTS.REQUIRE_LOGIN, () => {
  39:       setSessionExpired(true);
  40:     });
  41:     return unsub;
  42:   }, []);
  43: 
  44:   // Heartbeat interval: rolling session every 30 minutes
  45:   // only when visible, authenticated, and not quarantined.
  46:   useEffect(() => {
  47:     if (!token || !user || user.is_quarantined || window.__quarantineSession) {
  48:       return undefined;
  49:     }
  50: 
  51:     const intervalMs = 30 * 60 * 1000;
  52:     const intervalId = setInterval(async () => {
  53:       if (document.visibilityState === 'visible' && !sessionExpired) {
  54:         try {
  55:           const freshData = await apiHeartbeat();
  56:           if (freshData?.token) {
  57:             setToken(freshData.token);
  58:           }
  59:         } catch {
  60:           // If heartbeat fails, client.js handles silent refresh or triggers REQUIRE_LOGIN
  61:         }
  62:       }
  63:     }, intervalMs);
  64: 
  65:     return () => clearInterval(intervalId);
  66:   }, [token, user, sessionExpired]);
  67: 
  68:   // applySession: satu pintu untuk semua penerbitan sesi (login, override-admin,
  69:   // refresh-token, heartbeat) — flag onboarding (must_handover / is_quarantined)
  70:   // dan zona_waktu selalu ikut tersimpan di state.
  71:   const applySession = useCallback((data) => {
  72:     if (!data?.token) return data;
  73:     setToken(data.token);
  74:     setUser({
  75:       username: data.username,
  76:       role: data.role,
  77:       worker_kode: data.worker_kode || data.anchor_1 || null,
  78:       effective_permissions: data.effective_permissions ?? null,
  79:       nama: data.nama,
  80:       access_scope: data.access_scope,
  81:       branch_id: data.branch_id,
  82:       zona_waktu: data.zona_waktu || 'Asia/Jakarta',
  83:       must_handover: !!data.must_handover,
  84:       is_quarantined: !!data.is_quarantined,
  85:     });
  86:     return data;
  87:   }, []);
  88: 
  89:   const login = async (username, password) => {
  90:     const data = await apiLogin(username, password);
  91:     applySession(data);
  92:     setSessionExpired(false);
  93:     return data;
  94:   };
  95: 
  96:   const overrideAdmin = async (username, nama, password) =>
  97:     applySession(await apiOverrideAdmin(username, nama, password));
  98: 
  99:   const refreshSession = async () => applySession(await apiRefreshToken());
 100: 
 101:   const clearSessionExpired = () => setSessionExpired(false);
 102: 
 103:   const logout = () => {
 104:     apiLogout();
 105:     setToken(null);
 106:     setUser(null);
 107:     setSessionExpired(false);
 108:   };
 109: 
 110:   return (
 111:     <AuthContext.Provider value={{
 112:       token, user, loading, login, logout,
 113:       overrideAdmin, refreshSession, isAuthenticated: !!token,
 114:       sessionExpired, clearSessionExpired,
 115:       zona_waktu: user?.zona_waktu || 'Asia/Jakarta',
 116:     }}>
 117:       {children}
 118:     </AuthContext.Provider>
 119:   );
 120: }
 121: 
 122: // eslint-disable-next-line react-refresh/only-export-components
 123: export function useAuth() {
 124:   return useContext(AuthContext);
 125: }
```

### `frontend-v2/src/pages/TutupBukuPage.jsx` — Cuplikan Pola Modal & Aksi Unlock (Baris 19–25, 149–177, 621–642, 944–989)

```jsx
  19:   // Modal Alasan Pembukaan / Penolakan Kunci (Buka Kembali / Tolak)
  20:   const [unlockModal, setUnlockModal] = useState({
  21:     isOpen: false,
  22:     periode: '',
  23:     status: '',
  24:     reason: ''
  25:   });
```

```jsx
 149:   const handleAction = async (periode, actionStr, customReason = null) => {
 150:     // actionStr: 'lock', 'approve', 'unlock'
 151:     const reasonToSend = customReason !== null ? customReason : unlockModal.reason;
 152: 
 153:     if (actionStr === 'unlock' && !reasonToSend.trim()) {
 154:       showMessage('error', 'Alasan pembukaan kembali atau penolakan wajib diisi.');
 155:       return;
 156:     }
 157: 
 158:     const confirmMsg = actionStr === 'lock' 
 159:       ? `Ajukan kunci periode ${periode} untuk persetujuan pimpinan (Owner)?\n\nSetelah diajukan, transaksi pada bulan ini dibekukan sementara hingga disetujui.` 
 160:       : actionStr === 'approve' 
 161:       ? `Setujui penguncian permanen periode ${periode}?\n\nPastikan periode bulan sebelumnya sudah berstatus LOCKED.` 
 162:       : `Buka kembali periode ${periode}? Ini memerlukan alasan tertulis resmi.`;
 163:       
 164:     if (!window.confirm(confirmMsg)) return;
 165: 
 166:     setActionLoading(`${actionStr}-${periode}`);
 167:     clearMessage();
 168:     try {
 169:       const res = await fetch(`/api/periods/${periode}/${actionStr}`, {
 170:         method: 'PUT',
 171:         headers: {
 172:           'Content-Type': 'application/json',
 173:           'Authorization': `Bearer ${localStorage.getItem('gl_token')}`
 174:         },
 175:         body: actionStr === 'unlock' ? JSON.stringify({ unlock_reason: reasonToSend }) : '{}'
 176:       });
```

```jsx
 621:                       {/* 3. KONDISI STATUS LOCKED */}
 622:                       {p.status === 'LOCKED' && (
 623:                         <div className="flex items-center justify-end gap-2">
 624:                           <span className="text-xs text-[var(--color-red)] font-semibold flex items-center gap-1">
 625:                             <span>🔒</span> Buku Tertutup
 626:                           </span>
 627:                           <Button 
 628:                             variant="secondary" 
 629:                             className="text-xs py-1 px-2.5 text-[var(--color-red)] border-[var(--color-red)]/40 hover:bg-[var(--color-red-light)]"
 630:                             disabled={actionLoading != null || hasLaterLocked}
 631:                             title={hasLaterLocked ? "Tidak dapat dibuka kembali: Periode di atasnya masih ditutup. Buka periode terbaru terlebih dahulu." : ""}
 632:                             onClick={() => setUnlockModal({
 633:                               isOpen: true,
 634:                               periode: p.periode,
 635:                               status: 'LOCKED',
 636:                               reason: ''
 637:                             })}
 638:                           >
 639:                             🔓 Buka Kembali
 640:                           </Button>
 641:                         </div>
 642:                       )}
```

```jsx
 944:       {/* MODAL KONFIRMASI ALASAN PENOLAKAN / PEMBUKAAN KEMBALI */}
 945:       <Modal
 946:         isOpen={unlockModal.isOpen}
 947:         onClose={() => setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' })}
 948:         title={unlockModal.status === 'PENDING_APPROVAL' ? `❌ Tolak Pengajuan: Periode ${unlockModal.periode}` : `🔓 Buka Kembali: Periode ${unlockModal.periode}`}
 949:         size="md"
 950:       >
 951:         <div className="space-y-4">
 952:           <div className="p-3 bg-[var(--color-amber-light)]/20 border border-[var(--color-amber)]/40 rounded-lg text-xs text-[var(--color-amber-dark)]">
 953:             {unlockModal.status === 'PENDING_APPROVAL' 
 954:               ? 'Menolak pengajuan ini akan mengembalikan status periode menjadi OPEN sehingga transaksi dapat diedit atau ditambah kembali.' 
 955:               : 'Membuka kembali periode yang sudah terkunci (LOCKED) adalah tindakan berisiko tinggi terhadap laporan keuangan. Alasan audit resmi wajib diisi.'}
 956:           </div>
 957: 
 958:           <div>
 959:             <label className="block text-xs font-bold text-[var(--color-text)] mb-1.5">
 960:               Alasan Resmi (Wajib dicatat ke Jejak Audit):
 961:             </label>
 962:             <textarea 
 963:               rows="3"
 964:               className="w-full px-3 py-2 border rounded text-xs border-[var(--color-border)] focus:border-[var(--color-primary)] bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none"
 965:               placeholder="Contoh: Koreksi transaksi yang keliru / pengajuan salah klik..."
 966:               value={unlockModal.reason}
 967:               onChange={e => setUnlockModal(prev => ({ ...prev, reason: e.target.value }))}
 968:               autoFocus
 969:             />
 970:           </div>
 971: 
 972:           <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
 973:             <Button 
 974:               variant="secondary" 
 975:               onClick={() => setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' })}
 976:             >
 977:               Batal
 978:             </Button>
 979:             <Button 
 980:               variant="danger" 
 981:               disabled={!unlockModal.reason.trim() || actionLoading != null}
 982:               loading={actionLoading === `unlock-${unlockModal.periode}`}
 983:               onClick={() => handleAction(unlockModal.periode, 'unlock', unlockModal.reason)}
 984:             >
 985:               {unlockModal.status === 'PENDING_APPROVAL' ? 'Konfirmasi Tolak Pengajuan' : 'Konfirmasi Buka Kembali'}
 986:             </Button>
 987:           </div>
 988:         </div>
 989:       </Modal>
```

---

## 4. `frontend-v2/src/pages/SaldoAwalPage.jsx` (Baris 1–515, Utuh)

*(Catatan: helper API `/saldo-awal` ditulis inline pada baris 12–14 di file ini; tidak ada file API client terpisah selain `admin.js:11-12` untuk template/import Excel dan `reports.js:105-106` untuk ekspor PDF master-data.)*

```jsx
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput } from '../components/ui';
   3: import { useState, useEffect, useCallback } from 'react';
   4: import { Card, DataTable, Button, Modal } from '../components/ui';
   5: import CoaSelect from '../components/CoaSelect';
   6: import { useToast } from '../context/ToastContext';
   7: import { GET, POST } from '../api/client';
   8: import { getCoaList } from '../api/coa';
   9: import { exportMasterDataPdf } from '../api/reports';
  10: 
  11: // ── API helpers inline untuk saldo awal (PSAK Zero-Sum Batch Contract)
  12: const getSaldoAwal = (periode) => GET(`/saldo-awal${periode ? '?periode=' + periode : ''}`);
  13: const saveSaldoAwalBatch = (body) => POST('/saldo-awal/batch', body);
  14: const lockSaldoAwal = (periode) => POST(`/saldo-awal/lock?periode=${encodeURIComponent(periode)}`);
  15: 
  16: const toSenInt = (v) => {
  17:   if (v === null || v === undefined) return 0;
  18:   let s = String(v).trim();
  19:   if (!s) return 0;
  20:   if (s.startsWith('-')) return NaN;
  21: 
  22:   let normalized = s;
  23:   if (normalized.includes(',')) {
  24:     // Format Indonesia: "1.250.000,50" -> "1250000.50"
  25:     normalized = normalized.replace(/\./g, '').replace(',', '.');
  26:   } else if ((normalized.match(/\./g) || []).length > 1) {
  27:     // Ribuan bertitik tanpa desimal: "1.250.000" -> "1250000"
  28:     normalized = normalized.replace(/\./g, '');
  29:   }
  30: 
  31:   const m = normalized.match(/^(\d+)(?:\.(\d*))?$/);
  32:   if (!m) return NaN;
  33: 
  34:   const intPart = BigInt(m[1]);
  35:   const fracRaw = m[2] || '';
  36:   if (fracRaw.length > 2) {
  37:     // Jika lebih dari 2 digit desimal (mis. pembulatan presisi), bulatkan half-up ke 2 digit sen secara string murni
  38:     const two = BigInt(fracRaw.slice(0, 2));
  39:     const roundUp = fracRaw[2] >= '5' ? 1n : 0n;
  40:     return Number(intPart * 100n + two + roundUp);
  41:   }
  42:   const fracSen = BigInt(fracRaw.padEnd(2, '0'));
  43:   return Number(intPart * 100n + fracSen);
  44: };
  45: 
  46: const senToDecimalStr = (sen) => (Number(sen || 0) / 100).toFixed(2);
  47: 
  48: /* ==============================================================================
  49:  * [CONSOLIDATED TO src/utils/format]
  50:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  51:  * const formatRp = (val) => {
  52:  *   const num = parseFloat(val ?? 0);
  53:  *   const hasDecimals = num % 1 !== 0;
  54:  *   return new Intl.NumberFormat('id-ID', {
  55:  *     style: 'currency',
  56:  *     currency: 'IDR',
  57:  *     minimumFractionDigits: hasDecimals ? 2 : 0,
  58:  *     maximumFractionDigits: 2,
  59:  *   }).format(num);
  60:  * };
  61:  * ============================================================================== */
  62: 
  63: const currentPeriod = () => {
  64:   return String(new Date().getFullYear());
  65: };
  66: 
  67: export default function SaldoAwalPage() {
  68:   const { toast } = useToast();
  69: 
  70:   const [rows, setRows]           = useState([]);
  71:   const [savedRows, setSavedRows] = useState([]);
  72:   const [hasUnsaved, setHasUnsaved] = useState(false);
  73:   const [isLocked, setIsLocked]   = useState(false);
  74:   const [coaMap, setCoaMap]       = useState({});
  75:   const [loading, setLoading]     = useState(true);
  76:   const [periode, setPeriode]     = useState(currentPeriod());
  77:   const [periodeInput, setPeriodeInput] = useState(currentPeriod());
  78: 
  79:   // ── Modal: tambah / edit baris saldo dalam draf lokal (disimpan seimbang via batch)
  80:   const [modalOpen, setModalOpen] = useState(false);
  81:   const [saving, setSaving]       = useState(false);
  82:   const [editRow, setEditRow]     = useState(null);    // null = mode tambah baru
  83:   const [form, setForm] = useState({ coa_kode: '', debit: '', kredit: '', periode: currentPeriod() });
  84: 
  85:   // ── Lock
  86:   const [locking, setLocking]     = useState(false);
  87: 
  88:   useEffect(() => {
  89:     let active = true;
  90:     getCoaList({ is_leaf: 1, is_active: 1 })
  91:       .then((res) => {
  92:         if (!active) return;
  93:         const list = Array.isArray(res) ? res : (res?.data || []);
  94:         const map = {};
  95:         for (const item of list) {
  96:           if (item?.kode) map[item.kode] = item.nama || item.kode;
  97:         }
  98:         setCoaMap(map);
  99:       })
 100:       .catch(() => {});
 101:     return () => { active = false; };
 102:   }, []);
 103: 
 104:   const loadRows = useCallback(() => {
 105:     setLoading(true);
 106:     getSaldoAwal(periode)
 107:       .then((r) => {
 108:         const list = Array.isArray(r) ? r : (r?.data || r?.items || []);
 109:         const activeList = list.filter((item) => toSenInt(item.debit) > 0 || toSenInt(item.kredit) > 0);
 110:         setSavedRows(activeList);
 111:         setRows(activeList);
 112:         setIsLocked(Boolean(!Array.isArray(r) && r?.locked));
 113:         setHasUnsaved(false);
 114:       })
 115:       .catch((e) => toast(e?.message || 'Gagal memuat saldo awal', 'error'))
 116:       .finally(() => setLoading(false));
 117:   }, [periode, toast]);
 118: 
 119:   useEffect(() => {
 120:     const timer = window.setTimeout(loadRows, 0);
 121:     return () => window.clearTimeout(timer);
 122:   }, [loadRows]);
 123: 
 124:   const handlePeriodeInputChange = (nextVal) => {
 125:     setPeriodeInput(nextVal);
 126:     const trimmed = String(nextVal || '').trim();
 127:     if (/^\d{4}$/.test(trimmed) && trimmed !== periode) {
 128:       if (hasUnsaved && !window.confirm(`Anda memiliki perubahan draf saldo awal tahun ${periode} yang belum disimpan. Buang draf dan muat tahun ${trimmed}?`)) {
 129:         setPeriodeInput(periode);
 130:         return;
 131:       }
 132:       setPeriode(trimmed);
 133:     }
 134:   };
 135: 
 136:   const handleManualLoad = () => {
 137:     const trimmed = String(periodeInput || '').trim();
 138:     if (!/^\d{4}$/.test(trimmed)) {
 139:       toast('Tahun buku harus berupa 4 digit angka (contoh: 2026).', 'warning');
 140:       return;
 141:     }
 142:     if (hasUnsaved && !window.confirm(`Anda memiliki perubahan draf saldo awal yang belum disimpan. Muat ulang data tahun ${trimmed} dan buang draf saat ini?`)) {
 143:       setPeriodeInput(periode);
 144:       return;
 145:     }
 146:     if (trimmed !== periode) {
 147:       setPeriode(trimmed);
 148:     } else {
 149:       loadRows();
 150:     }
 151:   };
 152: 
 153:   const handleLock = async () => {
 154:     if (isLocked) return;
 155:     if (hasUnsaved) {
 156:       toast('Simpan seluruh perubahan saldo awal terlebih dahulu sebelum mengunci periode.', 'warning');
 157:       return;
 158:     }
 159:     if (!window.confirm(`Kunci Saldo Awal untuk tahun buku ${periode}? Setelah dikunci, saldo awal periode ini tidak dapat diubah lagi.`)) return;
 160:     setLocking(true);
 161:     try {
 162:       await lockSaldoAwal(periode);
 163:       toast(`Saldo Awal tahun buku ${periode} berhasil dikunci`, 'success');
 164:       loadRows();
 165:     } catch (e) {
 166:       toast(e?.message || 'Gagal mengunci saldo awal', 'error');
 167:     } finally {
 168:       setLocking(false);
 169:     }
 170:   };
 171: 
 172:   // ── Open modal
 173:   const openAdd = () => {
 174:     if (isLocked) return;
 175:     setEditRow(null);
 176:     setForm({ coa_kode: '', debit: '', kredit: '', periode });
 177:     setModalOpen(true);
 178:   };
 179: 
 180:   const openEdit = (row) => {
 181:     if (isLocked) return;
 182:     setEditRow(row);
 183:     setForm({
 184:       coa_kode: row.coa_kode,
 185:       debit: toSenInt(row.debit) > 0 ? String(row.debit) : '',
 186:       kredit: toSenInt(row.kredit) > 0 ? String(row.kredit) : '',
 187:       periode: row.periode || periode,
 188:     });
 189:     setModalOpen(true);
 190:   };
 191: 
 192:   const closeModal = () => setModalOpen(false);
 193: 
 194:   const handleApplyRowDraft = () => {
 195:     if (isLocked) return;
 196:     if (!form.coa_kode || !periode) {
 197:       toast('Akun COA dan tahun buku wajib diisi', 'error');
 198:       return;
 199:     }
 200:     const debitSen = toSenInt(form.debit);
 201:     const kreditSen = toSenInt(form.kredit);
 202:     if (isNaN(debitSen) || isNaN(kreditSen) || debitSen < 0 || kreditSen < 0) {
 203:       toast('Nominal debit dan kredit tidak boleh minus atau tidak valid', 'error');
 204:       return;
 205:     }
 206:     if (debitSen > 0 && kreditSen > 0) {
 207:       toast('Satu akun tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.', 'error');
 208:       return;
 209:     }
 210:     if (debitSen === 0 && kreditSen === 0) {
 211:       toast('Isi salah satu nominal Debit atau Kredit lebih dari 0 (atau gunakan tombol Hapus pada tabel).', 'error');
 212:       return;
 213:     }
 214: 
 215:     const nextRow = {
 216:       ...(editRow || {}),
 217:       coa_kode: form.coa_kode,
 218:       coa_nama: editRow?.coa_nama || coaMap[form.coa_kode] || form.coa_kode,
 219:       periode,
 220:       debit: senToDecimalStr(debitSen),
 221:       kredit: senToDecimalStr(kreditSen),
 222:     };
 223: 
 224:     if (editRow) {
 225:       setRows((prev) => prev.map((r) => (r.coa_kode === editRow.coa_kode ? nextRow : r)));
 226:     } else {
 227:       if (rows.some((r) => r.coa_kode === form.coa_kode)) {
 228:         toast(`Akun ${form.coa_kode} sudah ada di daftar. Gunakan tombol Edit pada baris tersebut.`, 'warning');
 229:         return;
 230:       }
 231:       setRows((prev) => [...prev, nextRow]);
 232:     }
 233:     setHasUnsaved(true);
 234:     closeModal();
 235:   };
 236: 
 237:   const handleRemoveRowDraft = (row) => {
 238:     if (isLocked) return;
 239:     setRows((prev) => prev.filter((r) => r.coa_kode !== row.coa_kode));
 240:     setHasUnsaved(true);
 241:   };
 242: 
 243:   const handleDiscardDraft = () => {
 244:     setRows(savedRows);
 245:     setHasUnsaved(false);
 246:   };
 247: 
 248:   const handleSaveBatch = async () => {
 249:     if (isLocked) return;
 250:     const activeCodes = new Set(rows.map((r) => r.coa_kode));
 251:     const items = rows.map((r) => ({
 252:       coa_kode: r.coa_kode,
 253:       debit: senToDecimalStr(toSenInt(r.debit)),
 254:       kredit: senToDecimalStr(toSenInt(r.kredit)),
 255:     }));
 256:     // Sertakan baris tersimpan yang dihapus oleh user sebagai 0/0 agar saldo tabel tetap seimbang atomik
 257:     for (const prevRow of savedRows) {
 258:       if (!activeCodes.has(prevRow.coa_kode)) {
 259:         items.push({
 260:           coa_kode: prevRow.coa_kode,
 261:           debit: '0.00',
 262:           kredit: '0.00',
 263:         });
 264:       }
 265:     }
 266:     if (items.length === 0) {
 267:       toast('Tidak ada perubahan saldo awal untuk disimpan.', 'info');
 268:       return;
 269:     }
 270:     if (totalDebitSen !== totalKreditSen) {
 271:       toast(
 272:         `Saldo awal belum seimbang (selisih ${formatRp(selisih)}). Seimbangkan Total Debit dan Total Kredit terlebih dahulu.`,
 273:         'error'
 274:       );
 275:       return;
 276:     }
 277: 
 278:     setSaving(true);
 279:     try {
 280:       await saveSaldoAwalBatch({ periode, items });
 281:       toast('Seluruh saldo awal berhasil disimpan secara seimbang.', 'success');
 282:       loadRows();
 283:     } catch (e) {
 284:       toast(e?.message || 'Gagal menyimpan saldo awal', 'error');
 285:     } finally {
 286:       setSaving(false);
 287:     }
 288:   };
 289: 
 290:   const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
 291: 
 292:   const columns = [
 293:     { key: 'coa_kode', label: 'Kode COA', width: '140px', render: (v) => <span className="font-mono-num">{v}</span> },
 294:     { key: 'coa_nama', label: 'Nama Akun' },
 295:     { key: 'periode',  label: 'Periode', width: '100px' },
 296:     {
 297:       key: 'debit', label: 'Debit (Rp)', width: '140px',
 298:       render: (v) => <span className="font-mono-num font-medium text-[var(--color-blue-dark)]">{formatRp(v)}</span>,
 299:     },
 300:     {
 301:       key: 'kredit', label: 'Kredit (Rp)', width: '140px',
 302:       render: (v) => <span className="font-mono-num font-medium text-[var(--color-orange-dark)]">{formatRp(v)}</span>,
 303:     },
 304:     {
 305:       key: '_actions', label: '', width: '110px',
 306:       render: (_, row) => (
 307:         <div className="flex gap-1">
 308:           <Button size="sm" variant="ghost" onClick={() => openEdit(row)} disabled={saving || isLocked}>Edit</Button>
 309:           <Button size="sm" variant="ghost" onClick={() => handleRemoveRowDraft(row)} disabled={saving || isLocked}
 310:             className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">
 311:             Hapus
 312:           </Button>
 313:         </div>
 314:       ),
 315:     },
 316:   ];
 317: 
 318:   const totalDebitSen  = rows.reduce((acc, r) => acc + (toSenInt(r.debit) || 0), 0);
 319:   const totalKreditSen = rows.reduce((acc, r) => acc + (toSenInt(r.kredit) || 0), 0);
 320:   const selisihSen     = Math.abs(totalDebitSen - totalKreditSen);
 321:   const totalDebit     = totalDebitSen / 100;
 322:   const totalKredit    = totalKreditSen / 100;
 323:   const selisih        = selisihSen / 100;
 324:   const isDraftBalanced = selisihSen === 0 && (rows.length > 0 || savedRows.length > 0);
 325:   const isBalanced     = rows.length > 0 && selisihSen === 0 && totalDebitSen > 0;
 326:   const existingCoaSet = new Set(rows.map((r) => r.coa_kode));
 327: 
 328:   return (
 329:     <div className="space-y-4">
 330:       <div className="flex items-center justify-between">
 331:         <div>
 332:           <h2 className="text-2xl font-bold">Saldo Awal & Koreksi</h2>
 333:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Konfigurasi saldo awal per-COA per-periode — FIN-04</p>
 334:         </div>
 335:         <div className="flex flex-wrap gap-2">
 336:           {hasUnsaved && !isLocked && (
 337:             <>
 338:               <Button variant="secondary" onClick={handleDiscardDraft} disabled={saving}>
 339:                 Batalkan Draf
 340:               </Button>
 341:               <Button
 342:                 onClick={handleSaveBatch}
 343:                 loading={saving}
 344:                 disabled={saving || isLocked || !isDraftBalanced}
 345:                 title={isDraftBalanced ? 'Simpan seluruh baris saldo awal seimbang' : 'Seimbangkan Total Debit dan Total Kredit terlebih dahulu'}
 346:               >
 347:                 Simpan Saldo Awal
 348:               </Button>
 349:             </>
 350:           )}
 351:           {!hasUnsaved && isBalanced && !isLocked && (
 352:             <Button
 353:               variant="secondary"
 354:               onClick={handleLock}
 355:               loading={locking}
 356:               disabled={locking || isLocked}
 357:               className="border-[var(--color-green-light)] text-[var(--color-green-dark)] hover:bg-[var(--color-green-light)]"
 358:             >
 359:               🔒 Kunci Saldo Awal
 360:             </Button>
 361:           )}
 362:           {isLocked && (
 363:             <span className="px-3 py-1.5 rounded-md text-xs font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 flex items-center gap-1.5">
 364:               🔒 Periode {periode} Terkunci
 365:             </span>
 366:           )}
 367:           <Button variant="secondary" onClick={async () => {
 368:             try {
 369:               await exportMasterDataPdf('saldo-awal');
 370:             } catch (err) {
 371:               toast(err?.message || 'Gagal mengekspor PDF', 'error');
 372:             }
 373:           }}>📄 Ekspor Saldo Awal</Button>
 374:           <Button onClick={openAdd} disabled={saving || isLocked}>+ Tambah Baris Akun</Button>
 375:         </div>
 376:       </div>
 377: 
 378:       {/* Filter periode */}
 379:       <Card padding="sm">
 380:         <div className="flex items-end gap-3">
 381:           <div>
 382:             <label className="block text-xs text-[var(--color-muted)] mb-1">Tahun buku (YYYY)</label>
 383:             <input
 384:               type="number"
 385:               min="2000"
 386:               max="2100"
 387:               step="1"
 388:               className={inputClass}
 389:               style={{ width: 180 }}
 390:               value={periodeInput}
 391:               onChange={(e) => handlePeriodeInputChange(e.target.value)}
 392:               onKeyDown={(e) => {
 393:                 if (e.key === 'Enter') handleManualLoad();
 394:               }}
 395:             />
 396:           </div>
 397:           <Button variant="secondary" onClick={handleManualLoad}>Tampilkan</Button>
 398:         </div>
 399:       </Card>
 400: 
 401:       {isLocked && (
 402:         <div className="p-3 rounded-md border border-[var(--color-amber)] bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] text-xs flex items-center justify-between gap-3">
 403:           <div>
 404:             <strong>Saldo Awal Terkunci:</strong> Saldo awal tahun buku <strong>{periode}</strong> telah dikunci permanen dan bersifat hanya-baca (Tambah, Edit, Hapus, Simpan, dan Kunci dinonaktifkan).
 405:           </div>
 406:         </div>
 407:       )}
 408: 
 409:       {hasUnsaved && (
 410:         <div className="p-3 rounded-md border border-[var(--color-blue)] bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] text-xs flex items-center justify-between gap-3">
 411:           <div>
 412:             <strong>Perubahan Draf Belum Tersimpan:</strong> Susun seluruh akun Debit dan Kredit hingga seimbang (selisih Rp 0), lalu klik <strong>Simpan Saldo Awal</strong> untuk menyimpan seluruh baris secara sekaligus.
 413:           </div>
 414:         </div>
 415:       )}
 416: 
 417:       {(rows.length > 0 || savedRows.length > 0) && selisihSen > 0 && (
 418:         <div className="p-3 rounded-md border border-[var(--color-red)] bg-[var(--color-red-light)] text-[var(--color-red-dark)] text-xs flex items-center justify-between gap-3">
 419:           <div>
 420:             <strong>Saldo Awal Belum Seimbang:</strong> Total Debit ({formatRp(totalDebit)}) tidak sama dengan Total Kredit ({formatRp(totalKredit)}). Terdapat selisih sebesar <strong>{formatRp(selisih)}</strong>. Seimbangkan seluruh baris akun sebelum menyimpan dan mengunci periode.
 421:           </div>
 422:         </div>
 423:       )}
 424: 
 425:       <Card padding="sm">
 426:         <DataTable columns={columns} data={rows} loading={loading} emptyText={`Belum ada saldo awal untuk periode ${periode}.`} />
 427:         {rows.length > 0 && (
 428:           <div className="mt-4 pt-3 border-t border-[var(--color-border)] flex flex-wrap items-center justify-between gap-4 text-xs">
 429:             <div className="flex items-center gap-4">
 430:               <div>
 431:                 <span className="text-[var(--color-muted)]">Total Debit: </span>
 432:                 <span className="font-mono-num font-bold text-[var(--color-blue-dark)]">{formatRp(totalDebit)}</span>
 433:               </div>
 434:               <div>
 435:                 <span className="text-[var(--color-muted)]">Total Kredit: </span>
 436:                 <span className="font-mono-num font-bold text-[var(--color-orange-dark)]">{formatRp(totalKredit)}</span>
 437:               </div>
 438:               <div>
 439:                 <span className="text-[var(--color-muted)]">Selisih: </span>
 440:                 <span className={`font-mono-num font-bold ${selisih < 0.01 ? 'text-[var(--color-green)]' : 'text-[var(--color-red)]'}`}>
 441:                   {formatRp(selisih)}
 442:                 </span>
 443:               </div>
 444:             </div>
 445:             <div>
 446:               <span className={`px-2.5 py-1 rounded-full font-bold text-xs ${isBalanced ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/30' : 'bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)]/30'}`}>
 447:                 {isBalanced ? '✓ SEIMBANG (BALANCE)' : '⚠ BELUM SEIMBANG'}
 448:               </span>
 449:             </div>
 450:           </div>
 451:         )}
 452:       </Card>
 453: 
 454:       {/* Modal Tambah / Edit */}
 455:       <Modal
 456:         isOpen={modalOpen}
 457:         onClose={closeModal}
 458:         title={editRow ? 'Edit Saldo Awal' : 'Tambah Saldo Awal'}
 459:         size="md"
 460:         closeOnBackdrop={false}
 461:         footer={
 462:           <div className="flex gap-2 justify-end w-full">
 463:             <Button variant="secondary" onClick={closeModal}>Batal</Button>
 464:             <Button onClick={handleApplyRowDraft} disabled={saving || isLocked}>
 465:               {editRow ? 'Terapkan ke Draf' : 'Masukkan ke Daftar'}
 466:             </Button>
 467:           </div>
 468:         }
 469:       >
 470:         <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
 471:         <div className="space-y-4">
 472:           <div>
 473:             <label className="block text-xs text-[var(--color-muted)] mb-1">Akun COA *</label>
 474:             {editRow ? (
 475:               <input type="text" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed`}
 476:                 value={`${form.coa_kode}`} readOnly />
 477:             ) : (
 478:               <CoaSelect
 479:                 value={form.coa_kode}
 480:                 excludeSet={existingCoaSet}
 481:                 onChange={(v) => setForm((p) => ({ ...p, coa_kode: v }))}
 482:               />
 483:             )}
 484:           </div>
 485:           <div>
 486:             <label className="block text-xs text-[var(--color-muted)] mb-1">Tahun buku (YYYY) *</label>
 487:             <input type="number" min="2000" max="2100" step="1" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed`}
 488:               value={periode} readOnly disabled />
 489:           </div>
 490:           <div className="flex gap-4">
 491:             <div className="flex-1">
 492:               <label className="block text-xs text-[var(--color-muted)] mb-1">Debit (Rp)</label>
 493:               <CurrencyInput allowDecimal={true} min="0" step="any" className={`${inputClass} font-mono-num`}
 494:                 value={form.debit} placeholder="0"
 495:                 onChange={(e) => {
 496:                   const val = e.target.value;
 497:                   setForm((p) => ({ ...p, debit: val, kredit: toSenInt(val) > 0 ? '' : p.kredit }));
 498:                 }} />
 499:             </div>
 500:             <div className="flex-1">
 501:               <label className="block text-xs text-[var(--color-muted)] mb-1">Kredit (Rp)</label>
 502:               <CurrencyInput allowDecimal={true} min="0" step="any" className={`${inputClass} font-mono-num`}
 503:                 value={form.kredit} placeholder="0"
 504:                 onChange={(e) => {
 505:                   const val = e.target.value;
 506:                   setForm((p) => ({ ...p, kredit: val, debit: toSenInt(val) > 0 ? '' : p.debit }));
 507:                 }} />
 508:             </div>
 509:           </div>
 510:         </div>
 511:         </fieldset>
 512:       </Modal>
 513:     </div>
 514:   );
 515: }
```
