import Link from "next/link";
import { ArrowRight, FileCheck2, LockKeyhole, Scale, ShieldCheck } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";

export const metadata = {
  title: "Proposed cashback offer terms | EDR GROUPS PVT LTD",
  description: "Important information about EDR GROUPS PVT LTD's proposed 24-month cashback arrangement.",
};

const safeguards = [
  [FileCheck2, "Selected properties only", "Eligibility may depend on the property, purchase structure, approvals and written terms. Not every property qualifies."],
  [Scale, "Terms before commitment", "The responsible legal entity, funding arrangements, payment conditions, exclusions and complete terms must be identified in writing before any offer is accepted."],
  [ShieldCheck, "Not a guarantee", "This is a proposed commercial arrangement, not a deposit, investment product, assured return or unconditional payment commitment."],
  [LockKeyhole, "No offer-specific collection", "EDR GROUPS PVT LTD does not collect money specifically under this proposed offer until legal review, funding arrangements and written terms are approved."],
];

export default function OfferTermsPage() {
  return <>
    <Navbar />
    <main id="main">
      <section className="border-b border-forest-100 bg-hero-mesh surface-glow"><div className="container-shell py-14 sm:py-20"><p className="eyebrow">Proposed offer · read before proceeding</p><h1 className="display-title mt-4 max-w-4xl">Own Your Property. Explore Our 24-Month Cashback Offer.</h1><p className="mt-6 max-w-2xl text-lg leading-relaxed text-slateInk">This page explains a proposed arrangement associated with selected property purchases. It is for information and discussion only until the responsible legal entity, approvals, funding arrangements and written terms are confirmed.</p><div className="mt-8 flex flex-wrap gap-3"><Link href="/calculator" className="btn-primary">Open calculator <ArrowRight size={15} /></Link><Link href="/contact" className="btn-secondary">Ask our team</Link></div></div></section>
      <section className="section"><div className="container-shell grid gap-12 lg:grid-cols-[.85fr_1.15fr] lg:items-start"><div><p className="eyebrow">Proposed structure</p><h2 className="section-title mt-3">A 25-month schedule, including the cooling period.</h2><p className="mt-5 leading-relaxed text-slateInk">The proposed structure is designed to be reviewed alongside the property documents and final written offer terms.</p></div><div className="space-y-3">{[["01", "Eligible selected property", "Purchase an eligible selected property after reviewing its details and applicable terms."], ["02", "Proposed amount", "The proposed cashback amount is calculated from the eligible purchase amount, subject to eligibility and written approval."], ["03", "One-month cooling period", "A proposed one-month cooling period applies before any proposed instalment schedule begins."], ["04", "24 proposed instalments", "The proposed schedule contains 24 monthly instalments, with the final instalment adjusted for rounding."], ["05", "25 months total", "The proposed schedule totals 25 months when the cooling period is included."]].map(([number, title, text]) => <article key={number} className="rounded-2xl border border-forest-100 bg-white p-5 shadow-[0_10px_28px_rgba(7,61,46,.05)]"><div className="flex gap-4"><span className="font-display text-sm text-champagneDeep">{number}</span><div><h3 className="font-display text-lg font-semibold text-ink">{title}</h3><p className="mt-1 text-sm leading-relaxed text-slateInk">{text}</p></div></div></article>)}</div></div></section>
      <section className="section bg-parchment"><div className="container-shell"><p className="eyebrow">Important safeguards</p><h2 className="section-title mt-3 max-w-2xl">Review the property and the offer independently.</h2><div className="mt-8 grid gap-5 md:grid-cols-2">{safeguards.map(([Icon, title, text]) => <article key={title as string} className="rounded-2xl border border-champagne/30 bg-white p-6"><Icon size={22} className="text-emeraldBrand" /><h3 className="mt-5 font-display text-xl font-semibold text-ink">{title as string}</h3><p className="mt-2 text-sm leading-relaxed text-slateInk">{text as string}</p></article>)}</div></div></section>
      <section className="section"><div className="container-shell"><div className="rounded-3xl border border-forest-100 bg-forest-950 p-7 text-white sm:p-10"><p className="eyebrow eyebrow-light">Publication requirements</p><h2 className="mt-3 max-w-2xl font-display text-3xl font-medium sm:text-4xl">Complete written terms must be available before launch.</h2><p className="mt-5 max-w-2xl leading-relaxed text-white/70">Before this proposed offer is published as an active customer offer, EDR GROUPS PVT LTD must identify the actual responsible legal entity, eligibility rules, exclusions, payment conditions, funding arrangements, approvals and the full terms and conditions. Until then, this page remains informational only.</p><Link href="/contact" className="btn-gold mt-8">Contact EDR GROUPS PVT LTD <ArrowRight size={15} /></Link></div></div></section>
    </main>
    <Footer />
  </>;
}
