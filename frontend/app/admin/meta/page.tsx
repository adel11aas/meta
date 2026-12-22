"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminMetaPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [weapons, setWeapons] = useState<any[]>([]);
  const [form, setForm] = useState<any>({ weapon_id:"", tier:"A", rank_position:0, meta_score:0, popularity:0, source:"manual", status:"draft", is_current:true, notes:"" });
  const [error, setError] = useState<string|null>(null);

  async function load(){
    try {
      const [m, w] = await Promise.all([apiFetch("/admin/meta"), apiFetch("/admin/weapons?page_size=200&include_archived=false")]);
      setItems(m||[]); setWeapons(w.items||[]);
    } catch(e:any){ setError(e.message); }
  }
  useEffect(()=>{ load(); },[]);

  async function save(e: React.FormEvent){
    e.preventDefault();
    try { await apiFetch("/admin/meta", { method:"POST", json:{...form, rank_position:Number(form.rank_position), meta_score:Number(form.meta_score), popularity:Number(form.popularity)}, csrf }); setForm({ ...form, notes:"" }); load(); }
    catch(e:any){ setError(e.message); }
  }
  async function publish(id:string){ try{ await apiFetch(`/admin/meta/${id}/publish`, {method:"POST", csrf}); load(); } catch(e:any){ alert(e.message);} }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Meta Control</p><h1 className="font-display text-3xl font-bold">Meta Rankings</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Create / Add Ranking Entry</h2>
        <form onSubmit={save} className="grid md:grid-cols-3 gap-4">
          <div><label className="label">Weapon *</label><select className="input" value={form.weapon_id} onChange={e=>setForm({...form,weapon_id:e.target.value})} required><option value="">Select weapon</option>{weapons.map((w:any)=><option key={w.id} value={w.id}>{w.name}</option>)}</select></div>
          <div><label className="label">Tier</label><select className="input" value={form.tier} onChange={e=>setForm({...form,tier:e.target.value})}>{["S","A","B","C","D"].map(t=><option key={t} value={t}>{t}</option>)}</select></div>
          <div><label className="label">Rank Position</label><input className="input" type="number" value={form.rank_position} onChange={e=>setForm({...form,rank_position:e.target.value})} /></div>
          <div><label className="label">Meta Score</label><input className="input" type="number" step="0.1" value={form.meta_score} onChange={e=>setForm({...form,meta_score:e.target.value})} /></div>
          <div><label className="label">Popularity</label><input className="input" type="number" step="0.1" value={form.popularity} onChange={e=>setForm({...form,popularity:e.target.value})} /></div>
          <div><label className="label">Status</label><select className="input" value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option value="draft">Draft</option><option value="published">Published</option></select></div>
          <div className="md:col-span-3"><label className="label">Notes</label><input className="input" value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})} /></div>
          <div className="md:col-span-3"><button className="btn-primary" type="submit">Save Ranking</button></div>
        </form>
      </div>
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Weapon</th><th>Tier</th><th>Rank</th><th>Score</th><th>Popularity</th><th>Status</th><th>Current</th><th>Action</th></tr></thead><tbody>
          {items.map((m:any)=>(<tr key={m.id}><td className="text-white font-medium">{m.weapon_name||m.weapon_id}</td><td className="font-display text-lg text-red font-bold">{m.tier}</td><td>{m.rank_position}</td><td>{m.meta_score}</td><td>{m.popularity}</td><td><span className={m.status==="published"?"badge-green":"badge-gray"}>{m.status}</span></td><td>{m.is_current?"Yes":"No"}</td><td>{m.status!=="published" && <button className="btn-ghost" onClick={()=>publish(m.id)}>Publish</button>}</td></tr>))}
          {items.length===0 && <tr><td colSpan={8} className="text-gray-500 py-6 text-center">No meta rankings yet.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
