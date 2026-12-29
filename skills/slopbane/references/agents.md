# Agents: where each coding agent reads this skill

Two install routes exist. Pick one route per agent, never both, or the same skill name lands in two folders one agent reads.

## Route 1: folder install (scripts/install.py)

`python3 install.py` with no flags is the one-shot global install: it auto-detects common agents (Antigravity, Codex, Claude when none are detected), installs all thirteen entries, writes the Antigravity discovery manifest, and verifies completeness, exiting non-zero on anything missing. Explicit form: `python3 scripts/install.py --agent <list|all> --scope project|global` copies the skill folder into the directory each agent reads and writes a one-line pointer into the agent instruction file at project scope. `--dry-run` previews, `--remove` uninstalls, `--force` replaces.

Project scope folders (global scope uses the same folder name under home, exceptions noted):

- Claude Code: `.claude/skills/`, pointer `CLAUDE.md`
- Codex: `.codex/skills/`, pointer `AGENTS.md`. Global documented location is `~/.agents/skills/`, the installer uses that at global scope.
- Antigravity: `.agents/skills/`, pointer `AGENTS.md`. Global is `~/.gemini/config/skills/` for the App/IDE and `~/.gemini/antigravity-cli/skills/` for the CLI; `install.py --scope global` installs to both so `/slopbane` resolves on every surface (skills are slash-invocable by name in Antigravity).
- OpenCode: `.opencode/skills/`, pointer `AGENTS.md`. Global documented is `~/.config/opencode/skills/`.
- Cursor: `.cursor/skills/`, pointer `AGENTS.md`
- Cline: `.cline/skills/`, pointer `AGENTS.md`
- Amp: `.agents/skills/`, pointer `AGENTS.md`. Global documented is `~/.config/agents/skills/`.
- Gemini CLI: `.gemini/skills/`, pointer `GEMINI.md`
- Hermes: `.hermes/skills/`, pointer `AGENTS.md`. Project skills need `hermes skills trust` once in the project.
- GitHub Copilot: `.agents/skills/`, pointer `AGENTS.md`
- Kimi Code: `.agents/skills/`, pointer `AGENTS.md`
- DeepSeek Harness: `.agents/skills/`, pointer `AGENTS.md`
- Muse Code: `.agents/skills/`, pointer `AGENTS.md`. Project skills sit behind a workspace trust prompt on first run.
- Kilo Code: `.kilo/skills/`, pointer `AGENTS.md`. Global is `~/.config/kilo/skills/`.
- Qoder: `.qoder/skills/`, pointer `AGENTS.md`
- Pi: `.pi/skills/`, pointer `AGENTS.md`. Global is `~/.pi/agent/skills/`. Project loads sit behind a trust prompt.
- Qwen Code: `.qwen/skills/`, pointer `QWEN.md`. Global uses the shared `~/.agents/skills/`.

Slash invocation (`/slopbane`): agents with a command-file mechanism get a generated command file at both scopes - Claude Code `.claude/commands/`, OpenCode `.opencode/commands/`, Cursor `.cursor/commands/`, Gemini CLI `.gemini/commands/*.toml`, Qwen Code `.qwen/commands/` (Markdown, `{{args}}`), Copilot `.github/prompts/*.prompt.md` (global `~/.copilot/prompts/`), Kilo `.kilo/commands/`, Qoder `.qoder/commands/`, Pi `.pi/prompts/` (global `~/.pi/agent/prompts/`). Antigravity gets one sibling skill per mode in `~/.gemini/config/skills/`, `~/.gemini/antigravity-cli/skills/` and `~/.agents/skills/`, registered through the discovery manifest `~/.gemini/config/skills.json` on global installs, so all thirteen skills surface from one install. Cline and Kimi expose skills by name and need no file: they take `/slopbane` (Kimi also `/skill:slopbane`), Codex takes `$slopbane` or the `/skills` picker (custom prompts were removed in Codex v0.117), Amp, DeepSeek and Hermes load by description match. Muse chat has no skill slash mechanism; name the skill in words.

Shared folders install once: `.agents/skills/` covers Antigravity, Amp, Copilot, Kimi, DeepSeek, Muse at project scope. Collision warning: OpenCode, Cline, Amp, Copilot and Muse also read `.claude/skills/` beside their own folder, Muse also reads `.codex/skills/`, Hermes, Pi and Qwen also read `.agents/skills/`. The installer names the collision when a selection creates it. Fix by removing the copy that agent does not need.

Skills load at session start. After installing or updating, start a new agent session.

## Route 2: native plugin doors (repo manifests)

This repository ships plugin manifests so agents with plugin systems load the skill straight from the repo, nothing copied:

- Claude Code: `.claude-plugin/plugin.json` plus `marketplace.json`. Install with `/plugin marketplace add <repo>` then `/plugin install slopbane@slopbane`.
- Codex: `.codex-plugin/plugin.json`. Install with `codex plugin marketplace add <repo>` then `codex plugin add slopbane@slopbane`.
- Antigravity: root `plugin.json`. Install with `agy plugin install <repo>`. The plugin lives in `~/.gemini/config/plugins/`.
- Cursor: `.cursor-plugin/plugin.json` plus `marketplace.json`. Add the marketplace, then install from Customize.
- Kimi Code: `.kimi-plugin/plugin.json`. Install with `/plugins install <repo>`.
- Qoder: `.qoder-plugin/plugin.json`. Import the local folder in Settings, Plugins.
- Cline CLI: `.cline-plugin/plugin.js` plus the `cline` field in `package.json`. Install with `cline plugin install <repo>`.
- Oh My Pi: `.omp-plugin/marketplace.json`, resolves the Claude plugin manifest. `omp plugin marketplace add <repo>`, then `omp plugin install slopbane@slopbane`.
- Pi package: `pi` field in `package.json`. Install with `pi install git:<repo>`.
- Muse Code: marketplace flow with `MUSE_EXPERIMENTAL_PLUGINS=1`, `muse plugins marketplace add slopbane <repo>`, `muse plugins install slopbane@slopbane`.
- Shared marketplace: `.agents/plugins/marketplace.json` for agents reading the shared catalog.

Plugin copies update through their own manager, not through install.py. When the route is unknown, say which route you assume before giving update or removal steps.

Manual folder copy and generic skill installers are not a complete route: only `/slopbane` surfaces, mode entries and the discovery manifest never land. Always run `install.py`. No selftest run is needed to install.

## Route 3: single file and chat

`SKILL.md` plus the needed reference files pasted into any chat window works with no packaging. Claude apps accept the skill folder as a zip upload under Customize when code execution is enabled. The detector script needs a shell, so chat-only use loses Gate 3 automation and the report must say `GATE: MANUAL` for that gate.

## Invocation per agent

- Slash-command agents: `/slopbane build <target>`, `/slopbane audit <target>`, `/slopbane redesign <target>`.
- Codex: `$slopbane` or pick it from `/skills`.
- Everywhere else: name the skill and the outcome in plain words. The description is written so loaders find it from UI, code or copy work alone.
