#!/usr/bin/env python3
"""Build-phase state machine: a comp-led build advances on numbers.

When a build follows a comp (user example, approved mock, reference
capture), the build moves through fixed phases and each phase has a
gate that must pass before the next opens:

  comp -> spec -> build -> hero -> sections -> motion -> responsive

Gates:
  comp      the comp image exists and decodes
  spec      comp_spec.py measures it (palette, bands, grid recorded)
  build     a build screenshot exists
  hero      comp_gate.py PASS against the comp (first viewport shot)
  sections  comp_gate.py PASS again on the full-page shot
  motion    recorded note required (what motion was added, guard noted)
  responsive recorded note required (widths checked)

Fix passes are capped (hero 3, sections 5): past the cap the phase
refuses to advance and the problem is escalated as a direction issue,
not another pixel pass. State lives in <project>/.slopbane/build-phase.json.

Usage:
  build_phase.py init <project> --comp <comp.png>
  build_phase.py status <project>
  build_phase.py advance <project> [--shot <build.png>] [--note "..."]
Exit 0 advanced/ok, 2 gate failed or refused, 1 infra error.
Stdlib only.
"""
# slopbane-disable console-log: CLI state machine; printed verdicts are the product
import argparse
import json
import os
import subprocess
import sys

PHASES = ["comp", "spec", "build", "hero", "sections", "motion", "responsive"]
FIX_CAPS = {"hero": 3, "sections": 5}
HERE = os.path.dirname(os.path.abspath(__file__))


def state_path(project):
    return os.path.join(project, ".slopbane", "build-phase.json")


def load(project):
    p = state_path(project)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(project, state):
    p = state_path(project)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def run_gate(script, *argv):
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *argv],
                       capture_output=True, text=True, timeout=300)
    return r.returncode, (r.stdout + r.stderr).strip()


def cmd_init(args):
    if not os.path.isfile(args.comp):
        print(f"comp not found: {args.comp}", file=sys.stderr)
        return 1
    state = {
        "comp": os.path.abspath(args.comp),
        "phase": "comp",
        "fix_passes": {},
        "history": [{"phase": "comp", "event": "init", "comp": os.path.abspath(args.comp)}],
    }
    save(args.project, state)
    print(f"build phase: initialized at phase 'comp' (comp: {args.comp})")
    return 0


def cmd_status(args):
    state = load(args.project)
    if not state:
        print("no build-phase state; run init first", file=sys.stderr)
        return 1
    print(f"phase: {state['phase']}  comp: {state['comp']}")
    for phase in PHASES:
        mark = ">" if phase == state["phase"] else " "
        passes = state["fix_passes"].get(phase, 0)
        extra = f"  (fix passes: {passes})" if passes else ""
        print(f" {mark} {phase}{extra}")
    return 0


def gate_for(state, args):
    phase = state["phase"]
    comp = state["comp"]
    if phase == "comp":
        return (0, "comp present") if os.path.isfile(comp) else (2, "comp file missing")
    if phase == "spec":
        code, out = run_gate("comp_spec.py", comp, "--json")
        if code == 0:
            try:
                s = json.loads(out)
                state["spec_summary"] = {
                    "palette": [p["hex"] for p in s["palette"][:5]],
                    "roles": s["roles"],
                    "bands": len(s["layout_bands"]),
                }
            except ValueError:
                pass
        return code, "spec measured" if code == 0 else out[:200]
    if phase == "build":
        if args.shot and os.path.isfile(args.shot):
            return 0, "build shot present"
        return 2, "no build screenshot: pass --shot <build.png>"
    if phase in ("hero", "sections"):
        if not args.shot or not os.path.isfile(args.shot):
            return 2, "no build screenshot: pass --shot <build.png>"
        code, out = run_gate("comp_gate.py", comp, args.shot)
        first = out.splitlines()[0] if out else ""
        return code, first
    if phase in ("motion", "responsive"):
        if args.note:
            return 0, f"recorded: {args.note[:80]}"
        return 2, f"phase '{phase}' needs --note describing what was done"
    return 2, f"unknown phase {phase}"


def cmd_advance(args):
    state = load(args.project)
    if not state:
        print("no build-phase state; run init first", file=sys.stderr)
        return 1
    phase = state["phase"]
    if phase == "done":
        print("build phase: already done")
        return 0
    cap = FIX_CAPS.get(phase)
    passes = state["fix_passes"].get(phase, 0)
    if cap is not None and passes >= cap:
        print(f"REFUSED: phase '{phase}' hit its fix-pass cap ({cap}). "
              "This is a direction problem now, not another pixel pass: "
              "escalate to the user before more attempts.")
        return 2
    code, detail = gate_for(state, args)
    if code != 0:
        state["fix_passes"][phase] = passes + 1
        state["history"].append({"phase": phase, "event": "gate-fail", "detail": detail})
        save(args.project, state)
        print(f"GATE FAIL [{phase}]: {detail} (fix pass {passes + 1}"
              + (f"/{cap}" if cap else "") + ")")
        return 2
    nxt = PHASES[PHASES.index(phase) + 1] if phase != PHASES[-1] else "done"
    state["history"].append({"phase": phase, "event": "gate-pass", "detail": detail})
    state["phase"] = nxt
    save(args.project, state)
    print(f"advanced: {phase} -> {nxt} ({detail})")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("project")
    p.add_argument("--comp", required=True)
    p = sub.add_parser("status")
    p.add_argument("project")
    p = sub.add_parser("advance")
    p.add_argument("project")
    p.add_argument("--shot")
    p.add_argument("--note")
    args = ap.parse_args()
    return {"init": cmd_init, "status": cmd_status, "advance": cmd_advance}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
