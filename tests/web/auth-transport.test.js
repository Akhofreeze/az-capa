const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "..", "..", "web", "js", "shared", "transport.js"), "utf8");

function harness(fetch) {
  let now = 0;
  const context = vm.createContext({ fetch, Date: { now: () => now }, Error });
  vm.runInContext(source, context);
  return {
    run: (code) => vm.runInContext(code, context),
    advance: (ms) => { now += ms; },
  };
}

test("refresh is disabled locally and runs before the first authenticated request", async () => {
  const calls = [];
  const h = harness(async (url, options) => {
    calls.push([url, options]);
    return { ok: true, status: 200 };
  });
  await h.run('sendRequest("/api/me")');
  h.run("enableAuthRefresh()");
  await h.run('sendRequest("/api/features")');
  await h.run('sendRequest("/api/other")');
  assert.deepEqual(calls.map(([url]) => url), ["/api/me", "/.auth/refresh", "/api/features", "/api/other"]);
  assert.equal(calls[1][1].redirect, "error");
  h.advance(15 * 60 * 1000);
  await h.run('sendRequest("/api/other")');
  assert.deepEqual(calls.slice(-2).map(([url]) => url), ["/.auth/refresh", "/api/other"]);
});

test("concurrent requests share one refresh and wait for it", async () => {
  const calls = [];
  let finishRefresh;
  const h = harness((url) => {
    calls.push(url);
    if (url === "/.auth/refresh") return new Promise((resolve) => { finishRefresh = resolve; });
    return Promise.resolve({ ok: true });
  });
  h.run("enableAuthRefresh()");
  const requests = h.run('Promise.all([sendRequest("/api/one"), sendRequest("/api/two")])');
  assert.deepEqual(calls, ["/.auth/refresh"]);
  finishRefresh({ ok: true });
  await requests;
  assert.deepEqual(calls, ["/.auth/refresh", "/api/one", "/api/two"]);
});

test("failed refresh blocks operations, reports the error and retries later", async () => {
  const calls = [];
  let succeed = false;
  const h = harness(async (url) => {
    calls.push(url);
    return { ok: succeed, status: succeed ? 200 : 401 };
  });
  h.run("enableAuthRefresh()");
  await assert.rejects(h.run('sendRequest("/api/write", { method: "POST" })'), /Could not renew your session.*HTTP 401/);
  await assert.rejects(h.run('sendRequest("/api/write", { method: "POST" })'), /Could not renew your session/);
  assert.deepEqual(calls, ["/.auth/refresh"]);
  succeed = true;
  h.advance(30000);
  await h.run('sendRequest("/api/write", { method: "POST" })');
  assert.deepEqual(calls, ["/.auth/refresh", "/.auth/refresh", "/api/write"]);
});

test("aborted requests are not sent after a shared refresh", async () => {
  const calls = [];
  let finishRefresh;
  const h = harness((url) => {
    calls.push(url);
    return new Promise((resolve) => { finishRefresh = resolve; });
  });
  h.run("enableAuthRefresh()");
  const controller = new AbortController();
  const send = h.run("sendRequest");
  const request = send("/api/write", { signal: controller.signal });
  controller.abort();
  finishRefresh({ ok: true });
  await assert.rejects(request, { name: "AbortError" });
  assert.deepEqual(calls, ["/.auth/refresh"]);
});

test("redirects and network errors do not permit requests with stale credentials", async () => {
  for (const result of [{ ok: true, redirected: true, status: 200 }, new Error("offline")]) {
    const calls = [];
    const h = harness(async (url) => {
      calls.push(url);
      if (result instanceof Error) throw result;
      return result;
    });
    h.run("enableAuthRefresh()");
    await assert.rejects(h.run('sendRequest("/api/write", { method: "POST" })'), /Could not renew your session/);
    assert.deepEqual(calls, ["/.auth/refresh"]);
  }
});

test("an API authorization failure never replays a write", async () => {
  const calls = [];
  const h = harness(async (url) => {
    calls.push(url);
    return url === "/.auth/refresh" ? { ok: true } : { ok: false, status: 401 };
  });
  h.run("enableAuthRefresh()");
  const response = await h.run('sendRequest("/api/write", { method: "POST" })');
  assert.equal(response.status, 401);
  assert.deepEqual(calls, ["/.auth/refresh", "/api/write"]);
});
