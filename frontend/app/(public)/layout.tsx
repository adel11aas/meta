import Link from "next/link";
import { Crosshair, BarChart3, Users, Newspaper, Wrench, Shield, Search } from "lucide-react";

const nav = [
  { href: "/weapons", label: "Weapons", icon: Crosshair },
  { href: "/meta", label: "Meta", icon: BarChart3 },
  { href: "/loadouts", label: "Loadouts", icon: Wrench },
  { href: "/players", label: "Pro Players", icon: Users },
  { href: "/news", label: "Intel / News", icon: Newspaper },
];

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-line/80 bg-[#0a0a0bcc] backdrop-blur">
        <div className="container-shell h-16 flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-3">
            <div className="h-9 w-9 rounded bg-red flex items-center justify-center shadow-glow">
              <Shield className="h-5 w-5 text-white" />
            </div>
            <div className="leading-none">
              <div className="font-display text-xl font-bold tracking-wider text-white">ADEL</div>
              <div className="text-[10px] tracking-[0.25em] text-red font-semibold">WARZONE INTELLIGENCE</div>
            </div>
          </Link>
          <nav className="hidden md:flex items-center gap-1">
            {nav.map((item) => {
              const Icon = item.icon;
              return (
                <Link key={item.href} href={item.href} className="px-3 py-2 text-sm text-gray-300 hover:text-white hover:bg-white/5 rounded-md flex items-center gap-2">
                  <Icon className="h-4 w-4 text-red" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="flex items-center gap-2">
            <Link href="/search" className="btn-secondary !px-3"><Search className="h-4 w-4" /><span className="hidden sm:inline">Search</span></Link>
          </div>
        </div>
        <div className="md:hidden border-t border-line/60">
          <div className="container-shell py-2 flex gap-2 overflow-x-auto">
            {nav.map((item) => (
              <Link key={item.href} href={item.href} className="px-3 py-1.5 text-xs text-gray-300 bg-white/5 rounded-md whitespace-nowrap">{item.label}</Link>
            ))}
          </div>
        </div>
      </header>
      <main>{children}</main>
      <footer className="border-t border-line mt-16">
        <div className="container-shell py-10 grid md:grid-cols-3 gap-8 text-sm">
          <div>
            <div className="font-display text-2xl font-bold">ADEL <span className="text-red">WARZONE</span></div>
            <p className="text-gray-400 mt-3 max-w-sm">Professional Warzone intelligence platform. Weapon data, meta rankings, loadouts, and pro settings — managed through a secure admin control center.</p>
          </div>
          <div>
            <div className="font-semibold text-white mb-3">Platform</div>
            <div className="space-y-2 text-gray-400">
              <div><Link href="/weapons" className="hover:text-white">Weapons</Link></div>
              <div><Link href="/meta" className="hover:text-white">Meta Rankings</Link></div>
              <div><Link href="/loadouts" className="hover:text-white">Loadouts</Link></div>
              <div><Link href="/players" className="hover:text-white">Pro Players</Link></div>
            </div>
          </div>
          <div>
            <div className="font-semibold text-white mb-3">Operations</div>
            <div className="space-y-2 text-gray-400">
              <div><Link href="/news" className="hover:text-white">News & Patch Notes</Link></div>
              <div><Link href="/compare" className="hover:text-white">Weapon Compare</Link></div>
            </div>
          </div>
        </div>
        <div className="border-t border-line/60 py-4 text-xs text-gray-500">
          <div className="container-shell flex flex-wrap justify-between gap-2">
            <span>© {new Date().getFullYear()} ADEL WARZONE INTELLIGENCE. All rights reserved.</span>
            <span>Data shown as verified/community/manual per record. Not affiliated with Activision.</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
