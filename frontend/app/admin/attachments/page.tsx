"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

const empty = { name:"", slug:"", slot_id:"", image_url:"", description:"", unlock_requirements:"", advantages:"", disadvantages:"", status:"draft" };

export default function AdminAttachmentsPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [slots, setSlots] = useState<any[]>([]);
  const [form, setForm] = useState<any>(empty);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const [a, s] = await Promise.all([apiFetch("/admin/attachments?page_size=100&include_archived=true"), apiFetch("/admin/attachment-slots")]);
      setItems(a.items || []); setSlots(s || []);
    } catch (e:any) { setError(e.message); }
  }
  useEffect(()=>{ load(); }, []);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    try {
      const payload = { ...form, advantages: form.advantages ? form.advantages.split(",").map((s:string)=>s.trim()).filter(Boolean) : [], disadvantages: form.disadvantages ? form.disadvantages.split(",").map((s:string)=>s.trim()).filter(Boolean) : [], stat_effects: {}, compatible_weapon_ids: [] };
      if (editingId) await apiFetch(`/admin/attachments/${editingId}`, { method:"PUT", json: payload, csrf });
      else await apiFetch("/admin/attachments", { method:"POST", json: payload, csrf });
      setForm(empty); setEditingId(null); load();
    } catch (e:any) { setError(e.message); }
  }

  async function remove(id: string) { if(!confirm("Delete/archive attachment?")) return; try { await apiFetch(`/admin/attachments/${id}`, {method:"DELETE", csrf}); load(); } catch(e:any){ alert(e.message);} }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Content Management</p><h1 className="font-display text-3xl font-bold">Attachments</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">{editingId ? "Edit Attachment" : "Create Attachment"}</h2>
        <form onSubmit={save} className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div><label className="label">Name *</label><input className="input" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} required /></div>
          <div><label className="label">Slot *</label><select className="input" value={form.slot_id} onChange={e=>setForm({...form,slot_id:e.target.value})} required><option value="">Select slot</option>{slots.map((s:any)=><option key={s.id} value={s.id}>{s.name}</option>)}</select></div>
          <div><label className="label">Status</label><select className="input" value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option value="draft">Draft</option><option value="published">Published</option></select></div>
          <div className="md:col-span-2 lg:col-span-3"><label className="label">Description</label><textarea className="input" value={form.description} onChange={e=>setForm({...form,description:e.target.value})} /></div>
          <div><label className="label">Unlock</label><input className="input" value={form.unlock_requirements} onChange={e=>setForm({...form,unlock_requirements:e.target.value})} /></div>
          <div><label className="label">Advantages (comma separated)</label><input className="input" value={form.advantages} onChange={e=>setForm({...form,advantages:e.target.value})} /></div>
          <div><label className="label">Disadvantages (comma separated)</label><input className="input" value={form.disadvantages} onChange={e=>setForm({...form,disadvantages:e.target.value})} /></div>
          <div className="md:col-span-2 lg:col-span-3 flex gap-3"><button className="btn-primary" type="submit">{editingId?"Update":"Create"}</button>{editingId && <button type="button" className="btn-secondary" onClick={()=>{setEditingId(null); setForm(empty);}}>Cancel</button>}</div>
        </form>
      </div>
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Name</th><th>Slot</th><th>Status</th><th>Updated</th><th>Actions</th></tr></thead><tbody>
          {items.map((a:any)=>(<tr key={a.id}><td className="text-white font-medium">{a.name}<div className="text-xs text-gray-500">{a.slug}</div></td><td className="text-gray-300">{a.slot?.name||"—"}</td><td><span className={a.status==="published"?"badge-green":"badge-gray"}>{a.status}</span></td><td className="text-xs text-gray-400">{formatDate(a.updated_at)}</td><td className="flex gap-2"><button className="btn-ghost" onClick={()=>{setEditingId(a.id); setForm({name:a.name,slug:a.slug||"",slot_id:a.slot?.id||"",image_url:a.image_url||"",description:a.description||"",unlock_requirements:a.unlock_requirements||"",advantages:(a.advantages||[]).join(", "),disadvantages:(a.disadvantages||[]).join(", "),status:a.status||"draft"});}}>Edit</button><button className="btn-ghost text-red-400" onClick={()=>remove(a.id)}>Delete</button></td></tr>))}
          {items.length===0 && <tr><td colSpan={5} className="text-gray-500 py-6 text-center">No attachments found.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
