import { readFile } from "node:fs/promises";
import { test } from "node:test";
import assert from "node:assert/strict";

test("as configuracións de Vercel aplican o proxy antes do fallback", async () => {
  const root = JSON.parse(await readFile(new URL("../../vercel.json", import.meta.url), "utf8"));
  const client = JSON.parse(await readFile(new URL("../vercel.json", import.meta.url), "utf8"));
  assert.deepEqual(root.rewrites, client.rewrites);
  const proxy = root.rewrites.findIndex(rule => rule.source === "/api/backend/:path*");
  const fallback = root.rewrites.findIndex(rule => rule.destination === "/index.html");
  assert.ok(proxy >= 0 && fallback > proxy);
  assert.match(root.rewrites[proxy].destination, /^https:\/\/[^/]+\/:path\*$/);
});
