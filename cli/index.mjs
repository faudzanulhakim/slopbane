#!/usr/bin/env node
// Thin npx wrapper: forwards to the Python installer shipped in the skill.
// Usage: npx slopbane --agent claude [--scope global] [--remove]
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const candidates = [
  join(root, "skills", "slopbane", "scripts", "install.py"),
  join(root, "scripts", "install.py"),
  join(root, "install.py"),
];
const installer = candidates.find((p) => existsSync(p));
if (!installer) {
  console.error("slopbane: install.py not found in this package");
  process.exit(1);
}
const python = process.env.PYTHON || "python3";
const r = spawnSync(python, [installer, ...process.argv.slice(2)], {
  stdio: "inherit",
});
if (r.error) {
  console.error(`slopbane: could not run ${python} (${r.error.message}). Python 3 is required.`);
  process.exit(1);
}
process.exit(r.status ?? 1);
