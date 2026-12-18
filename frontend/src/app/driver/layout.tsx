import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";

export default function DriverLayout({ children }: { children: ReactNode }) {
  return <AppShell role="driver">{children}</AppShell>;
}
