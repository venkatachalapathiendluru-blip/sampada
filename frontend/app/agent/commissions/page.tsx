"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { CommissionEntry } from "@/lib/types";

export default function AgentCommissionsPage() {
  const { data, loading, error, reload } = useApi<{ entries: CommissionEntry[]; note: string }>("/agent/commissions/");

  return (
    <PortalShell area="agent" title="Commissions" subtitle="Status of commission entries">
      <div className="space-y-6">
        {loading ? <LoadingBlock rows={3} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data ? (
          <>
            <InlineAlert tone="warning">{data.note}</InlineAlert>
            {data.entries.length === 0 ? (
              <EmptyState title="No commission entries" description="Entries appear when a referred purchase is approved under an active commission policy." />
            ) : (
              <DataTable head={["Purchase", "Amount", "Status", "Reference", "Created"]}>
                {data.entries.map((entry) => (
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
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
