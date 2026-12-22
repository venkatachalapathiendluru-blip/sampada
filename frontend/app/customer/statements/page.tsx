"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/format";
import { formatStatementSummary } from "@/lib/statement-summary";
import type { AccountStatement } from "@/lib/types";

export default function CustomerStatementsPage() {
  const { data, loading, error, reload } = useApi<AccountStatement[]>("/customer/statements/");

  return (
    <PortalShell area="customer" title="Statements" subtitle="Periodic account summaries">
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data && data.length === 0 ? (
        <EmptyState
          title="No statements yet"
          description="Account statements are generated periodically once there is activity to report."
        />
      ) : null}
      {data && data.length > 0 ? (
        <DataTable head={["Period", "Status", "Summary", "Created"]}>
          {data.map((statement) => (
            <tr key={statement.public_id} className="hover:bg-emerald-50/60">
              <td className="px-5 py-4 font-semibold">{formatDate(statement.period_start)} – {formatDate(statement.period_end)}</td>
              <td className="px-5 py-4"><StatusBadge status={statement.status} /></td>
              <td className="px-5 py-4 text-sm text-slateInk">{formatStatementSummary(statement.summary)}</td>
              <td className="px-5 py-4 text-sm text-slateInk">{formatDate(statement.created_at)}</td>
            </tr>
          ))}
        </DataTable>
      ) : null}
    </PortalShell>
  );
}
