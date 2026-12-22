"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { downloadFile } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate, titleCase } from "@/lib/format";
import type { PurchaseDocument } from "@/lib/types";

export default function CustomerDocumentsPage() {
  const { data, loading, error, reload } = useApi<PurchaseDocument[]>("/customer/documents/");

  async function download(document: PurchaseDocument) {
    await downloadFile(`/customer/documents/${document.id}/download/`, `${document.title}.pdf`);
  }

  return (
    <PortalShell area="customer" title="Documents" subtitle="Agreements, receipts and verified records">
      {loading ? <LoadingBlock rows={4} /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data && data.length === 0 ? (
        <EmptyState
          title="No documents yet"
          description="Agreements and receipts appear here once they are recorded against your purchase."
        />
      ) : null}
      {data && data.length > 0 ? (
        <DataTable head={["Title", "Type", "Verified", "Added"]}>
          {data.map((document) => (
            <tr key={document.id} className="hover:bg-emerald-50/60">
              <td className="px-5 py-4">
                <p className="font-semibold">{document.title}</p>
                <button type="button" onClick={() => void download(document)} className="text-xs font-semibold text-emeraldBrand hover:underline">
                  Download securely
                </button>
              </td>
              <td className="px-5 py-4 text-sm text-slateInk">{titleCase(document.document_type)}</td>
              <td className="px-5 py-4"><StatusBadge status={document.is_verified ? "VERIFIED" : "NOT_VERIFIED"} /></td>
              <td className="px-5 py-4 text-sm text-slateInk">{formatDate(document.created_at)}</td>
            </tr>
          ))}
        </DataTable>
      ) : null}
    </PortalShell>
  );
}
