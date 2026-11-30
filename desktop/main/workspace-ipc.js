import { randomUUID } from "node:crypto";
import { BrowserWindow, dialog, ipcMain } from "electron";
import { createWorkspaceFiles } from "./workspace-files.js";

export function registerWorkspaceIpc(assertTrustedSender) {
  const grants = new WeakMap();
  const pending = new WeakSet();

  async function confirm(sender, options) {
    const parent = BrowserWindow.fromWebContents(sender);
    if (!parent) return false;
    const { response } = await dialog.showMessageBox(parent, {
      type: "question",
      defaultId: 0,
      cancelId: 0,
      noLink: true,
      ...options,
    });
    return response === 1 && !sender.isDestroyed();
  }

  ipcMain.handle("cog:grant-workspace", async (event, folderPath) => {
    assertTrustedSender(event);
    if (typeof folderPath !== "string" || folderPath.length > 2048) {
      throw new Error("Drop a local folder to open a workspace.");
    }
    const sender = event.sender;
    if (pending.has(sender)) return null;
    pending.add(sender);
    const files = createWorkspaceFiles();
    try {
      const folder = await files.setRoot(folderPath);
      if (!await confirm(sender, {
        title: "Allow workspace access",
        message: "Let SMH-Tree read this folder?",
        detail: folder.path + "\n\nFile changes will ask for your approval.",
        buttons: ["Cancel", "Allow access"],
      })) return null;
      grants.get(sender)?.files.clear();
      const grant = { files, id: randomUUID(), folder };
      grants.set(sender, grant);
      return { name: folder.name, id: grant.id };
    } finally {
      pending.delete(sender);
    }
  });

  ipcMain.handle("cog:clear-workspace", (event, id) => {
    assertTrustedSender(event);
    const grant = grants.get(event.sender);
    if (grant?.id !== id) return;
    grant.files.clear();
    grants.delete(event.sender);
  });

  ipcMain.handle("cog:workspace-operation", async (event, { id, action } = {}) => {
    assertTrustedSender(event);
    const sender = event.sender;
    const grant = grants.get(sender);
    if (!grant || grant.id !== id) throw new Error("Drop a folder to open a workspace.");
    if (action?.kind === "list_files" || action?.kind === "read_file") {
      return grant.files.run(action);
    }

    const isFile = action?.kind === "write_file";
    if (
      (!isFile && action?.kind !== "create_folder") ||
      typeof action.path !== "string" || action.path.length > 600 ||
      (isFile && (typeof action.content !== "string" || action.content.length > 12_000))
    ) throw new Error("Unsupported workspace operation.");

    if (pending.has(sender)) throw new Error("A workspace confirmation is already open.");
    pending.add(sender);
    try {
      if (!await confirm(sender, {
        title: isFile ? "Approve file change" : "Approve new folder",
        message: isFile ? "Save these file contents?" : "Create this folder?",
        detail: grant.folder.path + "\n" + action.path + (isFile ? "\n\n" + action.content : ""),
        buttons: ["Cancel", isFile ? "Save file" : "Create folder"],
      })) return { denied: true, text: "The user declined this change." };
      if (grants.get(sender) !== grant) throw new Error("Workspace access changed before approval.");
      return await grant.files.run(action);
    } finally {
      pending.delete(sender);
    }
  });
}
