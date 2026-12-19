#!/usr/bin/env python3
"""Probe asset-forge's hook the way the harness runs it.

    python3 plugins/asset-forge/hooks/probes/probe_fixes.py

Every case runs the command that `hooks.json` wires (`${CLAUDE_PLUGIN_ROOT}` filled in, the
payload on stdin, `CLAUDE_PROJECT_DIR` set) against a planted project:

- the guard fires on every real `git commit`/`git push` (`git -C dir commit`, `git -c k=v
  commit`, `FOO=1 git push`, one on its own line) and on nothing that only mentions one
  (`echo`, `--grep`, `grep`, a PR body);
- frontmatter is read the way YAML reads it: a trailing `# comment` is not part of `name:`,
  and an empty `description:` is reported, not counted as present;
- a `${CLAUDE_PLUGIN_ROOT}/...` path that a plugin's skill, agent, command or `hooks.json`
  cites must exist (a moved hook script makes the interpreter exit 2, which vetoes the call);
- the hook runs through `hooks/py`, never a bare `python` (stock macOS has none), and a
  missing script exits 0 instead of 2;
- skill descriptions fit the listing: an entry past 1,536 chars (`when_to_use` included), a
  `description` past 1,024, and a directory whose listing passes 8,000 chars are reported;
- an agent `description` past 400 chars is reported, since the Agent tool lists every one;
- the listing is shared, so a project's `.claude/settings.json` is measured over every plugin it
  enables that a marketplace in the tree holds, with entries named `plugin:name` the way Claude
  Code lists them;
- a plugin is installed on its own, so a skill, agent, command or workflow that names a sibling
  plugin's skill, agent, command or workflow must name that plugin in the same block or declare
  it in `dependencies`;
- a plugin README lists every skill, agent and command the plugin ships and nothing else, each
  agent with the `model:` its frontmatter sets.

Every case not marked (control) fails on the hook it was added against: 0.1.0 for the first
four groups, 0.2.0 for the listing group, 0.3.1 for the enabled-set group, 0.4.1 for the cross-reference group,
0.6.0 for the README group, 0.7.0 for the agent-description group. The controls prove that
a silent result is not just a broken hook; one runs the hook over this repository's real tree.
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
REPO = PLUGIN.parents[1]
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
ENTRY = HOOKS["PreToolUse"][0]["hooks"][0]


def wired() -> str:
    """The shell command the harness runs, with `args` appended if the entry uses exec form."""
    parts = [ENTRY["command"]] + [shlex.quote(a) for a in ENTRY.get("args", [])]
    return " ".join(parts).replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))


def run(root: Path, command: str, wiring: str | None = None) -> tuple[int, str]:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root))
    proc = subprocess.run(wiring or wired(), shell=True, input=json.dumps(payload),
                          capture_output=True, text=True, env=env, cwd=root, timeout=60)
    return proc.returncode, proc.stdout


def guard(root: Path, command: str = "git commit -m x") -> str:
    code, out = run(root, command)
    if code != 0:
        return f"<exit {code}>"
    if not out.strip():
        return ""
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError):
        return f"<unparseable: {out!r}>"


# Trimmed under the 400-char agent cap by #108. Other plugins' agents still run over it, and
# trimming them is a follow-up, so the real-tree control tolerates only that finding.
DEV_AGENTS = ("software-architect", "goal-auditor", "prose-auditor", "github-operator",
              "python-developer")


def real_tree_clean() -> bool:
    lines = [l for l in guard(REPO).splitlines() if l.startswith("  ")]
    return all(" over the 400 agent cap" in l for l in lines)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def skill(root: Path, folder: str, fm: str, body: str = "body\n", base: str = ".claude") -> None:
    write(root / base / "skills" / folder / "SKILL.md", f"---\n{fm}\n---\n{body}")


def commit_detection(tmp: Path) -> dict:
    # One planted defect, so the guard speaks on every commit and silence means "not a commit".
    root = tmp / "detect"
    skill(root, "foo", "name: bar\ndescription: d")
    commits = ["git commit -m x", "git -C . commit -m x", "git -c user.name=x commit -m x",
               "FOO=1 git push", "cd sub && git push", "git add -A\ngit commit -m x",
               "git commit -m \"$(cat <<'EOF'\nfix: it's done\nEOF\n)\""]
    mentions = ["echo 'next: git commit'", "git log --grep 'git push'",
                "grep -rn 'git commit' docs/", "gh api repos/o/r/pulls -f body='then git push'"]
    cases = {f"fires on `{c!r}`" + (" (control)" if c == "git commit -m x" else ""):
             "name: bar" in guard(root, c) for c in commits}
    cases.update({f"silent on `{c!r}`": guard(root, c) == "" for c in mentions})
    cases["silent on `git stash push` (control)"] = guard(root, "git stash push -m x") == ""
    return cases


def frontmatter(tmp: Path) -> dict:
    comment = tmp / "comment"
    skill(comment, "foo", "name: foo  # matches the folder\ndescription: d")
    quoted = tmp / "quoted"
    skill(quoted, "foo", "name: \"foo\"  # quoted\ndescription: d")
    empty = tmp / "empty"
    skill(empty, "foo", "name: foo\ndescription:")
    mismatch = tmp / "mismatch"
    skill(mismatch, "foo", "name: bar # comment\ndescription: d")
    return {
        "`name: foo  # comment` matches folder `foo`": guard(comment) == "",
        "`name: \"foo\"  # comment` matches folder `foo`": guard(quoted) == "",
        "empty `description:` is reported": "description" in guard(empty),
        "real mismatch behind a comment still reported (control)": "name: bar" in guard(mismatch),
    }


def plugin_citations(tmp: Path) -> dict:
    def plugin(name: str) -> Path:
        root = tmp / name
        write(root / ".claude-plugin" / "plugin.json", '{"name": "p", "version": "0.1.0"}')
        write(root / "guides" / "real.md", "x\n")
        return root

    in_skill = plugin("cite-skill")
    skill(in_skill, "foo", "name: foo\ndescription: d",
          "Read `${CLAUDE_PLUGIN_ROOT}/guides/moved.md` first.\n", base=".")
    in_command = plugin("cite-command")
    write(in_command / "commands" / "go.md",
          "---\ndescription: d\n---\nFollow ${CLAUDE_PLUGIN_ROOT}/guides/gone.md.\n")
    in_hooks = plugin("cite-hooks")
    write(in_hooks / "hooks" / "hooks.json", json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "python3",
                                       "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/renamed.py"]}]}]}}))
    skill(in_hooks, "foo", "name: foo\ndescription: d", base=".")
    clean = plugin("cite-clean")
    skill(clean, "foo", "name: foo\ndescription: d",
          "See `${CLAUDE_PLUGIN_ROOT}/guides/real.md` and `${CLAUDE_PLUGIN_ROOT}/hooks/$1.<ext>`.\n",
          base=".")
    return {
        "skill citing a missing plugin file is reported": "guides/moved.md" in guard(in_skill),
        "command citing a missing plugin file is reported": "guides/gone.md" in guard(in_command),
        "hooks.json wiring a missing script is reported": "hooks/renamed.py" in guard(in_hooks),
        "existing citation and a placeholder are silent (control)": guard(clean) == "",
    }


def launcher(tmp: Path) -> dict:
    bare = tmp / "bare"
    bare.mkdir()
    missing = wired().replace("asset_integrity.py", "missing_hook.py")
    code, _ = run(bare, "git commit -m x", missing)
    commands = [h for groups in HOOKS.values() for g in groups for h in g["hooks"]]
    return {
        "every hook runs through hooks/py, none through a bare `python`":
            all(h["command"].startswith('sh "${CLAUDE_PLUGIN_ROOT}/hooks/py" ') and "args" not in h
                for h in commands) and shutil.which("sh") is not None,
        f"a missing hook script exits 0, not 2 (exit {code})": code == 0,
        "project with no assets is silent (control)": guard(bare) == "",
        "this repository's real tree is clean apart from agent descriptions, its enabled sets "
        "included (control)": real_tree_clean(),
        "this repository's dev agents fit the agent description cap": not any(
            f"/{a}.md" in guard(REPO) for a in DEV_AGENTS),
    }


def folded(n: int) -> str:
    """A `>` folded description of exactly n chars, wrapped the way the repo writes them."""
    words = ("x" * 9 + " ") * (n // 10) + "x" * (n % 10)
    lines = [words[i:i + 80].strip() for i in range(0, len(words), 80)]
    text = " ".join(lines)
    text += "x" * (n - len(text))
    return "description: >\n" + "\n".join("  " + text[i:i + 80] for i in range(0, len(text), 80))


def listing(tmp: Path) -> dict:
    over_cap = tmp / "over-cap"
    skill(over_cap, "foo", "name: foo\ndescription: " + "d" * 1600)
    when = tmp / "when-to-use"
    skill(when, "foo", "name: foo\ndescription: " + "d" * 1000 + "\nwhen_to_use: " + "w" * 600)
    over_spec = tmp / "over-spec"
    skill(over_spec, "foo", "name: foo\ndescription: " + "d" * 1100)
    budget = tmp / "budget"
    for i in range(12):
        skill(budget, f"s{i}", f"name: s{i}\ndescription: " + "d" * 700)
    at_limit = tmp / "at-limit"
    skill(at_limit, "foo", "name: foo\n" + folded(1024))
    under = tmp / "under-budget"
    for i in range(10):
        skill(under, f"s{i}", f"name: s{i}\ndescription: " + "d" * 700)
    return {
        "a 1,600-char description is reported against the 1,536 cap": "1,536" in guard(over_cap),
        "when_to_use counts toward the 1,536 cap": "1,601 chars" in guard(when),
        "a 1,100-char description is reported against the spec's 1,024": "1,024" in guard(over_spec),
        "12 skills of 700 chars are reported against the 8,000 budget": "8,000" in guard(budget),
        "a folded description of exactly 1,024 chars is silent (control)": guard(at_limit) == "",
        "10 skills of 700 chars fit the budget (control)": guard(under) == "",
    }


def agent_descriptions(tmp: Path) -> dict:
    """The Agent tool lists every enabled agent's description in every session: one past 400
    chars is reported, in a project's `.claude/agents/` and in a plugin's `agents/` alike."""
    def agent(root: Path, desc: str, base: str = ".claude") -> Path:
        write(root / base / "agents" / "foo.md", f"---\nname: foo\n{desc}\ntools: Read\n---\nbody\n")
        return root
    project = agent(tmp / "agent-over", "description: " + "d" * 500)
    plugin = tmp / "agent-plugin"
    write(plugin / ".claude-plugin" / "plugin.json", '{"name": "p", "version": "0.1.0"}')
    agent(plugin, folded(500), base=".")
    at_cap = agent(tmp / "agent-at-cap", folded(400))
    return {
        "a 500-char agent description is reported against the 400 cap":
            "agents/foo.md `description:` is 500 chars" in guard(project),
        "a plugin agent's folded 500-char description is reported":
            "agents/foo.md `description:` is 500 chars" in guard(plugin),
        "a folded agent description of exactly 400 chars is silent (control)": guard(at_cap) == "",
    }


def enabled_set(tmp: Path) -> dict:
    """A marketplace tree with plugins of 7 skills x 600 chars (~4.3k each, under 8,000 alone)
    and consumer projects that enable a set of them."""
    def market(name: str, plugins: dict[str, int]) -> Path:
        root = tmp / name
        entries = []
        for plugin, n in plugins.items():
            base = root / "plugins" / plugin
            write(base / ".claude-plugin" / "plugin.json", json.dumps({"name": plugin, "version": "1.0.0"}))
            for i in range(n):
                skill(base, f"{plugin}-s{i}", f"name: {plugin}-s{i}\ndescription: " + "d" * 600, base=".")
            entries.append({"name": plugin, "source": f"./plugins/{plugin}"})
        write(root / ".claude-plugin" / "marketplace.json", json.dumps({"name": "mkt", "plugins": entries}))
        return root

    def consumer(root: Path, enabled: dict[str, bool]) -> None:
        write(root / "examples" / "app" / ".claude" / "settings.json",
              json.dumps({"enabledPlugins": {f"{k}@mkt": v for k, v in enabled.items()}}))

    pair = market("set-pair", {"alpha": 7, "beta": 7})
    consumer(pair, {"alpha": True, "beta": True})
    off = market("set-off", {"alpha": 7, "beta": 7})
    consumer(off, {"alpha": True, "beta": False})
    elsewhere = market("set-elsewhere", {"alpha": 7})
    consumer(elsewhere, {"alpha": True, "remote": True})
    # 10 skills x 780 chars: 7,820 by the 0.3.1 count (name + text), 8,059 as Claude Code lists
    # them (`- prefixed-plugin-name:s0: ...`, one per line).
    prefix = tmp / "set-prefix"
    base = prefix / "plugins" / "a-long-plugin-name"
    write(base / ".claude-plugin" / "plugin.json", json.dumps({"name": "a-long-plugin-name"}))
    for i in range(10):
        skill(base, f"s{i}", f"name: s{i}\ndescription: " + "d" * 780, base=".")
    msg = guard(pair)
    return {
        "two plugins that each fit are reported together": "enables 2 plugins" in msg
        and "8,000" in msg,
        "the report gives how many skills lose descriptions": "lose their descriptions" in msg,
        "plugin entries count as `plugin:name` lines": "list 8," in guard(prefix),
        "a disabled plugin is not counted (control)": guard(off) == "",
        "a plugin the tree doesn't hold is skipped (control)": guard(elsewhere) == "",
    }


def cross_refs(tmp: Path) -> dict:
    """A marketplace of plugin `alpha` (skill `alpha-guide`, agent `alpha-agent`, command `ship`,
    workflow `alpha-flow`) and a plugin `beta` that names them. Installed alone, beta's reference
    sends Claude after an asset that isn't there unless it names `alpha` or depends on it."""
    def market(name: str, body: str, where: str = "skill", deps: list | None = None,
               listed: bool = True) -> Path:
        root = tmp / name
        alpha = root / "plugins" / "alpha"
        write(alpha / ".claude-plugin" / "plugin.json", '{"name": "alpha"}')
        skill(alpha, "alpha-guide", "name: alpha-guide\ndescription: d", base=".")
        write(alpha / "agents" / "alpha-agent.md", "---\nname: alpha-agent\ndescription: d\n---\nx\n")
        write(alpha / "commands" / "ship.md", "---\ndescription: d\n---\nx\n")
        write(alpha / "workflows" / "alpha-flow.md", "# alpha-flow\n")
        beta = root / "plugins" / "beta"
        manifest = {"name": "beta"} | ({"dependencies": deps} if deps else {})
        write(beta / ".claude-plugin" / "plugin.json", json.dumps(manifest))
        if where == "skill":
            skill(beta, "beta-skill", "name: beta-skill\ndescription: d", body, base=".")
        else:
            write(beta / where, "---\nname: beta-agent\ndescription: d\n---\n" + body)
        plugins = [{"name": n, "source": f"./plugins/{n}"} for n in ("alpha", "beta")]
        if listed:
            write(root / ".claude-plugin" / "marketplace.json",
                  json.dumps({"name": "mkt", "plugins": plugins}))
        return root

    bare = market("xref-bare", "Then hand off to `alpha-guide`.\n")
    agent = market("xref-agent", "Not for that; use alpha-agent.\n", where="agents/beta-agent.md")
    command = market("xref-command", "File it with `/ship`.\n", where="commands/go.md")
    flow = market("xref-workflow", "1. Then run the `alpha-flow` workflow.\n",
                  where="workflows/beta-flow.md")
    split = market("xref-split", "- alpha's `alpha-guide` for one thing\n- `alpha-agent` for another\n")
    named = market("xref-named", "Hand off to alpha's `alpha-guide`, or\nthe alpha plugin's `/ship`.\n")
    dep = market("xref-dep", "Then hand off to `alpha-guide`.\n", deps=["alpha"])
    prose = market("xref-prose", "We ship it when the guide is done.\n\n```\nalpha-guide\n```\n")
    alone = market("xref-alone", "Then hand off to `alpha-guide`.\n", listed=False)
    return {
        "a skill naming a sibling plugin's skill bare is reported": "`alpha-guide`" in guard(bare),
        "an agent naming a sibling's agent in plain prose is reported": "alpha-agent" in guard(agent),
        "a command naming a sibling's one-word command as code is reported": "`ship`" in guard(command),
        "a workflow naming a sibling's workflow is reported": "`alpha-flow`" in guard(flow),
        "the plugin named on one list item doesn't cover the next": "`alpha-agent`" in guard(split),
        "naming the owning plugin in the same block is silent (control)": guard(named) == "",
        "a declared dependency is silent (control)": guard(dep) == "",
        "a one-word name in prose and names in code fences are silent (control)": guard(prose) == "",
        "a plugin outside any marketplace is silent (control)": guard(alone) == "",
    }


