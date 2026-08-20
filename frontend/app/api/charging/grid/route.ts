import { backendFetch } from "@/lib/backend-client";

export async function POST(request: Request): Promise<Response> {
  const upstream = await backendFetch("/v1/charging/grid", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: await request.text(),
  });
  return new Response(upstream.body, {
    status: upstream.status,
    headers: { "Content-Type": "application/json" },
  });
}
