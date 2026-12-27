import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, hasAccess } from "@/lib/server/access";

/** Forward a JSON request to the Python API, adding the server-side API key. */
export async function proxyToApi(req: NextRequest, path: string): Promise<NextResponse> {
  if (!hasAccess(req.cookies.get(ACCESS_COOKIE)?.value)) {
    return NextResponse.json({ error: "Password required" }, { status: 401 });
  }

  const baseUrl = process.env.PII_API_BASE_URL || "http://127.0.0.1:8080";
  const apiKey = process.env.PII_FIREWALL_API_KEY;

  try {
    const payload = await req.json();
    const response = await fetch(`${baseUrl}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(apiKey ? { "x-api-key": apiKey } : {}),
      },
      body: JSON.stringify(payload),
      cache: "no-store",
    });

    const text = await response.text();
    if (!response.ok) {
      return NextResponse.json(
        { error: `Upstream ${response.status}`, detail: text },
        { status: response.status },
      );
    }

    return new NextResponse(text, {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  } catch (err) {
    return NextResponse.json({ error: "Proxy error", detail: String(err) }, { status: 500 });
  }
}
