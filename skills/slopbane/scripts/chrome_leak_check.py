#!/usr/bin/env python3
"""Regression check for the Chrome headless leak (2026-12-04).

Proves a forced timeout leaves no orphaned chrome-headless-shell
(PPID 1) and the remote-debugging port free, on both layers:

  1. node layer: SIGTERM a running render_dump.mjs mid-flight - its
     SIGTERM handler must kill its Chrome group.
  2. ship_gate layer: ship_gate.run() with a 1s timeout on a render
     step - the group kill (SIGTERM, grace, SIGKILL) must leave
     nothing behind.
  3. normal path: a render_dump run to completion leaves nothing.

Usage: python3 chrome_leak_check.py
Exit 0 all clean, 1 any orphan or port still held.
Stdlib only. Cleans up after itself even on failure (only orphans
created during this run are killed; pre-existing ones are left
alone and reported).
"""
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ship_gate  # noqa: E402  (reuses find_chrome() and run())

FIXTURE = os.path.join(HERE, "..", "examples", "clean-modern.html")
DUMP_PORT = 9345  # render_dump.mjs remote-debugging port


def orphans():
    """chrome-headless-shell processes reparented to PID 1.

    Matched on the full command line (comm is truncated to 15 chars,
    so "chrome-headless" never matches by name). The check script's
    own argv contains no chrome binary path, so it cannot match
    itself.
    """
    out = subprocess.run(["ps", "-eo", "pid,ppid,args"], capture_output=True,
                         text=True).stdout
    found = []
    for line in out.splitlines()[1:]:
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        pid, ppid, args = parts
        if ppid == "1" and ("chrome-headless-shell" in args
                            or "headless_shell" in args):
            found.append((int(pid), args))
    return found


def port_free(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return False
    except OSError:
        return True


def wait_port_up(port, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def check_clean(baseline, what):
    """No new orphans and the dump port free; returns (ok, detail)."""
    time.sleep(1)
    new = [o for o in orphans() if o[0] not in baseline]
    if new:
        return False, f"orphan chrome left: {new}"
    if not port_free(DUMP_PORT):
        return False, f"port {DUMP_PORT} still held"
    return True, ""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if argv:
        print("usage: python3 chrome_leak_check.py", file=sys.stderr)
        return 1
    chrome = ship_gate.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print("SKIP chrome leak check: no browser or node on this machine")
        return 0
    baseline = {pid for pid, _ in orphans()}
    results = []
    tmp = tempfile.mkdtemp(prefix="chrome-leak-check-")
    try:
        # 1. node layer: SIGTERM the node process mid-render.
        node_proc = subprocess.Popen(
            [node, os.path.join(HERE, "render_dump.mjs"), FIXTURE,
             "--out", os.path.join(tmp, "r1.html"),
             "--styles-out", os.path.join(tmp, "s1.txt")],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True)
        if not wait_port_up(DUMP_PORT):
            results.append((False, "node layer: chrome never came up"))
            node_proc.kill()
        else:
            os.kill(node_proc.pid, signal.SIGTERM)
            try:
                node_proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                results.append((False, "node layer: node ignored SIGTERM"))
                node_proc.kill()
                node_proc.wait(timeout=5)
            else:
                ok, detail = check_clean(baseline, "node layer")
                results.append((ok, "node layer: " + (detail or "no orphans, port free")))
        # 2. ship_gate layer: run() with a forced 1s timeout.
        try:
            ship_gate.run([node, os.path.join(HERE, "render_dump.mjs"), FIXTURE,
                           "--out", os.path.join(tmp, "r2.html"),
                           "--styles-out", os.path.join(tmp, "s2.txt")],
                          timeout=1)
            results.append((False, "ship_gate layer: no TimeoutExpired raised"))
        except subprocess.TimeoutExpired:
            ok, detail = check_clean(baseline, "ship_gate layer")
            results.append((ok, "ship_gate layer: " + (detail or "no orphans, port free")))
        # 3. normal path: a full render_dump run leaves nothing.
        r = ship_gate.run([node, os.path.join(HERE, "render_dump.mjs"), FIXTURE,
                           "--out", os.path.join(tmp, "r3.html"),
                           "--styles-out", os.path.join(tmp, "s3.txt")],
                          timeout=120)
        if r.returncode != 0:
            results.append((False, f"normal path: render_dump exit {r.returncode}"))
        else:
            ok, detail = check_clean(baseline, "normal path")
            results.append((ok, "normal path: " + (detail or "no orphans, port free")))
    finally:
        # Best-effort cleanup of anything this run leaked; never touch
        # orphans that predate the run.
        for pid, _ in orphans():
            if pid not in baseline:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
    failed = [d for ok, d in results if not ok]
    for ok, d in results:
        print(("PASS " if ok else "FAIL ") + d)
    if failed:
        print(f"chrome leak check: FAIL ({len(failed)}/{len(results)} checks failed)")
        return 1
    print("chrome leak check: PASS (forced timeout leaves no orphan Chrome, port free)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
