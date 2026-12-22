"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

const empty = { weapon_id:"", damage:"", fire_rate_rpm:"", bullet_velocity_mps:"", ads_time_ms:"", reload_time_s:"", sprint_to_fire_ms:"", magazine_size:"", recoil_pattern:"", recoil_control:"", headshot_multiplier:"", mobility:"", source:"manual", verified:false, is_current:true, ttk_notes:"" };

export default function AdminStatsPage() {
  const { csrf } = useAdminAuth();
  const [weapons, setWeapons] = useState<any[]>([]);
  const [items, setItems] = useState<any[]>([]);
  const [form, setForm] = useState<any>(empty);
  const [filterWeapon, setFilterWeapon] = useState("");
  const [error, setError] = useState<string|null>(null);

  async function load(weaponId?: string) {
    try {
      const w = await apiFetch("/admin/weapons?page_size=200&include_archived=false");
      setWeapons(w.items || []);
      const qs = weaponId ? `?weapon_id=${encodeURIComponent(weaponId)}` : "";
      const s = await apiFetch(`/admin/stats${qs}`);
      setItems(s || []);
    } catch (e:any) { setError(e.message); }
  }
  useEffect(()=>{ load(); },[]);

  async function save(e: React.FormEvent) {
    e.preventDefault(); setError(null);
    try {
      const payload: any = { ...form, weapon_id: form.weapon_id };
      const num = (v:any) => (v === "" || v === null || v === undefined ? null : Number(v));
      payload.damage = num(form.damage); payload.fire_rate_rpm = num(form.fire_rate_rpm); payload.bullet_velocity_mps = num(form.bullet_velocity_mps);
      payload.ads_time_ms = num(form.ads_time_ms); payload.reload_time_s = num(form.reload_time_s); payload.sprint_to_fire_ms = num(form.sprint_to_fire_ms);
      payload.magazine_size = num(form.magazine_size); payload.recoil_control = num(form.recoil_control); payload.headshot_multiplier = num(form.headshot_multiplier); payload.mobility = num(form.mobility);
      await apiFetch("/admin/stats", { method:"POST", json: payload, csrf });
      setForm({ ...empty, weapon_id: form.weapon_id });
      await load(filterWeapon || form.weapon_id);
    } catch (e:any) { setError(e.message); }
  }

  async function remove(id:string) { if(!confirm("Delete this stat record?")) return; try { await apiFetch(`/admin/stats/${id}`, { method:"DELETE", csrf }); load(filterWeapon); } catch(e:any){ alert(e.message);} }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Weapon Intelligence</p>
        <h1 className="font-display text-3xl font-bold">Weapon Statistics</h1>
        <p className="text-gray-400 mt-1">Versioned stat records. Creating a new "current" record preserves previous history.</p>
      </div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Add Stat Record</h2>
        <form onSubmit={save} className="grid md:grid-cols-3 lg:grid-cols-4 gap-4">
          <div className="md:col-span-2"><label className="label">Weapon *</label><select className="input" value={form.weapon_id} onChange={e=>setForm({...form,weapon_id:e.target.value})} required><option value="">Select weapon</option>{weapons.map((w:any)=><option key={w.id} value={w.id}>{w.name}</option>)}</select></div>
          <div><label className="label">Damage</label><input className="input" type="number" step="0.1" value={form.damage} onChange={e=>setForm({...form,damage:e.target.value})} /></div>
          <div><label className="label">Fire Rate (RPM)</label><input className="input" type="number" step="0.1" value={form.fire_rate_rpm} onChange={e=>setForm({...form,fire_rate_rpm:e.target.value})} /></div>
          <div><label className="label">Bullet Velocity (m/s)</label><input className="input" type="number" step="0.1" value={form.bullet_velocity_mps} onChange={e=>setForm({...form,bullet_velocity_mps:e.target.value})} /></div>
          <div><label className="label">ADS (ms)</label><input className="input" type="number" step="0.1" value={form.ads_time_ms} onChange={e=>setForm({...form,ads_time_ms:e.target.value})} /></div>
          <div><label className="label">Reload (s)</label><input className="input" type="number" step="0.01" value={form.reload_time_s} onChange={e=>setForm({...form,reload_time_s:e.target.value})} /></div>
          <div><label className="label">Sprint to Fire (ms)</label><input className="input" type="number" step="0.1" value={form.sprint_to_fire_ms} onChange={e=>setForm({...form,sprint_to_fire_ms:e.target.value})} /></div>
          <div><label className="label">Magazine Size</label><input className="input" type="number" value={form.magazine_size} onChange={e=>setForm({...form,magazine_size:e.target.value})} /></div>
          <div><label className="label">Recoil Pattern</label><input className="input" value={form.recoil_pattern} onChange={e=>setForm({...form,recoil_pattern:e.target.value})} /></div>
          <div><label className="label">Source</label><input className="input" value={form.source} onChange={e=>setForm({...form,source:e.target.value})} /></div>
          <div className="flex items-end gap-4">
            <label className="flex items-center gap-2 text-sm pb-2"><input type="checkbox" checked={form.verified} onChange={e=>setForm({...form,verified:e.target.checked})} /> Verified</label>
            <label className="flex items-center gap-2 text-sm pb-2"><input type="checkbox" checked={form.is_current} onChange={e=>setForm({...form,is_current:e.target.checked})} /> Current</label>
          </div>
          <div className="md:col-span-3 lg:col-span-4"><label className="label">TTK / Notes</label><input className="input" value={form.ttk_notes} onChange={e=>setForm({...form,ttk_notes:e.target.value})} placeholder="Document assumptions if TTK is provided" /></div>
          <div className="md:col-span-3 lg:col-span-4"><button className="btn-primary" type="submit">Save Stat Record</button></div>
        </form>
      </div>

      <div className="panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h2 className="font-display text-xl font-bold">Stat Records</h2>
          <div className="flex gap-2">
            <select className="input w-64" value={filterWeapon} onChange={e=>{setFilterWeapon(e.target.value); load(e.target.value);}}>
              <option value="">All weapons</option>
              {weapons.map((w:any)=><option key={w.id} value={w.id}>{w.name}</option>)}
            </select>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="table">
            <thead><tr><th>Weapon</th><th>DMG</th><th>RPM</th><th>ADS</th><th>Mag</th><th>Current</th><th>Source</th><th>Effective</th><th></th></tr></thead>
            <tbody>
              {items.map((s:any)=>(
                <tr key={s.id}>
                  <td className="text-white font-medium">{s.weapon_name || "—"}</td>
                  <td>{s.damage ?? "—"}</td>
                  <td>{s.fire_rate_rpm ?? "—"}</td>
                  <td>{s.ads_time_ms ?? "—"}</td>
                  <td>{s.magazine_size ?? "—"}</td>
                  <td>{s.is_current ? <span className="badge-green">current</span> : <span className="badge-gray">history</span>}</td>
                  <td className="text-xs text-gray-400">{s.source}{s.verified ? " ✓" : ""}</td>
                  <td className="text-xs text-gray-400">{formatDate(s.effective_date)}</td>
                  <td><button className="btn-ghost text-red-400" onClick={()=>remove(s.id)}>Delete</button></td>
                </tr>
              ))}
              {items.length===0 && <tr><td colSpan={9} className="text-gray-500 py-6 text-center">No stat records.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
