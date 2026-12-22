"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/format";
import type { PurchaseDocument } from "@/lib/types";

export default function AdminDocumentsPage() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useApi<PurchaseDocument[]>("/admin/documents/");
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger">("success");
  const [busy, setBusy] = useState<number | null>(null);
  const canVerify = user?.role === "DOCUMENTS" || user?.role === "ADMIN" || user?.role === "OWNER";

  async function verify(document: PurchaseDocument) {
    setBusy(document.id);
    setMessage("");
    try {
      await api(`/admin/documents/${document.id}/verify/`, { method: "POST", body: {} });
      setTone("success");
      setMessage(`${document.title} verified.`);
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Verification failed.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <PortalShell area="admin" title="Documents" subtitle="Review uploaded purchase documents">
      <div className="space-y-5">
        {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? (
          <EmptyState title="No documents" description="Uploaded purchase documents will appear here for verification." />
        ) : null}
        {data && data.length > 0 ? (
          <DataTable head={["Title", "Type", "Verified", "Uploaded", "Action"]}>
            {data.map((document) => (
              <tr key={document.id} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{document.title}</td>
                <td className="px-5 py-4 text-sm">{document.document_type.replaceAll("_", " ")}</td>
                <td className="px-5 py-4 text-sm">{document.is_verified ? "Verified" : "Pending"}</td>
                <td className="px-5 py-4 text-sm text-slateInk">{formatDate(document.created_at)}</td>
                <td className="px-5 py-4">
                  {document.is_verified ? (
                    <span className="text-xs text-slateInk">—</span>
                  ) : !canVerify ? (
                    <span className="text-xs text-slateInk">View only</span>
                  ) : (
                    <button onClick={() => verify(document)} disabled={busy === document.id} className="rounded-lg bg-emeraldBrand px-3 py-1.5 text-xs font-bold text-white disabled:opacity-60">
                      {busy === document.id ? "Verifying…" : "Verify"}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </DataTable>
        ) : null}
      </div>
    </PortalShell>
  );
}
