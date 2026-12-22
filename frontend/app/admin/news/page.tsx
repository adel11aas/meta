"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

const empty = { title:"", slug:"", excerpt:"", content:"", cover_image_url:"", status:"draft" };

export default function AdminNewsPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [form, setForm] = useState<any>(empty);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState<string|null>(null);

  async function load(){ try { const d = await apiFetch("/admin/news?page_size=100"); setItems(d.items||[]);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);

  async function save(e: React.FormEvent){ e.preventDefault(); try {
    if (editingId) await apiFetch(`/admin/news/${editingId}`, {method:"PUT", json: form, csrf});
    else await apiFetch("/admin/news", {method:"POST", json: form, csrf});
    setForm(empty); setEditingId(null); load();
  } catch(e:any){ setError(e.message);} }

  async function remove(id:string){ if(!confirm("Delete this article?")) return; try{ await apiFetch(`/admin/news/${id}`,{method:"DELETE", csrf}); load(); } catch(e:any){ alert(e.message);} }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Content Management</p><h1 className="font-display text-3xl font-bold">News & Patch Notes</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">{editingId?"Edit Article":"Create Article"}</h2>
        <form onSubmit={save} className="grid md:grid-cols-2 gap-4">
          <div className="md:col-span-2"><label className="label">Title *</label><input className="input" value={form.title} onChange={e=>setForm({...form,title:e.target.value})} required /></div>
          <div><label className="label">Slug</label><input className="input" value={form.slug} onChange={e=>setForm({...form,slug:e.target.value})} /></div>
          <div><label className="label">Status</label><select className="input" value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option value="draft">Draft</option><option value="published">Published</option></select></div>
          <div className="md:col-span-2"><label className="label">Excerpt</label><textarea className="input" value={form.excerpt} onChange={e=>setForm({...form,excerpt:e.target.value})} /></div>
          <div className="md:col-span-2"><label className="label">Content</label><textarea className="input min-h-[180px]" value={form.content} onChange={e=>setForm({...form,content:e.target.value})} /></div>
          <div className="md:col-span-2"><label className="label">Cover Image URL</label><input className="input" value={form.cover_image_url} onChange={e=>setForm({...form,cover_image_url:e.target.value})} /></div>
          <div className="md:col-span-2 flex gap-3"><button className="btn-primary" type="submit">{editingId?"Update":"Create"}</button>{editingId && <button type="button" className="btn-secondary" onClick={()=>{setEditingId(null); setForm(empty);}}>Cancel</button>}</div>
        </form>
      </div>
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Title</th><th>Status</th><th>Updated</th><th>Actions</th></tr></thead><tbody>
          {items.map((n:any)=>(<tr key={n.id}><td className="text-white font-medium">{n.title}<div className="text-xs text-gray-500">{n.slug}</div></td><td><span className={n.status==="published"?"badge-green":"badge-gray"}>{n.status}</span></td><td className="text-xs text-gray-400">{formatDate(n.updated_at)}</td><td className="flex gap-2"><button className="btn-ghost" onClick={()=>{setEditingId(n.id); setForm({title:n.title,slug:n.slug||"",excerpt:n.excerpt||"",content:n.content||"",cover_image_url:n.cover_image_url||"",status:n.status||"draft"});}}>Edit</button><button className="btn-ghost text-red-400" onClick={()=>remove(n.id)}>Delete</button></td></tr>))}
          {items.length===0 && <tr><td colSpan={4} className="text-gray-500 py-6 text-center">No news articles found.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
