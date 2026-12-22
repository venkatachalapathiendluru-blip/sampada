"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu, X } from "lucide-react";
import { Brand } from "@/components/brand";
import { portalForRole, useAuth } from "@/lib/auth";

const links = [
  { href: "/projects", label: "Projects" },
  { href: "/about", label: "About us" },
  { href: "/how-it-works", label: "Our services" },
  { href: "/calculator", label: "Cashback calculator" },
  { href: "/about#why-edr", label: "Why EDR" },
  { href: "/contact", label: "Contact" },
];

export function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => setOpen(false), [pathname]);

  return (
    <header className={`edr-navbar sticky top-0 z-50 transition-all duration-300 ${scrolled ? "is-scrolled" : "is-top"}`}>
      <div className="edr-navbar-ribbon" />
      <nav className="container-shell flex h-[72px] items-center justify-between gap-4" aria-label="Main">
        <Brand />
        <div className="hidden items-center gap-1 lg:flex">
          {links.map((link) => {
            const active = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`relative rounded-full px-3.5 py-2 text-sm font-medium transition-all duration-200 ${
                  active
                    ? "bg-mint text-forest-800 shadow-[inset_0_0_0_1px_rgba(63,138,109,.18)]"
                    : "text-slateInk hover:bg-mintSoft hover:text-forest-800"
                }`}
              >
                {link.label}
                {active ? <span className="absolute inset-x-4 -bottom-[1px] h-[2px] rounded-full bg-gradient-to-r from-emeraldBrand to-champagne" /> : null}
              </Link>
            );
          })}
        </div>
        <div className="hidden items-center gap-3 lg:flex">
          {user ? (
            <>
              <Link href={portalForRole(user.role)} className="btn-secondary min-h-[42px]">
                My dashboard
              </Link>
              <button onClick={logout} className="rounded-full px-3 py-2 text-sm font-medium text-slateInk transition hover:bg-rose-50 hover:text-rose-700">
                Sign out
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="rounded-full px-3 py-2 text-sm font-medium text-slateInk transition hover:bg-mintSoft hover:text-forest-800">
                Sign in
              </Link>
              <Link href="/register" className="btn-primary min-h-[42px]">
                Create account
              </Link>
            </>
          )}
        </div>
        <button
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-forest-100 bg-white text-forest-800 shadow-sm transition hover:border-forest-200 hover:bg-mintSoft lg:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          aria-controls="mobile-nav"
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <X size={20} /> : <Menu size={20} />}
        </button>
      </nav>
      {open ? (
        <div id="mobile-nav" className="border-t border-forest-100 bg-white/96 backdrop-blur-lg lg:hidden">
          <div className="container-shell flex flex-col gap-1 py-4">
            {links.map((link) => (
              <Link key={link.href} href={link.href} className={`rounded-xl px-3 py-2.5 text-sm font-medium transition ${pathname === link.href ? "bg-mint text-forest-800" : "text-slateInk hover:bg-mintSoft"}`}>
                {link.label}
              </Link>
            ))}
            <div className="mt-3 flex flex-col gap-2 border-t border-forest-100 pt-4">
              {user ? (
                <>
                  <Link href={portalForRole(user.role)} className="btn-primary">My dashboard</Link>
                  <button onClick={logout} className="btn-secondary">Sign out</button>
                </>
              ) : (
                <>
                  <Link href="/login" className="btn-secondary">Sign in</Link>
                  <Link href="/register" className="btn-primary">Create account</Link>
                </>
              )}
            </div>
          </div>
        </div>
      ) : null}
    </header>
  );
}
