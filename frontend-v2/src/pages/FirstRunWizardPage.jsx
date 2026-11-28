import { useState } from 'react';
import { setupNode } from '../api/settings';
import { Card, Button } from '../components/ui';
import { useAppContext } from '../context/AppContext';
import { useAuth } from '../context/AuthContext';

const _inputStyle = { width: '100%', padding: '10px 16px', background: 'var(--bg-color)', border: '1px solid var(--border-color)', borderRadius: '8px', color: 'var(--text-color)', outline: 'none' };
const _labelStyle = { display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '4px' };

const _errorBoxStyle = {
  background: 'var(--red-light, rgba(239, 68, 68, 0.1))',
  color: 'var(--red)',
  padding: '12px 16px',
  borderRadius: '8px',
  marginBottom: '24px',
  fontSize: '14px',
};

/**
 * FirstRunWizardPage — Wizard onboarding instalasi baru (2026-09-04).
 *
 * Menggantikan NodeSetupPage tunggal dengan alur wajib 2 langkah:
 *   Langkah 1: Serah terima kredensial (Superadmin Handover) — POST /api/auth/override-admin
 *   Langkah 2: Deklarasi Identitas Node — POST /api/setup-node
 *
 * Selama wizard aktif, sistem berada dalam MASA KARANTINA: seluruh endpoint
 * operasional diblokir HTTP 403 oleh core/auth.py (QUARANTINE_WHITELIST).
 */
export default function FirstRunWizardPage() {
  const { user, overrideAdmin, refreshSession } = useAuth();
  const { reloadAppStatus } = useAppContext();
  // Langkah 1 hanya wajib selama kredensial bawaan pabrik belum diserah-
  // terimakan (must_handover === false berarti handover sudah selesai).
  const [step, setStep] = useState(user?.must_handover === false ? 2 : 1);
  const [fatalError, setFatalError] = useState(null);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-[var(--bg-color)] to-[var(--bg-hover)] p-5">
      <Card className="max-w-[600px] w-full p-10 bg-[var(--surface)] backdrop-blur-md border border-[var(--border-color)] shadow-2xl">
        <div style={{ textAlign: 'center', marginBottom: '20px' }}>
          <h1 style={{ fontSize: '26px', fontWeight: 'bold', marginBottom: '6px' }}>Aktivasi Sistem Baru</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>
            Sistem berjalan dalam <strong>Masa Karantina</strong>. Seluruh fitur operasional
            terkunci hingga kedua langkah wizard ini selesai.
          </p>
        </div>

        {/* Step indicator */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '24px' }}>
          {[1, 2].map((n) => (
            <div
              key={n}
              style={{
                flex: 1, textAlign: 'center', padding: '8px', borderRadius: '8px',
                fontSize: '13px', fontWeight: 600,
                background: step === n ? 'var(--primary)' : 'var(--bg-hover)',
                color: step === n ? '#fff' : 'var(--text-muted)',
              }}
            >
              {n === 1 ? '1. Pemegang Kunci' : '2. Identitas Node'}
            </div>
          ))}
        </div>

        {fatalError && (
          <div style={_errorBoxStyle}>
            <strong>Error:</strong> {fatalError}
          </div>
        )}

        {step === 1 ? (
          <StepHandover
            overrideAdmin={overrideAdmin}
            onDone={() => setStep(2)}
            setFatalError={setFatalError}
          />
        ) : (
          <StepNodeSetup
            refreshSession={refreshSession}
            reloadAppStatus={reloadAppStatus}
            setFatalError={setFatalError}
          />
        )}
      </Card>
    </div>
  );
}

/* ── LANGKAH 1: Serah Terima Kredensial (Superadmin Handover) ─────────────── */

