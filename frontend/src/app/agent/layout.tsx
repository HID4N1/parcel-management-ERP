import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";

export default function AgentLayout({ children }: { children: ReactNode }) {
  return <AppShell role="agent">{children}</AppShell>;
}
