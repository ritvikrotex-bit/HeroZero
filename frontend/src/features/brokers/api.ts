import { api } from "@/lib/api";

import type {
  Broker,
  BrokerConnectionResult,
  BrokerCreateInput,
} from "./types";

export async function fetchBrokers(): Promise<Broker[]> {
  const { data } = await api.get<Broker[]>("/brokers");
  return data;
}

export async function createBroker(input: BrokerCreateInput): Promise<Broker> {
  const { data } = await api.post<Broker>("/brokers", input);
  return data;
}

export async function deleteBroker(id: string): Promise<void> {
  await api.delete(`/brokers/${id}`);
}

export async function testBrokerConnection(
  id: string,
): Promise<BrokerConnectionResult> {
  const { data } = await api.post<BrokerConnectionResult>(
    `/brokers/${id}/test-connection`,
  );
  return data;
}
