import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";

export const metadata = { title: "Privacy | EDR GROUPS PVT LTD", description: "How EDR GROUPS PVT LTD handles enquiry information." };

export default function PrivacyPage() {
  return <><Navbar /><main id="main"><section className="section"><div className="container-shell max-w-3xl"><p className="eyebrow">Privacy</p><h1 className="display-title mt-4">Your enquiry information stays focused.</h1><p className="mt-6 text-lg leading-relaxed text-slateInk">Information submitted through an enquiry form is used to respond to your property request, coordinate follow-up and maintain the relevant business record.</p><p className="mt-5 leading-relaxed text-slateInk">We do not ask for money through the public enquiry form. Contact our team if you have questions about how your information is handled.</p></div></section></main><Footer /></>;
}
