#!/usr/bin/env python3
"""install.py - install slopbane into coding agents.

Copies the skill folder into the skills directory each agent reads,
and writes a one-line pointer into the agent instruction file so the
skill reloads every session. Folder matrix follows the public
documentation of each agent (project scope, with global exceptions).

Usage:
  python3 install.py
      # one-shot global install: auto-detect common agents (Antigravity,
      # Codex, Claude when none are detected), install all 13 entries,
      # write the Antigravity discovery manifest, verify completeness
  python3 install.py --agent antigravity,codex,claude --scope global --force
  python3 install.py --agent claude,codex,antigravity,muse,opencode
  python3 install.py --agent all --scope global
  python3 install.py --agent hermes --scope project --project-dir ~/myapp
  python3 install.py --agent claude --dry-run
  python3 install.py --agent claude --remove
  python3 install.py --agent muse --scope project --selftest
      # after install, run the installed scripts/selftest.py (takes
      # minutes) and report PASS/FAIL

Every install runs a smoke check on each freshly installed copy
(SKILL.md present, installed detector lists the same rule count as
the source, installed detector scores the source clean-sample 0) and
prints "install selftest: PASS/FAIL". A failed smoke check exits 1:
the copy on disk is not a working install.

Agents: claude, codex, antigravity, opencode, cursor, cline, amp,
gemini, hermes, copilot, kimi, deepseek, muse, kilo, qoder, pi, qwen, all

One route per agent: if the agent also offers a native plugin door
(see references/agents.md), pick the plugin or this folder install,
not both, or the same skill name lands twice.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

SKILL_NAME = "slopbane"
POINTER = ("For UI, source code, or copy work: read PRODUCT.md and DESIGN.md for "
           "direction, then use the slopbane skill as filter and gate. "
           "A build is not done until the skill's scripts/ship_gate.py passes "
           "on the project (design gate, detector, deep scan, skeleton, "
           "rendered tidiness); never report done on a build that has not "
           "passed it, and never lower its thresholds to pass.")
MARKER = "<!-- slopbane pointer -->"

# agent: (project skills dir, global skills dir or None for ~/+project, pointer file, trust note)
AGENTS = {
    "claude": (".claude/skills", None, "CLAUDE.md", ""),
    "codex": (".codex/skills", ".agents/skills", "AGENTS.md", ""),
    "antigravity": (".agents/skills", ".gemini/config/skills", "AGENTS.md", ""),
    "opencode": (".opencode/skills", ".config/opencode/skills", "AGENTS.md", ""),
    "cursor": (".cursor/skills", None, "AGENTS.md", ""),
    "cline": (".cline/skills", None, "AGENTS.md", ""),
    "amp": (".agents/skills", ".config/agents/skills", "AGENTS.md", ""),
    "gemini": (".gemini/skills", None, "GEMINI.md", ""),
    "hermes": (".hermes/skills", None, "AGENTS.md",
               "Hermes: run `hermes skills trust` once in the project before project skills load."),
    "copilot": (".agents/skills", None, "AGENTS.md", ""),
    "kimi": (".agents/skills", None, "AGENTS.md", ""),
    "deepseek": (".agents/skills", None, "AGENTS.md", ""),
    "muse": (".agents/skills", None, "AGENTS.md",
             "Muse: approve the workspace trust prompt on first run, or `muse skills list` shows project-skills-untrusted."),
    "kilo": (".kilo/skills", ".config/kilo/skills", "AGENTS.md", ""),
    "qoder": (".qoder/skills", None, "AGENTS.md", ""),
    "pi": (".pi/skills", ".pi/agent/skills", "AGENTS.md",
           "Pi: answer the trust prompt on first run, `/trust` saves it."),
    "qwen": (".qwen/skills", ".agents/skills", "QWEN.md", ""),
}
# Extra global dirs installed alongside the main one (scope=global only).
# Antigravity ships three surfaces with two global skill trees: the App/IDE
# reads ~/.gemini/config/skills, the CLI reads ~/.gemini/antigravity-cli/skills.
# Installing to both makes /slopbane resolve on every surface.
EXTRA_GLOBAL = {
    "antigravity": [".gemini/antigravity-cli/skills", ".agents/skills"],
}
# Agents that also read a second folder beside their own (collision risk).
ALSO_READS = {
    "opencode": [".claude/skills", ".agents/skills"],
    "cline": [".claude/skills"],
    "amp": [".claude/skills"],
    "copilot": [".claude/skills"],
    "muse": [".codex/skills", ".claude/skills"],
    "hermes": [".agents/skills"],
    "pi": [".agents/skills"],
    "qwen": [".agents/skills"],
}


def find_skill_source():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.dirname(here),  # scripts/ inside the skill folder
        os.path.join(os.getcwd(), "skills", SKILL_NAME),
        os.path.join(here, "skills", SKILL_NAME),
        os.getcwd(),
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, "SKILL.md")):
            return c
    return None


def pointer_block():
    return f"\n{MARKER}\n{POINTER}\n"


def _rule_count(det):
    """Rule count from `slopbane.py --list-rules` (its trailing 'N rules.' line)."""
    r = subprocess.run([sys.executable, det, "--list-rules"],
                       capture_output=True, text=True, timeout=60)
    for ln in reversed(r.stdout.strip().splitlines()):
        if ln.strip().endswith(" rules."):
            return ln.strip()
    return ""


def smoke_check(dest, source):
    """Verify one freshly installed skill dir. Returns (ok, detail)."""
    if not os.path.isfile(os.path.join(dest, "SKILL.md")):
        return False, f"{dest}: SKILL.md missing after install"
    det = os.path.join(dest, "scripts", "slopbane.py")
    if not os.path.isfile(det):
        return False, f"{dest}: scripts/slopbane.py missing after install"
    src_det = os.path.join(source, "scripts", "slopbane.py")
    try:
        src_n = _rule_count(src_det)
        dst_n = _rule_count(det)
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"{dest}: cannot run detector ({e})"
    if not dst_n or src_n != dst_n:
        return False, f"{dest}: rule count {dst_n or '?'} != source {src_n or '?'}"
    clean = os.path.join(source, "examples", "clean-sample.html")
    if os.path.isfile(clean):
        try:
            r = subprocess.run([sys.executable, det, "--score-only", clean],
                               capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            return False, f"{dest}: cannot score clean sample ({e})"
        if r.stdout.strip() != "0":
            return False, f"{dest}: clean-sample scores {r.stdout.strip()} (want 0)"
    return True, f"{dest}: {dst_n}, clean-sample 0"


DEFAULT_TASTE = {
    "verdicts": [
        {"date": "2026-12-23", "verdict": "accepted",
         "family": "clean rounded spacious photo-led one accent",
         "project": "owner-proven default",
         "note": "feel constraint, not a palette or layout prescription; ground colour is derived per project from references, calm does not mean dark; seeded on install, replace with your own verdicts"},
        {"date": "2026-12-23", "verdict": "rejected", "family": "poster-pop",
         "project": "owner-proven default",
         "note": "bright poster-pop lock-in rejected by owner eye"},
        {"date": "2026-12-23", "verdict": "rejected", "family": "candy-commerce",
         "project": "owner-proven default",
         "note": "sticker color-block commerce rejected by owner eye"},
        {"date": "2026-12-23", "verdict": "rejected", "family": "warm-paper",
         "project": "owner-proven default",
         "note": "warm-paper flat dashboard rejected by owner eye"},
        {"date": "2026-12-23", "verdict": "rejected", "family": "flat-label",
         "project": "owner-proven default",
         "note": "print-led flat label colours rejected by owner eye"},
        {"date": "2026-12-23", "verdict": "rejected", "family": "generic-dashboard",
         "project": "owner-proven default",
         "note": "generic dashboard skeleton rejected by owner eye"},
        {"date": "2026-12-23", "verdict": "rejected",
         "family": "generic-calm-dark-template",
         "project": "owner-proven default",
         "note": "pendulum swing rejected: dark ground plus flat vector hero plus checklist and chips skeleton reads generated"},
    ],
    "preferences": [
        "clean modern elegant tidy, rounded, spacious, photo-led, one accent, calm feel",
        "rotate hue family between builds; green everywhere and corporate blue everywhere read generated; palette swap never fixes a template skeleton",
        "native scroll default, phone always native, no large backdrop blur or heavy parallax; buttons soft varied radius with spring press, never uniform stiff pills",
        "one container, one spacing scale, shared card heights and image ratios; character from place, ritual or task, never props",
        "accepted taste constrains feel, never palette or layout; calm is not a dark ground default",
        "hero imagery is a real photo, the product object, or the ritual scene; flat generic vector illustration is not a hero",
        "each build needs its own identity from the product ritual",
        "research shipped references, combine what each does best, upgrade past each one; never average, never clone",
        "the activity, place or transaction ritual is the layout; a section tour is not a place",
        "first render is a draft for the owner eye; screenshot hero and full page against references and benchmarks before delivery",
    ],
}


def seed_taste_profile(home, dry_run):
    """Seed owner-proven taste on a fresh machine; never overwrite.

    Field lesson (2026-12-23): a fresh account with an empty taste
    profile locked a game top-up landing into bright poster-pop.
    The seed gives direction a starting eye; user verdicts replace it.
    """
    taste_home = (os.environ.get("SLOPBANE_HOME")
                  or os.path.join(home, ".slopbane"))
    path = os.path.join(taste_home, "taste-profile.json")
    if os.path.isfile(path):
        print(f"taste profile exists, kept: {path}")
        return
    print(f"{'[dry-run] would seed' if dry_run else 'seed'} taste profile -> {path}")
    if not dry_run:
        os.makedirs(taste_home, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(DEFAULT_TASTE, fh, indent=2)
            fh.write("\n")



COMMON_AGENTS = ["antigravity", "codex", "claude"]
# Home/project markers used only when --agent is omitted.
AGENT_MARKERS = {
    "antigravity": [".gemini", ".config/antigravity"],
    "codex": [".codex", ".agents"],
    "claude": [".claude"],
    "opencode": [".config/opencode", ".opencode"],
    "cursor": [".cursor"],
    "gemini": [".gemini"],
    "kilo": [".config/kilo", ".kilo"],
    "qoder": [".qoder"],
    "pi": [".pi"],
    "qwen": [".qwen"],
}

def detect_agents(base):
    found = []
    for name in COMMON_AGENTS + [a for a in AGENT_MARKERS if a not in COMMON_AGENTS]:
        if any(os.path.isdir(os.path.join(base, m)) for m in AGENT_MARKERS[name]):
            # .gemini alone is shared by Antigravity and Gemini CLI; the
            # common trio wins unless a Gemini-only marker is present.
            if name == "gemini" and "antigravity" in found:
                continue
            found.append(name)
    return found

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", default=None,
                    help="agent(s) to install for, comma-separated, or 'all'")
    ap.add_argument("--scope", default=None, choices=["project", "global"],
                    help="default: global for the one-shot no-agent install, project otherwise")
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--home", default=os.path.expanduser("~"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--remove", action="store_true")
    ap.add_argument("--no-pointer", action="store_true")
    ap.add_argument("--list", action="store_true", help="list supported agents and exit")
    ap.add_argument("--selftest", action="store_true",
                    help="after install, run the installed scripts/selftest.py "
                         "(takes minutes) and report PASS/FAIL")
    args = ap.parse_args()

    if args.list:
        for name, (proj_dir, glob_dir, pointer, note) in AGENTS.items():
            glob = glob_dir or ("~/" + proj_dir)
            extra = "".join(f" + {e}/" for e in EXTRA_GLOBAL.get(name, []))
            print(f"{name}: project {proj_dir}/, global {glob}/{extra}, pointer {pointer}")
        print("all: every agent above")
        return 0

    if args.scope is None:
        args.scope = "global" if not args.agent else "project"
    if not args.agent:
        if args.remove:
            ap.print_usage(sys.stderr)
            print("error: --remove needs --agent (name the agents to remove)", file=sys.stderr)
            return 2
        detect_base = (os.path.abspath(args.home) if args.scope == "global"
                       else os.path.abspath(args.project_dir))
        agents = detect_agents(detect_base)
        if agents:
            print(f"auto-detected agents: {', '.join(agents)}")
        else:
            agents = list(COMMON_AGENTS)
            print(f"no agent folders detected; one-shot default: {', '.join(agents)}")
    else:
        agents = list(AGENTS) if args.agent == "all" else [a.strip() for a in args.agent.split(",") if a.strip()]
    unknown = [a for a in agents if a not in AGENTS]
    if unknown:
        print(f"error: unknown agent(s): {', '.join(unknown)}", file=sys.stderr)
        print(f"known: {', '.join(AGENTS)}, all", file=sys.stderr)
        return 1

    source = None
    if not args.remove:
        source = find_skill_source()
        if not source:
            print("error: skill source not found (no SKILL.md near install.py or ./skills/)", file=sys.stderr)
            return 1

    base = os.path.abspath(args.project_dir) if args.scope == "project" else os.path.abspath(args.home)
    if not args.remove:
        seed_taste_profile(os.path.abspath(args.home), args.dry_run)

    # Resolve target dirs, deduping shared folders.
    targets = {}
    for a in agents:
        proj_dir, glob_dir, pointer, note = AGENTS[a]
        rel = proj_dir if args.scope == "project" else (glob_dir or proj_dir)
        targets.setdefault(rel, []).append(a)
        if args.scope == "global":
            for extra in EXTRA_GLOBAL.get(a, []):
                targets.setdefault(extra, []).append(a)

    installed_dirs = []
    fresh_dirs = []
    for rel, covered in sorted(targets.items()):
        dest = os.path.join(base, rel, SKILL_NAME)
        installed_dirs.append(rel)
        if args.remove:
            if os.path.isdir(dest):
                print(f"{'[dry-run] would remove' if args.dry_run else 'remove'} {dest} (covers: {', '.join(covered)})")
                if not args.dry_run:
                    shutil.rmtree(dest)
            else:
                print(f"not installed: {dest}")
            continue
        if os.path.isdir(dest) and not args.force:
            print(f"exists, skipping (use --force to replace): {dest} (covers: {', '.join(covered)})")
            continue
        print(f"{'[dry-run] would install' if args.dry_run else 'install'} -> {dest} (covers: {', '.join(covered)})")
        if not args.dry_run:
            if os.path.isdir(dest):
                shutil.rmtree(dest)
            shutil.copytree(source, dest,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
            fresh_dirs.append(dest)

    # Slash command files: every agent with a command-file mechanism gets a
    # /slopbane entry point in its own format, at project and global scope.
    # Agents not listed here invoke skills by name (Antigravity, Cline, Kimi,
    # Codex via $name, Amp/DeepSeek/Hermes by description match).
    COMMANDS = {
        # agent: (project dir, global dir, filename, format)
        "claude":   (".claude/commands", ".claude/commands", f"{SKILL_NAME}.md", "md-args"),
        "opencode": (".opencode/commands", ".config/opencode/commands", f"{SKILL_NAME}.md", "md-args"),
        "cursor":   (".cursor/commands", ".cursor/commands", f"{SKILL_NAME}.md", "md-plain"),
        "gemini":   (".gemini/commands", ".gemini/commands", f"{SKILL_NAME}.toml", "toml"),
        "qwen":     (".qwen/commands", ".qwen/commands", f"{SKILL_NAME}.md", "md-braces"),
        "copilot":  (".github/prompts", ".copilot/prompts", f"{SKILL_NAME}.prompt.md", "prompt-md"),
        "kilo":     (".kilo/commands", ".config/kilo/commands", f"{SKILL_NAME}.md", "md-plain"),
        "qoder":    (".qoder/commands", ".qoder/commands", f"{SKILL_NAME}.md", "md-plain"),
        "pi":       (".pi/prompts", ".pi/agent/prompts", f"{SKILL_NAME}.md", "pi"),
    }
    cmd_src = os.path.join(source, "commands", f"{SKILL_NAME}.md") if source else None
    cmd_body = ""
    if cmd_src and os.path.isfile(cmd_src):
        raw = open(cmd_src, encoding="utf-8").read()
        cmd_body = raw.split("---", 2)[2].lstrip("\n") if raw.startswith("---") else raw
    DESC = ("Run slopbane on a UI, codebase, or copy task: settle direction "
            "first, verify with the deterministic detector and a rendered "
            "check, close with a PASS/FAIL gate report.")

    def render(fmt, src_path, body, desc):
        if fmt == "md-args":
            return open(src_path, encoding="utf-8").read()
        if fmt == "toml":
            b = body.replace("$ARGUMENTS", "{{args}}").replace('"""', "'''")
            return f'description = "{desc}"\nprompt = """\n{b}"""\n'
        if fmt == "md-braces":
            b = body.replace("$ARGUMENTS", "{{args}}")
            return f"---\ndescription: {desc}\n---\n\n{b}"
        if fmt == "prompt-md":
            b = body.replace("$ARGUMENTS", "the task described after this command")
            return f"---\ndescription: {desc}\nagent: 'agent'\n---\n\n{b}"
        if fmt == "pi":
            return (f"---\ndescription: {desc}\nargument-hint: \"[target]\"\n"
                    f"---\n\n{body}")
        b = body.replace("$ARGUMENTS", "the task in this conversation")
        return f"---\ndescription: {desc}\n---\n\n{b}"

    # Main command plus one file per mode, so the slash menu lists
    # /slopbane and /slopbane-<mode> entries side by side.
    cmd_files = [(cmd_src, cmd_body, DESC, SKILL_NAME)]
    if source:
        for m in ["start", "direction", "build", "redesign", "unslop", "code",
                  "copy", "bolder", "quieter", "overdrive", "gate", "lite"]:
            mp = os.path.join(source, "commands", f"{SKILL_NAME}-{m}.md")
            if not os.path.isfile(mp):
                continue
            raw = open(mp, encoding="utf-8").read()
            mb = raw.split("---", 2)[2].lstrip("\n") if raw.startswith("---") else raw
            mdesc = ""
            for ln in raw.splitlines():
                if ln.startswith("description:"):
                    mdesc = ln.split(":", 1)[1].strip().strip('"')
                    break
            cmd_files.append((mp, mb, mdesc or DESC, f"{SKILL_NAME}-{m}"))

    for a in agents:
        spec = COMMANDS.get(a)
        if not spec:
            continue
        proj_rel, glob_rel, fname, fmt = spec
        rel = proj_rel if args.scope == "project" else glob_rel
        ext = fname[len(SKILL_NAME):]  # ".md", ".toml", ".prompt.md"
        for src_path, body, desc, cname in cmd_files:
            cmd_dest = os.path.join(base, rel, cname + ext)
            if args.remove:
                if os.path.isfile(cmd_dest):
                    print(f"{'[dry-run] would remove' if args.dry_run else 'remove'} {cmd_dest}")
                    if not args.dry_run:
                        os.remove(cmd_dest)
                continue
            if not body:
                continue
            if os.path.isfile(cmd_dest) and not args.force:
                print(f"exists, skipping (use --force to replace): {cmd_dest}")
                continue
            print(f"{'[dry-run] would install' if args.dry_run else 'install'} -> {cmd_dest} (/{cname})")
            if not args.dry_run:
                os.makedirs(os.path.dirname(cmd_dest), exist_ok=True)
                open(cmd_dest, "w", encoding="utf-8").write(render(fmt, src_path, body, desc))

    # Mode skills for name-invoked agents (Antigravity lists skills, not
    # command files, so /slopbane-<mode> needs a sibling skill dir per mode).
    MODE_SKILL_AGENTS = {"antigravity"}
    if source and MODE_SKILL_AGENTS & set(agents):
        for rel, covered in sorted(targets.items()):
            if not (MODE_SKILL_AGENTS & set(covered)):
                continue
            for src_path, body, desc, cname in cmd_files[1:]:
                mdir = os.path.join(base, rel, cname)
                mfile = os.path.join(mdir, "SKILL.md")
                if args.remove:
                    if os.path.isdir(mdir):
                        print(f"{'[dry-run] would remove' if args.dry_run else 'remove'} {mdir}")
                        if not args.dry_run:
                            shutil.rmtree(mdir)
                    continue
                if not body:
                    continue
                if os.path.isfile(mfile) and not args.force:
                    print(f"exists, skipping (use --force to replace): {mfile}")
                    continue
                stub = (f"---\nname: {cname}\ndescription: \"{desc}\"\n---\n\n"
                        + body.replace("$ARGUMENTS", "the task in this conversation"))
                print(f"{'[dry-run] would install' if args.dry_run else 'install'} -> {mfile} (/{cname})")
                if not args.dry_run:
                    os.makedirs(mdir, exist_ok=True)
                    open(mfile, "w", encoding="utf-8").write(stub)

    # Antigravity discovery manifest: the App does not always lift
    # sibling mode skills from a bare folder scan (observed: only
    # /slopbane in the slash menu until each mode was registered by
    # hand). Naming every skill in ~/.gemini/config/skills.json is the
    # documented way to force discovery, so one install registers all.
    if args.scope == "global" and "antigravity" in agents:
        names = [cname for _, _, _, cname in cmd_files]
        if len(names) == 1:  # --remove has no source to enumerate modes
            names += [f"{SKILL_NAME}-{m}" for m in
                      ("start", "direction", "build", "redesign", "unslop",
                       "code", "copy", "bolder", "quieter", "overdrive", "gate", "lite")]
        mpath = os.path.join(base, ".gemini", "config", "skills.json")
        data = {}
        if os.path.isfile(mpath):
            try:
                data = json.load(open(mpath, encoding="utf-8"))
            except (ValueError, OSError):
                data = {}
        entries = [e for e in data.get("entries", [])
                   if not (isinstance(e, dict) and e.get("path") == "skills"
                           and set(e.get("include_only", [])) <= set(names))]
        if not args.remove:
            entries.append({"path": "skills", "include_only": names})
        data["entries"] = entries
        print(f"{'[dry-run] would write' if args.dry_run else 'write'} {mpath} "
              f"(antigravity discovery: {len(names)} skills)")
        if not args.dry_run:
            os.makedirs(os.path.dirname(mpath), exist_ok=True)
            with open(mpath, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
                fh.write("\n")

    # Pointer files (project scope only; global installs load by description).
    if args.scope == "project" and not args.no_pointer:
        pointer_files = sorted({AGENTS[a][2] for a in agents})
        for pf in pointer_files:
            path = os.path.join(base, pf)
            existing = ""
            if os.path.isfile(path):
                existing = open(path, encoding="utf-8", errors="replace").read()
            if args.remove:
                if MARKER in existing:
                    print(f"{'[dry-run] would clean pointer from' if args.dry_run else 'clean pointer from'} {path}")
                    if not args.dry_run:
                        kept = [ln for ln in existing.splitlines() if MARKER not in ln and POINTER not in ln]
                        open(path, "w", encoding="utf-8").write("\n".join(kept).rstrip() + "\n")
                continue
            if MARKER in existing:
                print(f"pointer already in {path}")
                continue
            print(f"{'[dry-run] would add pointer to' if args.dry_run else 'add pointer to'} {path}")
            if not args.dry_run:
                with open(path, "a", encoding="utf-8") as fh:
                    fh.write(pointer_block())

    # Collision warnings.
    for a in agents:
        for other in ALSO_READS.get(a, []):
            if other in installed_dirs and AGENTS[a][0] in installed_dirs and other != AGENTS[a][0]:
                print(f"warning: {a} also reads {other}/, and {SKILL_NAME} is now in both folders. "
                      f"Remove the copy you do not need, usually the {AGENTS[a][0]}/ one.")


    # Completeness verification: an install that surfaces only
    # /slopbane is incomplete. Every mode entry and, for Antigravity
    # global, the discovery manifest must be on disk, or exit 1.
    if not args.remove and not args.dry_run:
        names = [cname for _, _, _, cname in cmd_files]
        missing = []
        for rel in installed_dirs:
            if not os.path.isfile(os.path.join(base, rel, SKILL_NAME, "SKILL.md")):
                missing.append(os.path.join(base, rel, SKILL_NAME, "SKILL.md"))
        for a in agents:
            spec = COMMANDS.get(a)
            if spec:
                proj_rel, glob_rel, fname, fmt = spec
                rel = proj_rel if args.scope == "project" else glob_rel
                ext = fname[len(SKILL_NAME):]
                for cname in names:
                    path = os.path.join(base, rel, cname + ext)
                    if not os.path.isfile(path):
                        missing.append(path)
        manifest_note = ""
        if "antigravity" in agents:
            for rel, covered in sorted(targets.items()):
                if "antigravity" not in covered:
                    continue
                for cname in names:
                    path = os.path.join(base, rel, cname, "SKILL.md")
                    if not os.path.isfile(path):
                        missing.append(path)
            if args.scope == "global":
                mpath = os.path.join(base, ".gemini", "config", "skills.json")
                listed = []
                try:
                    listed = [n for e in json.load(open(mpath, encoding="utf-8")).get("entries", [])
                              for n in e.get("include_only", [])]
                except (ValueError, OSError):
                    listed = []
                if sorted(set(names) - set(listed)):
                    missing.append(f"{mpath} (discovery manifest missing: "
                                   f"{', '.join(sorted(set(names) - set(listed)))})")
                else:
                    manifest_note = f", discovery manifest {mpath} lists {len(names)} skills"
        if missing:
            print(f"install verification: FAIL - {len(missing)} missing entr"
                  f"{'y' if len(missing) == 1 else 'ies'}:")
            for path in missing[:20]:
                print(f"  missing: {path}")
            print("re-run with --force to replace an incomplete/manual install")
            return 1
        print(f"install verification: PASS - {len(names)} entries "
              f"({', '.join('/' + n for n in names)}){manifest_note}")

    notes = sorted({AGENTS[a][3] for a in agents if AGENTS[a][3]})
    for n in notes:
        print(f"note: {n}")
    if not args.remove:
        print("done. Start a new agent session so the skill loads.")

    # Smoke verification of the freshly installed copies: a copy that
    # does not run is not an install. Skipped when nothing was freshly
    # installed (already installed; use --force to reinstall and verify)
    # and skipped on --dry-run / --remove.
    if not args.remove and not args.dry_run:
        if not fresh_dirs:
            print("install selftest: SKIP (nothing freshly installed)")
        else:
            failed = []
            for dest in fresh_dirs:
                ok, detail = smoke_check(dest, source)
                print(f"install selftest: {'PASS' if ok else 'FAIL'} - {detail}")
                if not ok:
                    failed.append(dest)
            if failed:
                return 1
        if args.selftest:
            # Full selftest of the installed copy. Slow (minutes); the
            # user asked for it explicitly with --selftest.
            dest = fresh_dirs[0] if fresh_dirs else os.path.join(
                base, sorted(targets)[0], SKILL_NAME)
            st = os.path.join(dest, "scripts", "selftest.py")
            print(f"running full installed selftest (takes minutes): {st}")
            try:
                r = subprocess.run([sys.executable, st],
                                   capture_output=True, text=True)
            except (OSError, subprocess.SubprocessError) as e:
                print(f"install selftest: FAIL - cannot run {st} ({e})")
                return 1
            tail = "\n".join(r.stdout.strip().splitlines()[-3:])
            print(tail)
            print(f"install selftest: {'PASS' if r.returncode == 0 else 'FAIL'} - full selftest on {dest}")
            return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
