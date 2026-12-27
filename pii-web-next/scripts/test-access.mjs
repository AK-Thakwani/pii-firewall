// Checks the password and the API key against the production build.
// Usage: npm run build && npm test
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { after, before, test } from "node:test";

const keys = [];
const api = createServer((req, res) => {
  keys.push(req.headers["x-api-key"]);
  req.resume();
  res.setHeader("Content-Type", "application/json").end('{"ok":true}');
});
const children = [];

async function start(port, env) {
  const child = spawn(process.execPath, [".next/standalone/server.js"], {
    env: {
      ...process.env,
      PLAYGROUND_PASSWORD: "",
      PII_FIREWALL_API_KEY: "",
      PII_API_BASE_URL: `http://127.0.0.1:${api.address().port}`,
      HOSTNAME: "127.0.0.1",
      PORT: String(port),
      ...env,
    },
    stdio: "ignore",
  });
  children.push(child);
  const url = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 100; i++) {
    if (await fetch(url).then((r) => r.ok, () => false)) return url;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`Server on port ${port} did not start`);
}

const post = (url, body = {}, headers = {}) =>
  fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });

let open;
let locked;
before(async () => {
  await new Promise((resolve) => api.listen(0, "127.0.0.1", resolve));
  [open, locked] = await Promise.all([
    start(13110, {}),
    start(13111, { PLAYGROUND_PASSWORD: "test-only", PII_FIREWALL_API_KEY: "test-key" }),
  ]);
});
after(() => {
  children.forEach((child) => child.kill());
  api.close();
});

test("without configuration there is no password and no API key", async () => {
  assert.match(await (await fetch(open)).text(), /Chat Lab/);
  assert.equal((await post(`${open}/api/run`)).status, 200);
  assert.equal(keys.at(-1), undefined);
});

test("the password protects the page and the API", async () => {
  const calls = keys.length;
  assert.match(await (await fetch(locked)).text(), /Enter password/);
  for (const path of ["run", "forget"]) {
    assert.equal((await post(`${locked}/api/${path}`)).status, 401);
    const forged = await post(`${locked}/api/${path}`, {}, { Cookie: "pf_access=1" });
    assert.equal(forged.status, 401);
  }
  for (const password of ["wrong", "", null, 1]) {
    assert.equal((await post(`${locked}/api/access`, { password })).status, 401);
  }
  assert.equal(keys.length, calls, "a rejected request must not reach the backend");
});

test("the right password opens a session that sends the API key", async () => {
  const login = await post(`${locked}/api/access`, { password: "test-only" });
  assert.equal(login.status, 200);
  const cookie = login.headers.get("set-cookie");
  assert.match(cookie, /HttpOnly/i);
  assert.ok(!cookie.includes("test-only"));

  const headers = { Cookie: cookie.split(";")[0] };
  assert.match(await (await fetch(locked, { headers })).text(), /Chat Lab/);
  for (const path of ["run", "forget"]) {
    assert.equal((await post(`${locked}/api/${path}`, {}, headers)).status, 200);
    assert.equal(keys.at(-1), "test-key");
  }
});
