import { useCallback, useState } from 'react';

type ThemeMode = 'light' | 'dark';

const STORAGE_KEY = 'ecu-config-theme';

const getSystemTheme = (): ThemeMode =>
  window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';

const getStoredTheme = (): ThemeMode | null => {
  const stored = localStorage.getItem(STORAGE_KEY);
  return stored === 'light' || stored === 'dark' ? stored : null;
};

export const useTheme = () => {
  const [theme, setTheme] = useState<ThemeMode>(() => getStoredTheme() || getSystemTheme());

  const toggleTheme = useCallback(() => {
    setTheme(prev => {
      const next: ThemeMode = prev === 'dark' ? 'light' : 'dark';
      localStorage.setItem(STORAGE_KEY, next);
      document.documentElement.setAttribute('data-theme', next);
      return next;
    });
  }, []);

  return { theme, toggleTheme };
};
