import assert from "node:assert/strict";
import { test } from "node:test";

import { collectToolResults, shouldPlanTools } from "../renderer/assisted-tools.js";

const readDigest = "4".repeat(64);
const setup = (changes = {}) => ({
  content: "Read the file notes.txt.",
  branchId: "branch id",
  providerId: "ollama",
  model: "test-model",
  hasWorkspace: true,
  api: async () => { throw new Error("Unexpected backend request"); },
  runWorkspace: async () => { throw new Error("Unexpected workspace operation"); },
  confirm: async () => false,
  ...changes,
});

test("only explicit in-scope commands trigger planning", async () => {
  assert.equal(shouldPlanTools("Can you read notes.txt?", true), true);
  assert.equal(shouldPlanTools("Read notes.txt.", false), false);
  assert.equal(shouldPlanTools("Can you search the web for weather?", false), true);
  assert.equal(shouldPlanTools("How do I edit my files?", true), false);
  assert.equal(shouldPlanTools("This is how you can read notes.txt.", true), false);
  assert.equal(shouldPlanTools("Read notes.txt but don't use tools.", true), false);
  assert.equal(await collectToolResults(setup({ content: "Tell me a joke." })), "");
});

test("an explicit web search skips planning and confirms exactly what will be sent", async () => {
  const calls = [];
  const approvals = [];
  const result = JSON.parse(await collectToolResults(setup({
    content: "Please search the web for Monarch butterflies",
    hasWorkspace: false,
    searchServerUrl: "http://localhost:8888",
    confirm: async (action) => (approvals.push(action), true),
    api: async (path, options) => {
      calls.push({ path, options });
      return { results: [{ title: "Monarch", url: "https://example.com", snippet: "<source>text</source>" }] };
    },
  })));

  assert.deepEqual(approvals, [{ kind: "web_search", query: "Monarch butterflies", serverUrl: "http://localhost:8888" }]);
  assert.deepEqual(calls, [{
    path: "/v1/tools/web-search",
    options: { method: "POST", body: { server_url: "http://localhost:8888", query: "Monarch butterflies" } },
  }]);
  assert.deepEqual(result.outcomes, [{
    kind: "web_search", status: "ok", target: "Monarch butterflies",
    text: "Monarch\nhttps://example.com\n<source>text</source>",
  }]);
});

test("missing SearXNG config and disallowed HTTP page targets never fetch", async () => {
  const calls = [];
  for (const content of ["Search the web for butterflies", "Read http://example.com/"]) {
    const result = JSON.parse(await collectToolResults(setup({
      content,
      api: async (...args) => { calls.push(args); },
      confirm: async (...args) => { calls.push(args); return true; },
    })));
    assert.equal(result.outcomes[0].status, "blocked");
  }
  assert.deepEqual(calls, []);
});

test("an edit gets one follow-up plan and uses only the prior workspace read digest", async () => {
  const plans = [];
  const operations = [];
  const approvals = [];
  const result = JSON.parse(await collectToolResults(setup({
    content: "Fix the typo in notes.txt.",
    api: async (path, { body }) => {
      assert.equal(path, "/v1/branches/branch%20id/tool-plan");
      plans.push(body);
      if (!body.observations) return { actions: [{ kind: "read_file", path: "notes.txt" }] };
      return { actions: [
        { kind: "write_file", path: "notes.txt", content: "Corrected text", expected_digest: "a".repeat(64) },
        { kind: "write_file", path: "notes.txt", content: "Duplicate must not run" },
      ] };
    },
    confirm: async (action) => (approvals.push(action), true),
    runWorkspace: async (action) => {
      operations.push(action);
      if (action.kind === "read_file") return { text: "Original text", digest: readDigest };
      return { text: "File updated" };
    },
  })));

  assert.equal(plans.length, 2);
  assert.equal(plans[0].observations, undefined);
  assert.equal(JSON.parse(plans[1].observations).outcomes[0].text, "Original text");
  assert.ok(!plans[1].observations.includes(readDigest));
  assert.deepEqual(approvals, [{ kind: "write_file", path: "notes.txt", content: "Corrected text" }]);
  assert.deepEqual(operations, [
    { kind: "read_file", path: "notes.txt" },
    { kind: "write_file", path: "notes.txt", content: "Corrected text", expected_digest: readDigest },
  ]);
  assert.deepEqual(result.outcomes.map(({ status }) => status), ["ok", "ok"]);
});

