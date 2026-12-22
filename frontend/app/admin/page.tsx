"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, formatDate } from "@/lib/api";
import { Crosshair, Paperclip, Swords, Users, Newspaper, Inbox, Archive, Activity } from "lucide-react";

export default function AdminDashboardPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch("/admin/dashboard").then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="panel p-6 text-red-400">Failed to load dashboard: {error}</div>;
  if (!data) return <div className="text-gray-400">Loading dashboard...</div>;

  const s = data.stats || {};
  const cards = [
    { label: "Weapons", value: s.total_weapons, icon: Crosshair, href: "/admin/weapons" },
    { label: "Attachments", value: s.total_attachments, icon: Paperclip, href: "/admin/attachments" },
    { label: "Loadouts", value: s.total_loadouts, icon: Swords, href: "/admin/loadouts" },
    { label: "Players", value: s.total_players, icon: Users, href: "/admin/players" },
    { label: "Published News", value: s.published_news, icon: Newspaper, href: "/admin/news" },
    { label: "Pending Submissions", value: s.pending_submissions, icon: Inbox, href: "/admin/submissions" },
    { label: "Archived Records", value: s.archived_records, icon: Archive, href: "/admin/weapons" },
    { label: "Users", value: s.total_users, icon: Users, href: "/admin/settings" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Operations Overview</p>
        <h1 className="font-display text-3xl font-bold">Dashboard</h1>
        <p className="text-gray-400 mt-1">Real-time platform metrics from the database.</p>
      </div>

      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <Link key={c.label} href={c.href} className="kpi panel-hover">
              <div className="flex items-center justify-between">
                <div className="text-sm text-gray-400">{c.label}</div>
                <Icon className="h-5 w-5 text-red" />
              </div>
              <div className="mt-3 font-display text-4xl font-bold">{c.value ?? 0}</div>
            </Link>
          );
        })}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="panel p-5">
          <h2 className="font-display text-xl font-bold mb-4">Meta Distribution</h2>
          <div className="space-y-3">
            {["S","A","B","C","D"].map((tier) => {
              const count = data.meta_distribution?.[tier] || 0;
              const max = Math.max(1, ...Object.values(data.meta_distribution || {}).map((v: any) => Number(v) || 0));
              return (
                <div key={tier} className="flex items-center gap-3">
                  <div className="w-8 font-display font-bold text-red">{tier}</div>
                  <div className="flex-1 h-3 bg-[#0f0f11] rounded-full overflow-hidden border border-line">
                    <div className="h-full bg-red" style={{ width: `${(count / max) * 100}%` }} />
                  </div>
                  <div className="w-8 text-sm text-gray-300 text-right">{count}</div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="panel p-5">
          <h2 className="font-display text-xl font-bold mb-4">Sync / System Status</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between py-2 border-b border-line/50"><span className="text-gray-400">Last sync status</span><span className="text-white font-medium">{data.sync_status?.last_job_status || "No jobs yet"}</span></div>
            <div className="flex justify-between py-2 border-b border-line/50"><span className="text-gray-400">Last sync time</span><span className="text-white font-medium">{formatDate(data.sync_status?.last_job_at)}</span></div>
            <div className="flex justify-between py-2 border-b border-line/50"><span className="text-gray-400">Pending submissions</span><span className="text-white font-medium">{s.pending_submissions ?? 0}</span></div>
            <div className="flex justify-between py-2"><span className="text-gray-400">Last error</span><span className="text-amber-300 font-medium text-right max-w-[60%]">{data.sync_status?.last_error || "None"}</span></div>
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="panel p-5">
          <h2 className="font-display text-xl font-bold mb-4">Recent Activity</h2>
          <div className="space-y-3">
            {(data.recent_activity || []).length === 0 && <p className="text-gray-500 text-sm">No activity yet.</p>}
            {(data.recent_activity || []).map((a: any) => (
              <div key={a.id} className="flex items-start gap-3 py-2 border-b border-line/50 last:border-0">
                <Activity className="h-4 w-4 text-red mt-0.5" />
                <div className="min-w-0">
                  <div className="text-sm text-white"><span className="font-semibold">{a.action}</span> <span className="text-gray-400">{a.entity_type}</span></div>
                  <div className="text-xs text-gray-500">{formatDate(a.created_at)} · {a.result}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="panel p-5">
          <h2 className="font-display text-xl font-bold mb-4">Recently Updated Weapons</h2>
          <div className="space-y-3">
            {(data.recent_weapons || []).length === 0 && <p className="text-gray-500 text-sm">No weapons yet.</p>}
            {(data.recent_weapons || []).map((w: any) => (
              <div key={w.id} className="flex items-center justify-between gap-3 py-2 border-b border-line/50 last:border-0">
                <div>
                  <div className="text-sm text-white font-medium">{w.name}</div>
                  <div className="text-xs text-gray-500">{formatDate(w.updated_at)}</div>
                </div>
                <span className={w.status === "published" ? "badge-green" : "badge-gray"}>{w.status}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
