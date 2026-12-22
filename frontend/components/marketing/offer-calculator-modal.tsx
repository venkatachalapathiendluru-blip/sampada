"use client";

import { X } from "lucide-react";
import { useEffect } from "react";
import { PlanCalculator } from "@/components/marketing/plan-calculator";

export function OfferCalculatorModal({ open, amount, onClose }: { open: boolean; amount?: number; onClose: () => void }) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="offer-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="offer-calculator-title" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <div className="offer-calculator-card">
        <div className="offer-modal-accent" />
        <div className="flex items-start justify-between gap-4 border-b border-forest-100 bg-white/90 px-5 py-4 sm:px-7">
          <div>
            <p className="eyebrow">Explore the proposal</p>
            <h2 id="offer-calculator-title" className="mt-2 font-display text-2xl font-semibold text-ink sm:text-3xl">See the numbers for your amount.</h2>
            <p className="mt-1 text-sm text-slateInk">Illustrative figures for review. Final terms always require written approval.</p>
          </div>
          <button type="button" onClick={onClose} aria-label="Close calculator" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-forest-100 text-slateInk transition hover:border-forest-200 hover:bg-mintSoft hover:text-forest-800"><X size={18} /></button>
        </div>
        <div className="max-h-[calc(100dvh-145px)] overflow-y-auto bg-[#fbfaf7] p-4 sm:p-6">
          <PlanCalculator initialAmount={amount} />
        </div>
      </div>
    </div>
  );
}
