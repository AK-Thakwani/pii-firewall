import { cookies } from "next/headers";
import { PasswordGate } from "@/components/chat/PasswordGate";
import { Playground } from "@/components/chat/Playground";
import { ACCESS_COOKIE, hasAccess } from "@/lib/server/access";

export default async function Page() {
  // Reading the cookie also makes the page render per request, so the password
  // is read from the environment at runtime and not at build time.
  const session = (await cookies()).get(ACCESS_COOKIE)?.value;
  return hasAccess(session) ? <Playground /> : <PasswordGate />;
}
