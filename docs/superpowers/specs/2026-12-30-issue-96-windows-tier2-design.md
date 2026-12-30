# Windows, tier 2: send people to WSL2, and make the Windows test job say something (issue #96)

> **Replaced on 2026-12-30 at 13:54 CST:** direct Windows support is dropped, see
> [the new design](2026-12-30-windows-dropped-design.md). What this file describes was built and then
> taken back; it stays as the record.

Date: 2026-12-30. Status: approved by the owner on 2026-12-30.

## Why

CI runs the unit suite on Windows as an advisory job. On 2026-12-30 (run 52804673503, commit `e8e8a03`) it had 703 failures and 2 errors. Nobody can see a new mistake in 705 old ones. And the most important one is not a test problem: `dirtywork run --sandbox none` directly on Windows makes a worktree, a branch and a run folder, and then ends with

    unexpected error: ValueError("worktree root must be absolute: 'C:/...'")

That has been so since 0.14.0, and nothing tells the user what to do instead.

## What the owner decided (2026-12-30)

1. Two safety stops on Windows stay closed. The firewall refuses a Windows path as the worktree root, because its rules do not read Windows paths: with the root merely let in, `rm -rf C:/Users/me` would pass while `rm -rf /etc/x` is refused. And `runs clean` refuses a run when it cannot confirm who owns it.
2. Windows users are told to use WSL2. Nothing else is promised to them.
3. The small fixes are the first real use of `dirtywork batch`.

## Goals

- A Windows user reads "use WSL2" before anything is created.
- The Windows job shows what is behind the two stops, and few enough failures that a new one stands out.
- Linux and macOS behave exactly as before, and their tests check at least what they check today.

Not goals: dirtywork directly on Windows, a green Windows job at any price, or making that job block a merge.

It would be a failure if a safety check became weaker, or if a test were skipped only to lower the number.

## Approaches

| | What | Verdict |
| --- | --- | --- |
| 1 | Keep both stops, say "use WSL2", let the tests reach what they check, fix the small groups | chosen |
| 2 | Teach the firewall Windows paths | a security project of its own, needs a Windows machine; possible later |
| 3 | Only let Windows paths in | opens the hole above |

## What a user sees

All of this applies only directly on Windows. The texts go to stderr, except the line of `runs clean`, which stays on stdout with exit 1. A refused host run prints no JSON any more, like every refusal with exit 2. `Use dirtywork inside WSL2.` is one constant.

| Command | Today | Afterwards |
| --- | --- | --- |
| `run --sandbox none`, `resume` of such a run | leaves a worktree, a branch and a run folder (a resume: a run folder, and the earlier run marked as resumed), then the ValueError, exit 1 | exit 2, nothing created: `error: dirtywork does not run without Docker directly on Windows: its safety rules do not read Windows paths. Use dirtywork inside WSL2.` |
| `run`, `resume` with Docker | no word about Windows | runs as before, after one line: `note: dirtywork does not support running directly on Windows. Use dirtywork inside WSL2.` |
| Docker is not running, the image is missing, the object store is not valid, or `--allow-commit` with Docker | advises `--sandbox none` | advises WSL2 in that place |
| `batch` | `error: dirtywork batch does not run on Windows` | the same, and `Use dirtywork inside WSL2.` |
| `runs clean` | `run.json is not owned by the current user`, which is not known | `cannot confirm on this system who owns run.json, so nothing was removed; --force does not change that` |

**The program asks the firewall, not the operating system.** One helper in `dirtywork/__main__.py`, `_host_rules_read(repo)`, calls `policy_context_for("none", repo)` and answers False on its ValueError. Three places use it. `_preflight` asks it first, before the repository and the model server: a host run is refused, a Docker run gets the note. `_docker_preflight_or_fail` and the `--allow-commit` check ask it which advice to give. A second check of `os.name` could one day disagree with the stop; this one cannot. The path is absolute in every caller, so on Linux and macOS the answer is always yes. The stop itself in `firewall_gate.py` is not touched and stays the last line.

`bench` goes through the same place but keeps stderr to itself: the note shows up only in the `error` of a case that did not start. That is accepted.

## How the tests get past the stops

One fixture in `tests/conftest.py`, active only on Windows. It serves every test except those of the stops themselves:

- `policy_context_for`, as `runner.py` and `__main__.py` know it, gets a stand-in. For a host run it returns the same kind of context with the drive letter taken off the root, so the host rules still apply. It must not return a Docker context: 56 tests would then quietly check the Docker case twice.
- `runs._run_json_owned_by_current_user` answers "is there a run.json" instead of "no".
- A test that starts `bash` gets the bash of Git for Windows. The plain name starts the WSL launcher there, which has no Linux to start. Whether Git's bash works for these tests is not known yet; if not, they are skipped with that reason.

**The stops get tests of their own, on every system,** so that the required Linux jobs protect them. They come in step 1 with the stand-ins, in `tests/test_windows_stops.py`, and each puts the real function back first:

- `policy_context_for("none", PureWindowsPath("C:/a/b"))` raises.
- The same for a network share, `\\srv\share\a`, with `os.path.realpath` replaced by `str`. The first half of the check lets such a path through, only the second half refuses it, and no test covers that today.
- With `os.getuid` taken away, `runs clean --force` exits 1 and asks Docker nothing, and the run folder, the worktree and the branch are still there.

