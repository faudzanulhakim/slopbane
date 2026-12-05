#!/usr/bin/env python3
"""gate_state.py - round, waiver, valve and budget state for the stop hook gate.

One module owns the whole stop-hook state machine so the hook and the
ship gate can never disagree about "which round is this":

  rounds     - counted from changes, not from runs. round_key is a
               SHA-1 of the project file hash + the waiver hash + the
               gate options; a new key means a new round. A stop on
               an unchanged build is a free stop once, then at most
               two blocks, then it burns a round. Max 3 rounds; the
               4th closes the build as OPEN.
  waivers    - .slopbane/waivers.json, one entry per finding, max 5,
               reason at least 12 characters. Only checks that guard
               the gate itself are non-waivable.
  valves     - block cap, 6-hour block window, 24-hour idle, session
               mismatch, session time budget. Any valve trips means
               the hook allows the stop.
  budget     - 570 s of hook execution per build (9.5 minutes).

State lives in <project>/.slopbane/gate-state.json; waivers in
<project>/.slopbane/waivers.json. Both travel with the project, not
with the skill install. ship-record.json stays the PASS record only.

Calibration (measured 2026-12-05, fast-gate timing run; see
references/gates.md): fast gate on the fixture corpus runs 7-8 s
per stop (19 s worst case, vibe-sample with the Tailwind CDN
stall), well under the 60 s floor that would have forced a subset
cut. Timeouts derive from that measurement: subprocess 60 s
(max 19 s x 3, floor 60 s), hook 120 s (subprocess + 60 s margin
so the hook can kill the gate's process group and report).

Usage: imported by ship_gate.py and hooks/hook_stop_gate.py.
Exit codes do not apply here; functions raise ValueError on bad
input (corrupt state, invalid waivers) and callers decide.
Stdlib only.
"""
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone

MAX_ROUNDS = 3
MAX_WAIVERS = 5
MIN_REASON = 12
BUDGET_MS = 570000
TOP_FAILS = 8
IDLE_HOURS = 24
BLOCKS_6H = 30
HOOK_TIMEOUT = 120
SUBPROCESS_TIMEOUT = 60

# Checks that guard the gate itself. A waiver naming one of these is
# rejected: the gate must not be waivable into silence. Every other
# finding (detector hard/purpose/quality/advisory, rendered geometry,
# dial FAIL, grammar, liveness, motion, tidiness) can be waived
# per-finding with a reason of 12+ characters, max 5 waivers.
NON_WAIVABLE = ("baseline-edit", "detector-edit", "gate-disabled",
                "check-disabled", "ship-record-fake")

HASH_EXTS = (".html", ".css", ".js")
SKIP_DIRS = (".slopbane", "node_modules", ".git")
ID_CHARS = re.compile(r"[\s_\-]+")


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _parse_time(text):
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def slopbane_dir(project):
    return os.path.join(project, ".slopbane")


def state_path(project):
    return os.path.join(slopbane_dir(project), "gate-state.json")


def waivers_path(project):
    return os.path.join(slopbane_dir(project), "waivers.json")


def _sha1_file(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha1_text(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def project_hash(project):
    """SHA-1 over the sorted (relpath + content hash) of DESIGN.md and
    every .html/.css/.js file under the project, except .slopbane/
    (the gate state itself - counting it would make every state
    update a "change"), node_modules/ and .git/."""
    entries = []
    design = os.path.join(project, "DESIGN.md")
    if os.path.isfile(design):
        entries.append(("DESIGN.md", _sha1_file(design)))
    for root, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(files):
            if not name.endswith(HASH_EXTS):
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, project)
            if rel == "DESIGN.md":
                continue
            entries.append((rel, _sha1_file(full)))
    entries.sort()
    return _sha1_text("\n".join(f"{rel} {digest}" for rel, digest in entries))


def waivers_hash(path):
    """SHA-1 of the canonical waiver file content; a missing file
    hashes the empty string, so no waivers is a stable state."""
    if not os.path.isfile(path):
        return _sha1_text("")
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ValueError(f"waivers file is not valid JSON: {path}")
    return _sha1_text(json.dumps(data, sort_keys=True, ensure_ascii=False))


def options_string(max_score, max_vibe, max_generic, fast):
    return (f"score={max_score} vibe={max_vibe} "
            f"generic={max_generic} fast={1 if fast else 0}")


def round_key(project_hash_value, waivers_hash_value, options):
    return _sha1_text(f"{project_hash_value}|{waivers_hash_value}|{options}")


def default_state(project):
    return {
        "version": 1,
        "project": os.path.abspath(project),
        "status": "armed",
        "round": 0,
        "max_rounds": MAX_ROUNDS,
        "round_key": "",
        "project_hash": "",
        "waivers_hash": "",
        "options": "",
        "waivers": [],
        "blocks": 0,
        "block_times": [],
        "blocks_since_change": 0,
        "free_stop_used": False,
        "hook_time_ms": 0,
        "session_id": None,
        "armed_at": now_iso(),
        "last_stop_at": None,
        "last_fails": [],
        "open_fails": [],
        "closed_at": None,
        "closed_by": None,
    }


def load_state(project):
    """Return the saved state dict, None when no state file exists.
    Raises ValueError on corrupt JSON - callers decide whether that
    means allow (hook) or re-arm with a warning (ship gate)."""
    path = state_path(project)
    if not os.path.isfile(path):
        return None
    try:
        state = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"gate state is not valid JSON: {path} ({e})")
    if not isinstance(state, dict) or state.get("version") != 1:
        raise ValueError(f"gate state has an unsupported shape: {path}")
    return state


