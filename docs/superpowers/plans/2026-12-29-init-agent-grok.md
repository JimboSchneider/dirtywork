# `dirtywork init --agent grok`: plan

**Goal:** someone who uses Grok Build, xAI's coding agent, can name it in `dirtywork init`. Part of issue #259.

**What was checked first:** on 2026-12-29 Grok Build 1.0.122 found the dirtywork skill in `.agents/skills`, the directory that `codex`, `gemini`, `cursor` and `copilot` already write to. It drove real runs in two small test projects. The results are in issue #259.

**Change:** one entry in `AGENT_DIRS`, its test, the help texts and the machine contract. No new function and no second list.

**Website and README:** they say that Grok Build reads the shared directory, and keep `--agent codex` as the command, because 0.15.1 does not know `--agent grok`. The release that contains it adds `--agent grok` to the README, `docs/operating.md` and the orchestrator setup page, after PyPI has the release.

**Not part of this:** the other items of issue #259.

One brief, run by the released dirtywork 0.15.1 with a local model. The result must equal a tested reference byte for byte. The documentation and these records are written afterwards by Claude.

## Brief G1

``````text
Teach `dirtywork init` one more agent name. Grok Build, xAI's coding agent, finds skills in `.agents/skills`, like Codex CLI, Gemini CLI, Cursor and Copilot, so `--agent grok` writes the same file to the same place. The table `AGENT_DIRS` already drives the command, so the change is one entry there, its test, and the texts that list the agents. Keep the code DRY and SOLID: add no new function and no second list.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/contract/__init__.py`, `dirtywork/contract/machine-contract.md`, `tests/test_contract.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1276-1278 at the base; the nearest definition above the change is `_build_parser` (line 1274). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        prog="dirtywork",
        description="Driving it from an agent? `dirtywork init` installs the orchestrator skill (Claude Code by default; --agent for Codex, Gemini CLI, Cursor, Copilot); "
                    "`dirtywork contract` prints the reference.")
`````

NEW:
`````text
        prog="dirtywork",
        description="Driving it from an agent? `dirtywork init` installs the orchestrator skill (Claude Code by default; --agent for Codex, Gemini CLI, Cursor, Copilot, Grok Build); "
                    "`dirtywork contract` prints the reference.")
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1308-1312 at the base; the nearest definition above the change is `_build_parser` (line 1274). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
    contract_p = sub.add_parser("contract", help="print the machine contract (the operator reference) to stdout")
    init_p = sub.add_parser("init", help="install the skill that teaches an orchestrating agent to drive dirtywork (Claude Code by default; --agent for Codex, Gemini CLI, Cursor, Copilot)")
    init_p.add_argument("--agent", choices=AGENTS, default="claude",
                        help="whose skills directory to write: claude -> .claude/skills (default); codex, gemini, cursor, copilot -> .agents/skills")
    init_p.add_argument("--repo", type=Path, default=None,
`````

NEW:
`````text
    contract_p = sub.add_parser("contract", help="print the machine contract (the operator reference) to stdout")
    init_p = sub.add_parser("init", help="install the skill that teaches an orchestrating agent to drive dirtywork (Claude Code by default; --agent for Codex, Gemini CLI, Cursor, Copilot, Grok Build)")
    init_p.add_argument("--agent", choices=AGENTS, default="claude",
                        help="whose skills directory to write: claude -> .claude/skills (default); codex, gemini, cursor, copilot, grok -> .agents/skills")
    init_p.add_argument("--repo", type=Path, default=None,
`````

## PAIR 3
FILE: dirtywork/contract/__init__.py
KIND: edit_file
old is lines 19-23 at the base. OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
# Where each orchestrator discovers skills, verified 2026-08-29 (spec §1.2). The
# file is the same everywhere -- the Agent Skills standard -- only the directory
# differs. Four of the five read `.agents/skills`; the entry per tool is so a
# user names what they run and a tool that moves later is a one-line change.
AGENT_DIRS = {
`````

NEW:
`````text
# Where each orchestrator discovers skills, verified 2026-08-29 (spec §1.2), grok
# on 2026-12-29. The file is the same everywhere -- the Agent Skills standard --
# only the directory differs. All but Claude Code share `.agents/skills`; the entry
# per tool is so a user names what they run and a move later is a one-line change.
AGENT_DIRS = {
`````

## PAIR 4
FILE: dirtywork/contract/__init__.py
KIND: edit_file
old is lines 28-29 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    "copilot": ".agents",
}
`````

NEW:
`````text
    "copilot": ".agents",
    "grok": ".agents",
}
`````

## PAIR 5
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 44-45 at the base. OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
dirtywork contract                          # print this document (the installed version's) to stdout; exit 0
dirtywork init [--agent claude|codex|gemini|cursor|copilot] [--repo <path>] [--no-user] [--force] [--stdout]
`````

NEW:
`````text
dirtywork contract                          # print this document (the installed version's) to stdout; exit 0
dirtywork init [--agent claude|codex|gemini|cursor|copilot|grok] [--repo <path>] [--no-user] [--force] [--stdout]
`````

## PAIR 6
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 352-357 at the base. OLD has 6 lines, NEW has 6 lines.

OLD:
`````text
`~/.claude/skills/dirtywork/SKILL.md` and, with `--repo PATH`,
`<PATH>/.claude/skills/dirtywork/SKILL.md`; `codex`, `gemini`, `cursor` and `copilot` →
`~/.agents/skills/dirtywork/SKILL.md` and `<PATH>/.agents/skills/dirtywork/SKILL.md`. The file is
the same for every agent (the Agent Skills standard); only the directory differs, and the four
non-Claude agents share it — one `init` covers all four. `--no-user` skips the home
copy (`--no-user` without `--repo` is a usage error). The first line after the frontmatter is a
`````

NEW:
`````text
`~/.claude/skills/dirtywork/SKILL.md` and, with `--repo PATH`,
`<PATH>/.claude/skills/dirtywork/SKILL.md`; `codex`, `gemini`, `cursor`, `copilot` and `grok` →
`~/.agents/skills/dirtywork/SKILL.md` and `<PATH>/.agents/skills/dirtywork/SKILL.md`. The file is
the same for every agent (the Agent Skills standard); only the directory differs, and the
non-Claude agents share it — one `init` covers them all. `--no-user` skips the home
copy (`--no-user` without `--repo` is a usage error). The first line after the frontmatter is a
`````

## PAIR 7
FILE: tests/test_contract.py
KIND: edit_file
old is lines 327-328 at the base; the nearest definition above the change is `test_agent_dirs_table` (line 326). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    assert contract.AGENT_DIRS["claude"] == ".claude"
    assert {contract.AGENT_DIRS[a] for a in contract.AGENTS if a != "claude"} == {".agents"}
`````

NEW:
`````text
    assert contract.AGENT_DIRS["claude"] == ".claude"
    assert "grok" in contract.AGENTS
    assert {contract.AGENT_DIRS[a] for a in contract.AGENTS if a != "claude"} == {".agents"}
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_contract.py` (expect `48 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
