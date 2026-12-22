import { RoleGate } from "@/lib/protected";

export default function CustomerLayout({ children }: { children: React.ReactNode }) {
  return <RoleGate allow={["CUSTOMER"]}>{children}</RoleGate>;
}
