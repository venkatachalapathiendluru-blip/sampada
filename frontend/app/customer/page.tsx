"use client";

import Link from "next/link";
import { PortalShell } from "@/components/portal/portal-shell";
import { Donut } from "@/components/portal/charts";
import { EmptyState, ErrorState, LoadingBlock, StatCard, StatusBadge, Badge, RoleBadge, FundChip } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { useAuth } from "@/lib/auth";
import { formatDate, formatINR } from "@/lib/format";
import type { CustomerDashboard } from "@/lib/types";

export default function CustomerOverviewPage() {
  const { data, loading, error, reload } = useApi<CustomerDashboard>("/customer/dashboard/");
  const { user } = useAuth();

  const paid = Number(data?.cashback_paid ?? 0);
  const proposed = Number(data?.proposed_cashback ?? 0);
  const progress = proposed > 0 ? (paid / proposed) * 100 : 0;

  return (
    <PortalShell
      area="customer"
      title={data ? `Welcome, ${data.profile.first_name || data.profile.username}` : "Overview"}
      subtitle="Your ownership, payments and cashback at a glance"
      actions={<Link href="/customer/cashback" className="btn-secondary">View cashback</Link>}
    >
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}

      {data ? (
        <div className="space-y-7">
          <div className="flex flex-wrap gap-3 mb-2">
            <FundChip label="Available cashback" value={formatINR(data.cashback_paid)} accent />
            <FundChip label="Pending approval" value={formatINR(data.cashback_pending_approval)} />
            <FundChip label="Verified payments" value={formatINR(data.total_payments_verified)} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Total purchase value" value={formatINR(data.total_purchase_value)} hint={`${data.active_purchase_count} active purchase(s)`} accent />
            <StatCard label="Verified payments" value={formatINR(data.total_payments_verified)} hint={`${formatINR(data.total_payments_recorded)} recorded`} />
            <StatCard label="Proposed cashback" value={formatINR(data.proposed_cashback)} hint="Across active schedules" />
            <StatCard label="Cashback paid" value={formatINR(data.cashback_paid)} hint={`${formatINR(data.cashback_pending_approval)} pending approval`} />
          </div>

          <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
            <div className="card p-6">
              <div className="flex items-center justify-between">
                <h2 className="font-display text-xl font-semibold">Cashback progress</h2>
                <StatusBadge status={data.cooling_period_status} />
              </div>
              <div className="mt-5">
                <Donut value={progress} label="Plan completed" />
              </div>
              <div className="mt-6 grid grid-cols-2 gap-4 border-t border-forest-50 pt-4 text-sm">
                <div>
                  <p className="text-slateInk">Cooling period</p>
                  <p className="mt-1 font-semibold">{data.cooling_period_months ? `${data.cooling_period_months} month` : "Not started"}</p>
                </div>
                <div>
                  <p className="text-slateInk">Applications</p>
                  <p className="mt-1 font-semibold">{data.purchase_application_count}</p>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-forest-100 bg-mintSoft/50 p-6">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-slateInk">Next instalment</p>
              {data.next_instalment ? (
                <>
                  <p className="mt-4 font-display text-3xl font-semibold text-ink">{formatINR(data.next_instalment.amount)}</p>
                  <p className="mt-1 text-sm text-slateInk">Instalment #{data.next_instalment.number}</p>
                  <div className="mt-5 flex items-center justify-between border-t border-forest-100 pt-4 text-sm">
                    <span className="text-slateInk">Due</span>
                    <span className="font-semibold text-ink">{formatDate(data.next_instalment.due_date)}</span>
                  </div>
                  <div className="mt-3">
                    <Badge tone="progress">{data.next_instalment.status.replaceAll("_", " ")}</Badge>
                  </div>
                </>
              ) : (
                <>
                  <p className="mt-4 font-display text-2xl font-semibold text-ink">No instalment due</p>
                  <p className="mt-2 text-sm text-slateInk">
                    A schedule will appear here once a purchase is approved and a cashback plan is generated.
                  </p>
                </>
              )}
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-6">
              <div className="flex items-center justify-between">
                <h2 className="font-display text-xl font-semibold">Quick actions</h2>
              </div>
              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                {[
                  ["/customer/purchases", "Apply for a project", "Submit a purchase application", "from-emerald-50 to-white border-emerald-100"],
                  ["/customer/transactions", "Payments", "View recorded and verified payments", "from-amber-50 to-white border-amber-100"],
                  ["/customer/cashback", "Cashback schedule", "See every instalment", "from-sky-50 to-white border-sky-100"],
                  ["/customer/documents", "Documents", "Agreements and receipts", "from-rose-50 to-white border-rose-100"],
                ].map(([href, title, text, tone]) => (
                  <Link key={href} href={href} className={`rounded-2xl border bg-gradient-to-br p-4 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md ${tone}`}>
                    <p className="text-sm font-semibold text-ink">{title}</p>
                    <p className="mt-1 text-xs text-slateInk">{text}</p>
                  </Link>
                ))}
              </div>
            </div>

            <div className="card overflow-hidden p-6">
              <div className="flex items-center justify-between">
                <h2 className="font-display text-xl font-semibold">Account</h2>
                <span className="rounded-full bg-emerald-50 px-3 py-1 text-[11px] font-bold text-emerald-700 ring-1 ring-emerald-100">Profile</span>
              </div>
              <dl className="mt-4 space-y-3 text-sm">
                <div className="flex items-center justify-between rounded-xl bg-mintSoft/50 px-3 py-2"><dt className="text-slateInk">Username</dt><dd className="font-semibold text-ink">{data.profile.username}</dd></div>
                <div className="flex items-center justify-between rounded-xl bg-amber-50/50 px-3 py-2"><dt className="text-slateInk">Role</dt><dd className="flex items-center gap-2 font-semibold"><RoleBadge role={user?.role ?? data.profile.role} className="text-[10px] px-2 py-0.5" /></dd></div>
                <div className="flex items-center justify-between rounded-xl bg-sky-50/50 px-3 py-2"><dt className="text-slateInk">Verification</dt><dd><StatusBadge status={data.profile.is_verified ? "VERIFIED" : "PENDING"} /></dd></div>
                <div className="flex items-center justify-between rounded-xl bg-rose-50/40 px-3 py-2"><dt className="text-slateInk">Email</dt><dd className="font-semibold text-ink">{data.profile.email || "—"}</dd></div>
              </dl>
            </div>
          </div>
        </div>
      ) : null}
    </PortalShell>
  );
}
