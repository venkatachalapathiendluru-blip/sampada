"use client";

import Link from "next/link";
import { PortalShell } from "@/components/portal/portal-shell";
import { MiniBars } from "@/components/portal/charts";
import { ErrorState, LoadingBlock, StatCard } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatINR } from "@/lib/format";
import type { AdminDashboard } from "@/lib/types";

export default function AdminOverviewPage() {
  const { data, loading, error, reload } = useApi<AdminDashboard>("/admin/dashboard/");

  const queues = data
    ? [
        { label: "Pending purchase approvals", count: data.pending_purchase_approvals, href: "/admin/purchases" },
        { label: "Payments awaiting verification", count: data.payments_awaiting_verification, href: "/admin/payments" },
        { label: "Cashback pending approval", count: data.cashback_pending_approval, href: "/admin/cashback" },
      ]
    : [];

  return (
    <PortalShell
      area="admin"
      title="Operations overview"
      subtitle="Queues, verification and cashback control"
      actions={<Link href="/admin/cashback" className="btn-secondary">Cashback queue</Link>}
    >
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data ? (
        <div className="space-y-7">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Customers" value={String(data.total_customers)} hint={`+${data.new_customers_30d} in 30 days`} accent />
            <StatCard label="Active purchases" value={String(data.approved_purchases)} hint={`${data.purchase_applications} applications`} />
            <StatCard label="Cashback paid" value={formatINR(data.cashback_paid)} hint={`${formatINR(data.upcoming_obligations)} upcoming`} />
            <StatCard label="Active schedules" value={String(data.active_cashback_schedules)} hint={`${data.agent_count} partners`} />
          </div>

          <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
            <div className="card p-6">
              <div className="flex items-center justify-between gap-3">
                <h2 className="font-display text-xl font-semibold">Action queues</h2>
                <span className="rounded-full bg-amber-50 px-3 py-1 text-[11px] font-bold text-amber-800 ring-1 ring-amber-100">Needs attention</span>
              </div>
              <div className="mt-4 space-y-3">
                {queues.map((queue) => (
                  <Link key={queue.href} href={queue.href} className="group flex items-center justify-between rounded-2xl border border-forest-100 bg-gradient-to-r from-white to-mintSoft/30 px-4 py-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:border-emerald-200 hover:shadow-md">
                    <span className="flex items-center gap-3 text-sm font-semibold text-ink">
                      <span className={`h-2.5 w-2.5 rounded-full ${queue.count > 0 ? "bg-amber-500 shadow-[0_0_0_4px_rgba(245,158,11,.12)]" : "bg-emerald-400"}`} />
                      {queue.label}
                    </span>
                    <span className={`rounded-full px-2.5 py-1 text-xs font-bold ring-1 ${queue.count > 0 ? "bg-amber-100 text-amber-800 ring-amber-200" : "bg-emerald-50 text-emerald-700 ring-emerald-100"}`}>
                      {queue.count}
                    </span>
                  </Link>
                ))}
              </div>
            </div>

            <div className="card overflow-hidden p-6">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h2 className="font-display text-xl font-semibold">Allocations by project</h2>
                  <p className="mt-1 text-xs text-slateInk">Count of allocations recorded per project</p>
                </div>
                <span className="rounded-full bg-sky-50 px-3 py-1 text-[11px] font-bold text-sky-800 ring-1 ring-sky-100">Live</span>
              </div>
              <div className="mt-5">
                {data.project_allocation_summary.length > 0 ? (
                  <MiniBars
                    data={data.project_allocation_summary.slice(0, 6).map((row) => ({ label: row.name.split(" ")[0], value: row.allocations }))}
                  />
                ) : (
                  <p className="text-sm text-slateInk">No allocations recorded yet.</p>
                )}
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-emerald-100 bg-gradient-to-r from-emerald-50 via-white to-amber-50/60 p-5 text-sm text-slateInk shadow-sm">
            <span className="font-semibold text-emerald-900">Controls: </span>
            Approvals and verification are enforced server-side. A payment recorder cannot verify the
            same payment, and a cashback approver cannot record its disbursement.
          </div>
        </div>
      ) : null}
    </PortalShell>
  );
}
