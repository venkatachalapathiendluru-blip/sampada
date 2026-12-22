import Link from "next/link";
import { ArrowRight, MapPin } from "lucide-react";
import { Brand } from "@/components/brand";
import { WhatsAppLink } from "@/components/whatsapp-button";

const columns = [
  {
    title: "Explore",
    accent: "bg-emerald-300",
    bar: "bg-emerald-300",
    links: [
      { href: "/projects", label: "Browse properties" },
      { href: "/how-it-works", label: "Our services" },
      { href: "/contact", label: "Contact us" },
    ],
  },
  {
    title: "Company",
    accent: "bg-champagne",
    bar: "bg-champagne",
    links: [
      { href: "/about", label: "About" },
      { href: "/contact", label: "Contact" },
      { href: "/login", label: "Sign in" },
      { href: "/register", label: "Create account" },
      { href: "/terms", label: "Terms" },
      { href: "/privacy", label: "Privacy" },
    ],
  },
  {
    title: "Your account",
    accent: "bg-sky-300",
    bar: "bg-sky-300",
    links: [
      { href: "/customer", label: "Customer dashboard" },
      { href: "/agent", label: "Agent dashboard" },
      { href: "/login", label: "Sign in" },
    ],
  },
];

export function Footer() {
  return (
    <footer className="relative mt-16 text-white sm:mt-20">
      <div className="h-1 w-full bg-gradient-to-r from-forest-800 via-emeraldRich via-50% to-champagne" />
      <div className="relative overflow-hidden bg-[radial-gradient(700px_320px_at_8%_0%,rgba(63,138,109,0.38),transparent_65%),radial-gradient(600px_300px_at_92%_12%,rgba(215,185,122,0.22),transparent_60%),linear-gradient(160deg,#122722_0%,#1c3a30_55%,#23473a_100%)]">
        <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.045)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.045)_1px,transparent_1px)] bg-[length:56px_56px]" />
        <div className="container-shell relative grid gap-10 py-14 lg:grid-cols-[1.15fr_repeat(3,minmax(0,1fr))] lg:gap-12">
          <div>
            <Brand variant="light" />
            <p className="mt-5 max-w-sm font-display text-2xl leading-tight text-white">
              Property decisions, made clearer.
            </p>
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-white/65">
              Residential plots, property marketing and local guidance from a team based in Tirupati.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1.5 text-xs font-medium text-white/80 ring-1 ring-white/15">
                <MapPin size={13} className="text-champagne" /> Andhra Pradesh, India
              </span>
              <Link href="/contact" className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-white/20">
                Talk to our team <ArrowRight size={13} />
              </Link>
            </div>
          </div>

          {columns.map((column) => (
            <div key={column.title}>
              <div className="flex items-center gap-2">
                <span className={`h-2 w-2 rounded-full ${column.accent} shadow-[0_0_12px_currentColor]`} />
                <p className="text-xs font-bold uppercase tracking-[0.14em] text-white/90">{column.title}</p>
              </div>
              <ul className="mt-5 space-y-3">
                {column.links.map((link) => (
                  <li key={link.href}>
                    <Link href={link.href} className="group inline-flex items-center gap-2.5 text-sm text-white/65 transition-all duration-200 hover:translate-x-1 hover:text-white">
                      <span className={`h-[3px] w-[3px] rounded-full transition-all duration-300 group-hover:w-5 ${column.bar}`} />
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="container-shell relative pb-12">
          <div className="relative overflow-hidden rounded-2xl border border-white/15 bg-[linear-gradient(110deg,rgba(63,138,109,0.95),rgba(43,88,69,0.95)_55%,rgba(185,146,69,0.85))] p-6 shadow-[0_18px_40px_rgba(9,25,20,.22)] sm:flex sm:items-center sm:justify-between sm:gap-6 sm:p-8">
            <div className="pointer-events-none absolute -right-12 -top-20 h-56 w-56 rounded-full bg-champagneSoft/20 blur-3xl" />
            <div className="relative">
              <p className="text-xs font-bold uppercase tracking-[0.16em] text-champagneSoft">Let’s find your place</p>
              <h2 className="mt-2 font-display text-2xl font-semibold text-white">Have a project in mind?</h2>
              <p className="mt-2 max-w-xl text-sm leading-relaxed text-white/80">
                Ask about availability, locations or the next step. We’re happy to help.
              </p>
            </div>
            <div className="relative mt-6 flex flex-wrap gap-3 sm:mt-0">
              <Link href="/contact" className="btn-gold sm:whitespace-nowrap">
                Send an enquiry <ArrowRight size={15} />
              </Link>
              <WhatsAppLink className="inline-flex items-center gap-2 rounded-[10px] border border-white/40 bg-white/10 px-4 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/20" />
            </div>
          </div>
        </div>

        <div className="relative border-t border-white/10 bg-[#0f211c]/50">
          <div className="container-shell flex flex-col gap-3 py-6 text-xs leading-relaxed text-white/55 lg:flex-row lg:items-start lg:justify-between">
            <p>© {new Date().getFullYear()} EDR GROUPS PVT LTD.</p>
            <p className="max-w-3xl">
              Property information is shared for guidance and is subject to verification. Please confirm ownership, approvals, pricing and terms with our team before proceeding.
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
}
