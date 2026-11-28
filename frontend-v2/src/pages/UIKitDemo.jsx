import { useState } from 'react';
import { Card, Button, DataTable, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';

export default function UIKitDemo() {
  const { toast } = useToast();
  const [modalOpen, setModalOpen] = useState(false);
  const [tableLoading, setTableLoading] = useState(false);

  const sampleData = [
    { kode_akun: '1-1000', nama_akun: 'Kas & Bank', tipe: 'Aktiva Lancar' },
    { kode_akun: '1-2000', nama_akun: 'Piutang Usaha', tipe: 'Aktiva Lancar' },
    { kode_akun: '2-1000', nama_akun: 'Hutang Dagang', tipe: 'Kewajiban' },
    { kode_akun: '3-1000', nama_akun: 'Modal Disetor', tipe: 'Ekuitas' },
    { kode_akun: '4-1000', nama_akun: 'Pendapatan Jasa', tipe: 'Pendapatan' },
  ];

  const columns = [
    { key: 'kode_akun', label: 'Kode Akun' },
    { key: 'nama_akun', label: 'Nama Akun' },
    { key: 'tipe', label: 'Tipe' },
  ];

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-12 pb-24">
      <div>
        <h1 className="text-3xl font-bold text-[var(--color-text)] mb-2">UI Kit Demo</h1>
        <p className="text-[var(--color-muted)]">Kumpulan komponen standar untuk frontend-v2.</p>
      </div>

      <section>
        <h2 className="text-xl font-semibold mb-4 border-b border-[var(--color-border)] pb-2">1. Card</h2>
        <div className="space-y-4">
          <Card padding="sm">Card dengan padding="sm" (12px)</Card>
          <Card padding="md">Card dengan padding="md" (20px) - Default</Card>
          <Card 
            padding="lg" 
            title="Header Card" 
            actions={<Button variant="ghost" size="sm">Action</Button>}
          >
            Card dengan padding="lg" (28px), Title, dan Actions
          </Card>
        </div>
      </section>

      <section>
        <h2 className="text-xl font-semibold mb-4 border-b border-[var(--color-border)] pb-2">2. Button</h2>
        <div className="grid grid-cols-4 gap-4 mb-4">
          <div className="space-y-2">
            <h3 className="text-sm font-medium text-[var(--color-muted)]">Primary</h3>
            <div className="flex flex-col gap-2 items-start">
              <Button variant="primary" size="lg">Large</Button>
              <Button variant="primary" size="md">Medium</Button>
              <Button variant="primary" size="sm">Small</Button>
            </div>
          </div>
          <div className="space-y-2">
            <h3 className="text-sm font-medium text-[var(--color-muted)]">Secondary</h3>
            <div className="flex flex-col gap-2 items-start">
              <Button variant="secondary" size="lg">Large</Button>
              <Button variant="secondary" size="md">Medium</Button>
              <Button variant="secondary" size="sm">Small</Button>
            </div>
          </div>
          <div className="space-y-2">
            <h3 className="text-sm font-medium text-[var(--color-muted)]">Danger</h3>
            <div className="flex flex-col gap-2 items-start">
              <Button variant="danger" size="lg">Large</Button>
              <Button variant="danger" size="md">Medium</Button>
              <Button variant="danger" size="sm">Small</Button>
            </div>
          </div>
          <div className="space-y-2">
            <h3 className="text-sm font-medium text-[var(--color-muted)]">Ghost</h3>
            <div className="flex flex-col gap-2 items-start">
              <Button variant="ghost" size="lg">Large</Button>
              <Button variant="ghost" size="md">Medium</Button>
              <Button variant="ghost" size="sm">Small</Button>
            </div>
          </div>
        </div>
        <div className="mt-6 p-4 border border-dashed border-[var(--color-border)] rounded-lg">
          <h3 className="text-sm font-medium text-[var(--color-muted)] mb-2">State: Loading & Disabled</h3>
          <div className="flex gap-4 items-center">
            <Button variant="primary" loading={true}>Loading State</Button>
            <Button variant="secondary" disabled={true}>Disabled State</Button>
          </div>
        </div>
      </section>

      <section>
        <div className="flex items-center justify-between mb-4 border-b border-[var(--color-border)] pb-2">
          <h2 className="text-xl font-semibold">3. DataTable</h2>
          <Button size="sm" onClick={() => setTableLoading(!tableLoading)}>Toggle Loading</Button>
        </div>
        <Card padding="sm">
          <DataTable columns={columns} data={sampleData} loading={tableLoading} />
        </Card>
      </section>

      <section>
        <h2 className="text-xl font-semibold mb-4 border-b border-[var(--color-border)] pb-2">4. Modal</h2>
        <Button onClick={() => setModalOpen(true)}>Buka Modal</Button>
        <Modal 
          isOpen={modalOpen} 
          onClose={() => setModalOpen(false)} 
          title="Konfirmasi Tindakan"
          footer={
            <>
              <Button variant="ghost" onClick={() => setModalOpen(false)}>Batal</Button>
              <Button variant="primary" onClick={() => {
                setModalOpen(false);
                toast('Tindakan berhasil dikonfirmasi!', 'success');
              }}>Lanjutkan</Button>
            </>
          }
        >
          <p className="text-[var(--color-text)]">
            Ini adalah contoh modal standar dengan konten di dalamnya. Anda dapat menambahkan komponen form atau teks panjang di sini.
          </p>
        </Modal>
      </section>

      <section>
        <h2 className="text-xl font-semibold mb-4 border-b border-[var(--color-border)] pb-2">5. Toast</h2>
        <div className="flex gap-2">
          <Button variant="primary" onClick={() => toast('Data berhasil disimpan!', 'success')}>Success</Button>
          <Button variant="danger" onClick={() => toast('Gagal memuat data dari server.', 'error')}>Error</Button>
          <Button variant="secondary" onClick={() => toast('Koneksi internet tidak stabil.', 'warning')}>Warning</Button>
          <Button variant="ghost" className="border border-[var(--color-border)]" onClick={() => toast('Sesi Anda akan segera berakhir.', 'info')}>Info</Button>
        </div>
      </section>
    </div>
  );
}