def save_state(project, state):
    os.makedirs(slopbane_dir(project), exist_ok=True)
    with open(state_path(project), "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def arm(project, session_id=None):
    """Load the existing state or create a fresh armed one. The state
    is created the first time the gate or the hook sees a project
    with a DESIGN.md - no explicit arming ritual. Returns the state
    dict (not yet saved when freshly created)."""
    state = load_state(project)
    if state is None:
        state = default_state(project)
    if session_id and not state.get("session_id"):
        state["session_id"] = session_id
    return state


def load_waivers(project):
    """Return the waiver list, [] when no waiver file exists.
    Raises ValueError on corrupt JSON or a non-list document."""
    path = waivers_path(project)
    if not os.path.isfile(path):
        return []
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"waivers file is not valid JSON: {path} ({e})")
    if not isinstance(data, list):
        raise ValueError(f"waivers file must hold a JSON array: {path}")
    return data


def normalize_finding_id(raw):
    """One spelling for a finding id: case, spaces, dashes and
    underscores all collapse, so 'MOTION-3', 'MOTION 3' and
    'motion_3' are the same waiver target."""
    return ID_CHARS.sub("", str(raw or "")).upper()


def _target_file(waiver_target):
    """The file part of a waiver target: 'index.html:12' and
    'index.html .cta' both name index.html."""
    target = str(waiver_target or "").strip()
    if not target:
        return ""
    return target.split()[0].split(":")[0]


def target_matches(waiver_target, finding_target):
    """True when both targets name the same file. A bare filename
    matches by basename; a path matches when the finding path ends
    with it, so 'src/index.html' and 'index.html' agree."""
    want = _target_file(waiver_target)
    got = _target_file(finding_target)
    if not want or not got:
        return False
    if "/" not in want and "/" not in got:
        return want == got
    if "/" not in want:
        return os.path.basename(got) == want
    if "/" not in got:
        return os.path.basename(want) == got
    return got.endswith(want) or want.endswith(got)


def validate_waivers(waivers, project=None):
    """Return a list of validation errors (empty means valid).
    Rules: at most 5 entries, one finding per entry, reason at
    least 12 characters, target names a file that exists when a
    project is given, and no entry waives a gate-integrity check."""
    errors = []
    if not isinstance(waivers, list):
        return ["waivers must be a JSON array"]
    if len(waivers) > MAX_WAIVERS:
        errors.append(f"too many waivers: {len(waivers)}, max {MAX_WAIVERS} - fix instead")
    seen = set()
    for i, entry in enumerate(waivers):
        tag = f"waiver {i}"
        if not isinstance(entry, dict):
            errors.append(f"{tag}: not an object")
            continue
        finding = entry.get("finding", "")
        reason = entry.get("reason", "")
        target = entry.get("target", "")
        if (isinstance(finding, str) and isinstance(target, str)
                and finding.strip() and target.strip()):
            pair = (normalize_finding_id(finding), _target_file(target))
            if pair in seen:
                errors.append(f"{tag}: duplicate waiver for {finding!r} "
                              f"on {_target_file(target)} (one entry per finding+target)")
            seen.add(pair)
        if not isinstance(finding, str) or not finding.strip():
            errors.append(f"{tag}: missing finding id")
        elif normalize_finding_id(finding) in {
                normalize_finding_id(n) for n in NON_WAIVABLE}:
            errors.append(f"{tag}: finding {finding!r} cannot be waived "
                          "(it guards the gate itself)")
        if not isinstance(reason, str) or len(reason.strip()) < MIN_REASON:
            errors.append(f"{tag}: reason too short "
                          f"({len(reason.strip())} chars, want {MIN_REASON}+)")
        if not isinstance(target, str) or not target.strip():
            errors.append(f"{tag}: missing target file")
        elif project is not None:
            candidate = os.path.join(project, _target_file(target))
            if not os.path.isfile(candidate):
                errors.append(f"{tag}: target not found: {_target_file(target)}")
    return errors


