export type BrokerStatus = "active" | "inactive" | "error";

export interface Broker {
  id: string;
  name: string;
  mt5_login: string;
  server: string;
  leverage: number;
  status: BrokerStatus;
  created_at: string;
  updated_at: string;
}

export interface BrokerCreateInput {
  name: string;
  mt5_login: string;
  password: string;
  server: string;
  leverage: number;
}

export interface BrokerConnectionResult {
  broker_id: string;
  connected: boolean;
  status: BrokerStatus;
  message: string;
  server_time: string | null;
  balance: number | null;
  equity: number | null;
  free_margin: number | null;
  latency_ms: number | null;
}
