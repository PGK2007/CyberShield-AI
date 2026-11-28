"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

interface SeniorState {
  senior: boolean;
  toggle: () => void;
}

const SeniorContext = createContext<SeniorState>({ senior: false, toggle: () => undefined });
const KEY = "cs_senior_mode";

export function SeniorProvider({ children }: { children: React.ReactNode }) {
  const [senior, setSenior] = useState(false);

  useEffect(() => {
    try {
      setSenior(localStorage.getItem(KEY) === "1");
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("senior", senior);
  }, [senior]);

  const toggle = useCallback(() => {
    setSenior((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(KEY, next ? "1" : "0");
      } catch {
        /* ignore */
      }
      return next;
    });
  }, []);

  const value = useMemo(() => ({ senior, toggle }), [senior, toggle]);
  return <SeniorContext.Provider value={value}>{children}</SeniorContext.Provider>;
}

export const useSenior = () => useContext(SeniorContext);
