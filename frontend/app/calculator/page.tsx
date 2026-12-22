import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { PlanCalculator } from "@/components/marketing/plan-calculator";

export const metadata = { title: "Proposed cashback calculator | EDR GROUPS PVT LTD", description: "Illustrative calculator for EDR GROUPS PVT LTD's proposed 24-month cashback arrangement." };

export default function CalculatorPage() {
  return <><Navbar /><main id="main" className="bg-ivory"><section className="border-b border-forest-100 bg-hero-mesh"><div className="container-shell py-14 sm:py-20"><p className="eyebrow">Proposed offer</p><h1 className="display-title mt-4 max-w-4xl">Explore the proposed 24-month cashback arrangement.</h1><p className="mt-6 max-w-2xl text-lg leading-relaxed text-slateInk">Use this illustrative calculator for eligible property purchase amounts. It is not a quotation, guarantee or unconditional payment commitment.</p><Link href="/offer-terms" className="btn-secondary mt-7">Read Offer Terms</Link></div></section><section className="section"><div className="container-shell"><PlanCalculator /></div></section></main><Footer /></>;
}
