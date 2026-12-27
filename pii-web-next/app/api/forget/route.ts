import type { NextRequest } from "next/server";
import { proxyToApi } from "@/lib/server/proxy";

export function POST(req: NextRequest) {
  return proxyToApi(req, "/api/forget");
}