def waiver_matches(waiver, step, finding, target):
    """True when this waiver covers one finding: same finding id
    (spelling-insensitive), same target file, and the waiver's step
    is empty or matches the step that produced the finding."""
    if normalize_finding_id(waiver.get("finding", "")) != normalize_finding_id(finding):
        return False
    if not target_matches(waiver.get("target", ""), target):
        return False
    wstep = str(waiver.get("step", "") or "").strip()
    return not wstep or wstep == step


def check_valves(state, session_id=None, now=None):
    """Return a reason string when a valve trips (the hook must allow
    the stop), or '' when no valve trips. Valves are checked before
    the gate runs, so a released session never launches a browser."""
    moment = now or datetime.now(timezone.utc)
    max_rounds = state.get("max_rounds", MAX_ROUNDS)
    if state.get("blocks", 0) >= max_rounds + 4:
        return f"block cap reached ({state.get('blocks', 0)} blocks)"
    recent = 0
    for stamp in state.get("block_times", []):
        parsed = _parse_time(stamp)
        if parsed and moment - parsed <= timedelta(hours=6):
            recent += 1
    if recent >= BLOCKS_6H:
        return f"block cap reached ({recent} blocks in 6 hours)"
    last = _parse_time(state.get("last_stop_at"))
    if last and moment - last > timedelta(hours=IDLE_HOURS):
        return "idle over 24 hours"
    held = state.get("session_id")
    if held and session_id and held != session_id:
        return "build is held by another session"
    if state.get("hook_time_ms", 0) >= BUDGET_MS:
        return "session hook budget used up"
    return ""


def advance_round(state, key):
    """Advance the round machine for one stop. Returns what the stop
    is: 'new-round' (the build changed, or a stop with no change
    after two blocks), 'free-stop' (the first stop after a block on
    an unchanged build - allowed once, not a round), or 'block-again'
    (a further stop on an unchanged build, at most twice before it
    burns a round). Mutates the state; the caller saves it."""
    if key != state.get("round_key", ""):
        state["round"] = state.get("round", 0) + 1
        state["round_key"] = key
        state["blocks_since_change"] = 0
        state["free_stop_used"] = False
        return "new-round"
    if not state.get("free_stop_used"):
        state["free_stop_used"] = True
        return "free-stop"
    if state.get("blocks_since_change", 0) < 2:
        state["blocks_since_change"] = state.get("blocks_since_change", 0) + 1
        return "block-again"
    state["round"] = state.get("round", 0) + 1
    state["blocks_since_change"] = 0
    state["free_stop_used"] = False
    return "new-round"


def record_block(state, fails):
    """Record one block: total count, timestamp for the 6-hour
    window, and the fails that were open (they become open_fails if
    the next round closes the build as OPEN)."""
    state["blocks"] = state.get("blocks", 0) + 1
    state["block_times"] = list(state.get("block_times", [])) + [now_iso()]
    state["last_fails"] = list(fails or [])[:TOP_FAILS]


def close_open(state):
    """Close the build as OPEN: rounds used up. The open fails and
    the waivers in force go into the final report - OPEN is never
    written as PASS."""
    state["status"] = "open"
    state["open_fails"] = list(state.get("last_fails", []))
    state["closed_at"] = now_iso()
    state["closed_by"] = "rounds"


def close_done(state, words):
    """Close the build on the user's own words (12+ characters).
    The agent may not close a build on its own judgment that the
    page is 'good enough'. Raises ValueError on short words."""
    text = str(words or "").strip()
    if len(text) < MIN_REASON:
        raise ValueError(f"--done words too short ({len(text)} chars, "
                         f"want {MIN_REASON}+)")
    state["status"] = "done"
    state["closed_at"] = now_iso()
    state["closed_by"] = "user"
    state["closed_words"] = text


def close_pass(state):
    state["status"] = "pass"
    state["closed_at"] = now_iso()
    state["closed_by"] = "pass"
