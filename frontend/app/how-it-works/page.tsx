import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { Reveal } from "@/components/ui/reveal";
import { ArrowRight, Eye, FileCheck2, Lock, Users } from "lucide-react";

const roles = [
  { icon: Users, title: "Property seekers", text: "Share what you are looking for and review suitable opportunities." },
  { icon: Eye, title: "Property owners", text: "Present your property clearly to people looking in the region." },
  { icon: FileCheck2, title: "Developers", text: "Build structured partnerships with a local property team." },
  { icon: Lock, title: "Our team", text: "Keep conversations, documents and next steps organised." },
];

export const metadata = {
  title: "How it works | EDR GROUPS PVT LTD",
  description: "The EDR GROUPS PVT LTD process: review, site visit, document verification and clear next steps.",
};

export default function HowItWorksPage() {
  return (
    <>
      <Navbar />
      <main id="main">
        <section className="border-b border-forest-100 bg-parchment">
          <div className="container-shell py-14 sm:py-18 lg:py-20">
            <p className="eyebrow">How it works</p>
            <h1 className="display-title mt-4 max-w-4xl">A clear path from enquiry to your next property decision.</h1>
            <p className="mt-6 max-w-2xl text-lg leading-relaxed text-slateInk">
              What to expect at each stage, from the first conversation to a well-informed next step.
            </p>
          </div>
        </section>

        <section className="section">
          <div className="container-shell grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
            <Reveal>
              <p className="eyebrow">The journey</p>
              <h2 className="section-title mt-3">Five steps, with a clear record.</h2>
              <p className="mt-4 leading-relaxed text-slateInk">
                From the first enquiry to a site visit and document review, the key steps are visible and recorded.
              </p>
              <div className="mt-8 rounded-2xl border border-forest-100 bg-mintSoft/60 p-6">
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-slateInk">What to expect</p>
                <p className="mt-3 font-display text-2xl font-semibold leading-snug text-ink">
                  Clear steps, separate checks, written records.
                </p>
                <p className="mt-3 text-sm leading-relaxed text-slateInk">
                  Payments and approvals are handled by different people and kept on record.
                </p>
              </div>
            </Reveal>
            <Reveal delay={0.1}>
              <div className="space-y-3">{[
                ["01", "Tell us what you need", "Share your preferred location, property type and timeline."],
                ["02", "Review opportunities", "We share available project information and answer your questions."],
                ["03", "Visit and understand", "Arrange a site visit and discuss the details that matter to you."],
                ["04", "Review documents", "Take time to review the available property and title information."],
                ["05", "Choose your next step", "Proceed when the information is clear and the decision feels right."],
              ].map(([number, title, text]) => <div key={number} className="flex gap-4 rounded-2xl border border-forest-100 bg-white p-5"><span className="font-display text-sm text-champagneDeep">{number}</span><div><h3 className="font-display text-lg font-semibold text-ink">{title}</h3><p className="mt-1 text-sm leading-relaxed text-slateInk">{text}</p></div></div>)}</div>
            </Reveal>
          </div>
        </section>

        <section className="section bg-mintSoft/50">
          <div className="container-shell">
            <Reveal>
              <p className="eyebrow">Built for every role</p>
              <h2 className="section-title mt-3 max-w-2xl">Each person sees exactly what they should.</h2>
            </Reveal>
            <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {roles.map(({ icon: Icon, title, text }, index) => (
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
          <div className="container-shell">
            <div className="grid gap-8 rounded-2xl border border-forest-100 bg-white p-8 sm:p-10 lg:grid-cols-2">
              <div>
                <p className="eyebrow">Built-in controls</p>
                <h2 className="section-title mt-3">Checks that are part of the process.</h2>
                <p className="mt-4 leading-relaxed text-slateInk">
                  Important actions are verified and recorded so records stay consistent.
                </p>
                <Link href="/contact" className="btn-primary mt-7">
                  Talk to our team <ArrowRight size={16} />
                </Link>
              </div>
              <ul className="space-y-3">
                {[
                  "Secure sign-in and role-based access for every account",
                  "The person who records information cannot verify the same record",
                  "Property details are reviewed before they are shared publicly",
                  "Key steps are checked by the system before they are saved",
                  "Sensitive actions are written to an audit trail",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-3 rounded-xl bg-mintSoft/60 p-4 text-sm text-ink">
                    <Lock size={16} className="mt-0.5 shrink-0 text-emeraldBrand" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
