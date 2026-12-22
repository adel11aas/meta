"use client";

import { useState } from "react";
import { useAdminAuth } from "@/components/AdminAuth";
import { Shield } from "lucide-react";

export default function AdminLoginPage() {
  const { login } = useAdminAuth();
  const [email, setEmail] = useState("admin@adel.com");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true); setError(null);
    try {
      await login(email, password);
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-[#0a0a0b]">
      <div className="w-full max-w-md panel p-8">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-11 w-11 rounded bg-red flex items-center justify-center shadow-glow"><Shield className="h-6 w-6 text-white" /></div>
          <div>
            <div className="font-display text-2xl font-bold tracking-wider">ADEL ADMIN</div>
            <div className="text-xs tracking-[0.2em] text-red">CONTROL CENTER ACCESS</div>
          </div>
        </div>
        <p className="text-gray-400 text-sm mb-6">Sign in to manage weapons, meta, players, news, and platform operations.</p>
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div>
            <label className="label">Password</label>
            <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>
          {error && <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded p-3">{error}</div>}
          <button className="btn-primary w-full justify-center" disabled={loading}>{loading ? "Signing in..." : "Sign In"}</button>
        </form>
        <p className="text-xs text-gray-500 mt-6">Default dev credentials are seeded from environment variables (`SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD`).</p>
      </div>
    </div>
  );
}
