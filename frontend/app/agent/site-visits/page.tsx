"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/format";
import type { SiteVisit } from "@/lib/types";

export default function AgentSiteVisitsPage() {
  const { data, loading, error, reload } = useApi<SiteVisit[]>("/agent/site-visits/");
  const [lead, setLead] = useState("");
  const [project, setProject] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [location, setLocation] = useState("");
  const [message, setMessage] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api("/agent/site-visits/", { method: "POST", body: { lead: Number(lead), project: Number(project), starts_at: new Date(startsAt).toISOString(), meeting_location: location } });
      setLead(""); setProject(""); setStartsAt(""); setLocation(""); setMessage("Site visit scheduled."); reload();
    } catch (err) { setMessage(err instanceof Error ? err.message : "Could not schedule the visit."); }
  }

  return (
    <PortalShell area="agent" title="Site visits" subtitle="Plan thoughtful property visits for your assigned customers">
      <div className="space-y-7">
        <form onSubmit={submit} className="card grid gap-4 p-6 sm:grid-cols-2">
          <div className="sm:col-span-2"><h2 className="font-display text-xl font-semibold">Schedule a visit</h2><p className="mt-1 text-sm text-slateInk">Use the lead and project IDs from your lead workspace. The system prevents overlapping appointments.</p></div>
          {message ? <div className="sm:col-span-2"><InlineAlert tone={message.includes("scheduled") ? "success" : "danger"}>{message}</InlineAlert></div> : null}
          <label className="text-sm font-semibold text-slateInk">Lead ID<input required type="number" min="1" className="field mt-1" value={lead} onChange={(e) => setLead(e.target.value)} /></label>
          <label className="text-sm font-semibold text-slateInk">Project ID<input required type="number" min="1" className="field mt-1" value={project} onChange={(e) => setProject(e.target.value)} /></label>
          <label className="text-sm font-semibold text-slateInk">Date and time<input required type="datetime-local" className="field mt-1" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} /></label>
          <label className="text-sm font-semibold text-slateInk">Meeting location<input className="field mt-1" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Project entrance / office" /></label>
          <button className="btn-primary w-fit sm:col-span-2">Schedule site visit</button>
        </form>
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No site visits yet" description="Scheduled customer visits will appear here." /> : null}
        {data && data.length > 0 ? <DataTable head={["Project", "Lead", "When", "Location", "Status"]}>{data.map((visit) => <tr key={visit.id} className="hover:bg-emerald-50/60"><td className="px-5 py-4 font-semibold">{visit.project_name}</td><td className="px-5 py-4 text-sm">#{visit.lead}</td><td className="px-5 py-4 text-sm">{formatDate(visit.starts_at)}</td><td className="px-5 py-4 text-sm text-slateInk">{visit.meeting_location || "—"}</td><td className="px-5 py-4"><StatusBadge status={visit.status} /></td></tr>)}</DataTable> : null}
      </div>
    </PortalShell>
  );
}
