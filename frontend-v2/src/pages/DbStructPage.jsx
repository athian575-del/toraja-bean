import { useState } from 'react';
import { Card } from '../components/ui';

const DB_TABLES = [
  { name: 'settings', desc: 'Konfigurasi perusahaan', cols: [['key', 'TEXT PK'], ['value', 'TEXT']] },
  { name: 'branches', desc: 'Identitas node kantor pusat & cabang', cols: [['branch_id', 'INT PK'], ['kode', 'TEXT UNIQUE'], ['nama', 'TEXT'], ['pic_employee_kode', 'TEXT FK→employees'], ['is_active', 'INT']] },
  { name: 'idempotency_keys', desc: 'Jejak kunci idempotensi transaksi API', cols: [['key', 'TEXT PK'], ['status_code', 'INTEGER'], ['response_body', 'TEXT'], ['created_at', 'TEXT']] },
  { name: 'coa', desc: 'Chart of Accounts', cols: [['id', 'INT PK'], ['kode', 'TEXT UNIQUE'], ['nama', 'TEXT'], ['category_id', 'INT FK→coa_categories'], ['parent_id', 'INT FK→coa'], ['is_leaf', 'INT'], ['is_contra', 'INT'], ['is_active', 'INT'], ['branch_id', 'INT FK→branches']] },
  { name: 'cost_centers', desc: 'Proyek / Cost Center', cols: [['kode', 'TEXT PK'], ['nama', 'TEXT'], ['status', 'TEXT'], ['customer_kode', 'TEXT FK→customers'], ['branch_id', 'INT FK→branches'], ['keterangan', 'TEXT']] },
  { name: 'vendors', desc: 'Master Vendor/Supplier', cols: [['kode', 'TEXT PK'], ['nama', 'TEXT'], ['npwp', 'TEXT'], ['no_telp', 'TEXT'], ['email', 'TEXT'], ['alamat', 'TEXT'], ['is_pkp', 'INT'], ['is_active', 'INT'], ['branch_id', 'INT FK→branches']] },
  { name: 'customers', desc: 'Master Customer/Klien', cols: [['kode', 'TEXT PK'], ['nama', 'TEXT'], ['npwp', 'TEXT'], ['no_telp', 'TEXT'], ['email', 'TEXT'], ['alamat', 'TEXT'], ['is_pkp', 'INT'], ['is_active', 'INT'], ['branch_id', 'INT FK→branches']] },
  { name: 'journal_header', desc: 'Header setiap jurnal transaksi', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['modul', 'TEXT'], ['keterangan', 'TEXT'], ['source_type', 'TEXT'], ['source_kode', 'TEXT'], ['branch_id', 'INT FK→branches'], ['is_void', 'INT']] },
  { name: 'journal_lines', desc: 'Baris debit/kredit per jurnal', cols: [['header_kode', 'TEXT PK1/FK→journal_header'], ['id', 'INT PK2'], ['coa_kode', 'TEXT FK→coa'], ['debit', 'INTEGER'], ['kredit', 'INTEGER'], ['keterangan', 'TEXT'], ['cost_center', 'TEXT FK→cost_centers'], ['customer_kode', 'TEXT FK→customers'], ['vendor_kode', 'TEXT FK→vendors'], ['employee_kode', 'TEXT FK→employees'], ['worker_kode', 'TEXT FK→workers']] },
  { name: 'saldo_awal', desc: 'Saldo awal per akun per cabang & periode', cols: [['branch_id', 'INT PK1/FK→branches'], ['coa_kode', 'TEXT PK2/FK→coa'], ['periode', 'TEXT PK3'], ['debit', 'INTEGER'], ['kredit', 'INTEGER']] },
  { name: 'annual_closings', desc: 'Siklus tutup buku tahunan & jurnal penutup', cols: [['kode', 'TEXT PK'], ['fiscal_year', 'INTEGER'], ['branch_id', 'INT FK→branches'], ['status', 'TEXT'], ['closing_journal_1_kode', 'TEXT FK→journal_header'], ['closing_journal_2_kode', 'TEXT FK→journal_header'], ['journal_2_disposition', 'TEXT']] },
  { name: 'labor_groups', desc: 'Grup mandor/tukang', cols: [['id', 'INT PK'], ['kode', 'TEXT UNIQUE'], ['nama', 'TEXT'], ['mandor_worker_kode', 'TEXT FK→workers'], ['is_active', 'INT'], ['branch_id', 'INT FK→branches']] },
  { name: 'labor_members', desc: 'Anggota grup (Mandor/Tukang/Kenek)', cols: [['id', 'INT PK'], ['group_id', 'INT FK→labor_groups'], ['worker_kode', 'TEXT FK→workers'], ['nama', 'TEXT'], ['jabatan', 'TEXT'], ['is_active', 'INT'], ['branch_id', 'INT FK→branches']] },
  { name: 'employees', desc: 'Karyawan kantor tetap', cols: [['id', 'INT PK'], ['kode', 'TEXT UNIQUE'], ['nama', 'TEXT'], ['jabatan', 'TEXT'], ['no_ktp', 'TEXT'], ['npwp', 'TEXT'], ['gaji_pokok', 'INTEGER'], ['ikut_bpjs_kes', 'INT'], ['no_bpjs_kes', 'TEXT'], ['ikut_bpjs_tk', 'INT'], ['no_bpjs_tk', 'TEXT'], ['is_active', 'INT'], ['branch_id', 'INT FK→branches']] },
  { name: 'upah_header', desc: 'Header pembayaran upah lapangan', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['group_id', 'INT FK→labor_groups'], ['cost_center', 'TEXT FK→cost_centers'], ['tipe_upah', 'TEXT'], ['tgl_mulai', 'TEXT'], ['tgl_akhir', 'TEXT'], ['status', 'TEXT'], ['payment_status', 'TEXT'], ['branch_id', 'INT FK→branches']] },
  { name: 'upah_lines', desc: 'Detail upah per anggota', cols: [['header_kode', 'TEXT PK1/FK→upah_header'], ['id', 'INT PK2'], ['member_id', 'INT FK→labor_members'], ['worker_kode', 'TEXT'], ['upah_pokok', 'INTEGER'], ['lembur', 'INTEGER'], ['uang_makan', 'INTEGER'], ['uang_transport', 'INTEGER'], ['pot_kasbon', 'INTEGER'], ['pot_pph21', 'INTEGER']] },
  { name: 'gaji_header', desc: 'Header penggajian kantor bulanan', cols: [['kode', 'TEXT PK'], ['periode', 'TEXT'], ['tanggal', 'TEXT'], ['status', 'TEXT'], ['payment_status', 'TEXT'], ['branch_id', 'INT FK→branches']] },
  { name: 'gaji_lines', desc: 'Detail gaji per karyawan', cols: [['header_kode', 'TEXT PK1/FK→gaji_header'], ['id', 'INT PK2'], ['employee_kode', 'TEXT FK→employees'], ['gaji_pokok', 'INTEGER'], ['tunj_jabatan', 'INTEGER'], ['pot_bpjs_kes', 'INTEGER'], ['pot_bpjs_tk', 'INTEGER'], ['pot_pph21', 'INTEGER'], ['pot_kasbon', 'INTEGER']] },
  { name: 'kasbon', desc: 'Kasbon karyawan, tukang, & vendor', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['tipe', 'TEXT'], ['employee_kode', 'TEXT FK→employees'], ['worker_kode', 'TEXT FK→workers'], ['vendor_kode', 'TEXT FK→vendors'], ['nominal', 'INTEGER'], ['status', 'TEXT'], ['bank_account_kode', 'TEXT FK→bank_accounts'], ['sumber_dana_kode', 'TEXT FK→sumber_dana'], ['ref_bank_index', 'TEXT FK→bank_statements'], ['branch_id', 'INT FK→branches']] },
  { name: 'payment_out_header', desc: 'Header pengeluaran kas/bank & pelunasan', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['vendor_kode', 'TEXT FK→vendors'], ['employee_kode', 'TEXT FK→employees'], ['worker_kode', 'TEXT FK→workers'], ['payment_method_kode', 'TEXT FK→payment_methods'], ['bank_account_kode', 'TEXT FK→bank_accounts'], ['sumber_dana_kode', 'TEXT FK→sumber_dana'], ['nominal_total', 'INTEGER'], ['status', 'TEXT'], ['status_pencairan', 'TEXT'], ['journal_kode', 'TEXT FK→journal_header'], ['branch_id', 'INT FK→branches']] },
  { name: 'payment_in_header', desc: 'Header penerimaan kas/bank & pelunasan piutang', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['customer_kode', 'TEXT FK→customers'], ['employee_kode', 'TEXT FK→employees'], ['payment_method_kode', 'TEXT FK→payment_methods'], ['bank_account_kode', 'TEXT FK→bank_accounts'], ['nominal_total', 'INTEGER'], ['status', 'TEXT'], ['journal_kode', 'TEXT FK→journal_header'], ['branch_id', 'INT FK→branches']] },
];

