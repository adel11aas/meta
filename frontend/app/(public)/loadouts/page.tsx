import Link from "next/link";
import { serverApi } from "@/lib/server-api";

export default async function LoadoutsPage({ searchParams }: { searchParams: { weapon?: string } }) {
  const qs = searchParams.weapon ? `?weapon_slug=${encodeURIComponent(searchParams.weapon)}` : "";
  const data = await serverApi<any>(`/public/loadouts${qs}`);
  const items = data?.items || [];
  return (
    <div className="container-shell py-10">
      <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Builds</p>
      <h1 className="section-title">Loadouts</h1>
      <p className="text-gray-400 mt-2 mb-8">Published weapon builds with attachments, perks, and playstyle notes.</p>
      {items.length === 0 ? <div className="panel p-8 text-gray-400">No published loadouts found.</div> : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((l: any) => (
            <Link key={l.id} href={`/loadouts/${l.slug}`} className="panel panel-hover p-5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs text-red font-semibold uppercase tracking-wider">{l.weapon?.name || "Weapon"}</span>
                {l.is_featured && <span className="badge-green">Featured</span>}
              </div>
              <h2 className="font-display text-2xl font-bold mt-2 text-white">{l.name}</h2>
              <p className="text-sm text-gray-400 mt-2">{l.playstyle || "General playstyle"}</p>
              <div className="mt-4 text-xs text-gray-500">Share code: {l.share_code}</div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
