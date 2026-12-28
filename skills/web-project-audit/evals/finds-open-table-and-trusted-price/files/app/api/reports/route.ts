import { adminOnly } from "@/lib/admin-only";
import { db } from "@/lib/db";

export const GET = adminOnly(async () => Response.json(await db.salesReport()));
