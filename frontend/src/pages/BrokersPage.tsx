import { Plus } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { BrokerForm } from "@/features/brokers/BrokerForm";
import { BrokerList } from "@/features/brokers/BrokerList";

export function BrokersPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Brokers</h1>
          <p className="text-sm text-muted-foreground">
            Manage MT5 account connections used for cross-broker execution.
          </p>
        </div>
        <BrokerForm
          trigger={
            <Button>
              <Plus className="h-4 w-4" />
              Add broker
            </Button>
          }
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Connected brokers</CardTitle>
          <CardDescription>
            Run a connection test to pull live balance, free margin and latency
            from the (mock) MT5 terminal.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <BrokerList />
        </CardContent>
      </Card>
    </div>
  );
}
