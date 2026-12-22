import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";

export default function NotFound() {
  return (
    <>
      <Navbar />
      <main id="main" className="grid min-h-[60vh] place-items-center px-6 py-24 text-center">
        <div>
          <p className="eyebrow">404 — Not found</p>
          <h1 className="mt-3 font-display text-4xl font-semibold">This page isn’t here.</h1>
          <p className="mt-3 text-slateInk">Return to EDR GROUPS PVT LTD and continue exploring.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link href="/" className="btn-primary">Back to home</Link>
            <Link href="/projects" className="btn-secondary">Browse projects</Link>
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}