export default function DbStructPage() {
  const [expanded, setExpanded] = useState({});

  const toggleExpand = (idx) => {
    setExpanded(p => ({ ...p, [idx]: !p[idx] }));
  };

  const getTypeColor = (type) => {
    if (type.includes('PK')) return 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30';
    if (type.includes('FK')) return 'bg-[var(--color-amber-light)] text-[var(--color-amber)] border-[var(--color-amber)]/30';
    return 'bg-[var(--color-bg)] text-[var(--color-muted)] border-[var(--color-border)]';
  };

  return (
    <div className="space-y-6 p-4 max-w-4xl mx-auto">
      <div className="flex justify-between items-end border-b border-[var(--color-border)] pb-4">
        <div>
          <h2 className="text-2xl font-bold text-[var(--color-text)]">Struktur Database (FIN-06)</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1">Diagram relasi dan struktur tabel sistem COFFEE ERP.</p>
        </div>
      </div>

      <div className="space-y-4">
        {DB_TABLES.map((t, idx) => (
          <Card key={idx} className="overflow-hidden">
            <div 
              className="p-4 cursor-pointer hover:bg-[var(--color-bg)] transition-colors flex justify-between items-center"
              onClick={() => toggleExpand(idx)}
            >
              <div>
                <span className="font-mono text-sm font-bold text-[var(--color-blue)] mr-3">{t.name}</span>
                <span className="text-sm text-[var(--color-muted)]">{t.desc}</span>
              </div>
              <div className="text-[var(--color-muted)]">
                {expanded[idx] ? '▲' : '▼'}
              </div>
            </div>
            
            {expanded[idx] && (
              <div className="border-t border-[var(--color-border)] p-0 bg-[var(--color-card)] overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                    <tr>
                      <th className="px-4 py-2 text-left">Nama Kolom</th>
                      <th className="px-4 py-2 text-left">Tipe Data / Relasi</th>
                    </tr>
                  </thead>
                  <tbody>
                    {t.cols.map(([colName, colType], cIdx) => (
                      <tr key={cIdx} className="border-b border-[var(--color-border)] last:border-0 hover:bg-[var(--color-bg)]/50">
                        <td className="px-4 py-2 font-mono text-[13px] font-semibold text-[var(--color-text)]">{colName}</td>
                        <td className="px-4 py-2">
                          <span className={`inline-block px-2 py-0.5 rounded text-xs font-mono border ${getTypeColor(colType)}`}>
                            {colType}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
