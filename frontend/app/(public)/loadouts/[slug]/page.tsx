import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { serverApi } from "@/lib/server-api";

export default async function LoadoutDetailPage({ params }: { params: { slug: string } }) {
  const l = await serverApi<any>(`/public/loadouts/${params.slug}`);
  if (!l || l.detail) return notFound();
  return (
    <div className="container-shell py-10">
      <Link href="/loadouts" className="inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white mb-6"><ArrowLeft className="h-4 w-4" /> Back to loadouts</Link>
      <div className="panel p-6 md:p-8">
        <div className="text-xs text-red font-semibold uppercase tracking-wider">{l.weapon?.name || "Weapon"}</div>
        <h1 className="font-display text-4xl font-bold mt-2">{l.name}</h1>
        <p className="text-gray-400 mt-3 max-w-3xl">{l.description || "No description provided."}</p>
        <div className="mt-4 flex flex-wrap gap-2 text-sm">
          {l.playstyle && <span className="badge-gray">Playstyle: {l.playstyle}</span>}
          <span className="badge-gray">Share code: {l.share_code}</span>
        </div>

        <div className="grid md:grid-cols-2 gap-8 mt-8">
          <div>
            <h2 className="font-display text-2xl font-bold mb-4">Attachments</h2>
            {(l.attachments || []).length === 0 ? <p className="text-gray-400">No attachments configured.</p> : (
              <div className="space-y-3">
                {l.attachments.map((a: any) => (
                  <div key={a.id} className="bg-[#101012] border border-line rounded-lg p-3">
                    <div className="text-xs text-red font-semibold uppercase">{a.slot?.name}</div>
                    <div className="text-white font-semibold mt-1">{a.name}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <div className="space-y-6">
            <div>
              <h2 className="font-display text-2xl font-bold mb-4">Perks</h2>
              {(l.perks || []).length === 0 ? <p className="text-gray-400">No perks listed.</p> : (
                <ul className="space-y-2 text-gray-300">{l.perks.map((p: any, i: number) => <li key={i} className="bg-[#101012] border border-line rounded-lg px-3 py-2">{String(p)}</li>)}</ul>
              )}
            </div>
            <div>
              <h2 className="font-display text-2xl font-bold mb-4">Equipment</h2>
              {(l.equipment || []).length === 0 ? <p className="text-gray-400">No equipment listed.</p> : (
                <ul className="space-y-2 text-gray-300">{l.equipment.map((e: any, i: number) => <li key={i} className="bg-[#101012] border border-line rounded-lg px-3 py-2">{String(e)}</li>)}</ul>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
