import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { Reveal } from "@/components/ui/reveal";
import { Compass, Eye, Handshake, ShieldCheck } from "lucide-react";

const values = [
  { icon: Eye, title: "Transparency", text: "Statuses, amounts, and references are visible in the system." },
  { icon: ShieldCheck, title: "Checks", text: "Important actions use separate review and approval steps." },
  { icon: Compass, title: "Clarity", text: "Schedules and next steps are explained in plain language." },
  { icon: Handshake, title: "Consent", text: "We contact you only when you ask us to and handle details carefully." },
];

export const metadata = {
  title: "About | EDR GROUPS PVT LTD",
  description: "EDR GROUPS PVT LTD connects people with selected property opportunities in Tirupati.",
};

export default function AboutPage() {
  return (
    <>
      <Navbar />
      <main id="main">
        <section className="border-b border-forest-100 bg-hero-mesh surface-glow">
          <div className="container-shell py-14 sm:py-18 lg:py-20">
            <p className="eyebrow">About EDR GROUPS PVT LTD</p>
            <h1 className="display-title mt-4 max-w-4xl">Property decisions should be <span className="gradient-text">easy to understand.</span></h1>
            <p className="mt-6 max-w-2xl text-lg leading-relaxed text-slateInk">
              EDR GROUPS PVT LTD shares project details and clear next steps so you
              can review the information before making a decision.
            </p>
          </div>
        </section>

        <section className="section">
          <div className="container-shell grid gap-12 lg:grid-cols-2 lg:items-start">
            <Reveal>
              <div className="rounded-2xl border border-forest-100 bg-mintSoft/50 p-8">
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-slateInk">How we work</p>
                <p className="mt-4 font-display text-3xl font-semibold leading-snug text-ink">
                  Share verified details. Explain the steps. Keep records clear.
                </p>
                <p className="mt-4 text-sm leading-relaxed text-slateInk">
                  We encourage site visits and confirm project details before they are published.
                </p>
              </div>
            </Reveal>
            <div>
              <p className="eyebrow">What we focus on</p>
              <h2 className="section-title mt-3">Clear information at every step.</h2>
              <p className="mt-4 leading-relaxed text-slateInk">
                Buying property involves many details. We keep project information, documents, and
                next steps visible so customers and teams can see the same record.
              </p>
              <p className="mt-4 leading-relaxed text-slateInk">
                We do not publish unverified sizes, prices, or legal details. Our team can help you
                understand the information available for each opportunity.
              </p>
            </div>
          </div>
        </section>

        <section className="section bg-mintSoft/50">
          <div className="container-shell">
            <Reveal>
              <p className="eyebrow">Values</p>
              <h2 className="section-title mt-3 max-w-2xl">Four commitments in everything we build.</h2>
            </Reveal>
            <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {values.map(({ icon: Icon, title, text }, index) => (
                <Reveal key={title} delay={index * 0.06}>
                  <article className="card h-full p-6">
                    <Icon size={22} className="text-emeraldBrand" />
                    <h3 className="mt-4 font-display text-lg font-semibold">{title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-slateInk">{text}</p>
                  </article>
                </Reveal>
              ))}
            </div>
          </div>
        </section>

        <section className="section">
          <div className="container-shell rounded-2xl border border-forest-100 bg-mintSoft/40 p-8 sm:p-10">
            <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
              <div>
                <h2 className="font-display text-3xl font-semibold">Want to know more?</h2>
                <p className="mt-2 max-w-xl text-slateInk">Browse the projects or contact our team for verified details.</p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Link href="/projects" className="btn-primary">Browse projects</Link>
                <Link href="/contact" className="btn-secondary">Contact us</Link>
              </div>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