function StepHandover({ overrideAdmin, onDone /* , setFatalError (unused) */ }) {
  const [username, setUsername] = useState('');
  const [nama, setNama] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    if (username.trim().length < 3) return setError('Username minimal 3 karakter.');
    if (nama.trim().length < 3) return setError('Nama lengkap minimal 3 karakter.');
    if (password.length < 8) return setError('Kata sandi minimal 8 karakter.');
    // Spasi tak sengaja (copy-paste/autofill/IME) akan ikut ter-hash permanen
    // dan membuat login selalu gagal meski "tampak sama". Ditolak eksplisit,
    // TANPA trim diam-diam, agar apa yang diketik = apa yang ter-hash.
    if (password !== password.trim()) {
      return setError('Kata sandi tidak boleh diawali atau diakhiri spasi.');
    }
    if (password !== confirm) return setError('Konfirmasi kata sandi tidak cocok.');
    setIsLoading(true);
    try {
      await overrideAdmin(username.trim(), nama.trim(), password);
      onDone();
    } catch (err) {
      setError(err.message || 'Gagal menetapkan Superadmin.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div style={{ textAlign: 'center', marginBottom: '24px' }}>
        <h2 style={{ fontSize: '17px', fontWeight: '600' }}>Langkah 1 dari 2: Penetapan Pemegang Kunci (Superadmin)</h2>
        <p style={{ fontSize: '13px', color: 'var(--text-muted)', marginTop: '6px' }}>
          Sistem mendeteksi kredensial bawaan pabrik. Anda wajib mendaftarkan identitas
          Superadmin sebagai otoritas tertinggi. Akun <code>admin</code> bawaan pabrik
          akan hangus permanen setelah langkah ini.
        </p>
      </div>

      {error && (
        <div style={{ ..._errorBoxStyle, marginBottom: '16px' }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <fieldset disabled={isLoading} className="flex flex-col gap-4 border-none p-0 m-0 w-full">
          <div>
            <label style={_labelStyle}>Username Baru</label>
            <input value={username} onChange={(e) => setUsername(e.target.value)} required minLength={3} maxLength={50} placeholder="Misal: owner / direktur / admin" style={_inputStyle} />
          </div>
          <div>
            <label style={_labelStyle}>Nama Lengkap Penanggung Jawab</label>
            <input value={nama} onChange={(e) => setNama(e.target.value)} required minLength={3} maxLength={100} style={_inputStyle} />
          </div>
          <div>
            <label style={_labelStyle}>Kata Sandi Baru (minimal 8 karakter)</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} style={_inputStyle} />
          </div>
          <div>
            <label style={_labelStyle}>Konfirmasi Kata Sandi</label>
            <input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required minLength={8} style={_inputStyle} />
          </div>
          <Button type="submit" variant="primary" loading={isLoading} className="w-full p-4 text-base font-bold">
            {isLoading ? 'Menetapkan...' : 'Simpan & Lanjutkan ke Identitas Node'}
          </Button>
        </fieldset>
      </form>
    </>
  );
}

/* ── LANGKAH 2: Deklarasi Identitas Node ──────────────────────────────────── */

function StepNodeSetup({ refreshSession, reloadAppStatus /* , setFatalError (unused) */ }) {
  const [mode, setMode] = useState('GLOBAL');
  const [hqId, setHqId] = useState('10000');
  const [hqNama, setHqNama] = useState('Kantor Pusat');
  const [localId, setLocalId] = useState('10001');
  const [localNama, setLocalNama] = useState('Kantor Cabang');
  const [branchCode, setBranchCode] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);

    if (branchCode.length !== 3 || !/^[A-Z0-9]+$/.test(branchCode)) {
      setError('Kode cabang harus tepat 3 huruf/angka kapital.');
      setIsLoading(false);
      return;
    }

    try {
      await setupNode({
        mode,
        hq_id: parseInt(hqId, 10),
        hq_nama: hqNama,
        local_id: mode === 'LOCAL' ? parseInt(localId, 10) : null,
        local_nama: mode === 'LOCAL' ? localNama : '',
        branch_code: branchCode
      });
      // Fase 4 (Go-Live): upgrade token karantina -> FULL_OPERATIONAL,
      // lalu muat ulang status aplikasi agar App.jsx membuka dashboard.
      await refreshSession();
      await reloadAppStatus();
    } catch (err) {
      setError(err.message || 'Gagal menyimpan konfigurasi Node.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div style={{ textAlign: 'center', marginBottom: '24px' }}>
        <h2 style={{ fontSize: '17px', fontWeight: '600' }}>Langkah 2 dari 2: Identitas Node &amp; Format Penomoran</h2>
        <p style={{ fontSize: '13px', color: 'var(--text-muted)', marginTop: '6px' }}>
          Tentukan peran operasional instalasi ini (Kantor Pusat atau Kantor Cabang)
          serta kode alfanumerik cabang.
        </p>
      </div>

      {error && (
        <div style={{ ..._errorBoxStyle, marginBottom: '16px' }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex flex-col gap-6">
        <fieldset disabled={isLoading} className="flex flex-col gap-6 border-none p-0 m-0 w-full">
          {/* Mode Selection */}
          <div>
            <label style={{ display: 'block', marginBottom: '12px', fontWeight: '600' }}>Mode Operasional Aplikasi</label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <div
                onClick={() => !isLoading && setMode('GLOBAL')}
                style={{
                  border: `2px solid ${mode === 'GLOBAL' ? 'var(--primary)' : 'var(--border-color)'}`,
                  borderRadius: '12px',
                  padding: '16px',
                  cursor: 'pointer',
                  background: mode === 'GLOBAL' ? 'var(--primary-light, rgba(59,130,246,0.05))' : 'transparent',
                  transition: 'all 0.2s'
                }}>
                <div style={{ fontWeight: '600', marginBottom: '4px' }}>Kantor Pusat</div>
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Aplikasi ini mengumpulkan semua data (Global Node).</div>
              </div>
              <div
                onClick={() => !isLoading && setMode('LOCAL')}
                style={{
                  border: `2px solid ${mode === 'LOCAL' ? 'var(--primary)' : 'var(--border-color)'}`,
                  borderRadius: '12px',
                  padding: '16px',
                  cursor: 'pointer',
                  background: mode === 'LOCAL' ? 'var(--primary-light, rgba(59,130,246,0.05))' : 'transparent',
                  transition: 'all 0.2s'
                }}>
                <div style={{ fontWeight: '600', marginBottom: '4px' }}>Kantor Cabang</div>
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Aplikasi ini hanya melayani satu cabang (Local Node).</div>
              </div>
            </div>
          </div>

          <hr style={{ border: 'none', borderTop: '1px solid var(--border-color)' }} />

          {/* HQ Info */}
          <div>
            <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px' }}>Informasi Kantor Pusat</h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '16px' }}>
              <div>
                <label style={_labelStyle}>ID Pusat (5 digit)</label>
                <input value={hqId} onChange={e => setHqId(e.target.value)} required pattern="\d{5}" title="Harus 5 angka" style={_inputStyle} />
              </div>
              <div>
                <label style={_labelStyle}>Nama Pusat</label>
                <input value={hqNama} onChange={e => setHqNama(e.target.value)} required style={_inputStyle} />
              </div>
            </div>
          </div>

          {/* Local Info (If Branch) */}
          {mode === 'LOCAL' && (
            <div style={{ background: 'var(--bg-hover)', padding: '20px', borderRadius: '12px', marginTop: '8px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px' }}>Identitas Cabang Ini</h3>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '16px' }}>
                <div>
                  <label style={_labelStyle}>ID Cabang (5 digit)</label>
                  <input value={localId} onChange={e => setLocalId(e.target.value)} required pattern="\d{5}" title="Harus 5 angka" style={_inputStyle} />
                </div>
                <div>
                  <label style={_labelStyle}>Nama Cabang</label>
                  <input value={localNama} onChange={e => setLocalNama(e.target.value)} required style={_inputStyle} />
                </div>
              </div>
            </div>
          )}

          <hr style={{ border: 'none', borderTop: '1px solid var(--border-color)' }} />

          {/* Branch Code (Prefix Modifier) */}
          <div style={{ background: 'var(--primary-light, rgba(59,130,246,0.05))', padding: '20px', borderRadius: '12px', border: '1px solid var(--primary)' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '8px', color: 'var(--primary)' }}>Kode Alfanumerik Prefix (Wajib)</h3>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '16px' }}>
              Kode unik yang merepresentasikan Node ini (misal: SBY, JKT, HQ). Kode ini akan
              dilekatkan ke seluruh penomoran otomatis sistem (contoh: BS ➜ BSSBY) untuk
              mencegah tabrakan data saat sinkronisasi Pusat-Cabang.
            </p>
            <div>
              <label style={_labelStyle}>Kode Singkatan (Tepat 3 karakter)</label>
              <input value={branchCode} onChange={e => setBranchCode(e.target.value.toUpperCase())} required minLength="3" maxLength="3" pattern="[A-Z0-9]{3}" title="Tepat 3 huruf KAPITAL atau angka" placeholder="Misal: SBY" style={{ ..._inputStyle, textTransform: 'uppercase', fontWeight: 'bold', letterSpacing: '2px' }} />
            </div>
          </div>

          <div className="mt-4">
            <Button type="submit" variant="primary" loading={isLoading} className="w-full p-4 text-base font-bold">
              {isLoading ? 'Menyimpan...' : 'Kunci Identitas & Mulai Gunakan Aplikasi'}
            </Button>
            <p style={{ textAlign: 'center', fontSize: '12px', color: 'var(--text-muted)', marginTop: '12px' }}>
              Identitas ini hanya bisa diatur satu kali dan tidak dapat diubah tanpa reset database.
            </p>
          </div>

        </fieldset>
      </form>
    </>
  );
}
