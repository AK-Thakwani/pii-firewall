import { createHash, createHmac, timingSafeEqual } from "node:crypto";

export const ACCESS_COOKIE = "pf_access";

function sameText(a: string, b: string): boolean {
  const digest = (text: string) => createHash("sha256").update(text).digest();
  return timingSafeEqual(digest(a), digest(b));
}

/** Cookie value for the configured password, or null when no password is required. */
export function sessionToken(): string | null {
  const password = process.env.PLAYGROUND_PASSWORD;
  if (!password) return null;
  return createHmac("sha256", password).update("pii-playground-session").digest("hex");
}

export function isPassword(candidate: unknown): boolean {
  const password = process.env.PLAYGROUND_PASSWORD;
  return !!password && typeof candidate === "string" && sameText(candidate, password);
}

export function hasAccess(session: string | undefined): boolean {
  const expected = sessionToken();
  return expected === null || (session !== undefined && sameText(session, expected));
}
