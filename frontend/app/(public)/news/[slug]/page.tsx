import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { serverApi } from "@/lib/server-api";

export default async function NewsDetailPage({ params }: { params: { slug: string } }) {
  const n = await serverApi<any>(`/public/news/${params.slug}`);
  if (!n || n.detail) return notFound();
  return (
    <div className="container-shell py-10">
      <Link href="/news" className="inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white mb-6"><ArrowLeft className="h-4 w-4" /> Back to news</Link>
      <article className="panel p-6 md:p-8 max-w-4xl">
        <div className="text-xs text-red font-semibold uppercase tracking-wider">{n.category?.name || "Intel"}</div>
        <h1 className="font-display text-4xl font-bold mt-3">{n.title}</h1>
        <div className="text-sm text-gray-500 mt-3">{n.published_at ? new Date(n.published_at).toLocaleString() : ""} {n.author?.name ? `· ${n.author.name}` : ""}</div>
        {n.cover_image_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={n.cover_image_url} alt={n.title} className="w-full rounded-lg border border-line mt-6 max-h-[420px] object-cover" />
        )}
        {n.excerpt && <p className="text-lg text-gray-300 mt-6">{n.excerpt}</p>}
        <div className="prose prose-invert max-w-none mt-6 text-gray-200 whitespace-pre-wrap leading-relaxed">{n.content}</div>
      </article>
    </div>
  );
}
