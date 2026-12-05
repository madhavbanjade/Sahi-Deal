// PostToolUse hook: run Prettier on the file that was just written.
// Files Prettier doesn't handle (e.g. .py) are skipped; paths in .gitignore are ignored.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";

let raw = "";
for await (const chunk of process.stdin) raw += chunk;

const input = JSON.parse(raw || "{}");
const file = input.tool_input?.file_path ?? input.tool_response?.filePath;
if (!file || !existsSync(file)) process.exit(0);

const root = process.env.CLAUDE_PROJECT_DIR ?? input.cwd ?? process.cwd();
const prettier = path.join(root, "node_modules", "prettier", "bin", "prettier.cjs");
if (!existsSync(prettier)) process.exit(0);

const result = spawnSync(
  process.execPath,
  [prettier, "--write", "--ignore-unknown", "--log-level", "warn", file],
  { cwd: root, encoding: "utf8" },
);
if (result.status !== 0) {
  // Don't fail the edit; surface Prettier's complaint (usually a syntax error) to the user.
  const msg = (result.stderr || result.stdout || "").trim().split("\n")[0];
  process.stdout.write(JSON.stringify({ systemMessage: `Prettier could not format ${file}: ${msg}` }));
}
