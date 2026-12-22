"use client";

import { useApi } from "@/lib/use-api";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, ErrorState, LoadingBlock, StatusBadge } from "@/components/ui/kit";

type DeveloperDashboard = {
  developer: { name: string; verification_status: string; account_status: string };
  partnerships: { id: number; developer_name: string; partnership_type: string; agreement_reference: string; status: string; expiry_date: string | null }[];
  inventory: { id: number; allocation_code: string; project_name: string; partnership: number; authorized_at: string | null }[];
  commissions: { id: number; amount: string; status: string; payment_reference: string }[];
};

export default function DeveloperPage() {
  const { data, loading, error, reload } = useApi<DeveloperDashboard>("/developer/dashboard/");
  return (
    <PortalShell area="developer" title="Developer workspace" subtitle="Authorized projects, inventory and settlement visibility">
      {loading ? <LoadingBlock rows={5} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data ? <div className="space-y-6">
        <section className="grid gap-4 md:grid-cols-3">
          <div className="card p-5"><p className="text-xs font-bold uppercase tracking-wide text-slateInk">Developer</p><p className="mt-2 font-display text-2xl font-semibold">{data.developer.name}</p></div>
          <div className="card p-5"><p className="text-xs font-bold uppercase tracking-wide text-slateInk">Verification</p><div className="mt-3"><StatusBadge status={data.developer.verification_status} /></div></div>
          <div className="card p-5"><p className="text-xs font-bold uppercase tracking-wide text-slateInk">Account status</p><div className="mt-3"><StatusBadge status={data.developer.account_status} /></div></div>
        </section>
        <section className="card p-6"><h2 className="font-display text-2xl font-semibold">Partnerships</h2><div className="mt-4"><DataTable head={["Agreement", "Type", "Status", "Expiry"]}>{data.partnerships.map((item) => <tr key={item.id}><td className="px-5 py-4 font-semibold">{item.agreement_reference}</td><td className="px-5 py-4 text-sm">{item.partnership_type.replaceAll("_", " ")}</td><td className="px-5 py-4"><StatusBadge status={item.status} /></td><td className="px-5 py-4 text-sm text-slateInk">{item.expiry_date || "Open-ended"}</td></tr>)}</DataTable></div></section>
        <section className="card p-6"><h2 className="font-display text-2xl font-semibold">Authorized inventory</h2><div className="mt-4"><DataTable head={["Project", "Plot", "Authorized"]}>{data.inventory.map((item) => <tr key={item.id}><td className="px-5 py-4 font-semibold">{item.project_name}</td><td className="px-5 py-4">{item.allocation_code}</td><td className="px-5 py-4 text-sm text-slateInk">{item.authorized_at ? new Date(item.authorized_at).toLocaleDateString("en-IN") : "Pending"}</td></tr>)}</DataTable></div></section>
      </div> : null}
    </PortalShell>
  );
}
