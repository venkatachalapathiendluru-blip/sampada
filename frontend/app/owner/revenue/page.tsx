"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { MiniBars } from "@/components/portal/charts";
import { DataTable, EmptyState, ErrorState, LoadingBlock } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatINR } from "@/lib/format";
import type { OwnerProjectFinancial } from "@/lib/types";

export default function OwnerRevenuePage() {
  const { data, loading, error, reload } = useApi<OwnerProjectFinancial[]>("/owner/project-financials/");

  return (
    <PortalShell area="owner" title="Revenue by project" subtitle="Allocation value and customer counts">
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data && data.length === 0 ? (
        <EmptyState title="No project revenue yet" description="Approved purchases will be summarised by project here." />
      ) : null}
      {data && data.length > 0 ? (
        <div className="space-y-6">
          <div className="card p-6">
            <h2 className="font-display text-xl font-semibold">Allocation value</h2>
            <div className="mt-5">
              <MiniBars data={data.map((row) => ({ label: row.project.split(" ")[0], value: Number(row.allocation_value) }))} />
            </div>
          </div>
          <DataTable head={["Project", "Allocation value", "Customers"]}>
            {data.map((row) => (
              <tr key={row.project} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{row.project}</td>
                <td className="px-5 py-4 font-semibold">{formatINR(row.allocation_value)}</td>
                <td className="px-5 py-4 text-sm">{row.customers}</td>
              </tr>
            ))}
          </DataTable>
        </div>
      ) : null}
    </PortalShell>
  );
}
