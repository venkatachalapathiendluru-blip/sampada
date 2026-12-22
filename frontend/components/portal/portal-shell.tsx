"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";
import { Brand } from "@/components/brand";
import { RoleBadge } from "@/components/ui/kit";
import { useAuth } from "@/lib/auth";
import { roleCanAccessPath } from "@/lib/role-access";
import { initials } from "@/lib/format";

type NavItem = { href: string; label: string };

const NAV: Record<string, NavItem[]> = {
  customer: [
    { href: "/customer", label: "Overview" },
    { href: "/customer/purchases", label: "My purchases" },
    { href: "/customer/transactions", label: "Transactions" },
    { href: "/customer/cashback", label: "Cashback plan" },
    { href: "/customer/documents", label: "Documents" },
    { href: "/customer/statements", label: "Statements" },
    { href: "/customer/profile", label: "Profile" },
  ],
  agent: [
    { href: "/agent", label: "Overview" },
    { href: "/agent/leads", label: "My leads" },
    { href: "/agent/site-visits", label: "Site visits" },
    { href: "/agent/referrals", label: "Referrals" },
    { href: "/agent/commissions", label: "Commissions" },
    { href: "/agent/profile", label: "Profile" },
  ],
  admin: [
    { href: "/admin", label: "Overview" },
    { href: "/admin/projects", label: "Projects" },
    { href: "/admin/inventory", label: "Inventory" },
    { href: "/admin/enquiries", label: "Enquiries" },
    { href: "/admin/leads", label: "Lead queue" },
    { href: "/admin/purchases", label: "Purchases" },
    { href: "/admin/payments", label: "Payments" },
    { href: "/admin/cashback", label: "Cashback" },
    { href: "/admin/documents", label: "Documents" },
    { href: "/admin/reconciliations", label: "Reconciliations" },
    { href: "/admin/agents", label: "Agents" },
    { href: "/admin/reports", label: "Reports" },
    { href: "/admin/audit", label: "Audit" },
  ],
  owner: [
    { href: "/owner", label: "Overview" },
    { href: "/owner/reports", label: "Reports" },
    { href: "/owner/revenue", label: "Revenue" },
    { href: "/owner/cashback", label: "Cashback governance" },
    { href: "/owner/audit", label: "Audit overview" },
  ],
  developer: [
    { href: "/developer", label: "Overview" },
  ],
};

