import { useState, useEffect, useMemo, useRef } from 'react';
import { Button } from '../components/ui';

// ── Simple & Fast Markdown Parser for In-App Documentation ────────────────────
function renderSimpleMarkdown(md) {
  if (!md) return null;

  const lines = md.split('\n');
  const elements = [];
  let i = 0;
  let keyIndex = 0;

  while (i < lines.length) {
    const line = lines[i];

    // 1. Code Block (``` ... ```)
    if (line.trim().startsWith('```')) {
      const lang = line.trim().slice(3).trim();
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // skip closing ```
      elements.push(
        <div key={`code-${keyIndex++}`} className="my-4 rounded-xl overflow-hidden border border-[var(--color-border)] bg-black/90 text-slate-100 shadow-sm">
          {lang && (
            <div className="bg-white/10 px-4 py-1.5 text-[11px] font-mono uppercase text-slate-400 tracking-wider flex justify-between items-center border-b border-white/5">
              <span>{lang}</span>
              <span className="text-[10px] text-slate-500">Syntax</span>
            </div>
          )}
          <pre className="p-4 text-xs font-mono overflow-x-auto leading-relaxed custom-scrollbar whitespace-pre">
            {codeLines.join('\n')}
          </pre>
        </div>
      );
      continue;
    }

    // 2. Table (| Header | Header |)
    if (line.trim().startsWith('|') && line.includes('|')) {
      const tableLines = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i]);
        i++;
      }
      if (tableLines.length >= 2) {
        const headerCells = tableLines[0].split('|').slice(1, -1).map(c => c.trim());
        // line 1 is divider (|---|---|)
        const rowLines = tableLines.slice(2);

        elements.push(
          <div key={`tbl-${keyIndex++}`} className="my-5 overflow-x-auto rounded-xl border border-[var(--color-border)] shadow-sm bg-[var(--color-card)]">
            <table className="w-full text-xs text-left border-collapse">
              <thead>
                <tr className="bg-[var(--color-bg-hover)] border-b border-[var(--color-border)]">
                  {headerCells.map((h, hIdx) => (
                    <th key={hIdx} className="px-3.5 py-2.5 font-bold text-[var(--color-text)] tracking-wide">
                      {parseInline(h)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {rowLines.map((r, rIdx) => {
                  const cells = r.split('|').slice(1, -1).map(c => c.trim());
                  return (
                    <tr key={rIdx} className="hover:bg-black/[0.02] dark:hover:bg-white/[0.02] transition-colors">
                      {cells.map((cell, cIdx) => (
                        <td key={cIdx} className="px-3.5 py-2 text-[var(--color-text)] leading-relaxed">
                          {parseInline(cell)}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        );
      }
      continue;
    }

    // 3. GitHub Callout Alert (> [!NOTE], > [!IMPORTANT], > [!TIP], > [!WARNING])
    if (line.trim().startsWith('> [!')) {
      const alertTypeMatch = line.match(/> \[!([A-Z]+)\]/);
      const alertType = alertTypeMatch ? alertTypeMatch[1] : 'NOTE';
      const alertLines = [];
      i++;
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        alertLines.push(lines[i].replace(/^>\s?/, ''));
        i++;
      }
      
      const config = {
        NOTE: { bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-600 dark:text-blue-400', title: 'CATATAN PENTING', icon: 'ℹ️' },
        TIP: { bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', text: 'text-emerald-600 dark:text-emerald-400', title: 'TIPS & REKOMENDASI', icon: '💡' },
        IMPORTANT: { bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-600 dark:text-amber-400', title: 'PERHATIAN KHUSUS', icon: '⚠️' },
        WARNING: { bg: 'bg-orange-500/10', border: 'border-orange-500/30', text: 'text-orange-600 dark:text-orange-400', title: 'PERINGATAN SISTEM', icon: '⚡' },
        CAUTION: { bg: 'bg-rose-500/10', border: 'border-rose-500/30', text: 'text-rose-600 dark:text-rose-400', title: 'BAHAYA / LARANGAN MUTLAK', icon: '🚫' },
      }[alertType] || { bg: 'bg-slate-500/10', border: 'border-slate-500/30', text: 'text-slate-600 dark:text-slate-400', title: 'INFORMASI', icon: '📌' };

      elements.push(
        <div key={`alert-${keyIndex++}`} className={`my-4 p-4 rounded-xl border ${config.bg} ${config.border} space-y-1.5`}>
          <div className={`flex items-center gap-2 font-bold text-xs uppercase tracking-wider ${config.text}`}>
            <span>{config.icon}</span>
            <span>{config.title}</span>
          </div>
          <div className="text-xs text-[var(--color-text)] leading-relaxed space-y-1">
            {alertLines.map((al, alIdx) => (
              <p key={alIdx}>{parseInline(al)}</p>
            ))}
          </div>
        </div>
      );
      continue;
    }

    // 4. Regular Blockquote (> quote)
    if (line.trim().startsWith('>')) {
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quoteLines.push(lines[i].replace(/^>\s?/, ''));
        i++;
      }
      elements.push(
        <blockquote key={`quote-${keyIndex++}`} className="my-3 pl-4 border-l-4 border-[var(--color-primary)] text-xs italic text-[var(--color-muted)] leading-relaxed bg-[var(--color-bg-hover)] p-2.5 rounded-r-lg">
          {quoteLines.map((ql, qIdx) => (
            <p key={qIdx}>{parseInline(ql)}</p>
          ))}
        </blockquote>
      );
      continue;
    }

    // 5. Headings (# H1, ## H2, ### H3, #### H4)
    if (line.startsWith('# ')) {
      elements.push(
        <h1 key={`h1-${keyIndex++}`} className="text-xl md:text-2xl font-black text-[var(--color-text)] mt-8 mb-3 pb-2 border-b border-[var(--color-border)] tracking-tight">
          {parseInline(line.replace('# ', ''))}
        </h1>
      );
      i++;
      continue;
    }
    if (line.startsWith('## ')) {
      elements.push(
        <h2 key={`h2-${keyIndex++}`} className="text-lg md:text-xl font-bold text-[var(--color-text)] mt-6 mb-2.5 flex items-center gap-2">
          {parseInline(line.replace('## ', ''))}
        </h2>
      );
      i++;
      continue;
    }
    if (line.startsWith('### ')) {
      elements.push(
        <h3 key={`h3-${keyIndex++}`} className="text-sm md:text-base font-bold text-[var(--color-primary)] mt-5 mb-2">
          {parseInline(line.replace('### ', ''))}
        </h3>
      );
      i++;
      continue;
    }
    if (line.startsWith('#### ')) {
      elements.push(
        <h4 key={`h4-${keyIndex++}`} className="text-xs md:text-sm font-semibold uppercase tracking-wider text-[var(--color-muted)] mt-4 mb-1.5">
          {parseInline(line.replace('#### ', ''))}
        </h4>
      );
      i++;
      continue;
    }

    // 6. Horizontal Rule (---)
    if (line.trim() === '---' || line.trim() === '***') {
      elements.push(<hr key={`hr-${keyIndex++}`} className="my-6 border-[var(--color-border)] opacity-60" />);
      i++;
      continue;
    }

    // 7. Lists (- bullet or 1. numbered)
    if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
      const listItems = [];
      while (i < lines.length && (lines[i].trim().startsWith('- ') || lines[i].trim().startsWith('* '))) {
        listItems.push(lines[i].trim().replace(/^[-*]\s/, ''));
        i++;
      }
      elements.push(
        <ul key={`ul-${keyIndex++}`} className="my-2.5 pl-5 list-disc space-y-1 text-xs text-[var(--color-text)] leading-relaxed">
          {listItems.map((li, lIdx) => (
            <li key={lIdx}>{parseInline(li)}</li>
          ))}
        </ul>
      );
      continue;
    }

    if (/^\d+\.\s/.test(line.trim())) {
      const listItems = [];
      while (i < lines.length && /^\d+\.\s/.test(lines[i].trim())) {
        listItems.push(lines[i].trim().replace(/^\d+\.\s/, ''));
        i++;
      }
      elements.push(
        <ol key={`ol-${keyIndex++}`} className="my-2.5 pl-5 list-decimal space-y-1 text-xs text-[var(--color-text)] leading-relaxed">
          {listItems.map((li, lIdx) => (
            <li key={lIdx}>{parseInline(li)}</li>
          ))}
        </ol>
      );
      continue;
    }

    // 8. Regular Paragraph
    if (line.trim() !== '') {
      elements.push(
        <p key={`p-${keyIndex++}`} className="my-2 text-xs text-[var(--color-text)] leading-relaxed">
          {parseInline(line)}
        </p>
      );
    }

    i++;
  }

  return elements;
}

// Inline formatting: **bold**, *italic*, `code`, [link](url)
function parseInline(text) {
  if (!text) return '';

  const parts = [];
  let remaining = text;
  let key = 0;

  while (remaining.length > 0) {
    // Bold: **text**
    const boldMatch = remaining.match(/^(.*?)\*\*(.+?)\*\*(.*)/);
    // Code: `code`
    const codeMatch = remaining.match(/^(.*?)`(.+?)`(.*)/);
    // Italic: *text*
    const italicMatch = remaining.match(/^(.*?)\*(.+?)\*(.*)/);

    // Pick closest match
    let closest = null;
    let type = null;

    if (boldMatch) {
      closest = boldMatch;
      type = 'bold';
    }
    if (codeMatch && (!closest || codeMatch[1].length < closest[1].length)) {
      closest = codeMatch;
      type = 'code';
    }
    if (italicMatch && (!closest || italicMatch[1].length < closest[1].length)) {
      closest = italicMatch;
      type = 'italic';
    }

    if (!closest) {
      parts.push(remaining);
      break;
    }

    // Push preceding text
    if (closest[1].length > 0) {
      parts.push(closest[1]);
    }

    // Push matched element
    if (type === 'bold') {
      parts.push(<strong key={`b-${key++}`} className="font-bold text-[var(--color-text)]">{closest[2]}</strong>);
    } else if (type === 'code') {
      parts.push(<code key={`c-${key++}`} className="px-1.5 py-0.5 rounded bg-black/10 dark:bg-white/10 font-mono text-[11px] text-[var(--color-primary)] font-semibold">{closest[2]}</code>);
    } else if (type === 'italic') {
      parts.push(<em key={`i-${key++}`} className="italic">{closest[2]}</em>);
    }

    remaining = closest[3];
  }

  return parts;
}

// ── Master Fallback Registry ──────────────────────────────────────────────────
const FALLBACK_DOCS = [
  { id: 'bab-01', category: 'SIKLUS AWAL', code: 'BAB-01', title: 'Setup Identitas Node & Pengaturan Global', icon: '🌐', badge: 'SOP Master' },
  { id: 'bab-02', category: 'SIKLUS AWAL', code: 'BAB-02', title: 'Bagan Akun (COA) & Kas / Bank', icon: '🏦', badge: 'COA & Kas' },
  { id: 'bab-03', category: 'SIKLUS AWAL', code: 'BAB-03', title: 'Master Mitra Bisnis & Proyek (Pusat Biaya)', icon: '🤝', badge: 'Mitra & Proyek' },
  { id: 'bab-04', category: 'LOGISTIK & SDM', code: 'BAB-04', title: 'Master Gudang, Kategori & Barang (PSAK 14)', icon: '📦', badge: 'PSAK 14' },
  { id: 'bab-05', category: 'LOGISTIK & SDM', code: 'BAB-05', title: 'Ketenagakerjaan & Regu Mandor (TER PPh 21)', icon: '👷', badge: 'Ketenagakerjaan' },
  { id: 'bab-06', category: 'LOGISTIK & SDM', code: 'BAB-06', title: 'Perencanaan RAB & Analisis Satuan (AHS)', icon: '📊', badge: 'Anggaran RAB' },
  { id: 'bab-07', category: 'TRANSAKSI', code: 'BAB-07', title: 'Pengadaan Material & Hutang Usaha (P2P)', icon: '🛍️', badge: 'Procure-to-Pay' },
  { id: 'bab-08', category: 'TRANSAKSI', code: 'BAB-08', title: 'Penggajian & Upah Borongan Mandor (H2P)', icon: '💼', badge: 'Hire-to-Pay' },
  { id: 'bab-09', category: 'TRANSAKSI', code: 'BAB-09', title: 'Termin Proyek, DP & Piutang (O2C / PSAK 72)', icon: '🏗️', badge: 'Order-to-Cash' },
  { id: 'bab-10', category: 'TRANSAKSI', code: 'BAB-10', title: 'Kas Kecil Imprest & Rekonsiliasi Bank', icon: '🧾', badge: 'Kas & Bank' },
  { id: 'bab-11', category: 'FINANSIAL & LAPORAN', code: 'BAB-11', title: 'Aset Tetap & Penyusutan Garis Lurus (PSAK 16)', icon: '🚜', badge: 'PSAK 16' },
  { id: 'bab-12', category: 'FINANSIAL & LAPORAN', code: 'BAB-12', title: 'Tutup Buku Tahunan & 4 Laporan Keuangan (R2R)', icon: '📈', badge: 'Record-to-Report' },
  { id: 'fondasi-00', category: 'FONDASI', code: 'DOC-00', title: 'Doktrin & Metodologi Rekonstruksi Sistem', icon: '⚖️', badge: 'Doktrin Akuntansi' },
  { id: 'fondasi-01', category: 'FONDASI', code: 'DOC-01', title: 'Blueprint Kapabilitas & Arsitektur Sistem', icon: '📐', badge: 'Arsitektur Sistem' },
  { id: 'fondasi-02', category: 'FONDASI', code: 'DOC-02', title: 'Audit Teknis Kepatuhan PSAK & Logika Sistem', icon: '🛡️', badge: 'Audit Kepatuhan' },
];

export default function UserGuidePage() {
  const [docsList, setDocsList] = useState(FALLBACK_DOCS);
  const [systemVersion, setSystemVersion] = useState('');
  const [selectedId, setSelectedId] = useState('bab-01');
  const [currentDoc, setCurrentDoc] = useState(null);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const readerRef = useRef(null);

  // 1. Load Docs Index
  useEffect(() => {
    fetch('/api/docs/user-guide')
      .then(res => res.json())
      .then(data => {
        if (data.success && Array.isArray(data.data)) {
          setDocsList(data.data);
          if (data.system_version) {
            setSystemVersion(data.system_version);
          }
        }
      })
      .catch(() => {
        // Fallback to static list gracefully
        setDocsList(FALLBACK_DOCS);
      });
  }, []);

  // 2. Load Selected Document Content
  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    fetch(`/api/docs/user-guide/${selectedId}`)
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          setCurrentDoc(data);
        } else {
          setCurrentDoc({
            title: 'Dokumen Tidak Ditemukan',
            content: `Maaf, isi dokumen untuk '${selectedId}' tidak dapat dimuat.`
          });
        }
      })
      .catch(err => {
        setCurrentDoc({
          title: 'Gagal Memuat Dokumen',
          content: `Terjadi kendala saat memuat berkas: ${err.message}`
        });
      })
      .finally(() => {
        setLoading(false);
        if (readerRef.current) {
          readerRef.current.scrollTop = 0;
        }
      });
  }, [selectedId]);

  // Filtered List based on Search
  const filteredDocs = useMemo(() => {
    if (!search.trim()) return docsList;
    const q = search.toLowerCase();
    return docsList.filter(d => 
      (d.title && d.title.toLowerCase().includes(q)) ||
      (d.code && d.code.toLowerCase().includes(q)) ||
      (d.subtitle && d.subtitle.toLowerCase().includes(q)) ||
      (d.badge && d.badge.toLowerCase().includes(q))
    );
  }, [docsList, search]);

  // Grouping for sidebar
  const groupedDocs = useMemo(() => {
    const groups = {};
    filteredDocs.forEach(doc => {
      const cat = doc.category || 'LAINNYA';
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push(doc);
    });
    return groups;
  }, [filteredDocs]);

  // Navigation: Next & Prev
  const currentIndex = docsList.findIndex(d => d.id === selectedId);
  const prevDoc = currentIndex > 0 ? docsList[currentIndex - 1] : null;
  const nextDoc = currentIndex >= 0 && currentIndex < docsList.length - 1 ? docsList[currentIndex + 1] : null;

  return (
    <div className="flex flex-col h-full min-h-0 bg-[var(--color-bg)] overflow-hidden">
      {/* ── HEADER BANNER ──────────────────────────────────────────────────────── */}
      <header className="px-5 py-3.5 bg-[var(--color-card)] border-b border-[var(--color-border)] flex items-center justify-between shrink-0 shadow-sm print:hidden">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-xl shrink-0 border border-[var(--color-primary)]/20 shadow-sm">
            📚
          </div>
          <div>
            <h1 className="text-base font-extrabold text-[var(--color-text)] tracking-tight flex items-center gap-2">
              Buku Panduan Pemakai & SOP Sistem
              {systemVersion && (
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                  {systemVersion}
                </span>
              )}
            </h1>
            <p className="text-xs text-[var(--color-muted)]">
              Standar Operasional Prosedur &amp; Panduan Akuntansi ERP
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => window.print()}
            title="Cetak Bab Ini atau Simpan ke format PDF"
            className="flex items-center gap-1.5"
          >
            <span>🖨️</span>
            <span>Cetak Bab Ini</span>
          </Button>

          <a
            href="/api/docs/user-guide/pdf/download"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-[var(--color-primary)] text-white hover:bg-[var(--color-primary)]/90 transition-all shadow-sm"
            title="Unduh 1 Dokumen Master PDF Lengkap (WeasyPrint A4)"
          >
            <span>📥</span>
            <span>Unduh Buku Lengkap (PDF)</span>
          </a>
        </div>
      </header>

      {/* ── MAIN CONTENT: SPLIT PANE ────────────────────────────────────────── */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        
        {/* KOLOM KIRI: DAFTAR ISI & NAVIGASI BAB (Width 320px) */}
        <aside className="w-80 flex-shrink-0 border-r border-[var(--color-border)] bg-[var(--color-bg)] flex flex-col min-h-0 print:hidden">
          {/* Search Box */}
          <div className="p-3 border-b border-[var(--color-border)] shrink-0 bg-[var(--color-card)]">
            <div className="relative">
              <input
                type="text"
                placeholder="Cari bab, PSAK, topik..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] text-[var(--color-text)] transition-all"
              />
              <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-xs text-[var(--color-muted)]">
                🔍
              </span>
              {search && (
                <button
                  onClick={() => setSearch('')}
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)]"
                >
                  ✕
                </button>
              )}
            </div>
            <div className="text-[10px] text-[var(--color-muted)] mt-1.5 font-medium flex justify-between px-1">
              <span>{filteredDocs.length} Dokumen Tersedia</span>
              <span>12 Bab + 3 Fondasi</span>
            </div>
          </div>

          {/* List of Chapters (Scrollable) */}
          <div className="flex-1 overflow-y-auto p-2.5 space-y-4 custom-scrollbar">
            {Object.keys(groupedDocs).map(category => (
              <div key={category} className="space-y-1">
                <div className="px-2 py-1 text-[10px] font-extrabold uppercase tracking-wider text-[var(--color-muted)] flex items-center justify-between">
                  <span>{category}</span>
                  <span className="text-[9px] bg-black/5 dark:bg-white/5 px-1.5 py-0.5 rounded">
                    {groupedDocs[category].length}
                  </span>
                </div>

                {groupedDocs[category].map(doc => {
                  const isSelected = selectedId === doc.id;
                  return (
                    <div
                      key={doc.id}
                      onClick={() => setSelectedId(doc.id)}
                      className={`p-2.5 rounded-xl cursor-pointer transition-all duration-200 border flex items-start gap-2.5 ${
                        isSelected
                          ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)]/30 text-[var(--color-primary)] shadow-sm'
                          : 'bg-[var(--color-card)] border-transparent hover:border-[var(--color-border)] hover:bg-[var(--color-card)]/80 text-[var(--color-text)]'
                      }`}
                    >
                      <span className="text-lg shrink-0 mt-0.5">{doc.icon || '📄'}</span>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-1 mb-0.5">
                          <span className="text-[10px] font-mono font-bold px-1.5 py-0.2 rounded bg-black/5 dark:bg-white/10 text-[var(--color-muted)]">
                            {doc.code}
                          </span>
                          {doc.badge && (
                            <span className="text-[9px] font-semibold text-[var(--color-primary)] truncate max-w-[100px]">
                              {doc.badge}
                            </span>
                          )}
                        </div>
                        <p className={`text-xs font-bold leading-snug line-clamp-2 ${isSelected ? 'text-[var(--color-primary)]' : 'text-[var(--color-text)]'}`}>
                          {doc.title}
                        </p>
                      </div>
                    </div>
                  );
                })}
              </div>
            ))}

            {filteredDocs.length === 0 && (
              <div className="text-center py-8 text-xs text-[var(--color-muted)]">
                Pencarian tidak menemukan dokumen.
              </div>
            )}
          </div>
        </aside>

        {/* KOLOM KANAN: DOKUMEN READER VIEWER */}
        <main
          ref={readerRef}
          className="flex-1 min-h-0 overflow-y-auto bg-[var(--color-card)] p-6 md:p-10 custom-scrollbar print:p-0 print:overflow-visible"
        >
          {loading ? (
            <div className="h-full flex flex-col items-center justify-center text-[var(--color-muted)] space-y-3">
              <div className="w-8 h-8 border-3 border-[var(--color-border)] border-t-[var(--color-primary)] rounded-full animate-spin"></div>
              <p className="text-xs font-medium">Memuat isi dokumen...</p>
            </div>
          ) : currentDoc ? (
            <article className="max-w-4xl mx-auto space-y-6">
              
              {/* Document Banner */}
              <div className="p-5 rounded-2xl bg-[var(--color-bg)] border border-[var(--color-border)] shadow-sm flex items-start justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-[var(--color-primary)] text-white">
                      {currentDoc.code || 'DOC'}
                    </span>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                      SOP Resmi Terverifikasi
                    </span>
                    <span className="text-xs text-[var(--color-muted)]">
                      Studi Kasus: PT Bangun Prima Mandiri
                    </span>
                  </div>
                  <h1 className="text-xl md:text-2xl font-black text-[var(--color-text)] tracking-tight">
                    {currentDoc.title}
                  </h1>
                  {currentDoc.subtitle && (
                    <p className="text-xs md:text-sm text-[var(--color-muted)] leading-relaxed">
                      {currentDoc.subtitle}
                    </p>
                  )}
                </div>

                <div className="text-4xl opacity-20 shrink-0 select-none">
                  {currentDoc.icon || '📖'}
                </div>
              </div>

              {/* Rendered Document Body */}
              <div className="prose prose-sm dark:prose-invert max-w-none text-[var(--color-text)]">
                {renderSimpleMarkdown(currentDoc.content)}
              </div>

              {/* Bottom Navigation: Prev / Next Chapter */}
              <div className="pt-8 border-t border-[var(--color-border)] grid grid-cols-1 md:grid-cols-2 gap-4 print:hidden">
                {prevDoc ? (
                  <button
                    onClick={() => setSelectedId(prevDoc.id)}
                    className="p-3.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] hover:bg-[var(--color-bg-hover)] text-left transition-all group flex items-center gap-3"
                  >
                    <span className="text-xl group-hover:-translate-x-1 transition-transform">←</span>
                    <div className="min-w-0">
                      <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase block">Bab Sebelumnya</span>
                      <span className="text-xs font-bold text-[var(--color-text)] truncate block">{prevDoc.title}</span>
                    </div>
                  </button>
                ) : <div />}

                {nextDoc && (
                  <button
                    onClick={() => setSelectedId(nextDoc.id)}
                    className="p-3.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] hover:bg-[var(--color-bg-hover)] text-right transition-all group flex items-center justify-end gap-3 md:col-start-2"
                  >
                    <div className="min-w-0">
                      <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase block">Bab Selanjutnya</span>
                      <span className="text-xs font-bold text-[var(--color-text)] truncate block">{nextDoc.title}</span>
                    </div>
                    <span className="text-xl group-hover:translate-x-1 transition-transform">→</span>
                  </button>
                )}
              </div>

            </article>
          ) : (
            <div className="text-center py-20 text-sm text-[var(--color-muted)]">
              Pilih salah satu bab di sebelah kiri untuk membaca panduan.
            </div>
          )}
        </main>

      </div>
    </div>
  );
}
