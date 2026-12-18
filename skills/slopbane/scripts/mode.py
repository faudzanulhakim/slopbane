#!/usr/bin/env python3
"""mode.py - session state for the anti-slop mode flow (stdlib only).

A session moves START -> DIRECTION -> BUILD -> VERIFY -> STOP. Each phase
holds modes, each mode ends at a choice point. State lives in
<project>/.slopbane/session.json so any agent can resume it.

  mode.py init <project> [--kind new|existing|audit]
  mode.py status <project> [--json]
  mode.py menu <project>
  mode.py set <project> --phase BUILD --mode polish
  mode.py choose <project> --point seed-pick --pick 2 --label "challenger A" [--delegated]
  mode.py next <project>
  mode.py stop <project>
  mode.py resume <project>
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_state  # noqa: E402

PHASES = ["START", "DIRECTION", "BUILD", "VERIFY", "STOP"]

MODES = {
    "START": [
        ("start", "detect new / existing / audit / resume, create session",
         ["1 new project", "2 redesign existing", "3 audit only", "4 resume"]),
        ("intake", "collect PRODUCT.md facts, content ask-gate per section",
         ["1 user reference", "2 write it (capped)", "3 hybrid", "4 mark stand-in"]),
    ],
    "DIRECTION": [
        ("direction", "Design Read + ENERGY/RHYTHM/MOTION dials",
         ["1 calm (1,1,1)", "2 balanced (2,2,2)", "3 bold (3,3,3)", "4 custom dials"]),
        ("seed", "concept_seed.py anti-convergence round",
         ["1 assigned world", "2 challenger A", "3 challenger B", "4 reroll",
          "5 register safer", "6 register bolder", "7 pin own direction"]),
        ("assets-plan", "asset plan with provider picks and total cost",
         ["1 approve total", "2 reduce scope", "3 free fallback only (P4)", "4 no assets"]),
    ],
    "BUILD": [
        ("build", "new surface through direction, build, detector, gate",
         ["per section: content source (ask-gate)"]),
        ("redesign", "inventory, migration slices, regression, before/after",
         ["1 preserve", "2 replace", "per slice: 1 apply, 2 skip, 3 rollback"]),
        ("unslop", "borrowed-parts audit, rebuild around product assets",
         ["per part: 1 replace, 2 justify, 3 keep"]),
        ("code", "code-shape pass: naming, structure, comments, dead code",
         ["1 comments only", "2 full shape pass"]),
        ("copy", "copy pass: buzzwords, CTAs, claims, sentence tells",
         ["1 rewrite", "2 flag only"]),
        ("bolder", "push direction further within the dials",
         ["1 one notch", "2 two notches"]),
        ("quieter", "pull back decoration, contrast, motion",
         ["1 one notch", "2 two notches"]),
        ("distill", "remove everything that does not serve the job",
         ["per element: 1 cut, 2 keep with reason"]),
        ("layout", "recompose layout, hierarchy, mobile reflow",
         ["1 keep grid", "2 new grid"]),
        ("typeset", "type pass: scale, pairing, line length",
         ["1 fix scale only", "2 new pairing"]),
        ("colorize", "color pass: palette roles, contrast pairs",
         ["1 fix contrast only", "2 new palette"]),
        ("animate", "motion pass with reduced-motion path",
         ["1 functional only", "2 expressive within dials"]),
        ("delight", "one memorable product-tied detail",
         ["1 add", "2 skip"]),
        ("overdrive", "maximum craft pass inside the gates",
         ["1 run", "2 skip"]),
        ("polish", "final craft pass on the render",
         ["1 full", "2 spacing and type only"]),
        ("harden", "empty, loading, error, overflow, i18n, keyboard",
         ["1 all states", "2 error and empty only"]),
    ],
    "VERIFY": [
        ("audit", "numbered findings, rule ids, detector score, no edits",
         ["1 fix all hard", "2 pick numbers", "3 report only"]),
        ("critique", "cognitive load, Nielsen scores, P0-P3 ranking",
         ["1 fix P0", "2 fix P0 and P1", "3 report only"]),
        ("detector", "run slopbane on changed paths",
         ["per finding: 1 fix, 2 justify in one line"]),
        ("deep", "run deep_scan.py: tokens, structure, copy, code, shot",
         ["1 read subscores", "2 fix worst subscore first", "3 report only"]),
        ("zero", "fix loop until detector 0 blocking and deep score under threshold",
         ["1 run loop (max 5 rounds)", "2 fix hard only", "3 report remaining"]),
        ("clickthrough", "click every element in every theme and breakpoint",
         ["1 full matrix", "2 main path only"]),
        ("a11y", "keyboard, focus, contrast, alt, reduced motion",
         ["1 fix all", "2 report only"]),
    ],
    "STOP": [
        ("gate", "gate report PASS/FAIL with evidence and ledger",
         ["1 ship", "2 fix findings first", "3 baseline and continue", "4 stop here"]),
        ("handoff", "handoff note: done, choices, still generic, next steps",
         ["1 write and stop", "2 write and continue"]),
        ("stop", "mark session stopped, keep state for resume", []),
    ],
}

CHARACTERS = {
    "start": ("The Doorman", "Doorman. Before anything: new project, redesign, audit only, or resume?"),
    "intake": ("The Interviewer", "Interviewer. I need facts, not adjectives. Who is this for, and what job does it do?"),
    "direction": ("The Cartographer", "Cartographer. Give me the terrain and I will set the dials."),
    "seed": ("The Gambler", "Gambler. The default and its opposite are off the table. Here is your hand."),
    "assets-plan": ("The Treasurer", "Treasurer. Here is the plan, the total, and the free way out."),
    "build": ("The Builder", "Builder on site. Sections go up complete or not at all."),
    "redesign": ("The Surgeon", "Surgeon. First, what lives and must not be touched?"),
    "unslop": ("The Archaeologist", "Archaeologist. Let us see what was borrowed and what was born here."),
    "code": ("The Smith", "Smith at the forge. If the name could fit any project, it gets reforged."),
    "copy": ("The Editor", "Editor. Show me the words. The fog comes out first."),
    "bolder": ("The Amplifier", "Amplifier. Which lever, and how many notches?"),
    "quieter": ("The Muter", "Muter. Tell me what is shouting that should not be."),
    "distill": ("The Reducer", "Reducer. Everything here must state its job or leave."),
    "layout": ("The Architect", "Architect. Show me the structure and where the weight falls."),
    "typeset": ("The Typesetter", "Typesetter. Type first, decoration never."),
    "colorize": ("The Colorist", "Colorist. Every color gets a job or gets removed."),
    "animate": ("The Choreographer", "Choreographer. Movement must explain something. What does yours explain?"),
    "delight": ("The Jeweler", "Jeweler. One detail, set well. Where does the product truth live?"),
    "overdrive": ("The Maximalist", "Maximalist. Everything, in order, gates on."),
    "polish": ("The Finisher", "Finisher. Open the render. We go surface by surface."),
    "harden": ("The Stress Tester", "Stress Tester. Let us break it here so it does not break out there."),
    "audit": ("The Inspector", "Inspector. I report. I do not repair."),
    "critique": ("The Judge", "Judge. Criteria are on the table. Now we look."),
    "detector": ("The Scanner", "Scanner running. 157 rules, no opinions."),
    "deep": ("The Analyst", "Analyst. Lines lie. Systems confess. Show me the tokens."),
    "zero": ("The Purist", "Purist. We loop until the fingerprints are gone. No suppressions count."),
    "clickthrough": ("The Walker", "Walker. I click everything, in every theme, at every size."),
    "a11y": ("The Advocate", "Advocate. Who cannot use this yet? We start there."),
    "gate": ("The Gatekeeper", "Gatekeeper. Evidence on the table. Then the verdict."),
    "handoff": ("The Archivist", "Archivist. Everything that happened goes in the record."),
    "stop": ("The Closer", "Closer. Session ends here, state stays."),
    "menu": ("The Navigator", "Navigator here. Position first, options second."),
    "status": ("The Navigator", "Navigator here. Position first, options second."),
    "resume": ("The Navigator", "Navigator here. Position first, options second."),
}


def character_of(mode):
    return CHARACTERS.get(mode, ("", ""))

CONTROL = ["menu", "status", "resume", "stop"]
MANDATORY_POINTS = {"project-kind", "seed-pick", "assets-spend", "redesign-preserve-replace", "gate-ship"}


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def state_path(project):
    return os.path.join(project, ".slopbane", "session.json")


def load(project):
    path = state_path(project)
    if not os.path.exists(path):
        for legacy_dir in (".untemplated", ".anti-slop"):
            legacy = os.path.join(project, legacy_dir, "session.json")
            if os.path.exists(legacy):
                path = legacy
                break
        else:
            sys.exit(f"error: no session at {path} (run: mode.py init {project})")
    with open(path) as f:
        return json.load(f)


def save(project, state):
    path = state_path(project)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.write("\n")


def gate_state_of(project):
    """The stop-hook gate state for a project, or None when the
    build was never armed. A corrupt state reads as None here -
    the gate itself reports it when it runs."""
    try:
        return gate_state.load_state(project)
    except ValueError:
        return None


def gate_verdict_of(project):
    """(verdict, rounds_used): the recorded gate verdict for the
    stop phase. 'pass' / 'open' / 'done' allow the session to
    close; 'fail' does not; 'off' means there is no build to gate
    (no DESIGN.md or no HTML file)."""
    state = gate_state_of(project)
    if state is not None and state.get("status") in ("open", "done"):
        return state["status"], state.get("round", 0)
    if state is not None and state.get("status") == "pass":
        # A recorded PASS only stands when nothing changed since
        # it and the pass was a full gate (the fast gate's options
        # differ, so a fast pass never satisfies this check).
        try:
            ph = gate_state.project_hash(project)
            wh = gate_state.waivers_hash(gate_state.waivers_path(project))
            opts = gate_state.options_string(10, 25, 40, fast=False)
            if gate_state.round_key(ph, wh, opts) == state.get("round_key", ""):
                return "pass", state.get("round", 0)
        except (OSError, ValueError):
            pass
        return "fail", state.get("round", 0)
    if not os.path.isfile(os.path.join(project, "DESIGN.md")):
        return "off", 0
    if os.path.isfile(os.path.join(project, "index.html")):
        return "fail", state.get("round", 0) if state else 0
    found = ""
    for root, _dirs, files in os.walk(project):
        if ".slopbane" in root:
            continue
        if any(f.endswith(".html") for f in files):
            found = "yes"
            break
    if not found:
        return "off", 0
    return "fail", state.get("round", 0) if state else 0


def run_full_gate(project):
    """Run the full ship gate on a project. Returns its exit code
    (0 pass, 2 blocked, 1 infra error)."""
    gate = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ship_gate.py")
    try:
        r = subprocess.run([sys.executable, gate, "--via-stop", project],
                           capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"gate infra error: {e}")
        return 1
    print(r.stdout, end="")
    if r.stderr:
        print(r.stderr, end="", file=sys.stderr)
    return r.returncode


def mode_phase(mode):
    for phase, modes in MODES.items():
        if any(m[0] == mode for m in modes):
            return phase
    return None


def cmd_init(args):
    project = args.project
    if os.path.exists(state_path(project)):
        state = load(project)
        print(f"session exists: phase {state['phase']}, mode {state['mode']}, status {state['status']}")
        print("use resume to continue, or delete .slopbane/session.json to start over")
        return
    state = {
        "version": 1,
        "project": os.path.basename(os.path.abspath(project)),
        "kind": args.kind,
        "phase": "START",
        "mode": "start",
        "status": "active",
        "choices": [],
        "history": [{"phase": "START", "mode": "start", "at": now()}],
    }
    save(project, state)
    design = os.path.join(project, "DESIGN.md")
    if not os.path.exists(design):
        sheet = ""
        try:
            import subprocess as _sp
            out = _sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "character_sheet.py"),
                           "--project", state["project"], "--kind", args.kind or "software"],
                          capture_output=True, text=True, timeout=10)
            sheet = out.stdout.strip()
        except Exception:
            sheet = ""
        with open(design, "w", encoding="utf-8") as f:
            f.write("---\n"
                    "colors:\n"
                    "  ground: { value: \"TODO\", job: \"page ground\" }\n"
                    "  surface: { value: \"TODO\", job: \"raised surface\" }\n"
                    "  ink: { value: \"TODO\", job: \"primary text\" }\n"
                    "  accent: { value: \"TODO\", job: \"one accent, named jobs only\" }\n"
                    "typography:\n"
                    "  display: { value: \"TODO\", substitute: \"TODO\", job: \"display type voice\" }\n"
                    "  body: { value: \"TODO\", substitute: \"TODO\", job: \"body type voice\" }\n"
                    "spacing:\n"
                    "  unit: { value: \"4px\", job: \"spacing grid unit\" }\n"
                    "rounded:\n"
                    "  card: { value: \"TODO\", job: \"card radius\" }\n"
                    "---\n\n"
                    f"# DESIGN: {state['project']}\n\n"
                    "## Surface\n- Kind: (landing / dashboard / commerce / docs / tool)\n"
                    "- Mode: (Persuade / Operate / Read / Experience)\n"
                    "- Category grammar references: (3-5 real references + extracted grammar)\n\n"
                    "## Character sheet\n" + (sheet + "\n" if sheet else
                    "- Temperament:\n- Material:\n- Motion temperament:\n- Signature move:\n- Forbidden moves:\n") +
                    "\n## Identity layer (freshness)\n- Signature data treatment:\n"
                    "- Material decision + reason:\n- Motion signature:\n\n"
                    "## Known gaps\n- TODO: one uncovered state, surface, or limit (or none with a reason)\n\n"
                    "## Type\n- Pairing + one-line reason:\n- Ladder (max 7 steps):\n\n"
                    "## Flow map (existing projects)\n- Screens, order, primary path, states:\n\n"
                    "## Decisions log\n- (date) decision + reason; deviations from spec are recorded here, never silent.\n")
        print(f"DESIGN.md scaffolded: {design}")
    print(f"session created: {state_path(project)}")
    print("phase START, mode start (The Doorman)")
    print(f"entry: {character_of('start')[1]}")
    print("choice point [project-kind]: 1 new project (recommended if empty) / 2 redesign existing / 3 audit only / 4 resume")


def cmd_status(args):
    state = load(args.project)
    if args.json:
        print(json.dumps(state, indent=2, ensure_ascii=False))
        return
    print(f"project : {state['project']} ({state['kind']})")
    print(f"phase   : {state['phase']}   mode: {state['mode']} ({character_of(state['mode'])[0]})   status: {state['status']}")
    if state["choices"]:
        print("choices :")
        for c in state["choices"]:
            tag = " (delegated)" if c.get("delegated") else ""
            print(f"  - [{c['point']}] {c['pick']} {c.get('label', '')}{tag} @ {c['at']}")
    else:
        print("choices : none yet")
    nxt = suggest_next(state)
    if nxt:
        print(f"next    : {nxt[0]} / {nxt[1]} - {nxt[2]}")
        if nxt[3]:
            print(f"          choices: {' / '.join(nxt[3])}")


def cmd_menu(args):
    state = load(args.project)
    phase = state["phase"]
    print(f"phase {phase} (session {state['status']}, active mode {state['mode']})")
    for name, does, choices in MODES[phase]:
        mark = "*" if name == state["mode"] else " "
        print(f"{mark} {name} ({character_of(name)[0]}): {does}")
        if choices:
            print(f"    choices: {' / '.join(choices)}")
    print(f"control: {' / '.join(CONTROL)}")
    print(f"all phases: {' -> '.join(PHASES)}")


def cmd_set(args):
    state = load(args.project)
    phase = args.phase or mode_phase(args.mode)
    if phase is None:
        sys.exit(f"error: unknown mode '{args.mode}' (see menu)")
    if args.phase and mode_phase(args.mode) != args.phase:
        sys.exit(f"error: mode '{args.mode}' belongs to phase {mode_phase(args.mode)}, not {args.phase}")
    state["phase"], state["mode"], state["status"] = phase, args.mode, "active"
    state["history"].append({"phase": phase, "mode": args.mode, "at": now()})
    save(args.project, state)
    entry = next(m for m in MODES[phase] if m[0] == args.mode)
    cname, centry = character_of(args.mode)
    print(f"phase {phase}, mode {args.mode} ({cname}): {entry[1]}")
    print(f"entry: {centry}")
    if entry[2]:
        print(f"choices: {' / '.join(entry[2])}")


def cmd_choose(args):
    state = load(args.project)
    pick = args.pick.strip()
    delegated = args.delegated or pick.lower() in ("gas", "lanjut", "terserah")
    if pick.lower() in ("gas", "lanjut", "terserah"):
        pick = "1"
    if args.point == "gate-ship" and pick == "4":
        # "stop here" is only valid with a recorded gate verdict of
        # PASS, OPEN or DONE. Without one the agent has not run the
        # gate yet, and stopping here would skip it.
        verdict = state.get("gate_verdict")
        if verdict not in ("pass", "open", "done"):
            gs = gate_state_of(args.project)
            if gs is not None and gs.get("status") in ("open", "done"):
                verdict = gs["status"]
            if verdict not in ("pass", "open", "done"):
                print("refused: [gate-ship] pick 4 (stop the session) needs a "
                      "recorded gate verdict of PASS, OPEN or DONE - "
                      "run mode.py stop first (it runs the full ship gate)")
                return 1
    state["choices"].append({
        "point": args.point, "pick": pick, "label": args.label or "",
        "delegated": delegated, "at": now(),
    })
    if args.point == "project-kind":
        kind = {"1": "new", "2": "existing", "3": "audit"}.get(pick)
        if kind:
            state["kind"] = kind
    save(args.project, state)
    note = " (mandatory point)" if args.point in MANDATORY_POINTS else ""
    print(f"recorded [{args.point}] pick={pick} {args.label or ''}{' delegated' if delegated else ''}{note}")


def suggest_next(state):
    phase, mode = state["phase"], state["mode"]
    modes = [m[0] for m in MODES[phase]]
    idx = modes.index(mode) if mode in modes else -1
    if idx + 1 < len(modes):
        return (phase, *MODES[phase][idx + 1])
    pi = PHASES.index(phase)
    if pi + 1 < len(PHASES):
        nphase = PHASES[pi + 1]
        return (nphase, *MODES[nphase][0])
    return None


def cmd_next(args):
    state = load(args.project)
    nxt = suggest_next(state)
    if not nxt:
        print("no next mode: session is at the end of STOP. Use stop to close it.")
        return
    print(f"suggested next: phase {nxt[0]}, mode {nxt[1]} - {nxt[2]}")
    if nxt[3]:
        print(f"choices: {' / '.join(nxt[3])}")
    print(f"apply with: mode.py set {args.project} --mode {nxt[1]}")


def cmd_stop(args):
    state = load(args.project)
    verdict, rounds = gate_verdict_of(args.project)
    if verdict in ("open", "done"):
        # Rounds used up (OPEN) or closed on the user's words
        # (DONE): the session may close, and the report must carry
        # the open fails instead of a PASS.
        state["gate_verdict"] = verdict
        state["rounds_used"] = rounds
    elif verdict == "off":
        state["gate_verdict"] = "off"
        state["rounds_used"] = 0
    else:
        # A build is active: the full gate runs and its verdict is
        # recorded. FAIL refuses to mark the session stopped - fix
        # the findings first, or close on the user's words with
        # ship_gate.py --done "<words>". An infra error refuses
        # too: a check that did not run is never reported as done.
        code = run_full_gate(args.project)
        gs = gate_state_of(args.project)
        rounds = gs.get("round", 0) if gs else rounds
        if code == 0:
            state["gate_verdict"] = "pass"
            state["rounds_used"] = rounds
        elif code == 2:
            state["gate_verdict"] = "fail"
            state["rounds_used"] = rounds
            save(args.project, state)
            print("gate FAIL - fix findings first (mode gate, choice 2) "
                  "or close on the user's words "
                  "(ship_gate.py --done \"<words>\"); session NOT stopped")
            return 1
        else:
            state["gate_verdict"] = "error"
            state["rounds_used"] = rounds
            save(args.project, state)
            print("gate infra error - the gate did not run; session NOT stopped")
            return 1
    state["phase"], state["mode"], state["status"] = "STOP", "stop", "stopped"
    state["history"].append({"phase": "STOP", "mode": "stop", "at": now()})
    save(args.project, state)
    print(f"session stopped. {len(state['choices'])} choices recorded in {state_path(args.project)}")
    print(f"gate verdict: {state['gate_verdict']} (rounds used: {state['rounds_used']})")
    print("resume anytime with: mode.py resume <project>")
    return 0


def cmd_report(args):
    state = load(args.project)
    lines = [
        f"# slopbane gate report - {state['project']}",
        "",
        f"- kind: {state['kind']}",
        f"- phase: {state['phase']} (mode {state['mode']}, {character_of(state['mode'])[0]})",
        f"- status: {state['status']}",
        "",
        "## Choices",
        "",
    ]
    if state["choices"]:
        for c in state["choices"]:
            tag = " (delegated)" if c.get("delegated") else ""
            lines.append(f"- [{c['point']}] {c['pick']} {c.get('label', '')}{tag} @ {c['at']}")
    else:
        lines.append("- none recorded")
    lines += ["", "## History", ""]
    for h in state["history"]:
        lines.append(f"- {h['at']} {h['phase']} / {h['mode']}")
    lines += ["", "## Gate", ""]
    verdict = state.get("gate_verdict")
    if verdict:
        lines.append(f"- verdict: {verdict} (rounds used: {state.get('rounds_used', 0)})")
        gs = gate_state_of(args.project)
        if gs is not None:
            if verdict == "open":
                lines.append(f"- GATE: OPEN {len(gs.get('open_fails', []))} (rounds used up) - "
                             "open fails and waivers in force must be reported, never as PASS")
                for f in gs.get("open_fails", []):
                    lines.append(f"  - [{f.get('step', '?')}] {f.get('id', '?')} "
                                 f"({f.get('target', '?')}) {f.get('detail', '')}")
            if gs.get("waivers"):
                lines.append(f"- waivers in force: {len(gs['waivers'])}/5")
                for w in gs["waivers"]:
                    lines.append(f"  - [{w.get('step', '?')}] {w.get('finding', '?')} "
                                 f"({w.get('target', '?')}): {w.get('reason', '')}")
            if verdict == "done":
                lines.append(f"- GATE: DONE \"{gs.get('closed_words', '')}\" "
                             "(closed on the user's words)")
        record_path = os.path.join(args.project, ".slopbane", "ship-record.json")
        if os.path.isfile(record_path):
            try:
                record = json.load(open(record_path, encoding="utf-8"))
                lines.append(f"- ship record: detector {record.get('detector', '?')}, "
                             f"vibe {record.get('vibe', '?')}, "
                             f"genericness {record.get('genericness', '?')}")
            except (OSError, json.JSONDecodeError, ValueError):
                lines.append("- ship record: unreadable")
    else:
        lines.append("- verdict: not recorded - run mode.py stop "
                     "(it runs the full ship gate) before closing the session")
        lines.append("- detector: run scripts-rust/bin/slopbane (or Go/Python) and record score + blocking count")
        lines.append("- deep scan: record vibe score and subscores")
        lines.append("- visual verify: screenshot Judge rubric (references/visual-verify.md)")
        lines.append("- verdict: PASS only with 0 blocking, vibe at or under threshold, Judge pass")
    lines += [""]
    out = "\n".join(lines)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"report written: {args.out}")
    else:
        print(out)


def cmd_resume(args):
    state = load(args.project)
    state["status"] = "active"
    save(args.project, state)
    print(f"resumed: phase {state['phase']}, mode {state['mode']} ({character_of(state['mode'])[0]}), kind {state['kind']}")
    nxt = suggest_next(state)
    if nxt:
        print(f"next: {nxt[0]} / {nxt[1]} - {nxt[2]}")


def main():
    parser = argparse.ArgumentParser(description="anti-slop session modes, start to stop")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("project")
    p.add_argument("--kind", default="new", choices=["new", "existing", "audit"])
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("status")
    p.add_argument("project")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser("menu")
    p.add_argument("project")
    p.set_defaults(fn=cmd_menu)

    p = sub.add_parser("set")
    p.add_argument("project")
    p.add_argument("--mode", required=True)
    p.add_argument("--phase")
    p.set_defaults(fn=cmd_set)

    p = sub.add_parser("choose")
    p.add_argument("project")
    p.add_argument("--point", required=True)
    p.add_argument("--pick", required=True)
    p.add_argument("--label", default="")
    p.add_argument("--delegated", action="store_true")
    p.set_defaults(fn=cmd_choose)

    p = sub.add_parser("next")
    p.add_argument("project")
    p.set_defaults(fn=cmd_next)

    p = sub.add_parser("stop")
    p.add_argument("project")
    p.set_defaults(fn=cmd_stop)

    p = sub.add_parser("resume")
    p.add_argument("project")
    p.set_defaults(fn=cmd_resume)

    p = sub.add_parser("report")
    p.add_argument("project")
    p.add_argument("--out")
    p.set_defaults(fn=cmd_report)

    args = parser.parse_args()
    sys.exit(args.fn(args) or 0)


if __name__ == "__main__":
    main()
