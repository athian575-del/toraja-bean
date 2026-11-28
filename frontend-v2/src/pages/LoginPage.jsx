import { useState, useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useAppContext } from '../context/AppContext';
import { bootstrapPassword } from '../api/auth';

// =============================================================================
// [LOGIKA LAMA - DAFTAR STATIS MANUAL] (DINONAKTIFKAN DALAM BENTUK KOMENTAR)
// =============================================================================
/*
const LOGIN_SCENES_LEGACY = [
  { src: '/assets/login-scene-1.jpg',  cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-2.jpg',  cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-3.jpg',  cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-4.jpg',  cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-5.jpg',  cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-6.jpg',  cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-7.jpg',  cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-8.jpg',  cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-9.jpg',  cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-10.jpg', cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-11.jpg', cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-12.jpg', cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-13.jpg', cardSide: 'right', focus: 'left center' },
  { src: '/assets/login-scene-14.jpg', cardSide: 'left',  focus: 'right center' },
  { src: '/assets/login-scene-15.jpg', cardSide: 'right', focus: 'left center' },
];
*/

// =============================================================================
// [LOGIKA BARU - DETEKSI GAMBAR OTOMATIS VIA VITE GLOB]
// Mendeteksi semua gambar di /public/assets/ tanpa perlu mendaftarkan nama/nomor urut manual
// =============================================================================
const autoAssetModules = import.meta.glob(
  [
    '/public/assets/*.{jpg,jpeg,png,webp,avif}',
    '../../public/assets/*.{jpg,jpeg,png,webp,avif}',
  ],
  { eager: true }
);

const detectedSceneFiles = Object.keys(autoAssetModules)
  .map((k) => k.split(/[\\/]/).pop())
  .filter((name) => name && !name.toLowerCase().includes('ceplok-hero') && !name.toLowerCase().endsWith('.svg'));

// Deduplikasi nama file unik
const uniqueSceneFiles = Array.from(new Set(detectedSceneFiles));

// Buat pool LOGIN_SCENES dinamis (fallback ke 15 nomor urut jika glob kosong)
const FALLBACK_SCENE_COUNT = 15;
const LOGIN_SCENES = uniqueSceneFiles.length > 0
  ? uniqueSceneFiles.map((name) => ({
      src: `/assets/${name}`,
      cardSide: 'left', // nilai awal sementara sebelum dihitung otomatis oleh Canvas
      focus: 'center',
    }))
  : Array.from({ length: FALLBACK_SCENE_COUNT }, (_, i) => ({
      src: `/assets/login-scene-${i + 1}.jpg`,
      cardSide: i % 2 === 0 ? 'left' : 'right',
      focus: 'center',
    }));

// =============================================================================
// [LOGIKA BARU - DETEKSI SISI CARDSIDE OTOMATIS VIA OFFSCREEN CANVAS]
// Menghitung kepadatan detail/teksur (edge contrast) separuh kiri vs kanan:
// - Sisi dengan detail tinggi = Area Subjek Utama Foto.
// - Sisi dengan detail rendah/tenang = Ruang Kosong (Negative Space) tempat kartu form diletakkan.
// =============================================================================
const sceneAnalysisCache = new Map();

function analyzeImageComposition(imageSrc) {
  if (sceneAnalysisCache.has(imageSrc)) {
    return Promise.resolve(sceneAnalysisCache.get(imageSrc));
  }

  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';

    img.onload = () => {
      try {
        const canvas = document.createElement('canvas');
        const w = 64;
        const h = 48;
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        if (!ctx) {
          const fallback = { cardSide: 'left', focus: 'right center' };
          sceneAnalysisCache.set(imageSrc, fallback);
          resolve(fallback);
          return;
        }

        ctx.drawImage(img, 0, 0, w, h);
        const data = ctx.getImageData(0, 0, w, h).data;
        const halfW = Math.floor(w / 2);

        let leftDetail = 0;
        let rightDetail = 0;

        // Hitung kontras/energi tepi horizontal sisi kiri vs kanan
        for (let y = 0; y < h; y++) {
          for (let x = 1; x < w; x++) {
            const idx = (y * w + x) * 4;
            const prevIdx = (y * w + (x - 1)) * 4;

            const luma = 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
            const prevLuma = 0.299 * data[prevIdx] + 0.587 * data[prevIdx + 1] + 0.114 * data[prevIdx + 2];
            const edge = Math.abs(luma - prevLuma);

            if (x < halfW) {
              leftDetail += edge;
            } else {
              rightDetail += edge;
            }
          }
        }

        // Subjek utama di KANAN (detail kanan > kiri) -> Kartu di KIRI, fokus visual di KANAN
        // Subjek utama di KIRI (detail kiri > kanan) -> Kartu di KANAN, fokus visual di KIRI
        const result = rightDetail >= leftDetail
          ? { cardSide: 'left', focus: 'right center' }
          : { cardSide: 'right', focus: 'left center' };

        sceneAnalysisCache.set(imageSrc, result);
        resolve(result);
      } catch {
        const fallback = { cardSide: 'left', focus: 'right center' };
        sceneAnalysisCache.set(imageSrc, fallback);
        resolve(fallback);
      }
    };

    img.onerror = () => {
      const fallback = { cardSide: 'left', focus: 'right center' };
      sceneAnalysisCache.set(imageSrc, fallback);
      resolve(fallback);
    };

    img.src = imageSrc;
  });
}

