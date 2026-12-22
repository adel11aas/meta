import Link from "next/link";
import { serverApi } from "@/lib/server-api";

export default async function PlayersPage() {
  const data = await serverApi<any>("/public/players");
  const items = data?.items || [];
  return (
    <div className="container-shell py-10">
      <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Competitive</p>
      <h1 className="section-title">Pro Players</h1>
      <p className="text-gray-400 mt-2 mb-8">Professional player profiles and published settings.</p>
      {items.length === 0 ? <div className="panel p-8 text-gray-400">No published player profiles yet.</div> : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((p: any) => (
            <Link key={p.id} href={`/players/${p.slug}`} className="panel panel-hover p-5">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-full bg-red/15 border border-red/30 flex items-center justify-center font-display text-xl font-bold text-red">{p.display_name?.slice(0,1) || "P"}</div>
                <div className="min-w-0">
                  <div className="font-semibold text-white truncate">{p.display_name}</div>
                  <div className="text-xs text-gray-400 mt-1">{p.team?.name || "Independent"}</div>
                </div>
              </div>
              <div className="mt-4 flex flex-wrap gap-2 text-xs">
                {p.input_device && <span className="badge-gray">{p.input_device}</span>}
                {p.platform && <span className="badge-gray">{p.platform}</span>}
                {p.is_verified && <span className="badge-green">Verified</span>}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
