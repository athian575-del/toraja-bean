import { formatNumber } from '../utils/format';
import { useState, useEffect } from 'react';
import { SearchableSelect, AsyncSearchableSelect } from './ui';
import { getCustomers, getVendors } from '../api/partner';
import { getSalesInvoices, getPurchaseInvoices } from '../api/purchase';
import { TX } from '../api/enums';

const formatRupiah = formatNumber;

export default function SmartPartnerInvoiceSelect({
  type, // 'sales' | 'purchase'
  partnerKode,
  refKode,
  onChange,
  disabled
}) {
  const [invoices, setInvoices] = useState([]);
  const [loadingInvoices, setLoadingInvoices] = useState(false);

  /* ==============================================================================
   * [CONSOLIDATED TO src/utils/format]
   * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
   * const formatRupiah = (val) => {
   *   if (!val) return '0';
   *   return parseInt(val).toLocaleString('id-ID');
   * };
   * ============================================================================== */
  // ARCHIVED: const formatRupiah = formatNumber;

  useEffect(() => {
    let active = true;
    if (!partnerKode) return;

    const fetchInvoices = async () => {
      setLoadingInvoices(true);
      try {
        if (type === 'sales') {
          const res = await getSalesInvoices({ customer_kode: partnerKode });
          const data = Array.isArray(res) ? res : (res?.data || []);
          const openInvs = data.filter(i => i.status === TX.OUTSTANDING || i.status === TX.PARTIAL || i.sisa_piutang > 0);
          if (active) {
            setInvoices(openInvs.map(i => ({ 
              value: i.kode, 
              label: `${i.kode} - ${i.customer_nama || i.customer_kode} (Rp ${formatRupiah(i.sisa_piutang ?? i.total)})` 
            })));
          }
        } else {
          const res = await getPurchaseInvoices({ vendor_kode: partnerKode });
          const data = Array.isArray(res) ? res : (res?.data || []);
          const openInvs = data.filter(i => i.status === TX.OUTSTANDING || i.status === TX.PARTIAL || i.sisa_hutang > 0);
          if (active) {
            setInvoices(openInvs.map(i => ({ 
              value: i.kode, 
              label: `${i.kode} - ${i.vendor_nama || i.vendor_kode} (Rp ${formatRupiah(i.sisa_hutang ?? i.total)})` 
            })));
          }
        }
      } catch (e) {
        console.error(e);
        if (active) setInvoices([]);
      } finally {
        if (active) setLoadingInvoices(false);
      }
    };

    const timer = window.setTimeout(fetchInvoices, 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [type, partnerKode]);

  const visibleInvoices = partnerKode ? invoices : [];

  const handlePartnerChange = (newPartnerKode) => {
    // Jika partner diganti, auto clear refKode via onChange (Poka-Yoke internal)
    onChange({ partnerKode: newPartnerKode, refKode: null });
  };

  const handleInvoiceChange = (newRefKode) => {
    onChange({ partnerKode, refKode: newRefKode });
  };

  const fetchPartnerOptions = async (query) => {
    try {
      if (type === 'sales') {
        const data = await getCustomers(query ? { q: query, limit: 50 } : { limit: 50 });
        const all = Array.isArray(data) ? data : (data.data || []);
        return all.map(c => ({ value: c.kode, label: `${c.kode} - ${c.nama}` }));
      } else {
        const data = await getVendors(query ? { q: query, limit: 50 } : { limit: 50 });
        const all = Array.isArray(data) ? data : (data.data || []);
        return all.map(v => ({ value: v.kode, label: `${v.kode} - ${v.nama}` }));
      }
    } catch (e) {
      console.error(e);
      return [];
    }
  };

  return (
    <div className="w-full flex gap-2">
      <div className="w-1/2">
        <AsyncSearchableSelect
          fetchOptions={fetchPartnerOptions}
          value={partnerKode || ''}
          onChange={handlePartnerChange}
          placeholder={`Ketik cari ${type === 'sales' ? 'Customer' : 'Vendor'}...`}
          disabled={disabled}
        />
      </div>
      <div className="w-1/2">
        <SearchableSelect
          options={visibleInvoices}
          value={refKode || ''}
          onChange={handleInvoiceChange}
          placeholder={`Pilih ${type === 'sales' ? 'Invoice' : 'Bill'}...`}
          disabled={disabled || loadingInvoices || !partnerKode}
        />
      </div>
    </div>
  );
}
