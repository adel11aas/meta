import Link from "next/link";
import { ArrowRight, Crosshair, TrendingUp, Users, Newspaper, Target, Shield } from "lucide-react";
import { serverApi } from "@/lib/server-api";

type HomeData = any;

function StatPill({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="panel p-4">
      <div className="text-xs uppercase tracking-wider text-gray-400">{label}</div>
      <div className="mt-2 font-display text-3xl font-bold text-white">{value}</div>
    </div>
  );
}

function TierBadge({ tier }: { tier: string }) {
  const colors: Record<string, string> = { S: "bg-red text-white border-red", A: "bg-orange-500/20 text-orange-300 border-orange-500/40", B: "bg-yellow-500/20 text-yellow-300 border-yellow-500/40", C: "bg-blue-500/20 text-blue-300 border-blue-500/40", D: "bg-gray-500/20 text-gray-300 border-gray-500/40" };
  return <span className={`inline-flex items-center justify-center w-8 h-8 rounded font-display font-bold border ${colors[tier] || "bg-white/5 text-gray-300 border-white/10"}`}>{tier}</span>;
}

export default async function HomePage() {
  const data = await serverApi<HomeData>("/public/home");
  const featured = data?.featured_weapons || [];
  const meta = data?.meta_weapons || [];
  const news = data?.latest_news || [];
  const players = data?.top_players || [];
  const loadouts = data?.popular_loadouts || [];

  return (
    <div>
      {/* Hero */}
      <section className="border-b border-line relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_20%,rgba(217,4,41,0.25),transparent_35%),radial-gradient(circle_at_80%_30%,rgba(255,255,255,0.05),transparent_25%)]" />
        <div className="container-shell py-16 md:py-24 relative">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-red/40 bg-red/10 text-red text-xs font-semibold tracking-wider mb-6">
              <span className="w-2 h-2 rounded-full bg-red animate-pulse" /> LIVE WARZONE INTELLIGENCE
            </div>
            <h1 className="font-display text-5xl md:text-7xl font-bold leading-[0.95] tracking-tight">
              DOMINATE THE <span className="text-red">META.</span>
            </h1>
            <p className="mt-6 text-lg text-gray-300 max-w-2xl">
              ADEL WARZONE INTELLIGENCE delivers weapon stats, meta rankings, pro loadouts, and patch-driven updates — all managed from a tactical admin control center.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/weapons" className="btn-primary">Explore Weapons <ArrowRight className="h-4 w-4" /></Link>
              <Link href="/meta" className="btn-secondary">View Meta Rankings</Link>
              <Link href="/compare" className="btn-secondary">Compare Weapons</Link>
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-12">
            <StatPill label="Featured Weapons" value={featured.length} />
            <StatPill label="Meta Entries" value={meta.length} />
            <StatPill label="Pro Players" value={players.length} />
            <StatPill label="Latest Intel" value={news.length} />
          </div>
        </div>
      </section>

      {/* Meta */}
      <section className="container-shell py-14">
        <div className="flex items-end justify-between gap-4 mb-6">
          <div>
            <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Current Meta</p>
            <h2 className="section-title">Top Ranked Weapons</h2>
          </div>
          <Link href="/meta" className="text-sm text-gray-300 hover:text-white flex items-center gap-1">Full rankings <ArrowRight className="h-4 w-4" /></Link>
        </div>
        {meta.length === 0 ? (
          <div className="panel p-8 text-gray-400">No published meta rankings yet. Add rankings in the Admin Control Center to display them here.</div>
        ) : (
          <div className="grid md:grid-cols-2 gap-4">
            {meta.slice(0, 6).map((m: any) => (
              <Link key={`${m.weapon?.id}-${m.rank_position}`} href={`/weapons/${m.weapon?.slug}`} className="panel panel-hover p-4 flex items-center gap-4">
                <TierBadge tier={m.tier} />
                <div className="flex-1 min-w-0">
                  <div className="font-semibold text-white truncate">{m.weapon?.name || "Unknown weapon"}</div>
                  <div className="text-xs text-gray-400 mt-1">{m.weapon?.category?.name || "Weapon"} · Score {m.meta_score ?? "—"} · Popularity {m.popularity ?? "—"}</div>
                </div>
                <div className="text-right">
                  <div className="text-xs text-gray-500">Rank</div>
                  <div className="font-display text-xl font-bold">#{m.rank_position}</div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Featured weapons */}
      <section className="container-shell pb-14">
        <div className="flex items-end justify-between gap-4 mb-6">
          <div>
            <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Arsenal</p>
            <h2 className="section-title">Featured Weapons</h2>
          </div>
          <Link href="/weapons" className="text-sm text-gray-300 hover:text-white flex items-center gap-1">All weapons <ArrowRight className="h-4 w-4" /></Link>
        </div>
        {featured.length === 0 ? (
          <div className="panel p-8 text-gray-400">No published weapons yet. Create weapons in the Admin Control Center.</div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {featured.map((w: any) => (
              <Link key={w.id} href={`/weapons/${w.slug}`} className="panel panel-hover overflow-hidden">
                <div className="aspect-[16/10] bg-gradient-to-br from-[#1f1f23] to-[#101012] flex items-center justify-center border-b border-line">
                  {w.image_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={w.image_url} alt={w.name} className="w-full h-full object-cover" />
                  ) : (
                    <Crosshair className="h-12 w-12 text-red/60" />
                  )}
                </div>
                <div className="p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs text-red font-semibold uppercase tracking-wider">{w.category?.name || "Weapon"}</span>
                    {w.meta?.tier && <span className="text-xs font-bold text-gray-200">{w.meta.tier}-TIER</span>}
                  </div>
                  <h3 className="font-display text-xl font-bold mt-2 text-white">{w.name}</h3>
                  <p className="text-sm text-gray-400 mt-2 line-clamp-2">{w.description || "No description provided."}</p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Loadouts + Players */}
      <section className="container-shell pb-14 grid lg:grid-cols-2 gap-8">
        <div>
          <div className="flex items-end justify-between gap-4 mb-6">
            <div>
              <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Builds</p>
              <h2 className="section-title text-2xl">Popular Loadouts</h2>
            </div>
            <Link href="/loadouts" className="text-sm text-gray-300 hover:text-white">View all</Link>
          </div>
          <div className="space-y-3">
            {loadouts.length === 0 && <div className="panel p-6 text-gray-400">No published loadouts yet.</div>}
            {loadouts.map((l: any) => (
              <Link key={l.id} href={`/loadouts/${l.slug}`} className="panel panel-hover p-4 flex items-center justify-between gap-4">
                <div>
                  <div className="font-semibold text-white">{l.name}</div>
                  <div className="text-xs text-gray-400 mt-1">{l.weapon?.name || "Weapon"} {l.playstyle ? `· ${l.playstyle}` : ""}</div>
                </div>
                <div className="text-xs text-gray-400">{l.community_rating ? `★ ${l.community_rating}` : "Loadout"}</div>
              </Link>
            ))}
          </div>
        </div>
        <div>
          <div className="flex items-end justify-between gap-4 mb-6">
            <div>
              <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Pros</p>
              <h2 className="section-title text-2xl">Pro Players</h2>
            </div>
            <Link href="/players" className="text-sm text-gray-300 hover:text-white">View all</Link>
          </div>
          <div className="space-y-3">
            {players.length === 0 && <div className="panel p-6 text-gray-400">No published player profiles yet.</div>}
            {players.map((p: any) => (
              <Link key={p.id} href={`/players/${p.slug}`} className="panel panel-hover p-4 flex items-center gap-4">
                <div className="h-10 w-10 rounded-full bg-red/15 border border-red/30 flex items-center justify-center font-bold text-red">
                  {p.display_name?.slice(0, 1) || "P"}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-semibold text-white truncate">{p.display_name}</div>
                  <div className="text-xs text-gray-400 mt-1">{p.team?.name || "Independent"} · {p.input_device || "Settings"}</div>
                </div>
                {p.is_verified && <span className="badge-green">Verified</span>}
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* News */}
      <section className="container-shell pb-20">
        <div className="flex items-end justify-between gap-4 mb-6">
          <div>
            <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Intel Feed</p>
            <h2 className="section-title">Latest News & Patches</h2>
          </div>
          <Link href="/news" className="text-sm text-gray-300 hover:text-white flex items-center gap-1">All intel <ArrowRight className="h-4 w-4" /></Link>
        </div>
        {news.length === 0 ? (
          <div className="panel p-8 text-gray-400">No published news yet.</div>
        ) : (
          <div className="grid md:grid-cols-3 gap-4">
            {news.map((n: any) => (
              <Link key={n.id} href={`/news/${n.slug}`} className="panel panel-hover overflow-hidden">
                <div className="aspect-[16/9] bg-[#111114] border-b border-line flex items-center justify-center">
                  {n.cover_image_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={n.cover_image_url} alt={n.title} className="w-full h-full object-cover" />
                  ) : (
                    <Newspaper className="h-10 w-10 text-red/50" />
                  )}
                </div>
                <div className="p-4">
                  <div className="text-xs text-red font-semibold uppercase tracking-wider">{n.category?.name || "Intel"}</div>
                  <h3 className="font-semibold text-white mt-2 line-clamp-2">{n.title}</h3>
                  <p className="text-sm text-gray-400 mt-2 line-clamp-2">{n.excerpt || ""}</p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
