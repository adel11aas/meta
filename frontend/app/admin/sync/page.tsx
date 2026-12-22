"use client";
import { useEffect, useState } from "react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAdminAuth } from "@/components/AdminAuth";

export default function AdminSyncPage() {
  const { csrf } = useAdminAuth();
  const [jobs, setJobs] = useState<any[]>([]);
  const [sources, setSources] = useState<any[]>([]);
  const [error, setError] = useState<string|null>(null);
  const [message, setMessage] = useState<string|null>(null);
  const [importEntity, setImportEntity] = useState("weapons");
  const [file, setFile] = useState<File|null>(null);
  const [importResult, setImportResult] = useState<any>(null);

  async function load(){ try{ const [j,s]=await Promise.all([apiFetch("/admin/sync/jobs"), apiFetch("/admin/sync/sources")]); setJobs(j||[]); setSources(s||[]);} catch(e:any){ setError(e.message);} }
  useEffect(()=>{ load(); },[]);

  async function trigger(){ setError(null); setMessage(null); try{ const r = await apiFetch("/admin/sync/trigger", {method:"POST", json:{job_type:"manual"}, csrf}); setMessage(`Sync job ${r.status}. ${r.summary?.message || ""}`); load(); } catch(e:any){ setError(e.message);} }

  async function runImport(e: React.FormEvent){
    e.preventDefault(); if(!file) return; setError(null); setMessage(null);
    try {
      const fd = new FormData(); fd.append("file", file);
      const res = await fetch((process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1") + `/admin/import/${importEntity}`, { method:"POST", body: fd, credentials:"include", headers: csrf ? {"X-CSRF-Token": csrf} : {} });
      const data = await res.json(); if(!res.ok) throw new Error(data.detail || "Import failed");
      setImportResult(data); setMessage(`Import complete: created ${data.created}, skipped ${data.skipped}, errors ${data.errors?.length||0}.`); load();
    } catch(e:any){ setError(e.message); }
  }

  async function exportEntity(entity:string, format:string){
    try {
      const url = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1") + `/admin/export/${entity}?format=${format}`;
      const res = await fetch(url, { credentials:"include" });
      if(!res.ok) throw new Error("Export failed");
      const blob = await res.blob();
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${entity}.${format}`; a.click();
    } catch(e:any){ setError(e.message); }
  }

  return (
    <div className="space-y-6">
      <div><p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Data Operations</p><h1 className="font-display text-3xl font-bold">Sync / Import / Export</h1></div>
      {message && <div className="panel p-4 text-green-300 border-green-500/30">{message}</div>}
      {error && <div className="panel p-4 text-red-300">{error}</div>}

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="panel p-5">
          <h2 className="font-display text-xl font-bold mb-4">Manual Sync</h2>
          <p className="text-sm text-gray-400 mb-4">Runs a sync job using the configured authorized provider. If no provider is configured, the job records a safe no-op and keeps manual management available.</p>
          <button className="btn-primary" onClick={trigger}>Trigger Sync Job</button>
          <div className="mt-4 text-sm text-gray-400">Configured sources: {sources.length}</div>
        </div>
        <div className="panel p-5">
          <h2 className="font-display text-xl font-bold mb-4">Export</h2>
          <div className="flex flex-wrap gap-3">
            <button className="btn-secondary" onClick={()=>exportEntity("weapons","json")}>Export Weapons (JSON)</button>
            <button className="btn-secondary" onClick={()=>exportEntity("weapons","csv")}>Export Weapons (CSV)</button>
            <button className="btn-secondary" onClick={()=>exportEntity("attachments","json")}>Export Attachments (JSON)</button>
            <button className="btn-secondary" onClick={()=>exportEntity("attachments","csv")}>Export Attachments (CSV)</button>
          </div>
        </div>
      </div>

      <div className="panel p-5">
        <h2 className="font-display text-xl font-bold mb-4">Import (CSV/JSON)</h2>
        <form onSubmit={runImport} className="flex flex-wrap gap-3 items-end">
          <div><label className="label">Entity</label><select className="input" value={importEntity} onChange={e=>setImportEntity(e.target.value)}><option value="weapons">Weapons</option><option value="attachments">Attachments</option></select></div>
          <div><label className="label">File</label><input className="input" type="file" accept=".csv,.json" onChange={e=>setFile(e.target.files?.[0]||null)} /></div>
          <button className="btn-primary" type="submit" disabled={!file}>Import</button>
        </form>
        <p className="text-xs text-gray-500 mt-3">Imports validate rows, skip duplicates (no silent overwrite), and return a report. Weapons require existing category and game names.</p>
        {importResult && <pre className="mt-4 text-xs bg-[#0f0f11] border border-line rounded p-3 overflow-auto max-h-64 text-gray-300">{JSON.stringify(importResult, null, 2)}</pre>}
      </div>

      <div className="panel p-5 overflow-x-auto">
        <h2 className="font-display text-xl font-bold mb-4">Sync Jobs</h2>
        <table className="table"><thead><tr><th>Time</th><th>Type</th><th>Status</th><th>Summary</th></tr></thead><tbody>
          {jobs.map((j:any)=>(<tr key={j.id}><td className="text-xs text-gray-400">{formatDate(j.created_at)}</td><td className="text-gray-300">{j.job_type}</td><td><span className={j.status==="success"?"badge-green":j.status==="failed"?"badge-red":"badge-gray"}>{j.status}</span></td><td className="text-xs text-gray-400 max-w-md truncate">{j.error_message || j.summary?.message || JSON.stringify(j.summary||{})}</td></tr>))}
          {jobs.length===0 && <tr><td colSpan={4} className="text-gray-500 py-6 text-center">No sync jobs yet.</td></tr>}
        </tbody></table>
      </div>
    </div>
  );
}
