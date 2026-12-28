import { currentUser } from "./session";

// Wraps a route handler. Roles come from app_metadata, which users cannot edit.
export function adminOnly(handler: (request: Request) => Promise<Response>) {
  return async (request: Request) => {
    const user = await currentUser();
    if (user?.app_metadata.role !== "admin") return new Response("Forbidden", { status: 403 });
    return handler(request);
  };
}
