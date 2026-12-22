"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { Card, InlineAlert, StatusBadge } from "@/components/ui/kit";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { api } from "@/lib/api";
import { useEffect, useState } from "react";
import type { CustomerProfile } from "@/lib/types";

export default function CustomerProfilePage() {
  const { user, logout } = useAuth();
  const { data, loading, error, reload } = useApi<CustomerProfile>("/customer/profile/");
  const [form, setForm] = useState<Partial<CustomerProfile>>({});
  const [message, setMessage] = useState("");
  useEffect(() => { if (data) setForm(data); }, [data]);
  async function save(event: React.FormEvent) {
    event.preventDefault();
    setMessage("");
    try { await api("/customer/profile/", { method: "PATCH", body: form }); setMessage("Your preferences were saved."); reload(); }
    catch (err) { setMessage(err instanceof Error ? err.message : "Could not save your profile."); }
  }

  return (
    <PortalShell area="customer" title="Profile" subtitle="Your account and security">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="font-display text-xl font-semibold">Account details</h2>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between"><dt className="text-slateInk">Username</dt><dd className="font-semibold">{user?.username}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Name</dt><dd className="font-semibold">{[user?.first_name, user?.last_name].filter(Boolean).join(" ") || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Email</dt><dd className="font-semibold">{user?.email || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Phone</dt><dd className="font-semibold">{user?.phone || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Role</dt><dd className="font-semibold">{user?.role}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Verification</dt><dd><StatusBadge status={user?.is_verified ? "VERIFIED" : "PENDING"} /></dd></div>
          </dl>
        </Card>

        <Card className="lg:col-span-2">
          <h2 className="font-display text-xl font-semibold">Property preferences</h2>
          <p className="mt-2 text-sm text-slateInk">Share what you are looking for so the team can guide you with relevant projects only.</p>
          {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
          {message ? <InlineAlert tone="success">{message}</InlineAlert> : null}
          <form onSubmit={save} className="mt-5 grid gap-4 sm:grid-cols-2">
            <label className="text-sm font-semibold text-slateInk">Property type<input className="field mt-1" value={form.preferred_property_type ?? ""} onChange={(e) => setForm({ ...form, preferred_property_type: e.target.value })} placeholder="Residential plots" /></label>
            <label className="text-sm font-semibold text-slateInk">Plot size requirement<input className="field mt-1" value={form.plot_size_requirement ?? ""} onChange={(e) => setForm({ ...form, plot_size_requirement: e.target.value })} placeholder="Example: 150–240 sq. yd." /></label>
            <label className="text-sm font-semibold text-slateInk">Budget from<input className="field mt-1" type="number" min="0" value={form.budget_min ?? ""} onChange={(e) => setForm({ ...form, budget_min: e.target.value })} /></label>
            <label className="text-sm font-semibold text-slateInk">Budget up to<input className="field mt-1" type="number" min="0" value={form.budget_max ?? ""} onChange={(e) => setForm({ ...form, budget_max: e.target.value })} /></label>
            <label className="text-sm font-semibold text-slateInk">Purchase purpose<input className="field mt-1" value={form.purchase_purpose ?? ""} onChange={(e) => setForm({ ...form, purchase_purpose: e.target.value })} placeholder="Home, family, future use" /></label>
            <label className="text-sm font-semibold text-slateInk">Expected timeline<input className="field mt-1" value={form.expected_purchase_timeline ?? ""} onChange={(e) => setForm({ ...form, expected_purchase_timeline: e.target.value })} placeholder="This year / exploring" /></label>
            <label className="text-sm font-semibold text-slateInk sm:col-span-2">Address<textarea className="field field-textarea mt-1" rows={2} value={form.address ?? ""} onChange={(e) => setForm({ ...form, address: e.target.value })} /></label>
            <label className="flex items-center gap-3 text-sm text-slateInk sm:col-span-2"><input type="checkbox" checked={Boolean(form.contact_consent)} onChange={(e) => setForm({ ...form, contact_consent: e.target.checked })} className="h-4 w-4" />Allow EDR to contact me about relevant property opportunities.</label>
            <button disabled={loading} className="btn-primary w-fit disabled:opacity-60">{loading ? "Loading…" : "Save preferences"}</button>
          </form>
        </Card>

        <Card>
          <h2 className="font-display text-xl font-semibold">Security</h2>
          <div className="mt-4">
            <InlineAlert tone="info">
              Your session uses token authentication. Signing out removes the token from this browser.
              Access to every record is enforced on the server by role.
            </InlineAlert>
          </div>
          <button onClick={logout} className="btn-secondary mt-5">Sign out</button>
          <p className="mt-4 text-xs leading-relaxed text-slateInk">
            To update your profile details securely, contact the team through the support channel so the
            change can be verified.
          </p>
        </Card>
      </div>
    </PortalShell>
  );
}
