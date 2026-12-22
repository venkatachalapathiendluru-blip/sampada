"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { downloadFile } from "@/lib/api";
import { formatDate, formatINR } from "@/lib/format";
import type { LegacyPayment, PurchasePayment } from "@/lib/types";

export default function CustomerTransactionsPage() {
  const { data, loading, error, reload } = useApi<{ purchase_payments: PurchasePayment[]; legacy_payments: LegacyPayment[] }>("/customer/transactions/");

  return (
    <PortalShell area="customer" title="Transactions" subtitle="Recorded and verified payments">
      <div className="space-y-7">
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data ? (
          <>
            <section>
              <h2 className="mb-3 font-display text-xl font-semibold">Purchase payments</h2>
              {data.purchase_payments.length === 0 ? (
                <EmptyState title="No purchase payments yet" description="Recorded payments appear here with their verification status." />
              ) : (
                <DataTable head={["Date", "Amount", "Reference", "Mode", "Status", "Verified", "Receipt"]}>
                  {data.purchase_payments.map((payment) => {
                    const receipt = payment.receipts?.find((item) => item.file_available);
                    return (
                      <tr key={payment.public_id} className="hover:bg-emerald-50/60">
                        <td className="px-5 py-4 text-sm text-slateInk">{formatDate(payment.created_at)}</td>
                        <td className="px-5 py-4 font-semibold">{formatINR(payment.amount)}</td>
                        <td className="px-5 py-4 text-sm">{payment.reference || "—"}</td>
                        <td className="px-5 py-4 text-sm">{payment.payment_mode || "—"}</td>
                        <td className="px-5 py-4"><StatusBadge status={payment.status} /></td>
                        <td className="px-5 py-4 text-sm text-slateInk">{formatDate(payment.verified_at)}</td>
                        <td className="px-5 py-4 text-sm">
                          {receipt ? (
                            <button
                              type="button"
                              onClick={() =>
                                downloadFile(
                                  `/customer/receipts/${receipt.id}/download/`,
                                  receipt.reference || `receipt-${receipt.id}`,
                                ).catch((err) =>
                                  window.alert(err instanceof Error ? err.message : "Download failed."),
                                )
                              }
                              className="font-semibold text-forest-700 underline"
                            >
                              Download
                            </button>
                          ) : (
                            <span className="text-slateInk">—</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </DataTable>
              )}
            </section>

            {data.legacy_payments.length > 0 ? (
              <section>
                <h2 className="mb-3 font-display text-xl font-semibold">Earlier booking payments</h2>
                <DataTable head={["Date", "Amount", "Reference", "Mode", "Status"]}>
                  {data.legacy_payments.map((payment) => (
                    <tr key={payment.id} className="hover:bg-emerald-50/60">
                      <td className="px-5 py-4 text-sm text-slateInk">{formatDate(payment.created_at)}</td>
                      <td className="px-5 py-4 font-semibold">{formatINR(payment.amount)}</td>
                      <td className="px-5 py-4 text-sm">{payment.reference || "—"}</td>
                      <td className="px-5 py-4 text-sm">{payment.payment_mode || "—"}</td>
                      <td className="px-5 py-4"><StatusBadge status={payment.status} /></td>
                    </tr>
                  ))}
                </DataTable>
              </section>
            ) : null}
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
