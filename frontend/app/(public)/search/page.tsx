"use client";

import { useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function SearchPage() {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!q.trim()) return;
    setLoading(true); setError(null);
    try {
      const data = await apiFetch(`/public/search?q=${encodeURIComponent(q.trim())}`);
      setResults(data);
    } catch (err: any) {
      setError(err.message || "Search failed");
    } finally {
      setLoading(false);
    }
  }

  const groups: { key: string; label: string; href: (item: any) => string }[] = [
    { key: "weapons", label: "Weapons", href: (i) => `/weapons/${i.slug}` },
    { key: "attachments", label: "Attachments", href: () => `/weapons` },
    { key: "loadouts", label: "Loadouts", href: (i) => `/loadouts/${i.slug}` },
    { key: "players", label: "Players", href: (i) => `/players/${i.slug}` },
    { key: "news", label: "News", href: (i) => `/news/${i.slug}` },
  ];

  return (
    <div className="container-shell py-10">
      <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Global Search</p>
      <h1 className="section-title">Search Intelligence</h1>
      <form onSubmit={onSearch} className="mt-6 flex gap-3 max-w-2xl">
        <input className="input" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search weapons, attachments, players, news..." />
        <button className="btn-primary" type="submit" disabled={loading}><Search className="h-4 w-4" />{loading ? "Searching..." : "Search"}</button>
      </form>
      {error && <div className="mt-4 text-red-400 text-sm">{error}</div>}
      {results && (
        <div className="mt-8 grid md:grid-cols-2 gap-6">
          {groups.map((g) => (
            <div key={g.key} className="panel p-5">
              <h2 className="font-display text-xl font-bold mb-3">{g.label}</h2>
              {(results[g.key] || []).length === 0 ? <p className="text-gray-500 text-sm">No results.</p> : (
                <ul className="space-y-2">
                  {results[g.key].map((item: any) => (
                    <li key={item.id}><Link href={g.href(item)} className="text-gray-200 hover:text-red">{item.name}</Link></li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
