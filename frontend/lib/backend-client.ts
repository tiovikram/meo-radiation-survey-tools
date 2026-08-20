import { backendServiceUrl } from "@/lib/config";

/** Server-side fetch to the backend service. The browser never calls the
 * backend directly; route handlers under app/api proxy through this. */
export async function backendFetch(
  path: string,
  init?: RequestInit,
): Promise<Response> {
  return fetch(`${backendServiceUrl()}${path}`, {
    ...init,
    cache: "no-store",
  });
}
