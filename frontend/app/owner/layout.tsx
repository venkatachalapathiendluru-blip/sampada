import { RoleGate } from "@/lib/protected";

export default function OwnerLayout({ children }: { children: React.ReactNode }) {
  return <RoleGate allow={["OWNER"]}>{children}</RoleGate>;
}
