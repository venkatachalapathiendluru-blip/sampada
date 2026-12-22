"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, LoadingBlock } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { OwnerLiability } from "@/lib/types";

export default function OwnerCashbackPage() {
  const { data, loading, error, reload } = useApi<OwnerLiability[]>("/owner/cashback-liabilities/");

  return (
    <PortalShell area="owner" title="Cashback governance" subtitle="Scheduled liabilities by due date">
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data && data.length === 0 ? (
        <EmptyState title="No scheduled liabilities" description="Liabilities appear once cashback schedules are generated." />
      ) : null}
      {data && data.length > 0 ? (
        <div className="space-y-5">
          <DataTable head={["Due date", "Instalments", "Amount"]}>
            {data.map((row) => (
              <tr key={row.due_date} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{formatDate(row.due_date)}</td>
                <td className="px-5 py-4 text-sm">{row.count}</td>
                <td className="px-5 py-4 font-semibold">{formatINR(row.amount)}</td>
              </tr>
            ))}
          </DataTable>
          <p className="text-xs leading-relaxed text-slateInk">
            Obligations are grouped by due date. Approvals and disbursements are recorded with separate
            actors and are visible in the audit trail.
          </p>
        </div>
      ) : null}
    </PortalShell>
  );
}
