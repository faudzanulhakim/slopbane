#!/usr/bin/env python3
"""slopbane MCP server: the gates as native tools for any MCP client.

Exposes the deterministic checks over stdio JSON-RPC (MCP protocol
2024-11-05) so agents call them as tools instead of shelling out.
Each tool shells to the same scripts the CLI uses - one implementation,
two doors. Stdlib only.

Register in an MCP client config:
  { "command": "python3", "args": ["<skill>/scripts/mcp_server.py"] }

Tools: slopbane_detect, slopbane_deep_scan, slopbane_design_gate,
slopbane_reference_analyze, slopbane_data_realism, slopbane_design_check,
slopbane_direction_cards, slopbane_token_export, slopbane_taste_profile.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

TOOLS = [
    ("slopbane_detect", "Run the 157-rule slop detector on a project path. Returns findings and score.",
     {"path": {"type": "string", "description": "project directory or file"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "slopbane.py"), a["path"]]),
    ("slopbane_deep_scan", "Deep vibe scan (tokens/structure/copy/code + optional screenshot audit with centroid detection).",
     {"path": {"type": "string"}, "shot": {"type": "string", "description": "optional PNG screenshot path"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "deep_scan.py"), a["path"]] + (["--shot", a["shot"]] if a.get("shot") else [])),
    ("slopbane_design_gate", "Fail if DESIGN.md lacks reference URLs, Visual traits, Material system, or taken/developed/refused record.",
     {"path": {"type": "string", "description": "project directory"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "design_gate.py"), a["path"]]),
    ("slopbane_reference_analyze", "Measure reference screenshots in .slopbane/refs/: palette, density, token candidates with WCAG+APCA, phash clone distance.",
     {"path": {"type": "string", "description": "project directory"}, "distance": {"type": "string", "description": "optional build screenshot PNG for clone distance"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "reference_analyze.py"), a["path"]] + (["--distance", a["distance"]] if a.get("distance") else [])),
    ("slopbane_data_realism", "Flag placeholder demo data: lorem, placeholder people/emails, round-number clusters in visible copy.",
     {"path": {"type": "string"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "data_realism.py"), a["path"]]),
    ("slopbane_design_check", "Design-rules lint: spacing scale, line-height, heading order, WCAG+APCA contrast pairs.",
     {"path": {"type": "string"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "design_check.py"), a["path"]]),
    ("slopbane_direction_cards", "Validate and render research-derived direction cards from a directions JSON the agent authored after internet reference research. Embeds no visual families. Returns the HTML path.",
     {"directions": {"type": "string", "description": "directions JSON path"}, "out": {"type": "string"}, "project": {"type": "string"}}, ["directions", "out"],
     lambda a: [PY, os.path.join(HERE, "direction_cards.py"), "--directions", a["directions"], "--out", a["out"]] + (["--project", a["project"]] if a.get("project") else [])),
    ("slopbane_token_export", "Export DESIGN.md tokens to CSS vars, W3C JSON, Tailwind, and Figma variables.",
     {"path": {"type": "string", "description": "project directory or DESIGN.md"}}, ["path"],
     lambda a: [PY, os.path.join(HERE, "token_export.py"), a["path"]]),
    ("slopbane_taste_profile", "Show the persistent taste profile: accepted/rejected material families learned from user verdicts.",
     {}, [],
     lambda a: [PY, os.path.join(HERE, "taste_profile.py"), "show"]),
]

TOOL_MAP = {name: (desc, props, req, cmd) for name, desc, props, req, cmd in TOOLS}


def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def handle(req):
    method = req.get("method", "")
    rid = req.get("id")
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "slopbane", "version": "1.5.0"}}})
    elif method == "notifications/initialized":
        pass
    elif method == "ping":
        send({"jsonrpc": "2.0", "id": rid, "result": {}})
    elif method == "tools/list":
        send({"jsonrpc": "2.0", "id": rid, "result": {"tools": [
            {"name": name, "description": desc,
             "inputSchema": {"type": "object", "properties": props, "required": req}}
            for name, desc, props, req, _ in TOOLS]}})
    elif method == "tools/call":
        params = req.get("params", {})
        name, args = params.get("name", ""), params.get("arguments", {}) or {}
        if name not in TOOL_MAP:
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"unknown tool {name}"}})
            return
        _, _, _, cmd_fn = TOOL_MAP[name]
        try:
            r = subprocess.run(cmd_fn(args), capture_output=True, text=True, timeout=300)
            text = (r.stdout + r.stderr).strip() or "(no output)"
            send({"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": text}],
                "isError": r.returncode not in (0, 2)}})
        except Exception as e:
            send({"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"tool failed: {e}"}], "isError": True}})
    elif rid is not None:
        send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}})


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            handle(json.loads(line))
        except Exception as e:
            sys.stderr.write(f"mcp_server: {e}\n")


if __name__ == "__main__":
    main()
