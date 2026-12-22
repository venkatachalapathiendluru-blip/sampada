"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { InlineAlert } from "@/components/ui/kit";

export function EnquiryForm({ projectSlug, projectName }: { projectSlug?: string; projectName?: string }) {
  const [form, setForm] = useState({ full_name: "", phone: "", email: "", message: "" });
  const [consent, setConsent] = useState(false);
  const [state, setState] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [error, setError] = useState("");

  function update(key: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!consent) {
      setState("error");
      setError("Please give consent to be contacted so we can respond to your enquiry.");
      return;
    }
    setState("loading");
    setError("");
    try {
      await api("/public/enquiries/", {
        method: "POST",
        auth: false,
        body: { ...form, project: projectSlug || undefined, consent_to_contact: true },
      });
      setState("done");
      setForm({ full_name: "", phone: "", email: "", message: "" });
      setConsent(false);
    } catch (err) {
      setState("error");
      setError(err instanceof Error ? err.message : "We could not submit your enquiry. Please try again.");
    }
  }

  if (state === "done") {
    return (
      <div className="card p-7">
        <InlineAlert tone="success">
          Thank you! We’ve received your enquiry. Our team will reach out to you soon with the
          details you need.
        </InlineAlert>
        <p className="mt-3 text-xs text-slateInk">Your information is kept secure and used only to respond to this enquiry.</p>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="card space-y-4 p-7">
      <div>
        <h3 className="font-display text-xl font-semibold">Get details from our team</h3>
        <p className="mt-1 text-sm text-slateInk">
          {projectName ? `Interested in ${projectName}? ` : ""}Share your details and we’ll get back to you shortly.
        </p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="text-sm font-semibold text-slateInk">
          Full name
          <input required className="field mt-1" placeholder="Your name" value={form.full_name} onChange={(e) => update("full_name", e.target.value)} />
        </label>
        <label className="text-sm font-semibold text-slateInk">
          Phone number
          <input required type="tel" inputMode="tel" pattern="[0-9+()\-\s]{7,20}" title="Enter a valid phone number" className="field mt-1" placeholder="e.g. 98765 43210" value={form.phone} onChange={(e) => update("phone", e.target.value)} />
        </label>
      </div>
      <label className="block text-sm font-semibold text-slateInk">
        Email <span className="font-normal text-slateInk/70">(optional)</span>
        <input type="email" className="field mt-1" placeholder="you@example.com" value={form.email} onChange={(e) => update("email", e.target.value)} />
      </label>
      <label className="block text-sm font-semibold text-slateInk">
        How can we help? <span className="font-normal text-slateInk/70">(optional)</span>
        <textarea className="field field-textarea mt-1" rows={3} placeholder="Tell us what you’re looking for, preferred location, or any questions…" value={form.message} onChange={(e) => update("message", e.target.value)} />
      </label>
      <label className="flex items-start gap-3 rounded-2xl bg-mintSoft p-3 text-xs text-slateInk">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4 accent-emeraldBrand" />
        <span>I agree to be contacted about this enquiry. Your details stay private and secure.</span>
      </label>
      {state === "error" ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
      <button type="submit" disabled={state === "loading"} className="btn-primary w-full disabled:opacity-60">
        {state === "loading" ? "Sending…" : "Get a callback"}
      </button>
      <p className="text-center text-[11px] text-slateInk/80">No spam. No obligation.</p>
    </form>
  );
}
