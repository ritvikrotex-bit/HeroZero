import { Activity, CircleSlash, TriangleAlert } from "lucide-react";

import { Badge } from "@/components/ui/badge";

import type { BrokerStatus } from "./types";

const CONFIG: Record<
  BrokerStatus,
  { label: string; variant: "success" | "muted" | "destructive"; Icon: typeof Activity }
> = {
  active: { label: "Active", variant: "success", Icon: Activity },
  inactive: { label: "Inactive", variant: "muted", Icon: CircleSlash },
  error: { label: "Error", variant: "destructive", Icon: TriangleAlert },
};

export function BrokerStatusBadge({ status }: { status: BrokerStatus }) {
  const { label, variant, Icon } = CONFIG[status];
  return (
    <Badge variant={variant}>
      <Icon className="h-3 w-3" />
      {label}
    </Badge>
  );
}
