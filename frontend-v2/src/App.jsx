import { Routes, Route, Navigate, useLocation, Link } from 'react-router-dom';
import { hasModuleView } from './data/menuModules';
import MainLayout from './layouts/MainLayout';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './context/ToastContext';
import { Toast } from './components/ui';
import UIKitDemo from './pages/UIKitDemo';
import COAPage from './pages/COAPage';
import DashboardPage from './pages/DashboardPage';
import BankAccountsPage from './pages/BankAccountsPage';
import BankImportPage from './pages/BankImportPage';
import BankStatementsPage from './pages/BankStatementsPage';
import JournalPage from './pages/JournalPage';
import KasMasukPage from './pages/KasMasukPage';
import KasKeluarPage from './pages/KasKeluarPage';
import KasKecilPage from './pages/KasKecilPage';
import BankReconciliationPage from './pages/BankReconciliationPage';
import RiwayatPage from './pages/RiwayatPage';
import SaldoAwalPage from './pages/SaldoAwalPage';
import ClientsProjectsPage from './pages/ClientsProjectsPage';
import VendorsPage from './pages/VendorsPage';
import AsetDaftarPage from './pages/AsetDaftarPage';
import AsetKategoriPage from './pages/AsetKategoriPage';
import CoaSetupPage from './pages/CoaSetupPage';
import InventoryItemsPage from './pages/InventoryItemsPage';
import InventoryCategoriesPage from './pages/InventoryCategoriesPage';
import InventoryLocationsPage from './pages/InventoryLocationsPage';
import InventoryMovementsPage from './pages/InventoryMovementsPage';
import InventoryProjectReturnsPage from './pages/InventoryProjectReturnsPage';
import InventoryStocktakePage from './pages/InventoryStocktakePage';
import RabPage from './pages/RabPage';
import PurchaseOrdersPage from './pages/PurchaseOrdersPage';
import PurchaseInvoicesPage from './pages/PurchaseInvoicesPage';
import PurchasePaymentsPage from './pages/PurchasePaymentsPage';
import SalesInvoicesPage from './pages/SalesInvoicesPage';
import SalesPaymentsPage from './pages/SalesPaymentsPage';
import CustomerDownPaymentsPage from './pages/CustomerDownPaymentsPage'; // WS-4 UI: uang muka pelanggan
import ContractorBillingPage from './pages/ContractorBillingPage'; // Kwitansi & Termin Kontraktor Proyek
import DirectSalesPage from './pages/DirectSalesPage'; // Penjualan Kas Langsung / Retail POS
import EmployeesPage from './pages/EmployeesPage';
import WorkersPage from './pages/WorkersPage';
import LaborGroupsPage from './pages/LaborGroupsPage';
import UpahLapanganPage from './pages/UpahLapanganPage';
import GajiKantorPage from './pages/GajiKantorPage';
import GajiMingguanPage from './pages/GajiMingguanPage';
import PayrollPaymentsPage from './pages/PayrollPaymentsPage';
import KasbonPage from './pages/KasbonPage';
import LabaRugiPage from './pages/LabaRugiPage';
import NeracaPage from './pages/NeracaPage';
import ArusKasPage from './pages/ArusKasPage';
import BukuBesarPage from './pages/BukuBesarPage';
import KartuPiutangPage from './pages/KartuPiutangPage';
import KartuHutangPage from './pages/KartuHutangPage';
import KasKecilLaporanPage from './pages/KasKecilLaporanPage';
import RekapPajakPage from './pages/RekapPajakPage';
import DpPositionReportPage from './pages/DpPositionReportPage';
import LapRepGrupPage from './pages/LapRepGrupPage';
import LapRepProyekPage from './pages/LapRepProyekPage';
import LapRepIndividuPage from './pages/LapRepIndividuPage';
import LapRepKasbonPage from './pages/LapRepKasbonPage';
import LapRepBiayaPage from './pages/LapRepBiayaPage';
import LaporanPajakGajiPage from './pages/LaporanPajakGajiPage';
import TrialBalancePage from './pages/TrialBalancePage';
import ProjectCashAbsorptionPage from './pages/ProjectCashAbsorptionPage';
import ExecutiveProjectCashPage from './pages/ExecutiveProjectCashPage';
import MaterialProcurementReportPage from './pages/MaterialProcurementReportPage';
import RabRealizationReportPage from './pages/RabRealizationReportPage';
import OwnerPayrollReportPage from './pages/OwnerPayrollReportPage';
import ProjectLaborReportPage from './pages/ProjectLaborReportPage';
import ProjectLaborMatrixPage from './pages/ProjectLaborMatrixPage';
import FieldUpahPage from './pages/FieldUpahPage';
import ImportExportPage from './pages/ImportExportPage';
import TutupBukuPage from './pages/TutupBukuPage';
import DasarPajakPage from './pages/DasarPajakPage';
import DbStructPage from './pages/DbStructPage';
import SettingsPage from './pages/SettingsPage';
import ThemeSettingsPage from './pages/ThemeSettingsPage';
import BranchesPage from './pages/BranchesPage';
import FirstRunWizardPage from './pages/FirstRunWizardPage';
import UserGuidePage from './pages/UserGuidePage';
import { AppProvider, useAppContext } from './context/AppContext';
import { UnsavedProvider } from './context/UnsavedContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import LoginPage from './pages/LoginPage';

