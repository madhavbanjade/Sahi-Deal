// PreToolUse hook: refuse file-tool writes to lockfiles and generated output.
// Reads the tool call as JSON on stdin; prints a deny decision when the path is protected.
import path from "node:path";

const BLOCKED_FILES = new Set(["pnpm-lock.yaml", "package-lock.json", "uv.lock", "next-env.d.ts"]);
const BLOCKED_DIRS = new Set(["generated", "__generated__", "node_modules", ".next", "dist", ".venv"]);

let raw = "";
for await (const chunk of process.stdin) raw += chunk;

const input = JSON.parse(raw || "{}");
const file = input.tool_input?.file_path ?? input.tool_input?.notebook_path;
if (!file) process.exit(0);

const root = process.env.CLAUDE_PROJECT_DIR ?? input.cwd ?? process.cwd();
const rel = path.relative(root, path.resolve(root, file)).split(path.sep).join("/");
const parts = rel.toLowerCase().split("/");
const name = parts.at(-1);

let reason = null;
if (BLOCKED_FILES.has(name)) {
  reason = `${rel} is a lockfile or generated file. Change it with its tool (npm install, uv add/sync, next typegen), not by hand.`;
} else {
  const dir = parts.slice(0, -1).find((p) => BLOCKED_DIRS.has(p));
  if (dir) reason = `${rel} is under a generated folder (${dir}/). Regenerate it (e.g. npm run gen-types) instead of editing it.`;
}

if (reason) {
  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        permissionDecision: "deny",
        permissionDecisionReason: reason,
      },
    }),
  );
}
