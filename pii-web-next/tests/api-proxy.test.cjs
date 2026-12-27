const { afterEach, test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const { runInThisContext } = require("node:vm");
const ts = require("typescript");
const { NextRequest } = require("next/server");

// Compile the real route handlers with the project's existing TypeScript dependency.
function loadRoute(endpoint) {
  const filename = path.join(__dirname, "..", "app", "api", endpoint, "route.ts");
  const { outputText } = ts.transpileModule(readFileSync(filename, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const exports = {};
  runInThisContext(`(function(require, exports) { ${outputText}\n})`, { filename })(require, exports);
  return exports.POST;
}

const originalFetch = global.fetch;
const originalKey = process.env.PII_FIREWALL_API_KEY;
const originalBaseUrl = process.env.PII_API_BASE_URL;
const baseUrl = "http://backend.test";

afterEach(() => {
  global.fetch = originalFetch;
  if (originalKey === undefined) delete process.env.PII_FIREWALL_API_KEY;
  else process.env.PII_FIREWALL_API_KEY = originalKey;
  if (originalBaseUrl === undefined) delete process.env.PII_API_BASE_URL;
  else process.env.PII_API_BASE_URL = originalBaseUrl;
});

for (const endpoint of ["run", "forget"]) {
  for (const [name, key] of [["configured", "test-server-key"], ["unset", undefined], ["empty", ""]]) {
    test(`${endpoint}: forwards only the configured server key (${name})`, async () => {
      process.env.PII_API_BASE_URL = baseUrl;
      if (key === undefined) delete process.env.PII_FIREWALL_API_KEY;
      else process.env.PII_FIREWALL_API_KEY = key;

      const handler = loadRoute(endpoint);
      const payload = { test: true };
      let called = false;
      global.fetch = async (url, options) => {
        called = true;
        assert.equal(url, `${baseUrl}/api/${endpoint}`);
        assert.equal(options.method, "POST");
        assert.equal(options.cache, "no-store");
        assert.deepEqual(JSON.parse(options.body), payload);
        const headers = new Headers(options.headers);
        assert.equal(headers.get("content-type"), "application/json");
        assert.equal(headers.get("x-api-key"), key || null);
        return new Response('{"ok":true}', { status: 200 });
      };

      // A client-provided key must never override the trusted server configuration.
      const req = new NextRequest(`http://frontend.test/api/${endpoint}`, {
        method: "POST",
        headers: { "content-type": "application/json", "x-api-key": "client-key" },
        body: JSON.stringify(payload),
      });
      const res = await handler(req);
      assert.equal(called, true);
      assert.equal(res.status, 200);
      assert.deepEqual(await res.json(), { ok: true });
      assert.equal(res.headers.has("x-api-key"), false);
    });
  }

  test(`${endpoint}: preserves upstream unauthorized response`, async () => {
    process.env.PII_FIREWALL_API_KEY = "test-server-key";
    const handler = loadRoute(endpoint);
    global.fetch = async () => new Response('{"detail":"Unauthorized"}', { status: 401 });
    const result = await handler(new NextRequest(`http://frontend.test/api/${endpoint}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: "{}",
    }));
    assert.equal(result.status, 401);
    assert.equal((await result.json()).error, "Upstream 401");
  });
}
