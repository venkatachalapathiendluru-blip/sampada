"use client";

import { useState } from "react";
import { PortalShell } from "@/components/portal/portal-shell";
import { DataTable, EmptyState, ErrorState, InlineAlert, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/format";
import type { Referral } from "@/lib/types";

export default function AgentReferralsPage() {
  const { data, loading, error, reload } = useApi<Referral[]>("/agent/referrals/");
  const [notes, setNotes] = useState("");
  const [message, setMessage] = useState("");
  const [tone, setTone] = useState<"success" | "danger">("success");
  const [saving, setSaving] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    try {
      await api("/agent/referrals/", { method: "POST", body: { notes } });
      setTone("success");
      setMessage("Referral created.");
      setNotes("");
      reload();
    } catch (err) {
      setTone("danger");
      setMessage(err instanceof Error ? err.message : "Could not create the referral.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <PortalShell area="agent" title="Referrals" subtitle="Track your referral activity">
      <div className="space-y-7">
        <form onSubmit={submit} className="card space-y-4 p-6">
          <h2 className="font-display text-xl font-semibold">Create a referral</h2>
          {message ? <InlineAlert tone={tone}>{message}</InlineAlert> : null}
          <label className="block text-sm font-semibold text-slateInk">
            Notes
            <textarea className="field field-textarea mt-1" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Context for this referral" />
          </label>
          <button type="submit" disabled={saving} className="btn-primary disabled:opacity-60">{saving ? "Saving…" : "Create referral"}</button>
        </form>

        {loading ? <LoadingBlock rows={3} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data && data.length === 0 ? <EmptyState title="No referrals yet" description="Create a referral to start tracking it." /> : null}
        {data && data.length > 0 ? (
          <DataTable head={["Code", "Status", "Notes", "Created"]}>
            {data.map((referral) => (
              <tr key={referral.id} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{referral.code}</td>
                <td className="px-5 py-4"><StatusBadge status={referral.status} /></td>
                <td className="px-5 py-4 text-sm text-slateInk">{referral.notes || "—"}</td>
                <td className="px-5 py-4 text-sm text-slateInk">{formatDate(referral.created_at)}</td>
              </tr>
            ))}
          </DataTable>
        ) : null}
      </div>
    </PortalShell>
  );
}
