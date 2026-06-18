import {
  BarChart3,
  CalendarClock,
  GitFork,
  LayoutDashboard,
  Server,
  ShieldAlert,
  Zap,
} from "lucide-react";
import * as React from "react";

import { cn } from "@/lib/utils";

const NAV = [
  { label: "Dashboard", icon: LayoutDashboard, active: false, soon: true },
  { label: "Brokers", icon: Server, active: true, soon: false },
  { label: "News", icon: CalendarClock, active: false, soon: true },
  { label: "Strategies", icon: GitFork, active: false, soon: true },
  { label: "Risk", icon: ShieldAlert, active: false, soon: true },
  { label: "Analytics", icon: BarChart3, active: false, soon: true },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-border bg-card/50 md:flex">
        <div className="flex items-center gap-2 px-5 py-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary/15 text-primary">
            <Zap className="h-4 w-4" />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold">Hero-Zero</div>
            <div className="text-[11px] text-muted-foreground">
              Cross-Broker News
            </div>
          </div>
        </div>

        <nav className="flex flex-col gap-1 px-3 py-2">
          {NAV.map(({ label, icon: Icon, active, soon }) => (
            <div
              key={label}
              className={cn(
                "flex items-center justify-between rounded-md px-3 py-2 text-sm",
                active
                  ? "bg-primary/15 font-medium text-primary"
                  : "text-muted-foreground",
                soon && "cursor-default opacity-60",
              )}
            >
              <span className="flex items-center gap-2.5">
                <Icon className="h-4 w-4" />
                {label}
              </span>
              {soon && (
                <span className="text-[10px] uppercase tracking-wide">
                  soon
                </span>
              )}
            </div>
          ))}
        </nav>

        <div className="mt-auto px-5 py-4 text-[11px] text-muted-foreground">
          MVP · Broker Management slice
        </div>
      </aside>

      <main className="flex-1">
        <header className="flex h-14 items-center justify-between border-b border-border px-6">
          <span className="text-sm text-muted-foreground">
            Python brain · MT5 hands (mock)
          </span>
          <span className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className="h-2 w-2 rounded-full bg-success" />
            mock execution engine
          </span>
        </header>
        <div className="mx-auto max-w-6xl p-6">{children}</div>
      </main>
    </div>
  );
}
