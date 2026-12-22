"use client";

import { PortalShell } from "@/components/portal/portal-shell";
import { BackendAdminLink } from "@/components/portal/governance-note";
import { DataTable, ErrorState, LoadingBlock, StatusBadge } from "@/components/ui/kit";
import { useApi } from "@/lib/use-api";
import { titleCase } from "@/lib/format";
import type { Project } from "@/lib/types";

export default function AdminProjectsPage() {
  const { data, loading, error, reload } = useApi<Project[]>("/public/projects/");

  return (
    <PortalShell
      area="admin"
      title="Projects"
      subtitle="Published project records"
      actions={<BackendAdminLink path="projects/project/" label="Manage projects" />}
    >
      <div className="space-y-5">
        {loading ? <LoadingBlock rows={4} /> : null}
        {error ? <ErrorState message={error} onRetry={reload} /> : null}
        {data ? (
          <DataTable head={["Project", "Location", "Type", "Publication", "Title", "Documents", "Demo"]}>
            {data.map((project) => (
              <tr key={project.id} className="hover:bg-emerald-50/60">
                <td className="px-5 py-4 font-semibold">{project.name}</td>
                <td className="px-5 py-4 text-sm text-slateInk">{project.location}</td>
                <td className="px-5 py-4 text-sm">{titleCase(project.property_type)}</td>
                <td className="px-5 py-4"><StatusBadge status={project.publication_status} /></td>
                <td className="px-5 py-4"><StatusBadge status={project.verified_title_status} /></td>
                <td className="px-5 py-4"><StatusBadge status={project.documents_status} /></td>
                <td className="px-5 py-4 text-sm">{project.is_demo ? "Yes" : "No"}</td>
              </tr>
            ))}
          </DataTable>
        ) : null}
        <p className="text-xs leading-relaxed text-slateInk">
          Creating and editing project records — including verified title status, documents and exact
          locations — is performed in the secured backend admin. Only published records appear on the
          public site.
        </p>
      </div>
    </PortalShell>
  );
}
