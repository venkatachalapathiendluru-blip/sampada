"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/format";
import type { Lead } from "@/lib/types";

export default function AdminLeadsPage() {
  const { data, loading, error, reload } = useApi<Lead[]>("/admin/leads/");
  const [leadId, setLeadId] = useState("");
  const [agentId, setAgentId] = useState("");
  const [message, setMessage] = useState("");
  async function assign() {
    if (!leadId || !agentId) return;
    try { await api(`/admin/leads/${leadId}/assign/`, { method: "POST", body: { agent: Number(agentId), reassign: true, notes: "Assigned from lead queue" } }); setMessage("Lead ownership updated and recorded in history."); setLeadId(""); setAgentId(""); reload(); }
    catch (err) { setMessage(err instanceof Error ? err.message : "Could not assign the lead."); }
  }
  return (
    <PortalShell area="admin" title="Lead queue" subtitle="Review consented enquiries and assign ownership with an audit trail">
      <div className="space-y-7">
        {message ? <InlineAlert tone={message.includes("updated") ? "success" : "danger"}>{message}</InlineAlert> : null}
        <div className="card flex flex-wrap items-end gap-3 p-5">
          <label className="text-sm font-semibold text-slateInk">Lead ID<input className="field mt-1 w-32" type="number" min="1" value={leadId} onChange={(e) => setLeadId(e.target.value)} /></label>
          <label className="text-sm font-semibold text-slateInk">Agent user ID<input className="field mt-1 w-40" type="number" min="1" value={agentId} onChange={(e) => setAgentId(e.target.value)} /></label>
          <button className="btn-primary" onClick={assign} disabled={!leadId || !agentId}>Assign lead</button>
          <p className="basis-full text-xs text-slateInk">Reassignment is explicit and preserved in assignment history. Only verified agent accounts are accepted.</p>
        </div>
        {loading ? <LoadingBlock rows={5} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No leads in the queue" description="New consented enquiries and agent referrals will appear here." /> : null}
        {data && data.length > 0 ? <DataTable head={["Lead", "Interest", "Source", "Owner", "Priority", "Status", "Added"]}>{data.map((lead) => <tr key={lead.id} className="hover:bg-emerald-50/60"><td className="px-5 py-4 font-semibold">{lead.full_name}<span className="mt-1 block text-xs font-normal text-slateInk">{lead.phone}</span></td><td className="px-5 py-4 text-sm">{lead.interested_project_name || "—"}</td><td className="px-5 py-4 text-sm">{lead.source}</td><td className="px-5 py-4 text-sm">{lead.assigned_agent_label || "Unassigned"}</td><td className="px-5 py-4 text-sm">{lead.priority || "NORMAL"}</td><td className="px-5 py-4"><StatusBadge status={lead.status} /></td><td className="px-5 py-4 text-sm text-slateInk">{formatDate(lead.created_at)}</td></tr>)}</DataTable> : null}
      </div>
    </PortalShell>
  );
}
