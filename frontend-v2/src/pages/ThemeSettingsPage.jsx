import { useState, useRef, useEffect } from 'react';
import { HexColorPicker } from "react-colorful";
import { Card, Button } from '../components/ui';

const PopoverPicker = ({ color, onChange, previewType, globalTheme }) => {
  const [isOpen, toggle] = useState(false);
  const popover = useRef();

  const close = (e) => {
    if (popover.current && !popover.current.contains(e.target)) {
      toggle(false);
    }
  };

  useEffect(() => {
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  let triggerStyle = { backgroundColor: color };
  let triggerContent = null;
  let triggerClass = "w-10 h-10 rounded shadow-sm border border-[var(--color-border)] cursor-pointer";

  if (previewType === 'text') {
    triggerStyle = { backgroundColor: globalTheme['--color-bg'], color: color };
    triggerContent = "Aa";
    triggerClass += " flex items-center justify-center font-bold text-sm";
  } else if (previewType === 'bg') {
    triggerStyle = { backgroundColor: color, color: globalTheme['--color-text'] };
    triggerContent = "Aa";
    triggerClass += " flex items-center justify-center font-bold text-sm";
  } else if (previewType === 'card') {
    triggerStyle = { backgroundColor: color, color: globalTheme['--color-text'] };
    triggerContent = "Aa";
    triggerClass += " flex items-center justify-center font-bold text-sm";
  }

  return (
    <div className="relative">
      <div
        className={triggerClass}
        style={triggerStyle}
        onClick={() => toggle(!isOpen)}
      >
        {triggerContent}
      </div>

      {isOpen && (
        <div className="absolute top-12 right-0 z-50 shadow-lg rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] p-2" ref={popover}>
          <HexColorPicker color={color} onChange={onChange} />
        </div>
      )}
    </div>
  );
};
import { useTheme } from '../context/ThemeContext';
import { useToast } from '../context/ToastContext';

const ColorPickerRow = ({ label, variable, desc, theme, defaultTheme, updateTheme, previewType }) => {
  const activeColor = theme[variable] || defaultTheme[variable];
  const globalTheme = { ...defaultTheme, ...theme };
  
  return (
    <div className="flex items-center justify-between py-3 border-b border-[var(--color-border)] last:border-0">
      <div>
        <h3 className="font-medium">{label}</h3>
        <p className="text-sm text-[var(--color-muted)]">{desc}</p>
      </div>
      <div className="flex items-center gap-3">
        <div className="text-xs font-mono text-[var(--color-muted)] bg-[var(--color-bg)] px-2 py-1 rounded">
          {activeColor}
        </div>
        <PopoverPicker 
          color={activeColor} 
          onChange={(newColor) => updateTheme(variable, newColor)} 
          previewType={previewType}
          globalTheme={globalTheme}
        />
      </div>
    </div>
  );
};

export default function ThemeSettingsPage() {
  const { theme, updateTheme, applyPreset, resetTheme, saveThemeToBackend, saveCustomPreset, revertTheme, defaultTheme, presets } = useTheme();
  const { toast } = useToast();
  const [selectedPreset, setSelectedPreset] = useState("");
  const [saving, setSaving] = useState(false);

  const handleReset = () => {
    if (window.confirm('Kembalikan warna tema ke pengaturan standar "Classic (Bawaan Pabrik)"?')) {
      resetTheme();
      setSelectedPreset("");
      toast('Tema dikembalikan ke default', 'success');
    }
  };

  const handlePresetChange = (e) => {
    const key = e.target.value;
    setSelectedPreset(key);
    if (key) {
      applyPreset(key);
      toast(`Tema diubah ke ${presets[key].name} (Belum disimpan global)`, 'info');
    }
  };

  const handleSave = async () => {
    setSaving(true);
    const success = await saveThemeToBackend();
    setSaving(false);
    if (success) {
      toast('Tema berhasil diterapkan secara global', 'success');
    } else {
      toast('Gagal menerapkan tema global', 'error');
    }
  };

  const handleSaveCustom = async (presetKey) => {
    const presetName = presets[presetKey]?.name || presetKey;
    if (window.confirm(`Simpan kombinasi warna saat ini ke slot "${presetName}"?`)) {
      setSaving(true);
      const success = await saveCustomPreset(presetKey);
      setSaving(false);
      if (success) {
        toast(`Tema berhasil disimpan ke slot ${presetName}`, 'success');
        setSelectedPreset(presetKey);
      } else {
        toast('Gagal menyimpan tema kustom', 'error');
      }
    }
  };

  const handleCancel = () => {
    if (window.confirm('Batalkan semua perubahan warna dan kembalikan ke pengaturan server terakhir?')) {
      revertTheme();
      setSelectedPreset("");
      toast('Perubahan tema dibatalkan', 'info');
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold">Pengaturan Tema UI</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">
            Sesuaikan palet warna secara visual. Anda bisa bereksperimen, klik <b>Terapkan Global</b> untuk mempermanenkan.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select 
            value={selectedPreset} 
            onChange={handlePresetChange}
            className="p-2 border border-[var(--color-border)] rounded bg-[var(--color-card)] text-[var(--color-text)] outline-none cursor-pointer"
          >
            <option value="" disabled>Pilih Preset...</option>
            {Object.entries(presets || {}).map(([k, v]) => (
              <option key={k} value={k}>{v.name}</option>
            ))}
          </select>
          <Button variant="secondary" onClick={handleReset} title="Kembalikan ke standar bawaan pabrik">
            Reset
          </Button>
          <Button variant="danger" onClick={handleCancel} title="Batalkan perubahan yang belum disimpan" disabled={saving}>
            Batal
          </Button>
          <Button variant="primary" onClick={handleSave} title="Terapkan ke seluruh pengguna (Global)" disabled={saving} loading={saving}>
            Terapkan Global
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card padding="md" title="Struktur Latar & Teks">
          <div className="space-y-1">
            <ColorPickerRow 
              label="Warna Latar (Background)" 
              desc="Latar belakang halaman utama aplikasi." 
              variable="--color-bg" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="bg"
            />
            <ColorPickerRow 
              label="Warna Komponen (Card)" 
              desc="Latar belakang tabel dan kotak form." 
              variable="--color-card" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="card"
            />
            <ColorPickerRow 
              label="Warna Teks Utama" 
              desc="Warna untuk judul dan tulisan dominan." 
              variable="--color-text" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="text"
            />
            <ColorPickerRow 
              label="Warna Teks Redup" 
              desc="Tulisan keterangan atau tabel header." 
              variable="--color-muted" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="text"
            />
          </div>
        </Card>

        <Card padding="md" title="Warna Aksen & Tombol">
          <div className="space-y-1">
            <ColorPickerRow 
              label="Aksen Utama (Primary)" 
              desc="Tombol utama, sidebar aktif, dan link." 
              variable="--color-primary" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="accent"
            />
            <ColorPickerRow 
              label="Aksen Sukses (Green)" 
              desc="Indikator saldo positif, toast sukses." 
              variable="--color-green" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="accent"
            />
            <ColorPickerRow 
              label="Aksen Peringatan (Amber)" 
              desc="Indikator hutang, peringatan sistem." 
              variable="--color-amber" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="accent"
            />
            <ColorPickerRow 
              label="Aksen Gagal (Red)" 
              desc="Tombol hapus, toast error." 
              variable="--color-red" 
              theme={theme} defaultTheme={defaultTheme} updateTheme={updateTheme}
              previewType="accent"
            />
          </div>
        </Card>
      </div>

      <Card padding="md" title="Simpan Preset Kustom">
        <div className="flex flex-col md:flex-row gap-4 items-center justify-between">
           <p className="text-sm text-[var(--color-muted)]">Anda dapat menyimpan racikan warna saat ini ke dalam slot kustom agar bisa digunakan kembali nanti oleh Anda atau rekan kerja lainnya tanpa menimpa tema global secara langsung.</p>
           <div className="flex gap-2 shrink-0">
             <Button variant="secondary" onClick={() => handleSaveCustom('custom1')} disabled={saving}>Timpa ke Custom 1</Button>
             <Button variant="secondary" onClick={() => handleSaveCustom('custom2')} disabled={saving}>Timpa ke Custom 2</Button>
           </div>
        </div>
      </Card>

      {/* Preview Section */}
      <Card padding="md" title="Pratinjau Elemen">
        <div className="flex flex-col md:flex-row gap-6 mt-2">
          <div className="space-y-4 flex-1">
            <h4 className="font-semibold text-[var(--color-text)]">Contoh Tombol</h4>
            <div className="flex flex-wrap gap-2">
              <Button>Tombol Primary</Button>
              <Button variant="secondary">Tombol Secondary</Button>
              <Button variant="danger">Tombol Danger</Button>
            </div>
          </div>
          
          <div className="space-y-4 flex-1">
            <h4 className="font-semibold text-[var(--color-text)]">Contoh Tabel</h4>
            <div className="border border-[var(--color-border)] rounded overflow-hidden">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] border-b border-[var(--color-border)]">
                  <tr>
                    <th className="text-left p-2 text-[var(--color-muted)] font-medium">Header 1</th>
                    <th className="text-left p-2 text-[var(--color-muted)] font-medium">Header 2</th>
                  </tr>
                </thead>
                <tbody className="bg-[var(--color-card)]">
                  <tr>
                    <td className="p-2 border-b border-[var(--color-border)] text-[var(--color-primary)] font-medium">Link Aktif</td>
                    <td className="p-2 border-b border-[var(--color-border)] text-[var(--color-green)]">Nilai Positif</td>
                  </tr>
                  <tr>
                    <td className="p-2">Data Biasa</td>
                    <td className="p-2 text-[var(--color-amber)]">Nilai Negatif</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </Card>

    </div>
  );
}
