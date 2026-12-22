"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";

export default function AdminAuditPage() {
  const [items, setItems] = useState<any[]>([]);
  const [error, setError] = useState<string|null>(null);
  useEffect(()=>{ apiFetch("/admin/audit-logs?page_size=100").then(d=>setItems(d.items||[])).catch(e=>setError(e.message)); },[]);
  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Security</p><h1 className="font-display text-3xl font-bold">Audit Logs</h1></div>
      {error && <div className="panel p-4 text-red-300">{error}</div>}
      <div className="panel p-5 overflow-x-auto">
        <table className="table"><thead><tr><th>Time</th><th>Action</th><th>Entity</th><th>Result</th><th>IP</th></tr></thead><tbody>
          {items.map((l:any)=>(<tr key={l.id}><td className="text-xs text-gray-400 whitespace-nowrap">{formatDate(l.created_at)}</td><td className="text-white">{l.action}</td><td className="text-gray-300">{l.entity_type}{l.entity_id?` (${l.entity_id.slice(0,8)})`:""}</td><td><span className={l.result==="success"?"badge-green":"badge-red"}>{l.result}</span></td><td className="text-xs text-gray-500">{l.ip_address||"—"}</td></tr>))}
          {items.length===0 && <tr><td colSpan={5} className="text-gray-500 py-6 text-center">No audit logs yet.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
