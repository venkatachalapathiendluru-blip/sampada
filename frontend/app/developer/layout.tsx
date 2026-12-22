import { RoleGate } from "@/lib/protected";

export default function DeveloperLayout({ children }: { children: React.ReactNode }) {
  return <RoleGate allow={["DEVELOPER"]}>{children}</RoleGate>;
}
