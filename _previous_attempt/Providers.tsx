"use client";

import { AuthProvider } from "@/lib/auth-context";
import { SeniorProvider } from "@/lib/senior-context";

export default function Providers({ children }: { children: React.ReactNode }) {
  return (
    <SeniorProvider>
      <AuthProvider>{children}</AuthProvider>
    </SeniorProvider>
  );
}
