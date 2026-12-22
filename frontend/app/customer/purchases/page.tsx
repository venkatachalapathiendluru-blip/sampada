"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { ApplicationForm } from "@/components/portal/application-form";
import { DataTable, EmptyState, ErrorState, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { Application, Purchase } from "@/lib/types";

export default function CustomerPurchasesPage() {
  const { data, loading, error, reload } = useApi<{ purchases: Purchase[]; applications: Application[] }>("/customer/purchases/");

  return (
    <PortalShell area="customer" title="My purchases" subtitle="Applications, approvals and allocations">
      <div className="space-y-7">
        <ApplicationForm onCreated={reload} />

        {loading ? <LoadingBlock rows={3} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}

        {data ? (
          <>
            <section>
              <h2 className="mb-3 font-display text-xl font-semibold">Approved purchases</h2>
              {data.purchases.length === 0 ? (
                <EmptyState title="No approved purchases yet" description="Once an application is approved, the purchase and its cashback schedule appear here." />
              ) : (
                <DataTable head={["Project", "Amount", "Instalments", "Status", "Approved"]}>
                  {data.purchases.map((purchase) => (
                    <tr key={purchase.public_id} className="hover:bg-emerald-50/60">
                      <td className="px-5 py-4">
                        <p className="font-semibold">{purchase.project_name}</p>
                        <p className="text-xs text-slateInk">{purchase.allocation || "Allocation pending"}</p>
                      </td>
                      <td className="px-5 py-4 font-semibold">{formatINR(purchase.purchase_amount)}</td>
                      <td className="px-5 py-4">{purchase.instalment_count} months</td>
                      <td className="px-5 py-4"><StatusBadge status={purchase.status} /></td>
                      <td className="px-5 py-4 text-sm text-slateInk">{formatDate(purchase.approved_at)}</td>
                    </tr>
                  ))}
                </DataTable>
              )}
            </section>

            <section>
              <h2 className="mb-3 font-display text-xl font-semibold">Applications</h2>
              {data.applications.length === 0 ? (
                <EmptyState title="No applications yet" description="Submit your first application above to begin." />
              ) : (
                <DataTable head={["Project", "Amount", "Status", "Submitted", "Reason"]}>
                  {data.applications.map((application) => (
                    <tr key={application.public_id} className="hover:bg-emerald-50/60">
                      <td className="px-5 py-4 font-semibold">{application.project_name}</td>
                      <td className="px-5 py-4">{formatINR(application.amount)}</td>
                      <td className="px-5 py-4"><StatusBadge status={application.status} /></td>
                      <td className="px-5 py-4 text-sm text-slateInk">{formatDate(application.submitted_at)}</td>
                      <td className="px-5 py-4 text-sm text-slateInk">{application.rejection_reason || "—"}</td>
                    </tr>
                  ))}
                </DataTable>
              )}
            </section>
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
