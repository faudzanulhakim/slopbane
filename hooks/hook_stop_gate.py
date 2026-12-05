#!/usr/bin/env python3
"""Stop hook for the ship gate (Claude Code plugin route).

Runs when the agent finishes responding and is about to stop. It
runs the fast gate (a tripwire subset of ship_gate.py, never the
full gate) on the active build and blocks the stop while findings
remain, for at most 3 change-counted rounds. After the 3rd round
the build closes as OPEN and every later stop is allowed.

Protocol (Claude Code Stop hook): read the payload JSON on stdin,
block by printing {"decision": "block", "reason": "..."} to stdout,
allow by printing nothing and exiting 0. The exit code never
blocks; the JSON does.

Safety first: any infrastructure failure (no payload, no build, no
browser, a timeout, corrupt state, a crashed gate) means ALLOW.
A broken gate must never hold a session hostage. The hook also
never runs the full gate: the fast subset is 7-8 s per stop
(19 s worst case, vibe-sample with the Tailwind CDN stall), while
the full gate is 60-110 s and the harness kills slow steps.

Usage (wired by hooks/hooks.json in the plugin):
  hook_stop_gate.py < payload.json
  hook_stop_gate.py --skill-dir <path> < payload.json   (dev/test)
Stdlib only.
"""
import argparse
import json
import os
import select
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

# gate_state is imported in main(), after --skill-dir is known, so a
# dev/test skill dir and the hook never load different copies of it.
gate_state = None


def read_payload(timeout=2.0):
    """Read the hook payload JSON from stdin, at most `timeout`
    seconds. Missing, slow or broken input means no payload, not
    an error - the hook falls back to the working directory."""
    try:
        ready, _, _ = select.select([sys.stdin], [], [], timeout)
        if not ready:
            return {}
        raw = sys.stdin.read()
        if not raw.strip():
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def find_project(cwd):
    """Walk up at most 2 levels from cwd looking for a DESIGN.md.
    No DESIGN.md means no active build, and the hook allows."""
    here = os.path.abspath(cwd or os.getcwd())
    for _ in range(3):
        if os.path.isfile(os.path.join(here, "DESIGN.md")):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return ""
        here = parent
    return ""


def skill_scripts_dir(explicit):
    if explicit:
        return explicit
    return os.path.join(REPO, "skills", "slopbane", "scripts")


def run_fast_gate(scripts_dir, project):
    """Run ship_gate.py --fast --json as a subprocess in its own
    process group, so a timeout kills the whole group (node plus
    its Chrome) instead of orphaning it. Returns the verdict dict,
    or None on any infrastructure failure (caller allows)."""
    gate = os.path.join(scripts_dir, "ship_gate.py")
    if not os.path.isfile(gate):
        return None
    proc = subprocess.Popen(
        [sys.executable, gate, "--fast", "--json", project],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        start_new_session=True)
    try:
        out, _err = proc.communicate(timeout=gate_state.SUBPROCESS_TIMEOUT)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            proc.wait(timeout=5)
        return None
    except OSError:
        return None
    if proc.returncode == 1:
        return None
    try:
        verdict = json.loads(out)
    except (json.JSONDecodeError, ValueError):
        return None
    if not isinstance(verdict, dict) or verdict.get("verdict") not in ("PASS", "FAIL"):
        return None
    return verdict


def _main():
    global gate_state
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-dir", default="")
    args = ap.parse_args()
    started = time.monotonic()
    scripts_dir = skill_scripts_dir(args.skill_dir)
    sys.path.insert(0, scripts_dir)
    import gate_state as _gate_state
    gate_state = _gate_state
    payload = read_payload()
    cwd = payload.get("cwd") or os.getcwd()
    project = find_project(cwd)
    if not project:
        return 0
    if not os.path.isfile(os.path.join(scripts_dir, "gate_state.py")):
        return 0
    try:
        state = gate_state.arm(project, payload.get("session_id"))
        waivers = gate_state.load_waivers(project)
    except ValueError:
        return 0
    # Valves are checked before the gate runs: a released session
    # never launches a browser. last_stop_at is refreshed on every
    # invocation so an idle release does not disarm the gate forever
    # for a session that comes back and keeps working.
    valve = gate_state.check_valves(state, payload.get("session_id"))
    state["last_stop_at"] = gate_state.now_iso()
    elapsed_ms = int((time.monotonic() - started) * 1000)
    state["hook_time_ms"] = state.get("hook_time_ms", 0) + elapsed_ms
    if valve:
        gate_state.save_state(project, state)
        return 0
    if state.get("status") in ("open", "done"):
        gate_state.save_state(project, state)
        return 0
    try:
        project_hash = gate_state.project_hash(project)
        waivers_hash = gate_state.waivers_hash(gate_state.waivers_path(project))
    except (OSError, ValueError):
        return 0
    options = gate_state.options_string(10, 25, 40, fast=True)
    key = gate_state.round_key(project_hash, waivers_hash, options)
    if state.get("status") == "pass" and state.get("round_key") == key:
        # Unchanged since the pass: still passing, allow.
        gate_state.save_state(project, state)
        return 0
    # A pass on a changed build is stale: the round advances and
    # the gate runs again.
    action = gate_state.advance_round(state, key)
    if action == "free-stop":
        gate_state.save_state(project, state)
        return 0
    if state.get("round", 0) > state.get("max_rounds", gate_state.MAX_ROUNDS):
        gate_state.close_open(state)
        gate_state.save_state(project, state)
        n = len(state.get("open_fails", []))
        print(f"GATE: OPEN {n} (rounds used up)")
        return 0
    gate_started = time.monotonic()
    verdict = run_fast_gate(scripts_dir, project)
    if verdict is None:
        # Crash means allow, and the in-memory round advance is
        # discarded with the unsaved state: a crashed gate must not
        # consume a round.
        return 0
    state["hook_time_ms"] = state.get("hook_time_ms", 0) + int(
        (time.monotonic() - gate_started) * 1000)
    fails = verdict.get("fails", [])[:gate_state.TOP_FAILS]
    if verdict.get("verdict") == "PASS":
        gate_state.close_pass(state)
        gate_state.save_state(project, state)
        return 0
    gate_state.record_block(state, fails)
    gate_state.save_state(project, state)
    lines = [f"SHIP GATE: FAIL {verdict.get('fail_count', len(fails))} "
             f"(round {state.get('round', 0)} of {state.get('max_rounds', gate_state.MAX_ROUNDS)})"]
    for f in fails:
        detail = f.get("detail", "") or f.get("id", "")
        lines.append(f"- [{f.get('step', '?')}] {f.get('id', '?')} "
                     f"({f.get('target', '?')}) {detail}".rstrip())
    lines.append(f"waivers: {len(waivers)}/{gate_state.MAX_WAIVERS}")
    lines.append("Fix the findings or record a waiver "
                 "(.slopbane/waivers.json), then stop again.")
    print(json.dumps({"decision": "block", "reason": "\n".join(lines)}))
    return 0


def main():
    """Crash means allow: any unexpected failure in the hook must
    never hold a session hostage. Exit 0, silence."""
    try:
        return _main()
    except Exception:
        return 0


if __name__ == "__main__":
    sys.exit(main())
