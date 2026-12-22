"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { CheckCircle2, MapPin } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { EnquiryForm } from "@/components/marketing/enquiry-form";
import { Badge, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api, ApiError } from "@/lib/api";
import { titleCase } from "@/lib/format";
import type { Project } from "@/lib/types";

export default function ProjectDetailPage() {
  const params = useParams<{ slug: string }>();
  const slug = params?.slug;
  const [project, setProject] = useState<Project | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "missing" | "error">("loading");

  useEffect(() => {
    if (!slug) return;
    let active = true;
    api<Project>(`/public/projects/${slug}/`, { auth: false })
      .then((data) => {
        if (!active) return;
        setProject(data);
        setState("ready");
      })
      .catch((error) => {
        if (!active) return;
        setState(error instanceof ApiError && error.status === 404 ? "missing" : "error");
      });
    return () => {
      active = false;
    };
  }, [slug]);

  return (
    <>
      <Navbar />
      <main id="main">
        {state === "loading" ? (
          <div className="container-shell py-20">
            <LoadingBlock rows={5} />
          </div>
        ) : null}

        {state === "missing" ? (
          <div className="container-shell py-24 text-center">
            <p className="eyebrow">Not found</p>
            <h1 className="mt-3 font-display text-4xl font-semibold">This project is not available.</h1>
            <p className="mt-3 text-slateInk">It may be unpublished or the link may be incorrect.</p>
            <Link href="/projects" className="btn-primary mt-6">Back to projects</Link>
          </div>
        ) : null}

        {state === "error" ? (
          <div className="container-shell py-24 text-center">
            <h1 className="font-display text-3xl font-semibold">We could not load this project.</h1>
            <p className="mt-2 text-slateInk">Please try again in a moment.</p>
            <Link href="/projects" className="btn-secondary mt-6">Back to projects</Link>
          </div>
        ) : null}

        {state === "ready" && project ? (
          <>
            <section className="border-b border-forest-100 bg-hero-mesh">
              <div className="container-shell py-14 sm:py-16">
                <Link href="/projects" className="inline-flex items-center gap-2 rounded-full bg-white/80 px-3 py-1.5 text-xs font-bold uppercase tracking-[0.14em] text-forest-700 ring-1 ring-forest-100 transition hover:bg-white hover:text-emeraldBrand">
                  ← Back to projects
                </Link>
                <div className="mt-6 flex flex-wrap items-center gap-3">
                  <Badge tone="info">{titleCase(project.property_type)}</Badge>
                  <span className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800 ring-1 ring-emerald-100">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                    Details available on request
                  </span>
                </div>
                <h1 className="mt-4 font-display text-4xl font-semibold sm:text-5xl text-ink">{project.name}</h1>
                <p className="mt-3 flex items-center gap-2 text-slateInk">
                  <MapPin size={16} className="text-emeraldBrand" />
                  {project.location}
                </p>
              </div>
            </section>

            <section className="section">
              <div className="container-shell grid gap-10 lg:grid-cols-[1.3fr_0.9fr]">
                <div className="space-y-8">
                  <div className="card p-7">
                    <h2 className="font-display text-2xl font-semibold">About this project</h2>
                    <p className="mt-3 leading-relaxed text-slateInk">
                      {project.description || project.short_description || "Our team can share verified details about this project on request."}
                    </p>
                    <ul className="mt-6 grid gap-3 sm:grid-cols-2">
                      {[
                        "Verified details shared by our team",
                        "Clear property information",
                        "Transparent document review",
                        "Guided support from enquiry to handover",
                      ].map((item) => (
                        <li key={item} className="flex items-start gap-2 text-sm text-slateInk">
                          <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-emeraldBrand" />
                          {item}
                        </li>
                      ))}
                    </ul>
                    <div className="mt-6 grid gap-3 sm:grid-cols-2">
                      <div className="rounded-2xl bg-mintSoft p-4">
                        <p className="text-[11px] font-bold uppercase tracking-wide text-slateInk">Title verification</p>
                        <div className="mt-2"><StatusBadge status={project.verified_title_status} /></div>
                      </div>
                      <div className="rounded-2xl bg-champagneSoft/50 p-4">
                        <p className="text-[11px] font-bold uppercase tracking-wide text-slateInk">Documents</p>
                        <div className="mt-2"><StatusBadge status={project.documents_status} /></div>
                      </div>
                    </div>
                  </div>

                  <div className="card p-7">
                    <h2 className="font-display text-2xl font-semibold">Location</h2>
                    {project.structured_location ? (
                      <div className="mt-3 space-y-1 text-sm text-slateInk">
                        <p>{project.structured_location.address}</p>
                        <p>
                          {[project.structured_location.city, project.structured_location.district, project.structured_location.state, project.structured_location.postal_code]
                            .filter(Boolean)
                            .join(", ")}
                        </p>
                        {!project.structured_location.coordinates_verified ? (
                          <p className="mt-2 text-xs text-slateInk/80">Exact map location is shared after verification.</p>
                        ) : null}
                      </div>
                    ) : (
                      <p className="mt-3 text-sm leading-relaxed text-slateInk">
                        The exact location and directions are shared after verification. Send an enquiry
                        and our team will follow up.
                      </p>
                    )}
                  </div>

                  <div className="card p-7">
                    <h2 className="font-display text-2xl font-semibold">Documents</h2>
                    {project.documents.length === 0 ? (
                      <p className="mt-3 text-sm leading-relaxed text-slateInk">
                        Verified documents will appear here as they’re published. In the meantime, our
                        team can walk you through the available records.
                      </p>
                    ) : (
                      <ul className="mt-4 divide-y divide-forest-50">
                        {project.documents.map((document) => (
                          <li key={document.id} className="flex items-center justify-between py-3 text-sm">
                            <div>
                              <p className="font-semibold">{document.title}</p>
                              <p className="text-xs text-slateInk">{titleCase(document.document_type)}</p>
                            </div>
                            <StatusBadge status={document.verified ? "VERIFIED" : "NOT_VERIFIED"} />
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <div className="card p-7">
                    <div className="flex flex-wrap items-end justify-between gap-3">
                      <div>
                        <p className="eyebrow">Verified inventory</p>
                        <h2 className="mt-2 font-display text-2xl font-semibold">Plots currently shared</h2>
                      </div>
                      <p className="text-xs text-slateInk">Availability changes after staff review.</p>
                    </div>
                    {(project.allocations ?? []).length === 0 ? (
                      <p className="mt-4 text-sm leading-relaxed text-slateInk">Plot-level availability is being updated. Contact the team for the latest verified information.</p>
                    ) : (
                      <div className="mt-5 overflow-x-auto rounded-2xl border border-forest-100">
                        <table className="min-w-full text-left text-sm">
                          <thead className="bg-mintSoft text-xs uppercase tracking-wide text-forest-700">
                            <tr><th className="px-4 py-3">Plot</th><th className="px-4 py-3">Size</th><th className="px-4 py-3">Facing</th><th className="px-4 py-3">Price</th><th className="px-4 py-3">Status</th></tr>
                          </thead>
                          <tbody className="divide-y divide-forest-50 bg-white">
                            {(project.allocations ?? []).map((allocation) => (
                              <tr key={allocation.public_id}>
                                <td className="px-4 py-3 font-semibold">{allocation.plot_number}</td>
                                <td className="px-4 py-3 text-slateInk">{allocation.dimensions || `${allocation.area_sqyd ?? "—"} sq yd`}</td>
                                <td className="px-4 py-3 text-slateInk">{allocation.facing || "On request"}</td>
                                <td className="px-4 py-3 font-semibold">{allocation.total_customer_price ? `₹${Number(allocation.total_customer_price).toLocaleString("en-IN")}` : "On request"}</td>
                                <td className="px-4 py-3"><StatusBadge status={allocation.status} /></td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </div>

                <div className="space-y-4">
                  <EnquiryForm projectSlug={project.slug} projectName={project.name} />
                  <div className="card p-6">
                    <p className="text-sm font-semibold">What happens next</p>
                    <ol className="mt-4 space-y-3 text-sm text-slateInk">
                      {[
                        "Send your enquiry with your preferred details.",
                        "Our team reviews it and shares verified information.",
                        "Visit the site and decide at your own pace.",
                      ].map((step, i) => (
                        <li key={step} className="flex gap-3">
                          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-mint text-[11px] font-bold text-emeraldBrand">{i + 1}</span>
                          <span className="leading-relaxed">{step}</span>
                        </li>
                      ))}
                    </ol>
                    <p className="mt-4 text-xs text-slateInk/80">No spam. No obligation. Your details are handled securely.</p>
                  </div>
                </div>
              </div>
            </section>
          </>
        ) : null}
      </main>
      <Footer />
    </>
  );
}
