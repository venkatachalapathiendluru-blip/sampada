"use client";

import Image from "next/image";
import { ShieldCheck } from "lucide-react";

export function HeroVisual() {
  return (
    <div className="w-full">
      <div className="group overflow-hidden rounded-2xl border border-forest-100 bg-white shadow-card transition-all duration-300 hover:-translate-y-1 hover:shadow-[0_20px_40px_rgba(28,58,48,.12)]">
        <div className="relative aspect-[4/3] w-full bg-[#eceae5]">
          <Image
            src="/images/hero-estate.svg"
            alt="Illustrative residential plotted development"
            fill
            priority
            sizes="(max-width: 1024px) 100vw, 52vw"
            className="object-cover transition-transform duration-700 group-hover:scale-[1.02]"
          />
          <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-forest-950/35 to-transparent" />
        </div>
        <div className="flex flex-col items-start gap-2 border-t border-forest-100 bg-gradient-to-r from-white to-mintSoft/50 px-4 py-3 text-sm sm:flex-row sm:items-center sm:justify-between sm:gap-4">
          <p className="text-slateInk">Illustrative project visual</p>
          <p className="flex items-center gap-1.5 font-medium text-emeraldBrand"><ShieldCheck size={15} className="shrink-0" /> Details published after review</p>
        </div>
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-emerald-100 bg-gradient-to-br from-emerald-50 to-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
          <p className="text-xs font-bold uppercase tracking-[0.08em] text-emerald-800">Example plan</p>
          <p className="mt-2 font-display text-xl font-semibold text-ink">₹10,00,000</p>
          <p className="mt-1 text-sm text-slateInk">₹41,666.67 per month for 24 months</p>
        </div>
        <div className="rounded-xl border border-amber-100 bg-gradient-to-br from-amber-50 to-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
          <p className="text-xs font-bold uppercase tracking-[0.08em] text-amber-800">How it works</p>
          <p className="mt-2 text-sm leading-relaxed text-slateInk">1 cooling month, then 24 monthly instalments. Every amount and date is shown up front.</p>
        </div>
      </div>
    </div>
  );
}
