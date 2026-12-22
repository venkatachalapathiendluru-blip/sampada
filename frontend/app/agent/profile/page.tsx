"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { Card, InlineAlert, StatusBadge } from "@/components/ui/kit";
import { useAuth } from "@/lib/auth";

export default function AgentProfilePage() {
  const { user, logout } = useAuth();
  return (
    <PortalShell area="agent" title="Profile" subtitle="Your partner account">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="font-display text-xl font-semibold">Account details</h2>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between"><dt className="text-slateInk">Username</dt><dd className="font-semibold">{user?.username}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Name</dt><dd className="font-semibold">{[user?.first_name, user?.last_name].filter(Boolean).join(" ") || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Email</dt><dd className="font-semibold">{user?.email || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Role</dt><dd className="font-semibold">{user?.role}</dd></div>
            <div className="flex justify-between"><dt className="text-slateInk">Verification</dt><dd><StatusBadge status={user?.is_verified ? "VERIFIED" : "PENDING"} /></dd></div>
          </dl>
        </Card>
        <Card>
          <h2 className="font-display text-xl font-semibold">Commission policy</h2>
          <div className="mt-4">
            <InlineAlert tone="warning">
              Commission calculation and payouts are disabled until an approved policy and the required
              legal and financial approvals are recorded.
            </InlineAlert>
          </div>
          <button onClick={logout} className="btn-secondary mt-5">Sign out</button>
        </Card>
      </div>
    </PortalShell>
  );
}
