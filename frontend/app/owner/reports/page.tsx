"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { MiniBars } from "@/components/portal/charts";
import { DataTable, EmptyState, ErrorState, LoadingBlock } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatINR } from "@/lib/format";
import type { OwnerReport } from "@/lib/types";

function monthLabel(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("en-IN", { month: "short" });
}

export default function OwnerReportsPage() {
  const { data, loading, error, reload } = useApi<OwnerReport>("/owner/reports/");

  return (
    <PortalShell area="owner" title="Reports" subtitle="Monthly purchase volume and disbursements">
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data ? (
        <div className="space-y-7">
          <div className="card p-6">
            <h2 className="font-display text-xl font-semibold">Purchase volume</h2>
            {data.monthly_purchase_volume.length === 0 ? (
              <p className="mt-3 text-sm text-slateInk">No purchase data yet.</p>
            ) : (
              <>
                <div className="mt-5">
                  <MiniBars data={data.monthly_purchase_volume.map((row) => ({ label: monthLabel(row.month), value: Number(row.total) }))} />
                </div>
                <div className="mt-6">
                  <DataTable head={["Month", "Total value", "Purchases"]}>
                    {data.monthly_purchase_volume.map((row) => (
                      <tr key={row.month ?? "unknown"} className="hover:bg-emerald-50/60">
                        <td className="px-5 py-3 text-sm font-semibold">{monthLabel(row.month)} {row.month?.slice(0, 4)}</td>
                        <td className="px-5 py-3 font-semibold">{formatINR(row.total)}</td>
                        <td className="px-5 py-3 text-sm">{row.count}</td>
                      </tr>
                    ))}
                  </DataTable>
                </div>
              </>
            )}
          </div>

          <div>
            <h2 className="mb-3 font-display text-xl font-semibold">Disbursements</h2>
            {data.monthly_disbursements.length === 0 ? (
              <EmptyState title="No disbursements yet" description="Paid cashback instalments will be summarised here by month." />
            ) : (
              <DataTable head={["Month", "Disbursed"]}>
                {data.monthly_disbursements.map((row) => (
                  <tr key={row.month ?? "unknown"} className="hover:bg-emerald-50/60">
                    <td className="px-5 py-3 text-sm font-semibold">{monthLabel(row.month)} {row.month?.slice(0, 4)}</td>
                    <td className="px-5 py-3 font-semibold">{formatINR(row.total)}</td>
                  </tr>
                ))}
              </DataTable>
            )}
          </div>
        </div>
      ) : null}
    </PortalShell>
  );
}
