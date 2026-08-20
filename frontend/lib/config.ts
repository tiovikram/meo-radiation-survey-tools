/** Server-side configuration, read at request time -- never at build time,
 * so a ConfigMap change on EKS takes effect without a rebuild. */
export function backendServiceUrl(): string {
  const url = process.env.BACKEND_SERVICE_URL;
  if (!url) {
    throw new Error(
      "BACKEND_SERVICE_URL is not set. Copy .env.local.example to .env.local " +
        "for local development, or set it in the deployment ConfigMap.",
    );
  }
  return url.replace(/\/$/, "");
}
