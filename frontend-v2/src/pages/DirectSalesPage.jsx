import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, Button, Modal, CurrencyInput } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { formatRp, calcTaxBpSen } from '../utils/format';
import { getLocalDateStr } from '../utils/date';
import {
  listDirectSales,
  getDirectSaleDetail,
  createDirectSale,
  voidDirectSale,
} from '../api/direct_sales';
import { GET } from '../api/client';
import { useAppContext } from '../context/AppContext';

const inputClass =
  'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function DirectSalesPage() {
  const { toast } = useToast();
  const { settings: appSettings } = useAppContext();

  const [activeTab, setActiveTab] = useState('pos'); // 'pos' | 'history'
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Master Data
  const [customers, setCustomers] = useState([]);
  const [bankAccounts, setBankAccounts] = useState([]);
  const [locations, setLocations] = useState([]);
  const [inventoryItems, setInventoryItems] = useState([]);
  const [taxRates, setTaxRates] = useState([]);
  const [categories, setCategories] = useState([]);
  const [settings, setSettings] = useState({});

  // Form State POS
  const [tanggal, setTanggal] = useState(getLocalDateStr());
  const [customerKode, setCustomerKode] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('TUNAI'); // 'TUNAI' | 'TRANSFER'
  const [bankAccountKode, setBankAccountKode] = useState('');
  const [locationKode, setLocationKode] = useState('');
  const [noRefEksternal, setNoRefEksternal] = useState('');
  const [keterangan, setKeterangan] = useState('');
  const [selectedTaxKode, setSelectedTaxKode] = useState('');

  // Tablet & Touch States
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [mobileView, setMobileView] = useState('catalog'); // 'catalog' | 'cart'
  const [showNumpad, setShowNumpad] = useState(true);
  const [customerModalOpen, setCustomerModalOpen] = useState(false);
  const [customerSearch, setCustomerSearch] = useState('');
  const [locationModalOpen, setLocationModalOpen] = useState(false);
  const [notesModalOpen, setNotesModalOpen] = useState(false);
  const [customItemModalOpen, setCustomItemModalOpen] = useState(false);
  const [customItemForm, setCustomItemForm] = useState({
    nama: '',
    qty: 1,
    harga: 0,
    satuan: 'Pcs',
    is_taxable: false,
  });

  // Cart / Items (Dimulai dalam keadaan kosong)
  const [cartLines, setCartLines] = useState([]);

  // Cashier Calculator
  const [bayarNominal, setBayarNominal] = useState(0);

  // History State
  const [historyList, setHistoryList] = useState([]);
  const [selectedDetail, setSelectedDetail] = useState(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [voidModalOpen, setVoidModalOpen] = useState(false);
  const [voidTargetKode, setVoidTargetKode] = useState('');
  const [voidReason, setVoidReason] = useState('');

  // Load Reference Data
  const loadMasterData = useCallback(async () => {
    try {
      const settingsRes = await GET('/settings').catch(() => ({}));
      const invActive = String(settingsRes?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';

      const [custRes, bankRes, locRes, itemRes, taxRes, catRes] = await Promise.all([
        GET('/customers').catch(() => []),
        GET('/bank/accounts').catch(() => []),
        invActive ? GET('/inv/locations').catch(() => []) : Promise.resolve([]),
        GET('/inv/items').catch(() => []),
        GET('/sales/tax-rates').catch(() => []),
        GET('/inv/categories').catch(() => []),
      ]);

      const custList = Array.isArray(custRes) ? custRes : (custRes?.data || custRes?.customers || []);
      const bankList = Array.isArray(bankRes) ? bankRes : (bankRes?.data || []);
      const locList = Array.isArray(locRes) ? locRes : (locRes?.data || []);
      const itemList = Array.isArray(itemRes) ? itemRes : (itemRes?.data || itemRes?.items || []);
      const taxList = Array.isArray(taxRes) ? taxRes : (taxRes?.data || []);
      const catList = Array.isArray(catRes) ? catRes : (catRes?.data || []);

      setCustomers(custList);
      setBankAccounts(bankList);
      setLocations(locList);
      setInventoryItems(itemList);
      setTaxRates(taxList);
      setCategories(catList);
      setSettings(settingsRes || {});
    } catch (err) {
      console.error('Failed to load master data', err);
    }
  }, [appSettings?.inv_enabled]);

  // Load Sales History
  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listDirectSales({ limit: 50 });
      setHistoryList(res?.data || []);
    } catch (err) {
      toast(err?.message || 'Gagal memuat riwayat penjualan', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadMasterData();
  }, [loadMasterData]);

  useEffect(() => {
    if (activeTab === 'history') {
      loadHistory();
    }
  }, [activeTab, loadHistory]);

  // ── Touch Catalog Action: Tap Item to Add or Increment ──
  const handleItemTap = (item) => {
    const existingIndex = cartLines.findIndex((l) => l.inv_item_kode === item.kode);
    if (existingIndex >= 0) {
      const updated = [...cartLines];
      updated[existingIndex] = {
        ...updated[existingIndex],
        qty: (Number(updated[existingIndex].qty) || 0) + 1,
      };
      setCartLines(updated);
    } else {
      setCartLines([
        ...cartLines,
        {
          inv_item_kode: item.kode,
          item_nama: item.nama,
          item_jenis: item.jenis || 'FISIK',
          coa_kode: '',
          qty: 1,
          satuan: item.satuan || item.satuan_standar || 'Pcs',
          harga_satuan: item.harga_jual ? Number(item.harga_jual) : (item.harga_beli_wa ? Number(item.harga_beli_wa) : 0),
          nominal_diskon: 0,
          is_taxable: false,
          keterangan: item.nama,
        },
      ]);
    }
  };

  // ── Cart Stepper: + / - Qty ──
  const handleQtyChange = (index, delta) => {
    const updated = [...cartLines];
    const currentQty = Number(updated[index].qty) || 0;
    const newQty = currentQty + delta;
    if (newQty <= 0) {
      setCartLines(cartLines.filter((_, i) => i !== index));
    } else {
      updated[index] = { ...updated[index], qty: newQty };
      setCartLines(updated);
    }
  };

  const updateLine = (index, field, value) => {
    const updated = [...cartLines];
    updated[index] = { ...updated[index], [field]: value };
    setCartLines(updated);
  };

  const removeLine = (index) => {
    setCartLines(cartLines.filter((_, i) => i !== index));
  };

  const clearCart = () => {
    setCartLines([]);
    setBayarNominal(0);
  };

  // ── Add Custom Non-Inventory Item ──
  const handleAddCustomItem = () => {
    if (!customItemForm.nama.trim()) {
      toast('Nama item kustom wajib diisi.', 'warning');
      return;
    }
    if ((Number(customItemForm.harga) || 0) <= 0) {
      toast('Harga item kustom harus lebih dari 0.', 'warning');
      return;
    }
    setCartLines([
      ...cartLines,
      {
        inv_item_kode: null,
        item_nama: customItemForm.nama.trim(),
        coa_kode: '',
        qty: Number(customItemForm.qty) || 1,
        satuan: customItemForm.satuan || 'Pcs',
        harga_satuan: Number(customItemForm.harga) || 0,
        nominal_diskon: 0,
        is_taxable: !!customItemForm.is_taxable,
        keterangan: customItemForm.nama.trim(),
      },
    ]);
    setCustomItemForm({ nama: '', qty: 1, harga: 0, satuan: 'Pcs', is_taxable: false });
    setCustomItemModalOpen(false);
  };

  // ── Numpad Handler untuk Tablet/Sentuh ──
  const handleNumpadPress = (val) => {
    if (val === 'C') {
      setBayarNominal(0);
      return;
    }
    if (val === '⌫') {
      const str = String(bayarNominal || '');
      if (str.length <= 1) {
        setBayarNominal(0);
      } else {
        setBayarNominal(Number(str.slice(0, -1)));
      }
      return;
    }
    if (val === '000') {
      if (!bayarNominal || bayarNominal === 0) return;
      setBayarNominal(Number(String(bayarNominal) + '000'));
      return;
    }
    if (bayarNominal === 0) {
      setBayarNominal(Number(val));
    } else {
      setBayarNominal(Number(String(bayarNominal) + String(val)));
    }
  };

  // ── PKP, Inventory Mode, & Dynamic Tax Logic ──
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';

  useEffect(() => {
    if (!invEnabled) return;
    const path = locationKode
      ? '/inv/items?location_kode=' + encodeURIComponent(locationKode)
      : '/inv/items';
    GET(path)
      .then((itemRes) => {
        const itemList = Array.isArray(itemRes) ? itemRes : (itemRes?.data || itemRes?.items || []);
        setInventoryItems(itemList);
      })
      .catch(() => {});
  }, [invEnabled, locationKode]);
  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const isPkpDateValid = useMemo(() => {
    if (!isPkp) return false;
    if (!settings?.pkp_effective_date) return true;
    return tanggal >= settings.pkp_effective_date;
  }, [isPkp, settings?.pkp_effective_date, tanggal]);

  const availablePosTaxes = useMemo(() => {
    return (taxRates || []).filter((t) => {
      const jenis = String(t.jenis || '').toUpperCase();
      if (t.is_ready_sales !== true) return false;
      if (jenis === 'PPN') return isPkpDateValid;
      if (jenis === 'PB1') return true;
      return false;
    });
  }, [taxRates, isPkpDateValid]);

  const activePosTax = useMemo(() => {
    if (selectedTaxKode) {
      const picked = availablePosTaxes.find((t) => t.kode === selectedTaxKode);
      if (picked) return picked;
    }
    return availablePosTaxes[0] || null;
  }, [availablePosTaxes, selectedTaxKode]);

  const activeTaxBp = activePosTax?.tarif_bp !== undefined ? Number(activePosTax.tarif_bp) : 0;
  const activeTaxPersen = activeTaxBp / 100;
  const activeTaxJenis = String(activePosTax?.jenis || '').toUpperCase();
  const activeTaxShortLabel = activeTaxJenis === 'PB1' ? 'PB1' : 'PPN';

  // ── Calculations ──
  const totalItemsCount = cartLines.reduce((acc, l) => acc + (Number(l.qty) || 0), 0);

  const subtotalBeforeDiscount = cartLines.reduce((acc, l) => {
    return acc + (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0);
  }, 0);

  const totalDiscount = cartLines.reduce((acc, l) => {
    return acc + (Number(l.nominal_diskon) || 0);
  }, 0);

  const totalAdditiveTax = activePosTax
    ? cartLines.reduce((acc, l) => {
        if (!l.is_taxable) return acc;
        const lineNet = Math.max(
          0,
          (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0) - (Number(l.nominal_diskon) || 0)
        );
        return acc + calcTaxBpSen(lineNet, activeTaxBp);
      }, 0) / 100
    : 0;

  const totalTagihan = Math.max(0, subtotalBeforeDiscount - totalDiscount + totalAdditiveTax);
  const kembalian = Math.max(0, Number(bayarNominal || 0) - totalTagihan);
  const kurangNominal = Math.max(0, totalTagihan - Number(bayarNominal || 0));

  // ── Filtered Catalog Items ──
  const catalogItems = useMemo(() => {
    if (invEnabled) return inventoryItems;
    return inventoryItems.filter((item) => String(item.jenis || '').toUpperCase() === 'JASA');
  }, [inventoryItems, invEnabled]);

  const filteredItems = catalogItems.filter((item) => {
    if (selectedCategory && item.category_kode !== selectedCategory) {
      return false;
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase().trim();
      const matchName = (item.nama || '').toLowerCase().includes(q);
      const matchKode = (item.kode || '').toLowerCase().includes(q);
      const matchBarcode = (item.barcode || '').toLowerCase().includes(q);
      return matchName || matchKode || matchBarcode;
    }
    return true;
  });

  // Quick Cash Suggestions
  const quickCashOptions = useMemo(() => {
    if (totalTagihan <= 0) {
      return [
        { label: 'Rp 10 rb', value: 10000 },
        { label: 'Rp 20 rb', value: 20000 },
        { label: 'Rp 50 rb', value: 50000 },
        { label: 'Rp 100 rb', value: 100000 },
      ];
    }
    const list = [{ label: 'Uang Pas', value: totalTagihan }];
    const round10k = Math.ceil(totalTagihan / 10000) * 10000;
    if (round10k > totalTagihan) list.push({ label: formatRp(round10k), value: round10k });
    const round50k = Math.ceil(totalTagihan / 50000) * 50000;
    if (round50k > totalTagihan && !list.some((x) => x.value === round50k)) {
      list.push({ label: formatRp(round50k), value: round50k });
    }
    const round100k = Math.ceil(totalTagihan / 100000) * 100000;
    if (round100k > totalTagihan && !list.some((x) => x.value === round100k)) {
      list.push({ label: formatRp(round100k), value: round100k });
    }
    [50000, 100000, 200000, 500000].forEach((b) => {
      if (b > totalTagihan && !list.some((x) => x.value === b) && list.length < 5) {
        list.push({ label: formatRp(b), value: b });
      }
    });
    return list.slice(0, 5);
  }, [totalTagihan]);

  // Active labels
  const activeCustomer = customers.find((c) => c.kode === customerKode);
  const activeLocation = locations.find((l) => l.kode === locationKode) || null;

  // Submit Handler
  const handleCheckout = async () => {
    if (cartLines.length === 0) {
      toast('Keranjang belanja masih kosong.', 'error');
      return;
    }

    const hasPhysicalInCart = cartLines.some(
      (l) => l.inv_item_kode && String(l.item_jenis || 'FISIK').toUpperCase() !== 'JASA'
    );
    if (!invEnabled && hasPhysicalInCart) {
      toast('Penjualan barang fisik membutuhkan modul Inventori aktif. Hapus barang fisik atau gunakan Jasa / Item Bebas.', 'error');
      return;
    }
    if (invEnabled && hasPhysicalInCart && !locationKode) {
      toast('Harap pilih Gudang / Lokasi Pengeluaran Stok terlebih dahulu.', 'error');
      return;
    }

    for (let i = 0; i < cartLines.length; i++) {
      const l = cartLines[i];
      if (!l.inv_item_kode && !String(l.keterangan || l.item_nama || '').trim()) {
        toast(`Baris ke-${i + 1}: Nama barang/jasa bebas wajib diisi.`, 'error');
        return;
      }
      if ((Number(l.qty) || 0) <= 0) {
        toast(`Baris ke-${i + 1}: Kuantitas harus lebih dari 0.`, 'error');
        return;
      }
      if ((Number(l.harga_satuan) || 0) <= 0) {
        toast(`Baris ke-${i + 1}: Harga satuan harus lebih dari 0.`, 'error');
        return;
      }
    }

    const hasTaxableLine = cartLines.some((l) => l.is_taxable);
    if (hasTaxableLine && !activePosTax) {
      toast('Tarif pajak penjualan (PPN/PB1) belum aktif atau COA utang pajak belum dikonfigurasi.', 'error');
      return;
    }

    if (hasTaxableLine && activeTaxJenis === 'PPN' && !isPkp) {
      toast('Perusahaan belum berstatus PKP. Nonaktifkan PPN sebelum menyimpan transaksi.', 'error');
      return;
    }

    if (hasTaxableLine && activeTaxJenis === 'PPN' && !isPkpDateValid) {
      toast(
        `Tanggal transaksi (${tanggal}) mendahului tanggal pengukuhan PKP (${settings.pkp_effective_date}). PPN tidak dapat dipungut.`,
        'error'
      );
      return;
    }

    if (paymentMethod === 'TRANSFER' && !bankAccountKode) {
      toast('Harap pilih Rekening Bank tujuan untuk pembayaran non-tunai.', 'error');
      return;
    }

    setSubmitting(true);
    try {
      const payloadLines = cartLines.map((l) => {
        const lineTotalGross = (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0);
        const lineTaxable = Boolean(l.is_taxable && activePosTax);
        return {
          inv_item_kode: l.inv_item_kode || null,
          coa_kode: l.coa_kode || '',
          qty: Number(l.qty) || 1,
          satuan: l.satuan || 'Pcs',
          nominal: lineTotalGross,
          nominal_diskon: Number(l.nominal_diskon) || 0,
          taxes: lineTaxable ? [activePosTax.kode] : [],
          keterangan: l.keterangan || l.item_nama || '',
        };
      });

      const body = {
        tanggal,
        customer_kode: customerKode || null,
        payment_method_kode: paymentMethod,
        bank_account_kode: paymentMethod === 'TRANSFER' ? bankAccountKode : null,
        location_kode: invEnabled ? (locationKode || null) : null,
        keterangan: keterangan || 'Penjualan Kasir / POS',
        no_ref_eksternal: noRefEksternal || '',
        lines: payloadLines,
      };

      const res = await createDirectSale(body);
      toast(res?.message || 'Transaksi kasir berhasil disimpan dan diposting!', 'success');

      // Reset form
      setCartLines([]);
      setBayarNominal(0);
      setNoRefEksternal('');
      setKeterangan('');
      setMobileView('catalog');
      setActiveTab('history');
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan transaksi kasir.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  // View Detail Handler
  const handleViewDetail = async (kode) => {
    try {
      const res = await getDirectSaleDetail(kode);
      setSelectedDetail(res?.data || null);
      setDetailModalOpen(true);
    } catch (err) {
      toast(err?.message || 'Gagal memuat detail transaksi.', 'error');
    }
  };

  // Void Handler
  const handleOpenVoid = (kode) => {
    setVoidTargetKode(kode);
    setVoidReason('');
    setVoidModalOpen(true);
  };

  const handleConfirmVoid = async () => {
    if (!voidTargetKode) return;
    try {
      await voidDirectSale(voidTargetKode, voidReason);
      toast(`Transaksi ${voidTargetKode} berhasil dibatalkan (VOID).`, 'success');
      setVoidModalOpen(false);
      loadHistory();
    } catch (err) {
      toast(err?.message || 'Gagal membatalkan transaksi.', 'error');
    }
  };

  return (
    <div className="h-full flex flex-col p-4 md:p-6 space-y-4 min-h-0 overflow-hidden">
      {/* Header & Tab Navigation */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 shrink-0">
        <div>
          <h1 className="text-xl md:text-2xl font-bold tracking-tight text-[var(--color-text)]">
            Penjualan Kas / Kasir Retail (POS)
          </h1>
          <p className="text-xs md:text-sm text-[var(--color-text-muted)] mt-0.5">
            Pencatatan penjualan kas langsung dengan pemotongan stok otomatis dan bypass kartu piutang (Zero-AR).
          </p>
        </div>

        <div className="flex bg-[var(--color-bg)] p-1 rounded-lg border border-[var(--color-border)] shrink-0">
          <button
            type="button"
            onClick={() => setActiveTab('pos')}
            className={`px-4 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === 'pos'
                ? 'bg-[var(--color-blue-light)] text-white shadow-sm'
                : 'text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
            }`}
          >
            ⚡ Kasir Langsung
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('history')}
            className={`px-4 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === 'history'
                ? 'bg-[var(--color-blue-light)] text-white shadow-sm'
                : 'text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
            }`}
          >
            📋 Riwayat Transaksi
          </button>
        </div>
      </div>

      {/* Tab 1: POS Touch-First Cashier */}
      {activeTab === 'pos' && (
        <div className="flex-1 min-h-0 flex flex-col space-y-3 overflow-hidden">
          {/* Top Quick-Context Bar (NO DROPDOWNS - All Touch Chips) */}
          <div className="flex flex-wrap items-center justify-between gap-2 p-2.5 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-xl shrink-0 shadow-sm">
            {/* Left Chips: Pelanggan, Gudang, Tanggal, Struk/Catatan */}
            <div className="flex flex-wrap items-center gap-2">
              {/* Customer Chip */}
              <button
                type="button"
                onClick={() => setCustomerModalOpen(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-[var(--color-bg)] hover:bg-[var(--color-border)]/50 border border-[var(--color-border)] rounded-lg text-[var(--color-text)] transition-colors"
                title="Pilih Pelanggan"
              >
                <span>👤</span>
                <span className="max-w-[130px] sm:max-w-[180px] truncate">
                  {customers.find((c) => c.kode === customerKode)?.nama || 'Pelanggan Walk-In'}
                </span>
                <span className="text-[10px] text-[var(--color-text-muted)]">▾</span>
              </button>

              {/* Location Chip (Hanya tampil jika Manajemen Stok/Gudang aktif) */}
              {invEnabled && (
                <button
                  type="button"
                  onClick={() => setLocationModalOpen(true)}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-[var(--color-bg)] hover:bg-[var(--color-border)]/50 border border-[var(--color-border)] rounded-lg text-[var(--color-text)] transition-colors"
                  title="Pilih Gudang / Rak"
                >
                  <span>📍</span>
                  <span className="max-w-[120px] sm:max-w-[160px] truncate">
                    {locations.find((l) => l.kode === locationKode)?.nama || 'Pilih Gudang'}
                  </span>
                  <span className="text-[10px] text-[var(--color-text-muted)]">▾</span>
                </button>
              )}

              {/* Date Chip */}
              <div className="hidden sm:flex items-center gap-1 px-2.5 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-[var(--color-text-muted)]">
                <span>📅</span>
                <input
                  type="date"
                  value={tanggal}
                  onChange={(e) => setTanggal(e.target.value)}
                  className="bg-transparent text-xs font-semibold text-[var(--color-text)] focus:outline-none cursor-pointer"
                />
              </div>

              {/* Notes / Ref Chip */}
              <button
                type="button"
                onClick={() => setNotesModalOpen(true)}
                className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border transition-colors ${
                  noRefEksternal || keterangan
                    ? 'bg-blue-50 dark:bg-blue-950/40 border-blue-300 dark:border-blue-700 text-blue-700 dark:text-blue-300'
                    : 'bg-[var(--color-bg)] hover:bg-[var(--color-border)]/50 border-[var(--color-border)] text-[var(--color-text-muted)]'
                }`}
                title="Struk & Catatan Tambahan"
              >
                <span>📝</span>
                <span className="hidden md:inline">
                  {noRefEksternal ? `Ref: ${noRefEksternal}` : 'Struk / Catatan'}
                </span>
                <span className="md:hidden">Struk</span>
                {(noRefEksternal || keterangan) && (
                  <span className="w-1.5 h-1.5 rounded-full bg-blue-500"></span>
                )}
              </button>
            </div>

            {/* Right Controls: Mobile View Toggle & Clear Cart */}
            <div className="flex items-center gap-2">
              {/* Mobile View Switcher (Visible on Small Screens) */}
              <div className="flex lg:hidden bg-[var(--color-bg)] p-0.5 rounded-lg border border-[var(--color-border)]">
                <button
                  type="button"
                  onClick={() => setMobileView('catalog')}
                  className={`px-3 py-1 text-xs font-bold rounded-md transition-colors ${
                    mobileView === 'catalog'
                      ? 'bg-[var(--color-blue-light)] text-white'
                      : 'text-[var(--color-text-muted)]'
                  }`}
                >
                  📦 Menu ({catalogItems.length})
                </button>
                <button
                  type="button"
                  onClick={() => setMobileView('cart')}
                  className={`px-3 py-1 text-xs font-bold rounded-md transition-colors relative ${
                    mobileView === 'cart'
                      ? 'bg-[var(--color-blue-light)] text-white'
                      : 'text-[var(--color-text-muted)]'
                  }`}
                >
                  🛒 Keranjang
                  {totalItemsCount > 0 && (
                    <span className="ml-1.5 px-1.5 py-0.2 bg-emerald-500 text-white text-[10px] rounded-full">
                      {totalItemsCount}
                    </span>
                  )}
                </button>
              </div>

              {cartLines.length > 0 && (
                <button
                  type="button"
                  onClick={clearCart}
                  className="px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:text-rose-700 hover:bg-rose-50 dark:hover:bg-rose-950/30 rounded-lg transition-colors border border-transparent hover:border-rose-200"
                  title="Kosongkan Keranjang"
                >
                  ✕ Reset
                </button>
              )}
            </div>
          </div>

          {/* Main POS Split: Left (Catalog) + Right (Cart & Checkout) */}
          <div className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-12 gap-3 overflow-hidden">
            {/* Sisi Kiri: Katalog Touch-Grid (7 Kolom pada Desktop/Tablet) */}
            <div
              className={`lg:col-span-7 flex flex-col min-h-0 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-xl shadow-sm overflow-hidden ${
                mobileView === 'cart' ? 'hidden lg:flex' : 'flex'
              }`}
            >
              {/* Search Bar & Custom Item Button */}
              <div className="p-3 border-b border-[var(--color-border)] flex items-center gap-2 shrink-0 bg-[var(--color-bg)]/30">
                <div className="relative flex-1">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--color-text-muted)] text-sm">
                    🔍
                  </span>
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Ketik nama, barcode, atau kode barang..."
                    className="w-full pl-9 pr-8 py-2 text-xs md:text-sm bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-[var(--color-text)] placeholder-[var(--color-text-muted)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)] font-medium"
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery('')}
                      className="absolute inset-y-0 right-0 pr-3 flex items-center text-xs text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
                    >
                      ✕
                    </button>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setCustomItemModalOpen(true)}
                  className="shrink-0 px-3 py-2 text-xs font-bold bg-[var(--color-bg)] hover:bg-[var(--color-border)]/50 border border-[var(--color-border)] text-[var(--color-text)] rounded-lg transition-colors flex items-center gap-1.5"
                  title="Tambah Item Bebas / Non-Inventori"
                >
                  <span className="text-sm font-bold text-emerald-600">＋</span>
                  <span className="hidden sm:inline">Item Bebas</span>
                </button>
              </div>

              {/* Category Pills (1-Tap Filter) */}
              {!invEnabled && (
                <div className="px-3 py-1.5 text-[11px] bg-amber-50 dark:bg-amber-950/30 border-b border-amber-200 dark:border-amber-800/60 text-amber-800 dark:text-amber-300 shrink-0">
                  Mode Gudang Nonaktif — hanya item <strong>Jasa</strong> &amp; <strong>Item Bebas</strong> yang tersedia di kasir.
                </div>
              )}
              <div className="p-2 border-b border-[var(--color-border)] overflow-x-auto flex items-center gap-1.5 shrink-0 no-scrollbar bg-[var(--color-bg)]/10">
                <button
                  type="button"
                  onClick={() => setSelectedCategory('')}
                  className={`px-3 py-1.5 text-xs font-bold rounded-lg shrink-0 transition-colors ${
                    selectedCategory === ''
                      ? 'bg-[var(--color-blue-light)] text-white shadow-xs'
                      : 'bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  Semua ({catalogItems.length})
                </button>
                {categories.map((cat) => {
                  const count = catalogItems.filter((i) => i.category_kode === cat.kode).length;
                  if (!invEnabled && count === 0) return null;
                  const isSelected = selectedCategory === cat.kode;
                  return (
                    <button
                      key={cat.kode}
                      type="button"
                      onClick={() => setSelectedCategory(isSelected ? '' : cat.kode)}
                      className={`px-3 py-1.5 text-xs font-bold rounded-lg shrink-0 transition-colors ${
                        isSelected
                          ? 'bg-[var(--color-blue-light)] text-white shadow-xs'
                          : 'bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
                      }`}
                    >
                      {cat.nama} {count > 0 && `(${count})`}
                    </button>
                  );
                })}
              </div>

              {/* Product Grid (Touch-friendly Tiles) */}
              <div className="flex-1 min-h-0 overflow-y-auto p-3">
                {filteredItems.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center p-8 text-center text-[var(--color-text-muted)]">
                    <span className="text-4xl mb-2">☕</span>
                    <p className="text-sm font-semibold">Tidak ada produk ditemukan.</p>
                    <p className="text-xs mt-1">Coba kata kunci lain atau gunakan tombol "+ Item Bebas".</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-2.5">
                    {filteredItems.map((item) => {
                      const inCart = cartLines.find((l) => l.inv_item_kode === item.kode);
                      const price = item.harga_jual ? Number(item.harga_jual) : (item.harga_beli_wa ? Number(item.harga_beli_wa) : 0);
                      return (
                        <div
                          key={item.kode}
                          onClick={() => handleItemTap(item)}
                          className={`group relative flex flex-col justify-between p-3 rounded-xl border text-left cursor-pointer select-none transition-all duration-150 active:scale-[0.97] hover:shadow-sm ${
                            inCart
                              ? 'bg-blue-50/70 dark:bg-blue-950/30 border-[var(--color-blue-light)] shadow-xs'
                              : 'bg-[var(--color-bg)] border-[var(--color-border)] hover:border-[var(--color-text-muted)]/50'
                          }`}
                        >
                          {/* In-Cart Badge */}
                          {inCart && (
                            <div className="absolute -top-1.5 -right-1.5 bg-emerald-600 text-white font-extrabold text-[11px] px-2 py-0.5 rounded-full shadow-sm">
                              {inCart.qty}×
                            </div>
                          )}

                          <div>
                            <div className="flex items-center justify-between gap-1 mb-1">
                              <span className="text-[10px] font-mono text-[var(--color-text-muted)] truncate">
                                {item.kode}
                              </span>
                              {(() => {
                                const stokVal = item.stok_qty ?? item.stok_tersedia;
                                const isJasa = String(item.jenis || '').toUpperCase() === 'JASA';
                                if (!invEnabled || isJasa || stokVal === undefined || stokVal === null) return null;
                                return (
                                  <span className={`text-[10px] font-semibold ${Number(stokVal) <= 0 ? 'text-amber-500' : 'text-[var(--color-text-muted)]'}`}>
                                    Stok: {stokVal}
                                  </span>
                                );
                              })()}
                            </div>
                            <h3 className="text-xs md:text-sm font-bold text-[var(--color-text)] line-clamp-2 leading-snug">
                              {item.nama}
                            </h3>
                          </div>

                          <div className="mt-2.5 pt-2 border-t border-[var(--color-border)]/50 flex items-center justify-between">
                            <span className="text-xs font-black text-emerald-600 dark:text-emerald-400">
                              {formatRp(price)}
                            </span>
                            <span className="text-[10px] text-[var(--color-text-muted)] uppercase">
                              {item.satuan || 'Pcs'}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            {/* Sisi Kanan: Keranjang Pesanan, Numpad & Kasir (5 Kolom) */}
            <div
              className={`lg:col-span-5 flex flex-col min-h-0 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-xl shadow-sm overflow-hidden ${
                mobileView === 'catalog' ? 'hidden lg:flex' : 'flex'
              }`}
            >
              {/* Cart Header */}
              <div className="p-3 border-b border-[var(--color-border)] flex items-center justify-between bg-[var(--color-bg)]/40 shrink-0">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-[var(--color-text)]">
                    🛒 Pesanan
                  </span>
                  <span className="text-xs font-extrabold px-2 py-0.5 rounded-full bg-[var(--color-blue-light)] text-white">
                    {totalItemsCount}
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-xs text-[var(--color-text-muted)]">Subtotal: </span>
                  <span className="text-xs font-bold text-[var(--color-text)]">
                    {formatRp(subtotalBeforeDiscount)}
                  </span>
                </div>
              </div>

              {/* Cart Items List (Scrollable) */}
              <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-2">
                {cartLines.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center p-6 text-center text-[var(--color-text-muted)]">
                    <span className="text-3xl mb-2">🛍️</span>
                    <p className="text-xs font-semibold">Keranjang Masih Kosong</p>
                    <p className="text-[11px] mt-1 max-w-[200px]">
                      Ketuk produk pada menu di samping untuk menambahkan ke pesanan.
                    </p>
                    <button
                      type="button"
                      onClick={() => setMobileView('catalog')}
                      className="mt-3 lg:hidden px-3 py-1.5 text-xs font-bold bg-[var(--color-blue-light)] text-white rounded-lg"
                    >
                      Buka Katalog Menu
                    </button>
                  </div>
                ) : (
                  cartLines.map((line, index) => {
                    const lineNet = Math.max(
                      0,
                      (Number(line.qty) || 0) * (Number(line.harga_satuan) || 0) - (Number(line.nominal_diskon) || 0)
                    );
                    return (
                      <div
                        key={index}
                        className="p-2.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-xl flex flex-col gap-2"
                      >
                        {/* Title & Remove */}
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0 flex-1">
                            <h4 className="text-xs font-bold text-[var(--color-text)] truncate">
                              {line.item_nama}
                            </h4>
                            <div className="flex items-center gap-2 text-[10px] text-[var(--color-text-muted)] mt-0.5">
                              <span>@ {formatRp(line.harga_satuan)}</span>
                              <span>•</span>
                              <span>{line.satuan}</span>
                              {activePosTax ? (
                                <button
                                  type="button"
                                  onClick={() => updateLine(index, 'is_taxable', !line.is_taxable)}
                                  className={`text-[9px] font-bold px-1.5 py-0.5 rounded border transition-colors ${
                                    line.is_taxable
                                      ? 'bg-blue-100 text-blue-700 border-blue-300 dark:bg-blue-900/40 dark:text-blue-300 dark:border-blue-700'
                                      : 'bg-[var(--color-surface)] text-[var(--color-text-muted)] border-[var(--color-border)] hover:border-blue-400'
                                  }`}
                                  title={`Klik untuk ubah pemungutan ${activeTaxShortLabel} item ini`}
                                >
                                  {line.is_taxable ? `${activeTaxShortLabel} ${activeTaxPersen}%` : `+ ${activeTaxShortLabel}`}
                                </button>
                              ) : null}
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => removeLine(index)}
                            className="text-xs text-[var(--color-text-muted)] hover:text-rose-600 p-1"
                            title="Hapus baris"
                          >
                            ✕
                          </button>
                        </div>

                        {/* Stepper + Subtotal Row */}
                        <div className="flex items-center justify-between gap-2 pt-1 border-t border-[var(--color-border)]/40">
                          {/* Touch Stepper: [-] [Qty] [+] */}
                          <div className="flex items-center bg-[var(--color-surface)] border border-[var(--color-border)] rounded-lg overflow-hidden">
                            <button
                              type="button"
                              onClick={() => handleQtyChange(index, -1)}
                              className="w-8 h-8 flex items-center justify-center font-bold text-sm text-[var(--color-text-muted)] hover:bg-[var(--color-border)]/50 active:bg-[var(--color-border)] transition-colors"
                            >
                              －
                            </button>
                            <input
                              type="number"
                              min="1"
                              value={line.qty}
                              onChange={(e) => updateLine(index, 'qty', Math.max(1, Number(e.target.value) || 1))}
                              className="w-10 h-8 text-center text-xs font-bold bg-transparent text-[var(--color-text)] focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() => handleQtyChange(index, 1)}
                              className="w-8 h-8 flex items-center justify-center font-bold text-sm text-[var(--color-text-muted)] hover:bg-[var(--color-border)]/50 active:bg-[var(--color-border)] transition-colors"
                            >
                              ＋
                            </button>
                          </div>

                          {/* Line Net Total */}
                          <div className="text-right">
                            <span className="text-xs font-black text-emerald-600 dark:text-emerald-400">
                              {formatRp(lineNet)}
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              {/* Bottom Dock: Totals, Payment Method & Numpad / Checkout */}
              <div className="border-t border-[var(--color-border)] p-3 bg-[var(--color-bg)]/60 shrink-0 space-y-2.5">
                {/* Total Summary Row */}
                <div className="space-y-1 text-xs">
                  {availablePosTaxes.length > 1 && (
                    <div className="flex items-center justify-between gap-2 pb-1">
                      <span className="text-[11px] text-[var(--color-text-muted)]">Jenis Pajak POS:</span>
                      <select
                        className="px-2 py-0.5 text-[11px] font-semibold bg-[var(--color-surface)] border border-[var(--color-border)] rounded"
                        value={activePosTax?.kode || ''}
                        onChange={(e) => setSelectedTaxKode(e.target.value)}
                      >
                        {availablePosTaxes.map((t) => (
                          <option key={t.kode} value={t.kode}>
                            {t.nama} ({Number(t.tarif_bp || 0) / 100}%)
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                  {totalDiscount > 0 && (
                    <div className="flex justify-between text-[var(--color-text-muted)]">
                      <span>Total Diskon:</span>
                      <span className="text-rose-500 font-semibold">-{formatRp(totalDiscount)}</span>
                    </div>
                  )}
                  {totalAdditiveTax > 0 && activePosTax && (
                    <div className="flex justify-between text-[var(--color-text-muted)]">
                      <span>{activeTaxShortLabel} ({activeTaxPersen}%):</span>
                      <span className="font-semibold">{formatRp(totalAdditiveTax)}</span>
                    </div>
                  )}
                  <div className="flex justify-between items-baseline pt-1 border-t border-[var(--color-border)]/60">
                    <span className="text-xs font-bold text-[var(--color-text-muted)] uppercase">
                      Total Tagihan
                    </span>
                    <span className="text-base md:text-lg font-black text-emerald-600 dark:text-emerald-400">
                      {formatRp(totalTagihan)}
                    </span>
                  </div>
                </div>

                {/* Payment Method Segmented Buttons (NO DROPDOWN!) */}
                <div className="grid grid-cols-2 gap-1.5 p-1 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-xl">
                  <button
                    type="button"
                    onClick={() => setPaymentMethod('TUNAI')}
                    className={`py-2 text-xs font-bold rounded-lg transition-colors flex items-center justify-center gap-1.5 ${
                      paymentMethod === 'TUNAI'
                        ? 'bg-emerald-600 text-white shadow-xs'
                        : 'text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
                    }`}
                  >
                    <span>💵</span>
                    <span>Kas Tunai</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setPaymentMethod('TRANSFER')}
                    className={`py-2 text-xs font-bold rounded-lg transition-colors flex items-center justify-center gap-1.5 ${
                      paymentMethod === 'TRANSFER'
                        ? 'bg-[var(--color-blue-light)] text-white shadow-xs'
                        : 'text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
                    }`}
                  >
                    <span>💳</span>
                    <span>Transfer / QRIS</span>
                  </button>
                </div>

                {/* TRANSFER: Bank Accounts as 1-tap Cards */}
                {paymentMethod === 'TRANSFER' && (
                  <div className="space-y-1.5">
                    <label className="block text-[11px] font-semibold text-[var(--color-text-muted)]">
                      Rekening Bank / QRIS Tujuan:
                    </label>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 max-h-[110px] overflow-y-auto">
                      {bankAccounts.map((b) => {
                        const isSelected = bankAccountKode === b.kode;
                        return (
                          <div
                            key={b.kode}
                            onClick={() => setBankAccountKode(b.kode)}
                            className={`p-2 rounded-lg border text-left cursor-pointer transition-colors ${
                              isSelected
                                ? 'bg-blue-50 dark:bg-blue-950/40 border-[var(--color-blue-light)]'
                                : 'bg-[var(--color-surface)] border-[var(--color-border)] hover:border-[var(--color-text-muted)]'
                            }`}
                          >
                            <div className="text-xs font-bold text-[var(--color-text)] truncate">
                              {b.bank_nama || b.nama}
                            </div>
                            <div className="text-[10px] font-mono text-[var(--color-text-muted)] truncate">
                              {b.no_rekening || b.kode}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* TUNAI: Quick Presets & On-Screen Numpad */}
                {paymentMethod === 'TUNAI' && (
                  <div className="space-y-2">
                    {/* Quick Cash Presets */}
                    <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
                      {quickCashOptions.map((opt) => (
                        <button
                          key={opt.label}
                          type="button"
                          onClick={() => setBayarNominal(opt.value)}
                          className={`px-2.5 py-1 text-xs font-bold rounded-lg border shrink-0 transition-colors ${
                            bayarNominal === opt.value
                              ? 'bg-amber-500 text-white border-amber-600 shadow-xs'
                              : 'bg-[var(--color-surface)] border-[var(--color-border)] text-[var(--color-text)] hover:bg-[var(--color-border)]/40'
                          }`}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>

                    {/* Cash Received & Kembalian Box */}
                    <div className="p-2.5 bg-amber-50/80 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/40 rounded-xl space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-amber-950 dark:text-amber-200">
                          Uang Diterima:
                        </span>
                        <div className="w-36 text-right">
                          <CurrencyInput
                            value={bayarNominal}
                            onChange={(v) => setBayarNominal(v)}
                            placeholder="0"
                            className="w-full px-2 py-1 text-right text-sm font-bold bg-white dark:bg-black/30 border border-amber-300 dark:border-amber-700 rounded-lg text-amber-900 dark:text-amber-100 focus:outline-none focus:ring-2 focus:ring-amber-500"
                          />
                        </div>
                      </div>

                      {/* Real-time Kembalian / Kurang */}
                      <div className="flex justify-between items-center text-xs pt-1 border-t border-amber-200/50 dark:border-amber-800/30">
                        <span className="font-semibold text-amber-800 dark:text-amber-300">
                          {kurangNominal > 0 ? 'Kurang Bayar:' : 'Kembalian:'}
                        </span>
                        <span
                          className={`text-sm font-black ${
                            kurangNominal > 0
                              ? 'text-rose-600 dark:text-rose-400'
                              : 'text-emerald-700 dark:text-emerald-300'
                          }`}
                        >
                          {formatRp(kurangNominal > 0 ? kurangNominal : kembalian)}
                        </span>
                      </div>
                    </div>

                    {/* Toggleable Touch Numpad */}
                    <div className="flex justify-between items-center px-1">
                      <button
                        type="button"
                        onClick={() => setShowNumpad(!showNumpad)}
                        className="text-[11px] font-semibold text-[var(--color-blue-light)] hover:underline flex items-center gap-1"
                      >
                        <span>{showNumpad ? '▼ Sembunyikan' : '▲ Tampilkan'} Papan Angka Sentuh</span>
                      </button>
                    </div>

                    {showNumpad && (
                      <div className="grid grid-cols-4 gap-1 p-1 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-xl">
                        {['7', '8', '9', '⌫', '4', '5', '6', 'C', '1', '2', '3', '000', '0', '00'].map((key) => {
                          if (key === '00') return null;
                          const isSpecial = key === 'C' || key === '⌫';
                          return (
                            <button
                              key={key}
                              type="button"
                              onClick={() => handleNumpadPress(key)}
                              className={`h-9 font-bold text-xs rounded-lg transition-colors flex items-center justify-center select-none active:scale-95 ${
                                isSpecial
                                  ? 'bg-rose-100 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300 hover:bg-rose-200'
                                  : key === '000'
                                  ? 'bg-[var(--color-border)]/50 text-[var(--color-text)] font-mono text-[11px]'
                                  : 'bg-[var(--color-bg)] text-[var(--color-text)] hover:bg-[var(--color-border)]/40 border border-[var(--color-border)]/60 text-sm'
                              }`}
                            >
                              {key}
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* Big Checkout Button */}
                <Button
                  variant="primary"
                  onClick={handleCheckout}
                  disabled={submitting || totalTagihan <= 0 || (paymentMethod === 'TUNAI' && bayarNominal < totalTagihan)}
                  className="w-full py-3 text-sm font-bold shadow-md bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl"
                >
                  {submitting
                    ? 'Memproses Transaksi...'
                    : `Selesaikan & Posting (${formatRp(totalTagihan)})`}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Riwayat Transaksi */}
      {activeTab === 'history' && (
        <div className="flex-1 min-h-0 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-xl shadow-sm flex flex-col overflow-hidden">
          <div className="p-4 border-b border-[var(--color-border)] flex justify-between items-center shrink-0">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--color-text-muted)]">
              Daftar Penjualan Kas Langsung (Terbaru)
            </span>
            <Button size="sm" variant="secondary" onClick={loadHistory} disabled={loading}>
              🔄 Segarkan
            </Button>
          </div>

          <div className="flex-1 min-h-0 overflow-y-auto">
            {loading ? (
              <div className="p-8 text-center text-sm text-[var(--color-text-muted)]">
                Memuat riwayat penjualan...
              </div>
            ) : historyList.length === 0 ? (
              <div className="p-8 text-center text-sm text-[var(--color-text-muted)]">
                Belum ada transaksi penjualan kas langsung tercatat.
              </div>
            ) : (
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-[var(--color-bg)]/80 text-[var(--color-text-muted)] sticky top-0 border-b border-[var(--color-border)] z-10">
                  <tr>
                    <th className="py-2.5 px-4 font-semibold">No. Faktur</th>
                    <th className="py-2.5 px-4 font-semibold">Tanggal</th>
                    <th className="py-2.5 px-4 font-semibold">Pelanggan</th>
                    <th className="py-2.5 px-4 font-semibold">Metode Bayar</th>
                    <th className="py-2.5 px-4 font-semibold text-right">Total Transaksi</th>
                    <th className="py-2.5 px-4 font-semibold text-center">Status</th>
                    <th className="py-2.5 px-4 font-semibold text-center">Aksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {historyList.map((row) => (
                    <tr key={row.kode} className="hover:bg-[var(--color-bg)]/40 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-[var(--color-text)]">
                        {row.kode}
                      </td>
                      <td className="py-3 px-4 text-[var(--color-text)]">{row.tanggal}</td>
                      <td className="py-3 px-4 text-[var(--color-text)]">{row.customer_nama}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-bg)] border border-[var(--color-border)]">
                          {row.payment_method_kode || 'TUNAI'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right font-bold text-emerald-600 dark:text-emerald-400">
                        {formatRp(row.total)}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            row.status === 'LUNAS'
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300'
                              : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400'
                          }`}
                        >
                          {row.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center space-x-2">
                        <button
                          type="button"
                          onClick={() => handleViewDetail(row.kode)}
                          className="text-[var(--color-blue-light)] hover:underline font-semibold"
                        >
                          Detail
                        </button>
                        {row.status !== 'VOID' && (
                          <button
                            type="button"
                            onClick={() => handleOpenVoid(row.kode)}
                            className="text-red-500 hover:underline font-semibold"
                          >
                            Batalkan
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* Modal Detail Transaksi */}
      <Modal
        isOpen={detailModalOpen}
        onClose={() => setDetailModalOpen(false)}
        title={`Detail Transaksi: ${selectedDetail?.kode || ''}`}
      >
        {selectedDetail && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 p-3 bg-[var(--color-bg)] rounded-lg">
              <div>
                <span className="text-[var(--color-muted)] block">Tanggal:</span>
                <span className="font-semibold">{selectedDetail.tanggal}</span>
              </div>
              <div>
                <span className="text-[var(--color-muted)] block">Pelanggan:</span>
                <span className="font-semibold">{selectedDetail.customer_nama}</span>
              </div>
              <div>
                <span className="text-[var(--color-muted)] block">No. Jurnal GL:</span>
                <span className="font-mono font-semibold">{selectedDetail.journal_kode || '-'}</span>
              </div>
              <div>
                <span className="text-[var(--color-muted)] block">Status:</span>
                <span className="font-bold text-[var(--color-green-dark)]">{selectedDetail.status}</span>
              </div>
            </div>

            <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
              <table className="w-full text-left">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] border-b border-[var(--color-border)]">
                  <tr>
                    <th className="p-2">Item</th>
                    <th className="p-2 text-center">Qty</th>
                    <th className="p-2 text-right">Jumlah Kotor</th>
                    <th className="p-2 text-right">Potongan</th>
                    <th className="p-2 text-right">Subtotal</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {selectedDetail.lines?.map((l, i) => (
                    <tr key={i}>
                      <td className="p-2">
                        <div className="font-semibold">{l.item_nama}</div>
                        <div className="text-[10px] text-[var(--color-muted)]">{l.inv_item_kode}</div>
                      </td>
                      <td className="p-2 text-center">
                        {l.qty} {l.satuan}
                      </td>
                      <td className="p-2 text-right font-mono-num">{formatRp(l.nominal)}</td>
                      <td className="p-2 text-right font-mono-num text-[var(--color-red)]">
                        {Number(l.nominal_diskon || 0) > 0 ? `-${formatRp(l.nominal_diskon)}` : '-'}
                      </td>
                      <td className="p-2 text-right font-mono-num font-bold">
                        {formatRp(Number(l.nominal || 0) - Number(l.nominal_diskon || 0))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="p-3 bg-[var(--color-bg)] rounded-lg space-y-1 text-xs">
              {Number(selectedDetail.total_diskon || 0) > 0 && (
                <>
                  <div className="flex justify-between text-[var(--color-muted)]">
                    <span>Total Kotor:</span>
                    <span className="font-mono-num">{formatRp(selectedDetail.total_bruto)}</span>
                  </div>
                  <div className="flex justify-between text-[var(--color-red)]">
                    <span>Potongan Diskon:</span>
                    <span className="font-mono-num">-{formatRp(selectedDetail.total_diskon)}</span>
                  </div>
                </>
              )}
              <div className="flex justify-between text-[var(--color-muted)]">
                <span>Subtotal (DPP):</span>
                <span className="font-mono-num font-semibold">{formatRp(selectedDetail.dpp_net ?? selectedDetail.total_before_tax)}</span>
              </div>
              {Number(selectedDetail.ppn || 0) > 0 && (
                <div className="flex justify-between text-[var(--color-amber)]">
                  <span>+ PPN:</span>
                  <span className="font-mono-num font-semibold">+{formatRp(selectedDetail.ppn)}</span>
                </div>
              )}
              {Number(selectedDetail.pb1 || 0) > 0 && (
                <div className="flex justify-between text-[var(--color-amber)]">
                  <span>+ PB1:</span>
                  <span className="font-mono-num font-semibold">+{formatRp(selectedDetail.pb1)}</span>
                </div>
              )}
              {Number(selectedDetail.pph || 0) > 0 && (
                <div className="flex justify-between text-[var(--color-red)]">
                  <span>- Potongan PPh:</span>
                  <span className="font-mono-num font-semibold">-{formatRp(selectedDetail.pph)}</span>
                </div>
              )}
              <div className="flex justify-between pt-1.5 border-t border-[var(--color-border)] text-sm font-bold">
                <span>Total Akhir:</span>
                <span className="font-mono-num">{formatRp(selectedDetail.total)}</span>
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Modal Konfirmasi Void */}
      <Modal
        isOpen={voidModalOpen}
        onClose={() => setVoidModalOpen(false)}
        title={`Batalkan Transaksi (VOID): ${voidTargetKode}`}
      >
        <div className="space-y-4 text-xs">
          <p className="text-[var(--color-text-muted)]">
            {invEnabled
              ? 'Tindakan ini akan membatalkan faktur penjualan kas, membatalkan jurnal transaksi di GL, dan mengembalikan kuantitas stok fisik ke gudang persediaan.'
              : 'Tindakan ini akan membatalkan faktur penjualan kas dan membatalkan jurnal transaksi di GL.'}
          </p>
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Alasan Pembatalan:
            </label>
            <textarea
              rows={3}
              value={voidReason}
              onChange={(e) => setVoidReason(e.target.value)}
              placeholder="Contoh: Salah input pesanan / pelanggan batal..."
              className={inputClass}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={() => setVoidModalOpen(false)}>
              Batal
            </Button>
            <Button variant="danger" onClick={handleConfirmVoid}>
              Konfirmasi Void
            </Button>
          </div>
        </div>
      </Modal>

      {/* ── Modal 1: Pilih Pelanggan (Searchable & Touch-Friendly) ── */}
      <Modal
        isOpen={customerModalOpen}
        onClose={() => setCustomerModalOpen(false)}
        title="Pilih Pelanggan"
      >
        <div className="space-y-3 text-xs">
          <input
            type="text"
            value={customerSearch}
            onChange={(e) => setCustomerSearch(e.target.value)}
            placeholder="🔍 Cari nama atau kode pelanggan..."
            className={inputClass}
            autoFocus
          />

          <button
            type="button"
            onClick={() => {
              setCustomerKode('');
              setCustomerModalOpen(false);
            }}
            className={`w-full p-2.5 rounded-lg border text-left font-semibold transition-colors flex items-center justify-between ${
              !customerKode
                ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-500 text-emerald-800 dark:text-emerald-200'
                : 'bg-[var(--color-bg)] border-[var(--color-border)] hover:bg-[var(--color-border)]/40'
            }`}
          >
            <span>⭐ Pelanggan Walk-In / Tunai Umum (Default)</span>
            {!customerKode && <span className="text-xs">✓ Dipilih</span>}
          </button>

          <div className="max-h-60 overflow-y-auto space-y-1.5 divide-y divide-[var(--color-border)]">
            {customers
              .filter((c) => {
                if (!customerSearch.trim()) return true;
                const q = customerSearch.toLowerCase();
                return (c.nama || '').toLowerCase().includes(q) || (c.kode || '').toLowerCase().includes(q);
              })
              .map((c) => {
                const isSelected = customerKode === c.kode;
                return (
                  <div
                    key={c.kode}
                    onClick={() => {
                      setCustomerKode(c.kode);
                      setCustomerModalOpen(false);
                    }}
                    className={`p-2 rounded-lg cursor-pointer transition-colors flex items-center justify-between ${
                      isSelected
                        ? 'bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 font-bold'
                        : 'hover:bg-[var(--color-bg)]'
                    }`}
                  >
                    <div>
                      <div className="font-semibold text-[var(--color-text)]">{c.nama}</div>
                      <div className="text-[10px] text-[var(--color-text-muted)] font-mono">
                        {c.kode} {c.telepon ? `• ${c.telepon}` : ''}
                      </div>
                    </div>
                    {isSelected && <span className="text-xs text-blue-600 font-bold">✓</span>}
                  </div>
                );
              })}
          </div>
        </div>
      </Modal>

      {/* ── Modal 2: Pilih Lokasi Gudang / Rak ── */}
      {invEnabled && (
        <Modal
          isOpen={locationModalOpen}
          onClose={() => setLocationModalOpen(false)}
          title="Pilih Gudang / Rak Pengeluaran Stok"
        >
          <div className="space-y-2 text-xs">
            {locations.map((loc) => {
              const isSelected = locationKode === loc.kode;
              return (
                <div
                  key={loc.kode}
                  onClick={() => {
                    setLocationKode(loc.kode);
                    setLocationModalOpen(false);
                  }}
                  className={`p-3 rounded-xl border cursor-pointer transition-colors flex items-center justify-between ${
                    isSelected
                      ? 'bg-blue-50 dark:bg-blue-950/40 border-[var(--color-blue-light)] text-blue-700 dark:text-blue-300 font-bold'
                      : 'bg-[var(--color-bg)] border-[var(--color-border)] hover:border-[var(--color-text-muted)]'
                  }`}
                >
                  <div>
                    <div className="font-bold text-sm text-[var(--color-text)]">{loc.nama}</div>
                    <div className="text-[10px] text-[var(--color-text-muted)] font-mono">
                      {loc.kode} {loc.deskripsi ? `• ${loc.deskripsi}` : ''}
                    </div>
                  </div>
                  {isSelected && <span className="text-base text-blue-600 font-bold">✓</span>}
                </div>
              );
            })}
          </div>
        </Modal>
      )}

      {/* ── Modal 3: Struk & Catatan Transaksi ── */}
      <Modal
        isOpen={notesModalOpen}
        onClose={() => setNotesModalOpen(false)}
        title="Struk & Catatan Tambahan"
      >
        <div className="space-y-3 text-xs">
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text-muted)] mb-1">
              Nomor Struk / Referensi Eksternal
            </label>
            <input
              type="text"
              value={noRefEksternal}
              onChange={(e) => setNoRefEksternal(e.target.value)}
              placeholder="Contoh: POS-STRUK-001 / INV-2026-X"
              className={inputClass}
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text-muted)] mb-1">
              Catatan Transaksi
            </label>
            <textarea
              rows={3}
              value={keterangan}
              onChange={(e) => setKeterangan(e.target.value)}
              placeholder="Keterangan atau permintaan khusus..."
              className={inputClass}
            />
          </div>
          <div className="flex justify-end pt-2">
            <Button variant="primary" onClick={() => setNotesModalOpen(false)}>
              Simpan & Tutup
            </Button>
          </div>
        </div>
      </Modal>

      {/* ── Modal 4: Tambah Item Kustom / Non-Inventori ── */}
      <Modal
        isOpen={customItemModalOpen}
        onClose={() => setCustomItemModalOpen(false)}
        title="Tambah Item Bebas / Jasa Kustom"
      >
        <div className="space-y-3 text-xs">
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Nama Barang / Jasa <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              value={customItemForm.nama}
              onChange={(e) => setCustomItemForm({ ...customItemForm, nama: e.target.value })}
              placeholder="Contoh: Ongkos Kirim / Jasa Giling Kopi"
              className={inputClass}
              autoFocus
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                Kuantitas (Qty)
              </label>
              <input
                type="number"
                min="1"
                value={customItemForm.qty}
                onChange={(e) =>
                  setCustomItemForm({
                    ...customItemForm,
                    qty: Math.max(1, Number(e.target.value) || 1),
                  })
                }
                className={inputClass}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                Satuan
              </label>
              <input
                type="text"
                value={customItemForm.satuan}
                onChange={(e) => setCustomItemForm({ ...customItemForm, satuan: e.target.value })}
                placeholder="Pcs / Jam / Paket"
                className={inputClass}
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Harga Satuan (Rp) <span className="text-rose-500">*</span>
            </label>
            <CurrencyInput
              value={customItemForm.harga}
              onChange={(v) => setCustomItemForm({ ...customItemForm, harga: v })}
              placeholder="0"
              className={inputClass}
            />
          </div>
          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="custom-taxable"
              disabled={!activePosTax}
              checked={Boolean(activePosTax && customItemForm.is_taxable)}
              onChange={(e) => setCustomItemForm({ ...customItemForm, is_taxable: e.target.checked })}
              className={`rounded border-[var(--color-border)] text-[var(--color-blue-light)] focus:ring-0 ${
                !activePosTax ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
              }`}
            />
            <label
              htmlFor="custom-taxable"
              className={`text-xs font-medium ${
                !activePosTax ? 'text-[var(--color-text-muted)] cursor-not-allowed' : 'cursor-pointer'
              }`}
            >
              {activePosTax
                ? `Kenakan ${activeTaxShortLabel} (${activeTaxPersen}%)`
                : 'Pajak Penjualan belum tersedia (butuh PKP untuk PPN atau COA Utang PB1)'}
            </label>
          </div>
          <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
            <Button variant="secondary" onClick={() => setCustomItemModalOpen(false)}>
              Batal
            </Button>
            <Button variant="primary" onClick={handleAddCustomItem}>
              Tambah ke Pesanan
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
