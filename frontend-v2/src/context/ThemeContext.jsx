import { createContext, useContext, useEffect, useState } from 'react';
import { THEME_PRESETS } from '../data/themePresets';

const ThemeContext = createContext();

// Default fallback is the first preset
const fallbackTheme = THEME_PRESETS["peron"].colors;

export const ThemeProvider = ({ children }) => {
  const [theme, setThemeState] = useState(() => {
    const saved = localStorage.getItem('coffeeco-theme');
    return saved ? JSON.parse(saved) : fallbackTheme;
  });
  
  const [customPresets, setCustomPresets] = useState({
    custom1: null,
    custom2: null
  });

  // Fetch UI settings from global backend on boot
  const loadThemeFromBackend = () => {
    fetch('/api/settings/ui')
      .then(res => res.json())
      .then(data => {
        if (data) {
          if (data.theme) {
            setThemeState(data.theme);
            localStorage.setItem('coffeeco-theme', JSON.stringify(data.theme));
          }
          setCustomPresets({
            custom1: data.custom1 || null,
            custom2: data.custom2 || null
          });
        }
      })
      .catch(err => console.error("Gagal memuat setting UI global dari backend", err));
  };

  useEffect(() => {
    loadThemeFromBackend();
  }, []);

  useEffect(() => {
    // Terapkan ke root CSS variabel (Live Preview)
    const root = document.documentElement;
    Object.keys(theme).forEach(key => {
      root.style.setProperty(key, theme[key]);
    });
    // Simpan ke localStorage sementara untuk sesi ini
    localStorage.setItem('coffeeco-theme', JSON.stringify(theme));
  }, [theme]);

  const saveThemeToBackend = async () => {
    try {
      const res = await fetch('/api/settings/ui', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ theme })
      });
      if (!res.ok) throw new Error("API Error");
      return true;
    } catch (err) {
      console.error("Gagal sinkronisasi UI settings ke backend", err);
      return false;
    }
  };

  const saveCustomPreset = async (presetKey) => {
    try {
      const payload = {};
      payload[presetKey] = theme; // Save current theme into the specific slot
      const res = await fetch('/api/settings/ui', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (!res.ok) throw new Error("API Error");
      
      // Update local state so it appears immediately
      setCustomPresets(prev => ({ ...prev, [presetKey]: theme }));
      return true;
    } catch (err) {
      console.error("Gagal menyimpan custom preset", err);
      return false;
    }
  };

  const revertTheme = () => {
    loadThemeFromBackend(); // Timpa kembali dengan versi server
  };

  const updateTheme = (key, value) => {
    setThemeState(prev => ({ ...prev, [key]: value }));
  };

  // Build the dynamic presets object combining static and custom
  const activePresets = { ...THEME_PRESETS };
  if (customPresets.custom1) {
    activePresets.custom1 = { ...activePresets.custom1, colors: customPresets.custom1 };
  }
  if (customPresets.custom2) {
    activePresets.custom2 = { ...activePresets.custom2, colors: customPresets.custom2 };
  }

  const applyPreset = (presetKey) => {
    if (activePresets[presetKey] && activePresets[presetKey].colors) {
      setThemeState(activePresets[presetKey].colors);
    }
  };

  const resetTheme = () => {
    setThemeState(fallbackTheme);
    localStorage.removeItem('coffeeco-theme');
    
    // Bersihkan inline style dari document agar default dari index.css berjalan
    const root = document.documentElement;
    Object.keys(fallbackTheme).forEach(key => {
      root.style.removeProperty(key);
    });
  };

  return (
    <ThemeContext.Provider value={{ 
      theme, 
      updateTheme, 
      applyPreset, 
      resetTheme, 
      saveThemeToBackend,
      saveCustomPreset,
      revertTheme,
      defaultTheme: fallbackTheme, 
      presets: activePresets 
    }}>
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = () => useContext(ThemeContext);