A new file, `tests/platform_helpers.py`, holds once what many files need: write a file with plain line ends, move the home folder (`HOME` and `USERPROFILE`), check permission bits where they exist, read a transcript as UTF-8, and the skip marks with their reasons.

`.gitattributes` keeps line ends plain at checkout, because two tests compare files byte by byte.

## The 705 failures

| Treatment | Failures | What |
| --- | ---: | --- |
| Shared ground (step 1) | 515 | 372 stop at the firewall, 125 at the owner check, 16 start the WSL launcher, 2 need plain line ends |
| Fixed in the test files | about 119 | names Windows cannot hold (up to 53), the wrong home folder (21), line ends, encoding, path separators, permission bits, signals, long command lines, one other message for a refusal that works |
| Skipped, with the reason | about 49 | the path rules for a host run (13), the live diff, the size walk and two shell rules that only a host run uses (21), FIFO files (5), tests about a forbidden name itself (7), one owner test, one test of permission bits only, one symlink rule that Windows does not have |
| Known limits, not fixed | 22 | see below |

For names that Windows cannot hold, the tests use another hostile name there that it accepts and that has to be escaped as well. The expected text is worked out from the name that was used, and stays as it is on Linux and macOS. How many can be replaced is known only after the Windows job.

**Known limits.** These are real mistakes, but only someone who runs dirtywork directly on Windows can meet them. They are listed on issue #96, and their tests are skipped with that reason:

- The file tools of a host run cannot replace a file that dirtywork itself holds open (17). Nobody can meet it once host runs are refused.
- After a Docker run, a symlink that points out of the worktree arrives as a text file and is not reported (2). This one can be met, because Docker runs keep going. No link is made, so nothing leaves the worktree, but the report `docs/security.md` promises is missing. The docs will say so.
- `runs snapshot` drops the executable bit (1), and probably records a symlink as a plain file.
- `bench` and the soak tool leave temporary folders behind (2).

**One test that cannot fail.** Checks inside the callback of `tests/test_cleanup_window.py` are swallowed, on every system. That gets repaired. If Linux then turns red, it is a real find and gets reported before anything else.

## Steps

1. **Ground, one run.** `tests/conftest.py`, `tests/platform_helpers.py` with its tests, the tests of the stops, `.gitattributes`. Then a draft pull request, because a branch gets the Windows job only through one. It shows for the first time what those 515 tests do behind the stops.
2. **The batch.** About 13 briefs from one start commit, four at a time, no file in two briefs. Two change the program: the texts in `__main__.py` and `batch.py`, and the text in `runs.py`. The others change tests only, one group of files each. `runs snapshot`, the file tools and the process code stay as they are. The briefs are written after step 1, because its result decides what is in them.
3. **Windows job again,** compared test by test. It is compared with the run of 2026-12-30 and with the one after step 1. No test may go from passed to failed, and every new skip needs one of the agreed reasons. Seven cases pass today for the wrong reason, because they expect an error and get the wrong one; the plan lists them. If one turns red, that is a find.
4. **At most one more round** for what step 2 brought to light. What is still red after that stays red and is listed on issue #96.
5. **Docs, by Claude:** README, `docs/security.md`, `docs/operating.md`, the machine contract and the skill say WSL2 in the same words, name the two stops and the limits, tell how to clean up by hand on Windows, and give the new number. A ledger with the figures of every run and of the batch.

Every run uses the released 0.16.0 and the local model, with the full suite as its check.

## How we know that it works

- **On Linux and macOS:** the full suite passes, and the number of tests that run there does not fall. For each brief the result is compared with a dry run made beforehand.
- **Each new text** has a test that gives the real code a Windows path or takes `os.getuid` away. A test must not set `os.name` to `nt` and then build paths: Python then makes Windows paths without a word.
- **On Windows** only the job can tell. The worker's container is Linux, and so is the owner's Docker.

## Risks

- **More failures will appear.** A reader's estimate from the code is about 50 in `test_runner` alone; for the 70 tests that go through `main` there is none. Tests that change an existing file will also meet the first known limit, so its 17 will grow. Nobody has seen any of them yet. Step 4 limits the work.
- **Passing on Windows will not mean supported on Windows.** Several hundred tests then pass there for code that the stops keep users from. The docs keep saying "unsupported".
- **The note before every Docker run** can annoy someone for whom it works. It is one line on stderr.

## Not in this work

- `runs clean` says "removed" even when some files could not be deleted, on every system. The fix changes output and exit code on Linux and macOS, so it needs an issue of its own.
- File names with characters outside Western Europe in `runs snapshot`, and very long commands in Docker mode, both directly on Windows: listed on issue #96.
- No change in `dirtywork/firewall/`, `dirtywork/firewall_gate.py`, `dirtywork/sandbox/` or `docker/`.

## Calls made here that the owner may want to change

1. A Docker run directly on Windows gets one line of advice and goes on. It could be refused as well.
2. The known limits stay unfixed, the missing symlink report included. Fixing that one would change `dirtywork/sandbox/export.py`.
3. One follow-up round at most.
