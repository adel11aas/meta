import Link from "next/link";
import { Crosshair } from "lucide-react";
import { serverApi } from "@/lib/server-api";

export default async function WeaponsPage({ searchParams }: { searchParams: { q?: string; category?: string; tier?: string; page?: string } }) {
  const params = new URLSearchParams();
  if (searchParams.q) params.set("q", searchParams.q);
  if (searchParams.category) params.set("category", searchParams.category);
  if (searchParams.tier) params.set("tier", searchParams.tier);
  if (searchParams.page) params.set("page", searchParams.page);
  const data = await serverApi<any>(`/public/weapons?${params.toString()}`);
  const categories = await serverApi<any[]>("/public/categories");
  const items = data?.items || [];

  return (
    <div className="container-shell py-10">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
        <div>
          <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Arsenal Database</p>
          <h1 className="section-title">Weapons</h1>
          <p className="text-gray-400 mt-2">Browse Warzone weapons, stats, and meta rankings from the live database.</p>
        </div>
      </div>

      <form className="panel p-4 mb-6 grid md:grid-cols-4 gap-3">
        <input name="q" defaultValue={searchParams.q || ""} placeholder="Search weapons..." className="input md:col-span-2" />
        <select name="category" defaultValue={searchParams.category || ""} className="input">
          <option value="">All categories</option>
          {(categories || []).map((c: any) => <option key={c.id} value={c.slug}>{c.name}</option>)}
        </select>
        <div className="flex gap-2">
          <select name="tier" defaultValue={searchParams.tier || ""} className="input">
            <option value="">All tiers</option>
            {["S","A","B","C","D"].map(t => <option key={t} value={t}>{t} Tier</option>)}
          </select>
          <button className="btn-primary" type="submit">Filter</button>
        </div>
      </form>

      {items.length === 0 ? (
        <div className="panel p-10 text-center text-gray-400">No published weapons found. Add weapons in the Admin Control Center.</div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {items.map((w: any) => (
            <Link key={w.id} href={`/weapons/${w.slug}`} className="panel panel-hover overflow-hidden">
              <div className="aspect-[16/10] bg-[#111114] border-b border-line flex items-center justify-center">
                {w.image_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={w.image_url} alt={w.name} className="w-full h-full object-cover" />
                ) : <Crosshair className="h-10 w-10 text-red/50" />}
              </div>
              <div className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs text-red font-semibold uppercase tracking-wider">{w.category?.name}</span>
                  {w.meta?.tier && <span className="badge-gray">{w.meta.tier} Tier</span>}
                </div>
                <h2 className="font-display text-xl font-bold mt-2">{w.name}</h2>
                <div className="mt-3 grid grid-cols-3 gap-2 text-xs text-gray-400">
                  <div><div className="text-gray-500">DMG</div><div className="text-white font-semibold">{w.stats?.damage ?? "—"}</div></div>
                  <div><div className="text-gray-500">RPM</div><div className="text-white font-semibold">{w.stats?.fire_rate_rpm ?? "—"}</div></div>
                  <div><div className="text-gray-500">ADS</div><div className="text-white font-semibold">{w.stats?.ads_time_ms ? `${w.stats.ads_time_ms}ms` : "—"}</div></div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
