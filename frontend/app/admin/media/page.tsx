"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminMediaPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [category, setCategory] = useState("weapon");
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  async function load(){ try { const d = await apiFetch("/admin/media?page_size=100"); setItems(d.items||[]);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);

  async function upload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setUploading(true); setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("category", category);
      const res = await fetch((process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1") + "/admin/media/upload", {
        method: "POST",
        body: fd,
        credentials: "include",
        headers: csrf ? { "X-CSRF-Token": csrf } : {},
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setFile(null);
      await load();
    } catch (e:any) { setError(e.message); } finally { setUploading(false); }
  }

  async function remove(id: string) {
    if (!confirm("Delete this media file?")) return;
    try { await apiFetch(`/admin/media/${id}`, { method:"DELETE", csrf }); load(); } catch(e:any){ alert(e.message); }
  }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Assets</p><h1 className="font-display text-3xl font-bold">Media Library</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Upload Media</h2>
        <form onSubmit={upload} className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="label">Category</label>
            <select className="input" value={category} onChange={e=>setCategory(e.target.value)}>
              <option value="weapon">Weapon</option>
              <option value="attachment">Attachment</option>
              <option value="player">Player</option>
              <option value="news">News</option>
              <option value="game_artwork">Game Artwork</option>
              <option value="general">General</option>
            </select>
          </div>
          <div>
            <label className="label">File (image)</label>
            <input className="input" type="file" accept="image/*" onChange={e=>setFile(e.target.files?.[0] || null)} />
          </div>
          <button className="btn-primary" disabled={uploading || !file}>{uploading?"Uploading...":"Upload"}</button>
        </form>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {items.map((m:any)=> (
          <div key={m.id} className="panel overflow-hidden">
            <div className="aspect-video bg-[#111114] border-b border-line flex items-center justify-center">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              {m.url ? <img src={(process.env.NEXT_PUBLIC_API_URL?.replace('/api/v1','') || 'http://localhost:8000') + m.url} alt={m.original_filename} className="w-full h-full object-cover" /> : <span className="text-gray-500 text-xs">No preview</span>}
            </div>
            <div className="p-3">
              <div className="text-sm text-white font-medium truncate">{m.original_filename}</div>
              <div className="text-xs text-gray-500 mt-1">{m.category} · {Math.round((m.size_bytes||0)/1024)} KB</div>
              <div className="text-xs text-gray-500 mt-1">{formatDate(m.created_at)}</div>
              <div className="flex gap-2 mt-3">
                <button className="btn-ghost !px-2 text-xs" onClick={()=>navigator.clipboard.writeText((process.env.NEXT_PUBLIC_API_URL?.replace('/api/v1','') || 'http://localhost:8000') + m.url)}>Copy URL</button>
                <button className="btn-ghost !px-2 text-xs text-red-400" onClick={()=>remove(m.id)}>Delete</button>
              </div>
            </div>
          </div>
        ))}
        {items.length===0 && <div className="text-gray-500">No media uploaded yet.</div>}
      </div>
    </div>
  );
}
