# Security

dirtywork's containment model — what Docker mode locks down, what it doesn't, and what `--sandbox none` gives up — plus the accident-grade guardrails that back it.

## Security & trust

> **Docker mode protects host integrity and host execution, not
> repository-history confidentiality.** The worker can read the *entire*
> parent object store (all branches, other worktrees' objects, unreachable
> objects). Do not run it on a clone whose history holds secrets you would
> not show the worker.

> **Windows: use dirtywork inside WSL2. Directly on Windows it is not
> supported.** Two refusals protect you there, and no flag switches them off:
>
> - **A run without Docker** (`--sandbox none`) and a resume of one are refused
>   before anything is created. The safety rules of such a run do not read
>   Windows paths: they would stop `rm -rf /etc/x` and let `rm -rf C:/Users/me`
>   pass.
> - **`runs clean` removes nothing.** It deletes a run only when the current user
>   owns its `run.json`, and Python has no user ids there to compare.
>   [Cleaning up by hand](operating.md#cleaning-up-by-hand-directly-on-windows)
>   says what to do instead.
>
> A Docker run goes on after one line of advice. Docker mode there is untested,
> and two things are known to be missing:
>
> - A symlink that points out of the worktree arrives as a text file that holds
>   its target. No link is made, so nothing leaves the worktree, but
>   `escaping_symlinks` does not list it.
> - `runs snapshot` drops the executable bit of a file, and probably records a
>   symlink as a plain file.
>
> The unit suite also runs on `windows-latest` in CI, as an **advisory
> (allowed-to-fail) job** that the release gate does not require. It publishes a
> per-file table (`tools/junit_summary.py`), the raw JUnit XML, and the list of
> collected test files that the run never reached. In that job a fixture takes the
> tests past the two refusals, to measure the code behind them; the refusals have
> tests of their own on every system. So a test that passes there does **not** mean
> that dirtywork works directly on Windows.
>
> What is there for Windows, each with a branch next to an unchanged POSIX one:
> `osfs.open_nofollow` replaces `O_NOFOLLOW` (`CreateFileW` with
> `FILE_FLAG_OPEN_REPARSE_POINT`, the attribute read from the handle we hold);
> `procs.run_capped` keeps the process tree in a Job Object that the child joins
> while still suspended; `resume.pid_alive` uses `OpenProcess`, because
> `os.kill(pid, 0)` is a console-wide Ctrl-C there. `0o600` create modes are only
> advisory (a file inherits the ACL of its directory). Still to be tested on a real
> Windows: the `docker` CLI, uid `1000:1000`, `\\?\` and long paths,
> case-insensitivity, `core.symlinks=false`, `core.longpaths`.

**Docker is the default sandbox as of 0.4 — a breaking change from 0.2.**
Every tool call (`read_file`/`write_file`/`append_file`/`edit_file`/`apply_edits`/
`insert_before`/`insert_after`/`list_dir`/`grep`/`bash`) runs inside a
locked-down container: `--network none` by default,
`--read-only` root filesystem, `--cap-drop ALL`, kernel-enforced memory/CPU/
process-count/per-file-size limits, and no host path mounted in except the
parent repository's read-only git object store. The worker image also sets
`DOTNET_EnableWriteXorExecute=0`, disabling one of .NET's own runtime
hardening features (W^X, which keeps a given page either writable or
executable, never both): with it left on, the per-file-size limit above
kills the .NET 8 runtime at startup (it trips `RLIMIT_FSIZE` against its
double-mapping file). That trade is acceptable here because the container
already supplies the isolation W^X would otherwise add on top of — read-only
root filesystem, `--cap-drop ALL`, `no-new-privileges`, and no network — so
giving up in-process W^X does not open a path W^X was the only thing
closing. The worker's tree lives on
a Docker volume, never a bind mount, so host git never touches worker
content — a hostile `.gitattributes` plus a local git filter cannot execute
on the host. The tree reaches your worktree only after the run ends,
through a validated tar export (`dirtywork/sandbox/export.py`): file/dir/
symlink members only, path-escape and `.git`-named-entry checks, count and
byte caps, extraction that never calls `tarfile.extract()`/`extractall()`.
Docker missing or the daemon down is a preflight error (exit 2, with a
hint) — there is no silent fallback to unsandboxed execution. The export
step itself (which computes the diff and extracts the final tree, in a
fresh container) always runs with `--network none`, even when
`--allow-network` was passed for the worker.

**What Docker mode does *not* give you:**

- **Confidentiality of repository history** (see the callout above).
- **A portable disk quota.** Total disk is a best-effort bound: worktree
  size is sampled during commands and a host free-space floor is polled,
  but a burst inside one sampling interval (0.5-5 s) can exceed the limit
  before the container is killed. The exported tree is hard-capped by the
  validator regardless.
- **Git-ignored files in the exported worktree.** Build outputs
  (`node_modules`, `bin`/`obj`, `.venv`) stay inside the container's volume
  and are never exported — only the git-visible tree is. `--keep-volume`
  plus `docker run` against the volume recovers them if you need to.
  Non-Windows.

**`--sandbox none`** is the explicit opt-in to pre-0.4 host-mode behavior:
tools are path-confined to the worktree (symlink-safe realpath checks,
`.git/` write-protected), but `bash` is a general shell gated only by a
best-effort regex denylist and a `HOME` redirected into the worktree. A
determined or prompt-injected model can still read absolute host paths
(`cat /etc/...`). Use it only against models and repositories you would
trust with unconfined shell access on your machine — the same caveat 0.2
carried, unchanged. How the shell rules read a command, and what they do
not read, is listed under [How a command is read](#how-a-command-is-read)
and [What the rules do not read](#what-the-rules-do-not-read).

**Residual exposures (documented, accepted, both modes where relevant):**

- Object-store confidentiality (docker mode) — see the callout above.
- Escaping symlinks (committed in the base tree, or created by the worker)
  are created on the host inside the worktree; dirtywork never follows
  them and lists them in `run_end.escaping_symlinks`. Anything *else* you
  run in that worktree afterward must not follow symlinks blindly.
- Host `git status`/`diff`/`add`/`merge` that *you* run afterward use your
  own git config; a worker-authored `.gitattributes` can trigger a
  configured filter (git-lfs and similar). Review
  `~/.dirtywork/runs/<slug>/diff.patch` instead (the container-computed
  patch — no host git ever touches worker content for that path) or with
  `GIT_CONFIG_GLOBAL=/dev/null`. As of 0.15 no `.gitattributes` can keep a
  file out of dirtywork's own export, hide its content in the patch, or run
  a program there: every git directory it builds the archive and the patch
  with carries an `info/attributes` line that switches `export-ignore`,
  `export-subst`, `diff` and `filter` off, and the export fails if the
  number of files in the archive differs from the number in the tree. The
  warning above is about the host git commands you run afterward. Two
  things follow:
  - The attributes that convert content (`text`, `eol`, `ident`,
    `working-tree-encoding`) still apply, as in every checkout and
    `git add`; without them, files that nobody touched would count as
    changed. So a `.gitattributes` that a worker wrote can make an exported
    file differ from the patch, also a file that is not listed as changed.
    The `.gitattributes` itself is in the patch: review it first.
  - Text or binary is decided from the content alone. A text file that the
    repository marks `-diff` or `binary` is in the patch in full, and a very
    large one can push the patch over `--max-patch-mb`. A file with NUL
    bytes, such as UTF-16, is "Binary files differ" even when the repository
    marks it `diff`, and `git apply` refuses such a patch. The worktree and
    `files_changed` are complete in both cases.
- `dirtywork runs snapshot`'s own commit runs no filter or hook (plumbing
  only, `--no-filters`). But two callers that decide *whether* to snapshot —
  `--branch-from @<slug>`'s dirty check and `runs clean`'s dirty-worktree
  guard — run host `git status` on the exported worktree, where a repo-LOCAL
  clean filter (e.g. `git lfs install --local`) still applies even with
  `GIT_CONFIG_GLOBAL=/dev/null`: the same exposure as running `git status`
  there yourself.
- A malicious target repo's `CLAUDE.md`/`AGENTS.md` (read from the base
  commit via git, not the filesystem — symlinks and oversized files are
  rejected) is injected into the worker's prompt; treat untrusted repos'
  documentation as you would untrusted code.

**Practical guidance:** run dirtywork against models and repositories
you'd trust with the equivalent of a locked-down container on your
machine. Read the transcript and diff before you merge — that review is
still the real gate for *what a run produced*, even though docker mode now
also gates *what a run could do to your host while producing it*.

### The model endpoint

The server at `--base-url` receives the task, whatever repository content
the worker reads (tool results go back to the model), and the API key if
one is set (`OPENAI_API_KEY` or `ANTHROPIC_API_KEY`). It also decides what
the worker does next, inside the sandbox's limits. Point `--base-url` only
at a server you trust.

As of 0.15 the model client refuses HTTP redirects (301, 302, 303, 307 and
308). A model server never needs one, and following one would re-send the
request headers, the API key among them, to whatever address the redirect
names. The request fails with `HTTP <code> redirect from <url> to
<scheme>://<host>[:<port>] refused; set --base-url to the final address`
(a target that cannot be parsed is reported as such). At preflight that is
an exit 2 error; later in a run it ends the run with status `model_error`.
Set `--base-url` to the address the server answers from.

### `--allow-network`

By default the worker container runs with `--network none`.
`--allow-network` (docker mode only) starts it on Docker's default
`bridge` network instead. Commands the worker runs can then reach whatever
that network reaches from your machine, and the worker can send out
anything it can read in the container, including the task and the parent
repository's object store (see the callout at the top). The other
container settings above do not change. The export step still runs with
`--network none`.

### A briefs file from someone else

`dirtywork batch` (new in 0.16.0) reads briefs from a file, and that file may come from
someone else. Read it first: a brief tells a worker what to do in your repository, and its
`verify` command runs in the sandbox. What the file cannot do:

- **Change where your code and your API key go.** `base_url` and `provider` are set on the
  command line only. dirtywork sends the key from the environment to that address.
- **Weaken what protects the machine.** The sandbox, the image, the network and all size
  limits are set on the command line only.
- **Run a command on your computer.** With `--sandbox none` a brief may not set `verify`,
  because that command would run in your own shell without the firewall. `--verify` on the
  command line still works. The worker itself does run on the host in that mode, so do not
  use `--sandbox none` with briefs that you have not read.
- **Read a file outside its own folder.** A `task_file` must be a regular file in the
  folder of the JSON file or below it, links followed, and no part of its path there may
  start with a dot. Its text goes to the model server and into the records.

What it can still do:

- **Read what lies beside it.** So save a briefs file from someone else in a folder of its
  own, not in your home folder or in Downloads.
- **Set the model, its limits and `branch_from`, and in Docker mode `verify`.** A brief's own
  `verify` replaces your `--verify` for that brief, and an empty one removes it.

Text files named on the command line are read as they are, links followed, also those that a
`*` picks up. Look at a folder from someone else before you use `*` on it, and put the folder
in front of it: `briefs/*.md`, never a bare `*`. A file can be named like a flag, for example
`--sandbox=none`, and a bare `*` hands that name to dirtywork as a flag.

### Text from the worker on your terminal

Run records and run-time messages carry text that the worker or the model
server wrote: the task, notes, file names, tool arguments, diffs, error
text. As of 0.15 dirtywork prints that text with these characters spelled
out as visible escapes (`\xNN` up to U+00FF, `\uNNNN` above) instead of
sending them to your terminal:

- the C0 control characters except tab and line feed, and a carriage
  return that is not followed by a line feed; DEL; the C1 controls
  (U+0080 to U+009F);
- the characters that reorder or hide text: U+061C, U+200E, U+200F,
  U+2028 to U+202E (which includes the line and paragraph separators) and
  U+2066 to U+2069;
- half of a character: a surrogate (U+D800 to U+DFFF) without its partner,
  which no UTF-8 output takes.

U+200B to U+200D (zero-width space, non-joiner, joiner) are left alone;
ordinary text in several scripts and in emoji uses them.

This applies to `runs show` (summary, JSON, timeline, diff and Markdown
views) and `runs list`, where a line break inside a one-line value, such as
a summary field, a timeline line or a table cell, is shown as `\n`; to the
messages printed during a run (errors, the preflight model list and
endpoint error, the change-guard note, the nested-repository notice); and
to the text that `runs export` and `runs snapshot` pass on from Docker,
from the export step and from the workspace, and to the lines `runs clean`
and `runs end` print.

`transcript.jsonl` writes DEL, the C1 controls, the reordering
characters and the lone surrogates above as JSON `\uNNNN` escapes (JSON already required escapes
for the C0 controls). The file is still valid JSON and a parser returns the
same strings as before, so `tail -f` on it does not send those characters
to your terminal. All other text, non-ASCII included, is written as it was.

Not covered: the dashboard's live file preview reads `live_changes.json`,
which holds the patch text as the worker wrote it, and dirtywork does not
spell these characters out there. `diff.patch` is the authoritative record
of what the worker changed; `runs show --diff` prints it with the escapes
above.

## Safety model

**Docker mode (default):** the container is the real boundary —
`--network none`, `--read-only` root filesystem, `--cap-drop ALL`,
kernel-enforced memory/CPU/process/per-file-size limits, no host path
mounted in except a read-only bind mount of the parent repository's git
object store. The worktree reaches the host only through the validated
tar export. The worker container's environment carries no
`GIT_DIR`/`GIT_WORK_TREE` (1.0, #61): git inside it is found through the
gitfile `/work/.git` → `/gitdir`; only the short-lived export container, whose
`/work` is mounted read-only, keeps those variables. See "Security & trust" above for what this does and does not
cover.
`bash` in docker mode only enforces the mode-independent policy rules (no
`git push`, `sudo`, piping a download into a shell, or system-control
commands) — the host-filesystem/host-repo rules below don't apply, since
the container has no host filesystem or shared parent repo to escape into.
As of 0.15 that list also holds one bound: a git command with more than 64
options before its subcommand is refused in both modes (`BLOCKED: more
than 64 options before a git subcommand is not allowed`), so the git rules
only ever look past a bounded number of options. A `bash` command longer
than 32,768 characters is rejected at the request stage in both modes,
before any rule runs (reason code `string_too_long`).

**`--sandbox none` (host mode, pre-0.4 behavior):** guardrails block
**accidents, not adversaries** — the post-run review is the real gate:

- All file tools are path-confined to the worktree (symlink-safe realpath
  checks; `.git/` is write-protected against hook injection).
- `bash` runs cwd-pinned in the worktree with a minimal environment (your
  shell's tokens/keys are not inherited) and a regex denylist: `sudo`,
  `git push`, and git commands that would write the parent repo's shared
  state, also when written behind git's global options (`git -C`,
  `git -c`, `--git-dir` and other `--flag` options). That covers `git
  config` except a plain read (`--get*`, `--list`, `-l`, after scope or
  format options), `remote add`/`set-url`/`remove`/`rm`/`rename`,
  `update-ref`, `gc`, `filter-branch`, `reflog expire`/`delete` and
  `worktree add`/`remove`/`prune`/`move`. As of 0.15 it also covers
  `git stash` except a plain `list` or `show`; alias and include keys given
  on the command line (`-c`, `--config-env`); `branch` and `tag` flags that
  delete, move, copy, force, change the upstream or edit the description
  (creating a branch or tag stays allowed); and assignments to `GIT_CONFIG*`
  variables except `GIT_CONFIG_GLOBAL=/dev/null` and
  `GIT_CONFIG_NOSYSTEM=1`, which only switch config off.
  The denylist also covers `rm`/`mv`/`chmod`/`chown` on absolute or `~` paths,
  `cd`/`pushd` escapes (an absolute-path `cd` that lands *inside* the
  worktree is allowed — only paths that leave it are blocked), downloads
  piped to a shell, system-control commands, redirects outside the
  worktree.
- Every refusal is logged to the transcript, so attempted escapes are visible
  at review time. The Worker Action Firewall decides on each call first and
  writes a `firewall_denial` event with a `reason_code`; `runs show` prints
  both. A `guardrail_block` event comes only from the second check, inside the
  tool, for a call the firewall let through.
- `HOME` is the worktree, so a `.gitconfig` committed in the repo would be
  git's global config, and Python would load the user site under that
  `HOME`. As of 0.15 neither is loaded. The worker's `bash` environment
  always sets `PYTHONNOUSERSITE=1`. When the worktree holds a `.gitconfig`
  or `.config/git/config`, it also points `GIT_CONFIG_GLOBAL` at a path that
  does not exist and cannot be created; that needs git 2.32 or newer, and a
  run that relied on such a file (for `user.name`, say) no longer gets it.
  In every other repository git's config works as before, so tests that set
  up their own `HOME` and git config keep working. The repository's own
  `.git/config` and the system's git config still apply, and so do the
  operator's user-site packages, which stay on `PYTHONPATH`.
- File tools refuse to operate on anything that isn't a regular file (FIFOs,
  devices, sockets); host tools, and docker's `append_file`, refuse to write
  through a symlink at the final path component outright, even when its
  target is inside the worktree — docker's `write_file` and transforms
  replace it instead (below), never writing through it either way. As of
  0.10 a write is staged in a sibling temp and promoted with `rename(2)`; a symlink present at
  call time refuses exactly as before, and one that appears in the gap between
  the check and the promote gets **replaced as a link** — `rename(2)` does not
  follow its destination, so nothing is ever written through it. That is a
  robustness change, not a security change: host tool calls are serial, every
  `bash` call SIGKILLs its process group when it returns (docker mode, since
  1.0: every process but the tether is SIGKILLed in place, and the container is
  reset only when that cannot be verified), and the realistic
  adversary here is a confused or prompt-injected model, not a racing process.
  The same delta holds in docker mode, where the promote (`mv -fT --`) replaces
  the path itself: a symlink target is replaced by a regular file rather than
  written through, and a hardlinked target is un-linked (the sibling link
  keeps the old content). A promoted file's inode changes, so ownership and
  extended attributes are the new file's, not the old file's. `write_file`
  content is capped at 5 MB, `list_dir` output at 2000 entries, and the
  assistant's own text is capped at 64 000 chars in the transcript (the
  full text is still sent to the model).
