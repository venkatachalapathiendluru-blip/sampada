"use client";

import Link from "next/link";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, ErrorState, LoadingBlock, StatCard, StatusBadge, InlineAlert } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { AgentDashboard } from "@/lib/types";

export default function AgentOverviewPage() {
  const { data, loading, error, reload } = useApi<AgentDashboard>("/agent/dashboard/");

  return (
    <PortalShell
      area="agent"
      title={data ? `Partner ${data.agent_code || ""}`.trim() : "Partner overview"}
      subtitle="Referrals, leads and commission status"
      actions={<Link href="/agent/leads" className="btn-secondary">Add a lead</Link>}
    >
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data ? (
        <div className="space-y-7">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Referrals" value={String(data.referral_count)} hint="Total submitted" accent />
            <StatCard label="Converted" value={String(data.converted_referrals)} hint="Successfully converted" />
            <StatCard label="Leads" value={String(data.lead_count)} hint="Visible leads" />
            <StatCard label="Verification" value={data.verification_status.replaceAll("_", " ")} hint={data.agent_code || "No agent code"} />
          </div>

          <InlineAlert tone="warning">{data.commission_status_note}</InlineAlert>

          <section>
            <div className="mb-3 flex items-center justify-between gap-3">
              <h2 className="font-display text-xl font-semibold">Commission entries</h2>
              <span className="rounded-full bg-amber-50 px-3 py-1 text-[11px] font-bold text-amber-800 ring-1 ring-amber-100">Policy-gated</span>
            </div>
            {data.commission_entries.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-amber-200 bg-gradient-to-b from-amber-50/60 to-white p-8 text-center text-sm text-slateInk">
                No commission entries yet. Payouts remain disabled pending an approved policy.
              </div>
            ) : (
              <DataTable head={["Purchase", "Amount", "Status", "Reference", "Created"]}>
                {data.commission_entries.map((entry) => (
                  <tr key={entry.id} className="hover:bg-emerald-50/60">
                    <td className="px-5 py-4 text-sm">{entry.purchase || "—"}</td>
                    <td className="px-5 py-4 font-semibold">{formatINR(entry.amount)}</td>
                    <td className="px-5 py-4"><StatusBadge status={entry.status} /></td>
                    <td className="px-5 py-4 text-sm text-slateInk">{entry.reference || "—"}</td>
                    <td className="px-5 py-4 text-sm text-slateInk">{formatDate(entry.created_at)}</td>
                  </tr>
                ))}
              </DataTable>
            )}
          </section>
        </div>
      ) : null}
    </PortalShell>
  );
}