function RequireAuth({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();
  if (loading) return null;
  if (!isAuthenticated) {
    return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace />;
  }
  return children;
}

function RequireModuleRoute({ moduleKey, children }) {
  const { user } = useAuth();
  const isReserved = user?.role === 'owner' || user?.role === 'admin';
  if (hasModuleView(moduleKey, user?.effective_permissions, isReserved)) {
    return children;
  }
  return (
    <div className="max-w-lg mx-auto mt-16 p-6 bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl text-center space-y-3 shadow-sm">
      <div className="text-3xl">🔒</div>
      <h2 className="text-lg font-bold text-[var(--color-text)]">Akses Modul Tidak Tersedia</h2>
      <p className="text-sm text-[var(--color-muted)]">
        Anda tidak memiliki izin lihat untuk modul ini. Hubungi Administrator apabila Anda memerlukan akses.
      </p>
      <div className="pt-2">
        <Link
          to="/dashboard"
          className="inline-flex items-center px-4 py-2 rounded-lg bg-[var(--color-primary)] text-white text-sm font-medium hover:opacity-90 transition"
        >
          Kembali ke Beranda
        </Link>
      </div>
    </div>
  );
}

function InventoryReadOnlyWrapper({ children }) {
  const { settings } = useAppContext();
  const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
  return (
    <>
      {!invEnabled && (
        <div className="mx-4 mt-3 mb-1 px-4 py-2.5 rounded-lg border border-amber-300 dark:border-amber-700/70 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 text-xs flex items-center gap-2 shadow-xs">
          <span className="text-base shrink-0">🔒</span>
          <span>
            <strong>Mode Inventori Nonaktif (inv_enabled = 0)</strong> — Akses Baca Historis Saja. Penambahan, perubahan, mutasi, dan opname stok dikunci oleh sistem.
          </span>
        </div>
      )}
      {children}
    </>
  );
}

function AppContent() {
  const { isLoading, isSetupComplete, error } = useAppContext();
  const { isAuthenticated, user } = useAuth();

  if (isLoading) {
    return (
      <div style={{ height: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: '16px' }}>
        <div style={{ width: '40px', height: '40px', border: '4px solid var(--border-color)', borderTopColor: 'var(--primary)', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></div>
        <div style={{ color: 'var(--text-muted)' }}>Membaca Konfigurasi Node...</div>
        <style>{`@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }`}</style>
      </div>
    );
  }

  if (error && !isSetupComplete) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--red)' }}>
        <h2>Gagal Terhubung ke Backend</h2>
        <p>{error}</p>
      </div>
    );
  }

  // 1. Belum login: tampilkan halaman login (dengan panduan inisial bila
  //    database masih kosong / belum di-setup).
  if (!isAuthenticated) {
    return <LoginPage isInitialSetup={!isSetupComplete} />;
  }

  // 2. Sudah login tetapi sistem masih MASA KARANTINA (setup node belum tuntas
  //    atau sesi masih membawa scope SETUP_QUARANTINE): kunci layar ke
  //    First-Run Wizard — seluruh rute operasional tidak tersentuh.
  if (!isSetupComplete || user?.is_quarantined) {
    return <FirstRunWizardPage />;
  }

  // 3. User lapangan (Mandor Lapangan): Terkunci secara mutlak ke Mode Lapangan
  //    Tidak ada desktop sidebar, tidak ada akses ke modul kantor/akuntansi.
  //    Semua rute diarahkan ke /field/upah.
  if (user?.role === 'Mandor Lapangan') {
    return (
      <Routes>
        <Route path="/field/upah" element={<RequireAuth><FieldUpahPage /></RequireAuth>} />
        <Route path="*" element={<Navigate to="/field/upah" replace />} />
      </Routes>
    );
  }

  // 4. Setup tuntas + terautentikasi: dashboard ERP lengkap.
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<RequireAuth><MainLayout /></RequireAuth>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="field/upah" element={<RequireModuleRoute moduleKey="payroll"><FieldUpahPage /></RequireModuleRoute>} />
          <Route path="coa" element={<RequireModuleRoute moduleKey="coa"><COAPage /></RequireModuleRoute>} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="bank/accounts" element={<RequireModuleRoute moduleKey="bank"><BankAccountsPage /></RequireModuleRoute>} />
          <Route path="bank/import" element={<RequireModuleRoute moduleKey="bank"><BankImportPage /></RequireModuleRoute>} />
          <Route path="bank/statements" element={<RequireModuleRoute moduleKey="bank"><BankStatementsPage /></RequireModuleRoute>} />
          <Route path="trx/JU" element={<RequireModuleRoute moduleKey="journal"><JournalPage /></RequireModuleRoute>} />
          <Route path="trx/KM" element={<RequireModuleRoute moduleKey="journal_entry"><KasMasukPage /></RequireModuleRoute>} />
          <Route path="trx/KK" element={<RequireModuleRoute moduleKey="journal_entry"><KasKeluarPage /></RequireModuleRoute>} />
          <Route path="kaskecil/transaksi" element={<RequireModuleRoute moduleKey="kasbon"><KasKecilPage /></RequireModuleRoute>} />
          <Route path="bank_reconciliation" element={<RequireModuleRoute moduleKey="bank"><BankReconciliationPage /></RequireModuleRoute>} />
          <Route path="riwayat" element={<RequireModuleRoute moduleKey={['journal_entry', 'reports']}><RiwayatPage /></RequireModuleRoute>} />
          <Route path="saldo-awal" element={<RequireModuleRoute moduleKey="coa_saldo_awal"><SaldoAwalPage /></RequireModuleRoute>} />
          <Route path="master/clients-projects" element={<RequireModuleRoute moduleKey="admin"><ClientsProjectsPage /></RequireModuleRoute>} />
          <Route path="master/vendors" element={<RequireModuleRoute moduleKey="admin"><VendorsPage /></RequireModuleRoute>} />
          <Route path="aset/daftar" element={<RequireModuleRoute moduleKey="fixed_asset"><AsetDaftarPage /></RequireModuleRoute>} />
          <Route path="aset/kategori" element={<RequireModuleRoute moduleKey="fixed_asset"><AsetKategoriPage /></RequireModuleRoute>} />
          <Route path="coa-setup" element={<RequireModuleRoute moduleKey={['admin', 'coa']}><CoaSetupPage /></RequireModuleRoute>} />
          <Route path="inventory/items" element={<RequireModuleRoute moduleKey="M-146"><InventoryItemsPage /></RequireModuleRoute>} />
          <Route path="inventory/categories" element={<RequireModuleRoute moduleKey="M-146"><InventoryCategoriesPage /></RequireModuleRoute>} />
          <Route path="inventory/locations" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryLocationsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
          <Route path="inventory/movements" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryMovementsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
          <Route path="inventory/project-returns" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryProjectReturnsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
          <Route path="inventory/stocktake" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryStocktakePage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
          <Route path="rab" element={<RequireModuleRoute moduleKey="rab"><RabPage /></RequireModuleRoute>} />
          <Route path="purchase/orders" element={<RequireModuleRoute moduleKey="purchase"><PurchaseOrdersPage /></RequireModuleRoute>} />
          <Route path="purchase/invoices" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
          <Route path="purchase/payments" element={<RequireModuleRoute moduleKey="purchase"><PurchasePaymentsPage /></RequireModuleRoute>} />
          <Route path="sales/invoices" element={<RequireModuleRoute moduleKey="sales"><SalesInvoicesPage /></RequireModuleRoute>} />
          <Route path="sales/payments" element={<RequireModuleRoute moduleKey="sales"><SalesPaymentsPage /></RequireModuleRoute>} />
          <Route path="sales/down-payments" element={<RequireModuleRoute moduleKey="sales"><CustomerDownPaymentsPage /></RequireModuleRoute>} />
          <Route path="sales/contractor-billings" element={<RequireModuleRoute moduleKey="sales"><ContractorBillingPage /></RequireModuleRoute>} />
          <Route path="sales/direct-cash" element={<RequireModuleRoute moduleKey="sales"><DirectSalesPage /></RequireModuleRoute>} />
          <Route path="payroll/employees" element={<RequireModuleRoute moduleKey="payroll"><EmployeesPage /></RequireModuleRoute>} />
          <Route path="payroll/workers" element={<RequireModuleRoute moduleKey="payroll"><WorkersPage /></RequireModuleRoute>} />
          <Route path="payroll/groups" element={<RequireModuleRoute moduleKey="payroll"><LaborGroupsPage /></RequireModuleRoute>} />
          <Route path="payroll/upah" element={<RequireModuleRoute moduleKey="payroll"><UpahLapanganPage /></RequireModuleRoute>} />
          <Route path="payroll/gaji" element={<RequireModuleRoute moduleKey="payroll"><GajiKantorPage /></RequireModuleRoute>} />
          <Route path="payroll/gaji-mingguan" element={<RequireModuleRoute moduleKey="payroll"><GajiMingguanPage /></RequireModuleRoute>} />
          <Route path="payroll/payments" element={<RequireModuleRoute moduleKey="payroll"><PayrollPaymentsPage /></RequireModuleRoute>} />
          <Route path="payroll/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><KasbonPage /></RequireModuleRoute>} />
          <Route path="labor/employees" element={<RequireModuleRoute moduleKey="payroll"><EmployeesPage /></RequireModuleRoute>} />
          <Route path="labor/workers" element={<RequireModuleRoute moduleKey="payroll"><WorkersPage /></RequireModuleRoute>} />
          <Route path="labor/groups" element={<RequireModuleRoute moduleKey="payroll"><LaborGroupsPage /></RequireModuleRoute>} />
          <Route path="labor/upah" element={<RequireModuleRoute moduleKey="payroll"><UpahLapanganPage /></RequireModuleRoute>} />
          <Route path="labor/upah-draft" element={<RequireModuleRoute moduleKey="payroll"><FieldUpahPage /></RequireModuleRoute>} />
          <Route path="labor/gaji" element={<RequireModuleRoute moduleKey="payroll"><GajiKantorPage /></RequireModuleRoute>} />
          <Route path="labor/gaji-mingguan" element={<RequireModuleRoute moduleKey="payroll"><GajiMingguanPage /></RequireModuleRoute>} />
          <Route path="labor/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><KasbonPage /></RequireModuleRoute>} />
          <Route path="trx/PB" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
          <Route path="trx/PJ" element={<RequireModuleRoute moduleKey="sales"><SalesInvoicesPage /></RequireModuleRoute>} />
          <Route path="rep/pl" element={<RequireModuleRoute moduleKey="reports"><LabaRugiPage /></RequireModuleRoute>} />
          <Route path="rep/bs" element={<RequireModuleRoute moduleKey="reports"><NeracaPage /></RequireModuleRoute>} />
          <Route path="rep/cf" element={<RequireModuleRoute moduleKey="reports"><ArusKasPage /></RequireModuleRoute>} />
          <Route path="rep/bb" element={<RequireModuleRoute moduleKey="reports"><BukuBesarPage /></RequireModuleRoute>} />
          <Route path="rep/ar" element={<RequireModuleRoute moduleKey="reports"><KartuPiutangPage /></RequireModuleRoute>} />
          <Route path="rep/ap" element={<RequireModuleRoute moduleKey="reports"><KartuHutangPage /></RequireModuleRoute>} />
          <Route path="rep/tb" element={<RequireModuleRoute moduleKey="reports"><TrialBalancePage /></RequireModuleRoute>} />
          <Route path="rep/tax" element={<RequireModuleRoute moduleKey={['reports', 'admin', 'payroll']}><RekapPajakPage /></RequireModuleRoute>} />
          <Route path="rep/dp-position" element={<RequireModuleRoute moduleKey="reports"><DpPositionReportPage /></RequireModuleRoute>} />
          <Route path="impex" element={<RequireModuleRoute moduleKey="admin"><ImportExportPage /></RequireModuleRoute>} />
          <Route path="dbstruct" element={<RequireModuleRoute moduleKey="admin"><DbStructPage /></RequireModuleRoute>} />
          <Route path="kaskecil/laporan" element={<RequireModuleRoute moduleKey="reports"><KasKecilLaporanPage /></RequireModuleRoute>} />
          <Route path="laprep/grup" element={<RequireModuleRoute moduleKey="payroll"><LapRepGrupPage /></RequireModuleRoute>} />
          <Route path="laprep/proyek" element={<RequireModuleRoute moduleKey="payroll"><LapRepProyekPage /></RequireModuleRoute>} />
          <Route path="laprep/individu" element={<RequireModuleRoute moduleKey="payroll"><LapRepIndividuPage /></RequireModuleRoute>} />
          <Route path="laprep/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><LapRepKasbonPage /></RequireModuleRoute>} />
          <Route path="laprep/biaya" element={<RequireModuleRoute moduleKey="payroll"><LapRepBiayaPage /></RequireModuleRoute>} />
          <Route path="laprep/pajak" element={<RequireModuleRoute moduleKey="payroll"><LaporanPajakGajiPage /></RequireModuleRoute>} />
          <Route path="rep/project-cash-absorption" element={<RequireModuleRoute moduleKey="reports"><ProjectCashAbsorptionPage /></RequireModuleRoute>} />
          <Route path="rep/executive-cash-cockpit" element={<RequireModuleRoute moduleKey="reports"><ExecutiveProjectCashPage /></RequireModuleRoute>} />
          <Route path="rep/material-procurement" element={<RequireModuleRoute moduleKey="reports"><MaterialProcurementReportPage /></RequireModuleRoute>} />
          <Route path="rep/rab-realization" element={<RequireModuleRoute moduleKey={['reports', 'purchase', 'rab']}><RabRealizationReportPage /></RequireModuleRoute>} />
          <Route path="rep/owner-payroll" element={<RequireModuleRoute moduleKey="payroll"><OwnerPayrollReportPage /></RequireModuleRoute>} />
          <Route path="rep/project-labor" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborReportPage /></RequireModuleRoute>} />
          <Route path="rep/project-labor-matrix" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborMatrixPage /></RequireModuleRoute>} />
          <Route path="settings" element={<RequireModuleRoute moduleKey="settings"><SettingsPage /></RequireModuleRoute>} />
          <Route path="settings/theme" element={<RequireModuleRoute moduleKey="settings"><ThemeSettingsPage /></RequireModuleRoute>} />
          <Route path="settings/branches" element={<RequireModuleRoute moduleKey="admin"><BranchesPage /></RequireModuleRoute>} />
          <Route path="settings/tax-base" element={<RequireModuleRoute moduleKey="admin"><DasarPajakPage /></RequireModuleRoute>} />
          <Route path="settings/periods" element={<RequireModuleRoute moduleKey="settings"><TutupBukuPage /></RequireModuleRoute>} />
          <Route path="admin-tools" element={<RequireModuleRoute moduleKey="admin"><DbStructPage /></RequireModuleRoute>} />
          <Route path="panduan" element={<UserGuidePage />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Route>
        <Route path="/uikit-demo" element={<RequireAuth><UIKitDemo /></RequireAuth>} />
      </Routes>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <UnsavedProvider>
          <AppProvider>
            <AuthProvider>
              <AppContent />
            </AuthProvider>
          </AppProvider>
        </UnsavedProvider>
        <Toast />
      </ToastProvider>
    </ThemeProvider>
  );
}
