import "server-only";
import { createClient } from "@supabase/supabase-js";

const admin = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.SUPABASE_SERVICE_ROLE_KEY!);

export const db = {
  insertOrder: async (o: { userId: string; total: number; status: string }) =>
    (await admin.from("orders").insert({ user_id: o.userId, total: o.total, status: o.status })).error === null,
  salesReport: async () => (await admin.from("orders").select("total, status")).data ?? [],
};