def readmes(tmp: Path) -> dict:
    """A plugin `p` shipping skill `guide`, agent `helper` (`model: sonnet`) and command `go`,
    with a README that lists them. Each case plants one drift between the README and the assets."""
    good = ("# p\n\n## Skills\n\n- `guide` — d\n\n## Agents\n\n"
            "- `p:helper` (model: `sonnet`) — d\n\n## Commands\n\n- `/go` — d\n")

    def plugin(name: str, readme: str | None) -> Path:
        root = tmp / name
        write(root / ".claude-plugin" / "plugin.json", '{"name": "p", "version": "0.1.0"}')
        skill(root, "guide", "name: guide\ndescription: d", base=".")
        write(root / "agents" / "helper.md",
              "---\nname: helper\ndescription: d\nmodel: sonnet\n---\nx\n")
        write(root / "commands" / "go.md", "---\ndescription: d\n---\nx\n")
        if readme is not None:
            write(root / "README.md", readme)
        return root

    wrong_model = plugin("readme-model", good.replace("`sonnet`", "`haiku`"))
    no_model = plugin("readme-no-model", good.replace(" (model: `sonnet`)", ""))
    ghost = plugin("readme-ghost", good.replace("- `guide` — d", "- `guide` — d\n- `old-guide` — d"))
    unlisted = plugin("readme-unlisted", good.replace("- `/go` — d\n", ""))
    prefix = plugin("readme-prefix", good.replace("`p:helper`", "`q:helper`"))
    fenced = plugin("readme-fenced", good + "\n## Agents\n\n```\n- `stale` (model: `opus`)\n```\n")
    nested = plugin("readme-nested", good.replace("## Agents\n\n", "## Agents\n\n### Writers\n\n"))
    return {
        "a README agent model that disagrees with frontmatter is reported":
            "model `haiku`, but its frontmatter sets `model: sonnet`" in guard(wrong_model),
        "a README agent line with no model is reported": "no model" in guard(no_model),
        "a README line for an asset the plugin doesn't ship is reported":
            "`old-guide`, which the plugin doesn't ship" in guard(ghost),
        "a shipped command the README doesn't list is reported":
            "doesn't list command `go`" in guard(unlisted),
        "an agent listed under another plugin's prefix is reported": "`q:helper`" in guard(prefix),
        "a README that matches its assets is silent (control)": guard(plugin("readme-good", good)) == "",
        "a plugin with no README is silent (control)": guard(plugin("readme-none", None)) == "",
        "code fences and `###` subsections don't break the match (control)":
            guard(fenced) == "" and guard(nested) == "",
    }


def main() -> int:
    failed = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for fn in (commit_detection, frontmatter, plugin_citations, launcher, listing,
                   agent_descriptions, enabled_set, cross_refs, readmes):
            for name, ok in fn(tmp).items():
                print(f"{'PASS' if ok else 'FAIL'}  {fn.__name__}: {name}")
                failed += not ok
    print(f"\n{failed} failed" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
