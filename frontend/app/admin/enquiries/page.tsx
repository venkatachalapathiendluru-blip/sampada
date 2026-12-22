import { PortalShell } from "@/components/portal/portal-shell";
import { GovernanceNote } from "@/components/portal/governance-note";

export default function AdminEnquiriesPage() {
  return (
    <PortalShell area="admin" title="Enquiries" subtitle="Consented website and agent enquiries">
      <GovernanceNote
        title="Enquiries are captured with consent"
        description="Website enquiries are stored only with explicit contact consent. They are reviewed and assigned in the backend admin so that follow-up is recorded against the right person."
        points={[
          "Contact consent is required and validated by the backend.",
          "Enquiries can be assigned to a partner or sales owner.",
          "Follow-ups are recorded against the customer record.",
          "No automated marketing messages are sent.",
        ]}
        adminPath="crm/enquiry/"
      />
    </PortalShell>
  );
}
