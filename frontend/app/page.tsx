"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight, BadgeCheck, Compass, FileCheck2, Handshake, LandPlot, MapPin, Megaphone, MessageCircle, MessagesSquare, ShieldCheck, Sparkles } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { ProjectsGrid } from "@/components/marketing/projects-grid";
import { EnquiryForm } from "@/components/marketing/enquiry-form";
import { OfferOptionsModal } from "@/components/marketing/offer-options-modal";
import { OfferCalculatorModal } from "@/components/marketing/offer-calculator-modal";
import { useState } from "react";

const services = [
  [LandPlot, "Residential plot sales", "Explore residential plot opportunities with clear pricing and property information."],
  [Megaphone, "Property marketing", "Professional property presentation and marketing for owners and developers."],
  [Handshake, "Developer tie-ups", "Connecting developers with prospective buyers through structured partnerships."],
  [Compass, "Land acquisition & resale", "Identifying selected land opportunities for acquisition and resale."],
  [MessagesSquare, "Property consultation", "Local property guidance to help you evaluate your next step in Tirupati."],
];

export default function HomePage() {
  const [offerOpen, setOfferOpen] = useState(false);
  const [calculatorOpen, setCalculatorOpen] = useState(false);
  const [calculatorAmount, setCalculatorAmount] = useState<number | undefined>();
  const openCalculator = (amount?: number) => {
    setCalculatorAmount(amount);
    setCalculatorOpen(true);
  };
  return <>
    <Navbar />
    <main id="main">
      <section className="hero-stage relative min-h-[700px] overflow-hidden bg-forest-950 text-white">
        <Image src="/assets/banners/hero-aerial.jpeg" alt="Aerial view of a landscaped residential layout" fill priority sizes="100vw" className="hero-image object-cover opacity-75" />
        <div className="absolute inset-0 bg-[linear-gradient(90deg,rgba(7,32,25,.9)_0%,rgba(7,32,25,.6)_42%,rgba(7,32,25,.12)_100%)]" />
        <div className="hero-light-wash absolute inset-0" />
        <div className="hero-orb absolute -right-24 top-20 h-72 w-72 rounded-full bg-champagne/20 blur-3xl" />
        <div className="container-shell relative flex min-h-[700px] items-end pb-16 pt-28 lg:pb-24">
          <div className="max-w-3xl animate-rise">
            <p className="eyebrow eyebrow-light">Property, with a local point of view</p>
            <h1 className="mt-6 max-w-3xl font-display text-5xl font-medium leading-[1.03] tracking-[-.04em] text-white sm:text-7xl lg:text-[5.8rem]">Find the place that feels right.</h1>
            <p className="mt-7 max-w-2xl text-lg leading-relaxed text-white/82 sm:text-xl">Residential plots and carefully selected property opportunities in and around Tirupati, with clear information from the first conversation to the next step.</p>
            <div className="mt-9 flex flex-wrap gap-3">
              <Link href="/projects" className="btn-gold">Explore available properties <ArrowRight size={16} /></Link>
              <Link href="/contact" className="btn-ghost inline-flex min-h-[46px] items-center gap-2 rounded-[10px] px-5 text-sm font-semibold">Speak with EDR <ArrowRight size={15} /></Link>
            </div>
            <Link href="/calculator" className="hero-cashback-link" aria-label="Explore the illustrative 100 percent total cashback calculator">
              <span className="hero-cashback-value">100%</span>
              <span className="hero-cashback-copy">
                <strong>Explore proposed total cashback</strong>
                <small>Illustrative only · 25 months total · subject to approval</small>
              </span>
              <ArrowRight size={17} aria-hidden="true" />
            </Link>
          </div>
          <div className="hero-float-card absolute right-6 top-32 hidden w-64 rounded-2xl border border-white/20 bg-white/10 p-5 text-white shadow-2xl backdrop-blur-md xl:block">
            <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-champagneSoft">EDR GROUPS PVT LTD</p>
            <p className="mt-4 font-display text-2xl leading-tight">Local knowledge. Clearer next steps.</p>
            <div className="mt-6 flex items-center justify-between border-t border-white/15 pt-4 text-xs text-white/65"><span>Tirupati · Andhra Pradesh</span><span className="text-champagneSoft">01 / 05</span></div>
          </div>
        </div>
        <div className="absolute bottom-8 right-6 hidden max-w-[220px] border-l border-champagne/70 pl-4 text-sm leading-relaxed text-white/65 lg:block">A considered way to find your place.</div>
      </section>
      <section className="border-b border-[#dce6df] bg-ivory py-5"><div className="container-shell grid gap-5 text-sm text-slateInk sm:grid-cols-3">{[[ShieldCheck, "Verified information"], [FileCheck2, "Clear documentation"], [MessageCircle, "Human guidance"]].map(([Icon, text]) => <div key={text as string} className="flex items-center gap-3"><Icon size={18} className="text-champagneDeep" /><span>{text as string}</span></div>)}</div></section>
      <section className="section bg-white"><div className="container-shell"><div className="welcome-grid"><div><p className="eyebrow">Welcome to EDR GROUPS PVT LTD</p><h2 className="section-title mt-4 max-w-2xl">A more considered way to find your next place.</h2><p className="mt-5 max-w-2xl text-base leading-relaxed text-slateInk">From the first question to the final document check, we keep property conversations simple, useful and grounded in the Tirupati market.</p><div className="mt-7 flex flex-wrap gap-2"><span className="welcome-chip"><MapPin size={14} /> Tirupati, Andhra Pradesh</span><span className="welcome-chip"><LandPlot size={14} /> Residential plots</span><span className="welcome-chip"><Handshake size={14} /> Local partnerships</span></div></div><div className="welcome-proof"><div className="welcome-proof-icon"><Sparkles size={20} /></div><p className="text-xs font-bold uppercase tracking-[.14em] text-champagneDeep">Our promise</p><p className="mt-3 font-display text-2xl leading-tight text-ink">Useful information before a meaningful decision.</p><p className="mt-3 text-sm leading-relaxed text-slateInk">We share what has been reviewed, explain what still needs confirmation and help you choose your next step at your own pace.</p></div></div></div></section>
      <section className="section bg-ivory"><div className="container-shell grid gap-12 lg:grid-cols-[.8fr_1.2fr] lg:items-start"><div><p className="eyebrow">THE EDR APPROACH</p><h2 className="section-title mt-4 max-w-md">Your property journey, built on clarity.</h2><p className="mt-5 max-w-md text-base leading-relaxed text-slateInk">EDR GROUPS PVT LTD operates from Tirupati, bringing together property owners, developers and people looking for a place that fits their lives.</p><Link href="/about" className="btn-primary mt-8">Meet EDR GROUPS PVT LTD <ArrowRight size={15} /></Link><div className="relative mt-10 min-h-[300px] overflow-hidden rounded-[2rem] shadow-card"><Image src="/assets/lifestyle/consultation.jpeg" alt="EDR property consultation with a family" fill sizes="(max-width: 1024px) 100vw, 36vw" className="object-cover" /><div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-forest-950/80 to-transparent p-6 pt-20 text-sm font-semibold text-white">Local guidance, grounded in Tirupati</div></div></div><div className="grid gap-4 sm:grid-cols-2">{services.map(([Icon, title, text], index) => <article key={title as string} className={`group rounded-2xl border border-forest-100 bg-white p-6 shadow-[0_12px_30px_rgba(7,61,46,.06)] transition duration-300 hover:-translate-y-1 hover:border-champagne/70 hover:shadow-card ${index === services.length - 1 ? "sm:col-span-2" : ""}`}><div className="flex items-start justify-between gap-4"><span className="flex h-11 w-11 items-center justify-center rounded-full bg-mintSoft text-forest-800 ring-1 ring-forest-100"><Icon size={21} strokeWidth={1.7} /></span><span className="font-display text-sm text-champagneDeep">0{index + 1}</span></div><h3 className="mt-6 font-display text-xl font-semibold text-ink">{title as string}</h3><p className="mt-2 max-w-sm text-sm leading-relaxed text-slateInk">{text as string}</p></article>)}</div></div></section>
      <section id="projects" className="section bg-white"><div className="container-shell"><div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end"><div><p className="eyebrow">Selected opportunities</p><h2 className="section-title mt-4">Featured properties</h2><p className="mt-4 max-w-xl text-base leading-relaxed text-slateInk">Explore published opportunities with details shared after review. Availability and approvals are confirmed by our team.</p></div><Link href="/projects" className="btn-secondary self-start">View all projects <ArrowRight size={15} /></Link></div><div className="mt-10"><ProjectsGrid limit={3} /></div></div></section>
      <section id="cashback-offer" className="section offer-section overflow-hidden">
        <div className="container-shell">
          <div className="offer-simple-layout">
            <div className="offer-simple-copy">
              <p className="eyebrow">A proposed offer</p>
              <h2 className="section-title mt-4">Proposed 100% cashback, made simple.</h2>
              <p className="mt-4 max-w-xl text-base leading-relaxed text-slateInk">
                For selected eligible purchases, proposed cashback may total the purchase amount. There is a 1-month cooling period, followed by 24 monthly payments—25 months in total.
              </p>
              <div className="offer-simple-facts mt-6">
                <div><span>Proposed total</span><strong>100%</strong></div>
                <div><span>Cooling period</span><strong>1 month</strong></div>
                <div><span>Payment schedule</span><strong>24 months</strong></div>
              </div>
              <div className="mt-6 flex flex-wrap gap-3">
                <button type="button" onClick={() => openCalculator()} className="btn-primary">
                  Calculate my amount <ArrowRight size={15} />
                </button>
                <button type="button" onClick={() => setOfferOpen(true)} className="btn-secondary">
                  How the offer works
                </button>
              </div>
            </div>

            <div className="offer-simple-example">
              <span className="offer-example-pill">Worked example</span>
              <p className="mt-4 text-sm font-semibold text-white/70">Eligible purchase amount</p>
              <h3 className="mt-1 font-display text-3xl font-semibold text-white sm:text-4xl">₹1,00,000</h3>
              <div className="offer-example-total mt-5">
                <span>Proposed total cashback</span>
                <strong>₹1,00,000</strong>
              </div>
              <div className="offer-example-payments mt-3">
                <div><span>First 23 payments</span><strong>₹4,166.67 each</strong></div>
                <div><span>Final payment</span><strong>₹4,166.59</strong></div>
              </div>
              <p className="mt-4 text-xs leading-relaxed text-white/65">
                The final payment is adjusted by ₹0.08 for rounding. Payments are proposed after the cooling period.
              </p>
            </div>
          </div>
          <p className="offer-simple-disclaimer mt-6">
            Illustrative only—not profit, investment return or a guaranteed payment. Eligibility, funding, approvals and final terms must be confirmed in writing.
          </p>
        </div>
      </section>
      <section id="why-edr" className="section bg-forest-950 text-white"><div className="container-shell grid gap-12 lg:grid-cols-[.9fr_1.1fr] lg:items-center"><div><p className="eyebrow eyebrow-light">Why EDR</p><h2 className="mt-4 max-w-lg font-display text-4xl font-medium leading-tight sm:text-5xl">Good property decisions start with good information.</h2><p className="mt-5 max-w-md text-base leading-relaxed text-white/65">A considered approach to property: local knowledge, useful context and a team that keeps the next step clear.</p></div><div className="grid gap-3 sm:grid-cols-2">{[[BadgeCheck,"Transparent property information"],[FileCheck2,"Verified documentation"],[MessageCircle,"Clear communication"],[Sparkles,"Customer-focused support"]].map(([Icon,title]) => <div key={title as string} className="rounded-2xl border border-white/10 bg-white/[.055] p-5"><Icon size={22} className="text-champagneSoft" /><h3 className="mt-6 font-display text-xl">{title as string}</h3><p className="mt-2 text-sm text-white/55">A more confident way to move forward.</p></div>)}</div></div></section>
      <section className="section bg-parchment"><div className="container-shell"><div className="max-w-2xl"><p className="eyebrow">A considered process</p><h2 className="section-title mt-4">From first look to next step.</h2></div><div className="mt-10 grid gap-0 border-y border-[#d5cdbd] md:grid-cols-5">{["Discover properties","Review details","Arrange a site visit","Verify documents","Proceed with clarity"].map((item, i) => <div key={item} className="border-b border-[#d5cdbd] py-5 pr-5 last:border-0 md:border-b-0 md:border-r md:pl-5 md:first:pl-0 md:last:border-r-0"><span className="font-display text-sm text-champagneDeep">0{i + 1}</span><p className="mt-4 max-w-[150px] font-display text-lg leading-tight text-ink">{item}</p></div>)}</div></div></section>
      <section className="section bg-white"><div className="container-shell grid gap-10 lg:grid-cols-[1.05fr_.95fr] lg:items-center"><div className="grid grid-cols-[1.2fr_.8fr] gap-3"><div className="relative min-h-[380px] overflow-hidden rounded-3xl"><Image src="/assets/banners/estate-aerial.jpeg" alt="Aerial view of a green residential estate" fill className="object-cover" /></div><div className="grid gap-3"><div className="relative min-h-[180px] overflow-hidden rounded-3xl"><Image src="/assets/banners/green-layout.jpeg" alt="Illustrative plotted layout near green hills" fill className="object-cover" /></div><div className="relative min-h-[180px] overflow-hidden rounded-3xl"><Image src="/assets/lifestyle/consultation.jpeg" alt="Property consultation with a family" fill className="object-cover" /></div></div></div><div><p className="eyebrow">A local point of view</p><h2 className="section-title mt-4">Property is personal.</h2><p className="mt-5 text-base leading-relaxed text-slateInk">Whether you are searching for a residential plot, exploring a tie-up or evaluating a property opportunity, we help you see the details that matter in Tirupati and across Andhra Pradesh.</p><Link href="/contact" className="btn-primary mt-8">Start a conversation <ArrowRight size={15} /></Link></div></div></section>
      <section className="section bg-parchment"><div className="container-shell"><div className="mx-auto max-w-2xl text-center"><p className="eyebrow">Customer perspective</p><h2 className="section-title mt-4">Good property guidance should feel human.</h2><p className="mt-5 text-base leading-relaxed text-slateInk">We are building EDR around clear conversations and verified experiences. As customer stories are confirmed, they will appear here with the context to make them useful.</p></div><div className="customer-story-card mt-10"><div className="customer-story-mark">“</div><div><p className="font-display text-2xl leading-tight text-ink">Verified customer stories are on their way.</p><p className="mt-3 max-w-2xl text-sm leading-relaxed text-slateInk">Have you worked with our team? Share your experience or ask your next property question—we would be glad to hear from you.</p></div><Link href="/contact" className="btn-secondary shrink-0">Talk to EDR <ArrowRight size={15} /></Link></div></div></section>
      <section className="section bg-ivory"><div className="container-shell grid gap-10 lg:grid-cols-[.75fr_1.25fr] lg:items-start"><div><p className="eyebrow">Let’s talk property</p><h2 className="section-title mt-4">Tell us what you’re looking for.</h2><p className="mt-5 text-base leading-relaxed text-slateInk">Share a few details and our team will help you understand the available options.</p><div className="mt-8 flex items-center gap-2 text-sm text-slateInk"><MapPin size={16} className="text-champagneDeep" /> Tirupati, Andhra Pradesh</div></div><EnquiryForm /></div></section>
    </main>
    <OfferOptionsModal open={offerOpen} onClose={() => setOfferOpen(false)} />
    <OfferCalculatorModal amount={calculatorAmount} open={calculatorOpen} onClose={() => setCalculatorOpen(false)} />
    <Footer />
  </>;
}
