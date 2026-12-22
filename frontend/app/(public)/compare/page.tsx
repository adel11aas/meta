"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { apiFetch } from "@/lib/api";

function CompareInner() {
  const searchParams = useSearchParams();
  const initial = searchParams.get("ids") || "";
  const [ids, setIds] = useState(initial);
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run(idsValue: string) {
    const parts = idsValue.split(",").map(s => s.trim()).filter(Boolean);
    if (parts.length < 2) { setError("Enter at least 2 weapon slugs/IDs separated by commas."); setData(null); return; }
    setLoading(true); setError(null);
    try {
      const res = await apiFetch(`/public/compare?ids=${encodeURIComponent(parts.join(","))}`);
      setData(res);
    } catch (e: any) {
      setError(e.message || "Compare failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { if (initial) { run(initial); } }, [initial]);

  const weapons = data?.weapons || [];
  const rows: { label: string; key: string }[] = [
    { label: "Category", key: "category" },
    { label: "Tier", key: "metaTier" },
    { label: "Damage", key: "damage" },
    { label: "Fire Rate (RPM)", key: "fire_rate_rpm" },
    { label: "ADS (ms)", key: "ads_time_ms" },
    { label: "Bullet Velocity", key: "bullet_velocity_mps" },
    { label: "Reload (s)", key: "reload_time_s" },
    { label: "Magazine", key: "magazine_size" },
    { label: "TTK Estimate (ms)", key: "ttk_ms_estimate" },
  ];

  function getVal(w: any, key: string) {
    if (key === "category") return w.category?.name;
    if (key === "metaTier") return w.meta?.tier;
    if (key === "ttk_ms_estimate") return w.ttk_ms_estimate;
    return w.stats?.[key];
  }

  return (
    <div className="container-shell py-10">
      <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Analysis</p>
      <h1 className="section-title">Weapon Comparison</h1>
      <p className="text-gray-400 mt-2 mb-6">Compare weapons side by side. Enter weapon slugs or IDs separated by commas (e.g. <span className="text-gray-300">m4, ak-74</span>).</p>
      <div className="flex gap-3 max-w-3xl mb-6">
        <input className="input" value={ids} onChange={(e) => setIds(e.target.value)} placeholder="weapon-slug-1, weapon-slug-2" />
        <button className="btn-primary" onClick={() => run(ids)} disabled={loading}>{loading ? "Comparing..." : "Compare"}</button>
      </div>
      {error && <div className="text-red-400 text-sm mb-4">{error}</div>}
      {weapons.length > 0 && (
        <div className="panel overflow-x-auto">
          <table className="table min-w-[700px]">
            <thead>
              <tr>
                <th>Stat</th>
                {weapons.map((w: any) => <th key={w.id}>{w.name}</th>)}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.key}>
                  <td className="text-gray-400">{r.label}</td>
                  {weapons.map((w: any) => <td key={w.id + r.key} className="text-white font-medium">{getVal(w, r.key) ?? "—"}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
          {weapons.some((w: any) => w.ttk_assumption) && (
            <div className="p-4 text-xs text-amber-300 border-t border-line">
              {weapons.find((w: any) => w.ttk_assumption)?.ttk_assumption}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function ComparePage() {
  return <Suspense fallback={<div className="container-shell py-10 text-gray-400">Loading...</div>}><CompareInner /></Suspense>;
}
