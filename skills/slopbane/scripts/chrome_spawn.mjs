// chrome_spawn.mjs - one Chrome lifecycle for every .mjs gate script.
//
// Root cause of the leaked chrome-headless-shell orphans (2026-12-04):
// each script spawned Chrome with a plain spawn() and cleaned up with
// proc.kill(), which kills the Chrome *main* process only. Chrome's
// renderer/GPU/utility children survived, were reparented to PID 1,
// and kept holding the remote-debugging port (~250 orphans after one
// long verification session, load average 20+). And process.exit()
// inside a try block (or in main()) skips finally blocks entirely -
// verified live: a try/finally around process.exit() never runs the
// finally, so liveness/motion_qa/grammar leaked the whole Chrome
// tree on EVERY run, not just on timeout. Finally, when a parent
// (ship_gate's subprocess.run timeout) killed the node process
// itself, no cleanup ran at all.
//
// Fix: Chrome runs detached in its own process group, and cleanup
// kills the WHOLE group (SIGTERM, short grace, SIGKILL). A
// synchronous `exit` backstop covers the process.exit() paths, and
// SIGTERM/SIGINT handlers cover the signalled-node case. Use this
// module in every script that spawns Chrome; never spawn Chrome
// directly. Group kill is POSIX-only; on other platforms the kills
// no-op (caught) and only the main process is signalled.
import { spawn } from "node:child_process";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Spawn Chrome as a process-group leader of its own group, so the
// whole Chrome tree (browser + renderers + GPU + utility) can be
// killed as one unit. Without detached:true the children share the
// node process's group and cannot be killed without killing node.
// Also installs a synchronous `exit` backstop: process.exit()
// skips finally blocks, so without this the Chrome group would
// survive every exit() inside a try block.
export function spawnChrome(chrome, args) {
  const proc = spawn(chrome, args, { stdio: "ignore", detached: true });
  process.on("exit", () => {
    if (proc.exitCode === null) {
      try { process.kill(-proc.pid, "SIGKILL"); } catch { /* already gone */ }
    }
  });
  return proc;
}

// Kill the whole Chrome process group: SIGTERM first (Chrome shuts
// down cleanly), SIGKILL after a short grace for anything still
// alive. No-op if the process already exited. Never throws.
export async function killChrome(proc, graceMs = 1500) {
  if (!proc || proc.exitCode !== null) return;
  const pgid = proc.pid;
  try { process.kill(-pgid, "SIGTERM"); } catch { /* already gone */ }
  const deadline = Date.now() + graceMs;
  while (Date.now() < deadline) {
    if (proc.exitCode !== null) return;
    await sleep(50);
  }
  try { process.kill(-pgid, "SIGKILL"); } catch { /* already gone */ }
  // Reap so we do not leave a zombie in our own process table.
  for (let i = 0; i < 20 && proc.exitCode === null; i++) await sleep(50);
}

// Install SIGTERM/SIGINT handlers so a signalled node process still
// kills its Chrome group before exiting. Without this, a parent that
// kills node (e.g. a subprocess timeout) leaves Chrome orphaned:
// node's finally blocks never run on a signal kill.
export function installChromeCleanup(proc) {
  let cleaning = false;
  const shutdown = async () => {
    if (cleaning) return;
    cleaning = true;
    await killChrome(proc);
    process.exit(1);
  };
  process.on("SIGTERM", shutdown);
  process.on("SIGINT", shutdown);
}
