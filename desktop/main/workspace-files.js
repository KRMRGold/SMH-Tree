import { createHash, randomUUID } from "node:crypto";
import { constants } from "node:fs";
import { link, lstat, mkdir, open, opendir, realpath, rename, unlink } from "node:fs/promises";
import path from "node:path";

const MAX_CHARS = 12_000;
const MAX_BYTES = MAX_CHARS * 4;
const MAX_LIST_ENTRIES = 80;
const MAX_DIRECTORY_SCAN = 500;
const MAX_LIST_CHARS = 8_000;
const digest = (bytes) => createHash("sha256").update(bytes).digest("hex");
const sameEntry = (left, right) => left.dev === right.dev && left.ino === right.ino;
const pathKey = (value) => process.platform === "win32" ? value.toLowerCase() : value;

function restrictedName(name) {
  return /^(?:\.git|\.ssh|\.aws|\.azure|\.gnupg|\.kube|\.npmrc|\.netrc|\.git-credentials|\.docker|\.codex|\.config|\.env(?:\..*)?|\.smh-write-.*|credentials(?:\..*)?|provider-keys\.enc.*|.*\.(?:pem|key|p12|pfx|kdbx)|id_(?:rsa|dsa|ecdsa|ed25519)(?:\..*)?)$/i.test(name);
}

function validSegment(name) {
  return name.length > 0 && name.length <= 200
    && !/[<>:"|?*\\/\u0000-\u001f\u007f]/.test(name)
    && !/[. ]$/.test(name)
    && !/^(?:con|prn|aux|nul|conin\$|conout\$|com[0-9¹²³]|lpt[0-9¹²³])(?: *\.|$)/i.test(name)
    && !restrictedName(name);
}

function relativeSegments(value, allowRoot) {
  if (allowRoot && (value === undefined || value === ".")) return [];
  if (typeof value !== "string" || value.length > 600) {
    throw new Error("Use a relative path inside the selected folder.");
  }
  const parts = value.split(/[\\/]/);
  if (!parts.every(validSegment)) throw new Error("This workspace path is not allowed.");
  return parts;
}

function contentBytes(content) {
  if (typeof content !== "string" || content.length > MAX_CHARS || content.includes("\0")) {
    throw new Error("Workspace writes accept up to 12,000 characters of text.");
  }
  return Buffer.from(content, "utf8");
}

async function findEntry(target, optional = false) {
  let stats;
  try {
    stats = await lstat(target);
  } catch (failure) {
    if (optional && failure.code === "ENOENT") return null;
    throw failure;
  }
  if (stats.isSymbolicLink() || (!stats.isDirectory() && !stats.isFile())) {
    throw new Error("Workspace links and special files are unavailable.");
  }
  if (pathKey(await realpath(target)) !== pathKey(target)) {
    throw new Error("Workspace paths must resolve directly within the selected folder.");
  }
  if (stats.isFile() && stats.nlink !== 1) throw new Error("Workspace links are unavailable.");
  return stats;
}

async function readText(target, stats) {
  if (!stats.isFile()) throw new Error("Choose a workspace file.");
  if (stats.size > MAX_BYTES) throw new Error("This file exceeds the 12,000-character read limit.");
  const handle = await open(target, constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0));
  try {
    const opened = await handle.stat();
    const current = await findEntry(target);
    if (!sameEntry(stats, opened) || !sameEntry(opened, current)) {
      throw new Error("The file changed while opening it. Read it again.");
    }
    const buffer = Buffer.alloc(MAX_BYTES + 1);
    let offset = 0;
    while (offset < buffer.length) {
      const read = await handle.read(buffer, offset, buffer.length - offset, offset);
      if (!read.bytesRead) break;
      offset += read.bytesRead;
    }
    const data = buffer.subarray(0, offset);
    let text;
    try {
      text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(data);
    } catch {
      throw new Error("Workspace tools read UTF-8 text files.");
    }
    if (text.includes("\0")) throw new Error("Workspace tools read UTF-8 text files.");
    if (offset > MAX_BYTES || text.length > MAX_CHARS) {
      throw new Error("This file exceeds the 12,000-character read limit.");
    }
    const after = await handle.stat();
    if (opened.size !== after.size || opened.mtimeMs !== after.mtimeMs) {
      throw new Error("The file changed while reading it. Read it again.");
    }
    return { text, digest: digest(data) };
  } finally {
    await handle.close();
  }
}

async function directoryText(target, stats) {
  if (!stats.isDirectory()) throw new Error("Choose a workspace folder.");
  const directory = await opendir(target);
  try {
    if (!sameEntry(stats, await findEntry(target))) {
      throw new Error("The folder changed while opening it. Try again.");
    }
    const entries = [];
    let seen = 0;
    let size = 0;
    let limited = false;
    for await (const entry of directory) {
      if (++seen > MAX_DIRECTORY_SCAN) {
        limited = true;
        break;
      }
      if (!validSegment(entry.name) || (!entry.isDirectory() && !entry.isFile())) continue;
      const name = entry.name + (entry.isDirectory() ? "/" : "");
      if (entries.length === MAX_LIST_ENTRIES || size + name.length + 1 > MAX_LIST_CHARS) {
        limited = true;
        break;
      }
      entries.push(name);
      size += name.length + 1;
    }
    entries.sort();
    const names = entries.join("\n") || "(empty)";
    return { text: limited ? names + "\n[Listing limited. Choose a subfolder for more detail.]" : names };
  } finally {
    await directory.close().catch((error) => {
      if (error.code !== "ERR_DIR_CLOSED") throw error;
    });
  }
}

