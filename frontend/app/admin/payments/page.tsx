"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { Purchase, PurchasePayment } from "@/lib/types";

export default function AdminPaymentsPage() {
  const { data, loading, error, reload } = useApi<PurchasePayment[]>("/admin/payments/");
  const { data: purchases, reload: reloadPurchases } = useApi<Purchase[]>("/admin/approved-purchases/");
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger">("success");
  const [purchase, setPurchase] = useState("");
  const [amount, setAmount] = useState("");
  const [reference, setReference] = useState("");
  const [paymentMode, setPaymentMode] = useState("");
  const [recording, setRecording] = useState(false);

  async function record() {
    if (!purchase || !amount) return;
    setRecording(true);
    setMessage("");
    try {
      await api(`/admin/purchases/${purchase}/record-payment/`, {
        method: "POST",
        body: { amount, reference, payment_mode: paymentMode },
      });
      setTone("success");
      setMessage("Payment recorded and awaiting independent verification.");
      setPurchase("");
      setAmount("");
      setReference("");
      setPaymentMode("");
      reload();
      reloadPurchases();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Could not record the payment.");
    } finally {
      setRecording(false);
    }
  }

  async function reject(payment: PurchasePayment) {
    const reason = window.prompt("Rejection reason");
    if (!reason) return;
    setBusy(payment.public_id);
    setMessage("");
    try {
      await api(`/admin/payments/${payment.public_id}/reject/`, { method: "POST", body: { reason } });
      setTone("success");
      setMessage("Payment rejected.");
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Rejection failed.");
    } finally {
      setBusy(null);
    }
  }

  async function verify(payment: PurchasePayment) {
    setBusy(payment.public_id);
    setMessage("");
    try {
      await api(`/admin/payments/${payment.public_id}/verify/`, { method: "POST", body: {} });
      setTone("success");
      setMessage(`Payment ${payment.reference || payment.public_id.slice(0, 8)} verified.`);
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Verification failed.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <PortalShell area="admin" title="Payments" subtitle="Recorded payments awaiting independent verification">
      <div className="space-y-5">
        {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
        <div className="card space-y-4 p-6">
          <div>
            <h2 className="font-display text-xl font-semibold">Record a payment</h2>
            <p className="mt-1 text-sm text-slateInk">
              A cashback schedule cannot be generated until verified payments cover the purchase amount.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <select className="field" value={purchase} onChange={(e) => setPurchase(e.target.value)}>
              <option value="">Select a purchase</option>
              {(purchases ?? []).map((item) => (
                <option key={item.public_id} value={item.public_id}>
                  {item.project_name} · {item.customer_username} · {item.public_id.slice(0, 8)}
                </option>
              ))}
            </select>
            <input className="field" inputMode="decimal" placeholder="Amount (₹)" value={amount} onChange={(e) => setAmount(e.target.value)} />
            <input className="field" placeholder="Bank/UPI reference" value={reference} onChange={(e) => setReference(e.target.value)} />
            <input className="field" placeholder="Mode (optional)" value={paymentMode} onChange={(e) => setPaymentMode(e.target.value)} />
          </div>
          <button onClick={record} disabled={recording || !purchase || !amount} className="btn-primary disabled:opacity-60">
            {recording ? "Recording…" : "Record payment"}
          </button>
        </div>
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No payments" description="Recorded customer payments will appear here for verification." /> : null}
        {data && data.length > 0 ? (
          <DataTable head={["Date", "Purchase", "Amount", "Reference", "Mode", "Status", "Action"]}>
            {data.map((payment) => {
              const verifiable = ["RECORDED", "PENDING_VERIFICATION"].includes(payment.status);
              return (
                <tr key={payment.public_id} className="hover:bg-emerald-50/60">
                  <td className="px-5 py-4 text-sm text-slateInk">{formatDate(payment.created_at)}</td>
                  <td className="px-5 py-4 text-sm">{payment.purchase_public_id.slice(0, 8)}</td>
                  <td className="px-5 py-4 font-semibold">{formatINR(payment.amount)}</td>
                  <td className="px-5 py-4 text-sm">{payment.reference || "—"}</td>
                  <td className="px-5 py-4 text-sm">{payment.payment_mode || "—"}</td>
                  <td className="px-5 py-4"><StatusBadge status={payment.status} /></td>
                  <td className="px-5 py-4">
                    {verifiable ? (
                      <div className="flex gap-2">
                        <button onClick={() => verify(payment)} disabled={busy === payment.public_id} className="rounded-lg bg-emeraldBrand px-3 py-1.5 text-xs font-bold text-white hover:bg-forest-700 disabled:opacity-60">
                          {busy === payment.public_id ? "Verifying…" : "Verify"}
                        </button>
                        <button onClick={() => reject(payment)} disabled={busy === payment.public_id} className="rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-bold text-rose-600 hover:bg-rose-50 disabled:opacity-60">
                          Reject
                        </button>
                      </div>
                    ) : (
                      <span className="text-xs text-slateInk">—</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </DataTable>
        ) : null}
        <p className="text-xs leading-relaxed text-slateInk">
          The person who recorded a payment cannot verify it. This separation is enforced on the server.
        </p>
      </div>
    </PortalShell>
  );
}
