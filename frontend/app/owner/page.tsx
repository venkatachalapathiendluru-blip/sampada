"use client";

import Link from "next/link";
import { PortalShell } from "@/components/portal/portal-shell";
import { ErrorState, InlineAlert, LoadingBlock, StatCard } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatINR } from "@/lib/format";
import type { OwnerDashboard } from "@/lib/types";

export default function OwnerOverviewPage() {
  const { data, loading, error, reload } = useApi<OwnerDashboard>("/owner/dashboard/");

  return (
    <PortalShell
      area="owner"
      title="Owner overview"
      subtitle="Portfolio value, funds and cashback obligations"
      actions={<Link href="/owner/reports" className="btn-secondary">Reports</Link>}
    >
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data ? (
        <div className="space-y-7">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Approved purchase value" value={formatINR(data.total_approved_purchase_value)} hint={`${data.total_applications} applications`} accent />
            <StatCard label="Verified funds received" value={formatINR(data.verified_funds_received)} hint={`${formatINR(data.unverified_submissions)} unverified`} />
            <StatCard label="Scheduled obligations" value={formatINR(data.scheduled_cashback_obligations)} hint={`${formatINR(data.paid_cashback)} paid`} />
            <StatCard label="Overdue obligations" value={formatINR(data.overdue_obligations)} hint={`${formatINR(data.upcoming_obligations)} upcoming`} />
            <StatCard label="Remaining liability" value={formatINR(data.remaining_cashback_liability)} hint={`${formatINR(data.payments_due_this_month)} due this month`} />
            <StatCard label="Reconciled funds available" value={formatINR(data.available_reconciled_funds)} hint={data.funding_shortfall ? "Funding shortfall flagged" : "Funding coverage visible"} />
            <StatCard label="Commission received" value={formatINR(data.commission_income_received)} hint="Paid entries only" />
            <StatCard label="Actual property income" value={formatINR(data.actual_property_income)} hint={`${formatINR(data.actual_property_expenses)} actual expenses`} />
          </div>

          {(data.reconciliation_pending > 0 || data.reconciliation_discrepancies > 0) ? (
            <InlineAlert tone={data.reconciliation_discrepancies > 0 ? "danger" : "warning"}>
              Reconciliation: {data.reconciliation_pending} pending, {data.reconciliation_discrepancies} discrepancy(ies).
            </InlineAlert>
          ) : (
            <InlineAlert tone="success">No outstanding reconciliation discrepancies.</InlineAlert>
          )}
          {data.funding_shortfall ? (
            <InlineAlert tone="danger">Available reconciled funding is below the current unpaid cashback obligation. New enrolments should remain paused until funding is reconciled.</InlineAlert>
          ) : null}

          <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
            <div className="card overflow-hidden p-6">
              <div className="flex items-center justify-between gap-3">
                <h2 className="font-display text-xl font-semibold">Obligation ladder</h2>
                <span className="rounded-full bg-amber-50 px-3 py-1 text-[11px] font-bold text-amber-800 ring-1 ring-amber-100">Summary</span>
              </div>
              <dl className="mt-4 space-y-3 text-sm">
                <div className="flex items-center justify-between rounded-xl bg-sky-50/60 px-3 py-2.5"><dt className="font-medium text-sky-900">Scheduled</dt><dd className="font-semibold text-sky-800">{formatINR(data.scheduled_cashback_obligations)}</dd></div>
                <div className="flex items-center justify-between rounded-xl bg-amber-50/70 px-3 py-2.5"><dt className="font-medium text-amber-900">Approved or paid</dt><dd className="font-semibold text-amber-800">{formatINR(data.approved_cashback_obligations)}</dd></div>
                <div className="flex items-center justify-between rounded-xl bg-emerald-50/70 px-3 py-2.5"><dt className="font-medium text-emerald-900">Paid</dt><dd className="font-semibold text-emerald-700">{formatINR(data.paid_cashback)}</dd></div>
                <div className="flex items-center justify-between rounded-xl bg-rose-50/70 px-3 py-2.5"><dt className="font-medium text-rose-900">Overdue</dt><dd className="font-semibold text-rose-700">{formatINR(data.overdue_obligations)}</dd></div>
              </dl>
            </div>
            <div className="card p-6">
              <h2 className="font-display text-xl font-semibold">Explore</h2>
              <div className="mt-4 grid gap-3">
                {[
                  ["/owner/reports", "Monthly reports", "Purchase volume and disbursements", "bg-emerald-50 text-emerald-700 ring-emerald-100"],
                  ["/owner/revenue", "Revenue by project", "Allocation value and customers", "bg-amber-50 text-amber-700 ring-amber-100"],
                  ["/owner/cashback", "Cashback liabilities", "Obligations by due date", "bg-sky-50 text-sky-700 ring-sky-100"],
                  ["/owner/audit", "Audit overview", "Controls and evidence", "bg-rose-50 text-rose-700 ring-rose-100"],
                ].map(([href, title, text, tone]) => (
                  <Link key={href} href={href} className="group flex items-start gap-3 rounded-2xl border border-forest-100 bg-gradient-to-r from-white to-mintSoft/20 p-4 transition-all duration-200 hover:-translate-y-0.5 hover:border-emerald-200 hover:shadow-md">
                    <span className={`mt-0.5 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-xs font-bold ring-1 ${tone}`}>↗</span>
                    <div>
                      <p className="text-sm font-semibold text-ink group-hover:text-forest-800">{title}</p>
                      <p className="mt-1 text-xs text-slateInk">{text}</p>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </PortalShell>
  );
}
