import Link from "next/link";
import { notFound } from "next/navigation";
import { Crosshair, ArrowLeft } from "lucide-react";
import { serverApi } from "@/lib/server-api";

function StatRow({ label, value }: { label: string; value: any }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-line/50 last:border-0">
      <span className="text-gray-400 text-sm">{label}</span>
      <span className="text-white font-semibold text-sm">{value ?? "—"}</span>
    </div>
  );
}

export default async function WeaponDetailPage({ params }: { params: { slug: string } }) {
  const data = await serverApi<any>(`/public/weapons/${params.slug}`);
  if (!data?.weapon) return notFound();
  const w = data.weapon;
  const s = data.current_stats;
  const attachments = data.attachments || [];
  const loadouts = data.loadouts || [];
  const history = data.stats_history || [];

  return (
    <div className="container-shell py-10">
      <Link href="/weapons" className="inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white mb-6"><ArrowLeft className="h-4 w-4" /> Back to weapons</Link>
      <div className="grid lg:grid-cols-2 gap-8">
        <div className="panel overflow-hidden">
          <div className="aspect-[16/10] bg-[#111114] border-b border-line flex items-center justify-center">
            {w.image_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={w.image_url} alt={w.name} className="w-full h-full object-cover" />
            ) : <Crosshair className="h-20 w-20 text-red/50" />}
          </div>
          <div className="p-6">
            <div className="flex flex-wrap items-center gap-2 mb-3">
              <span className="badge-red">{w.category?.name || "Weapon"}</span>
              {w.meta?.tier && <span className="badge-gray">Meta: {w.meta.tier} Tier</span>}
              {w.game?.name && <span className="badge-gray">{w.game.name}</span>}
            </div>
            <h1 className="font-display text-4xl font-bold">{w.name}</h1>
            <p className="text-gray-400 mt-4 leading-relaxed">{w.description || "No description provided."}</p>
            <div className="mt-6 flex gap-3">
              <Link href={`/compare?ids=${w.slug}`} className="btn-secondary">Compare</Link>
              <Link href={`/loadouts?weapon=${w.slug}`} className="btn-secondary">Loadouts</Link>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <div className="panel p-6">
            <h2 className="font-display text-2xl font-bold mb-4">Current Statistics</h2>
            {!s ? <p className="text-gray-400">No statistics recorded yet.</p> : (
              <div>
                <StatRow label="Damage" value={s.damage} />
                <StatRow label="Headshot Multiplier" value={s.headshot_multiplier} />
                <StatRow label="Fire Rate (RPM)" value={s.fire_rate_rpm} />
                <StatRow label="Bullet Velocity (m/s)" value={s.bullet_velocity_mps} />
                <StatRow label="ADS Time (ms)" value={s.ads_time_ms} />
                <StatRow label="Reload Time (s)" value={s.reload_time_s} />
                <StatRow label="Sprint to Fire (ms)" value={s.sprint_to_fire_ms} />
                <StatRow label="Magazine Size" value={s.magazine_size} />
                <StatRow label="Recoil Pattern" value={s.recoil_pattern} />
                <StatRow label="Source" value={s.source ? `${s.source}${s.verified ? " (verified)" : " (unverified)"}` : "—"} />
              </div>
            )}
          </div>

          <div className="panel p-6">
            <h2 className="font-display text-2xl font-bold mb-4">Compatible Attachments</h2>
            {attachments.length === 0 ? <p className="text-gray-400">No compatible attachments published.</p> : (
              <div className="grid sm:grid-cols-2 gap-3">
                {attachments.map((a: any) => (
                  <div key={a.id} className="bg-[#101012] border border-line rounded-lg p-3">
                    <div className="text-xs text-red font-semibold uppercase">{a.slot?.name || "Attachment"}</div>
                    <div className="font-semibold text-white mt-1">{a.name}</div>
                    {a.unlock_requirements && <div className="text-xs text-gray-500 mt-1">Unlock: {a.unlock_requirements}</div>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-8 mt-8">
        <div className="panel p-6">
          <h2 className="font-display text-2xl font-bold mb-4">Recommended Loadouts</h2>
          {loadouts.length === 0 ? <p className="text-gray-400">No published loadouts for this weapon.</p> : (
            <div className="space-y-3">
              {loadouts.map((l: any) => (
                <Link key={l.id} href={`/loadouts/${l.slug}`} className="block p-3 rounded-lg bg-[#101012] border border-line hover:border-red/40">
                  <div className="font-semibold text-white">{l.name}</div>
                  <div className="text-xs text-gray-400 mt-1">{l.playstyle || "General"} · {l.share_code}</div>
                </Link>
              ))}
            </div>
          )}
        </div>
        <div className="panel p-6">
          <h2 className="font-display text-2xl font-bold mb-4">Stats History</h2>
          {history.length === 0 ? <p className="text-gray-400">No historical stat versions.</p> : (
            <div className="space-y-3">
              {history.map((h: any) => (
                <div key={h.id} className="p-3 rounded-lg bg-[#101012] border border-line">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm text-white font-semibold">{h.is_current ? "Current" : "Historical"} version</span>
                    <span className="text-xs text-gray-500">{h.effective_date ? new Date(h.effective_date).toLocaleDateString() : "—"}</span>
                  </div>
                  <div className="text-xs text-gray-400 mt-1">DMG {h.damage ?? "—"} · RPM {h.fire_rate_rpm ?? "—"} · ADS {h.ads_time_ms ?? "—"}ms · Source: {h.source}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
