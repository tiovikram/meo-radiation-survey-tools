import { backendFetch } from "@/lib/backend-client";

export async function GET(): Promise<Response> {
  const upstream = await backendFetch("/v1/tid/compare/models");
  return new Response(upstream.body, {
    status: upstream.status,
    headers: { "Content-Type": "application/json" },
  });
}
