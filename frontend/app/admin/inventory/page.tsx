import { PortalShell } from "@/components/portal/portal-shell";
import { GovernanceNote } from "@/components/portal/governance-note";

export default function AdminInventoryPage() {
  return (
    <PortalShell area="admin" title="Inventory" subtitle="Allocations and reservations">
      <GovernanceNote
        title="Inventory is controlled in the backend admin"
        description="Allocations and reservations are financial records. They are created and adjusted only by authorised staff, with an audit trail, so they are managed in the secured backend admin rather than the browser."
        points={[
          "Allocation status: available, held, booked, released.",
          "Reservations track holds with expiry and release reasons.",
          "Approving a purchase books the allocation atomically.",
          "Every change is recorded as an audit event.",
        ]}
        adminPath="inventory/propertyallocation/"
      />
    </PortalShell>
  );
}
