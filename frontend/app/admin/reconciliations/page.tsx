"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate, formatINR } from "@/lib/format";
import type { ReconciliationRecord } from "@/lib/types";

export default function AdminReconciliationsPage() {
  const { data, loading, error, reload } = useApi<ReconciliationRecord[]>("/admin/reconciliations/");
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger">("success");
  const [busy, setBusy] = useState<number | null>(null);

  async function reconcile(record: ReconciliationRecord, status: "MATCHED" | "DISCREPANCY") {
    const notes = window.prompt("Reconciliation notes (optional)") ?? "";
    setBusy(record.id);
    setMessage("");
    try {
      await api(`/admin/reconciliations/${record.id}/reconcile/`, {
        method: "POST",
        body: { status, notes },
      });
      setTone("success");
      setMessage(`${record.reference} marked ${status.toLowerCase()}.`);
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Reconciliation failed.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <PortalShell area="admin" title="Reconciliations" subtitle="Match recorded financial references">
      <div className="space-y-5">
        {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? (
          <EmptyState title="No reconciliations" description="Reconciliation records will appear here for matching." />
        ) : null}
        {data && data.length > 0 ? (
          <DataTable head={["Reference", "Kind", "Amount", "Status", "Created", "Actions"]}>
            {data.map((record) => (
              <tr key={record.id} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{record.reference}</td>
                <td className="px-5 py-4 text-sm">{record.kind || "—"}</td>
                <td className="px-5 py-4 font-semibold">{formatINR(record.amount)}</td>
                <td className="px-5 py-4"><StatusBadge status={record.status} /></td>
                <td className="px-5 py-4 text-sm text-slateInk">{formatDate(record.created_at)}</td>
                <td className="px-5 py-4">
                  <div className="flex gap-2">
                    <button onClick={() => reconcile(record, "MATCHED")} disabled={busy === record.id} className="rounded-lg bg-emeraldBrand px-3 py-1.5 text-xs font-bold text-white disabled:opacity-60">Match</button>
                    <button onClick={() => reconcile(record, "DISCREPANCY")} disabled={busy === record.id} className="rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-bold text-rose-600 disabled:opacity-60">Discrepancy</button>
                  </div>
                </td>
              </tr>
            ))}
          </DataTable>
        ) : null}
      </div>
    </PortalShell>
  );
}
