import { RoleGate } from "@/lib/protected";

export default function AgentLayout({ children }: { children: React.ReactNode }) {
  return <RoleGate allow={["AGENT"]}>{children}</RoleGate>;
}
