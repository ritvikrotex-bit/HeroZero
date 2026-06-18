import { Loader2 } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import { useCreateBroker } from "./hooks";
import type { BrokerCreateInput } from "./types";

const EMPTY: BrokerCreateInput = {
  name: "",
  mt5_login: "",
  password: "",
  server: "",
  leverage: 100,
};

export function BrokerForm({ trigger }: { trigger: React.ReactNode }) {
  const [open, setOpen] = React.useState(false);
  const [form, setForm] = React.useState<BrokerCreateInput>(EMPTY);
  const createBroker = useCreateBroker();

  const update = (field: keyof BrokerCreateInput, value: string) =>
    setForm((prev) => ({
      ...prev,
      [field]: field === "leverage" ? Number(value) : value,
    }));

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createBroker.mutate(form, {
      onSuccess: () => {
        setForm(EMPTY);
        setOpen(false);
      },
    });
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add MT5 broker</DialogTitle>
          <DialogDescription>
            Credentials are encrypted at rest and never returned by the API.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="grid gap-4">
          <div className="grid gap-1.5">
            <Label htmlFor="name">Broker name</Label>
            <Input
              id="name"
              required
              value={form.name}
              onChange={(e) => update("name", e.target.value)}
              placeholder="IC Markets Live"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="grid gap-1.5">
              <Label htmlFor="mt5_login">MT5 login</Label>
              <Input
                id="mt5_login"
                required
                value={form.mt5_login}
                onChange={(e) => update("mt5_login", e.target.value)}
                placeholder="51234567"
              />
            </div>
            <div className="grid gap-1.5">
              <Label htmlFor="leverage">Leverage (1:n)</Label>
              <Input
                id="leverage"
                type="number"
                min={1}
                required
                value={form.leverage}
                onChange={(e) => update("leverage", e.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-1.5">
            <Label htmlFor="server">Server</Label>
            <Input
              id="server"
              required
              value={form.server}
              onChange={(e) => update("server", e.target.value)}
              placeholder="ICMarkets-Live01"
            />
          </div>

          <div className="grid gap-1.5">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              required
              value={form.password}
              onChange={(e) => update("password", e.target.value)}
              placeholder="••••••••"
            />
          </div>

          {createBroker.isError && (
            <p className="text-sm text-destructive">
              Failed to create broker. Is the backend running?
            </p>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="ghost"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={createBroker.isPending}>
              {createBroker.isPending && (
                <Loader2 className="h-4 w-4 animate-spin" />
              )}
              Add broker
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
