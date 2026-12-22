"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";

type User = any;
type AuthCtx = {
  user: User | null;
  csrf: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  hasPerm: (perm: string) => boolean;
};

const Ctx = createContext<AuthCtx | null>(null);

export function useAdminAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAdminAuth must be used within AdminAuthProvider");
  return v;
}

export function AdminAuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [csrf, setCsrf] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();
  const pathname = usePathname();

  async function refresh() {
    try {
      const data = await apiFetch("/auth/me");
      setUser(data.user);
      setCsrf(data.csrf_token);
    } catch {
      setUser(null);
      setCsrf(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { refresh(); }, []);

  useEffect(() => {
    if (!loading && !user && pathname !== "/admin/login") {
      router.replace("/admin/login");
    }
  }, [loading, user, pathname, router]);

  async function login(email: string, password: string) {
    const data = await apiFetch("/auth/login", { method: "POST", json: { email, password } });
    setUser(data.user);
    setCsrf(data.csrf_token);
    router.push("/admin");
  }

  async function logout() {
    try { await apiFetch("/auth/logout", { method: "POST", csrf }); } catch {}
    setUser(null);
    setCsrf(null);
    router.push("/admin/login");
  }

  function hasPerm(perm: string) {
    if (!user) return false;
    const perms: string[] = user.permissions || [];
    return perms.includes("*") || perms.includes(perm);
  }

  return <Ctx.Provider value={{ user, csrf, loading, login, logout, refresh, hasPerm }}>{children}</Ctx.Provider>;
}
