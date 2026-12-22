"use client";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminPlayersPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [teams, setTeams] = useState<any[]>([]);
  const [form, setForm] = useState<any>({ display_name:"", slug:"", username:"", team_id:"", country:"", platform:"PC", input_device:"controller", is_verified:false, source_url:"", bio:"", status:"draft" });
  const [error, setError] = useState<string|null>(null);

  async function load(){ try{ const [p,t]=await Promise.all([apiFetch("/admin/players?page_size=100"), apiFetch("/admin/teams")]); setItems(p.items||[]); setTeams(t||[]);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);

  async function save(e: React.FormEvent){ e.preventDefault(); try { const payload={...form}; if(!payload.team_id) payload.team_id=null; await apiFetch("/admin/players",{method:"POST", json:payload, csrf}); setForm({...form, display_name:"", slug:"", username:"", bio:""}); load(); } catch(e:any){ setError(e.message);} }
  async function remove(id:string){ if(!confirm("Delete player?")) return; try{ await apiFetch(`/admin/players/${id}`,{method:"DELETE", csrf}); load(); } catch(e:any){ alert(e.message);} }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Competitive</p><h1 className="font-display text-3xl font-bold">Players & Pro Settings</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Create Player</h2>
        <form onSubmit={save} className="grid md:grid-cols-3 gap-4">
          <div><label className="label">Display Name *</label><input className="input" value={form.display_name} onChange={e=>setForm({...form,display_name:e.target.value})} required /></div>
          <div><label className="label">Username</label><input className="input" value={form.username} onChange={e=>setForm({...form,username:e.target.value})} /></div>
          <div><label className="label">Team</label><select className="input" value={form.team_id} onChange={e=>setForm({...form,team_id:e.target.value})}><option value="">None</option>{teams.map((t:any)=><option key={t.id} value={t.id}>{t.name}</option>)}</select></div>
          <div><label className="label">Platform</label><input className="input" value={form.platform} onChange={e=>setForm({...form,platform:e.target.value})} /></div>
          <div><label className="label">Input Device</label><select className="input" value={form.input_device} onChange={e=>setForm({...form,input_device:e.target.value})}><option value="controller">Controller</option><option value="mkb">Mouse & Keyboard</option></select></div>
          <div><label className="label">Status</label><select className="input" value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option value="draft">Draft</option><option value="published">Published</option></select></div>
          <div className="md:col-span-3"><label className="label">Bio</label><textarea className="input" value={form.bio} onChange={e=>setForm({...form, bio:e.target.value})} /></div>
          <div className="md:col-span-3"><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.is_verified} onChange={e=>setForm({...form,is_verified:e.target.checked})} /> Verified profile</label></div>
          <div className="md:col-span-3"><button className="btn-primary" type="submit">Create Player</button></div>
        </form>
      </div>
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Name</th><th>Team</th><th>Status</th><th>Verified</th><th>Actions</th></tr></thead><tbody>
          {items.map((p:any)=>(<tr key={p.id}><td className="text-white font-medium">{p.display_name}<div className="text-xs text-gray-500">{p.username||p.slug}</div></td><td className="text-gray-300">{p.team||"—"}</td><td><span className={p.status==="published"?"badge-green":"badge-gray"}>{p.status}</span></td><td>{p.is_verified?"Yes":"No"}</td><td><button className="btn-ghost text-red-400" onClick={()=>remove(p.id)}>Delete</button></td></tr>))}
          {items.length===0 && <tr><td colSpan={5} className="text-gray-500 py-6 text-center">No players found.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
