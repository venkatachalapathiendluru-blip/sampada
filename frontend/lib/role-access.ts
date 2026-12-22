import type { UserRole } from "@/lib/types";

const ADMIN_ROUTE_ROLES: Record<string, UserRole[]> = {
  "/admin": ["ADMIN", "OWNER"],
  "/admin/projects": ["ADMIN", "OWNER"],
  "/admin/inventory": ["ADMIN", "OWNER"],
  "/admin/enquiries": ["ADMIN", "OWNER", "SALES"],
  "/admin/leads": ["ADMIN", "OWNER", "SALES"],
  "/admin/purchases": ["ADMIN", "OWNER", "SALES"],
  "/admin/payments": ["ADMIN", "OWNER", "ACCOUNTS"],
  "/admin/cashback": ["ADMIN", "OWNER", "ACCOUNTS"],
  "/admin/documents": ["ADMIN", "OWNER", "SALES", "ACCOUNTS", "DOCUMENTS"],
  "/admin/reconciliations": ["ADMIN", "OWNER", "ACCOUNTS"],
  "/admin/agents": ["ADMIN", "OWNER", "SALES"],
  "/admin/reports": ["ADMIN", "OWNER", "ACCOUNTS"],
  "/admin/audit": ["ADMIN", "OWNER"],
};

export function roleCanAccessPath(role: UserRole, pathname: string): boolean {
  const route = Object.keys(ADMIN_ROUTE_ROLES)
    .filter((path) => pathname === path || pathname.startsWith(`${path}/`))
    .sort((left, right) => right.length - left.length)[0];

  return !route || ADMIN_ROUTE_ROLES[route].includes(role);
}
