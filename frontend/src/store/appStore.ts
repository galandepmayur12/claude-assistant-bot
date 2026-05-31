import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
}

interface AppState {
  token: string | null;
  user: User | null;
  theme: "light" | "dark";
  setupComplete: boolean | null;
  setAuth: (token: string, user: User) => void;
  clearAuth: () => void;
  setTheme: (theme: "light" | "dark") => void;
  toggleTheme: () => void;
  setSetupComplete: (v: boolean) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      token: null,
      user: null,
      theme: "dark",
      setupComplete: null,
      setAuth: (token, user) => set({ token, user }),
      clearAuth: () => set({ token: null, user: null }),
      setTheme: (theme) => {
        document.documentElement.classList.toggle("dark", theme === "dark");
        set({ theme });
      },
      toggleTheme: () => {
        const next = get().theme === "dark" ? "light" : "dark";
        get().setTheme(next);
      },
      setSetupComplete: (v) => set({ setupComplete: v }),
    }),
    { name: "claude-assistant-store" }
  )
);
