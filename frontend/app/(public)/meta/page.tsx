import Link from "next/link";
import { serverApi } from "@/lib/server-api";

const tierColors: Record<string, string> = { S: "text-red border-red/50 bg-red/10", A: "text-orange-300 border-orange-500/40 bg-orange-500/10", B: "text-yellow-300 border-yellow-500/40 bg-yellow-500/10", C: "text-blue-300 border-blue-500/40 bg-blue-500/10", D: "text-gray-300 border-gray-500/40 bg-gray-500/10" };

export default async function MetaPage() {
  const data = await serverApi<any>("/public/meta");
  const tiers = data?.tiers || {};
  const order = ["S", "A", "B", "C", "D"];
  return (
    <div className="container-shell py-10">
      <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Live Rankings</p>
      <h1 className="section-title">Meta Rankings</h1>
      <p className="text-gray-400 mt-2 mb-8">Current Warzone weapon meta. Rankings are published by admins and can be backed by versioned history.</p>
      <div className="space-y-6">
        {order.map((tier) => {
          const items = tiers[tier] || [];
          return (
            <div key={tier} className="panel overflow-hidden">
              <div className={`px-5 py-4 border-b border-line flex items-center gap-3 ${tierColors[tier] || ""}`}>
                <span className="font-display text-3xl font-bold">{tier}</span>
                <span className="font-semibold">Tier</span>
                <span className="text-sm opacity-80 ml-2">{items.length} weapons</span>
              </div>
              <div className="divide-y divide-line/60">
                {items.length === 0 && <div className="p-5 text-gray-500 text-sm">No weapons in this tier.</div>}
                {items.map((m: any) => (
                  <Link key={m.id} href={`/weapons/${m.weapon?.slug}`} className="p-4 flex items-center gap-4 hover:bg-white/5 transition">
                    <div className="w-10 text-center font-display text-xl font-bold text-gray-300">#{m.rank_position}</div>
                    <div className="flex-1 min-w-0">
                      <div className="font-semibold text-white">{m.weapon?.name}</div>
                      <div className="text-xs text-gray-400 mt-1">{m.weapon?.category?.name || "Weapon"} · Score {m.meta_score} · Popularity {m.popularity}</div>
                    </div>
                    <div className="text-xs text-gray-500 hidden sm:block">Updated {m.updated_at ? new Date(m.updated_at).toLocaleDateString() : "—"}</div>
                  </Link>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