- Worktree growth is sampled after every tool call against
  `--max-worktree-mb`/`--max-worktree-files`; past either, the run ends with
  status `budget_exceeded`.
- Network is allowed (package restores need it); per-command timeout 120s
  default, 600s max.

Plainly: this is **not a sandbox**. The shell rules are a guardrail
against plain accidents. Docker is the boundary. In host mode the review of
the result is the gate, so run it against repos where you'd trust yourself
to review the diff.

### How a command is read

The shell rules are regular expressions. The mode-independent ones apply
in both modes; the rules for the host filesystem and the host repo apply
in host mode only. As of 0.15 the rules no longer look at the command text
once. They look at several readings of the same command and refuse it if
any reading is refused. The command exactly as written is always one of
the readings, so nothing an earlier release refused is allowed now.

The readings are:

- the command as written;
- the same with each line that ends in a backslash joined to the next;
- four readings of the command as bash splits it into words. In all
  four, quotes (single, double, `$'...'` and `$"..."`) and backslash
  escapes are resolved and continuation lines are joined:
  1. bash's own reading: a quote stays open until its closing mark, and
     comments and here-document bodies are left out, because bash does not
     run them as commands;
  2. the same, except that a quote that is still open also ends at a
     newline and at `;`, `&` and `|`, so that one misread quote cannot
     hide everything after it;
  3. bash's quoting again, with nothing left out: comments and
     here-document bodies are read like any other text;
  4. nothing left out, and a quote that is still open ends at every
     newline.

  The last two are a net for the cases where the first two are wrong
  about where a comment or a here-document body starts or ends.

