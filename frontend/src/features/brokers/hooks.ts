import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  createBroker,
  deleteBroker,
  fetchBrokers,
  testBrokerConnection,
} from "./api";
import type { BrokerCreateInput } from "./types";

const BROKERS_KEY = ["brokers"] as const;

export function useBrokers() {
  return useQuery({
    queryKey: BROKERS_KEY,
    queryFn: fetchBrokers,
  });
}

export function useCreateBroker() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: BrokerCreateInput) => createBroker(input),
    onSuccess: () => qc.invalidateQueries({ queryKey: BROKERS_KEY }),
  });
}

export function useDeleteBroker() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteBroker(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: BROKERS_KEY }),
  });
}

export function useTestConnection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => testBrokerConnection(id),
    // status may change as a side-effect of the test → refresh the list.
    onSuccess: () => qc.invalidateQueries({ queryKey: BROKERS_KEY }),
  });
}
