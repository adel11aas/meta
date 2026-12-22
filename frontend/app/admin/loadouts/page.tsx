"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminLoadoutsPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [weapons, setWeapons] = useState<any[]>([]);
  const [form, setForm] = useState<any>({ name:"", slug:"", weapon_id:"", description:"", playstyle:"", is_featured:false, rank_position:0, perks:"", equipment:"", status:"draft" });
  const [error, setError] = useState<string|null>(null);

  async function load(){ try{ const [l,w]=await Promise.all([apiFetch("/admin/loadouts?page_size=100"), apiFetch("/admin/weapons?page_size=200&include_archived=false")]); setItems(l.items||[]); setWeapons(w.items||[]);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);

  async function save(e: React.FormEvent){ e.preventDefault(); try {
    const payload = { ...form, rank_position:Number(form.rank_position)||0, perks: form.perks ? form.perks.split(",").map((s:string)=>s.trim()).filter(Boolean):[], equipment: form.equipment ? form.equipment.split(",").map((s:string)=>s.trim()).filter(Boolean):[], attachments: [] };
    await apiFetch("/admin/loadouts", { method:"POST", json: payload, csrf });
    setForm({ ...form, name:"", slug:"", description:"" }); load();
  } catch(e:any){ setError(e.message);} }
  async function remove(id:string){ if(!confirm("Delete loadout?")) return; try{ await apiFetch(`/admin/loadouts/${id}`,{method:"DELETE", csrf}); load(); } catch(e:any){ alert(e.message);} }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Builds</p><h1 className="font-display text-3xl font-bold">Loadouts</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Create Loadout</h2>
        <form onSubmit={save} className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div><label className="label">Name *</label><input className="input" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} required /></div>
          <div><label className="label">Weapon *</label><select className="input" value={form.weapon_id} onChange={e=>setForm({...form,weapon_id:e.target.value})} required><option value="">Select weapon</option>{weapons.map((w:any)=><option key={w.id} value={w.id}>{w.name}</option>)}</select></div>
          <div><label className="label">Status</label><select className="input" value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option value="draft">Draft</option><option value="published">Published</option></select></div>
          <div><label className="label">Playstyle</label><input className="input" value={form.playstyle} onChange={e=>setForm({...form,playstyle:e.target.value})} placeholder="e.g. Aggressive / Ranked" /></div>
          <div><label className="label">Perks (comma separated)</label><input className="input" value={form.perks} onChange={e=>setForm({...form,perks:e.target.value})} /></div>
          <div><label className="label">Equipment (comma separated)</label><input className="input" value={form.equipment} onChange={e=>setForm({...form,equipment:e.target.value})} /></div>
          <div className="md:col-span-2 lg:col-span-3"><label className="label">Description</label><textarea className="input" value={form.description} onChange={e=>setForm({...form,description:e.target.value})} /></div>
          <div className="md:col-span-2 lg:col-span-3"><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.is_featured} onChange={e=>setForm({...form,is_featured:e.target.checked})} /> Featured loadout</label></div>
          <div className="md:col-span-2 lg:col-span-3"><button className="btn-primary" type="submit">Create Loadout</button></div>
        </form>
        <p className="text-xs text-gray-500 mt-3">Tip: create weapon-attachment compatibility in the Attachments module, then extend this form to select attachments per slot (API supports it).</p>
      </div>
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Name</th><th>Weapon</th><th>Status</th><th>Updated</th><th>Actions</th></tr></thead><tbody>
          {items.map((l:any)=>(<tr key={l.id}><td className="text-white font-medium">{l.name}<div className="text-xs text-gray-500">{l.share_code}</div></td><td className="text-gray-300">{l.weapon||"—"}</td><td><span className={l.status==="published"?"badge-green":"badge-gray"}>{l.status}</span></td><td className="text-xs text-gray-400">{formatDate(l.updated_at)}</td><td><button className="btn-ghost text-red-400" onClick={()=>remove(l.id)}>Delete</button></td></tr>))}
          {items.length===0 && <tr><td colSpan={5} className="text-gray-500 py-6 text-center">No loadouts found.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
