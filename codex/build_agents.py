"""Generate Codex custom agents (.codex/agents/*.toml) from the Claude agent briefs.
Run:  python codex/build_agents.py
Install: copy .codex/agents/*.toml to ~/.codex/agents/ (or keep them in the repo for project use).
"""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
out = root / ".codex" / "agents"
out.mkdir(parents=True, exist_ok=True)
READONLY = {"Read", "Grep", "Glob"}

def parse(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n(.*)", text, re.S)
    if not m:
        raise ValueError("no frontmatter")
    fm = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        v = v.strip()
        if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        fm[k.strip()] = v
    return fm, m.group(2).strip()

count = 0
for f in sorted(root.glob("edg-*/agents/*.md")):
    fm, body = parse(f.read_text(encoding="utf-8"))
    tools = {t.strip() for t in fm.get("tools", "").split(",") if t.strip()}
    can_write = bool(tools - READONLY - {"Bash"}) and ("Write" in tools or "Edit" in tools)
    sandbox = "workspace-write" if can_write or "Bash" in tools else "read-only"
    note = ("Codex note: this brief was written for Claude Code. Use the equivalent Codex tools "
            "(shell, file edit, browser, Figma MCP); where it says 'Skill tool' or 'Glob', open the "
            "matching SKILL.md or search the repo / ~/.agents/skills.\n\n")
    name = fm["name"]
    desc = json.dumps(fm["description"], ensure_ascii=False)
    body = (note + body).replace("'''", "' ' '")
    (out / f"{name}.toml").write_text(
        f'name = {json.dumps(name)}\n'
        f'description = {desc}\n'
        f'sandbox_mode = "{sandbox}"\n'
        f"developer_instructions = '''\n{body}\n'''\n",
        encoding="utf-8", newline="\n")
    count += 1
    print(f"{name}: {sandbox}")
print(f"{count} agents -> {out}")
