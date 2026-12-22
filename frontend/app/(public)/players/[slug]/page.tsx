import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { serverApi } from "@/lib/server-api";

function Row({ label, value }: { label: string; value: any }) {
  return <div className="flex justify-between gap-4 py-2 border-b border-line/50 last:border-0 text-sm"><span className="text-gray-400">{label}</span><span className="text-white font-medium">{value ?? "—"}</span></div>;
}

export default async function PlayerDetailPage({ params }: { params: { slug: string } }) {
  const p = await serverApi<any>(`/public/players/${params.slug}`);
  if (!p || p.detail) return notFound();
  return (
    <div className="container-shell py-10">
      <Link href="/players" className="inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white mb-6"><ArrowLeft className="h-4 w-4" /> Back to players</Link>
      <div className="panel p-6 md:p-8">
        <div className="flex flex-wrap items-start gap-4 justify-between">
          <div>
            <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Pro Profile</p>
            <h1 className="font-display text-4xl font-bold">{p.display_name}</h1>
            <p className="text-gray-400 mt-2">{p.username ? `@${p.username}` : ""} {p.team?.name ? `· ${p.team.name}` : ""}</p>
          </div>
          {p.is_verified && <span className="badge-green">Verified</span>}
        </div>
        {p.bio && <p className="text-gray-300 mt-6 max-w-3xl">{p.bio}</p>}
        <div className="grid md:grid-cols-2 gap-6 mt-8">
          {(p.settings || []).length === 0 && <div className="text-gray-400">No published settings yet.</div>}
          {(p.settings || []).map((s: any) => (
            <div key={s.id} className="bg-[#101012] border border-line rounded-lg p-5">
              <h2 className="font-display text-xl font-bold mb-3 uppercase">{s.setting_type === "mkb" ? "Mouse & Keyboard" : "Controller"} Settings</h2>
              {s.setting_type === "controller" ? (
                <>
                  <Row label="Horizontal Sensitivity" value={s.horizontal_sensitivity} />
                  <Row label="Vertical Sensitivity" value={s.vertical_sensitivity} />
                  <Row label="ADS Sensitivity" value={s.ads_sensitivity} />
                  <Row label="Aim Response Curve" value={s.aim_response_curve} />
                  <Row label="Deadzone" value={s.deadzone} />
                  <Row label="Button Layout" value={s.button_layout} />
                </>
              ) : (
                <>
                  <Row label="Mouse DPI" value={s.mouse_dpi} />
                  <Row label="Sensitivity" value={s.mouse_sensitivity} />
                  <Row label="ADS Multiplier" value={s.ads_multiplier} />
                  <Row label="Polling Rate" value={s.polling_rate} />
                </>
              )}
              <Row label="FOV" value={s.fov} />
              <Row label="Verified" value={s.verified ? "Yes" : "No"} />
              {s.source_url && <div className="mt-3 text-xs text-gray-500">Source: <a className="text-red hover:underline" href={s.source_url} target="_blank" rel="noreferrer">{s.source_url}</a></div>}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
