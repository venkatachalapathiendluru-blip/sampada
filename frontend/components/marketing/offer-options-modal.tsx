"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, X } from "lucide-react";
import { useEffect } from "react";

export function OfferOptionsModal({ open, onClose }: { open: boolean; onClose: () => void }) {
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
    <div className="offer-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="offer-modal-title" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <div className="offer-modal-card">
        <div className="offer-modal-accent" />
        <div className="p-6 sm:p-8">
          <div className="flex items-start justify-between gap-6">
            <div>
              <p className="eyebrow">Before you continue</p>
              <h2 id="offer-modal-title" className="mt-3 font-display text-3xl font-semibold leading-tight text-ink sm:text-4xl">Here’s what the proposal means.</h2>
              <p className="mt-4 max-w-xl text-sm leading-relaxed text-slateInk">This is a separate arrangement that may apply to selected properties. We keep the terms clear and discuss them with you before you make a decision.</p>
            </div>
            <button type="button" onClick={onClose} aria-label="Close offer options" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-forest-100 text-slateInk transition hover:border-forest-200 hover:bg-mintSoft hover:text-forest-800"><X size={18} /></button>
          </div>

          <div className="mt-7 grid gap-3 sm:grid-cols-3">
            {["Only selected properties", "Reviewed before approval", "Written terms first"].map((item) => <div key={item} className="offer-option"><CheckCircle2 size={17} className="mt-0.5 shrink-0 text-emeraldBrand" /><span>{item}</span></div>)}
          </div>

          <div className="mt-6 rounded-2xl border border-champagne/40 bg-[#fffaf0] p-4 text-sm leading-relaxed text-slateInk">
            <strong className="font-semibold text-ink">A useful distinction:</strong> the figures are illustrative only. Eligibility, approvals, funding and final payment terms must be confirmed in writing. This is not a guaranteed return, deposit or investment product.
          </div>

          <div className="mt-7 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <Link href="/offer-terms" onClick={onClose} className="btn-secondary">Read the full terms <ArrowRight size={15} /></Link>
            <Link href="/contact" onClick={onClose} className="btn-primary">Talk to EDR GROUPS PVT LTD <ArrowRight size={15} /></Link>
          </div>
        </div>
      </div>
    </div>
  );
}
