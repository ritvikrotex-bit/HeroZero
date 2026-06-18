import { Loader2, Plug, Trash2 } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

import { BrokerStatusBadge } from "./BrokerStatusBadge";
import { useBrokers, useDeleteBroker, useTestConnection } from "./hooks";
import type { Broker, BrokerConnectionResult } from "./types";

function ConnectionInfo({ result }: { result: BrokerConnectionResult }) {
  if (!result.connected) {
    return <span className="text-xs text-destructive">{result.message}</span>;
  }
  return (
    <span className="text-xs text-muted-foreground">
      {result.latency_ms != null && <>{result.latency_ms} ms · </>}
      {result.balance != null && <>bal ${result.balance.toLocaleString()} · </>}
      {result.free_margin != null && (
        <>free ${result.free_margin.toLocaleString()}</>
      )}
    </span>
  );
}

function BrokerRow({ broker }: { broker: Broker }) {
  const testConnection = useTestConnection();
  const deleteBroker = useDeleteBroker();
  const [result, setResult] = React.useState<BrokerConnectionResult | null>(
    null,
  );

  const handleTest = () =>
    testConnection.mutate(broker.id, { onSuccess: setResult });

  return (
    <TableRow>
      <TableCell className="font-medium">{broker.name}</TableCell>
      <TableCell className="font-mono text-xs">{broker.mt5_login}</TableCell>
      <TableCell className="text-muted-foreground">{broker.server}</TableCell>
      <TableCell>1:{broker.leverage}</TableCell>
      <TableCell>
        <div className="flex flex-col gap-1">
          <BrokerStatusBadge status={broker.status} />
          {result && <ConnectionInfo result={result} />}
        </div>
      </TableCell>
      <TableCell className="text-right">
        <div className="flex justify-end gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={handleTest}
            disabled={testConnection.isPending}
          >
            {testConnection.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plug className="h-4 w-4" />
            )}
            Test
          </Button>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Delete broker"
            onClick={() => deleteBroker.mutate(broker.id)}
            disabled={deleteBroker.isPending}
          >
            <Trash2 className="h-4 w-4 text-destructive" />
          </Button>
        </div>
      </TableCell>
    </TableRow>
  );
}

export function BrokerList() {
  const { data: brokers, isLoading, isError } = useBrokers();

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 p-8 text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin" /> Loading brokers…
      </div>
    );
  }

  if (isError) {
    return (
      <div className="p-8 text-sm text-destructive">
        Could not reach the backend at the configured API URL. Start the FastAPI
        server and refresh.
      </div>
    );
  }

  if (!brokers || brokers.length === 0) {
    return (
      <div className="p-8 text-center text-sm text-muted-foreground">
        No brokers yet. Add your first MT5 connection to get started.
      </div>
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Login</TableHead>
          <TableHead>Server</TableHead>
          <TableHead>Leverage</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {brokers.map((broker) => (
          <BrokerRow key={broker.id} broker={broker} />
        ))}
      </TableBody>
    </Table>
  );
}