const IDLE_TIMEOUT_MS = 20000; // 20 detik tanpa aktivitas = Screensaver aktif

// Pool idiom & sapaan santai kontekstual (anti-monoton & sedikit ngledek)
const GREETING_POOLS = {
  late_night: [
    'Working Late, Huh?',
    'Go to Sleep!',
    'Midnight Fuel?',
    'Still Awake?',
    'Sleep is for the Weak?',
    'Who Broke the Build?',
  ],
  early_morning: [
    'Up Already?',
    'Early Bird Shift?',
    'Too Early for This...',
    'Who Woke You Up?',
    'Still Half Asleep?',
    'First One Here?',
  ],
  morning: [
    'Need Coffee First?',
    'Coffee Kicking In?',
    'Caffeine Loaded?',
    'Ready to Roll?',
    'First Cup Done?',
    'Back to the Grind!',
  ],
  afternoon: [
    'Afternoon Slump?',
    'Don’t Doze Off!',
    'Food Coma Mode?',
    'Fighting the Urge to Nap?',
    'Surviving So Far?',
    'Need Another Espresso?',
  ],
  late_afternoon: [
    'Almost Clock-Out?',
    'Counting the Minutes?',
    'One Foot Out the Door?',
    'Almost Free!',
    'Home Time Soon?',
    'Wrap It Up Clean!',
  ],
  evening: [
    'Still at the Desk?',
    'Night Shift Hero?',
    'Overtime Champion?',
    'They Paying You Extra?',
    'Don’t Forget to Go Home!',
    'Burning the Late Oil?',
  ],
  friday_evening: [
    'TGIF, Wrap It Up!',
    'Weekend Countdown!',
    'Run Before More Tasks Arrive!',
    'Friday Vibes Only!',
    'Weekend Loading...',
  ],
  saturday: [
    'Working on Saturday?',
    'Weekend? What Weekend?',
    'Saturday Hustle, Huh?',
    'Who Scheduled You Today?',
    'No Days Off?',
    'Dedication or Overtime?',
  ],
  sunday: [
    'Sunday Shift? Really?',
    'No Rest for the Wicked!',
    'Sunday Overtime, Wow.',
    'Who Hurt You, Workaholic?',
    'Sunday Hustle?',
  ],
  sunday_night: [
    'Sunday Night Blues?',
    'Monday Looming Ahead...',
    'Pre-Monday Panic?',
    'Bracing for Monday?',
  ],
};

function getGreetingSlot(date = new Date()) {
  const day = date.getDay(); // 0 = Minggu, 5 = Jumat, 6 = Sabtu
  const hour = date.getHours(); // 0 - 23

  if (hour >= 0 && hour < 5) return 'late_night';
  if (day === 0 && hour >= 19) return 'sunday_night';
  if (day === 0) return 'sunday';
  if (day === 6) return 'saturday';
  if (day === 5 && hour >= 15) return 'friday_evening';
  if (hour >= 5 && hour < 8) return 'early_morning';
  if (hour >= 8 && hour < 12) return 'morning';
  if (hour >= 12 && hour < 15) return 'afternoon';
  if (hour >= 15 && hour < 18) return 'late_afternoon';
  return 'evening';
}

