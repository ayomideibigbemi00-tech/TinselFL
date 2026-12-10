import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

/** The colours the app is drawn in. */
export type Theme = "light" | "dark";

/**
 * Light or dark follows the device's own setting until the learner presses
 * the toggle. Their choice is then saved on this device. Pressing it back to
 * whatever the device uses forgets the choice, so the app follows the device
 * again (no separate "automatic" option to find).
 *
 * index.html runs the same check before the page draws, so there is no flash
 * of the wrong colours. Keep THEME_KEY in step with it.
 */
export const THEME_KEY = "tinsel.theme";

const DARK_QUERY = "(prefers-color-scheme: dark)";

/** The browser-bar colour on phones, per theme (the page background). */
const BAR_COLOUR: Record<Theme, string> = { light: "#0B1F4D", dark: "#0A1228" };

export function deviceTheme(): Theme {
  try {
    return window.matchMedia(DARK_QUERY).matches ? "dark" : "light";
  } catch {
    return "light";
  }
}

/** The learner's saved choice on this device, or null to follow the device. */
export function readSavedTheme(): Theme | null {
  try {
    const value = localStorage.getItem(THEME_KEY);
    return value === "light" || value === "dark" ? value : null;
  } catch {
    return null;
  }
}

function saveTheme(choice: Theme | null): void {
  try {
    if (choice) {
      localStorage.setItem(THEME_KEY, choice);
    } else {
      localStorage.removeItem(THEME_KEY);
    }
  } catch {
    // Storage can be blocked (private browsing); the choice then lasts this visit.
  }
}

export function applyTheme(theme: Theme): void {
  const root = document.documentElement;
  root.dataset.theme = theme;
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute("content", BAR_COLOUR[theme]);
}

type ThemeState = {
  theme: Theme;
  /** True while the app follows the device's setting. */
  followsDevice: boolean;
  toggle: () => void;
};

const ThemeContext = createContext<ThemeState>({
  theme: "light",
  followsDevice: true,
  toggle: () => undefined,
});

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [saved, setSaved] = useState<Theme | null>(readSavedTheme);
  const [device, setDevice] = useState<Theme>(deviceTheme);
  const theme = saved ?? device;

  // Follow the device as it changes (for example, phones that go dark at night).
  useEffect(() => {
    let query: MediaQueryList;
    try {
      query = window.matchMedia(DARK_QUERY);
    } catch {
      return;
    }
    const update = () => setDevice(query.matches ? "dark" : "light");
    query.addEventListener?.("change", update);
    return () => query.removeEventListener?.("change", update);
  }, []);

  useEffect(() => applyTheme(theme), [theme]);

  const toggle = useCallback(() => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    const choice = next === device ? null : next;
    saveTheme(choice);
    setSaved(choice);
  }, [theme, device]);

  return (
    <ThemeContext.Provider value={{ theme, followsDevice: saved === null, toggle }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme(): ThemeState {
  return useContext(ThemeContext);
}
