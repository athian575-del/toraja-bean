# Lampiran 01 — Kode Akhir Verbatim Rentang Perubahan `frontend-v2/src/pages/SaldoAwalPage.jsx` (UI-1B)

Berkas ini memuat kutipan kode sumber akhir 100% verbatim dengan nomor baris eksak pada seluruh bagian yang berubah di `frontend-v2/src/pages/SaldoAwalPage.jsx` (total `631` baris).

---

## 1. Baris `1–18` — Imports & Helper API Inline

```jsx
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput } from '../components/ui';
   3: import { useState, useEffect, useCallback, useMemo } from 'react';
   4: import { Card, DataTable, Button, Modal } from '../components/ui';
   5: import CoaSelect from '../components/CoaSelect';
   6: import { useToast } from '../context/ToastContext';
   7: import { useAppContext } from '../context/AppContext';
   8: import { useAuth } from '../context/AuthContext';
   9: import { GET, POST } from '../api/client';
  10: import { getCoaList } from '../api/coa';
  11: import { exportMasterDataPdf } from '../api/reports';
  12: 
  13: // ── API helpers inline untuk saldo awal (PSAK Zero-Sum Batch Contract)
  14: const getSaldoAwal = (periode) => GET(`/saldo-awal${periode ? '?periode=' + periode : ''}`);
  15: const saveSaldoAwalBatch = (body) => POST('/saldo-awal/batch', body);
  16: const lockSaldoAwal = (periode) => POST(`/saldo-awal/lock?periode=${encodeURIComponent(periode)}`);
  17: const unlockSaldoAwal = (periode, body) => POST(`/saldo-awal/unlock?periode=${encodeURIComponent(periode)}`, body);
  18: 
```

---

## 2. Baris `70–112` — Context, State Unlock, & Cek Izin Dinamis (`canShowUnlock`)

```jsx
  70: export default function SaldoAwalPage() {
  71:   const { toast } = useToast();
  72:   const { settings } = useAppContext() || {};
  73:   const { user } = useAuth() || {};
  74: 
  75:   const [rows, setRows]           = useState([]);
  76:   const [savedRows, setSavedRows] = useState([]);
  77:   const [hasUnsaved, setHasUnsaved] = useState(false);
  78:   const [isLocked, setIsLocked]   = useState(false);
  79:   const [coaMap, setCoaMap]       = useState({});
  80:   const [loading, setLoading]     = useState(true);
  81:   const [periode, setPeriode]     = useState(currentPeriod());
  82:   const [periodeInput, setPeriodeInput] = useState(currentPeriod());
  83: 
  84:   // ── Modal: tambah / edit baris saldo dalam draf lokal (disimpan seimbang via batch)
  85:   const [modalOpen, setModalOpen] = useState(false);
  86:   const [saving, setSaving]       = useState(false);
  87:   const [editRow, setEditRow]     = useState(null);    // null = mode tambah baru
  88:   const [form, setForm] = useState({ coa_kode: '', debit: '', kredit: '', periode: currentPeriod() });
  89: 
  90:   // ── Lock & Unlock
  91:   const [locking, setLocking]     = useState(false);
  92:   const [unlockModalOpen, setUnlockModalOpen] = useState(false);
  93:   const [unlockReason, setUnlockReason] = useState('');
  94:   const [unlocking, setUnlocking] = useState(false);
  95: 
  96:   const canShowUnlock = useMemo(() => {
  97:     const rawPerm = settings?.permission_period_unlock;
  98:     if (typeof rawPerm === 'string' && rawPerm.trim() !== '') {
  99:       try {
 100:         const parsed = JSON.parse(rawPerm);
 101:         if (Array.isArray(parsed)) {
 102:           return Boolean(user?.role && parsed.includes(user.role));
 103:         }
 104:       } catch {
 105:         return true;
 106:       }
 107:     } else if (Array.isArray(rawPerm)) {
 108:       return Boolean(user?.role && rawPerm.includes(user.role));
 109:     }
 110:     return true;
 111:   }, [settings?.permission_period_unlock, user?.role]);
 112: 
```

---

## 3. Baris `178–222` — Handler `handleLock`, `openUnlockModal`, & `handleUnlockConfirm`

```jsx
 178:   const handleLock = async () => {
 179:     if (isLocked) return;
 180:     if (hasUnsaved) {
 181:       toast('Simpan seluruh perubahan saldo awal terlebih dahulu sebelum mengunci periode.', 'warning');
 182:       return;
 183:     }
 184:     if (!window.confirm(`Kunci Saldo Awal untuk tahun buku ${periode}? Setelah dikunci, saldo awal periode ini tidak dapat diubah lagi.`)) return;
 185:     setLocking(true);
 186:     try {
 187:       await lockSaldoAwal(periode);
 188:       toast(`Saldo Awal tahun buku ${periode} berhasil dikunci`, 'success');
 189:       loadRows();
 190:     } catch (e) {
 191:       toast(e?.message || 'Gagal mengunci saldo awal', 'error');
 192:     } finally {
 193:       setLocking(false);
 194:     }
 195:   };
 196: 
 197:   const openUnlockModal = () => {
 198:     if (!isLocked || !canShowUnlock) return;
 199:     setUnlockReason('');
 200:     setUnlockModalOpen(true);
 201:   };
 202: 
 203:   const handleUnlockConfirm = async () => {
 204:     const trimmedReason = unlockReason.trim();
 205:     if (trimmedReason.length < 10) {
 206:       toast('Alasan pembukaan kunci wajib diisi minimal 10 karakter non-spasi.', 'error');
 207:       return;
 208:     }
 209:     setUnlocking(true);
 210:     try {
 211:       const res = await unlockSaldoAwal(periode, { unlock_reason: trimmedReason });
 212:       setUnlockModalOpen(false);
 213:       setUnlockReason('');
 214:       toast(res?.message || `Kunci saldo awal tahun ${periode} berhasil dibuka.`, 'success');
 215:       loadRows();
 216:     } catch (e) {
 217:       toast(e?.message || 'Gagal membuka kunci saldo awal', 'error');
 218:     } finally {
 219:       setUnlocking(false);
 220:     }
 221:   };
 222: 
```

