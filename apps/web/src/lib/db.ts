import Dexie, { type Table } from "dexie";
import type { LoggedMeal, LoggedSet } from "@aetheria/shared-types";

export interface PendingMutation {
  id?: number;
  entity: "meal" | "set" | "supplement" | "biometric";
  action: "upsert" | "delete";
  payload: Record<string, unknown>;
  createdAt: string;
}

class AetheriaLocalDB extends Dexie {
  meals!: Table<LoggedMeal, string>;
  sets!: Table<LoggedSet, string>;
  mutationQueue!: Table<PendingMutation, number>;

  constructor() {
    super("aetheria_os_local");
    this.version(1).stores({
      meals: "id, logged_date, meal_slot",
      sets: "id, exercise_id, set_number",
      mutationQueue: "++id, entity, createdAt",
    });
  }
}

export const localDb = typeof window !== "undefined" ? new AetheriaLocalDB() : null;

export async function enqueueOfflineMutation(mutation: Omit<PendingMutation, "createdAt">) {
  if (!localDb) return;
  await localDb.mutationQueue.add({
    ...mutation,
    createdAt: new Date().toISOString(),
  });
}

export async function flushCloudSyncQueue(isPro: boolean, token?: string) {
  if (!localDb || !isPro || !token) return { synced: 0 };
  const pending = await localDb.mutationQueue.toArray();
  if (pending.length === 0) return { synced: 0 };

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const resp = await fetch(`${apiBase}/api/sync/push`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      client_id: "web-pwa",
      mutations: pending,
    }),
  });
  if (resp.ok) {
    await localDb.mutationQueue.clear();
    return { synced: pending.length };
  }
  return { synced: 0 };
}
