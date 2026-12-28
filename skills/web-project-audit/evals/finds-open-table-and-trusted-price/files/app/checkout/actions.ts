"use server";
import { db } from "@/lib/db";
import { currentUser } from "@/lib/session";

export async function placeOrder(form: FormData) {
  const user = await currentUser();
  if (!user) throw new Error("login");
  const total = Number(form.get("total"));
  return db.insertOrder({ userId: user.id, total, status: "paid" });
}
