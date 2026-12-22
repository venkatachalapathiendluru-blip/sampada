import { RoleGate } from "@/lib/protected";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <RoleGate allow={["ADMIN", "OWNER", "SALES", "ACCOUNTS", "DOCUMENTS"]}>{children}</RoleGate>;
}
