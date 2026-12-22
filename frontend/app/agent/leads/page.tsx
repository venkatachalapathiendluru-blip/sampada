"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/format";
import type { Lead, Project } from "@/lib/types";

const EMPTY = { full_name: "", phone: "", email: "", interested_project: "", message: "" };

export default function AgentLeadsPage() {
  const { data, loading, error, reload } = useApi<Lead[]>("/agent/leads/");
  const { data: projects } = useApi<Project[]>("/public/projects/");
  const [form, setForm] = useState(EMPTY);
  const [consent, setConsent] = useState(false);
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger" | "info">("info");
  const [saving, setSaving] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!consent) {
      setTone("danger");
      setMessage("Contact consent is required to add a lead.");
      return;
    }
    setSaving(true);
    setMessage("");
    try {
      await api("/agent/leads/", {
        method: "POST",
        body: {
          ...form,
          interested_project: form.interested_project ? Number(form.interested_project) : null,
          consent_to_contact: true,
        },
      });
      setTone("success");
      setMessage("Lead added.");
      setForm(EMPTY);
      setConsent(false);
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Could not add the lead.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <PortalShell area="agent" title="My leads" subtitle="Consented prospects you are tracking">
      <div className="space-y-7">
        <form onSubmit={submit} className="card space-y-4 p-6">
          <h2 className="font-display text-xl font-semibold">Add a lead</h2>
          {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-semibold text-slateInk">Full name<input required className="field mt-1" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></label>
            <label className="block text-sm font-semibold text-slateInk">Phone<input required className="field mt-1" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></label>
            <label className="block text-sm font-semibold text-slateInk">Email<input type="email" className="field mt-1" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
            <label className="block text-sm font-semibold text-slateInk">Interested project<select className="field mt-1" value={form.interested_project} onChange={(e) => setForm({ ...form, interested_project: e.target.value })}><option value="">No specific project</option>{(projects ?? []).map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></label>
          </div>
          <label className="block text-sm font-semibold text-slateInk">Notes<textarea className="field field-textarea mt-1" rows={2} value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} /></label>
          <label className="flex items-start gap-3 rounded-2xl bg-mintSoft p-3 text-xs text-slateInk">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4" />
            <span>The lead has consented to being contacted about their enquiry.</span>
          </label>
          <button type="submit" disabled={saving} className="btn-primary disabled:opacity-60">{saving ? "Saving…" : "Add lead"}</button>
        </form>

        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No leads yet" description="Add a consented lead using the form above." /> : null}
        {data && data.length > 0 ? (
          <DataTable head={["Name", "Contact", "Interest", "Source", "Status", "Added"]}>
            {data.map((lead) => (
              <tr key={lead.id} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{lead.full_name}</td>
                <td className="px-5 py-4 text-sm text-slateInk">{lead.phone}{lead.email ? ` · ${lead.email}` : ""}</td>
                <td className="px-5 py-4 text-sm">{lead.interested_project_name || "—"}</td>
                <td className="px-5 py-4 text-sm">{lead.source}</td>
                <td className="px-5 py-4"><StatusBadge status={lead.status} /></td>
                <td className="px-5 py-4 text-sm text-slateInk">{formatDate(lead.created_at)}</td>
              </tr>
            ))}
          </DataTable>
        ) : null}
      </div>
    </PortalShell>
  );
}
