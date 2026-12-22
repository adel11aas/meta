"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminSubmissionsPage() {
  const { csrf } = useAdminAuth();
  const [items, setItems] = useState<any[]>([]);
  const [error, setError] = useState<string|null>(null);
  async function load(){ try{ const d = await apiFetch("/admin/submissions?page_size=100"); setItems(d.items||[]);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);
  async function review(id:string, status:string){ const notes = prompt("Review notes (optional)") || ""; try{ await apiFetch(`/admin/submissions/${id}/review`, {method:"POST", json:{status, review_notes: notes}, csrf}); load(); } catch(e:any){ alert(e.message);} }
  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Moderation</p><h1 className="font-display text-3xl font-bold">Submissions</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Title</th><th>Type</th><th>Status</th><th>Created</th><th>Actions</th></tr></thead><tbody>
          {items.map((s:any)=>(<tr key={s.id}><td className="text-white font-medium">{s.title}<div className="text-xs text-gray-500">{s.review_notes||""}</div></td><td className="text-gray-300">{s.type}</td><td><span className={s.status==="approved"?"badge-green":s.status==="rejected"?"badge-red":"badge-gray"}>{s.status}</span></td><td className="text-xs text-gray-400">{formatDate(s.created_at)}</td><td className="flex gap-2">{s.status==="pending" && <><button className="btn-ghost" onClick={()=>review(s.id,"approved")}>Approve</button><button className="btn-ghost text-red-400" onClick={()=>review(s.id,"rejected")}>Reject</button></>}</td></tr>))}
          {items.length===0 && <tr><td colSpan={5} className="text-gray-500 py-6 text-center">No submissions.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
