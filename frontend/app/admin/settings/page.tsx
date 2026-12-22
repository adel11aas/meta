"use client";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminSettingsPage() {
  const { csrf, user } = useAdminAuth();
  const [settings, setSettings] = useState<any[]>([]);
  const [siteName, setSiteName] = useState("ADEL WARZONE INTELLIGENCE");
  const [tagline, setTagline] = useState("");
  const [message, setMessage] = useState<string|null>(null);
  const [error, setError] = useState<string|null>(null);

  async function load(){ try{ const d = await apiFetch("/admin/settings"); setSettings(d||[]); const name = (d||[]).find((s:any)=>s.key==="site.name"); const tag = (d||[]).find((s:any)=>s.key==="site.tagline"); if(name?.value?.value) setSiteName(name.value.value); if(tag?.value?.value) setTagline(tag.value.value);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);

  async function save(e: React.FormEvent){ e.preventDefault(); setMessage(null); setError(null); try {
    await apiFetch("/admin/settings", { method:"PUT", json:{ key:"site.name", value:{ value: siteName }, description:"Website name" }, csrf });
    await apiFetch("/admin/settings", { method:"PUT", json:{ key:"site.tagline", value:{ value: tagline }, description:"Website tagline" }, csrf });
    setMessage("Settings saved."); load();
  } catch(e:any){ setError(e.message);} }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">System</p><h1 className="font-display text-3xl font-bold">Settings</h1></div>
      {message && <div className="panel p-4 text-green-300 border-green-500/30">{message}</div>}
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5 max-w-2xl">
        <h2 className="font-display text-xl font-bold mb-4">General</h2>
        <form onSubmit={save} className="space-y-4">
          <div><label className="label">Site Name</label><input className="input" value={siteName} onChange={e=>setSiteName(e.target.value)} /></div>
          <div><label className="label">Tagline</label><input className="input" value={tagline} onChange={e=>setTagline(e.target.value)} /></div>
          <button className="btn-primary" type="submit">Save Settings</button>
        </form>
      </div>
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Current User / RBAC</h2>
        <div className="text-sm text-gray-300 space-y-2">
          <div><span className="text-gray-500">Name:</span> {user?.name}</div>
          <div><span className="text-gray-500">Email:</span> {user?.email}</div>
          <div><span className="text-gray-500">Roles:</span> {(user?.roles||[]).map((r:any)=>r.name).join(", ") || "—"}</div>
          <div><span className="text-gray-500">Permissions:</span> {(user?.permissions||[]).includes("*") ? "All (super_admin)" : `${(user?.permissions||[]).length} permissions`}</div>
        </div>
      </div>
      <div className="panel p-5 overflow-x-auto">
        <h2 className="font-display text-xl font-bold mb-4">Stored Settings</h2>
        <table className="table"><thead><tr><th>Key</th><th>Value</th><th>Updated</th></tr></thead><tbody>
          {settings.map((s:any)=>(<tr key={s.key}><td className="text-white">{s.key}</td><td className="text-gray-300 text-xs">{JSON.stringify(s.value)}</td><td className="text-xs text-gray-500">{s.updated_at}</td></tr>))}
          {settings.length===0 && <tr><td colSpan={3} className="text-gray-500 py-6 text-center">No settings stored.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