---

## 4. Baris `413–438` — Badge Terkunci, Tombol `🔓 Buka Kunci`, & Tombol Ekspor PDF (Utuh)

```jsx
 413:           {isLocked && (
 414:             <>
 415:               <span className="px-3 py-1.5 rounded-md text-xs font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 flex items-center gap-1.5">
 416:                 🔒 Periode {periode} Terkunci
 417:               </span>
 418:               {canShowUnlock && (
 419:                 <Button
 420:                   variant="secondary"
 421:                   onClick={openUnlockModal}
 422:                   disabled={unlocking || loading}
 423:                   className="border-[var(--color-red)]/40 text-[var(--color-red)] hover:bg-[var(--color-red-light)]"
 424:                 >
 425:                   🔓 Buka Kunci
 426:                 </Button>
 427:               )}
 428:             </>
 429:           )}
 430:           <Button variant="secondary" onClick={async () => {
 431:             try {
 432:               await exportMasterDataPdf('saldo-awal');
 433:             } catch (err) {
 434:               toast(err?.message || 'Gagal mengekspor PDF', 'error');
 435:             }
 436:           }}>📄 Ekspor Saldo Awal</Button>
 437:           <Button onClick={openAdd} disabled={saving || isLocked}>+ Tambah Baris Akun</Button>
 438:         </div>
```

---

## 5. Baris `464–471` — Banner Status Terkunci

```jsx
 464:       {isLocked && (
 465:         <div className="p-3 rounded-md border border-[var(--color-amber)] bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] text-xs flex items-center justify-between gap-3">
 466:           <div>
 467:             <strong>Saldo Awal Terkunci:</strong> Saldo awal tahun buku <strong>{periode}</strong> sedang terkunci (hanya-baca: Tambah, Edit, Hapus, Simpan, dan Kunci dinonaktifkan) dan hanya dapat dibuka kembali dengan alasan audit tertulis apabila belum ada periode bulanan yang terkunci atau tutup buku tahunan aktif.
 468:           </div>
 469:         </div>
 470:       )}
 471: 
```

---

## 6. Baris `574–631` — Modal Konfirmasi Buka Kunci Saldo Awal

```jsx
 574:         </fieldset>
 575:       </Modal>
 576: 
 577:       {/* Modal Konfirmasi Buka Kunci Saldo Awal */}
 578:       <Modal
 579:         isOpen={unlockModalOpen}
 580:         onClose={() => { if (!unlocking) setUnlockModalOpen(false); }}
 581:         title={`🔓 Buka Kunci Saldo Awal — Tahun ${periode}`}
 582:         size="md"
 583:         closeOnBackdrop={false}
 584:         closeOnEscape={!unlocking}
 585:         footer={
 586:           <div className="flex gap-2 justify-end w-full">
 587:             <Button
 588:               variant="secondary"
 589:               onClick={() => setUnlockModalOpen(false)}
 590:               disabled={unlocking}
 591:             >
 592:               Batal
 593:             </Button>
 594:             <Button
 595:               variant="danger"
 596:               loading={unlocking}
 597:               disabled={unlocking || unlockReason.trim().length < 10}
 598:               onClick={handleUnlockConfirm}
 599:             >
 600:               Konfirmasi Buka Kunci
 601:             </Button>
 602:           </div>
 603:         }
 604:       >
 605:         <fieldset disabled={unlocking} className="border-none p-0 m-0 w-full">
 606:           <div className="space-y-4">
 607:             <div className="p-3 rounded-lg border border-[var(--color-amber)]/40 bg-[var(--color-amber-light)] text-xs text-[var(--color-amber-dark)]">
 608:               Membuka kunci saldo awal adalah tindakan berisiko tinggi yang dicatat ke jejak audit, dan akan ditolak sistem jika sudah ada bulan berstatus LOCKED/PENDING_APPROVAL atau tutup buku tahunan aktif pada tahun tersebut.
 609:             </div>
 610:             <div>
 611:               <label className="block text-xs font-bold text-[var(--color-text)] mb-1.5">
 612:                 Alasan Resmi Audit *
 613:               </label>
 614:               <textarea
 615:                 rows={3}
 616:                 className={inputClass}
 617:                 placeholder="Contoh: Koreksi saldo awal akun kas/piutang sesuai berita acara audit internal..."
 618:                 value={unlockReason}
 619:                 onChange={(e) => setUnlockReason(e.target.value)}
 620:                 autoFocus
 621:               />
 622:               <p className={`mt-1 text-xs ${unlockReason.trim().length >= 10 ? 'text-[var(--color-green)]' : 'text-[var(--color-muted)]'}`}>
 623:                 Minimal 10 karakter non-spasi ({unlockReason.trim().length}/10)
 624:               </p>
 625:             </div>
 626:           </div>
 627:         </fieldset>
 628:       </Modal>
 629:     </div>
 630:   );
 631: }
```
