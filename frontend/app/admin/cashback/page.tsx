"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { Dialog } from "@/components/portal/dialog";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge, FundChip, StatCard } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { useAuth } from "@/lib/auth";
import { formatDate, formatINRPrecise } from "@/lib/format";
import type { CashbackPlanAdmin, CashbackSchedule, Instalment, Purchase } from "@/lib/types";

type ActionType = "mark-due" | "submit" | "approve" | "disburse" | "reverse-request" | "reverse-approve";
type Action = { type: ActionType; instalment: Instalment } | null;

const ACTION_LABEL: Record<string, string> = {
  "mark-due": "Mark instalment due",
  submit: "Submit for approval",
  approve: "Approve instalment",
  disburse: "Record disbursement",
  "reverse-request": "Request reversal",
  "reverse-approve": "Approve reversal",
};

export default function AdminCashbackPage() {
  const { data, loading, error, reload } = useApi<Instalment[]>("/admin/cashback/");
  const { data: purchases } = useApi<Purchase[]>("/admin/approved-purchases/");
  const { data: plans, reload: reloadPlans } = useApi<CashbackPlanAdmin[]>("/admin/cashback-plans/");
  const { data: schedules, reload: reloadSchedules } = useApi<CashbackSchedule[]>("/admin/cashback-schedules/");
  const [selectedPurchase, setSelectedPurchase] = useState("");
  const [planName, setPlanName] = useState("");
  const [payoutMonths, setPayoutMonths] = useState("24");
  const [percentage, setPercentage] = useState("100");
  const [action, setAction] = useState<Action>(null);
  const [reference, setReference] = useState("");
  const [mode, setMode] = useState("");
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger">("success");
  const [saving, setSaving] = useState(false);
  const { user, hasRole } = useAuth();
  const canApprove = hasRole("ADMIN", "OWNER");
  const canDisburse = hasRole("ACCOUNTS", "OWNER");
  const restricted = action ? ((action.type === "approve" && !canApprove) || (action.type === "disburse" && !canDisburse)) : false;

  const instalmentAmounts = (data ?? []).reduce(
    (acc, item) => {
      const amount = Number(item.amount ?? 0);
      if (item.status === "PENDING_APPROVAL") acc.pending += amount;
      if (item.status === "DUE") acc.due += amount;
      if (item.status === "PAID") acc.paid += amount;
      return acc;
    },
    { pending: 0, due: 0, paid: 0 },
  );

  function open(next: Action) {
    setAction(next);
    setReference("");
    setMode("");
    setReason("");
    setMessage("");
  }

  async function generateSchedule() {
    if (!selectedPurchase) return;
    setSaving(true);
    setMessage("");
    try {
      await api<CashbackSchedule>(`/admin/purchases/${selectedPurchase}/generate-schedule/`, { method: "POST", body: {} });
      setTone("success");
      setMessage("Cashback schedule generated.");
      reload();
      reloadSchedules();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Could not generate the schedule.");
    } finally {
      setSaving(false);
    }
  }

  async function createPlan() {
    if (!planName.trim()) return;
    setSaving(true);
    setMessage("");
    try {
      const months = Number(payoutMonths);
      await api("/admin/cashback-plans/", {
        method: "POST",
        body: {
          name: planName.trim(),
          payout_months: months,
          cooling_period_months: 1,
          duration_months: months + 1,
          proposed_total_percentage: percentage,
        },
      });
      setTone("success");
      setMessage("Draft plan created. Record legal and financial approvals before activation.");
      setPlanName("");
      reloadPlans();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Could not create the plan.");
    } finally {
      setSaving(false);
    }
  }

  async function planAction(plan: CashbackPlanAdmin, action: "approve" | "activate" | "version") {
    setSaving(true);
    setMessage("");
    try {
      if (action === "approve") {
        const approvalType = window.prompt("Approval type: LEGAL or FINANCIAL");
        if (!approvalType) return;
        const reference = window.prompt("Approval reference");
        if (!reference) return;
        await api(`/admin/cashback-plans/${plan.id}/approvals/`, {
          method: "POST",
          body: { approval_type: approvalType.toUpperCase(), reference },
        });
      } else if (action === "activate") {
        await api(`/admin/cashback-plans/${plan.id}/activate/`, { method: "POST", body: {} });
      } else {
        await api(`/admin/cashback-plans/${plan.id}/new-version/`, { method: "POST", body: {} });
      }
      setTone("success");
      setMessage(
        action === "approve"
          ? "Approval recorded."
          : action === "activate"
            ? "Plan activated."
            : "New draft version created.",
      );
      reloadPlans();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setSaving(false);
    }
  }

  async function run() {
    if (!action) return;
    const instalment = action.instalment;
    const base = `/admin/cashback/${instalment.id}`;
    const config: Record<string, { path: string; body: Record<string, unknown> }> = {
      "mark-due": { path: `${base}/mark-due/`, body: {} },
      submit: { path: `${base}/submit-for-approval/`, body: {} },
      approve: { path: `${base}/approve/`, body: { reference } },
      disburse: { path: `${base}/record-disbursement/`, body: { reference, mode } },
      "reverse-request": { path: `${base}/request-reversal/`, body: { reason } },
      "reverse-approve": { path: `${base}/approve-reversal/`, body: { reason } },
    };
    setSaving(true);
    setMessage("");
    try {
      await api(config[action.type].path, { method: "POST", body: config[action.type].body });
      setTone("success");
      setMessage(`${ACTION_LABEL[action.type]} completed.`);
      setAction(null);
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setSaving(false);
    }
  }

  function actionsFor(status: string | undefined): { type: ActionType; label: string }[] {
    switch (status) {
      case "SCHEDULED":
        return [{ type: "mark-due", label: "Mark due" }];
      case "DUE":
        return [{ type: "submit", label: "Submit" }];
      case "PENDING_APPROVAL":
        return [{ type: "approve", label: "Approve" }];
      case "APPROVED":
        return [{ type: "disburse", label: "Disburse" }];
      case "PAID":
        return [{ type: "reverse-request", label: "Request reversal" }];
      case "REVERSAL_REQUESTED":
        return [{ type: "reverse-approve", label: "Approve reversal" }];
      default:
        return [];
    }
  }

  const needsReference = action && ["approve", "disburse"].includes(action.type);
  const needsReason = action && ["reverse-request", "reverse-approve"].includes(action.type);

  return (
    <PortalShell area="admin" title="Cashback" subtitle="Schedule generation, approval and disbursement">
      <div className="space-y-6">
        <div className="flex flex-wrap gap-3">
          <FundChip label="Pending approval" value={formatINRPrecise(instalmentAmounts.pending)} />
          <FundChip label="Due for submission" value={formatINRPrecise(instalmentAmounts.due)} />
          <FundChip label="Paid" value={formatINRPrecise(instalmentAmounts.paid)} accent />
        </div>
        <div className="card space-y-4 p-6">
          <div>
            <h2 className="font-display text-xl font-semibold">Cashback plans</h2>
            <p className="mt-1 text-sm text-slateInk">
              Plan terms freeze once approvals exist. To change terms, create a new draft version.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <input className="field" placeholder="Plan name" value={planName} onChange={(e) => setPlanName(e.target.value)} />
            <input className="field" inputMode="numeric" placeholder="Payout months" value={payoutMonths} onChange={(e) => setPayoutMonths(e.target.value)} />
            <input className="field" inputMode="decimal" placeholder="Total percentage" value={percentage} onChange={(e) => setPercentage(e.target.value)} />
            <button onClick={createPlan} disabled={saving || !planName.trim()} className="btn-primary disabled:opacity-60">
              Create draft plan
            </button>
          </div>
          {plans && plans.length > 0 ? (
            <DataTable head={["Plan", "Version", "Terms", "Status", "Actions"]}>
              {plans.map((plan) => {
                const frozen = plan.status !== "DRAFT" || (plan.approvals?.length ?? 0) > 0;
                return (
                  <tr key={plan.id} className="hover:bg-emerald-50/60">
                    <td className="px-5 py-3 font-semibold">{plan.name}</td>
                    <td className="px-5 py-3 text-sm">v{plan.version}</td>
                    <td className="px-5 py-3 text-sm text-slateInk">
                      {plan.payout_months} instalments · {plan.proposed_total_percentage}% · {plan.approvals?.length ?? 0} approval(s)
                    </td>
                    <td className="px-5 py-3"><StatusBadge status={plan.status} /></td>
                    <td className="px-5 py-3">
                      <div className="flex flex-wrap gap-2">
                        {plan.status !== "ACTIVE" ? (
                          <button onClick={() => planAction(plan, "approve")} disabled={saving} className="rounded-lg border border-forest-200 px-2.5 py-1 text-xs font-bold text-forest-700 hover:bg-mint disabled:opacity-60">Approve</button>
                        ) : null}
                        {plan.status !== "ACTIVE" ? (
                          <button onClick={() => planAction(plan, "activate")} disabled={saving} className="rounded-lg bg-emeraldBrand px-2.5 py-1 text-xs font-bold text-white disabled:opacity-60">Activate</button>
                        ) : null}
                        {frozen ? (
                          <button onClick={() => planAction(plan, "version")} disabled={saving} className="rounded-lg border border-forest-200 px-2.5 py-1 text-xs font-bold text-forest-700 hover:bg-mint disabled:opacity-60">New version</button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </DataTable>
          ) : (
            <p className="text-xs text-slateInk">No plans yet. Create one to enable customer applications.</p>
          )}
        </div>

        <div className="card p-6">
          <h2 className="font-display text-xl font-semibold">Generate a schedule</h2>
          <p className="mt-1 text-sm text-slateInk">
            Schedules can only be generated for approved purchases while a plan is active.
          </p>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row">
            <select className="field sm:max-w-md" value={selectedPurchase} onChange={(e) => setSelectedPurchase(e.target.value)}>
              <option value="">Select an approved purchase</option>
              {(purchases ?? []).map((purchase) => (
                <option key={purchase.public_id} value={purchase.public_id}>
                  {purchase.project_name} · {purchase.customer_username} · {purchase.public_id.slice(0, 8)}
                </option>
              ))}
            </select>
            <button onClick={generateSchedule} disabled={!selectedPurchase || saving} className="btn-primary disabled:opacity-60">
              {saving ? "Working…" : "Generate schedule"}
            </button>
          </div>
          {(purchases ?? []).length === 0 ? (
            <p className="mt-3 text-xs text-slateInk">No approved purchases available yet.</p>
          ) : null}
        </div>

        {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No instalments" description="Generate a schedule to create cashback instalments." /> : null}
        {data && data.length > 0 ? (
          <DataTable head={["#", "Due date", "Amount", "Status", "Approved", "Paid", "Actions"]}>
            {data.map((instalment) => {
              const actions = actionsFor(instalment.status);
              return (
                <tr key={instalment.id ?? instalment.number} className="hover:bg-emerald-50/60">
                  <td className="px-5 py-3 font-semibold">{instalment.number}</td>
                  <td className="px-5 py-3 text-sm text-slateInk">{formatDate(instalment.due_date)}</td>
                  <td className="px-5 py-3 font-semibold">{formatINRPrecise(instalment.amount)}</td>
                  <td className="px-5 py-3"><StatusBadge status={instalment.status} /></td>
                  <td className="px-5 py-3 text-sm text-slateInk">{formatDate(instalment.approved_at)}</td>
                  <td className="px-5 py-3 text-sm text-slateInk">{formatDate(instalment.paid_at)}</td>
                  <td className="px-5 py-3">
                    {actions.length > 0 ? (
                      <button
                        onClick={() => open({ type: actions[0].type, instalment })}
                        className="rounded-lg border border-forest-200 px-3 py-1.5 text-xs font-bold text-forest-700 hover:bg-mint"
                      >
                        {actions[0].label}
                      </button>
                    ) : (
                      <span className="text-xs text-slateInk">—</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </DataTable>
        ) : null}

        {schedules && schedules.length > 0 ? (
          <section>
            <h2 className="mb-3 font-display text-xl font-semibold">Generated schedules</h2>
            <DataTable head={["Purchase", "Plan version", "Percentage", "Total", "Instalments", "Status"]}>
              {schedules.map((schedule) => (
                <tr key={schedule.public_id} className="hover:bg-emerald-50/60">
                  <td className="px-5 py-3 text-sm">{schedule.purchase_public_id.slice(0, 8)}</td>
                  <td className="px-5 py-3 text-sm">v{schedule.plan_version}</td>
                  <td className="px-5 py-3 text-sm">{schedule.plan_percentage}%</td>
                  <td className="px-5 py-3 font-semibold">{formatINRPrecise(schedule.total_amount)}</td>
                  <td className="px-5 py-3 text-sm">{schedule.instalment_count}</td>
                  <td className="px-5 py-3"><StatusBadge status={schedule.status} /></td>
                </tr>
              ))}
            </DataTable>
          </section>
        ) : null}

        <p className="text-xs leading-relaxed text-slateInk">
          Approval and disbursement must be performed by different authorised roles. Reversals follow
          the same separation and are audited.
        </p>
      </div>

      <Dialog
        open={action !== null}
        title={action ? ACTION_LABEL[action.type] : ""}
        description={action ? `Instalment #${action.instalment.number} · ${formatINRPrecise(action.instalment.amount)}` : undefined}
        onClose={() => setAction(null)}
      >
        <div className="space-y-4">
          {needsReference ? (
            <label className="block text-sm font-semibold text-slateInk">
              Reference
              <input className="field mt-1" value={reference} onChange={(e) => setReference(e.target.value)} />
            </label>
          ) : null}
          {action?.type === "disburse" ? (
            <label className="block text-sm font-semibold text-slateInk">
              Mode
              <input className="field mt-1" value={mode} onChange={(e) => setMode(e.target.value)} placeholder="Bank transfer, UPI…" />
            </label>
          ) : null}
          {needsReason ? (
            <label className="block text-sm font-semibold text-slateInk">
              Reason
              <textarea className="field field-textarea mt-1" rows={3} value={reason} onChange={(e) => setReason(e.target.value)} />
            </label>
          ) : null}
          {restricted ? (
            <p className="text-xs text-rose-600">This action is restricted to authorised roles.</p>
          ) : null}
          <div className="flex justify-end gap-2">
            <button onClick={() => setAction(null)} className="btn-secondary">Cancel</button>
            <button onClick={run} disabled={saving || restricted} className="btn-primary disabled:opacity-60">
              {saving ? "Working…" : "Confirm"}
            </button>
          </div>
        </div>
      </Dialog>
    </PortalShell>
  );
}
