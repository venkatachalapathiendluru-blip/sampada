import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { EnquiryForm } from "@/components/marketing/enquiry-form";
import { InlineAlert } from "@/components/ui/kit";

export const metadata = {
  title: "Contact | EDR GROUPS PVT LTD",
  description: "Send a consented enquiry to the EDR GROUPS PVT LTD team.",
};

export default function ContactPage() {
  return (
    <>
      <Navbar />
      <main id="main">
        <section className="border-b border-forest-100 bg-hero-mesh surface-glow">
          <div className="container-shell py-14 sm:py-18 lg:py-20">
            <p className="eyebrow">Contact us</p>
            <h1 className="display-title mt-4 max-w-4xl">Get in touch with <span className="gradient-text">our team.</span></h1>
            <p className="mt-6 max-w-2xl text-lg leading-relaxed text-slateInk">
              Tell us what you are looking for and we will follow up with the available project details.
            </p>
          </div>
        </section>

        <section className="section">
          <div className="container-shell grid gap-10 lg:grid-cols-[0.85fr_1.15fr]">
            <div>
              <h2 className="font-display text-2xl font-semibold">Let’s talk</h2>
              <div className="mt-5 space-y-4 text-sm leading-relaxed text-slateInk">
                <p>
                  Share a few details and our team will reach out to help you with the right
                  project, pricing information, and next steps.
                </p>
                <p>
                  Already a customer or partner? <Link href="/login" className="font-semibold text-emeraldBrand underline decoration-forest-200 underline-offset-2">Sign in to your dashboard</Link> for the fastest support.
                </p>
              </div>
              <div className="mt-6">
                <InlineAlert tone="info">
                  For your safety, please don’t share bank or card details in this form. We’ll guide
                  you through any next steps securely.
                </InlineAlert>
              </div>
              <div className="mt-6 rounded-3xl bg-mintSoft/60 p-6">
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-slateInk">Where we operate</p>
                <p className="mt-2 font-display text-xl font-semibold">Andhra Pradesh, India</p>
                <p className="mt-1 text-sm text-slateInk">Exact project locations are shared after verification.</p>
              </div>
              <div className="mt-4 space-y-2 text-sm text-slateInk">
                <p><span className="font-semibold text-ink">Response time:</span> We typically respond within 1 business day.</p>
              </div>
            </div>
            <EnquiryForm />
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
