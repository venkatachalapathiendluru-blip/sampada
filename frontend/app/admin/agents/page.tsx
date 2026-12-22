import { PortalShell } from "@/components/portal/portal-shell";
import { GovernanceNote } from "@/components/portal/governance-note";

export default function AdminAgentsPage() {
  return (
    <PortalShell area="admin" title="Agents" subtitle="Partner verification and referrals">
      <GovernanceNote
        title="Partner accounts are verified in the backend admin"
        description="Agent profiles, verification status and referrals are managed in the secured backend admin. Commission calculation and payouts remain disabled until an approved policy is recorded."
        points={[
          "Each agent has a unique agent code and verification status.",
          "Referral conversion is tracked against the purchase.",
          "Commission entries stay pending until policy approval.",
          "No payouts are enabled by default.",
        ]}
        adminPath="partners/agentprofile/"
      />
    </PortalShell>
  );
}
