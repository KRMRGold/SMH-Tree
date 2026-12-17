const MAX_ACTIONS = 4;
const RESULT_LIMIT = 16_000;
const WRITE_LIMIT = 12_000;
const WORKSPACE_READS = new Set(["list_files", "read_file"]);
const WORKSPACE_WRITES = new Set(["write_file", "create_folder"]);
const WEB_ACTIONS = new Set(["web_search", "web_page"]);

const URL_PATTERN = /https?:\/\/[^\s<>"'`]+/gi;
const FILE_TARGET = /\b(?:files?|folders?|director(?:y|ies)|workspace|readme)\b|[\\/]|\b[\w.-]+\.[a-z\d]{1,12}\b/i;
const REQUEST_PREFIX = /^(?:(?:please\s+)?(?:can|could|would|will) you\s+|(?:i want|i need) you to\s+)?(?:please\s+)?/i;
const NEXT_REQUEST = /\s+(?:and then|and|then)\s+(?=(?:(?:please|can you|could you)\s+)?(?:read|list|show|inspect|open|summari[sz]e|write|create|make|edit|update|search|look up|fetch)\b)/i;

function userCommands(content) {
  if (typeof content !== "string") return [];
  const prompt = content.replace(/```[\s\S]*?```/g, "").trim();
  if (/\b(?:do not|don['’]?t|never)\s+(?:use|run|call|access)\s+(?:any\s+)?(?:tools?|the (?:web|internet))\b/i.test(prompt)) return [];
  return prompt.split(NEXT_REQUEST).map((part) => part.trim().replace(REQUEST_PREFIX, ""));
}

function requestedKinds(commands) {
  const kinds = new Set();
  for (const command of commands) {
    if (/^(?:show|tell|teach) me (?:how|why|whether)\b/i.test(command)) continue;

    if (/^(?:search|look up|find)\b/i.test(command) && /\b(?:web|internet|online|web search)\b/i.test(command)) {
      kinds.add("web_search");
    }
    const isWebPage = /^(?:open|read|fetch|visit|summari[sz]e|inspect|look at)\b/i.test(command)
      && /https?:\/\/|\b(?:web\s?page|website|link|url)\b/i.test(command);
    if (isWebPage) {
      kinds.add("web_page");
    }

    const local = command.replace(URL_PATTERN, "");
    if (/^(?:list|show)\s+(?:me\s+)?(?:(?:the|all|my|workspace|local)\s+)*(?:files|folders|directory contents|what['’]s (?:in|inside))\b/i.test(local)
        || /^what (?:files|folders) (?:are|do i have)\b/i.test(local)) {
      kinds.add("list_files");
    }
    if (!FILE_TARGET.test(local)) continue;
    if (!isWebPage && /^(?:read|open|inspect|check|review|look (?:at|in)|summari[sz]e)\s+/i.test(local)) {
      kinds.add("read_file");
    }
    if (/^(?:create|make|add)\s+(?:(?:a|the|new)\s+)*(?:folder|directory)\b/i.test(local)) {
      kinds.add("create_folder");
    } else if (/^(?:write|save|create|make|add|edit|update|change|modify|append|replace|fix|rewrite)\s+/i.test(local)) {
      kinds.add("write_file");
    }
  }
  return kinds;
}

function cleanWebUrl(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.port || url.username || url.password) return "";
    url.hash = "";
    return url.href;
  } catch {
    return "";
  }
}

function directWebAction(commands, kinds) {
  if (commands.length !== 1 || kinds.size !== 1) return null;
  const command = commands[0];
  const search = /^(?:search (?:the )?(?:web|internet|online)|look up online)\s+for\s+(.+)$/i.exec(command);
  if (search) return { kind: "web_search", query: search[1].trim() };
  if (kinds.has("web_page")) {
    const urls = command.match(URL_PATTERN);
    if (urls?.length === 1) return { kind: "web_page", url: urls[0].replace(/[).,;]+$/, "") };
  }
  return null;
}

export function shouldPlanTools(content, hasWorkspace) {
  const kinds = requestedKinds(userCommands(content));
  return kinds.size > 0 && (hasWorkspace || [...kinds].some((kind) => WEB_ACTIONS.has(kind)));
}

const OPERATION = {
  list_files: "List workspace files",
  read_file: "Read workspace file",
  write_file: "Write workspace file",
  create_folder: "Create workspace folder",
  web_search: "Search the web",
  web_page: "Read webpage",
};

function serialize(value) {
  return JSON.stringify(value).replaceAll("<", "\\u003c").replaceAll(">", "\\u003e");
}

function excerpt(value, budget) {
  if (serialize(value).length - 2 <= budget) return value;
  const suffix = "\n[Excerpt truncated]";
  let length = Math.min(value.length, budget - serialize(suffix).length);
  let text = "";
  while (length > 0) {
    text = value.slice(0, length).replace(/[\uD800-\uDBFF]$/, "") + suffix;
    if (serialize(text).length - 2 <= budget) return text;
    length = Math.floor(length * 0.75);
  }
  return suffix.trim();
}

function resultText(outcomes) {
  if (outcomes.length === 0) return "";
  const summaries = outcomes.map(({ text, target, ...result }) => (
    target ? { ...result, target: excerpt(target, 800) } : result
  ));
  let remaining = RESULT_LIMIT - serialize({ outcomes: summaries }).length;
  let pending = outcomes.filter(({ text }) => Boolean(text)).length;
  for (const [index, { text }] of outcomes.entries()) {
    if (!text) continue;
    const value = excerpt(text, Math.floor(remaining / pending) - 10);
    summaries[index].text = value;
    remaining -= serialize(value).length + 8;
    pending -= 1;
  }
  return serialize({ outcomes: summaries });
}

function normalizeAction(action) {
  if (action.kind === "web_search") {
    const query = typeof action.query === "string" ? action.query.trim() : "";
    return query && query.length <= 300 ? { kind: action.kind, query } : null;
  }
  if (action.kind === "web_page") {
    const url = typeof action.url === "string" ? cleanWebUrl(action.url.trim()) : "";
    return url && url.length <= 2048 ? { kind: action.kind, url } : null;
  }
  const path = (typeof action.path === "string" && action.path.trim()) || (action.kind === "list_files" ? "." : "");
  if (!path || path.length > 600) return null;
  if (action.kind === "write_file") {
    if (typeof action.content !== "string" || action.content.length > WRITE_LIMIT) return null;
    return { kind: action.kind, path, content: action.content };
  }
  return { kind: action.kind, path };
}

function webResult(action, data) {
  if (action.kind === "web_page") {
    if (typeof data?.text !== "string" || !data.text.trim()) throw new Error("Missing webpage text");
    const title = data.title || data.url || action.url;
    return `${title}\n${data.url || action.url}\n\n${data.text}${data.truncated ? "\n[Excerpt truncated]" : ""}`;
  }
  if (!Array.isArray(data?.results)) throw new Error("Missing search results");
  return data.results.map(({ title, url, snippet }) => [title || url, url, snippet].filter(Boolean).join("\n"))
    .join("\n\n") || "No search results found.";
}

function blocked(kind, text) {
  return { kind, status: "blocked", text };
}

export async function collectToolResults({
  content, branchId, providerId, model, isRemote, allowRemote, hasWorkspace, searchServerUrl,
  api, runWorkspace, confirm, isCurrent = () => true, notify = () => {},
}) {
  if (!isCurrent() || !shouldPlanTools(content, hasWorkspace)) return "";
  const commands = userCommands(content);
  const requested = requestedKinds(commands);
  const permitted = new Set(requested);
  const wantsChange = [...requested].some((kind) => WORKSPACE_WRITES.has(kind));
  if (wantsChange || requested.has("read_file")) permitted.add("list_files");
  if (wantsChange) permitted.add("read_file");

  const outcomes = [];
  const seen = new Set();
  const workspaceReads = new Map();
  const editableDigests = new Map();
  const direct = directWebAction(commands, requested);

  async function plan(observations) {
    if (isRemote && !allowRemote) {
      outcomes.push(blocked("tool_plan", "Remote planning requires permission to use the selected model."));
      return [];
    }
    notify(observations ? "Planning with workspace results…" : "Planning requested tools…");
    try {
      const response = await api(`/v1/branches/${encodeURIComponent(branchId)}/tool-plan`, {
        method: "POST", providerId, body: {
          content, provider: providerId, model, allow_remote: Boolean(allowRemote),
          has_workspace: Boolean(hasWorkspace), ...(observations && { observations }),
        },
      });
      if (!isCurrent()) return [];
      if (!Array.isArray(response?.actions) || response.actions.length > MAX_ACTIONS) throw new Error("Invalid tool plan");
      if (response.actions.length === 0) outcomes.push(blocked("tool_plan", "The selected model did not propose any tool actions."));
      return response.actions;
    } catch {
      if (isCurrent()) outcomes.push({ kind: "tool_plan", status: "failed", text: "The selected model could not produce a tool plan." });
      return [];
    }
  }

  async function run(action) {
    const { kind, path, query, url } = action;
    const target = path || query || url;
    const description = OPERATION[kind];
    const isWeb = WEB_ACTIONS.has(kind);
    if (kind === "write_file" && workspaceReads.has(path) && !editableDigests.has(path)) {
      return blocked(kind, "Editing requires a follow-up plan that received the complete file.");
    }
    const serverUrl = searchServerUrl?.trim();
    if (!isWeb && !hasWorkspace) return blocked(kind, "Select a workspace folder before using file tools.");
    if (kind === "web_search" && !serverUrl) return blocked(kind, "Set a SearXNG server URL in Settings first.");

    try {
      if (isWeb || WORKSPACE_WRITES.has(kind)) {
        const approval = kind === "web_search" ? { ...action, serverUrl } : action;
        const approved = await confirm(approval) === true;
        if (!isCurrent()) return null;
        if (!approved) return { kind, status: "denied", text: `${description} was declined.` };
      }
      notify(`${description}…`);

      if (!isWeb) {
        const expectedDigest = kind === "write_file" ? editableDigests.get(path) : undefined;
        const result = await runWorkspace(expectedDigest ? { ...action, expected_digest: expectedDigest } : action);
        if (!isCurrent()) return null;
        if (result?.denied) return { kind, status: "denied", text: "The user declined this change." };
        if (typeof result?.text !== "string") throw new Error("Missing workspace result");
        const text = excerpt(result.text, RESULT_LIMIT - 100);
        if (isRemote) {
          const approved = allowRemote && await confirm({
            kind: "share_workspace", providerId, model, action: { kind, path }, text,
          }) === true;
          if (!isCurrent()) return null;
          if (!approved) {
            const message = WORKSPACE_WRITES.has(kind)
              ? "The workspace change finished. Its details were withheld from the remote model."
              : "The workspace result was withheld from the remote model.";
            return { kind, status: "denied", text: message };
          }
        }
        if (kind === "read_file" && typeof result.digest === "string" && /^[\da-f]{64}$/i.test(result.digest)) {
          workspaceReads.set(path, { text: result.text, digest: result.digest });
        }
        return { kind, status: "ok", target, text };
      }

      const route = kind === "web_search" ? "web-search" : "web-page";
      const body = kind === "web_search" ? { server_url: serverUrl, query } : { url };
      const data = await api(`/v1/tools/${route}`, { method: "POST", body });
      if (!isCurrent()) return null;
      return { kind, status: "ok", target, text: webResult(action, data) };
    } catch {
      if (!isCurrent()) return null;
      return { kind, status: "failed", text: `${description} could not finish.` };
    }
  }

  async function execute(actions, limit) {
    for (const candidate of actions) {
      if (!isCurrent() || seen.size >= limit) break;
      const kind = candidate?.kind;
      if (!Object.hasOwn(OPERATION, kind) || !permitted.has(kind)) {
        outcomes.push(blocked("tool_plan", "The plan proposed an action outside the request."));
        continue;
      }
      const action = normalizeAction(candidate);
      if (!action) {
        outcomes.push(blocked(kind, `${OPERATION[kind]} needs a valid target.`));
        continue;
      }
      const key = serialize([kind, action.path || action.query || action.url]);
      if (seen.has(key)) continue;
      seen.add(key);
      const outcome = await run(action);
      if (outcome) outcomes.push(outcome);
    }
  }

  const actions = direct ? [direct] : await plan();
  const onlyReads = actions.length > 0 && actions.every((action) => WORKSPACE_READS.has(action?.kind));
  const wantsFollowUp = onlyReads && (wantsChange || (requested.has("read_file") && actions.every((action) => action.kind === "list_files")));
  await execute(actions, wantsFollowUp ? MAX_ACTIONS - 1 : MAX_ACTIONS);
  if (!isCurrent()) return "";

  if (wantsFollowUp) {
    const observations = resultText(outcomes.filter(({ kind, status }) => WORKSPACE_READS.has(kind) && status === "ok"));
    if (observations) {
      for (const outcome of JSON.parse(observations).outcomes) {
        const source = workspaceReads.get(outcome.target);
        if (source && source.text === outcome.text) editableDigests.set(outcome.target, source.digest);
      }
      await execute(await plan(observations), MAX_ACTIONS);
      if (!isCurrent()) return "";
    }
  }
  return resultText(outcomes);
}
