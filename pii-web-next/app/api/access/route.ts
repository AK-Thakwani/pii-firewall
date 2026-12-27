import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, isPassword, sessionToken } from "@/lib/server/access";

/** Exchange the playground password for a session cookie. */
export async function POST(req: NextRequest) {
  const token = sessionToken();
  if (token === null) return NextResponse.json({ ok: true });

  const body = await req.json().catch(() => null);
  if (!isPassword(body?.password)) {
    return NextResponse.json({ error: "Incorrect password" }, { status: 401 });
  }

  const protocol = req.headers.get("x-forwarded-proto") ?? req.nextUrl.protocol;
  const response = NextResponse.json({ ok: true });
  response.cookies.set(ACCESS_COOKIE, token, {
    httpOnly: true,
    sameSite: "strict",
    secure: protocol.startsWith("https"),
    path: "/",
  });
  return response;
}
