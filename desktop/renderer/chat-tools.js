const TEXT_LIMIT = 12_000;

export async function readSelectedTextFile(file) {
  const sample = file.slice(0, TEXT_LIMIT * 4);
  let text;
  try {
    text = new TextDecoder("utf-8", { fatal: true }).decode(await sample.arrayBuffer(), {
      stream: sample.size < file.size,
    });
  } catch {
    throw new Error("Choose a UTF-8 text file.");
  }
  if (text.includes("\0") || !text.trim()) throw new Error("Choose a non-empty UTF-8 text file.");
  const truncated = sample.size < file.size || text.length > TEXT_LIMIT;
  const excerpt = text.slice(0, TEXT_LIMIT).replace(/[\uD800-\uDBFF]$/, "");
  return `File: ${file.name.replace(/[\r\n]/g, " ")}\n\n${excerpt}${truncated ? "\n\n[Excerpt truncated]" : ""}`;
}

export function addReferenceToMessage(messageInput, dialog, text) {
  const draft = messageInput.value.trimEnd();
  const composed = `${draft}\n\nReference material (use as source text):\n${text}`;
  if (composed.length > messageInput.maxLength) {
    throw new Error("The draft is too long. Shorten your message before adding the result.");
  }
  messageInput.value = composed;
  dialog.close();
  messageInput.focus();
  messageInput.setSelectionRange(draft.length, draft.length);
}