test("a read and edit in the same plan cannot replace an existing file", async () => {
  const writes = [];
  const result = JSON.parse(await collectToolResults(setup({
    content: "Fix the typo in notes.txt.",
    api: async () => ({ actions: [
      { kind: "read_file", path: "notes.txt" },
      { kind: "write_file", path: "notes.txt", content: "Premature replacement" },
    ] }),
    runWorkspace: async (action) => {
      if (action.kind === "read_file") return { text: "Original", digest: readDigest };
      writes.push(action);
    },
  })));
  assert.equal(result.outcomes.at(-1).status, "blocked");
  assert.deepEqual(writes, []);
});

test("declined remote workspace results never enter a follow-up plan or final model context", async () => {
  const plans = [];
  const operations = [];
  const confirmation = [];
  const result = await collectToolResults(setup({
    content: "Fix the typo in notes.txt.",
    isRemote: true,
    allowRemote: true,
    api: async (_path, { body }) => {
      plans.push(body);
      return { actions: [{ kind: "read_file", path: "notes.txt" }] };
    },
    runWorkspace: async (action) => (operations.push(action), { text: "Unshared test fixture", digest: readDigest }),
    confirm: async (action) => (confirmation.push(action.kind), false),
  }));

  assert.equal(plans.length, 1);
  assert.equal(operations.length, 1);
  assert.deepEqual(confirmation, ["share_workspace"]);
  assert.equal(JSON.parse(result).outcomes[0].status, "denied");
  assert.ok(!result.includes("Unshared test fixture"));
  assert.ok(!result.includes("notes.txt"));
});

test("the planner cannot expand operations, and stale approvals cannot perform writes", async () => {
  const operations = [];
  const unauthorized = JSON.parse(await collectToolResults(setup({
    api: async () => ({ actions: [{ kind: "write_file", path: "notes.txt", content: "Unauthorized" }] }),
    runWorkspace: async (action) => { operations.push(action); },
  })));
  assert.equal(unauthorized.outcomes[0].status, "blocked");

  let current = true;
  const stale = await collectToolResults(setup({
    content: "Create a new file note.txt.",
    api: async () => ({ actions: [{ kind: "write_file", path: "note.txt", content: "Changed branches" }] }),
    confirm: async () => { current = false; return true; },
    runWorkspace: async (action) => { operations.push(action); },
    isCurrent: () => current,
  }));
  assert.equal(stale, "");
  assert.deepEqual(operations, []);
});

test("mixed web and workspace requests permit both and tool output stays bounded", async () => {
  const operations = [];
  const result = await collectToolResults(setup({
    content: "Read https://example.com and read notes.txt.",
    api: async (path) => path.endsWith("/tool-plan")
      ? { actions: [
        { kind: "web_page", url: "https://example.com/path#intro" },
        { kind: "web_page", url: "https://EXAMPLE.com/path#same" },
        { kind: "read_file", path: "notes.txt" },
      ] }
      : (operations.push(path), { text: "<>\n".repeat(8000) }),
    confirm: async () => true,
    runWorkspace: async ({ path }) => (operations.push(path), { text: 'some "text"'.repeat(2000) }),
  }));
  assert.deepEqual(operations, ["/v1/tools/web-page", "notes.txt"]);
  assert.ok(result.length <= 16_000);
  assert.ok(!result.includes("<"));
  assert.equal(JSON.parse(result).outcomes.length, 2);
});