Each reading is also judged with its redirections taken out, so that a
redirection between `git` and its subcommand does not hide the subcommand;
`|&` is read as a pipe. In bash, white space other than space, tab and
newline does not split words, so the readings are also judged with such
characters replaced. The cost is that more text is read, so a few more
harmless commands are refused (see
[Reads that are refused](#reads-that-are-refused)).

### What the rules do not read

The rules read a command the way bash splits it into words, before bash
expands anything. They read nothing that bash expands and nothing that
another program runs. They catch plain accidents; they are not a boundary.
Docker is the boundary, and in host mode the review of the result is the
gate. The rules are also not a complete list of what git can write. They
do not read:

- expansions of every kind, wherever they stand, also inside double
  quotes: variables, command and process substitution, arithmetic, braces,
  tilde and globs;
- anything inside a substitution: its quotes, comments and
  here-documents. A here-document inside `$(...)`, the usual way to write
  a multi-line commit message, can make the first reading lose its place
  when its text holds an unpaired quote mark. The other readings then read
  on from the next separator or line;
- arithmetic: a shift operator is taken for a here-document operator (the
  readings that leave nothing out still read the lines after it);
- the escape sequences inside `$'...'`: the quote is read, its escapes are
  not decoded;
- commands that run other commands: aliases, functions, `eval`, `xargs`, a
  shell or interpreter given a one-liner or a script, and text fed to an
  interpreter through a here-document;
- a third stage between a download and the interpreter, and a wrapper
  with options of its own in front of the interpreter (a one-word wrapper
  is read);
- removing or changing the environment without naming the variable in an
  assignment;
- a path that leaves the worktree only through `..` in the middle of it,
  and an option before the directory of `cd` and `pushd`;
- other programs that write git's files;
- git subcommands the rules do not name;
- settings that reach git through files under the redirected `HOME`
  (only a git config file there is switched off);
- spellings of other shells (the worker shell is bash).

Several of these stacked can still hide a command from every reading.

A complete check would compare the parent repository's config, hooks, refs
and stash before and after a run. dirtywork does not do this today.

The test suite runs seeded commands under the real `bash` on the PATH of
the machine that runs it, and checks that a `git push` or an interpreter
with a pipe on its input that bash really started was refused. The test is
skipped on Windows and where there is no `bash`. Bash versions differ in
places: bash 3.2 drops a backslash that is the very last character of a
command and bash 5.2 keeps it, and the rules read both spellings.

### Reads that are refused

The rules would rather refuse a plain read than miss a write, so as of
0.15 some harmless commands are refused. In both modes:

- text that mentions a protected command next to a redirection, also
  inside quotes or a here-document: `echo 'git >f push'`;
- a download piped into a program whose name starts or ends like an
  interpreter's: `curl -s URL | ssh host cat`;
- a word of more than 1,024 characters right after a download pipe;
- a comment or a here-document body that spells a protected command with
  quotes in it: `echo hi # "su""do"`;
- a `curl` or `wget` line with `2>&1` or an `&` in its URL before a pipe into
  an interpreter, as the same line without them already was, also when the
  pipe stands on a later line: `curl -s URL 2>&1 | python3 -m json.tool`.
  Save the download to a file and read the file.

A protected command named inside quotes, in a commit message or a search
pattern for example, is refused as if it were run: `grep -rn 'git push' docs`.
That is not new in 0.15, but in host mode it now includes `git stash`.

In host mode only:

- `git stash` and `git stash pop`, because all worktrees of a repository share
  one stash. To put a change aside, save it inside the worktree with
  `git diff > work.patch` and bring it back with `git apply work.patch`;
- `git stash list` or `show` in anything but its plain form: with an
  option beyond a short fixed set, with a redirection other than `2>&1`
  or one to `/dev/null`, or with a trailing `&` or comment:
  `git stash list # old ones`;
- `git config` with an option outside a short list before the read flag,
  or `-f` or `--file` with a file name that has characters outside
  letters, digits and `_ . / : @ % + = ~ -`: `git config -f 'my.cfg'
  --get core.x`;
- a `git branch` or `git tag` command with more than 64 argument words,
  or with any word that looks like one of the refused flags, wherever it
  stands: in a message, in a trailing comment, or as a sort key written as
  a separate word (write `--sort=-key`): `git tag -m 'wip: -f' v1`. That
  includes words after the `)` that closes a `$(…)`:
  `make TAG=$(git branch --show-current) -f build.mk`. `git rev-parse
  --abbrev-ref HEAD` is allowed there;
- quoted text in which `>|` stands before `/`, `~` or `..`, which reads like a
  redirect: `sed -i 's|<ROOT>|/app|' index.html` (use another delimiter);
- a here-document or `python3 -c` text with `rm`, `mv`, `chmod` or `chown` and
  a later `'.'.join(…)`, which without its quotes reads like a parent path;
- any command that assigns a `GIT_CONFIG*` variable other than
  `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. A bare
  mention of such a name, as in `grep GIT_CONFIG_GLOBAL README.md`, is
  allowed.
