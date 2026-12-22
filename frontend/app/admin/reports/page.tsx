import Link from "next/link";
import { PortalShell } from "@/components/portal/portal-shell";
import { InlineAlert } from "@/components/ui/kit";

export default function AdminReportsPage() {
  return (
    <PortalShell area="admin" title="Reports" subtitle="Operational reporting">
      <div className="space-y-5">
        <InlineAlert tone="info">
          Detailed financial reporting is restricted to the Owner role. Operational totals for your
          queues are available on the admin overview.
        </InlineAlert>
        <div className="grid gap-4 sm:grid-cols-2">
          <Link href="/admin" className="group card border-emerald-100 bg-gradient-to-br from-emerald-50 to-white p-6 transition hover:-translate-y-1 hover:border-emerald-200">
            <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-bold text-emerald-800 ring-1 ring-emerald-200">Overview</span>
            <h2 className="mt-3 font-display text-lg font-semibold text-ink group-hover:text-forest-800">Operational overview</h2>
            <p className="mt-2 text-sm text-slateInk">Applications, payments, schedules and allocation summary.</p>
          </Link>
          <Link href="/admin/cashback" className="group card border-amber-100 bg-gradient-to-br from-amber-50 to-white p-6 transition hover:-translate-y-1 hover:border-amber-200">
            <span className="inline-flex rounded-full bg-amber-100 px-2.5 py-1 text-[11px] font-bold text-amber-800 ring-1 ring-amber-200">Cashback</span>
            <h2 className="mt-3 font-display text-lg font-semibold text-ink group-hover:text-forest-800">Cashback operations</h2>
            <p className="mt-2 text-sm text-slateInk">Work the approval and disbursement queue.</p>
          </Link>
        </div>
      </div>
    </PortalShell>
  );
}
