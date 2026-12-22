"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AdminAuthProvider, useAdminAuth } from "@/components/AdminAuth";
import {
  LayoutDashboard, Crosshair, Paperclip, BarChart3, Swords, Users, Newspaper,
  Image as ImageIcon, Inbox, ScrollText, Settings, RefreshCw, LogOut, Shield, Menu
} from "lucide-react";
import { useState } from "react";

const nav = [
  { href: "/admin", label: "Dashboard", icon: LayoutDashboard },
  { href: "/admin/weapons", label: "Weapons", icon: Crosshair },
  { href: "/admin/stats", label: "Weapon Stats", icon: BarChart3 },
  { href: "/admin/attachments", label: "Attachments", icon: Paperclip },
  { href: "/admin/loadouts", label: "Loadouts", icon: Swords },
  { href: "/admin/meta", label: "Meta Rankings", icon: BarChart3 },
  { href: "/admin/players", label: "Players", icon: Users },
  { href: "/admin/news", label: "News / Patches", icon: Newspaper },
  { href: "/admin/media", label: "Media", icon: ImageIcon },
  { href: "/admin/submissions", label: "Submissions", icon: Inbox },
  { href: "/admin/sync", label: "Sync / Import", icon: RefreshCw },
  { href: "/admin/audit", label: "Audit Logs", icon: ScrollText },
  { href: "/admin/settings", label: "Settings", icon: Settings },
];

function Shell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAdminAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  if (pathname === "/admin/login") return <>{children}</>;
  if (loading) return <div className="min-h-screen flex items-center justify-center text-gray-400">Loading admin...</div>;
  if (!user) return <div className="min-h-screen flex items-center justify-center text-gray-400">Redirecting to login...</div>;

  return (
    <div className="min-h-screen bg-[#0a0a0b] text-white">
      <div className="flex">
        <aside className={`fixed inset-y-0 left-0 z-50 w-72 bg-[#101012] border-r border-line transform transition-transform md:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
          <div className="h-16 px-5 flex items-center gap-3 border-b border-line">
            <div className="h-9 w-9 rounded bg-red flex items-center justify-center"><Shield className="h-5 w-5" /></div>
            <div>
              <div className="font-display font-bold tracking-wider">ADEL ADMIN</div>
              <div className="text-[10px] tracking-[0.2em] text-red">CONTROL CENTER</div>
            </div>
          </div>
          <nav className="p-3 space-y-1 overflow-y-auto h-[calc(100vh-8rem)]">
            {nav.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link key={item.href} href={item.href} onClick={() => setOpen(false)} className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-sm ${active ? "bg-red/15 text-white border border-red/30" : "text-gray-300 hover:bg-white/5 hover:text-white border border-transparent"}`}>
                  <Icon className="h-4 w-4 text-red" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-line bg-[#101012]">
            <div className="text-sm font-medium truncate">{user.name}</div>
            <div className="text-xs text-gray-500 truncate">{user.email}</div>
          </div>
        </aside>

        <div className="md:ml-72 flex-1 min-w-0">
          <header className="sticky top-0 z-30 h-16 border-b border-line bg-[#0a0a0bcc] backdrop-blur flex items-center justify-between px-4 md:px-6">
            <div className="flex items-center gap-3">
              <button className="md:hidden btn-secondary !px-2" onClick={() => setOpen(!open)}><Menu className="h-4 w-4" /></button>
              <div className="text-sm text-gray-400">ADEL WARZONE INTELLIGENCE <span className="text-gray-600">/</span> <span className="text-white">Admin</span></div>
            </div>
            <div className="flex items-center gap-2">
              <Link href="/" className="btn-ghost text-sm">View Site</Link>
              <button onClick={logout} className="btn-secondary !px-3"><LogOut className="h-4 w-4" /> <span className="hidden sm:inline">Logout</span></button>
            </div>
          </header>
          <main className="p-4 md:p-6">{children}</main>
        </div>
      </div>
      {open && <button className="fixed inset-0 bg-black/50 z-40 md:hidden" onClick={() => setOpen(false)} aria-label="Close menu" />}
    </div>
  );
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <AdminAuthProvider><Shell>{children}</Shell></AdminAuthProvider>;
}
