# EDG Team Skills - instructions for Codex

This repo is one pack with two plugins. The same files work in Claude Code and Codex.

- `edg-work/skills/*/SKILL.md` and `edg-unifyapps/skills/*/SKILL.md` are the skills. Each has `name` and `description` in its frontmatter. Open the SKILL.md whose description matches the task and follow it. Paths inside a skill are relative to that skill folder (shared tools are in `../../shared`).
- `edg-work/agents/*.md` and `edg-unifyapps/agents/*.md` are role briefs (reviewers, testers). They are written for Claude Code subagents. Codex versions are generated in `.codex/agents/*.toml` (`python codex/build_agents.py` rebuilds them; edit the .md, not the .toml). Spawn them by name. Ignore the `tools:` frontmatter line: it lists Claude tool names. Use the equivalent Codex tools (shell, file edit, browser, Figma MCP).
- Where a skill says "Skill tool", open the named skill's SKILL.md instead.
- Plugin install paths differ: in Claude Code skills live under `~/.claude/plugins`; in Codex they live under `~/.agents/skills` (run `codex/install.ps1`) or come from the `edg-skills` Codex marketplace. When a skill says to find `shared/scripts/...` with Glob, search this repo or `~/.agents/skills` instead.

## Rules (same as the Claude pack)
- Internal only. Never share this pack or quote its lessons to a client.
- No passwords, keys, tokens or test accounts in files, chat, documents or the timesheet.
- Client files are built with the leak check and refuse `[[fill-ins]]`.
- Never type into Zoho. Never log personal or freelance work.
