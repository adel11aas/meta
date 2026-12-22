import Link from "next/link";
import { serverApi } from "@/lib/server-api";

export default async function NewsPage() {
  const data = await serverApi<any>("/public/news");
  const items = data?.items || [];
  return (
    <div className="container-shell py-10">
      <p className="text-red text-sm font-semibold tracking-wider uppercase mb-2">Intel Feed</p>
      <h1 className="section-title">News & Patch Notes</h1>
      <p className="text-gray-400 mt-2 mb-8">Published updates, patch notes, and Warzone intelligence.</p>
      {items.length === 0 ? <div className="panel p-8 text-gray-400">No published news yet.</div> : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((n: any) => (
            <Link key={n.id} href={`/news/${n.slug}`} className="panel panel-hover overflow-hidden">
              <div className="aspect-[16/9] bg-[#111114] border-b border-line">
                {n.cover_image_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={n.cover_image_url} alt={n.title} className="w-full h-full object-cover" />
                ) : null}
              </div>
              <div className="p-4">
                <div className="text-xs text-red font-semibold uppercase tracking-wider">{n.category?.name || "Intel"}</div>
                <h2 className="font-semibold text-white mt-2 line-clamp-2">{n.title}</h2>
                <p className="text-sm text-gray-400 mt-2 line-clamp-3">{n.excerpt || ""}</p>
                <div className="text-xs text-gray-500 mt-3">{n.published_at ? new Date(n.published_at).toLocaleDateString() : ""}</div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
