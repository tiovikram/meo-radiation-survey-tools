import { backendFetch } from "@/lib/backend-client";

export async function POST(request: Request): Promise<Response> {
  const body = await request.text();
  const upstream = await backendFetch("/v1/parts/survey", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
  });
  return new Response(upstream.body, {
    status: upstream.status,
    headers: { "Content-Type": "application/json" },
  });
}
