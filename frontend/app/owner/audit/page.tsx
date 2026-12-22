import { PortalShell } from "@/components/portal/portal-shell";
import { GovernanceNote } from "@/components/portal/governance-note";

export default function OwnerAuditPage() {
  return (
    <PortalShell area="owner" title="Audit overview" subtitle="Controls, evidence and reconciliation">
      <GovernanceNote
        title="Owner-level oversight"
        description="The owner view provides a portfolio-level picture of funds, obligations and reconciliation. Detailed audit events and reconciliation records are reviewed in the secured backend admin."
        points={[
          "Verified funds and unverified submissions are separated.",
          "Scheduled, approved and paid obligations are distinguished.",
          "Overdue obligations and reconciliation discrepancies are surfaced.",
          "Audit events are append-only and attributable.",
        ]}
        adminPath="reporting/reconciliationrecord/"
      />
    </PortalShell>
  );
}
