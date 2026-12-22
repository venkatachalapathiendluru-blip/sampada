"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { Donut } from "@/components/portal/charts";
import { DataTable, EmptyState, ErrorState, LoadingBlock, StatCard, StatusBadge } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR, formatINRPrecise } from "@/lib/format";
import type { CashbackSchedule } from "@/lib/types";

export default function CustomerCashbackPage() {
  const { data, loading, error, reload } = useApi<CashbackSchedule[]>("/customer/cashback-schedules/");

  return (
    <PortalShell area="customer" title="Cashback plan" subtitle="Your 24-month schedule and instalment status">
      <div className="space-y-7">
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? (
          <EmptyState
            title="No schedule yet"
            description="A cashback schedule is generated after a purchase is approved and the plan is active."
          />
        ) : null}

        {(data ?? []).map((schedule) => {
          const paid = schedule.instalments.filter((item) => item.status === "PAID");
          const paidAmount = paid.reduce((sum, item) => sum + Number(item.amount), 0);
          const progress = Number(schedule.total_amount) > 0 ? (paidAmount / Number(schedule.total_amount)) * 100 : 0;
          return (
            <section key={schedule.public_id} className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard label="Total cashback" value={formatINR(schedule.total_amount)} hint={`${schedule.instalment_count} instalments`} accent />
                <StatCard label="Monthly" value={formatINRPrecise(schedule.monthly_amount)} hint="Rounded to the paisa" />
                <StatCard label="Paid" value={formatINR(paidAmount)} hint={`${paid.length} instalment(s)`} />
                <StatCard label="Schedule status" value={schedule.status.replaceAll("_", " ")} hint={`Start ${formatDate(schedule.start_date)}`} />
              </div>

              <div className="card p-6">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <h2 className="font-display text-xl font-semibold">Progress</h2>
                    <p className="text-sm text-slateInk">Final instalment {formatINRPrecise(schedule.final_instalment_amount)}</p>
                  </div>
                  <Donut value={progress} label="Paid" />
                </div>
                <div className="mt-6">
                  <DataTable head={["#", "Due date", "Amount", "Status", "Payment reference", "Approved", "Paid"]}>
                    {schedule.instalments.map((instalment) => (
                      <tr key={instalment.number} className="hover:bg-emerald-50/60">
                        <td className="px-5 py-3 font-semibold">{instalment.number}</td>
                        <td className="px-5 py-3 text-sm text-slateInk">{formatDate(instalment.due_date)}</td>
                        <td className="px-5 py-3 font-semibold">{formatINRPrecise(instalment.amount)}</td>
                        <td className="px-5 py-3"><StatusBadge status={instalment.status} /></td>
                        <td className="px-5 py-3 text-sm text-slateInk">{instalment.payment_reference || "—"}</td>
                        <td className="px-5 py-3 text-sm text-slateInk">{formatDate(instalment.approved_at)}</td>
                        <td className="px-5 py-3 text-sm text-slateInk">{formatDate(instalment.paid_at)}</td>
                      </tr>
                    ))}
                  </DataTable>
                </div>
              </div>
            </section>
          );
        })}

        <p className="text-xs leading-relaxed text-slateInk">
          Statuses advance from scheduled to due, pending approval, approved and paid. Approval and
          disbursement are performed by separate authorised roles and each action is audited.
        </p>
      </div>
    </PortalShell>
  );
}
