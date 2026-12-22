import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { ProjectsGrid } from "@/components/marketing/projects-grid";

export const metadata = {
  title: "Projects | EDR GROUPS PVT LTD",
  description: "Explore selected EDR GROUPS PVT LTD opportunities. Verified details are published by administrators.",
};

export default function ProjectsPage() {
  return (
    <>
      <Navbar />
      <main id="main">
        <section className="border-b border-forest-100 bg-hero-mesh">
          <div className="container-shell py-14 sm:py-18">
            <p className="eyebrow">Projects</p>
            <h1 className="display-title mt-4 max-w-3xl">Find a property that <span className="gradient-text">fits</span></h1>
            <p className="mt-5 max-w-2xl text-base leading-relaxed text-slateInk">
              Browse projects across Andhra Pradesh. We publish details after they’ve been verified.
            </p>
          </div>
        </section>
        <section className="section">
          <div className="container-shell">
            <ProjectsGrid filterable />
            <div className="mt-12 rounded-xl border border-[#e3e0da] bg-[#f7f6f3] p-7 sm:flex sm:items-center sm:justify-between sm:gap-6">
              <div>
                <h2 className="font-display text-2xl font-semibold text-ink">Need help choosing?</h2>
                <p className="mt-2 text-sm leading-relaxed text-slateInk">Share what you’re looking for and we’ll point you to the right project.</p>
              </div>
              <Link href="/contact" className="btn-primary mt-5 sm:mt-0">Contact us</Link>
            </div>
            <p className="mt-8 max-w-3xl text-xs leading-relaxed text-slateInk">
              Sizes, survey numbers, pricing and legal details are shared only after verification.
            </p>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