export default function LoginPage({ isInitialSetup = false }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [loading, setLoading] = useState(false);
  const [isReleased, setIsReleased] = useState(false);

  // Status Screensaver (Ambient Mode saat user bengong)
  const [isScreensaver, setIsScreensaver] = useState(false);
  const [hasEnteredScreensaver, setHasEnteredScreensaver] = useState(false);
  const [currentTime, setCurrentTime] = useState(() => new Date());

  // Inisialisasi awal sinkron (1x deterministik saat mount)
  const [initSetup] = useState(() => {
    const isQuad = Math.random() < 0.3; // ~30% probabilitas Quad Grid 2x2
    const initIdx = Math.floor(Math.random() * LOGIN_SCENES.length);
    const nextIdx = (initIdx + 1) % LOGIN_SCENES.length;
    const shuffled = [...LOGIN_SCENES].sort(() => 0.5 - Math.random());
    return {
      isQuad,
      quadScenes: shuffled.slice(0, 4),
      initIdx,
      nextIdx,
    };
  });

  // Double-buffer state (hanya 2 gambar terdekode di memori pada saat bersamaan)
  const [doubleBuffer, setDoubleBuffer] = useState(() => ({
    front: LOGIN_SCENES[initSetup.initIdx],
    back: LOGIN_SCENES[initSetup.nextIdx],
    frontIsTop: true,
  }));

  // ===========================================================================
  // [LOGIKA BARU - STATE & EFEK DETEKSI CARDSIDE & FOKUS OTOMATIS]
  // ===========================================================================
  const [sceneMetaMap, setSceneMetaMap] = useState({});

  // Analisis otomatis untuk gambar yang sedang aktif atau dimuat di double-buffer
  useEffect(() => {
    const activeScenes = [doubleBuffer.front, doubleBuffer.back];
    activeScenes.forEach((scene) => {
      if (scene?.src && !sceneMetaMap[scene.src]) {
        analyzeImageComposition(scene.src).then((meta) => {
          setSceneMetaMap((prev) => ({
            ...prev,
            [scene.src]: meta,
          }));
        });
      }
    });
  }, [doubleBuffer.front?.src, doubleBuffer.back?.src]);

  // Analisis mode quad scenes jika aktif
  useEffect(() => {
    if (initSetup?.quadScenes) {
      initSetup.quadScenes.forEach((s) => {
        if (s?.src && !sceneMetaMap[s.src]) {
          analyzeImageComposition(s.src).then((meta) => {
            setSceneMetaMap((prev) => ({ ...prev, [s.src]: meta }));
          });
        }
      });
    }
  }, [initSetup]);

  // Pre-analisis santai di background untuk scene lainnya agar siap sebelum ditampilkan
  useEffect(() => {
    const idleCallback = window.requestIdleCallback || ((cb) => setTimeout(cb, 200));
    const idleId = idleCallback(() => {
      LOGIN_SCENES.forEach((scene) => {
        if (scene?.src && !sceneAnalysisCache.has(scene.src)) {
          analyzeImageComposition(scene.src);
        }
      });
    });
    return () => {
      if (window.cancelIdleCallback && typeof idleId === 'number') {
        window.cancelIdleCallback(idleId);
      }
    };
  }, []);

  const imageRefs = useRef([]);
  const idleTimerRef = useRef(null);

  // ---------------------------------------------------------------------------
  // 1. SENSOR AKTIVITAS USER (IDLE DETECTION -> SCREENSAVER)
  // ---------------------------------------------------------------------------
  useEffect(() => {
    if (isReleased) return;

    const resetIdleTimer = () => {
      if (isScreensaver) {
        setIsScreensaver(false);
      }
      if (idleTimerRef.current) {
        clearTimeout(idleTimerRef.current);
      }
      idleTimerRef.current = setTimeout(() => {
        setIsScreensaver(true);
        setHasEnteredScreensaver(true);
      }, IDLE_TIMEOUT_MS);
    };

    const events = ['mousemove', 'mousedown', 'keydown', 'touchstart', 'wheel'];
    events.forEach((ev) => window.addEventListener(ev, resetIdleTimer, { passive: true }));

    // Mulai hitung mundur idle pertama kali
    idleTimerRef.current = setTimeout(() => {
      setIsScreensaver(true);
      setHasEnteredScreensaver(true);
    }, IDLE_TIMEOUT_MS);

    return () => {
      events.forEach((ev) => window.removeEventListener(ev, resetIdleTimer));
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
    };
  }, [isScreensaver, isReleased]);

  // ---------------------------------------------------------------------------
  // 2. SIKLUS ROTASI SLIDESHOW SAAT SCREENSAVER AKTIF (DOUBLE BUFFER CROSS-FADE)
  // ---------------------------------------------------------------------------
  useEffect(() => {
    if (!isScreensaver || isReleased) return;

    // Timer Jam Digital
    const clockTimer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);

    // Timer Pergantian Foto (setiap 8.8 detik dengan transisi halus)
    const slideTimer = setInterval(() => {
      setDoubleBuffer((prev) => {
        const currentActive = prev.frontIsTop ? prev.front : prev.back;
        const currentIdx = LOGIN_SCENES.findIndex((s) => s.src === currentActive.src);
        const nextIdx = (currentIdx + 1) % LOGIN_SCENES.length;
        const nextScene = LOGIN_SCENES[nextIdx];

        if (prev.frontIsTop) {
          // Layer belakang diisi gambar baru, lalu fade ke layer belakang
          return {
            front: prev.front,
            back: nextScene,
            frontIsTop: false,
          };
        } else {
          // Layer depan diisi gambar baru, lalu fade ke layer depan
          return {
            front: nextScene,
            back: prev.back,
            frontIsTop: true,
          };
        }
      });
    }, 8800);

    return () => {
      clearInterval(clockTimer);
      clearInterval(slideTimer);
    };
  }, [isScreensaver, isReleased]);

  // ---------------------------------------------------------------------------
  // 3. PEMBERSIHAN MEMORI RAM & GPU SAAT UNMOUNT
  // ---------------------------------------------------------------------------
  useEffect(() => {
    return () => {
      if (imageRefs.current) {
        imageRefs.current.forEach((img) => {
          if (img) {
            img.src = '';
            img.srcset = '';
          }
        });
        imageRefs.current = [];
      }
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
    };
  }, []);

  const { login } = useAuth();
  const { reloadAppStatus } = useAppContext();
  const navigate = useNavigate();
  const location = useLocation();

  // ---------------------------------------------------------------------------
  // 4. AUTH HANDLERS (100% PRESERVED LOGIC)
  // ---------------------------------------------------------------------------
  const handleLogin = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setLoading(true);
    try {
      const data = await login(username.trim(), password);

      // Release aset gambar seketika pasca-login berhasil untuk membersihkan memori RAM/GPU
      setIsReleased(true);
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
      if (imageRefs.current) {
        imageRefs.current.forEach((img) => {
          if (img) {
            img.src = '';
            img.srcset = '';
          }
        });
        imageRefs.current = [];
      }

      // Sinkronisasi status aplikasi (settings & logo) seketika pasca-login berhasil secara silent
      if (reloadAppStatus) {
        await reloadAppStatus(true).catch(() => {});
      }
      // Sesi karantina (instalasi baru): App.jsx akan mengunci layar ke
      // First-Run Wizard — kembali ke root, abaikan param ?next.
      if (data?.is_quarantined) {
        navigate('/', { replace: true });
        return;
      }
      const params = new URLSearchParams(location.search);
      const next = params.get('next') || '/';
      navigate(next, { replace: true });
    } catch (err) {
      if (err.status === 423) {
        let text = err.message || 'Akun terkunci sementara.';
        const minutes = err.retry_after_seconds !== undefined
          ? Math.max(1, Math.ceil(err.retry_after_seconds / 60))
          : null;
        let localTimeStr = '';
        if (err.locked_until) {
          try {
            let timeZone = 'Asia/Jakarta';
            try {
              const u = JSON.parse(localStorage.getItem('gl_user') || '{}');
              timeZone = u.zona_waktu || Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Jakarta';
            } catch {
              timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Jakarta';
            }
            const utcDate = new Date(err.locked_until.replace(' ', 'T') + 'Z');
            const formatted = new Intl.DateTimeFormat('id-ID', {
              hour: '2-digit',
              minute: '2-digit',
              timeZone,
            }).format(utcDate);
            const tzSuffix = timeZone === 'Asia/Jakarta' ? 'WIB' : (timeZone === 'Asia/Makassar' ? 'WITA' : (timeZone === 'Asia/Jayapura' ? 'WIT' : timeZone));
            localTimeStr = ` (pukul ${formatted} ${tzSuffix})`;
          } catch {
            localTimeStr = '';
          }
        }
        if (minutes !== null) {
          text = `Akun terkunci sementara. Coba lagi dalam ${minutes} menit${localTimeStr}.`;
        }
        setErrorMsg(text);
      } else if (err.status === 401 && err.remaining_attempts !== undefined) {
        setErrorMsg(`Username atau password salah. Sisa percobaan: ${err.remaining_attempts}`);
      } else {
        setErrorMsg(err.message || 'Terjadi kesalahan autentikasi.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleBootstrap = async () => {
    setErrorMsg('');
    if (password.length < 8) { setErrorMsg('Kata sandi minimal 8 karakter.'); return; }
    setLoading(true);
    try {
      await bootstrapPassword(password);
      setErrorMsg('Bootstrap sukses. Silakan login dengan username admin.');
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Format jam dan tanggal untuk HUD Screensaver
  const timeString = currentTime.toLocaleTimeString('id-ID', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });

  const dateString = currentTime.toLocaleDateString('id-ID', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });

  // Mengambil idiom acak dari slot waktu dengan jaminan TIDAK SAMA dengan kalimat sebelumnya
  const pickNextGreeting = (slot, excludeText = '') => {
    const pool = GREETING_POOLS[slot] || GREETING_POOLS.morning;
    const candidates = pool.filter((item) => item !== excludeText);
    const chosenList = candidates.length > 0 ? candidates : pool;
    return chosenList[Math.floor(Math.random() * chosenList.length)];
  };

  // State sapaan santai: dijamin ganti saat refresh (via sessionStorage) & berganti otomatis tiap 8 detik
  const [greetingText, setGreetingText] = useState(() => {
    const slot = getGreetingSlot(new Date());
    let lastStored = '';
    try {
      lastStored = sessionStorage.getItem('last_login_greeting') || '';
    } catch {}
    const text = pickNextGreeting(slot, lastStored);
    try {
      sessionStorage.setItem('last_login_greeting', text);
    } catch {}
    return text;
  });

  const [greetingFade, setGreetingFade] = useState(true);

  // Rotasi sapaan santai secara berkala (setiap 8.5 detik dengan transisi fade lembut)
  useEffect(() => {
    const interval = setInterval(() => {
      setGreetingFade(false); // mulai memudar
      setTimeout(() => {
        setGreetingText((prev) => {
          const slot = getGreetingSlot(new Date());
          const next = pickNextGreeting(slot, prev);
          try {
            sessionStorage.setItem('last_login_greeting', next);
          } catch {}
          return next;
        });
        setGreetingFade(true); // muncul kembali
      }, 250);
    }, 8500);

    return () => clearInterval(interval);
  }, []);

  // Adegan yang saat ini sedang aktif terlihat di layar (selalu sinkron 100% dengan DOM)
  const currentVisibleScene = doubleBuffer.frontIsTop ? doubleBuffer.front : doubleBuffer.back;
  const currentSceneNumber = LOGIN_SCENES.findIndex((s) => s.src === currentVisibleScene.src) + 1;

  // Metadata visual hasil analisis otomatis Canvas (dengan fallback ke scene asli jika belum selesai)
  const frontMeta = sceneMetaMap[doubleBuffer.front.src] || doubleBuffer.front;
  const backMeta = sceneMetaMap[doubleBuffer.back.src] || doubleBuffer.back;
  const currentMeta = doubleBuffer.frontIsTop ? frontMeta : backMeta;

  /* ===========================================================================
   * [LOGIKA LAMA - cardSide manual statis] (DINONAKTIFKAN DALAM BENTUK KOMENTAR)
   * const activeCardSide = currentVisibleScene.cardSide;
   * =========================================================================== */
  // [LOGIKA BARU - cardSide deteksi otomatis]
  const activeCardSide = currentMeta.cardSide || currentVisibleScene.cardSide || 'left';

  return (
    <div className="relative w-screen h-screen overflow-hidden bg-[#0C0A09]">
      {/* ======================================================== */}
      {/* 1. LAYER LATAR BELAKANG (DOUBLE-BUFFER SLIDESHOW & QUAD) */}
      {/* ======================================================== */}
      {initSetup.isQuad && !hasEnteredScreensaver ? (
        // Mode Awal Quad Grid 2x2 (hanya sebelum screensaver pernah aktif)
        <div
          className="absolute inset-0 z-0 overflow-hidden"
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gridTemplateRows: '1fr 1fr',
            width: '100vw',
            height: '100vh',
            gap: '3px',
            backgroundColor: '#0C0A09',
          }}
        >
          {initSetup.quadScenes.map((s, idx) => (
            <div key={idx} className="relative w-full h-full overflow-hidden bg-[#0C0A09]">
              {!isReleased && (
                <img
                  ref={(el) => { imageRefs.current[idx] = el; }}
                  src={s.src}
                  alt={`Login Scene ${idx + 1}`}
                  className="w-full h-full object-cover select-none pointer-events-none"
                  style={{ objectPosition: s.focus || 'center' }}
                />
              )}
              <div className="absolute inset-0 bg-black/25 pointer-events-none" />
            </div>
          ))}
        </div>
      ) : (
        // Mode Double-Buffer Cross-Fade (Maksimal 2 Gambar dalam Memori)
        <div className="absolute inset-0 z-0 overflow-hidden bg-[#0C0A09]">
          {/* Layer A (Front) */}
          {!isReleased && (
            <div
              className="absolute inset-0 transition-opacity duration-2000 ease-in-out"
              style={{ opacity: doubleBuffer.frontIsTop ? 1 : 0 }}
            >
              <img
                ref={(el) => { imageRefs.current[0] = el; }}
                src={doubleBuffer.front.src}
                alt="Scene Front"
                className="w-full h-full object-cover select-none pointer-events-none"
                style={{ objectPosition: frontMeta.focus || doubleBuffer.front.focus || 'center' }}
              />
            </div>
          )}

          {/* Layer B (Back) */}
          {!isReleased && (
            <div
              className="absolute inset-0 transition-opacity duration-2000 ease-in-out"
              style={{ opacity: doubleBuffer.frontIsTop ? 0 : 1 }}
            >
              <img
                ref={(el) => { imageRefs.current[1] = el; }}
                src={doubleBuffer.back.src}
                alt="Scene Back"
                className="w-full h-full object-cover select-none pointer-events-none"
                style={{ objectPosition: backMeta.focus || doubleBuffer.back.focus || 'center' }}
              />
            </div>
          )}

          {/* Vignette dinamis agar fokus visual dan teks tetap nyaman */}
          <div className="absolute inset-0 bg-radial from-black/10 via-black/35 to-black/70 pointer-events-none" />
        </div>
      )}

      {/* ======================================================== */}
      {/* 2. HUD AMBIENT SCREENSAVER (MUNCUL SAAT USER BENGONG)     */}
      {/* ======================================================== */}
      <div
        className="absolute inset-0 z-20 pointer-events-none flex flex-col justify-end p-6 sm:p-10 select-none transition-opacity duration-1000 ease-in-out"
        style={{
          opacity: isScreensaver ? 1 : 0,
          background: 'radial-gradient(circle at center, transparent 40%, rgba(12, 10, 9, 0.45) 100%)',
        }}
      >
        {/* Bagian Bawah: Jam Kompak Netral (Kiri) & Status Kendali (Kanan) */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          {/* Jam & Tanggal Kompak di Pojok Kiri Bawah (Permanen, Tenang, Bersih) */}
          <div className="px-4 py-2.5 rounded-xl bg-black/45 backdrop-blur-md border border-white/10 shadow-lg space-y-0.5 inline-flex flex-col max-w-fit">
            <div
              style={{
                fontFamily: 'monospace',
                fontSize: '30px',
                fontWeight: '700',
                color: '#FEF3C7',
                lineHeight: 1.1,
                letterSpacing: '0.04em',
                textShadow: '0 2px 8px rgba(0, 0, 0, 0.85)',
              }}
            >
              {timeString}
            </div>
            <div
              style={{
                fontSize: '11.5px',
                color: '#E7E5E4',
                fontWeight: '500',
                textShadow: '0 1px 3px rgba(0, 0, 0, 0.85)',
              }}
            >
              {dateString}
            </div>
          </div>

          {/* Kanan Bawah: Kredit Tenang Minimalis (Bebas Kedip, Tanpa Petir) */}
          <div
            className="px-3 py-1.5 rounded-lg bg-black/30 backdrop-blur-md border border-white/10 text-[10.5px] font-mono text-white/50 tracking-wider select-none"
            style={{ textShadow: '0 1px 2px rgba(0, 0, 0, 0.9)' }}
          >
            Coffee Co. • A.T.H.I.A.N.
          </div>
        </div>
      </div>

      {/* ======================================================== */}
      {/* 3. WADAH & KARTU LOGIN (TRANSPARENT GLASS MODE)           */}
      {/* ======================================================== */}
      <div
        className={`relative z-10 w-full h-full flex items-center p-4 sm:p-6 md:p-12 transition-all duration-700 ease-in-out ${
          initSetup.isQuad && !hasEnteredScreensaver
            ? 'justify-center'
            /* =================================================================
             * [LOGIKA LAMA - cardSide manual statis] (DINONAKTIFKAN DALAM KOMENTAR)
             * : currentVisibleScene.cardSide === 'left'
             * ? 'justify-center md:justify-start md:pl-16 lg:pl-24'
             * : 'justify-center md:justify-end md:pr-16 lg:pr-24'
             * ================================================================= */
            : activeCardSide === 'left'
            ? 'justify-center md:justify-start md:pl-16 lg:pl-24'
            : 'justify-center md:justify-end md:pr-16 lg:pr-24'
        }`}
        style={{
          opacity: isScreensaver ? 0 : 1,
          transform: isScreensaver ? 'scale(0.96) translateY(12px)' : 'scale(1) translateY(0)',
          pointerEvents: isScreensaver ? 'none' : 'auto',
        }}
      >
        <form
          onSubmit={handleLogin}
          className="flex flex-col select-none"
          style={{
            background: 'rgba(16, 13, 11, 0.46)',
            backdropFilter: 'blur(16px) saturate(120%)',
            WebkitBackdropFilter: 'blur(16px) saturate(120%)',
            border: '1px solid rgba(255, 255, 255, 0.12)',
            boxShadow: '0 24px 60px rgba(0, 0, 0, 0.5), 0 2px 10px rgba(0, 0, 0, 0.3)',
            borderRadius: '20px',
            width: '92%',
            maxWidth: '380px',
            padding: '32px 28px',
            gap: '18px',
          }}
        >
          {/* Header Kartu: Coffee Co. & Kopi Tubruk v1.00 + Sapaan Santai */}
          <div className="text-center pt-1 pb-1 space-y-1">
            <div
              style={{
                fontSize: '11px',
                fontFamily: 'monospace',
                color: '#FBBF24',
                letterSpacing: '0.06em',
                textShadow: '0 1px 3px rgba(0, 0, 0, 0.85)',
              }}
            >
              COFFEE CO. // KOPI TUBRUK v1.00
            </div>
            <h1
              style={{
                color: '#FAF8F5',
                fontSize: '24px',
                fontWeight: '600',
                letterSpacing: '0.01em',
                lineHeight: 1.25,
                margin: 0,
                textShadow: '0 2px 8px rgba(0, 0, 0, 0.75)',
                opacity: greetingFade ? 1 : 0,
                transform: greetingFade ? 'translateY(0)' : 'translateY(-2px)',
                transition: 'opacity 0.25s ease-in-out, transform 0.25s ease-in-out',
                minHeight: '30px',
              }}
            >
              {greetingText}
            </h1>
          </div>

          {/* Notifikasi Instalasi Baru */}
          {isInitialSetup && (
            <div
              style={{
                background: 'rgba(217, 119, 6, 0.2)',
                border: '1px solid rgba(245, 158, 11, 0.5)',
                borderRadius: '8px',
                padding: '12px',
                fontSize: '12px',
                lineHeight: 1.5,
                color: '#FEF3C7',
                textShadow: '0 1px 2px rgba(0, 0, 0, 0.8)',
              }}
            >
              <strong className="block text-amber-300">Instalasi Baru Terdeteksi</strong>
              <p style={{ margin: '4px 0 0 0', color: '#E7E5E4' }}>
                Masuk menggunakan kredensial bawaan pabrik{' '}
                <code style={{ fontWeight: 'bold', color: '#FBBF24' }}>admin</code> /{' '}
                <code style={{ fontWeight: 'bold', color: '#FBBF24' }}>admin</code> untuk memulai
                wizard konfigurasi awal.
              </p>
            </div>
          )}

          {/* Pesan Kesalahan / Status */}
          {errorMsg && (
            <div
              style={{
                color: errorMsg.includes('sukses') ? '#34D399' : '#F87171',
                background: errorMsg.includes('sukses') ? 'rgba(16, 185, 129, 0.18)' : 'rgba(239, 68, 68, 0.18)',
                border: `1px solid ${errorMsg.includes('sukses') ? 'rgba(52, 211, 153, 0.35)' : 'rgba(248, 113, 113, 0.35)'}`,
                borderRadius: '8px',
                padding: '8px 12px',
                textAlign: 'center',
                fontSize: '12px',
                lineHeight: 1.4,
                textShadow: '0 1px 2px rgba(0, 0, 0, 0.85)',
              }}
            >
              {errorMsg}
            </div>
          )}

          {/* Input Username */}
          <div className="flex flex-col gap-1.5">
            <label
              style={{
                fontSize: '12.5px',
                fontWeight: '500',
                color: '#D6D3D1',
                textShadow: '0 1px 2px rgba(0, 0, 0, 0.8)',
              }}
            >
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              placeholder="Username"
              autoComplete="username"
              style={{
                padding: '11px 14px',
                borderRadius: '10px',
                border: '1px solid rgba(255, 255, 255, 0.12)',
                backgroundColor: 'rgba(10, 8, 7, 0.52)',
                color: '#FAFAF9',
                fontSize: '14px',
                outline: 'none',
                transition: 'border-color 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease',
              }}
              onFocus={(e) => {
                e.target.style.borderColor = 'rgba(245, 158, 11, 0.8)';
                e.target.style.boxShadow = '0 0 0 3px rgba(245, 158, 11, 0.18)';
                e.target.style.backgroundColor = 'rgba(10, 8, 7, 0.7)';
              }}
              onBlur={(e) => {
                e.target.style.borderColor = 'rgba(255, 255, 255, 0.12)';
                e.target.style.boxShadow = 'none';
                e.target.style.backgroundColor = 'rgba(10, 8, 7, 0.52)';
              }}
            />
          </div>

          {/* Input Password dengan Toggle Mata */}
          <div className="flex flex-col gap-1.5">
            <label
              style={{
                fontSize: '12.5px',
                fontWeight: '500',
                color: '#D6D3D1',
                textShadow: '0 1px 2px rgba(0, 0, 0, 0.8)',
              }}
            >
              Password
            </label>
            <div className="relative flex items-center">
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                placeholder="Password"
                autoComplete="current-password"
                style={{
                  width: '100%',
                  padding: '11px 42px 11px 14px',
                  borderRadius: '10px',
                  border: '1px solid rgba(255, 255, 255, 0.12)',
                  backgroundColor: 'rgba(10, 8, 7, 0.52)',
                  color: '#FAFAF9',
                  fontSize: '14px',
                  outline: 'none',
                  transition: 'border-color 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease',
                }}
                onFocus={(e) => {
                  e.target.style.borderColor = 'rgba(245, 158, 11, 0.8)';
                  e.target.style.boxShadow = '0 0 0 3px rgba(245, 158, 11, 0.18)';
                  e.target.style.backgroundColor = 'rgba(10, 8, 7, 0.7)';
                }}
                onBlur={(e) => {
                  e.target.style.borderColor = 'rgba(255, 255, 255, 0.12)';
                  e.target.style.boxShadow = 'none';
                  e.target.style.backgroundColor = 'rgba(10, 8, 7, 0.52)';
                }}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 p-1 text-stone-400 hover:text-amber-300 transition-colors cursor-pointer select-none"
                title={showPassword ? 'Sembunyikan password' : 'Lihat password'}
                tabIndex={-1}
              >
                {showPassword ? (
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                  </svg>
                ) : (
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                )}
              </button>
            </div>
          </div>

          {/* Tombol Masuk */}
          <button
            type="submit"
            disabled={loading}
            style={{
              marginTop: '6px',
              height: '44px',
              backgroundColor: loading ? '#B45309' : '#D97706',
              color: '#0C0A09',
              border: 'none',
              borderRadius: '10px',
              cursor: loading ? 'not-allowed' : 'pointer',
              fontWeight: '600',
              fontSize: '14px',
              letterSpacing: '0.02em',
              boxShadow: '0 4px 16px rgba(217, 119, 6, 0.32)',
              transition: 'background-color 0.15s ease, transform 0.1s ease',
            }}
            onMouseEnter={(e) => {
              if (!loading) e.target.style.backgroundColor = '#F59E0B';
            }}
            onMouseLeave={(e) => {
              if (!loading) e.target.style.backgroundColor = '#D97706';
            }}
          >
            {loading ? 'Memproses...' : 'Masuk'}
          </button>

          {/* Footer Kartu: Certified Sentuhan Personal */}
          <div
            style={{
              fontSize: '11px',
              color: 'rgba(214, 211, 209, 0.6)',
              textAlign: 'center',
              textShadow: '0 1px 2px rgba(0, 0, 0, 0.85)',
              marginTop: '4px',
              letterSpacing: '0.03em',
            }}
          >
            Certified by Coffee Co. & A.T.H.I.A.N.
          </div>
        </form>
      </div>
    </div>
  );
}
