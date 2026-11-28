"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { api, tokenStore } from "./api";
import type { User } from "./types";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
  senior: boolean;
  toggleSenior: () => void;
}

const Ctx = createContext<AuthCtx | null>(null);
const SENIOR_KEY = "cybershield_senior";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [senior, setSenior] = useState(false);

  useEffect(() => {
    try { setSenior(window.localStorage.getItem(SENIOR_KEY) === "1"); } catch { /* ignore */ }
    if (!tokenStore.get()) { setLoading(false); return; }
    api.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    document.documentElement.dataset.senior = senior ? "true" : "false";
  }, [senior]);

  const toggleSenior = useCallback(() => {
    setSenior((s) => {
      try { window.localStorage.setItem(SENIOR_KEY, s ? "0" : "1"); } catch { /* ignore */ }
      return !s;
    });
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const t = await api.login(email, password);
    tokenStore.set(t.access_token);
    setUser(t.user);
  }, []);
  const register = useCallback(async (email: string, password: string, name: string) => {
    const t = await api.register(email, password, name);
    tokenStore.set(t.access_token);
    setUser(t.user);
  }, []);
  const logout = useCallback(() => { tokenStore.clear(); setUser(null); }, []);

  const value = useMemo(() => ({ user, loading, login, register, logout, senior, toggleSenior }),
    [user, loading, login, register, logout, senior, toggleSenior]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth must be used inside AuthProvider");
  return c;
}

/** Redirect to /login when signed out. Returns the user once available. */
export function useRequireAuth(): { user: User | null; loading: boolean } {
  const { user, loading } = useAuth();
  const router = useRouter();
  useEffect(() => { if (!loading && !user) router.replace("/login"); }, [loading, user, router]);
  return { user, loading };
}
