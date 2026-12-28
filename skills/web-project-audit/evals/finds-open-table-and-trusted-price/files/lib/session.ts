import { cookies } from "next/headers";
import { createClient } from "@supabase/supabase-js";

export async function currentUser() {
  const token = (await cookies()).get("sb-token")?.value;
  if (!token) return null;
  const supabase = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!);
  const { data, error } = await supabase.auth.getUser(token);
  return error ? null : data.user;
}
