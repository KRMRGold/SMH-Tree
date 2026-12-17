import assert from "node:assert/strict";
import { mkdtemp, mkdir, readFile, realpath, rm, symlink, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { test } from "node:test";
import { createWorkspaceFiles } from "../main/workspace-files.js";

async function fixture(t) {
  const temp = await realpath(os.tmpdir());
  const base = await mkdtemp(path.join(temp, "smh-workspace-test-"));
  const root = path.join(base, "workspace");
  const outside = path.join(base, "other");
  await Promise.all([mkdir(root), mkdir(outside)]);
  t.after(async () => {
    const resolvedBase = await realpath(base);
    assert.equal(path.dirname(resolvedBase), temp);
    assert.match(path.basename(resolvedBase), /^smh-workspace-test-/);
    await rm(resolvedBase, { recursive: true, force: true });
  });
  const workspace = createWorkspaceFiles();
  return { root, outside, workspace };
}

test("exposes only an explicitly selected workspace, including bounded UTF-8 reads", async (t) => {
  const { root, workspace } = await fixture(t);
  await assert.rejects(workspace.run({ kind: "list_files" }), /Drop a folder/);
  assert.deepEqual(await workspace.setRoot(root), { name: "workspace", path: root });
  await writeFile(path.join(root, "notes.txt"), "Hello there.");
  await writeFile(path.join(root, ".env"), "private");
  await writeFile(path.join(root, "image.bin"), Buffer.from([0xff, 0]));
  await writeFile(path.join(root, "large"), "z".repeat(12_001));
  await mkdir(path.join(root, ".git"));
  assert.equal((await workspace.run({ kind: "list_files", path: "." })).text, "image.bin\nlarge\nnotes.txt");
  const result = await workspace.run({ kind: "read_file", path: "notes.txt" });
  assert.equal(result.text, "Hello there.");
  assert.match(result.digest, /^[0-9a-f]{64}$/);
  for (const refused of [".git/config", ".env", "../other", "q:alt", "\\\\hostname\\share", "con.txt", "folder\\..\\name"]) {
    await assert.rejects(workspace.run({ kind: "read_file", path: refused }), /not allowed/);
  }
  await assert.rejects(workspace.run({ kind: "read_file", path: "image.bin" }), /UTF-8/);
  await assert.rejects(workspace.run({ kind: "read_file", path: "large" }), /12,000/);
  workspace.clear();
  await assert.rejects(workspace.run({ kind: "read_file", path: "notes.txt" }), /Drop a folder/);
});

test("creates and edits text without clobbering a file changed after it was read", async (t) => {
  const { root, workspace } = await fixture(t);
  await workspace.setRoot(root);
  await workspace.run({ kind: "create_folder", path: "notes" });
  const write = { kind: "write_file", path: "notes/hello.md", content: "Hello" };
  const first = await workspace.run(write);
  assert.equal(await readFile(path.join(root, "notes", "hello.md"), "utf8"), "Hello");
  await assert.rejects(workspace.run({ ...write, content: "Unexpected replacement" }), /already exists or has changed/);
  const updated = await workspace.run({ ...write, content: "Updated", expected_digest: first.digest });
  assert.notEqual(updated.digest, first.digest);
  await writeFile(path.join(root, "notes", "hello.md"), "Someone else's work");
  await assert.rejects(workspace.run({ ...write, expected_digest: updated.digest }), /already exists or has changed/);
  assert.equal(await readFile(path.join(root, "notes", "hello.md"), "utf8"), "Someone else's work");
  assert.equal((await workspace.run({ kind: "list_files", path: "notes" })).text, "hello.md");
});

test("refuses junctions or symlinks that point outside a selected folder", async (t) => {
  const { root, outside, workspace } = await fixture(t);
  await workspace.setRoot(root);
  const alias = path.join(root, "outside-link");
  try {
    await symlink(outside, alias, process.platform === "win32" ? "junction" : "dir");
  } catch (error) {
    if (["EACCES", "EPERM"].includes(error.code)) return t.skip("This environment prohibits creating directory links.");
    throw error;
  }
  await writeFile(path.join(outside, "secret.txt"), "synthetic fixture");
  await assert.rejects(workspace.run({ kind: "read_file", path: "outside-link/secret.txt" }), /links/);
  await assert.rejects(workspace.run({ kind: "write_file", path: "outside-link/new.txt", content: "Hello" }), /links/);
  assert.equal((await workspace.run({ kind: "list_files" })).text, "(empty)");
  await assert.rejects(workspace.setRoot(alias), /links/);
});