function fsError(error) {
  if (["ENOENT", "ENOTDIR"].includes(error.code)) return new Error("The workspace path was not found.");
  if (error.code === "EEXIST") return new Error("A file or folder already exists at this path. Read an existing file before editing it.");
  if (error.code) return new Error("The workspace operation could not be completed.");
  return error;
}

export function createWorkspaceFiles() {
  let revision = 0;
  let workspace = null;
  let queue = Promise.resolve();

  function clear() {
    revision += 1;
    workspace = null;
  }

  async function setRoot(absolutePath) {
    if (typeof absolutePath !== "string" || !path.isAbsolute(absolutePath)
        || /^[\\/]{2}/.test(absolutePath)) {
      throw new Error("Choose a local folder.");
    }
    const rootPath = path.resolve(absolutePath);
    const driveRoot = path.parse(rootPath).root;
    const parts = rootPath.slice(driveRoot.length).split(path.sep);
    if (!parts.every(validSegment)) throw new Error("Choose a regular local folder.");
    const selectionRevision = ++revision;
    workspace = null;
    let target = driveRoot;
    let stats;
    try {
      for (const part of parts) {
        target = path.join(target, part);
        stats = await lstat(target);
        if (stats.isSymbolicLink()) throw new Error("Workspace links are unavailable.");
        if (!stats.isDirectory()) throw new Error("Choose a local folder.");
      }
      const verified = await findEntry(rootPath);
      if (selectionRevision !== revision || !sameEntry(stats, verified)) {
        throw new Error("The workspace selection changed.");
      }
      workspace = { path: rootPath, stats: verified };
      return { name: path.basename(rootPath), path: rootPath };
    } catch (error) {
      throw fsError(error);
    }
  }

  function run(action) {
    const selected = workspace;
    const selectionRevision = revision;
    const execute = async () => {
      if (!selected) throw new Error("Drop a folder in Chat to give the app workspace access.");
      const { kind, path: relativePath, content, expected_digest: expected } = action ?? {};
      if (!["list_files", "read_file", "write_file", "create_folder"].includes(kind)) {
        throw new Error("Unknown workspace operation.");
      }
      const segments = relativeSegments(relativePath, kind === "list_files");
      const target = path.join(selected.path, ...segments);
      const parent = path.dirname(target);
      const mutate = kind === "create_folder" || kind === "write_file";
      const assertSelection = () => {
        if (selectionRevision !== revision) throw new Error("The workspace selection changed.");
      };
      const resolve = async () => {
        assertSelection();
        let current = selected.path;
        let stats = await findEntry(current);
        if (!sameEntry(selected.stats, stats)) throw new Error("The workspace folder changed. Select it again.");
        for (const [index, segment] of segments.entries()) {
          if (!stats?.isDirectory()) throw new Error("A workspace parent path is not a folder.");
          current = path.join(current, segment);
          stats = await findEntry(current, mutate && index === segments.length - 1);
        }
        assertSelection();
        return stats;
      };
      try {
        const stats = await resolve();
        if (!mutate) {
          const result = kind === "list_files" ? await directoryText(target, stats) : await readText(target, stats);
          assertSelection();
          return result;
        }
        if (kind === "create_folder") {
          if (stats) throw new Error("A file or folder already exists at this path.");
          await mkdir(target);
          return { text: "Created folder " + segments.join("/") + "." };
        }

        const bytes = contentBytes(content);
        if (expected !== undefined && (typeof expected !== "string" || !/^[0-9a-f]{64}$/.test(expected))) {
          throw new Error("Read the file again before editing it.");
        }
        if (stats && (!expected || (await readText(target, stats)).digest !== expected)) {
          throw new Error("The file already exists or has changed. Read it again before editing it.");
        }
        if (!stats && expected) throw new Error("The existing file disappeared. Check the workspace before editing.");
        assertSelection();
        const stagingPath = path.join(parent, ".smh-write-" + randomUUID());
        const parentStats = await findEntry(parent);
        let stagingStats;
        try {
          assertSelection();
          const handle = await open(stagingPath, "wx", stats ? stats.mode & 0o777 : 0o600);
          try {
            stagingStats = await handle.stat();
            await handle.writeFile(bytes);
            await handle.sync();
          } finally {
            await handle.close();
          }
          const current = await resolve();
          if (stats ? !current || !sameEntry(stats, current) || (await readText(target, current)).digest !== expected : current !== null) {
            throw new Error("The destination changed. Check the workspace before editing.");
          }
          if (!sameEntry(parentStats, await findEntry(parent))
              || !sameEntry(stagingStats, await findEntry(stagingPath))) {
            throw new Error("The temporary workspace file changed.");
          }
          assertSelection();
          if (stats) await rename(stagingPath, target);
          else await link(stagingPath, target);
          return { text: "Wrote " + segments.join("/") + ".", digest: digest(bytes) };
        } finally {
          if (stagingStats) {
            const currentParent = await findEntry(parent).catch(() => null);
            const temporary = await lstat(stagingPath).catch(() => null);
            if (currentParent && temporary && sameEntry(parentStats, currentParent)
                && sameEntry(stagingStats, temporary)) {
              await unlink(stagingPath).catch(() => {});
            }
          }
        }
      } catch (error) {
        throw fsError(error);
      }
    };
    const result = queue.then(execute);
    queue = result.catch(() => {});
    return result;
  }

  return { setRoot, clear, run };
}

