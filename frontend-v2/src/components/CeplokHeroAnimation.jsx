import React from 'react';

export default function CeplokHeroAnimation({ height = '100%', className = '' }) {
  return (
    <div
      style={{
        width: '100%',
        height: height,
        position: 'relative',
        overflow: 'hidden',
        backgroundColor: '#1E293B',
      }}
      className={className}
    >
      <style>{`
        @keyframes ceplokPovBreathing {
          0%, 100% {
            transform: scale(1.03) translateY(0px);
            object-position: center 54%;
          }
          50% {
            transform: scale(1.08) translateY(-4px);
            object-position: center 46%;
          }
        }
        @keyframes ceplokSteamRise {
          0% {
            transform: translateY(12px) scaleX(0.9);
            opacity: 0;
          }
          35% {
            opacity: 0.55;
          }
          70% {
            opacity: 0.35;
          }
          100% {
            transform: translateY(-45px) scaleX(1.25);
            opacity: 0;
          }
        }
        @keyframes ceplokWarmGlow {
          0%, 100% { opacity: 0.18; }
          50% { opacity: 0.35; }
        }
        .ceplok-hero-img {
          width: 100%;
          height: 100%;
          object-fit: cover;
          object-position: center 54%;
          animation: ceplokPovBreathing 9s ease-in-out infinite;
          will-change: transform, object-position;
        }
        .ceplok-steam-wisp-1 { animation: ceplokSteamRise 3.6s ease-out infinite; }
        .ceplok-steam-wisp-2 { animation: ceplokSteamRise 4.2s ease-out 1.2s infinite; }
        .ceplok-steam-wisp-3 { animation: ceplokSteamRise 3.8s ease-out 2.4s infinite; }
        .ceplok-steam-coffee { animation: ceplokSteamRise 3.2s ease-out 0.6s infinite; }
        .ceplok-sunlight-overlay {
          position: absolute;
          inset: 0;
          background: radial-gradient(circle at 48% 52%, rgba(251, 191, 36, 0.28) 0%, rgba(15, 23, 42, 0.18) 100%);
          mix-blend-mode: overlay;
          pointer-events: none;
          animation: ceplokWarmGlow 5s ease-in-out infinite;
        }
      `}</style>

      {/* 1. BASE ILLUSTRATION: POV MENIKMATI LIMA TELOR CEPLOK & KOPI TUBRUK */}
      <img
        src="/assets/ceplok-hero.jpg"
        alt="Lima Telor Ceplok & Kopi Tubruk Coffee Co."
        className="ceplok-hero-img"
      />

      {/* 2. WARM SUNLIGHT & YOLK GLOW OVERLAY */}
      <div className="ceplok-sunlight-overlay" />

      {/* 3. ANIMATED STEAM OVERLAY */}
      <svg
        viewBox="0 0 800 250"
        width="100%"
        height="100%"
        preserveAspectRatio="xMidYMid slice"
        style={{
          position: 'absolute',
          inset: 0,
          pointerEvents: 'none',
        }}
      >
        <defs>
          <filter id="steamBlur" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="4.5" />
          </filter>
        </defs>

        <g
          filter="url(#steamBlur)"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="6"
          strokeLinecap="round"
        >
          {/* Uap Hangat di Atas Piring Telor Ceplok */}
          <path className="ceplok-steam-wisp-1" d="M310 160 C295 120, 325 80, 305 30" />
          <path className="ceplok-steam-wisp-2" d="M405 175 C390 130, 422 90, 402 28" />
          <path className="ceplok-steam-wisp-3" d="M495 165 C482 122, 512 82, 492 30" />

          {/* Uap Panas di Atas Gelas Kopi Tubruk (Pojok Kanan Atas) */}
          <path className="ceplok-steam-coffee" d="M705 95 C695 60, 718 35, 702 8" />
          <path className="ceplok-steam-wisp-2" d="M735 105 C725 68, 748 38, 732 10" />
        </g>
      </svg>

      {/* 4. VIGNETTES TEPI HALUS */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          boxShadow: 'inset 0 0 40px rgba(15, 23, 42, 0.4)',
          pointerEvents: 'none',
        }}
      />
    </div>
  );
}
