import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";

export const metadata = { title: "Terms | EDR GROUPS PVT LTD", description: "General terms for using the EDR GROUPS PVT LTD website and services." };

export default function TermsPage() {
  return <><Navbar /><main id="main"><section className="section"><div className="container-shell max-w-3xl"><p className="eyebrow">Terms</p><h1 className="display-title mt-4">Website and enquiry terms.</h1><p className="mt-6 text-lg leading-relaxed text-slateInk">Property information on this website is shared for guidance and is subject to verification. Availability, pricing, ownership, approvals and any proposed offer terms must be confirmed in writing with EDR GROUPS PVT LTD before you proceed.</p><p className="mt-5 leading-relaxed text-slateInk">The proposed cashback arrangement is not a deposit, investment product, guarantee or unconditional payment commitment. It applies only if eligibility, approvals, funding arrangements and complete written terms are confirmed.</p></div></section></main><Footer /></>;
}
