"use client";

import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";
import { Plus, Pencil, Trash2, Archive, RotateCcw, Copy, Eye, EyeOff } from "lucide-react";

const emptyForm = {
  name: "", slug: "", internal_id: "", description: "", category_id: "", game_id: "", season_id: "",
  image_url: "", icon_url: "", manufacturer: "", unlock_requirements: "", rarity: "", status: "draft",
};

export default function AdminWeaponsPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [games, setGames] = useState<any[]>([]);
  const [seasons, setSeasons] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<any>(emptyForm);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [q, setQ] = useState("");

  async function load() {
    setLoading(true);
    try {
      const [w, c, g, s] = await Promise.all([
        apiFetch(`/admin/weapons?include_archived=true&page_size=100&q=${encodeURIComponent(q)}`),
        apiFetch("/admin/categories"),
        apiFetch("/admin/games"),
        apiFetch("/admin/seasons"),
      ]);
      setItems(w.items || []);
      setCategories(c || []);
      setGames(g || []);
      setSeasons(s || []);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []); // eslint-disable-line

  function startEdit(w: any) {
    setEditingId(w.id);
    setForm({
      name: w.name || "", slug: w.slug || "", internal_id: w.internal_id || "", description: w.description || "",
      category_id: w.category?.id || "", game_id: w.game?.id || "", season_id: w.season?.id || "",
      image_url: w.image_url || "", icon_url: w.icon_url || "", manufacturer: w.manufacturer || "",
      unlock_requirements: w.unlock_requirements || "", rarity: w.rarity || "", status: w.status || "draft",
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function resetForm() { setEditingId(null); setForm(emptyForm); }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true); setError(null);
    try {
      const payload = { ...form };
      if (!payload.season_id) payload.season_id = null;
      if (editingId) {
        await apiFetch(`/admin/weapons/${editingId}`, { method: "PUT", json: payload, csrf });
      } else {
        await apiFetch("/admin/weapons", { method: "POST", json: payload, csrf });
      }
      resetForm();
      await load();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  async function action(id: string, actionName: string, method = "POST") {
    if (!confirm(`Confirm action: ${actionName}?`)) return;
    try {
      await apiFetch(`/admin/weapons/${id}${actionName === "delete" ? "" : `/${actionName}`}`, { method: method === "DELETE" ? "DELETE" : "POST", csrf });
      await load();
    } catch (e: any) { alert(e.message); }
  }

  async function remove(id: string) {
    if (!confirm("Delete this weapon? If it has references it will be archived instead.")) return;
    try { await apiFetch(`/admin/weapons/${id}`, { method: "DELETE", csrf }); await load(); } catch (e: any) { alert(e.message); }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Content Management</p>
          <h1 className="font-display text-3xl font-bold">Weapons</h1>
          <p className="text-gray-400 mt-1">Create, edit, publish, archive, and manage weapon records.</p>
        </div>
      </div>

      {error && <div className="panel p-4 border-red/40 text-red-300">{error}</div>}

      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">{editingId ? "Edit Weapon" : "Create Weapon"}</h2>
        <form onSubmit={save} className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div><label className="label">Name *</label><input className="input" value={form.name} onChange={e=>setForm({...form, name:e.target.value})} required /></div>
          <div><label className="label">Slug</label><input className="input" value={form.slug} onChange={e=>setForm({...form, slug:e.target.value})} placeholder="auto from name" /></div>
          <div><label className="label">Internal ID</label><input className="input" value={form.internal_id} onChange={e=>setForm({...form, internal_id:e.target.value})} /></div>
          <div><label className="label">Category *</label>
            <select className="input" value={form.category_id} onChange={e=>setForm({...form, category_id:e.target.value})} required>
              <option value="">Select category</option>
              {categories.map((c:any)=><option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div><label className="label">Game *</label>
            <select className="input" value={form.game_id} onChange={e=>setForm({...form, game_id:e.target.value})} required>
              <option value="">Select game</option>
              {games.map((g:any)=><option key={g.id} value={g.id}>{g.name}</option>)}
            </select>
          </div>
          <div><label className="label">Season</label>
            <select className="input" value={form.season_id || ""} onChange={e=>setForm({...form, season_id:e.target.value})}>
              <option value="">None</option>
              {seasons.map((s:any)=><option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </div>
          <div className="md:col-span-2 lg:col-span-3"><label className="label">Description</label><textarea className="input min-h-[90px]" value={form.description} onChange={e=>setForm({...form, description:e.target.value})} /></div>
          <div><label className="label">Image URL</label><input className="input" value={form.image_url} onChange={e=>setForm({...form, image_url:e.target.value})} placeholder="https://... or /uploads/..." /></div>
          <div><label className="label">Icon URL</label><input className="input" value={form.icon_url} onChange={e=>setForm({...form, icon_url:e.target.value})} /></div>
          <div><label className="label">Manufacturer / Family</label><input className="input" value={form.manufacturer} onChange={e=>setForm({...form, manufacturer:e.target.value})} /></div>
          <div><label className="label">Unlock Requirements</label><input className="input" value={form.unlock_requirements} onChange={e=>setForm({...form, unlock_requirements:e.target.value})} /></div>
          <div><label className="label">Rarity / Class</label><input className="input" value={form.rarity} onChange={e=>setForm({...form, rarity:e.target.value})} /></div>
          <div><label className="label">Status</label>
            <select className="input" value={form.status} onChange={e=>setForm({...form, status:e.target.value})}>
              <option value="draft">Draft</option>
              <option value="published">Published</option>
            </select>
          </div>
          <div className="md:col-span-2 lg:col-span-3 flex gap-3">
            <button className="btn-primary" type="submit" disabled={saving}>{saving ? "Saving..." : (editingId ? "Update Weapon" : "Create Weapon")}</button>
            {editingId && <button type="button" className="btn-secondary" onClick={resetForm}>Cancel</button>}
          </div>
        </form>
      </div>

      <div className="panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h2 className="font-display text-xl font-bold">All Weapons</h2>
          <div className="flex gap-2">
            <input className="input w-64" placeholder="Search..." value={q} onChange={e=>setQ(e.target.value)} />
            <button className="btn-secondary" onClick={load}>Search</button>
          </div>
        </div>
        {loading ? <p className="text-gray-400">Loading...</p> : (
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>Name</th><th>Category</th><th>Status</th><th>Updated</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((w:any) => (
                  <tr key={w.id}>
                    <td>
                      <div className="font-medium text-white">{w.name}</div>
                      <div className="text-xs text-gray-500">{w.slug}</div>
                    </td>
                    <td className="text-gray-300">{w.category?.name || "—"}</td>
                    <td>
                      <div className="flex gap-2 flex-wrap">
                        <span className={w.status === "published" ? "badge-green" : "badge-gray"}>{w.status}</span>
                        {w.is_archived && <span className="badge-red">archived</span>}
                      </div>
                    </td>
                    <td className="text-gray-400 text-xs">{formatDate(w.updated_at)}</td>
                    <td>
                      <div className="flex flex-wrap gap-2">
                        <button className="btn-ghost !px-2" title="Edit" onClick={()=>startEdit(w)}><Pencil className="h-4 w-4" /></button>
                        {w.status !== "published" ? (
                          <button className="btn-ghost !px-2" title="Publish" onClick={()=>action(w.id,"publish")}><Eye className="h-4 w-4" /></button>
                        ) : (
                          <button className="btn-ghost !px-2" title="Unpublish" onClick={()=>action(w.id,"unpublish")}><EyeOff className="h-4 w-4" /></button>
                        )}
                        <button className="btn-ghost !px-2" title="Duplicate" onClick={()=>action(w.id,"duplicate")}><Copy className="h-4 w-4" /></button>
                        {!w.is_archived ? (
                          <button className="btn-ghost !px-2" title="Archive" onClick={()=>action(w.id,"archive")}><Archive className="h-4 w-4" /></button>
                        ) : (
                          <button className="btn-ghost !px-2" title="Restore" onClick={()=>action(w.id,"restore")}><RotateCcw className="h-4 w-4" /></button>
                        )}
                        <button className="btn-ghost !px-2 text-red-400" title="Delete" onClick={()=>remove(w.id)}><Trash2 className="h-4 w-4" /></button>
                      </div>
                    </td>
                  </tr>
                ))}
                {items.length === 0 && <tr><td colSpan={5} className="text-gray-500 py-8 text-center">No weapons found.</td></tr>}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
