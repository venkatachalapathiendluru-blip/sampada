"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { Dialog } from "@/components/portal/dialog";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { Application } from "@/lib/types";

type Mode = { type: "approve" | "reject"; application: Application } | null;

export default function AdminPurchasesPage() {
  const { data, loading, error, reload } = useApi<Application[]>("/admin/purchases/");
  const [mode, setMode] = useState<Mode>(null);
  const [reason, setReason] = useState("");
  const [approvedAmount, setApprovedAmount] = useState("");
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger">("success");
  const [saving, setSaving] = useState(false);

  function open(next: Mode) {
    setMode(next);
    setReason("");
    setApprovedAmount(next?.application.amount ?? "");
    setMessage("");
  }

  async function review(application: Application) {
    setSaving(true);
    setMessage("");
    try {
      await api(`/admin/purchases/${application.public_id}/review/`, { method: "POST", body: {} });
      setTone("success");
      setMessage("Application moved to review.");
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setSaving(false);
    }
  }

  async function submit() {
    if (!mode) return;
    setSaving(true);
    setMessage("");
    try {
      if (mode.type === "approve") {
        await api(`/admin/purchases/${mode.application.public_id}/approve/`, {
          method: "POST",
          body: { approved_amount: approvedAmount || undefined },
        });
      } else {
        await api(`/admin/purchases/${mode.application.public_id}/reject/`, {
          method: "POST",
          body: { reason },
        });
      }
      setTone("success");
      setMessage(mode.type === "approve" ? "Application approved." : "Application rejected.");
      setMode(null);
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <PortalShell area="admin" title="Purchases" subtitle="Applications awaiting review and approval">
      <div className="space-y-5">
        {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No applications" description="New customer applications will appear here." /> : null}
        {data && data.length > 0 ? (
          <DataTable head={["Project", "Customer", "Plan", "Amount", "Status", "Submitted", "Actions"]}>
            {data.map((application) => {
              const actionable = ["SUBMITTED", "UNDER_REVIEW"].includes(application.status);
              return (
                <tr key={application.public_id} className="hover:bg-emerald-50/60">
                  <td className="px-5 py-4">
                    <p className="font-semibold">{application.project_name}</p>
                    <p className="text-xs text-slateInk">{application.allocation_code || application.source}</p>
                  </td>
                  <td className="px-5 py-4 text-sm">{application.customer_username}</td>
                  <td className="px-5 py-4 text-sm">
                    {application.plan_name ? (
                      <span className="font-semibold">{application.plan_name}</span>
                    ) : (
                      <span className="text-rose-600">No plan</span>
                    )}
                  </td>
                  <td className="px-5 py-4 font-semibold">{formatINR(application.amount)}</td>
                  <td className="px-5 py-4"><StatusBadge status={application.status} /></td>
                  <td className="px-5 py-4 text-sm text-slateInk">{formatDate(application.submitted_at)}</td>
                  <td className="px-5 py-4">
                    {actionable ? (
                      <div className="flex gap-2">
                        {application.status === "SUBMITTED" ? (
                          <button onClick={() => review(application)} disabled={saving} className="rounded-lg border border-forest-200 px-3 py-1.5 text-xs font-bold text-forest-700 hover:bg-mint disabled:opacity-60">Review</button>
                        ) : null}
                        <button
                          onClick={() => open({ type: "approve", application })}
                          disabled={!application.plan}
                          title={application.plan ? undefined : "A plan is required before approval."}
                          className="rounded-lg bg-emeraldBrand px-3 py-1.5 text-xs font-bold text-white hover:bg-forest-700 disabled:opacity-40"
                        >
                          Approve
                        </button>
                        <button onClick={() => open({ type: "reject", application })} className="rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-bold text-rose-600 hover:bg-rose-50">Reject</button>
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
      </div>

      <Dialog
        open={mode !== null}
        title={mode?.type === "approve" ? "Approve application" : "Reject application"}
        description={mode ? `${mode.application.project_name} · ${mode.application.customer_username}` : undefined}
        onClose={() => setMode(null)}
      >
        {mode?.type === "approve" ? (
          <div className="space-y-4">
            <label className="block text-sm font-semibold text-slateInk">
              Approved amount (₹)
              <input className="field mt-1" value={approvedAmount} onChange={(e) => setApprovedAmount(e.target.value)} />
            </label>
            <p className="text-xs text-slateInk">Approval books the allocation and creates the purchase record.</p>
            <div className="flex justify-end gap-2">
              <button onClick={() => setMode(null)} className="btn-secondary">Cancel</button>
              <button onClick={submit} disabled={saving} className="btn-primary disabled:opacity-60">{saving ? "Approving…" : "Confirm approval"}</button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <label className="block text-sm font-semibold text-slateInk">
              Reason
              <textarea required className="field field-textarea mt-1" rows={3} value={reason} onChange={(e) => setReason(e.target.value)} />
            </label>
            <div className="flex justify-end gap-2">
              <button onClick={() => setMode(null)} className="btn-secondary">Cancel</button>
              <button onClick={submit} disabled={saving || !reason.trim()} className="btn-primary disabled:opacity-60">{saving ? "Rejecting…" : "Confirm rejection"}</button>
            </div>
          </div>
        )}
      </Dialog>
    </PortalShell>
  );
}
