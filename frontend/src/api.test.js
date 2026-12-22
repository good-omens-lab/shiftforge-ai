import { test } from "node:test";
import assert from "node:assert/strict";
import { fetchWhenReady } from "./api.js";

const json = (status = 200) => new Response('{"status":"ok"}', {
  status, headers: { "content-type": "application/json" }
});

test("retries a sleeping upstream and a startup HTML page", async () => {
  let calls = 0;
  const original = globalThis.fetch;
  globalThis.fetch = async () => [json(503), new Response("<html>Starting</html>",
    { headers: { "content-type": "text/html" } }), json()][calls++];
  try {
    const r = await fetchWhenReady("/api/health", { delayMs: 1 });
    assert.equal(r.status, 200);
    assert.equal(calls, 3);
  } finally { globalThis.fetch = original; }
});

test("returns genuine client errors without repeating the request", async () => {
  const original = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls++; return json(400); };
  try {
    assert.equal((await fetchWhenReady("/api/schedule")).status, 400);
    assert.equal(calls, 1);
  } finally { globalThis.fetch = original; }
});

test("cancellation stops retries", async () => {
  const original = globalThis.fetch;
  const controller = new AbortController();
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    controller.abort();
    return json(503);
  };
  try {
    await assert.rejects(fetchWhenReady("/api/health", { signal: controller.signal }),
      { name: "AbortError" });
    assert.equal(calls, 1);
  } finally { globalThis.fetch = original; }
});

test("persistent gateway errors stop at the configured budget", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => json(502);
  try {
    await assert.rejects(fetchWhenReady("/api/health", {
      budgetMs: 20, delayMs: 5,
    }), /retry window/);
  } finally { globalThis.fetch = original; }
});