export function PortalShell({
  area,
  title,
  subtitle,
  actions,
  children,
}: {
  area: keyof typeof NAV;
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const items = NAV[area].filter(
    (item) => area !== "admin" || (user?.role ? roleCanAccessPath(user.role, item.href) : false),
  );
  const areaLabel = area === "admin" ? "Admin" : area === "owner" ? "Owner" : area === "agent" ? "Partner" : area === "developer" ? "Developer" : "Account";

  return (
    <div className="min-h-screen bg-[linear-gradient(180deg,#f7fbf9_0%,#fbfaf7_100%)] lg:grid lg:grid-cols-[268px_1fr]">
      <aside className="relative hidden min-h-screen flex-col overflow-hidden border-r border-white/10 bg-[linear-gradient(180deg,#18342b_0%,#23493d_45%,#2f6556_100%)] px-5 py-6 text-[#f3f1ec] lg:flex">
        <div className="pointer-events-none absolute -right-16 -top-16 h-48 w-48 rounded-full bg-champagne/15 blur-3xl" />
        <div className="pointer-events-none absolute -left-10 bottom-20 h-40 w-40 rounded-full bg-emerald-300/10 blur-3xl" />
        <Brand variant="light" />
        <div className="mt-8 flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-champagne" />
          <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-white/65">{areaLabel} workspace</p>
        </div>
        <nav className="mt-4 flex flex-1 flex-col gap-1.5" aria-label={`${areaLabel} navigation`}>
          {items.map((item) => {
            const active = pathname === item.href || (item.href !== `/${area}` && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-200 ${
                  active
                    ? "bg-white/14 text-white shadow-[inset_0_1px_0_rgba(255,255,255,.16),0_8px_20px_rgba(0,0,0,.12)]"
                    : "text-white/72 hover:translate-x-0.5 hover:bg-white/8 hover:text-white"
                }`}
              >
                <span className={`h-1.5 w-1.5 rounded-full transition-all ${active ? "bg-champagne scale-125" : "bg-white/30 group-hover:bg-emerald-200"}`} />
                <span>{item.label}</span>
                {active ? <span className="absolute right-2 top-1/2 h-5 w-1 -translate-y-1/2 rounded-full bg-gradient-to-b from-champagne to-emerald-200" /> : null}
              </Link>
            );
          })}
        </nav>
        <div className="mt-6 rounded-2xl border border-white/10 bg-white/6 p-4 backdrop-blur-sm">
          <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-white/50">Signed in as</p>
          <p className="mt-1 truncate text-sm font-semibold text-white">{user?.first_name || user?.username}</p>
          <div className="mt-2"><RoleBadge role={user?.role} /></div>
          <button onClick={logout} className="mt-4 inline-flex items-center text-sm font-medium text-emerald-100/85 transition hover:text-white">
            Sign out
          </button>
        </div>
      </aside>

      <div className="flex min-h-screen flex-col">
        <header className="sticky top-0 z-30 border-b border-forest-100/80 bg-white/85 backdrop-blur-xl">
          <div className="h-1 w-full bg-gradient-to-r from-forest-800 via-emeraldRich to-champagne" />
          <div className="flex items-center justify-between gap-3 px-4 py-4 sm:gap-4 sm:px-5 lg:px-8">
            <div className="flex min-w-0 flex-1 items-center gap-3">
              <button
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-forest-100 bg-white text-forest-800 shadow-sm transition hover:bg-mintSoft lg:hidden"
                aria-label={open ? "Close menu" : "Open menu"}
                aria-expanded={open}
                onClick={() => setOpen((value) => !value)}
              >
                {open ? <X size={19} /> : <Menu size={19} />}
              </button>
              <div className="min-w-0">
                <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-emeraldBrand/80">{areaLabel} portal</p>
                <h1 className="break-words font-display text-xl font-semibold leading-tight text-ink lg:text-[1.75rem]">{title}</h1>
                {subtitle ? <p className="mt-0.5 break-words text-sm text-slateInk">{subtitle}</p> : null}
              </div>
            </div>
            <div className="flex min-w-0 flex-wrap items-center justify-end gap-2 sm:gap-3">
              {actions}
              <div className="hidden items-center gap-3 rounded-2xl border border-forest-100 bg-white/80 px-3 py-2 shadow-sm sm:flex">
                <div className="text-right leading-tight">
                  <p className="text-sm font-semibold text-ink">{user?.username}</p>
                  <div className="mt-1 flex justify-end"><RoleBadge role={user?.role} /></div>
                </div>
                <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-emerald-100 to-amber-100 text-xs font-bold text-forest-800 ring-1 ring-forest-100">
                  {initials(user?.first_name || user?.username)}
                </span>
              </div>
            </div>
          </div>
          {open ? (
            <>
              <button type="button" aria-label="Close navigation" className="fixed inset-0 z-40 bg-forest-900/25 backdrop-blur-[2px] lg:hidden" onClick={() => setOpen(false)} />
              <div className="portal-mobile-drawer absolute inset-x-3 top-[calc(100%+8px)] z-50 grid gap-1 rounded-2xl border border-forest-100 bg-white/98 p-3 shadow-[0_24px_60px_rgba(28,58,48,.18)] backdrop-blur-xl lg:hidden">
                <p className="px-3 pb-2 text-[10px] font-bold uppercase tracking-[0.16em] text-emeraldBrand/80">{areaLabel} workspace</p>
                {items.map((item) => {
                  const active = pathname === item.href || (item.href !== `/${area}` && pathname.startsWith(item.href));
                  return <Link key={item.href} href={item.href} onClick={() => setOpen(false)} className={`rounded-xl px-3 py-2.5 text-sm font-semibold transition ${active ? "bg-mint text-forest-800" : "text-ink/80 hover:bg-mintSoft hover:text-forest-800"}`}>
                    {item.label}
                  </Link>;
                })}
                <button onClick={logout} className="mt-2 rounded-xl border-t border-forest-100 px-3 py-3 text-left text-sm font-semibold text-rose-700 hover:bg-rose-50">
                  Sign out
                </button>
              </div>
            </>
          ) : null}
        </header>
        <main className="flex-1 px-5 py-7 lg:px-8 lg:py-8">{children}</main>
      </div>
    </div>
  );
}
