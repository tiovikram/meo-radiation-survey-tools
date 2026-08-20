import { backendFetch } from "@/lib/backend-client";

export async function GET(request: Request): Promise<Response> {
  const { searchParams } = new URL(request.url);
  const upstream = await backendFetch(
    `/v1/parts/search?q=${encodeURIComponent(searchParams.get("q") ?? "")}`,
    { method: "GET" },
  );
  return new Response(upstream.body, {
    status: upstream.status,
    headers: { "Content-Type": "application/json" },
  });
}
