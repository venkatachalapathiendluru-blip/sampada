import { PortalShell } from "@/components/portal/portal-shell";
import { GovernanceNote } from "@/components/portal/governance-note";

export default function AdminAuditPage() {
  return (
    <PortalShell area="admin" title="Audit" subtitle="Immutable activity records">
      <GovernanceNote
        title="Every sensitive action is audited"
        description="Approvals, verifications, disbursements and reversals write immutable audit events. Audit records are viewable in the secured backend admin and are not editable from the browser."
        points={[
          "Actor, action, target and timestamp are recorded.",
          "Records are append-only and protected by controls.",
          "Use them to investigate or evidence any decision.",
          "Access is role-restricted on the server.",
        ]}
        adminPath="core/auditevent/"
      />
    </PortalShell>
  );
}
