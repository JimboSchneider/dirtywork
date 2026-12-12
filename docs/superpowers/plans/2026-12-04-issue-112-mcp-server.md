# dirtywork MCP server: a local stdio server for the worker — implementation plan

> **For agentic workers:** this plan is executed by the released `dirtywork` with a local worker model, per the repository's dogfood rule. Each worker brief is one task. Claude generates each brief from a dry run on a scratch clone, reviews the produced branch byte for byte, and writes the docs. M1's verbatim briefs are in this plan (added on 2026-12-08 in M1's docs PR, after a stacked dry run at base `6903a10`; amended on 2026-12-09 for Jim's rulings on PR #227, after which the stack was rebuilt, tag `m1-dry-final` = `ec703f4`; amended on 2026-12-10 for Jim's ruling on spec question 39, which changed M1-W5b only: new dry-run commit `51d586a`, tag `m1-dry-r6`). M2 to M7 remain outlines: their verbatim brief text is added to this file in each milestone's own docs PR, after that milestone's dry run (section "Briefs" below says why).

**Goal:** ship `dirtywork mcp`, a stdio MCP server behind an optional `dirtywork[mcp]` extra, so an MCP-capable orchestrator can start, follow, cancel and review local-worker runs with the same contract and receipts as the CLI, without loosening containment.

**Scope:** milestones M1 to M7 (issue #211 to issue #217) of issue #112, tier 2. M0 (issue #210) is this plan and its spec; it changes no code. The compatibility notes, contract text and operator docs are written by Claude, not the worker.

**Spec:** `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`

**Base commit:** `f272abe` (`main`, release 0.14.1), as read on 2026-12-04. `main` moved to `7f9b712` later that day (PR #220 and PR #221: `tests/test_runner.py` and ledgers only). M1's six briefs were dry-run on base `6903a10` (`main` on 2026-12-08, release 0.14.1; see "M1: CLI groundwork"). Every later brief re-pins its own base and counts at its dry run. This plan was amended on 2026-12-08 after the review of PR #223 and a second review round; the line numbers those amendments cite were read at `4b80db6`. It was amended again on 2026-12-09 for Jim's rulings on PR #227 (section "M1: CLI groundwork"); the commits and counts in that section are those of the rebuilt stack.

## Global Constraints

- Python 3.11 floor (`requires-python = ">=3.11"` in `pyproject.toml`); follow each file's existing annotation style.
- The core install stays stdlib-only. `pyproject.toml` has no `dependencies` key today and must not gain one. The SDK appears only under `[project.optional-dependencies]`, and `dirtywork mcp` imports it lazily (spec section 4.7).
- The server only launches the CLI. It never calls the worker loop in-process and adds no second copy of CLI logic (spec section 4.1).
- Nothing but protocol on the server's stdout. Logs go to stderr and a file under `~/.dirtywork/`. Child processes write to files, never to a pipe the server holds.
- Launch arguments only: containment flags (sandbox mode, network, commit permission, image, resource limits, provider, base URL) are launch arguments and never tool inputs. A tool argument named `sandbox` or `base_url` is rejected as unknown.
- Passed explicitly on every launch: the server passes each containment flag explicitly. No child may get a containment setting the server did not choose.
- Resume refusal: `resume` inherits sandbox mode always and commit permission whenever the flag is absent, so `resume_start` refuses a prior run whose recorded sandbox mode differs from the server's, or whose record would resolve commit permission on (any truthy `allow_commit`) when the server has none (spec section 4.6).
- One launch record: every server-started launch has one record under `~/.dirtywork/launches` (spec section 4.5). It is the handle before a slug exists, the capacity reservation, and the home of the child's stdout, stderr, run-info and result files.
- One admission step: the policy checks that read a run record, the count, the reservation and the spawn happen in one step under one machine-wide lock. The shared lock helper takes the lock path and the wait bound as parameters.
- Review findings: a brief that adds a second pending store, takes the count outside the lock, or copies the lock code of `_run_json_lock` instead of sharing it, is a review finding.
- Shared rules live in one function (DRY and SOLID, per the project's standing rule): verdict checks in `record_verdict` in `dirtywork/review.py`; run status through `effective_run_status`; slug validation through `rundir.run_dir_for`; flag mapping derived from the CLI's own flag definitions. A brief that duplicates a rule is a review finding (one stated exception: the resume commit rule, spec section 10, question 24).
- Proposal, pending Jim's acceptance of suggestion s3 (spec sections 4.1 and 7): keep the protocol layer, the launch policy and the process launcher (behind an interface, so tests inject a fake child) separate. "Plain functions, no SDK imports" for the policy is this plan's own addition.
- No worker brief contains a literal tool-call marker; build any such text by concatenation and grep each brief before launch.
- Briefs stay well under the edit-pair ceiling: about 25 pairs is comfortable, about 50 is too many (the issue #139 notes). Every edit block ends on real content, not a blank line.
- The worker writes code and tests. Claude writes `docs/` prose and contract text afterwards.
- Baseline suite count at `7f9b712`, observed on GitHub CI on 2026-12-04: Ubuntu 3,030 passed and 28 skipped; macOS 3,048 passed and 10 skipped. The host count was not run. Each brief records the count at its own dry run.

## Worker setup

- Released dirtywork through `pipx run --spec 'dirtywork==<latest>'`. Check PyPI for the current release at run time; the spec was written against 0.14.1.
- Model `qwen/qwen3.6-35b-a3b` on Bionic 1.2.3 with the Splash 1.7.3 engine, served at `http://localhost:1234/v1`, as in the issue #139 plan. Confirm at run time that the server is up and what it lists.
- Docker sandbox. M1 is stdlib only and uses the usual pytest image, `dirtywork-worker-pytest:0.14` (the image the issue #225 run used; an earlier version of this plan said 0.13). It is the maintained worker image plus `python3-pytest`, per "Derived images" in `docker/README.md`.
- Release for M1: 0.14.1, unless PyPI has a newer one at run time. 0.14.1 lacks the issue #225 path rule (that fix is on `main`, unreleased, and Jim ruled on 2026-12-08 that no release precedes the M1 runs), which is why every M1 brief carries a line telling the worker to use paths relative to the working directory with no leading slash. Reasoning is off for M1: `--reasoning-effort none --max-tokens 16384`.
- **From M2 on**, the verify gate must run SDK tests inside the worker container, which has no network and no `mcp` package. A derived image with the extra installed is a prerequisite, per issue #212. The maintained image has apt `python3` and `python3-venv` but no `python3-pip` in its apt list, so whether pip can run in the build is unknown until M2 builds it (spec section 6). Name and tag of that image: to be fixed in M2.
- Start the sampler first, in the background: `tools/soak_sampler.sh <csv> &` (it blocks in the foreground).

## Run recipe

```
pipx run --spec 'dirtywork==<latest>' dirtywork run "$(cat brief-112-<id>.txt)" \
  --repo /Users/jimschneider/repos/dirtywork \
  [--branch-from @<previous slug>] \
  --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 \
  --reasoning-effort none --max-tokens 16384 \
  --sandbox docker --image <worker image for this milestone> \
  --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

Write each brief's text to `brief-112-<id>.txt` first. Confirm the flag spellings against `dirtywork run --help` for the release in use; the recipe follows the issue #139 plan and has not been re-run for this feature. The `--base-url` line is needed only if the local server is not the default endpoint. For M2 onward the image is the derived image with the extra; for M1 it is `dirtywork-worker-pytest:0.14`. The M1 run commands are written out under "M1: CLI groundwork", section "Run".

## Run order and bases

Dependencies are exactly the issue lines (spec section 5).

| Milestone | Issue | Needs | Base for the worker run |
|-----------|-------|-------|-------------------------|
| M0 | issue #210 | none | docs only (PR #223) |
| M1 | issue #211 | issue #210 | `main` for M1-W1; then M1-W2, M1-W3, M1-W4, M1-W5a and M1-W5b, each with `--branch-from @<previous slug>`, six briefs in one stack, each started after the previous result is reviewed and its verdict recorded (see M1) |
| M2 | issue #212 | issue #211 | `main` after M1 merged |
| M3 | issue #213 | issue #211, issue #212 | `main` after M1 and M2 merged |
| M4 | issue #214 | issue #211, issue #212 | `main` after M1, M2 and the M3 policy briefs (M3-W1, M3-W3) merged; see below |
| M5 | issue #215 | issue #213, issue #214 | `main` after M3 and M4 merged |
| M6 | issue #216 | issue #212, issue #215 | `main` after M2 and M5 merged |
| M7 | issue #217 | issue #211 to issue #216 | `main` after all merged |

Side by side: none by default. Issue #214 depends only on issue #211 and issue #212, but M4-W1 applies the recorded-repo allowlist check, and that code is written in M3-W1 and wired to the server's launch arguments in M3-W3. So M4-W1 runs after those two briefs merge (spec section 10, question 1). M4 does not wait for M3's live run unless Jim says so. Do not run two worker runs at once on one local model server unless free RAM and the other run's state have been checked (a past contention incident produced junk output with a silent `completed`). The server's cap guards against the same thing, which is why spec section 4.5 makes it count launches still in preflight and reserve under a lock. M5 and M6 are sequential (M6 needs M5). Inside M1, the six briefs run as one stack (see M1).

Each PR merges in order after review and a green host suite. Stacked PRs: merge the first, retarget the next to `main`, then the next, per the stacked-PR recipe of the issue #137 notes. Never merge a PR or cut a release without Jim's explicit per-action go-ahead. Before any `--branch-from` run, `git status` must be empty and every asset must be committed.

## Review recipe (per run)

1. Byte comparison: compare the worker's tree on the `dirtywork/<slug>` branch against the dry-run diff for that brief. Any difference is a finding, not noise.
2. Full suite on the host, from the scratch Python 3.12 venv recipe in the project notes: `python3 -m pytest -q -p no:cacheprovider`. Compare with the counts recorded at the dry run. From M2 on, also run the SDK tests with the extra installed in that venv.
3. Mutation spot-check: break one production rule the brief claims to protect (for example, make `record_verdict` skip the timer check, let the launcher pass a `sandbox` argument through, make `resume_start` skip the recorded-sandbox check, or take the cap count outside the admission lock) and confirm the new tests fail; restore it.
4. Ledger row under `docs/superpowers/bench/` (see "Ledger").
5. If the worker fails a resume-with-feedback, fall back to a Claude implementer and say so in the PR.

## Briefs

**Why M2 to M7 have no verbatim brief text yet.** The house plan reproduces each brief verbatim from a dry run. Here that was impossible for M2 to M7, which change code that does not exist until M1 and M2 merge, and line numbers, symbol names and pair counts move with every merge (the issue #139 docs already cite pre-W0b line numbers). So M2 to M7 below are tables of proposed briefs. M1 had its verbatim briefs added on 2026-12-08. Each of the other milestones' own docs PR replaces its outline with verbatim brief text: dry-run on a scratch clone of then-current `main`, generate the brief from the same edit pairs, replay it byte for byte, put line numbers next to anchors. Counts, line numbers and file lists below are proposals marked "unverified" where they are not read from the checkout.

M1's file lists further below come from the dry run at `6903a10`, not from `f272abe`. File names below are real only where they come from the grounding reports at `f272abe`: `dirtywork/__main__.py` (`_execute`, `_write_run_json_start`, `_emit_result`, `_fail_setup`, `_fail_run`, `_add_run_flags`), `dirtywork/review.py` (`effective_run_status`, `review_eligible`, `start_review`, `record_verdict`), `dirtywork/runs.py` (`cmd_list`, `cmd_verdict`), `dirtywork/dashboard_data.py` (`RunStore.review_action`), `dirtywork/rundir.py` (`write_run_json`, `update_run_json`, `run_dir_for`), `dirtywork/resume.py` (`pid_alive`, `resolve_run_dir`), `dirtywork/runner.py` (`Runner.run`), `dirtywork/sandbox/docker.py` (`DockerSandbox`), `dirtywork/contract/machine-contract.md`, `dirtywork/contract/SKILL.md`, `dirtywork/contract/__init__.py` (`render_skill`, `dispatch`). Existing test files for these modules, checked by their import lines at `f272abe`: `tests/test_main.py` (`dirtywork.__main__`), `tests/test_contract.py` (`dirtywork.__main__`, `dirtywork.contract`), `tests/test_review_status.py` (`dirtywork.review`), `tests/test_review_timer.py` and `tests/test_runs.py` (`dirtywork.runs`, `dirtywork.rundir`), `tests/test_dashboard.py` (`RunStore`), `tests/test_rundir.py`, `tests/test_resume.py`, `tests/test_runner.py`, `tests/test_docker_sandbox.py` (`DockerSandbox`). Brief ids: M1 uses W1 to W4, W5a and W5b in dependency order; M2 starts at W0 for infrastructure. "New" means the file does not exist at `f272abe`.

### M1: CLI groundwork (issue #211)

M1 gives anything outside the run process (the MCP server, the dashboard, a script) a stable way to learn a run's identity, get its final result, cancel it, and apply the same review rules as the CLI. It is stdlib only. The authority on its scope and acceptance is the body of issue #211 as Jim updated it on 2026-12-09 (he first rewrote it on 2026-12-08). His rulings of 2026-12-08 are recorded in spec section 10.

Three kinds of statement are kept apart in this section. A ruling by Jim carries its date (2026-12-08 or 2026-12-09). A choice of the dry run carries its spec D-number (D17 to D54) and says whether Jim accepted it. What is unknown or not verified says so and names the step that settles it.

Jim ruled on PR #227, the M1 docs PR, on 2026-12-09: "Yes, after two amendments to PR #227". About the other documented choices he said: "The remaining documented choices can stand", naming D17 (display the shared reader's status and activity; never rewrite stored status), D18 to D24 (accept the signal semantics and the longer cancellation wait through setup), D25 and D26 (shared refusal messages and six worker runs) and D27 (accept the pre-handler limitation; the measured timing is an observation, not a guaranteed boundary). Issue #211 as he updated it says that D17, D18 to D26 and "the other documented implementation choices" stand subject to the two changes below. So spec D17 to D54 stand, except D28 and D31. The choices below are accepted by Jim on 2026-12-09; none is an open proposal any more, and D17 needs no further confirmation.

The two amendments he ordered, both ruled on 2026-12-09:

- D28, fixed now, in M1-W5b: "Guard both stderr writes before `run.json`, and test that failed writes still produce the run record and result." Until then D28 was a known gap (a hung-up terminal could leave the worktree with no `run.json` and no result file); its content changed on 2026-12-09 and the gap is closed in M1-W5b.
- D31, overridden, in M1-W1: "`record_verdict` must itself reject values outside `accept|reject|cleanup`. Add a direct-helper test; caller whitelists shouldn't define the shared rule." Until then D31 said `record_verdict` does not check the value; its content changed on 2026-12-09.

Choices that departed from the letter of a ruling of 2026-12-08 or of issue #211 as it stood that day, accepted by Jim on 2026-12-09:

- D17: `runs list` prints the status the shared reader returns, so a record that says `running` whose transcript holds a complete end lists as that end status with activity `ended`, and a record with no status lists `unknown` (the ruling of 2026-12-08 says "keep `status` as stored"; Jim on 2026-12-09: show the reader's status and activity, never rewrite the stored status).
- D18: a SIGTERM or SIGHUP is held from the moment the slug exists until the sandbox has started, not only until `run.json` is written; a cancel waits for what runs in that window.
- D19: an error that ends the held window keeps its own outcome: a sandbox that fails to start ends `sandbox_error` and the run's own worktree and branch are removed, and any other error ends `model_error`; the held signal is dropped (the ruling says `interrupted` with the worktree preserved).
- D20: a preflight refusal while a signal is held still exits 2, and when the run directory cannot be created the run's own worktree and branch are removed.
- D21: Ctrl-C after `run.json` exists also ends the run `interrupted`, and before the sandbox has started it removes the worktree and branch the run owns (issue #211 of 2026-12-08 named only SIGTERM and SIGHUP; the issue of 2026-12-09 includes it).
- D22: a signal that arrives while the run is already ending does not change the run's result.
- D23 and D24: a cancel before a slug still writes the result file (`{"exit_code": 143, "stdout": ""}`), and a cancel during a `--branch-from @<slug>` snapshot waits for the snapshot, whose commit stays.
- D25: the dashboard's 409 refusal texts change: the shared rule supplies them (status codes and what is written do not change).
- D26: M1-W5 is two briefs (M1-W5a and M1-W5b), six worker runs in all, not five.
- D27: a signal in the first moments of the process, before `main` installs the handlers, ends the process by the signal with no result file. Jim accepted it as a pre-handler limitation; the measured timing (20 to 50 ms, once) is an observation and not a bound. See "Known gaps and what was not verified" below.

Choices the 2026-12-08 rulings did not cover, which stand under the wording of issue #211 of 2026-12-09 ("the other documented implementation choices"): a second `runs note` replaces the first (D35); a SIGHUP before a slug exits 129 (D48; issue #211 names 129 since 2026-12-09); the result file has exactly the keys `exit_code` and `stdout` (D42); the human list has a column `ACTIVITY_STATE` after `STATUS` (D29). Where the dry run found something unknown or not verified, the dry-run record below says so and names the step that settles it.

Deferred to M3 by the defaults Jim accepted, so in no M1 brief: the pid-reuse guard (question 7), the resume pin (question 17), launch-directory retention (question 20), counting shell-started runs (question 21), the result-file path in `run.json` (question 23) and the shared resume rule (question 24).

#### Preconditions

- The main checkout `/Users/jimschneider/repos/dirtywork` is fast-forwarded to the commit that holds this plan's M1 briefs, and `git status` is empty.
- The model `qwen/qwen3.6-35b-a3b` is loaded on Bionic, served at `http://localhost:1234/v1`, and no other run or sweep is in progress.
- The image `dirtywork-worker-pytest:0.14` exists (`docker image ls dirtywork-worker-pytest`).
- PyPI latest was 0.14.1 when the dry run was recorded (2026-12-08). Check it before running; if a newer release exists, use it, say so in the ledger, and check whether it carries the issue #225 path rule (0.14.1 does not).
- Never merge a PR or cut a release without Jim's explicit per-action go-ahead. Jim ruled on 2026-12-08 that no release precedes the M1 worker runs. On 2026-12-09 he ruled to merge PR #227 once its checks are green on the revised head and then to start M1-W1, and to continue through the six runs in order; that does not cover merging any code PR or cutting a release.
- PR #227 is merged before M1-W1 starts (ruled 2026-12-09), with its checks green on the revised head.
- Each worker result is reviewed and its verdict recorded (`pipx run --spec 'dirtywork==0.14.1' dirtywork runs review-start <slug>`, then `pipx run --spec 'dirtywork==0.14.1' dirtywork runs verdict <slug> accept|reject|cleanup`) before the next run starts (ruled 2026-12-09). For M1-W5b the real-Docker SIGHUP check comes before the verdict (see "Brief M1-W5b" and "Review").
- Before each stacked run (every brief after M1-W1), the previous run's worktree holds only that run's reviewed change. `--branch-from @<slug>` snapshots the previous run's worktree (as read in `_resolve_branch_from`, `dirtywork/__main__.py`), committing everything in it as a `wip:` commit on that run's branch, so undo the mutation spot-check and remove stray files first. The main checkout is not what is snapshotted; the brief files and the sampler CSV may sit untracked in it.

#### Dry run

Done on 2026-12-08 in a scratch clone at `/private/tmp/claude-501/s/578456875615/scratchpad/m1/dry` (branch `m1-dry`, tag `m1-dry-final`, never pushed), on base `6903a10` (`main`, release 0.14.1). Six stacked commits, one per brief. M1-W5 of the first outline became two briefs because as one brief it measured about 26 edit pairs plus about 900 lines of new test files. If the scratch files are gone, rebuild each state by replaying the brief on a clean export of its parent.

The stack was rebuilt on 2026-12-09 for the two amendments Jim ordered (D31 in M1-W1, D28 in M1-W5b; see the opening of this section). Only M1-W1 and M1-W5b changed content; M1-W2 to M1-W5a were re-applied on the new M1-W1, with two append conflicts (in `tests/test_dashboard.py` and `tests/test_review_status.py`, both in M1-W2) resolved by keeping both sides. The tag `m1-dry-final` now names `ec703f4` (M1-W5b alone moved again on 2026-12-10, see "Amendment of 2026-12-10" below); on 2026-12-08 it named `c53a82d`. The tree of `ec703f4` differs from the old one (`c53a82d`) only by the two amendments: 6 files, 173 insertions, 16 deletions. All six briefs were regenerated on 2026-12-09 (every VERIFY count moved) and all six replay byte-identical to their commit; the embed script reports all six embedded blocks identical to the brief files. Every brief has the relative-path line exactly once and no tool-call marker.

Amendment of 2026-12-10 (spec question 39). On 2026-12-10 Jim ruled, in these words and nothing more: "Accept the tolerant-stderr proposal for question 39". The design is recorded as D55 in the spec: `main()` puts one stderr in place for the whole of `run` and `resume`, and that stderr ignores a failed write. This amendment was made on 2026-12-10, and the first worker runs (M1-W1 onward) had already started from `b5ec502` with unchanged briefs: only M1-W5b changed. Its dry-run commit is now `51d586a` on `6b38c25` (branch `m1-dry-q39`, tag `m1-dry-r6`, same subject as before). `ec703f4` is still named by the branch `m1-dry` and the tags `m1-dry-final` and `m1-dry-r5`, and no commit of M1-W1 to M1-W5a moved: their briefs regenerate byte-identical (the brief, head text, verify text and pairs file of each of the five, 20 of 20 files equal by `cmp`), and the five brief files equal the embedded blocks. The M1-W5b brief was regenerated and replays byte-identical to `51d586a` (16 edit pairs and 4 new files, on a clean export of `6b38c25`; the replayed tree is `727b0bb166be08f69010304eeed20085c17995d8`, the tree of `51d586a`). `dirtywork/` in `51d586a` is byte-identical to the prototype `bd4e5d1`, the revision the second review ran on (a first review ran on an earlier revision, `5b96a99`, whose `dirtywork/` differs by one comment); the one other difference from that prototype is one test that pins the wrapper's attribute pass-through, a dry-run choice and not Jim's. M1-W5b's counts were measured again on 2026-12-10 on fresh clones (host: macOS 27.2.1, Python 3.12.11, pytest 9.2.0; container: `dirtywork-worker-pytest:0.14`, `--network none`), by a small script that calls the same measuring functions as the first measurement; they are in the table above. The new test file adds 13 collected cases (`pytest --collect-only` on `tests/test_signals_stderr.py` printed "13 tests collected"), which is the difference of 13 from the old row in the full suite and in the touched files. The brief grew by 6,976 bytes and one pair. Whether the worker reproduces a brief of 67,334 bytes is not verified, and the Python and pytest versions inside the worker image today are not verified either.

Baseline at `6903a10`, unchanged when measured again on 2026-12-09: host (macOS, Python 3.12.11, pytest 9.2.0) `3051 passed, 9 skipped, 38 deselected`; worker container (`dirtywork-worker-pytest:0.14`, Linux, Python 3.11.2, `--network none`) `3031 passed, 29 skipped, 38 deselected`.

Each state was measured on 2026-12-09 on its own fresh clone of that commit: full suite on the host and in the container, then the brief's touched test files in both, then "red", which is the brief's test files run on its parent's production code on the host. In the table "pairs" is edit pairs plus new files, and "touched files" is the touched test files in the container. The M1-W5b row was measured again on 2026-12-10 (see "Amendment of 2026-12-10"); its red result is 62 failed and 6 passed on the host and the same in the container (its four test files on the production code of M1-W5a). At `ec703f4` the row was 19 (16 + 3), 60358 bytes, 3222 and 3202 passed, 55 passed touched and 50 failed, 5 passed red on the host (no container red was recorded then).

| Brief | Dry-run commit | Parent | Pairs | Bytes | Host full suite | Container full suite | Touched files | Red on the parent |
|-------|----------------|--------|-------|------:|-----------------|----------------------|---------------|-------------------|
| M1-W1 | `f8dcb4b` | `6903a10` | 17 (17 + 0) | 32763 | 3109 passed, 9 skipped, 38 deselected | 3089 passed, 29 skipped, 38 deselected | 261 passed | 1 error |
| M1-W2 | `04fb2c6` | `f8dcb4b` | 10 (10 + 0) | 12911 | 3124 passed, 9 skipped, 38 deselected | 3104 passed, 29 skipped, 38 deselected | 265 passed | 15 failed, 250 passed |
| M1-W3 | `8ddcbb3` | `04fb2c6` | 8 (7 + 1) | 14554 | 3131 passed, 9 skipped, 38 deselected | 3111 passed, 29 skipped, 38 deselected | 34 passed | 7 failed, 27 passed |
| M1-W4 | `c9f4477` | `8ddcbb3` | 4 (3 + 1) | 16515 | 3148 passed, 9 skipped, 38 deselected | 3128 passed, 29 skipped, 38 deselected | 17 passed | 16 failed, 1 passed |
| M1-W5a | `6b38c25` | `c9f4477` | 4 (2 + 2) | 22045 | 3167 passed, 9 skipped, 38 deselected | 3147 passed, 29 skipped, 38 deselected | 42 passed, 2 skipped | 1 error |
| M1-W5b | `51d586a` | `6b38c25` | 20 (16 + 4) | 67334 | 3235 passed, 9 skipped, 38 deselected | 3215 passed, 29 skipped, 38 deselected | 68 passed | 62 failed, 6 passed |

M1-W1's red result is one collection error: `tests/test_review_status.py` reads `review.VERDICTS` at import, and the parent lacks it, so pytest stops before running a test (the amendment D31 added that constant; on 2026-12-08 the red result was a count of failures). Run again by hand with `--continue-on-collection-errors` on the same tree (the four touched test files on `6903a10` production code, host), it gives `14 failed, 198 passed, 1 error`. M1-W5a's red result is also one collection error: `tests/test_cancel.py` cannot be imported because `dirtywork.cancel` does not exist on the parent. The whole change `6903a10..51d586a` touches 21 files, 2,720 insertions and 120 deletions (20 files, 2,589 and 125 at `ec703f4`; 2,424 and 117 at `c53a82d`); none is a doc. Test file sizes at `51d586a`: `tests/test_signals.py` 13,582 bytes, `tests/test_signals_start.py` 14,544, `tests/test_signals_loop.py` 14,964, `tests/test_signals_stderr.py` 5,367; all under 15,000, and `tests/test_signals_loop.py` has 36 bytes to spare. M1-W5b is now 67,334 bytes, about 2.5 times the largest brief the worker has reproduced byte-identical (26,726 bytes, issue #139 W1); M1-W1 at 32,763 bytes is now above that figure too.

How the briefs were made: each brief was generated from its commit's diff by a generator and replayed onto a fresh export of its parent by a replay script (both in the scratchpad, not in the repository). All six replays were byte-identical to the dry-run commit, on 2026-12-08 and again after the rebuild of 2026-12-09. The generator asserts that each OLD block occurs exactly once in the file at the base and at its turn, that no block starts or ends on a blank line, and that no block holds a five-backtick fence or a tool-call marker. Neighbouring hunks of one file separated by at most 8 unchanged lines are folded into one pair. The generator and the replay were first checked on two merged changes (`f272abe`, PR #219, and `4586a61`, PR #205); both replayed byte-identical. Every brief carries one line that says to use paths relative to the working directory with no leading slash, exactly once (it reads "Use paths relative to the working directory, with no leading slash", followed by an example).

Result-file validation, which Jim asked for on 2026-12-08: 13 real `python -m dirtywork run|resume` processes in host mode against a stub model server, then 35 more in Docker mode during the live checks. In every one that wrote a file, the file is one JSON object with exactly the keys `exit_code` and `stdout`; `stdout` encoded equals the bytes the process wrote to fd 1; `exit_code` equals the process exit status; a watcher polling the path never read a partial file. The cases were: completed (exit 0); failed with HTTP 500 from the model (exit 1, `model_error`); `--max-turns` reached (exit 1, `max_turns`); SIGTERM while blocked on the model (exit 1, `interrupted`); SIGTERM the moment the run-info file appears (exit 1, `interrupted`); a preflight exit 2 inside `main` (`{"exit_code": 2, "stdout": ""}`); an argparse error (exit 2, no file, by design); SIGTERM before a slug (exit 143, `{"exit_code": 143, "stdout": ""}`); resume with feedback; resume refused in preflight (exit 2, file with code 2). In the same runs the run-info file held the six fields `slug`, `run_dir`, `transcript`, `worktree`, `branch`, `host_pid`, `host_pid` equalled the child's pid, and the file was present when the first chat request reached the stub. These runs were made on 2026-12-08, on the stack before the amendments; production code has changed since in `dirtywork/review.py` and `dirtywork/dashboard_data.py` (D31) and in `dirtywork/__main__.py`: the stderr lines (D28, 2026-12-09) and, since 2026-12-10 (D55), the new `_TolerantStream`, `_StdoutTee` rewritten as its subclass (its `flush` now ignores `OSError` and `ValueError` as well) and the `redirect_stderr` line in `main()`. The result-file validation was not re-run on `51d586a`; the review of the prototype `bd4e5d1` ran host-mode real processes with and without `--result-file`. One qualification found on 2026-12-09: when stderr cannot be written (a hung-up terminal), the process exit status is 120 whatever `main` returned, while the result file holds the real code, so "`exit_code` equals the process exit status" holds only while stderr can be written.

Live check against a real Docker daemon (Docker 29.7.2, image `dirtywork-worker-pytest:0.14`, stub model server, no model loaded): SIGTERM the moment the run-info file appears and SIGTERM while blocked on the model, twice each, ended `interrupted` with the host worktree filled and clean, no container or volume left, about 1.7 s and about 1.06 s from signal to exit, and resume allowed; SIGTERM before a slug, twice, exited 143 with nothing created (0.008 s); variants (during the prep container, with the tether alive and the container `Created`, after the gate opened, after the worker wrote a file, and to the whole process group) ended `interrupted` with nothing left in Docker, except that a SIGTERM to the whole group during sandbox start ended `sandbox_error` with the worktree and branch removed, nothing left in Docker. The host-mode validation above and the first live check ran before the last fix round of 2026-12-08; the three cases re-checked at the final code (Ctrl-C during sandbox start, SIGTERM in the held window, SIGTERM blocked on the model) ran on production code identical to the tag of that day, `c53a82d`. SIGHUP was not sent in that check; the check of 2026-12-09, described below, covers it.

Changes made after the first review of the stack, each in the final commits:

1. A signal held while the held window ends in an error does not turn the error into `interrupted`. The error keeps its base outcome; for a sandbox that fails to start that is `sandbox_error` with the owned worktree and branch removed. Reason: in Docker mode the worktree is created with `--no-checkout`, and "interrupted with the worktree kept" would leave an empty shell that `resume` accepts. A Ctrl-C during Docker sandbox start was first seen to leave exactly that shell, and a real resume showed the worker every tracked file deleted.
2. A run interrupted by Ctrl-C after `run.json` exists but before its sandbox started ends `interrupted` and removes the worktree and branch it owns (a resume's worktree is left alone). After the fix two re-checks showed `interrupted`, worktree and branch gone, and a real `dirtywork resume` exiting 2 with "worktree ... is missing; nothing to resume".
3. `_fail_run` and `_fail_setup` record the outcome in `run.json` first, then write the stderr line to a stderr that ignores `OSError` and `ValueError`: since 2026-12-10 one tolerant stderr installed in `main()` (D55), and from 2026-12-09 to 2026-12-10 a per-call helper (D28). Reading the final code narrowed the claim: the two stderr lines printed just before `run.json` is written were first left unguarded; Jim ordered them guarded on 2026-12-09 and M1-W5b now does (D28, see "Amendments of 2026-12-09" below).
4. The signal tests are four files (three until 2026-12-10), so that no new file is above 15 KB.
5. Review-history comments were removed from the test files.

How the stack was reviewed: three code readers, one architect and four critics produced 25 design findings (24 applied, 1 in part); each brief then had one implementer, one independent reviewer with mutation probes, one fixer and a second review. No blocker in any brief; one major (M1-W4: with `--result-file`, a process started with stdout closed crashed in the tee; fixed). The whole stack then had an acceptance audit sentence by sentence, a platform and brief-fit audit, and the result-file validation above. These are reports of the dry run's agents and probes; the tag was re-read afterwards, and 43 one-edit mutation runs and 21 probes were made on scratch clones of the tag of 2026-12-08, `c53a82d` (macOS host, Python 3.12.11).

Amendments of 2026-12-09 (Jim's rulings on PR #227).

- D31, in M1-W1 (commit `f8dcb4b`, ruled 2026-12-09). `dirtywork/review.py` gains one constant `VERDICTS = ("accept", "reject", "cleanup")`, and the first statement of `record_verdict` is `if verdict not in VERDICTS: raise ValueError("Verdict must be one of accept, reject or cleanup.")`, before the reviewable and existing-verdict checks. The function works on a copy and never changes its input. `dirtywork/dashboard_data.py` uses `VERDICTS` in the two places that spelled the three values (the timeline and the run row). Left as they were: the argparse `choices` of `runs verdict` in `dirtywork/__main__.py` (not a file of M1-W1; a parity test ties it to `VERDICTS`), the dashboard's action whitelist `("start", "accept", "reject")` and the two-value `("accept", "reject")` sets. Tests added: `test_record_verdict_rejects_an_unsupported_value_itself` in `tests/test_review_status.py` (7 bad values times 3 run states, 21 cases; the `ValueError` and its message; the input equals its deep copy), `test_record_verdict_records_every_supported_value`, `test_runs_verdict_parser_choices_are_the_shared_verdicts`, and `test_only_a_shared_verdict_reaches_the_row_and_the_timeline` in `tests/test_dashboard.py` (4 cases). If the error ever reached a caller, `cmd_verdict` in `dirtywork/runs.py` already catches `ValueError`, prints `error: ...` and returns 2, and `RunStore.review_action` re-raises it as the `RuntimeError` of every other refusal (HTTP 409); neither is reachable through argparse or the dashboard's whitelist, so no caller-side handling was added. Review: one implementer, one independent reviewer, one fix round (2 minor findings applied), a second review with no findings; 23 of 23 one-edit mutants killed.
- D28, in M1-W5b (commit `ec703f4`, ruled 2026-12-09). Amended on 2026-12-10: the mechanism described in this entry, three per-call helpers, was replaced by one tolerant stderr for `run` and `resume` (D55, commit `51d586a`); the requirement Jim ruled on 2026-12-09 is met by D55, and the rest of this entry is the history of `ec703f4`. `dirtywork/__main__.py` gained one helper `_if_stderr_is_there(write, *args)`, the only place that ignores a failed stderr write; it ignores `OSError` and `ValueError` (a closed stream). `_note(text)` prints one line to stderr and `_err_if_stderr_is_there(msg)` goes through the helper; `_err` is unchanged. Every stderr write between the moment a run's worktree exists and the `try` in `_execute` is guarded: the `transcript:` and `worktree:` announcements, the task-size advisory line, the `error:` line of a run-directory failure, and the `error:` line of the refusal clause in `_run_or_resume` (that line also serves every refusal before a slug, so those are guarded too). The reviewer's own sweep found no other stderr write in the window. Side effect: a refusal before a slug with a dead stderr now returns 2 and writes the result file (`{"exit_code": 2, "stdout": ""}`), where the previous dry-run commit raised out of `main` with no file. Tests added in `tests/test_signals_start.py`: dead stderr before `run.json` still records and finishes the run (`OSError` and `ValueError`), the same with a held SIGHUP (ends `interrupted` with its record), a dead stderr does not stop the task-size advice from running the task, a refusal after the worktree exists keeps exit 2 (two cases), and the `transcript:` and `worktree:` lines still reach a live stderr. Review: one implementer, one independent reviewer, one fix round (4 minor findings applied), a second review accepted; 15 of 16 one-edit mutants killed. The survivor was `except Exception` in the helper: no test pinned that only `OSError` and `ValueError` are swallowed. The helper around `_warn_task_size` also wrapped that function's arithmetic, not only its print. The D28 tests listed here still exist in `tests/test_signals_start.py` and pass on `51d586a`; the wrapper's own tests are in `tests/test_signals_stderr.py`.
- Real processes for D28, host mode (`--sandbox none`), a stub model server, three trees (the amended one, the previous dry-run commit `c53a82d`, base `6903a10`), run by the reviewer. With stderr a pipe whose reader has exited, and with a pty whose master is closed: the amended tree records `completed`, prints the one JSON object, writes the result file (`exit_code` 0) and keeps the worktree; `c53a82d` and `6903a10` give empty stdout, no result file, an empty run directory with no `run.json`, and the worktree and branch left (the D28 defect). With a 40,000-character task so the task-size line fires: the amended tree completes, the other two leave the worktree and no run directory. With SIGHUP sent while the chat request is in flight: the amended tree ends `interrupted` with `run.json`, the JSON, the result file (`exit_code` 1) and the worktree kept. `resume --feedback` with a dead pipe: the amended tree writes the new `run.json`, the JSON and the result file, and marks the prior record `resumed_by`. In every dead-stderr case the process exit status is 120 on all three trees, whatever `main` returned (CPython cannot flush stderr at shutdown; a toy script shows the same, so it is not dirtywork code), and the result file carries the real code (0, 1 or 2). `/dev/full` does not exist on macOS, so the ENOSPC case was not run. The full host suite on the amendment alone, before the stack was rebuilt, was `3193 passed, 9 skipped, 38 deselected`; the figures of the stack are in the table.

Real-Docker SIGHUP check of 2026-12-09. Jim required it before the M1-W5b code result is accepted. It ran on the tag `m1-dry-final` = `ec703f4` (a fresh, unmodified clone), 09:30 to 09:51 CST, against Docker 29.7.2 (client and server, Docker Desktop, linux/arm64) with image `dirtywork-worker-pytest:0.14` and a stub model server (no model loaded). Each run is one real `python -m dirtywork run|resume ... --sandbox docker` process with a scratch HOME (the real `~/.dirtywork` was not written), a two-file repo, a run-info file and a result file; case Ah, "the moment the handlers are installed", is the one case run under a small Python wrapper around the tree's `main()`. The driver is `/private/tmp/claude-501/s/578456875615/scratchpad/m1/sighup/sighup_check.py <tree>` (stdlib only; `--only A,B,C,D,E,F` runs the asked cases, the default adds X; `--repeat N`, default 2; environment `SIGHUP_CHECK_PYTHON` and `SIGHUP_CHECK_IMAGE`; it refuses to start unless `dirtywork` is imported from `<tree>` and the image is local). It is in the scratchpad, not in the repository. Each timing point ran twice in the last full run (labels as in the table below); over the day's invocations A, Ah, B, C, D, El, Eh, Fc, Fi, Xl and Xh ran 8 times each, Xw 6 and the zsh variant 4, with the same outcome every time.

| Case | What is done | Result |
|------|--------------|--------|
| A, Ah | kill -HUP before a slug exists (the model listing blocks), and as early as the handlers are installed | PASS: exit 129, stdout empty, result file `{"exit_code": 129, "stdout": ""}`, no run directory, no run-info file, nothing in Docker; 0.010 to 0.011 s from signal to exit |
| B | kill -HUP the moment the run-info file appears (held window) | PASS: exit 1, `interrupted`, one JSON object, export `ok`, worktree filled and clean, nothing in Docker; 1.65 to 1.79 s |
| C | kill -HUP while the first chat request blocks | PASS: as B; 1.05 to 1.18 s |
| D | kill -HUP after the worker's `write_file` | PASS: as B, `made.txt` in the host worktree with the worker's bytes; 0.89 to 1.00 s |
| E | terminal hang-up: a pty whose master is closed, the command alone on it, in the loop (El) and in the held window (Eh) | PASS on the record: `interrupted`, export `ok`, worktree filled and clean, result file `exit_code` 1 with the one JSON object; the process exit status is 120, not 1, in 16 of 16 runs |
| F | `resume` with kill -HUP in the loop, prior run `completed` (Fc) or `interrupted` (Fi) | PASS: the new run ends `interrupted`, exit 1, the prior worktree files unchanged by sha256, no stash, the prior `run.json` keeps its status with `resumed_by` set, nothing in Docker |
| X | terminal hang-up through a shell, so SIGHUP reaches the whole foreground process group (an added case, not one of those asked): in the loop (Xl, Xw) and in the held window (Xh) | Xh PASS. Xl and Xw FAIL, every repeat (8 of 8 with the first request blocked, 6 of 6 after a worker `write_file`, 4 of 4 with an interactive zsh as the shell): `interrupted` with `finalize_error` `OSError: [Errno 5] Input/output error`, export skipped (`export_status` `n/a`), container and volume removed, the worker's files gone, the host worktree left as the `.git`-only shell (`D  README.md`, `D  app.py` staged), and `check_resumable` allows a resume of it |

On `ec703f4` the cases as asked (A to F) all passed. Case X failed, and this was a defect in the Docker sandbox path, not in the check. Cause, by a traceback of the Xw moment: `dirtywork/sandbox/docker.py:474`, the plain `print(f"sweep incomplete (rc {sweep_captured.returncode})", file=sys.stderr)` inside `DockerSandbox.finalize()`, raises `OSError` on the dead terminal before the export starts; the runner records it as `finalize_error`, keeps `interrupted`, and `sandbox.stop()` then removes the container and the volume. The group signal also kills the `docker start -ai` tether, which is why the sweep has something to report. The same loss happens without the group signal, in case E's own shape, as soon as the stale-temp sweep has a line to print: 6 of 6 runs with one stale `.dw-tmp.*` file in `/work` lost the worker's file (read as `docker.py:472`, no traceback taken). By reading only, not run: `docker.py:465`, `export.py:382` and `export.py:451` are the other plain stderr writes on that path. `dirtywork/sandbox/docker.py` is byte-identical to base `6903a10`; what the dry run changed is that SIGHUP no longer ends the process, so these writes now meet a dead stderr. The per-call helper of D28 (`_if_stderr_is_there` in that commit) was applied in `dirtywork/__main__.py` only; the tolerant stderr of D55 reaches these writes (see the check of 2026-12-10 below). Other results: the process exit status is 120 after every hang-up (see "Still open", item 1); a hang-up through a shell during sandbox start, once the tether exists, ends `sandbox_error` after 60 s with nothing lost and nothing left in Docker (6 of 6); before the handlers exist SIGHUP kills the process by the signal (no result file) for delays of 0.00 to 0.05 s after spawn and exits 129 with the result file from 0.06 s on (3 passes; the same observation as D27, now for SIGHUP). After the last run nothing whose name holds `sighupchk` was left in Docker, and the containers and volumes that were there before are unchanged.

Not covered by the check: native Windows; a real ssh disconnect or a terminal emulator window being closed (the pty cases stand in for them); `nohup` and `disown`; case A through a pty; a resume cancelled in its held window or during its seed, and a resume hung up through a pty or a shell; host mode; a second signal during the export; SIGHUP followed by SIGTERM; `--allow-network`; an image that must be pulled; a large repository; the base commit's behaviour under the same hang-ups. The check proves the dry-run tree, not the worker's result: it is run again on the worker's M1-W5b result (see "Brief M1-W5b"). On `ec703f4` case X failed, and because the cause was in a file M1-W5b does not touch it was expected to fail on a correct result too; that was put to Jim as spec section 10, question 39, and he ruled on it on 2026-12-10 (next paragraph).

Real-Docker SIGHUP check of 2026-12-10, on `51d586a`. The same script (`sighup_check.py`, unchanged), a fresh unmodified clone at `51d586a`, Docker 29.7.2 (client and server), image `dirtywork-worker-pytest:0.14`, a stub model server, the default `--repeat 2`, 08:01:23 to 08:02:24 CST, exit status 0. A (4 of 4 runs), B (2 of 2), C (2 of 2), D (2 of 2), E (4 of 4), F (4 of 4) and X (6 of 6) all PASS. In X (xl, xw, xh) the run is `interrupted` with export `ok`, xw has `?? made.txt`, and nothing is left in Docker (16 containers and 103 volumes that are not ours before and after, both name-list diffs empty, 0 names holding `sighupchk`). The process still exits 120 in E and X while the result file says `exit_code` 1 (spec question 35, unchanged). Control: the same script on a fresh clone of `ec703f4`, `--only X --repeat 1`, exit status 1, FAIL X (xl1 and xw1: export `n/a`, `finalize_error` `OSError: [Errno 5] Input/output error`, a worktree with `.git` only, `check_resumable` allowing a resume), so the check still tells the two commits apart. Not run on `51d586a`: the extras et, xz and xt of the script, the host-mode real-process probes and the mutation table; they ran on the prototype `bd4e5d1`, whose `dirtywork/` is byte-identical. The check is still run on the worker's M1-W5b result before its verdict (see "Review"), and case X must now pass there too.

Known gaps and what was not verified:

- Nothing was run on Windows. The signal test files carry a module-level skip there; `tests/test_run_info_file.py` and `tests/test_result_file.py` are not skipped (one real-process test in `tests/test_result_file.py` is POSIX-skipped). `os.replace` over a file another process holds open fails on Windows. M3's Windows work settles how `run_cancel` signals there (spec section 10, question 16); the advisory `windows-unit` job on each M1 code PR is the first place to see the rest (spec section 10, question 32).
- "No container left behind" is proven in the suite only against a fake `DockerSandbox`. The live check above is the real-daemon evidence; a Docker-marked SIGTERM test is a follow-up (spec section 10, question 29).
- A SIGTERM in the first 20 to 50 ms of the process (interpreter start, imports, argument parsing, before `main` installs the handlers) ends the process by the signal: the parent sees death by signal 15, with no result file and nothing created. From 50 ms on it exits 143 with the result file. The window was measured once; the final-code review confirmed the mechanism, not the figure. Jim accepted this on 2026-12-09 as a pre-handler limitation (D27): the timing is an observation, not a guaranteed boundary. For SIGHUP the Docker check of 2026-12-09 saw the same: killed by the signal for delays of 0.00 to 0.05 s, exit 129 with the file from 0.06 s on. M3's launcher must read "killed by the signal, no result file, no run-info file" as "nothing was created".
- Ctrl-C during Docker sandbox start still leaves the volume `dw-<slug>-work` behind (present at the base; the name is recorded after the create call returns). A follow-up, in no brief (spec section 10, question 28).
- A non-sandbox exception before the sandbox started in Docker mode (for example an unwritable `--run-info-file`) ends `model_error` with the never-checked-out worktree kept, and `resume` does not look at what a worktree holds. The general fix belongs in the resume preflight and bears on M3's `resume_start` (spec section 10, question 27).
- Cancel latency in the held window is bounded by what runs there (Docker name check 10 s, `git worktree add`, 60 s per Docker call during sandbox start, resume seed 300 s). M3's cancel must wait at least that long before any SIGKILL, or clean up by the names in `run.json` (spec section 10, question 30).
- A run-info or result file left by an earlier launch at the same path survives a launch that exits before writing (read in the code and reproduced by two reviewers; not re-run in the final check). No step is planned; M3's launcher uses a fresh launch directory per launch (spec D40).
- Not tested, by reading only: `runs verdict --note` has no length limit; `runs note <slug> ""` stores an empty note; a one-word note that starts with a dash needs `--` before it, except a negative number; a cancel before a slug prints nothing on stderr; no result file when an exception escapes `main` or on the last-resort path in `main`. The verdict-note limit is spec section 10, question 31; no step is planned for the rest.
- The reported exit status 120 with a dead stdout at interpreter exit is a reviewer's report, not re-run; with a dead stderr the status 120 was measured on 2026-12-09 (see "Still open", item 1). No step is planned for the stdout case.
- The machine contract (`dirtywork/contract/machine-contract.md`), `docs/operating.md` and `dirtywork/contract/SKILL.md` describe the old behaviour until Claude writes the text named under each brief, in that brief's code PR. A known leftover: "eligible and not superseded" is still spelled inline at two dashboard projections in `dirtywork/dashboard_data.py` (a parity test ties them) and "running and host alive" in `dirtywork/runs.py` and `dirtywork/resume.py`; the shared resume rule is spec section 10, question 24 (M3).

Still open after the amendments of 2026-12-09 (in no brief). Jim's sentence of 2026-12-09, "Keep the remaining explicitly listed follow-ups visible", covered the follow-ups listed when he wrote, spec questions 27 to 34; the items for questions 35 to 40 below were found after it (35 to 38 by the reviews of the two amendments, 39 and 40 by the real-Docker SIGHUP check); no ruling covers them, and this amendment is where they are first put to him. New spec questions continue at 35: items 1 to 4 are spec questions 35 to 38, item 5 is part of question 34, item 6 joins question 33, item 7 is question 39, item 8 is question 40, and items 9 to 11 (added on 2026-12-10, found by the review of the prototype for question 39) are questions 41 to 43. On 2026-12-10 Jim ruled on question 39 only; items 2, 3 and 7 changed status with that ruling, and nothing else is ruled.

1. Exit status 120 after any failed stderr write. Without `--result-file` a caller sees 120 instead of 0, 1 or 2. Present at base. Spec question 35.
2. stderr closed at start (`2>&-`): settled for `run` by D55 (2026-12-10; a consequence of the design Jim accepted for question 39, not ruled separately). `main()` installs a stderr that drops the text when there is no underlying stream, so stdout holds only the JSON; shown on real processes in host mode on the prototype `bd4e5d1` (four cases: completed with and without `--result-file`, a refusal before a slug, SIGHUP during the chat; exit status 0, 0, 2 and 1), whose `dirtywork/` is byte-identical to `51d586a`. Not verified: a `resume` with `2>&-`. With `2>&-` descriptor 2 is reused by the run's transcript file (present at base). Before D55 the lines went to stdout, as at base `6903a10`. Spec question 36.
3. Unguarded stderr writes outside the window: settled for `run` and `resume` by D55 (2026-12-10), by the one installation site (a consequence of the design Jim accepted, not ruled separately). Shown on real processes for four of the lines and in-process for the "change guard off" line. Not covered: an argparse refusal, which happens outside the wrapper, and `dashboard`, `contract`, `init`, `runs` and `bench`, which return before it. The lines were: the "no known context window" warning before a slug; the `snapshot <sha> on <branch>` line of `--branch-from @<slug>`; the "change guard off" line; the error line of `_write_result_file`; the host sandbox's "swept N stale temp file" line; and the Docker sandbox's stderr lines. Spec question 37.
4. A `WorkspaceError` from `worktree_base_commit` after `create_worktree` succeeded exits 2 with the new worktree and branch left and no run record, with any stderr (in-process probe); the same shape at base `6903a10`. The new refusal test pins exit 2 and the result file on this path, not the leftover worktree. Spec question 38.
5. Ctrl-C between the slug and `run.json` is still a traceback that leaves the worktree with no record (the other half of spec question 34; the D28 half is answered).
6. The argparse `choices` for `runs verdict` stay a separate literal in `dirtywork/__main__.py`, tied to `VERDICTS` by a parity test (joins the duplications of spec question 33).
7. A terminal hang-up that reaches the whole process group in the Docker runner loop lost the work on `ec703f4` (case X above), and so did a lone-process hang-up when the sweep had a line to print (6 of 6): plain stderr writes in `dirtywork/sandbox/docker.py` (`:474`, `:472`) raised `OSError` before the export. Ruled on 2026-12-10 (spec question 39: "Accept the tolerant-stderr proposal for question 39") and settled for that known trigger: with D55 case X passes (6 of 6, export `ok`), and the two lines that really raise are absorbed; `dirtywork/sandbox/docker.py` is unchanged. Not settled: a `finalize()` that raises for any other reason before the export (item 9), and `docker.py:465`, `dirtywork/sandbox/export.py:382` and `dirtywork/sandbox/export.py:451` on a dead terminal (not verified). Spec question 39.
8. A hang-up through a shell during sandbox start, once the start tether exists, ends `sandbox_error` after 60 seconds with nothing lost (6 of 6; see "Dry run"). Not in any brief and not ruled. Spec question 40.
9. `finalize()` raising for any reason other than a failed stderr write, before the export, is still destructive on the runner path and the record still allows a resume: a probe with a `RuntimeError` left the worktree with `.git` only, the container and the volume removed and `check_resumable` allowing it. Found by the review of the prototype; not ruled. Spec question 41.
10. Without `--result-file`, the final JSON print to a dead stdout raises out of `main()` after everything is recorded. Found by the same review; not ruled. Spec question 42.
11. The swap of `sys.stderr` in `main()` is process-global and assumes one run at a time per process; this bears on M3 if the server ever runs a run inside the server process. Found by the same review; not ruled. Spec question 43.

#### Brief M1-W1

Makes `record_verdict` in `dirtywork/review.py` the one place the verdict rules live (the verdict is one of `accept`, `reject`, `cleanup`, checked first by `record_verdict` itself through a shared constant `VERDICTS` that `dirtywork/dashboard_data.py` also uses, D31 overridden by Jim on 2026-12-09; reviewable, no existing verdict, not superseded by a resume, and a started review timer or an explicit valid `--review-seconds`, `cleanup` included), has `runs verdict` and the dashboard call it, and gives every `runs list` row its `status` and an `activity_state` from `effective_run_status`, with an `ACTIVITY_STATE` column in the table. It proves acceptance sentence 4 of issue #211 (`runs verdict` refusals, and a direct call to `record_verdict` rejecting an unsupported value without changing its input; the dashboard keeps its eligibility and timer requirements and its 409 refusals, with messages from the shared rule, D25) and sentence 6 (`runs list --json` reports `activity_state: inactive` for a dead host while keeping the stored status; the human list shows inactivity).

Files: `dirtywork/dashboard_data.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_dashboard.py`, `tests/test_review_status.py`, `tests/test_review_timer.py`, `tests/test_runs.py`.

- [x] Dry run done: commit `f8dcb4b` on `6903a10` (rebuilt on 2026-12-09; was `472fc20`).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active.
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Ledger row.
- [x] PR.
- [x] Contract and doc text by Claude in the same PR: the `runs verdict` paragraph (replaces `dirtywork/contract/machine-contract.md` lines 53 to 57 as read at `f272abe`: a verdict needs a started timer or an explicit `--review-seconds`, with neither it exits 2 and writes nothing, `cleanup` follows the same rule, `record_verdict` itself refuses a value outside `accept`, `reject`, `cleanup` (a direct call raises `ValueError` and leaves its input unchanged), so the rule does not depend on a caller's whitelist, any existing verdict, an active or unknown run and a superseded run are refused, the dashboard applies the same checks and always needs its timer); a paragraph on `runs list --json`, which gives each run a `status` and an `activity_state` (`running`, `inactive`, `unconfirmed`, `ended`, `unknown`) from the dashboard's reader, keeps `running` with `inactive` for a dead host without a terminal record, lists a record that says `running` but whose transcript holds a complete end as that end status, never rewrites `run.json`, and shows the value in an `ACTIVITY_STATE` column; and the lines that still describe `--review-seconds` without a timer in `docs/operating.md` (lines 95 and 128 to 132) and `dirtywork/contract/SKILL.md` (lines 94 to 98 and 120 to 122), line numbers as the earlier outline had them and to be re-read. Also stale after this brief, line numbers read at `6903a10` and to be re-read: `docs/operating.md` 355 to 357 (the `runs list` fields, without `activity_state`), `docs/transcript-schema.md` 383 and 389 to 396 (a verdict without a timer), `README.md` 212 to 214. Add the needle `activity_state` to the contract test (see "After all six").

Save as `brief-112-m1-w1.txt` (32763 bytes, 17 pairs: 17 edits, 0 new files).

<!-- brief m1-w1 -->
```````text
Issue #211, brief M1-W1. Today `runs list` prints the raw `run.json` status and `runs verdict` skips the review checks that the dashboard applies. This makes `record_verdict` in `dirtywork/review.py` the one place the verdict rules live (the verdict is one of `accept`, `reject`, `cleanup`, the run is reviewable, it has no verdict yet, and it has a started review timer or an explicit `--review-seconds`, `cleanup` included), has `runs verdict` and the dashboard both call it, and gives every `runs list` row its `status` and a new `activity_state` from `effective_run_status`.

Touch ONLY these files: `dirtywork/dashboard_data.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_dashboard.py`, `tests/test_review_status.py`, `tests/test_review_timer.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Existing files (`dirtywork/dashboard_data.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_dashboard.py`, `tests/test_review_status.py`, `tests/test_review_timer.py`, `tests/test_runs.py`): NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is line 17 at the base.

OLD:
`````text
from .review import start_review, record_verdict, effective_run_status, review_eligible
`````

NEW:
`````text
from .review import VERDICTS, start_review, record_verdict, effective_run_status, review_eligible, require_reviewable
`````

## PAIR 2
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is line 275 at the base; the nearest definition above the change is `_timeline` (line 270).

OLD:
`````text
    if metadata.get("verdict") in ("accept", "reject", "cleanup"):
`````

NEW:
`````text
    if metadata.get("verdict") in VERDICTS:
`````

## PAIR 3
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 361-381 at the base; the nearest definition above the change is `review_action` (line 340), inside `RunStore` (line 298).

OLD:
`````text
            end = self._transcript(directory)["end"]
            status, activity = effective_run_status(data, end)
            if not review_eligible(status, activity) or data.get("resumed_by"):
                raise RuntimeError("This run is still running, unknown, or superseded; refresh to see its state.")
            now = datetime.now(timezone.utc)
            if action == "start":
                try:
                    updated = start_review(data, now, end=end)
                except ValueError as e:
                    raise RuntimeError(str(e)) from e
            else:
                if data.get("verdict"):
                    if data["verdict"] == action:
                        return self._detail(slug, now)
                    raise RuntimeError("This run already has a verdict; refresh to see it.")
                if not data.get("review_started_at"):
                    raise RuntimeError("Start review before accepting or rejecting the run.")
                try:
                    updated = record_verdict(data, action, note or None, None, now)
                except ValueError as e:
                    raise RuntimeError(str(e)) from e
`````

NEW:
`````text
            end = self._transcript(directory)["end"]
            now = datetime.now(timezone.utc)
            try:
                require_reviewable(data, end=end)
                if action == "start":
                    updated = start_review(data, now, end=end)
                elif data.get("verdict") == action:
                    # The browser repeated a request that already succeeded:
                    # answer it again without a second write. Every other
                    # request on a judged run is refused by record_verdict.
                    updated = data
                else:
                    updated = record_verdict(data, action, note or None, None, now, end=end)
            except ValueError as e:
                raise RuntimeError(str(e)) from e
`````

## PAIR 4
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is line 542 at the base; the nearest definition above the change is `_detail` (line 481), inside `RunStore` (line 298).

OLD:
`````text
                    "usage": usage, "verdict": verdict if verdict in ("accept", "reject", "cleanup") else None,
`````

NEW:
`````text
                    "usage": usage, "verdict": verdict if verdict in VERDICTS else None,
`````

## PAIR 5
FILE: dirtywork/review.py
KIND: edit_file
old is lines 47-55 at the base; the nearest definition above the change is `effective_run_status` (line 46).

OLD:
`````text
    """Return display status and activity without modifying stored metadata."""
    if end is None and run_dir is not None:
        end = _terminal_event(run_dir)
    status = data.get("status")
    status = status if isinstance(status, str) and status else "unknown"
    if end and (status in ("running", "unknown")):
        terminal_status = end.get("status")
        status = (terminal_status if isinstance(terminal_status, str)
                  and terminal_status and terminal_status != "running" else "ended")
`````

NEW:
`````text
    """Return display status and activity without modifying stored metadata."""
    status = data.get("status")
    status = status if isinstance(status, str) and status else "unknown"
    if status in ("running", "unknown"):
        # Only a run that still looks open needs the transcript's terminal
        # record. An ended status never consults it, so `runs list` does not
        # read every transcript in the store.
        if end is None and run_dir is not None:
            end = _terminal_event(run_dir)
        if end:
            terminal_status = end.get("status")
            status = (terminal_status if isinstance(terminal_status, str)
                      and terminal_status and terminal_status != "running" else "ended")
`````

## PAIR 6
FILE: dirtywork/review.py
KIND: edit_file
old is lines 76-112 at the base; the nearest definition above the change is `start_review` (line 76).

OLD:
`````text
def start_review(data, now, *, run_dir=None, end=None):
    if data.get("resumed_by"):
        raise ValueError("Run is superseded by a resumed run.")
    if data.get("verdict"):
        raise ValueError("Run already has a verdict.")
    status, activity = effective_run_status(data, end, run_dir=run_dir)
    if not review_eligible(status, activity):
        raise ValueError("Wait for the worker to finish before starting review.")
    if data.get("review_started_at") is not None:
        if review_timestamp(data["review_started_at"]) > now:
            raise ValueError("Review start is in the future.")
        return dict(data)
    return {**data, "review_started_at": now.isoformat()}


def record_verdict(data, verdict, note, review_seconds, now):
    data = dict(data)
    source = data.get("review_seconds_source")
    if review_seconds is not None:
        try:
            valid = not isinstance(review_seconds, bool) and review_seconds >= 0 and math.isfinite(review_seconds)
        except (TypeError, OverflowError):
            valid = False
        if not valid:
            raise ValueError("Review seconds must be a finite, non-negative number.")
        source = "manual"
    elif data.get("review_seconds") is not None:
        review_seconds = data["review_seconds"]
    elif data.get("review_started_at") is not None:
        review_seconds = (now - review_timestamp(data["review_started_at"])).total_seconds()
        if review_seconds < 0:
            raise ValueError("Review start is in the future; supply --review-seconds to override.")
        source = "timer"
    data.update(verdict=verdict, note=note, verdict_at=now.isoformat(),
                review_seconds=review_seconds, time_to_verdict_s=None)
    if source:
        data["review_seconds_source"] = source
`````

NEW:
`````text
def _require_no_verdict(data):
    if data.get("verdict"):
        raise ValueError("Run already has a verdict.")


def require_reviewable(data, *, end=None, run_dir=None):
    """Refuse a run that review cannot act on: superseded by a resume, or still
    active or of unknown state. start_review and record_verdict both begin
    here; the dashboard calls it before its retry shortcut."""
    if data.get("resumed_by"):
        raise ValueError("Run is superseded by a resumed run.")
    status, activity = effective_run_status(data, end, run_dir=run_dir)
    if not review_eligible(status, activity):
        raise ValueError("Wait for the worker to finish before starting review.")


def start_review(data, now, *, run_dir=None, end=None):
    require_reviewable(data, end=end, run_dir=run_dir)
    _require_no_verdict(data)
    if data.get("review_started_at") is not None:
        if review_timestamp(data["review_started_at"]) > now:
            raise ValueError("Review start is in the future.")
        return dict(data)
    return {**data, "review_started_at": now.isoformat()}


VERDICTS = ("accept", "reject", "cleanup")


def record_verdict(data, verdict, note, review_seconds, now, *, run_dir=None, end=None):
    """Record a verdict. The ONE place the verdict rules live (issue #211): the
    run must be reviewable, must not already have a verdict, and needs a
    started review timer or an explicit valid duration, for every verdict,
    `cleanup` included. The verdict itself must be one of VERDICTS, whatever
    the caller allows. `runs verdict` and the dashboard both call this."""
    if verdict not in VERDICTS:
        raise ValueError("Verdict must be one of accept, reject or cleanup.")
    require_reviewable(data, end=end, run_dir=run_dir)
    _require_no_verdict(data)
    data = dict(data)
    if review_seconds is not None:
        try:
            valid = not isinstance(review_seconds, bool) and review_seconds >= 0 and math.isfinite(review_seconds)
        except (TypeError, OverflowError):
            valid = False
        if not valid:
            raise ValueError("Review seconds must be a finite, non-negative number.")
        source = "manual"
    elif data.get("review_started_at") is not None:
        review_seconds = (now - review_timestamp(data["review_started_at"])).total_seconds()
        if review_seconds < 0:
            raise ValueError("Review start is in the future; supply --review-seconds to override.")
        source = "timer"
    else:
        raise ValueError("Start review before recording a verdict, or supply an explicit review duration.")
    data.update(verdict=verdict, note=note, verdict_at=now.isoformat(),
                review_seconds=review_seconds, review_seconds_source=source,
                time_to_verdict_s=None)
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 25-33 at the base.

OLD:
`````text
from .review import start_review, record_verdict
from .resume import (ResumeError, find_stashes, load_prior_run, pid_alive,
                      preflight_run_worktree, stash_dir_for, worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
from .tools import is_timeout_result
from .workspace import WorkspaceError, host_worktree_dirty, snapshot_worktree

COLUMN_GAP = "  "
LIST_COLUMNS = ("slug", "status", "started", "resumed", "branch", "worktree",
`````

NEW:
`````text
from .review import effective_run_status, record_verdict, start_review
from .resume import (ResumeError, find_stashes, load_prior_run, pid_alive,
                      preflight_run_worktree, stash_dir_for, worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
from .tools import is_timeout_result
from .workspace import WorkspaceError, host_worktree_dirty, snapshot_worktree

COLUMN_GAP = "  "
LIST_COLUMNS = ("slug", "status", "activity_state", "started", "resumed", "branch", "worktree",
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 173-182 at the base; the nearest definition above the change is `cmd_list` (line 163).

OLD:
`````text
            rows.append({"slug": slug, "status": "?", "started": "?", "resumed": "?",
                         "branch": "?", "worktree": "?", "container": "?", "volume": "?",
                         "error": f"unreadable run.json: {e}"})
            continue
        present = _worktree_present(data.get("repo", ""), data.get("worktree", ""))
        container_name = data.get("container")
        volume_name = data.get("volume")
        rows.append({
            "slug": slug,
            "status": data.get("status", "?"),
`````

NEW:
`````text
            rows.append({"slug": slug, "status": "?", "activity_state": "unknown", "started": "?", "resumed": "?",
                         "branch": "?", "worktree": "?", "container": "?", "volume": "?",
                         "error": f"unreadable run.json: {e}"})
            continue
        present = _worktree_present(data.get("repo", ""), data.get("worktree", ""))
        container_name = data.get("container")
        volume_name = data.get("volume")
        status, activity_state = effective_run_status(data, run_dir=run_dir)
        rows.append({
            "slug": slug,
            "status": status,
            "activity_state": activity_state,
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is line 797 at the base; the nearest definition above the change is `cmd_verdict` (line 790).

OLD:
`````text
                current, args.verdict, args.note, args.review_seconds, now))
`````

NEW:
`````text
                current, args.verdict, args.note, args.review_seconds, now, run_dir=run_dir))
`````

## PAIR 10
FILE: tests/test_dashboard.py
KIND: edit_file
old is line 785 at the base; the nearest definition above the change is `test_bundled_wopr_font_is_served` (line 781).

OLD:
`````text
    assert body[:4] == b'\x00\x01\x00\x00'
`````

NEW:
`````text
    assert body[:4] == b'\x00\x01\x00\x00'


def test_browser_verdict_refusals_come_from_the_shared_rule(tmp_path):
    record(tmp_path, 'untimed', {'status': 'completed'})
    record(tmp_path, 'judged', {'status': 'completed', 'verdict': 'accept',
           'review_started_at': '2026-10-18T10:00:00Z'})
    record(tmp_path, 'superseded', {'status': 'completed', 'verdict': 'accept', 'resumed_by': 'new'})
    store = RunStore(tmp_path)
    with pytest.raises(RuntimeError, match=r'^Start review before recording a verdict'):
        store.review_action('untimed', 'accept')
    with pytest.raises(RuntimeError, match=r'^Run already has a verdict\.$'):
        store.review_action('judged', 'reject')
    assert store.review_action('judged', 'accept')['verdict'] == 'accept'    # a retry is answered, not re-recorded
    with pytest.raises(RuntimeError, match=r'^Run is superseded by a resumed run\.$'):
        store.review_action('superseded', 'accept')                         # 409 even for a retry

    def unreadable(slug, now):
        raise ValueError('Invalid run slug.')

    store._detail = unreadable
    with pytest.raises(ValueError, match=r'^Invalid run slug\.$'):
        store.review_action('judged', 'accept')                             # a retry's read error is a 400


def test_browser_verdict_uses_the_terminal_record_like_review_start(tmp_path):
    # stored `running`, host alive, but the transcript holds a complete run_end:
    # start and accept must agree, which needs record_verdict to be given `end`.
    path = record(tmp_path, 'ended', {'status': 'running', 'host_pid': os.getpid()},
                  [{'event': 'run_end', 'status': 'completed'}])
    store = RunStore(tmp_path)
    assert store.review_action('ended', 'start')['review_in_progress']
    assert store.review_action('ended', 'accept')['verdict'] == 'accept'
    assert json.loads((path / 'run.json').read_text())['status'] == 'running'   # never rewritten


@pytest.mark.parametrize("verdict, shown", [("accept", True), ("reject", True), ("cleanup", True), ("bogus", False)])
def test_only_a_shared_verdict_reaches_the_row_and_the_timeline(tmp_path, verdict, shown):
    record(tmp_path, "judged", {"status": "completed", "started": "2026-10-18T11:59:00Z",
                                "verdict": verdict, "verdict_at": "2026-10-18T12:00:00Z"})
    store = RunStore(tmp_path)
    assert store.snapshot(now=NOW)["runs"][0]["verdict"] == (verdict if shown else None)
    lanes = [p["lane"] for p in store.detail("judged", now=NOW)["timeline"]["points"]]
    assert ("review" in lanes) == shown
`````

## PAIR 11
FILE: tests/test_review_status.py
KIND: edit_file
old is lines 1-7 at the base.

OLD:
`````text
from datetime import datetime, timezone
import json
import os

import pytest

from dirtywork import review
`````

NEW:
`````text
import argparse
import copy
from datetime import datetime, timezone
import json
import os

import pytest

from dirtywork import __main__ as m, review
`````

## PAIR 12
FILE: tests/test_review_status.py
KIND: edit_file
old is lines 54-56 at the base; the nearest definition above the change is `test_symlink_transcript_is_not_terminal_evidence` (line 51).

OLD:
`````text
    (tmp_path / "transcript.jsonl").symlink_to(target)
    with pytest.raises(ValueError):
        review.start_review({"status": "running"}, NOW, run_dir=tmp_path)
`````

NEW:
`````text
    (tmp_path / "transcript.jsonl").symlink_to(target)
    with pytest.raises(ValueError):
        review.start_review({"status": "running"}, NOW, run_dir=tmp_path)


def test_status_reader_opens_the_transcript_only_for_an_open_run(tmp_path, monkeypatch):
    reads = []
    monkeypatch.setattr(review, "_terminal_event", lambda run_dir: reads.append(run_dir))
    assert review.effective_run_status({"status": "completed"}, run_dir=tmp_path) == ("completed", "ended")
    assert reads == []
    assert review.effective_run_status({"status": "running"}, run_dir=tmp_path) == ("running", "unconfirmed")
    assert reads == [tmp_path]


@pytest.mark.parametrize("verdict", ["accept", "reject", "cleanup"])
def test_verdict_needs_a_timer_or_an_explicit_duration(verdict):
    with pytest.raises(ValueError, match="Start review"):
        review.record_verdict({"status": "completed"}, verdict, None, None, NOW)
    with pytest.raises(ValueError, match="Start review"):    # a stored duration is neither a timer nor explicit
        review.record_verdict(
            {"status": "completed", "review_seconds": 7, "review_seconds_source": "manual"}, verdict, None, None, NOW)
    manual = review.record_verdict({"status": "completed"}, verdict, None, 5, NOW)
    assert (manual["verdict"], manual["review_seconds"], manual["review_seconds_source"]) == (verdict, 5, "manual")
    timed = review.record_verdict(
        {"status": "completed", "review_started_at": "2026-10-17T23:59:30Z"}, verdict, None, None, NOW)
    assert (timed["review_seconds"], timed["review_seconds_source"]) == (30, "timer")


@pytest.mark.parametrize("data,message", [
    ({"status": "completed", "verdict": "accept"}, "already has a verdict"),
    ({"status": "completed", "resumed_by": "new"}, "superseded"),
    ({"status": "running", "host_pid": os.getpid()}, "finish"),
    ({"status": "running"}, "finish"),
    ({}, "finish"),
])
def test_verdict_refusals_live_in_the_shared_rule(data, message):
    with pytest.raises(ValueError, match=message):
        review.record_verdict(data, "accept", None, 1, NOW)


def test_verdict_uses_terminal_evidence_like_review_start(tmp_path):
    (tmp_path / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    data = {"status": "running", "host_pid": os.getpid()}
    updated = review.record_verdict(data, "reject", None, 1, NOW, run_dir=tmp_path)
    assert updated["verdict"] == "reject" and updated["status"] == "running"
    assert review.record_verdict(data, "reject", None, 1, NOW, end={"event": "run_end"})["verdict"] == "reject"
    assert "verdict" not in data


def test_start_review_and_record_verdict_begin_with_the_one_shared_refusal(monkeypatch):
    # red if start_review keeps its own inline copy of the checks
    def probe(data, *, end=None, run_dir=None):
        raise ValueError("probe: the shared refusal ran")

    monkeypatch.setattr(review, "require_reviewable", probe)
    with pytest.raises(ValueError, match="probe"):
        review.start_review({"status": "completed"}, NOW)
    with pytest.raises(ValueError, match="probe"):
        review.record_verdict({"status": "completed"}, "accept", None, 1, NOW)


@pytest.mark.parametrize("bad", ["bogus", "", None, "ACCEPT", "accept ", 1, ["accept"]])
@pytest.mark.parametrize("data", [
    {"status": "completed"},
    {"status": "running"},
    {"status": "completed", "verdict": "accept"},
], ids=["acceptable", "unfinished", "judged"])
def test_record_verdict_rejects_an_unsupported_value_itself(bad, data):
    original = copy.deepcopy(data)
    with pytest.raises(ValueError, match="Verdict must be one of accept, reject or cleanup"):
        review.record_verdict(data, bad, None, 1, NOW)
    assert data == original


@pytest.mark.parametrize("verdict", review.VERDICTS)
def test_record_verdict_records_every_supported_value(verdict):
    assert review.record_verdict({"status": "completed"}, verdict, None, 1, NOW)["verdict"] == verdict


def test_runs_verdict_parser_choices_are_the_shared_verdicts():
    runs = next(a for a in m._build_parser()._actions if isinstance(a, argparse._SubParsersAction)).choices["runs"]
    sub = next(a for a in runs._actions if isinstance(a, argparse._SubParsersAction))
    verdict = next(a for a in sub.choices["verdict"]._actions if a.dest == "verdict")
    assert list(verdict.choices) == list(review.VERDICTS)
`````

## PAIR 13
FILE: tests/test_review_timer.py
KIND: edit_file
old is lines 47-55 at the base; the nearest definition above the change is `test_repeated_start_does_not_reset_timer_and_repeated_verdict_preserves_duration` (line 47).

OLD:
`````text
def test_repeated_start_does_not_reset_timer_and_repeated_verdict_preserves_duration(review_run):
    directory, clock = review_run
    assert runs.cmd_review_start(argparse.Namespace(slug="example")) == 0
    clock["now"] += timedelta(seconds=20)
    assert runs.cmd_review_start(argparse.Namespace(slug="example")) == 0
    clock["now"] += timedelta(seconds=22)
    assert runs.cmd_verdict(verdict()) == 0
    clock["now"] += timedelta(seconds=120)
    assert runs.cmd_verdict(verdict()) == 0
`````

NEW:
`````text
def test_repeated_start_does_not_reset_timer_and_second_verdict_is_refused(review_run):
    directory, clock = review_run
    assert runs.cmd_review_start(argparse.Namespace(slug="example")) == 0
    clock["now"] += timedelta(seconds=20)
    assert runs.cmd_review_start(argparse.Namespace(slug="example")) == 0
    clock["now"] += timedelta(seconds=22)
    assert runs.cmd_verdict(verdict()) == 0
    saved = (directory / "run.json").read_bytes()
    clock["now"] += timedelta(seconds=120)
    assert runs.cmd_verdict(verdict()) == 2            # the same verdict again
    assert runs.cmd_verdict(verdict(5)) == 2           # and with an explicit duration
    assert (directory / "run.json").read_bytes() == saved
`````

## PAIR 14
FILE: tests/test_runs.py
KIND: edit_file
old is line 12 at the base.

OLD:
`````text
from dirtywork import rundir, runs
`````

NEW:
`````text
from dirtywork import review, rundir, runs
`````

## PAIR 15
FILE: tests/test_runs.py
KIND: edit_file
old is lines 858-860 at the base; the nearest definition above the change is `test_cmd_verdict_missing_ended_leaves_time_to_verdict_none` (line 856).

OLD:
`````text
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "running"})
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="cleanup",
                                             note=None, review_seconds=None))
`````

NEW:
`````text
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="cleanup",
                                             note=None, review_seconds=0))
`````

## PAIR 16
FILE: tests/test_runs.py
KIND: edit_file
old is lines 871-872 at the base; the nearest definition above the change is `test_cmd_verdict_naive_ended_timestamp_assumes_utc` (line 866).

OLD:
`````text
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="accept",
                                             note=None, review_seconds=None))
`````

NEW:
`````text
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="accept",
                                             note=None, review_seconds=0))
`````

## PAIR 17
FILE: tests/test_runs.py
KIND: edit_file
old is lines 883-885 at the base; the nearest definition above the change is `test_cmd_verdict_unknown_slug_exits_2` (line 879).

OLD:
`````text
                                             note=None, review_seconds=None))
    assert rc == 2
    assert "no such run" in capsys.readouterr().err
`````

NEW:
`````text
                                             note=None, review_seconds=None))
    assert rc == 2
    assert "no such run" in capsys.readouterr().err


def _verdict_args(verdict="accept", seconds=None, note=None, slug="slug1"):
    return argparse.Namespace(slug=slug, verdict=verdict, note=note, review_seconds=seconds)


def _refused_unchanged(run_dir, args, capsys, needle):
    before = (run_dir / "run.json").read_bytes()
    assert runs.cmd_verdict(args) == 2
    assert needle in capsys.readouterr().err
    assert (run_dir / "run.json").read_bytes() == before


@pytest.mark.parametrize("verdict", ["accept", "reject", "cleanup"])
def test_cmd_verdict_refuses_without_timer_or_explicit_seconds(tmp_path, monkeypatch, capsys, verdict):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    _refused_unchanged(run_dir, _verdict_args(verdict), capsys, "Start review")


@pytest.mark.parametrize("verdict", ["accept", "reject", "cleanup"])
def test_cmd_verdict_accepts_a_started_timer_without_explicit_seconds(tmp_path, monkeypatch, capsys, verdict):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "review_started_at": "2026-08-16T00:00:00+00:00"})
    assert runs.cmd_verdict(_verdict_args(verdict)) == 0
    data = json.loads((run_dir / "run.json").read_text())
    assert data["verdict"] == verdict
    assert data["review_seconds_source"] == "timer" and data["review_seconds"] > 0


@pytest.mark.parametrize("second", ["accept", "reject"])
def test_cmd_verdict_refuses_any_existing_verdict(tmp_path, monkeypatch, capsys, second):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "verdict": "accept", "note": "first"})
    _refused_unchanged(run_dir, _verdict_args(second, seconds=1), capsys, "already has a verdict")


@pytest.mark.parametrize("data", [
    {"status": "running"},                              # no host_pid: unconfirmed
    {"status": "running", "host_pid": os.getpid()},     # still alive
    {},                                                 # no status: unknown
])
def test_cmd_verdict_refuses_an_active_or_unknown_run(tmp_path, monkeypatch, capsys, data):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", data)
    _refused_unchanged(run_dir, _verdict_args(seconds=1), capsys, "finish")


def test_cmd_verdict_refuses_a_superseded_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed", "resumed_by": "newer-run"})
    _refused_unchanged(run_dir, _verdict_args(seconds=1), capsys, "superseded")


def test_cmd_verdict_accepts_a_dead_host_and_a_terminal_transcript(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == 7)
    dead = _write_run(tmp_path / "runs", "slug1", {"status": "running", "host_pid": 4242})
    assert runs.cmd_verdict(_verdict_args(seconds=1)) == 0
    assert json.loads((dead / "run.json").read_text())["status"] == "running"   # never rewritten
    ended = _write_run(tmp_path / "runs", "slug2", {"status": "running", "host_pid": 7})
    (ended / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    assert runs.cmd_verdict(_verdict_args(seconds=1, slug="slug2")) == 0


def _no_docker(monkeypatch):
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1))


def _activity_store(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == 7)
    _no_docker(monkeypatch)
    root = tmp_path / "runs"
    dead = _write_run(root, "a-dead", {"status": "running", "host_pid": 4242})
    _write_run(root, "b-live", {"status": "running", "host_pid": 7})
    _write_run(root, "c-nopid", {"status": "running"})
    _write_run(root, "d-done", {"status": "completed"})
    ended = _write_run(root, "e-ended", {"status": "running", "host_pid": 7})
    (ended / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    _write_run(root, "f-nostatus", {})
    (root / "g-broken").mkdir()
    (root / "g-broken" / "run.json").write_text("{not json")
    return dead


def test_cmd_list_json_reports_activity_state_and_keeps_the_stored_status(tmp_path, monkeypatch, capsys):
    dead = _activity_store(tmp_path, monkeypatch)
    stored = {p.parent.name: p.read_bytes() for p in (tmp_path / "runs").glob("*/run.json")}
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    rows = {r["slug"]: r for r in json.loads(capsys.readouterr().out)}
    assert {slug: (r["status"], r["activity_state"]) for slug, r in rows.items()} == {
        "a-dead": ("running", "inactive"),       # dead host, no terminal record: the stored status
        "b-live": ("running", "running"),
        "c-nopid": ("running", "unconfirmed"),
        "d-done": ("completed", "ended"),
        "e-ended": ("completed", "ended"),       # the transcript's run_end, as the dashboard shows it
        "f-nostatus": ("unknown", "unknown"),
        "g-broken": ("?", "unknown"),
    }
    # listing never rewrites a record, the dead run's `running` included
    assert {p.parent.name: p.read_bytes() for p in (tmp_path / "runs").glob("*/run.json")} == stored
    assert json.loads((dead / "run.json").read_text())["status"] == "running"


def test_cmd_list_takes_status_and_activity_from_one_reader_call(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "only", {"status": "running"})
    calls = []

    def reader(data, end=None, *, run_dir=None):
        calls.append(run_dir)
        return "from-the-reader", "also-from-the-reader"

    monkeypatch.setattr(runs, "effective_run_status", reader)
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    row = json.loads(capsys.readouterr().out)[0]
    assert (row["status"], row["activity_state"]) == ("from-the-reader", "also-from-the-reader")
    assert calls == [tmp_path / "runs" / "only"]


def test_cmd_list_table_shows_inactivity(tmp_path, monkeypatch, capsys):
    _activity_store(tmp_path, monkeypatch)
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split()[:3] == ["SLUG", "STATUS", "ACTIVITY_STATE"]
    assert next(l for l in lines if l.startswith("a-dead")).split()[1:3] == ["running", "inactive"]
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard.py tests/test_review_status.py tests/test_review_timer.py tests/test_runs.py` (expect `261 passed`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3089 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Review notes for this brief. Edits no test can see, to be checked in the byte replay: the order of the two refusals in `start_review` and in `record_verdict` (reviewable is checked before "already has a verdict"; at the base `start_review` checked the verdict first, so a run that is both active and judged now gets "Wait for the worker to finish before starting review."). Dry-run choices Jim accepted on 2026-12-09 (spec D17, D25, D30): the status the list prints is the reader's, not always the stored one; the dashboard's 409 texts change (three old messages become four); an unreadable `run.json` lists `?` with activity `unknown`. The reader opens a transcript only for a record that says `running` or has no status, and M3's count must not add its own skip. What no test sees, from the review of D31: the value check is first, so with a direct store call on a run that already has a verdict an unsupported value is refused with the verdict-value message, not "Run already has a verdict."; the message spells the three values in prose and no test ties the prose to `VERDICTS`; the check is by equality, so an in-process caller could pass a `str` subclass (not reachable from the CLI or from JSON); `RunStore.review_action` has no action whitelist of its own, so a direct call with `cleanup` records a cleanup verdict from the timer (only the HTTP handler restricts the dashboard to start, accept and reject); the parity test walks argparse private attributes, as `tests/test_contract.py` already does; the argparse `choices` of `runs verdict` in `dirtywork/__main__.py` stay a separate literal (not a file of this brief). The review of the rebuilt brief killed 23 of 23 one-edit mutants.

#### Brief M1-W2

Adds `runs note <slug> <text>`: at most 2,000 characters, stored in the existing `note` field with no author metadata, no review timer needed, allowed on running and on superseded or resumed runs, refused once a verdict exists, and kept by a later verdict that brings no note. The dashboard's note path uses the same shared rule. It proves acceptance sentence 5 of issue #211.

Files: `dirtywork/__main__.py`, `dirtywork/dashboard.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_dashboard.py`, `tests/test_review_status.py`, `tests/test_runs.py`.

- [x] Dry run done: commit `04fb2c6` on `f8dcb4b` (re-applied on 2026-12-09; was `a1f2f51`).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W1.
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Ledger row.
- [x] PR.
- [x] Contract text by Claude in the same PR: a paragraph after the verdict paragraph. `runs note <slug> <text>` stores a note of at most 2,000 characters in `note` (exit 0); needs no timer; allowed on running, superseded and resumed runs; exits 2 without writing when the run has a verdict, the text is longer, or the run does not exist; a later verdict without `--note` keeps the note. Two sentences in it state dry-run choices that stand under issue #211 of 2026-12-09 ("the other documented implementation choices"), not rulings by name: a second note replaces the first (D35), and an empty text is accepted and stores an empty note (D36). Also stale after this brief: `docs/transcript-schema.md` 381 (the `note` row says it is written by a verdict), line number read at `6903a10` and to be re-read. Add the needle `runs note`.

Save as `brief-112-m1-w2.txt` (12911 bytes, 10 pairs: 10 edits, 0 new files).

<!-- brief m1-w2 -->
```````text
Issue #211, brief M1-W2. Adds `dirtywork runs note <slug> <text>`: a note recorded without a verdict. `record_note` and the one note-length rule `checked_note` (2,000 characters) live in `dirtywork/review.py`; the dashboard uses the same length rule, and a later verdict without a note keeps the note.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/dashboard.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_dashboard.py`, `tests/test_review_status.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Existing files (`dirtywork/__main__.py`, `dirtywork/dashboard.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_dashboard.py`, `tests/test_review_status.py`, `tests/test_runs.py`): NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 1164 at the base; the nearest definition above the change is `_add_runs_parsers` (line 1126).

OLD:
`````text
                           help="explicit review duration; overrides the review-start timer")
`````

NEW:
`````text
                           help="explicit review duration; overrides the review-start timer")
    note_p = runs_sub.add_parser("note", help="record a note on a run without a verdict")
    note_p.add_argument("slug")
    note_p.add_argument("text", help="the note, at most 2,000 characters; replaces an earlier note")
`````

## PAIR 2
FILE: dirtywork/dashboard.py
KIND: edit_file
old is line 14 at the base.

OLD:
`````text
from .dashboard_data import RunStore
`````

NEW:
`````text
from .dashboard_data import RunStore
from .review import checked_note
`````

## PAIR 3
FILE: dirtywork/dashboard.py
KIND: edit_file
old is lines 120-122 at the base; the nearest definition above the change is `do_POST` (line 91), inside `DashboardHandler` (line 26).

OLD:
`````text
                note = payload.get("note", "")
                if not isinstance(note, str) or len(note) > 2000:
                    raise ValueError("Review notes must be at most 2,000 characters.")
`````

NEW:
`````text
                note = checked_note(payload.get("note", ""))
`````

## PAIR 4
FILE: dirtywork/review.py
KIND: edit_file
old is lines 135-143 at the base; the nearest definition above the change is `record_verdict` (line 109).

OLD:
`````text
    data.update(verdict=verdict, note=note, verdict_at=now.isoformat(),
                review_seconds=review_seconds, review_seconds_source=source,
                time_to_verdict_s=None)
    try:
        ended = review_timestamp(data.get("ended"))
        data["time_to_verdict_s"] = (now - ended).total_seconds()
    except ValueError:
        pass
    return data
`````

NEW:
`````text
    data.update(verdict=verdict, note=data.get("note") if note is None else note,
                verdict_at=now.isoformat(),
                review_seconds=review_seconds, review_seconds_source=source,
                time_to_verdict_s=None)
    try:
        ended = review_timestamp(data.get("ended"))
        data["time_to_verdict_s"] = (now - ended).total_seconds()
    except ValueError:
        pass
    return data


MAX_NOTE_CHARS = 2000


def checked_note(note):
    """The one note-length rule: `runs note` and the dashboard's review notes."""
    if not isinstance(note, str) or len(note) > MAX_NOTE_CHARS:
        raise ValueError(f"Review notes must be at most {MAX_NOTE_CHARS:,} characters.")
    return note


def record_note(data, note):
    """A note on its own (issue #211): no review timer, no eligibility rule,
    allowed on running and on superseded or resumed runs; refused once a
    verdict exists. A second note replaces the first."""
    _require_no_verdict(data)
    return {**data, "note": checked_note(note)}
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is line 25 at the base.

OLD:
`````text
from .review import effective_run_status, record_verdict, start_review
`````

NEW:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 804-807 at the base; the nearest definition above the change is `cmd_snapshot` (line 807).

OLD:
`````text
    return 0


def cmd_snapshot(args) -> int:
`````

NEW:
`````text
    return 0


def cmd_note(args) -> int:
    """Record a note on its own; a later verdict keeps it unless it brings one."""
    try:
        run_dir, data = _open_run(args.slug)
        rundir.update_run_json(run_dir, lambda current: record_note(current, args.text))
    except (RunsError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"recorded note for '{args.slug}'")
    return 0


def cmd_snapshot(args) -> int:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is line 882 at the base; the nearest definition above the change is `dispatch` (line 867).

OLD:
`````text
        "verdict": cmd_verdict,
`````

NEW:
`````text
        "verdict": cmd_verdict,
        "note": cmd_note,
`````

## PAIR 8
FILE: tests/test_dashboard.py
KIND: edit_file
old is line 828 at the base; the nearest definition above the change is `test_only_a_shared_verdict_reaches_the_row_and_the_timeline` (line 822).

OLD:
`````text
    assert ("review" in lanes) == shown
`````

NEW:
`````text
    assert ("review" in lanes) == shown


def test_browser_verdict_without_a_note_keeps_a_standalone_note(tmp_path):
    path = record(tmp_path, 'noted', {'status': 'completed', 'note': 'standalone'})
    store = RunStore(tmp_path)
    store.review_action('noted', 'start')
    store.review_action('noted', 'accept', '')
    assert json.loads((path / 'run.json').read_text())['note'] == 'standalone'


def test_browser_note_limit_is_the_shared_rule(dashboard_http, monkeypatch):
    # red if dashboard.py keeps its own inline length check
    import dirtywork.dashboard as dashboard
    server, root = dashboard_http
    record(root, 'safe', {'status': 'completed'})

    def probe(note):
        raise ValueError('probe: the shared note rule ran')

    monkeypatch.setattr(dashboard, 'checked_note', probe)
    status, _, body = review_request(server, 'safe', 'start')
    assert status == 400 and 'probe' in json.loads(body)['error']
`````

## PAIR 9
FILE: tests/test_review_status.py
KIND: edit_file
old is line 139 at the base; the nearest definition above the change is `test_runs_verdict_parser_choices_are_the_shared_verdicts` (line 135).

OLD:
`````text
    assert list(verdict.choices) == list(review.VERDICTS)
`````

NEW:
`````text
    assert list(verdict.choices) == list(review.VERDICTS)


def test_note_rule_is_pure_and_refuses_a_judged_run():
    data = {"status": "running"}
    assert review.record_note(data, "x") == {"status": "running", "note": "x"}
    assert data == {"status": "running"}
    with pytest.raises(ValueError, match="already has a verdict"):
        review.record_note({"status": "completed", "verdict": "reject"}, "x")
    for bad in ("x" * 2001, None, 5):
        with pytest.raises(ValueError, match="2,000"):
            review.record_note(data, bad)


def test_note_limit_message_states_the_constant(monkeypatch):
    # red if the message keeps its own copy of the limit
    monkeypatch.setattr(review, "MAX_NOTE_CHARS", 1234)
    assert review.checked_note("x" * 1234) == "x" * 1234
    with pytest.raises(ValueError, match="at most 1,234 characters"):
        review.checked_note("x" * 1235)


def test_verdict_without_a_note_keeps_the_existing_note():
    data = {"status": "completed", "note": "standalone"}
    assert review.record_verdict(data, "accept", None, 1, NOW)["note"] == "standalone"
    assert review.record_verdict(data, "accept", "new", 1, NOW)["note"] == "new"
    assert review.record_verdict({"status": "completed"}, "accept", None, 1, NOW)["note"] is None
`````

## PAIR 10
FILE: tests/test_runs.py
KIND: edit_file
old is lines 950-953 at the base; the nearest definition above the change is `_no_docker` (line 953).

OLD:
`````text
    assert runs.cmd_verdict(_verdict_args(seconds=1, slug="slug2")) == 0


def _no_docker(monkeypatch):
`````

NEW:
`````text
    assert runs.cmd_verdict(_verdict_args(seconds=1, slug="slug2")) == 0


def _note_args(text, slug="slug1"):
    return argparse.Namespace(slug=slug, text=text)


def test_cmd_note_records_a_note_without_timer_or_verdict(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("check the migration")) == 0
    assert capsys.readouterr().out == "recorded note for 'slug1'\n"
    assert json.loads((run_dir / "run.json").read_text()) == {
        "status": "completed", "note": "check the migration"}
    assert sorted(p.name for p in run_dir.iterdir()) == [".run.json.lock", "run.json"]


@pytest.mark.parametrize("data", [
    {"status": "running", "host_pid": os.getpid()},
    {"status": "completed", "resumed_by": "newer-run"},
    {"status": "max_turns", "resumed_from": "older-run"},
])
def test_cmd_note_is_allowed_on_running_and_resumed_runs(tmp_path, monkeypatch, capsys, data):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", data)
    assert runs.cmd_note(_note_args("n")) == 0
    assert json.loads((run_dir / "run.json").read_text()) == {**data, "note": "n"}


def test_cmd_note_refuses_a_run_with_a_verdict(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "verdict": "accept", "note": "first"})
    before = (run_dir / "run.json").read_bytes()
    assert runs.cmd_note(_note_args("second")) == 2
    assert "already has a verdict" in capsys.readouterr().err
    assert (run_dir / "run.json").read_bytes() == before


def test_cmd_note_length_limit_is_2000_characters(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("x" * 2000)) == 0
    before = (run_dir / "run.json").read_bytes()
    assert runs.cmd_note(_note_args("x" * 2001)) == 2
    assert "2,000" in capsys.readouterr().err
    assert (run_dir / "run.json").read_bytes() == before


def test_second_note_replaces_the_first(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("first")) == 0
    assert runs.cmd_note(_note_args("second")) == 0
    assert json.loads((run_dir / "run.json").read_text())["note"] == "second"


@pytest.mark.parametrize("given,kept", [(None, "standalone"), ("with the verdict", "with the verdict")])
def test_verdict_keeps_a_standalone_note_unless_it_brings_its_own(tmp_path, monkeypatch, capsys, given, kept):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("standalone")) == 0
    assert runs.cmd_verdict(_verdict_args(seconds=1, note=given)) == 0
    assert json.loads((run_dir / "run.json").read_text())["note"] == kept


def test_runs_note_through_the_parser(tmp_path, monkeypatch, capsys):
    from dirtywork.__main__ import main
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "running"})
    assert main(["runs", "note", "slug1", "from the command line"]) == 0
    assert json.loads((run_dir / "run.json").read_text())["note"] == "from the command line"
    assert main(["runs", "note", "nope", "x"]) == 2
    assert "no such run" in capsys.readouterr().err


def _no_docker(monkeypatch):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard.py tests/test_review_status.py tests/test_runs.py` (expect `265 passed`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3104 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Review notes for this brief. Edits no test can see, to be checked in the byte replay: the help strings of `runs note` (`dirtywork/__main__.py`), which carry the literal "2,000" and "replaces an earlier note". The literal `2,000` sits beside the constant `MAX_NOTE_CHARS` because using the constant would need a new import in `dirtywork/__main__.py`. A note that starts with a dash needs `--` before it (argparse), except a negative number. `runs verdict --note` is not capped and an empty `runs verdict --note ""` replaces a standalone note with the empty string, while the dashboard's empty note keeps it; no test pins either.

#### Brief M1-W3

Adds `--run-info-file PATH` to `run` and `resume`. The file holds `{slug, run_dir, transcript, worktree, branch, host_pid}`, is written atomically through a new shared writer `write_json_atomic` in `dirtywork/rundir.py` (which `run.json` also uses), after `run.json` exists and before the sandbox is built, so it is present before the first model turn. An unwritable path fails the run with status `model_error`, exit 1. It proves acceptance sentence 1 of issue #211.

Files: `dirtywork/__main__.py`, `dirtywork/rundir.py`, `tests/test_run_info_file.py` (new), `tests/test_rundir.py`.

- [x] Dry run done: commit `8ddcbb3` on `04fb2c6` (re-applied on 2026-12-09; was `c0bb7f2`).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W2.
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Ledger row.
- [x] PR.
- [x] Contract text by Claude in the same PR: one synopsis line after `--allow-commit` in the `run` block (`machine-contract.md` line 41 at `f272abe`) and a sentence below it: the file receives the six fields once `run.json` exists and before the first model turn, on `run` and `resume`, written atomically; if the path cannot be written the run ends `model_error`, exit 1 (in Docker mode the worktree is kept and was never checked out, a known gap). Add the needle `--run-info-file`. `dirtywork/contract/SKILL.md` gets the flag only after the parser has it, because `tests/test_contract.py` fails for a flag the parser lacks.

Save as `brief-112-m1-w3.txt` (14554 bytes, 8 pairs: 7 edits, 1 new file).

<!-- brief m1-w3 -->
```````text
Issue #211, brief M1-W3. `run` and `resume` take `--run-info-file PATH` and write `{slug, run_dir, transcript, worktree, branch, host_pid}` there once `run.json` exists, before the first model turn. The atomic JSON write moves out of `write_run_json` into one helper, `rundir.write_json_atomic`, which both use.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/rundir.py`, `tests/test_run_info_file.py`, `tests/test_rundir.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Existing files (`dirtywork/__main__.py`, `dirtywork/rundir.py`, `tests/test_rundir.py`): NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given. New files (`tests/test_run_info_file.py`): write_file once each, with exactly the CONTENT below and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 32 at the base.

OLD:
`````text
                     run_dir_for, write_run_json, update_run_json)
`````

NEW:
`````text
                     run_dir_for, write_json_atomic, write_run_json, update_run_json)
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 553-556 at the base; the nearest definition above the change is `_emit_result` (line 556).

OLD:
`````text
        pass


def _emit_result(*, status: str, worktree: Path, branch: str, transcript_path: Path,
`````

NEW:
`````text
        pass


def _write_run_info(path: Path, ctx: RunContext, *, run_dir: Path, transcript_path: Path) -> None:
    """--run-info-file (issue #211): how a launcher learns which run it
    started. Written once run.json exists. The values are converted exactly as
    `_emit_result` and `_write_run_json_start` convert them, so the stdout
    JSON, run.json and this file always agree."""
    write_json_atomic(path, {
        "slug": ctx.slug,
        "run_dir": str(run_dir),
        "transcript": str(transcript_path),
        "worktree": str(ctx.worktree),
        "branch": ctx.branch,
        "host_pid": os.getpid(),
    })


def _emit_result(*, status: str, worktree: Path, branch: str, transcript_path: Path,
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 926-927 at the base; the nearest definition above the change is `_execute` (line 901).

OLD:
`````text
    runner = None
    try:
`````

NEW:
`````text
    runner = None
    try:
        if args.run_info_file is not None:
            _write_run_info(args.run_info_file, ctx, run_dir=run_dir,
                            transcript_path=transcript_path)
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 1123 at the base; the nearest definition above the change is `_add_run_flags` (line 1055).

OLD:
`````text
                        "(resume inherits this from the run it continues)")
`````

NEW:
`````text
                        "(resume inherits this from the run it continues)")
    p.add_argument("--run-info-file", type=Path, default=None, metavar="PATH",
                   help="write the run's identity (slug, run_dir, transcript, worktree, "
                        "branch, host_pid) as JSON to PATH once run.json exists, before "
                        "the first model turn; written atomically")
`````

## PAIR 5
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 151-154 at the base; the nearest definition above the change is `write_run_json` (line 154).

OLD:
`````text
        os.close(fd)


def write_run_json(run_dir: Path, data: dict, *, expected_signature=None) -> None:
`````

NEW:
`````text
        os.close(fd)


def write_json_atomic(path: Path, data) -> None:
    """Write `data` as JSON to `path` atomically: a private temporary file in
    the same directory (exclusive create, mode 0600, never through a symlink),
    then os.replace. A reader sees the old file or the whole new one, never a
    part. The one writer for run.json, --run-info-file and --result-file."""
    path = Path(path)
    for _ in range(100):
        tmp_path = path.parent / f".{path.name}.{secrets.token_hex(16)}.tmp"
        try:
            fd = open_nofollow(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, cloexec=True)
            break
        except FileExistsError:
            continue
    else:
        raise OSError(f"cannot allocate a private temporary file beside {path}")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(str(tmp_path), str(path))
    finally:
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass


def write_run_json(run_dir: Path, data: dict, *, expected_signature=None) -> None:
`````

## PAIR 6
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 165-183 at the base; the nearest definition above the change is `write_run_json` (line 154).

OLD:
`````text
        for _ in range(100):
            tmp_path = run_dir / f".run.json.{secrets.token_hex(16)}.tmp"
            try:
                fd = open_nofollow(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, cloexec=True)
                break
            except FileExistsError:
                continue
        else:
            raise OSError("cannot allocate a private run metadata temporary file")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, sort_keys=True)
                fh.write("\n")
            os.replace(str(tmp_path), str(run_dir / "run.json"))
        finally:
            try:
                tmp_path.unlink()
            except FileNotFoundError:
                pass
`````

NEW:
`````text
        write_json_atomic(run_dir / "run.json", data)
`````

## PAIR 7
FILE: tests/test_run_info_file.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""--run-info-file: the run's identity on disk once run.json exists (issue #211)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from dirtywork.runner import RunResult

from .test_main import _first_run, _host_repo, _install_host_harness
from .test_rundir import _assert_atomic_renames, _spy_os_replace

KEYS = {"slug", "run_dir", "transcript", "worktree", "branch", "host_pid"}


def _spy_first_turn(monkeypatch, m, info_path):
    """Stand in for the worker loop and record four moments: what run.json
    said when the info file was written, how the file reached its path,
    whether it was there when the sandbox was built, and what a launcher
    could read when the first model turn would start."""
    seen = {"replaced": _spy_os_replace(monkeypatch)}
    real_write = m._write_run_info
    real_sandbox = m._build_sandbox

    def write_and_note(path, ctx, *, run_dir, transcript_path):
        record = Path(run_dir) / "run.json"
        seen["status_at_write"] = json.loads(record.read_text())["status"] if record.exists() else None
        return real_write(path, ctx, run_dir=run_dir, transcript_path=transcript_path)

    def sandbox_and_note(*args, **kwargs):
        seen["info_at_sandbox"] = Path(info_path).exists()
        return real_sandbox(*args, **kwargs)

    def fake_run(self, system_prompt, task):
        seen["info"] = json.loads(Path(info_path).read_text())
        seen["run_json"] = json.loads((Path(seen["info"]["run_dir"]) / "run.json").read_text())
        seen["siblings"] = sorted(p.name for p in Path(info_path).parent.iterdir())
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m, "_write_run_info", write_and_note)
    monkeypatch.setattr(m, "_build_sandbox", sandbox_and_note)
    monkeypatch.setattr(m.Runner, "run", fake_run)
    return seen


def _assert_identity(seen, payload, info_path):
    info = seen["info"]
    assert set(info) == KEYS
    assert seen["status_at_write"] == "running"            # run.json existed first (issue #211: "once run.json exists")
    assert seen["info_at_sandbox"] is True                 # and the file was there before the sandbox was built
    assert info["host_pid"] == os.getpid() == seen["run_json"]["host_pid"]
    assert seen["run_json"]["status"] == "running"
    assert info["slug"] == seen["run_json"]["slug"] == Path(payload["run_dir"]).name
    for key in ("run_dir", "transcript", "worktree", "branch"):
        assert info[key] == payload[key]
    _assert_atomic_renames(seen["replaced"], info_path)   # written through the one atomic writer
    assert seen["siblings"] == ["run-info.json"]          # and no temporary file left beside it


def _launch_dir(tmp_path):
    launch = tmp_path / "launch"
    launch.mkdir()
    return launch / "run-info.json"


def test_run_info_file_is_written_before_the_first_model_turn_on_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    info = _launch_dir(tmp_path)
    seen = _spy_first_turn(monkeypatch, m, info)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--run-info-file", str(info), "t"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0, payload
    _assert_identity(seen, payload, info)


def test_run_info_file_is_written_before_the_first_model_turn_on_resume(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    info = _launch_dir(tmp_path)
    seen = _spy_first_turn(monkeypatch, m, info)
    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going",
                 "--run-info-file", str(info)])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0, payload
    _assert_identity(seen, payload, info)
    assert seen["info"]["slug"] != Path(first["run_dir"]).name
    assert seen["info"]["worktree"] == first["worktree"]
    assert seen["info"]["branch"] == first["branch"]


def test_no_run_info_file_without_the_flag(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def must_not_run(*args, **kwargs):
        raise AssertionError("_write_run_info called without --run-info-file")

    monkeypatch.setattr(m, "_write_run_info", must_not_run)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0


def test_unwritable_run_info_file_fails_the_run_with_its_json(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    info = tmp_path / "no-such-dir" / "run-info.json"
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--run-info-file", str(info), "t"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert payload["status"] == "model_error" and "unexpected error" in payload["final_message"]
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "model_error"
    assert Path(payload["worktree"]).is_dir()
    assert not info.exists()
`````

## PAIR 8
FILE: tests/test_rundir.py
KIND: edit_file
old is line 243 at the base; the nearest definition above the change is `test_metadata_lock_refuses_hardlink_without_touching_target` (line 236).

OLD:
`````text
    assert victim.read_text() == 'untouched'
`````

NEW:
`````text
    assert victim.read_text() == 'untouched'


def _spy_os_replace(monkeypatch):
    """Record every os.replace(src, dst) made while a test runs; the real
    rename still happens. Shared with the --run-info-file and --result-file
    tests, which import it from here."""
    from dirtywork import rundir
    calls = []
    real_replace = os.replace

    def replace(src, dst):
        calls.append((Path(src), Path(dst)))
        return real_replace(src, dst)

    monkeypatch.setattr(rundir.os, "replace", replace)
    return calls


def _assert_atomic_renames(calls, target, count=1):
    """`count` renames onto `target`, each from a private temporary file
    beside it. A direct open-and-write of `target` makes none."""
    sources = [src for src, dst in calls if dst == Path(target)]
    assert len(sources) == count, calls
    for src in sources:
        assert src.parent == Path(target).parent
        assert src.name.startswith(f".{Path(target).name}.") and src.name.endswith(".tmp")


def test_write_json_atomic_replaces_the_whole_file_through_a_private_temp(tmp_path: Path, monkeypatch):
    from dirtywork import rundir
    target = tmp_path / "result.json"
    replaced = _spy_os_replace(monkeypatch)
    rundir.write_json_atomic(target, {"a": 1})
    rundir.write_json_atomic(target, {"b": "two"})
    assert target.read_text() == '{\n  "b": "two"\n}\n'
    assert [p.name for p in tmp_path.iterdir()] == ["result.json"]
    _assert_atomic_renames(replaced, target, count=2)    # one rename per write
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(target).st_mode) == 0o600


def test_write_run_json_goes_through_the_one_atomic_writer(tmp_path: Path, monkeypatch):
    # red if write_run_json keeps its own copy of the loop
    from dirtywork import rundir
    calls = []
    monkeypatch.setattr(rundir, "write_json_atomic", lambda path, data: calls.append((path, data)))
    rundir.write_run_json(tmp_path, {"status": "running"})
    assert calls == [(tmp_path / "run.json", {"status": "running"})]


def test_write_json_atomic_leaves_no_temp_when_the_rename_fails(tmp_path: Path):
    from dirtywork import rundir
    target = tmp_path / "result.json"
    target.mkdir()
    with pytest.raises(OSError):
        rundir.write_json_atomic(target, {"a": 1})
    assert [p.name for p in tmp_path.iterdir()] == ["result.json"]
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_run_info_file.py tests/test_rundir.py` (expect `34 passed`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3111 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Review notes for this brief. Edits no test can see, to be checked in the byte replay: `path = Path(path)` in `write_json_atomic` (`dirtywork/rundir.py`; every caller passes a `Path`); the new text of the "cannot allocate a private temporary file" error (the branch needs 100 name collisions); the help string of `--run-info-file`. The write's place relative to the opening of the transcript is not pinned and nothing depends on it. The run-info file is created with mode 0600 (so is the result file in M1-W4). A file left by an earlier launch at the same path survives a launch that exits before writing.

#### Brief M1-W4

Adds `--result-file PATH` to `run` and `resume`. The file is one JSON object, `{"exit_code": N, "stdout": "<the exact stdout text>"}`, written once, atomically, when the command returns, through a tee on stdout. On a preflight exit 2 raised inside `main` it holds `{"exit_code": 2, "stdout": ""}` and stdout stays empty. An argument-parsing exit 2 happens before the flag is known and leaves no file. The field names are a dry-run choice (spec D42); issue #211 as updated on 2026-12-09 names exactly these keys. It proves acceptance sentence 2 of issue #211.

Files: `dirtywork/__main__.py`, `tests/test_result_file.py` (new).

- [x] Dry run done: commit `c9f4477` on `8ddcbb3` (re-applied on 2026-12-09; was `7c7e4fe`).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W3.
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Ledger row.
- [x] PR.
- [x] Contract text by Claude in the same PR: one synopsis line after the `--run-info-file` line; a paragraph stating that `--result-file` receives one JSON object when `run` or `resume` ends, with `exit_code` (the code the command returned) and `stdout` (exactly the text printed, the JSON object and its final newline, or the empty string on exit 2), written atomically, and that it is not written when argument parsing fails, when the process is killed by a signal, when an exception escapes `main`, or on a Ctrl-C before `run.json` exists; that if stdout can no longer be written the run still ends and the file holds its result, while the process exit status may then differ from `exit_code` (a status of 120 after a failed stderr write was measured on 2026-12-09; with a dead stdout it is a reviewer's report, not re-run); and that an unwritable file gives one `error:` line on stderr with stdout and the exit code unchanged. One clause in the exit-code list (lines 510 to 511 at `f272abe`): exit 2 creates nothing, except the result file when one was asked for. Add the needle `--result-file`.

Save as `brief-112-m1-w4.txt` (16515 bytes, 4 pairs: 3 edits, 1 new file).

<!-- brief m1-w4 -->
```````text
Issue #211, brief M1-W4. `run` and `resume` take `--result-file PATH`; when the command ends the file holds `{"exit_code": N, "stdout": TEXT}`: the exit code and exactly the text printed to stdout (empty on a preflight exit 2). One tee around the body of `main` does it, so no place that prints the result changes; the old tail of `main` becomes `_run_or_resume`.

Touch ONLY these files: `dirtywork/__main__.py`, `tests/test_result_file.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Existing files (`dirtywork/__main__.py`): NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given. New files (`tests/test_result_file.py`): write_file once each, with exactly the CONTENT below and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 1145 at the base; the nearest definition above the change is `_add_run_flags` (line 1073).

OLD:
`````text
                        "the first model turn; written atomically")
`````

NEW:
`````text
                        "the first model turn; written atomically")
    p.add_argument("--result-file", type=Path, default=None, metavar="PATH",
                   help="when the command ends, write {\"exit_code\": N, \"stdout\": TEXT} "
                        "to PATH: the exit code and exactly the text printed to stdout "
                        "(empty on exit 2); written atomically")
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1273-1276 at the base; the nearest definition above the change is `run_once` (line 1276).

OLD:
`````text
    return _build_parser().parse_args(argv)


def run_once(argv: list) -> dict:
`````

NEW:
`````text
    return _build_parser().parse_args(argv)


class _StdoutTee:
    """A pass-through for sys.stdout that also keeps what was written, so
    --result-file can hold exactly the text this invocation printed. If stdout
    itself can no longer be written (the launcher closed its pipe, the terminal
    hung up, the stream is closed) or is absent (sys.stdout is None when fd 1
    was closed at start), the text is still kept and the run goes on: that is
    the case the file exists for."""

    def __init__(self, inner):
        self._inner = inner
        self._parts = []

    def write(self, text):
        self._parts.append(text)
        if self._inner is not None:
            try:
                self._inner.write(text)
            except (OSError, ValueError):
                pass
        return len(text)

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def text(self) -> str:
        return "".join(self._parts)


def _write_result_file(path: Path, exit_code: int, stdout_text: str) -> None:
    """--result-file (issue #211). Best effort: by now the run has ended and
    printed its JSON, so a file that cannot be written must not change the
    exit code. The launcher then falls back to the process's own exit status."""
    try:
        write_json_atomic(path, {"exit_code": exit_code, "stdout": stdout_text})
    except OSError as e:
        _err(f"cannot write --result-file {path}: {e}")


def _with_result_file(args) -> int:
    """Run `run`/`resume`; with --result-file, tee stdout and write the file
    when the command returns. The ONE place the result file is written: every
    return of _run_or_resume (exit 0, 1 and the preflight 2) passes through
    here, and no emit site knows the file exists. sys.stdout is looked up at
    call time, so this works under run_once's redirect too."""
    if args.result_file is None:
        return _run_or_resume(args)
    tee = _StdoutTee(sys.stdout)
    with contextlib.redirect_stdout(tee):
        code = _run_or_resume(args)
    _write_result_file(args.result_file, code, tee.text())
    return code


def run_once(argv: list) -> dict:
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 1313 at the base; the nearest definition above the change is `main` (line 1300).

OLD:
`````text
        return bench_mod.dispatch(args)
`````

NEW:
`````text
        return bench_mod.dispatch(args)
    return _with_result_file(args)


def _run_or_resume(args) -> int:
    """The body of `run` and `resume`: preflight (exit 2), then _execute."""
`````

## PAIR 4
FILE: tests/test_result_file.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""--result-file: the exit code and the exact stdout text, on disk (issue #211)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from dirtywork.__main__ import DEFAULT_MODEL
from dirtywork.llm import LLMError
from dirtywork.sandbox import SandboxError

from .provider_doubles import patch_provider, tool_call_body
from .test_docker_lifecycle import _spawn_env, _start_fake_llm_server
from .test_main import _ScriptedClient, _first_run, _host_repo, _install_host_harness
from .test_rundir import _assert_atomic_renames, _spy_os_replace

REPO_ROOT = Path(__file__).resolve().parent.parent

# A text-mode stdout turns "\n" into "\r\n" on Windows; the contract is the text.
posix_bytes = pytest.mark.skipif(os.name == "nt", reason="byte equality with fd 1 is POSIX-only")


def _real_run_argv(repo, server, *extra):
    """A real `python -m dirtywork run`, host mode, against the stub model server."""
    return [sys.executable, "-m", "dirtywork", "run", "--repo", str(repo), "--sandbox", "none",
            "--base-url", f"http://127.0.0.1:{server.server_address[1]}/v1", *extra, "t"]


def _real_run_env(tmp_path):
    """The child's environment: a private HOME, so its runs directory is under tmp_path."""
    home = tmp_path / "home"
    home.mkdir()
    return _spawn_env(home)


def _run(m, repo, result, *extra):
    """main() for a host-mode run with --result-file. A KeyboardInterrupt that
    escapes would make pytest abort the session, so it becomes a failure."""
    try:
        return m.main(["run", "--repo", str(repo), "--sandbox", "none",
                       "--result-file", str(result), *extra, "t"])
    except KeyboardInterrupt:
        raise AssertionError("KeyboardInterrupt escaped main()") from None


def _assert_result(result: Path, rc: int, out: str) -> dict:
    """The file is one JSON object: the exit code and exactly what went to stdout."""
    assert json.loads(result.read_text()) == {"exit_code": rc, "stdout": out}
    assert [p.name for p in result.parent.iterdir() if p.name.endswith(".tmp")] == []
    return json.loads(out) if out else {}


def test_result_file_for_a_completed_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    replaced = _spy_os_replace(monkeypatch)
    rc = _run(m, repo, result)
    assert rc == 0
    assert _assert_result(result, 0, capsys.readouterr().out)["status"] == "completed"
    _assert_atomic_renames(replaced, result)       # through the one atomic writer, not a direct write


def test_result_file_for_a_run_that_ends_max_turns(tmp_path, monkeypatch, capsys):
    loop = [tool_call_body("write_file", {"path": "new.txt", "content": "x\n"})]
    m = _install_host_harness(monkeypatch, tmp_path, loop)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result, "--max-turns", "2")
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "max_turns"


def test_result_file_for_a_failed_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def boom(self, system_prompt, task):
        raise LLMError("connection dropped")

    monkeypatch.setattr(m.Runner, "run", boom)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "model_error"


def test_result_file_for_a_setup_failure(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    class ExplodingHost:
        def __init__(self, *args, **kwargs):
            pass

        def start(self, *args, **kwargs):
            raise SandboxError("boom at start")

    monkeypatch.setattr(m, "HostSandbox", ExplodingHost)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "sandbox_error"


def test_result_file_for_an_interrupted_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    class Interrupting(_ScriptedClient):
        def reply(self, model, messages, tools):
            raise KeyboardInterrupt

    patch_provider(monkeypatch, m, lambda base_url=None: Interrupting(base_url))
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "interrupted"


def test_result_file_for_a_preflight_error_has_code_2_and_empty_stdout(tmp_path, capsys):
    import dirtywork.__main__ as m
    result = tmp_path / "result.json"
    rc = m.main(["run", "--repo", str(tmp_path / "nope"), "--result-file", str(result), "t"])
    assert rc == 2
    out = capsys.readouterr().out
    assert out == ""
    _assert_result(result, 2, "")


def test_result_file_for_a_run_dir_collision_has_code_2(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "make_slug", lambda task, now: "fixed-slug")
    (tmp_path / "runs" / "fixed-slug").mkdir(parents=True)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 2
    out = capsys.readouterr().out
    assert out == ""
    _assert_result(result, 2, "")


def test_result_file_on_resume(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    result = tmp_path / "result.json"
    rc = m.main(["resume", Path(first["run_dir"]).name, "--result-file", str(result)])
    assert rc == 2                                   # a completed run needs --feedback
    assert capsys.readouterr().out == ""
    _assert_result(result, 2, "")

    def boom(self, system_prompt, task):
        raise LLMError("connection dropped")

    monkeypatch.setattr(m.Runner, "run", boom)
    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going",
                 "--result-file", str(result)])
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "model_error"


def test_result_file_through_run_once(tmp_path, monkeypatch):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    before = sys.stdout
    payload = m.run_once(["run", "--repo", str(repo), "--sandbox", "none",
                          "--result-file", str(result), "t"])
    assert sys.stdout is before
    data = json.loads(result.read_text())
    assert data["exit_code"] == 0
    assert json.loads(data["stdout"]) == payload
    assert data["stdout"].endswith("}\n")


def test_argparse_error_leaves_no_result_file(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    with pytest.raises(SystemExit) as caught:
        _run(m, repo, result, "--stall-turns", "-1")
    assert caught.value.code == 2
    assert not result.exists()


def test_unwritable_result_file_keeps_stdout_and_exit_code(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = _run(m, repo, tmp_path / "no-such-dir" / "result.json")
    captured = capsys.readouterr()
    assert rc == 0
    assert json.loads(captured.out)["status"] == "completed"
    assert "cannot write --result-file" in captured.err


def test_without_the_flag_stdout_is_not_wrapped(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def must_not_wrap(inner):
        raise AssertionError("stdout wrapped without --result-file")

    monkeypatch.setattr(m, "_StdoutTee", must_not_wrap)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"


def test_result_file_matches_the_bytes_a_launcher_captures(tmp_path):
    """A real process with stdout on a pipe: the launcher's view of fd 1 and
    the file agree. Preflight error only; no model is needed for it."""
    result = tmp_path / "result.json"
    cp = subprocess.run(
        [sys.executable, "-m", "dirtywork", "run", "--repo", str(tmp_path / "nope"),
         "--result-file", str(result), "t"],
        capture_output=True, cwd=str(REPO_ROOT), timeout=120)
    assert cp.returncode == 2
    data = json.loads(result.read_text())
    assert data == {"exit_code": 2, "stdout": ""}
    assert cp.stdout == data["stdout"].encode()


@posix_bytes
def test_result_file_matches_the_bytes_of_a_completed_real_process(tmp_path):
    """A real process, a non-empty stdout on a pipe: what the launcher read
    from fd 1, byte for byte, is the file's `stdout`, and the process's exit
    status is the file's `exit_code`."""
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    server, _ = _start_fake_llm_server(DEFAULT_MODEL, [])     # every chat request answers "done"
    try:
        cp = subprocess.run(_real_run_argv(repo, server, "--result-file", str(result)),
                            env=_real_run_env(tmp_path), cwd=str(REPO_ROOT),
                            capture_output=True, timeout=120)
    finally:
        server.shutdown()
    assert result.exists(), cp.stderr.decode("utf-8", "replace")[-2000:]
    data = json.loads(result.read_text())
    assert cp.returncode == data["exit_code"] == 0, cp.stderr.decode("utf-8", "replace")[-2000:]
    assert cp.stdout == data["stdout"].encode()
    assert cp.stdout and json.loads(cp.stdout)["status"] == "completed"


class _BrokenPipe(io.StringIO):
    """The launcher closed its end: every write raises BrokenPipeError."""

    def write(self, text):
        raise BrokenPipeError(32, "Broken pipe")


def _closed_stream():
    """A closed stream: every write raises ValueError."""
    stream = io.StringIO()
    stream.close()
    return stream


@pytest.mark.parametrize("dead_stdout", [_BrokenPipe, _closed_stream, lambda: None],
                         ids=["broken-pipe", "closed", "absent"])
def test_result_file_survives_a_stdout_that_cannot_be_written(tmp_path, monkeypatch, dead_stdout):
    """The launcher is gone: stdout raises on every write, is closed, or is
    absent (sys.stdout is None when fd 1 was closed at start). The run still
    ends and the file holds its result. A tee that did not ignore each would
    let out BrokenPipeError, ValueError or AttributeError and write no file."""
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    with contextlib.redirect_stdout(dead_stdout()):
        rc = _run(m, repo, result)
    assert rc == 0
    data = json.loads(result.read_text())
    assert data["exit_code"] == 0 and data["stdout"].endswith("}\n")
    assert json.loads(data["stdout"])["status"] == "completed"
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_result_file.py` (expect `17 passed`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3128 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Review notes for this brief. Edits no test can see, to be checked in the byte replay: `_StdoutTee.__getattr__` and the `return len(text)` of `_StdoutTee.write` in `dirtywork/__main__.py`; the help string of `--result-file` (by reading only; no test reads a help string). The largest single block is 11,212 bytes; compare it byte for byte. The tee ignores `OSError` and `ValueError` and accepts an absent stdout. No test pins that an exception escaping `main` leaves no file. The file's mode is 0600, with sorted keys, indent 2 and a final newline from the shared writer.

#### Brief M1-W5a

Adds the cancel gate, `dirtywork/cancel.py`: an exception `RunCancelled` (a `KeyboardInterrupt`, so the runner's own interrupt path handles it), a gate that installs handlers for SIGTERM and SIGHUP only for signals the platform has, only on the main thread, never for a signal the process was started ignoring, remembers or raises a signal, and redelivers the first one under `run_once`. It also makes `run_capped` in `dirtywork/procs.py` kill its child when the wait is interrupted. No CLI behaviour changes except that kill; `cancel.py` is tested but not yet imported by `dirtywork/__main__.py`. It proves no acceptance sentence of issue #211 on its own; its own unit tests are its acceptance, and the "stop any in-flight preflight child" sentence is proven end to end in M1-W5b.

Files: `dirtywork/cancel.py` (new), `dirtywork/procs.py`, `tests/test_cancel.py` (new), `tests/test_procs.py`.

- [x] Dry run done: commit `6b38c25` on `c9f4477` (re-applied on 2026-12-09; was `f5d2c23`).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W4.
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Ledger row.
- [x] PR.
- [x] Contract and doc text by Claude in the same PR: none; the gate is not reachable from the CLI until M1-W5b.

Save as `brief-112-m1-w5a.txt` (22045 bytes, 4 pairs: 2 edits, 2 new files).

<!-- brief m1-w5a -->
```````text
Issue #211, brief M1-W5a. A new module `dirtywork/cancel.py` turns SIGTERM, and SIGHUP where the platform has it, into `RunCancelled` (a `KeyboardInterrupt`) behind a gate that can hold a signal until it is safe to raise. `run_capped` in `dirtywork/procs.py` now kills its child when an interrupt arrives after the child was started. Nothing imports `cancel` yet; the next brief wires it into `main`.

Touch ONLY these files: `dirtywork/cancel.py`, `dirtywork/procs.py`, `tests/test_cancel.py`, `tests/test_procs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Existing files (`dirtywork/procs.py`, `tests/test_procs.py`): NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given. New files (`dirtywork/cancel.py`, `tests/test_cancel.py`): write_file once each, with exactly the CONTENT below and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/cancel.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""Cancellation by signal for `dirtywork run` and `dirtywork resume` (issue #211).

SIGTERM, and SIGHUP where the platform has it, become RunCancelled, a
KeyboardInterrupt, so every path that already handles Ctrl-C (the runner loop,
subprocess.run's child cleanup) handles a cancel the same way. A gate decides
when the handler may raise:

  held      the handler only remembers the first signal; release() raises it
  raising   the handler holds the gate and raises RunCancelled, once

The gate starts held. Handlers are installed for the length of one main() call
and only from the main thread (signal.signal refuses any other); the previous
handlers are put back afterwards, because `dirtywork bench` calls main()
in-process. A signal that arrives ignored (as under nohup) stays ignored.

The run consumes the signal. A caller that runs main() in-process and has its
own reason to react to it (run_once, for `dirtywork bench`) calls
redeliver_received() afterwards.
"""
from __future__ import annotations

import signal
import threading
from contextlib import contextmanager

SIGNAL_NAMES = ("SIGTERM", "SIGHUP")


class RunCancelled(KeyboardInterrupt):
    """A cancel signal arrived. `exit_code` is the shell convention, 128 plus
    the signal number (143 for SIGTERM), used when nothing was created yet."""

    def __init__(self, signum: int):
        super().__init__(f"cancelled by {signal.Signals(signum).name}")
        self.signum = signum
        self.exit_code = 128 + signum


class _Gate:
    def __init__(self):
        self.held = True
        self.pending = None     # remembered while held; release() raises it
        self.first = None       # the first signal this gate received at all

    def on_signal(self, signum, frame):
        if self.first is None:
            self.first = signum
        if self.held:
            if self.pending is None:
                self.pending = signum
            return
        self.held = True
        raise RunCancelled(signum)

    def take(self):
        """Return the signal remembered while held, and forget it."""
        signum, self.pending = self.pending, None
        return signum


_active = None          # the gate of the innermost main() call on the main thread
_last_received = None   # what the gate that finished last received, for redeliver_received()


def _gate():
    """The active gate, for the main thread only. Signal handlers run there,
    so no other thread may hold, open or empty the gate."""
    if threading.current_thread() is threading.main_thread():
        return _active
    return None


def hold() -> None:
    """From now on a cancel signal is remembered, not raised."""
    gate = _gate()
    if gate is not None:
        gate.held = True


def release() -> None:
    """Let a cancel signal raise. One remembered while the gate was held is
    raised here, and the gate stays held afterwards."""
    gate = _gate()
    if gate is None:
        return
    # Open first, then take. A signal that lands between the two is raised by
    # the handler; in the other order it would stay remembered behind an open
    # gate and nothing would raise it.
    gate.held = False
    signum = gate.take()
    if signum is not None:
        gate.held = True
        raise RunCancelled(signum)


def redeliver_received() -> None:
    """Send this process, once more, the first signal that the gate which
    finished last received; do nothing if it received none. The handlers that
    were there before the run are back by now, so the signal meets them (by
    default it ends the process). For run_once: a SIGTERM must still stop
    `dirtywork bench`, after the case in flight has ended and cleaned up."""
    global _last_received
    signum, _last_received = _last_received, None
    if signum is not None:
        signal.raise_signal(signum)


@contextmanager
def signals_cancel_run():
    """Install the cancel handlers for one run, held; restore on exit."""
    global _active, _last_received
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    gate = _Gate()
    previous_gate, _active = _active, gate
    _last_received = None
    previous = {}
    try:
        for name in SIGNAL_NAMES:
            signum = getattr(signal, name, None)
            if signum is None or signal.getsignal(signum) is signal.SIG_IGN:
                continue
            previous[signum] = signal.signal(signum, gate.on_signal)
        yield
    finally:
        gate.held = True
        for signum, handler in previous.items():
            if handler is not None:
                signal.signal(signum, handler)
        _active = previous_gate
        _last_received = gate.first
`````

## PAIR 2
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 194-233 at the base; the nearest definition above the change is `run_capped` (line 181).

OLD:
`````text
    captured = bytearray()
    truncated = False
    lock = threading.Lock()

    def _drain() -> None:
        nonlocal truncated
        with proc.stdout:  # type: ignore[union-attr]
            for chunk in iter(lambda: proc.stdout.read(65536), b""):  # type: ignore[union-attr]
                with lock:
                    room = cap - len(captured)
                    if room > 0:
                        captured.extend(chunk[:room])
                    if len(chunk) > room:
                        truncated = True  # keep draining so the child never blocks

    reader = threading.Thread(target=_drain, daemon=True)
    reader.start()

    if stdin is not None:
        def _feed() -> None:
            try:
                proc.stdin.write(stdin)  # type: ignore[union-attr]
            except (BrokenPipeError, OSError):
                pass
            finally:
                try:
                    proc.stdin.close()  # type: ignore[union-attr]
                except OSError:
                    pass

        writer = threading.Thread(target=_feed, daemon=True)
        writer.start()
    else:
        writer = None

    timed_out = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
`````

NEW:
`````text
    try:
        captured = bytearray()
        truncated = False
        lock = threading.Lock()

        def _drain() -> None:
            nonlocal truncated
            with proc.stdout:  # type: ignore[union-attr]
                for chunk in iter(lambda: proc.stdout.read(65536), b""):  # type: ignore[union-attr]
                    with lock:
                        room = cap - len(captured)
                        if room > 0:
                            captured.extend(chunk[:room])
                        if len(chunk) > room:
                            truncated = True  # keep draining so the child never blocks

        reader = threading.Thread(target=_drain, daemon=True)
        reader.start()

        if stdin is not None:
            def _feed() -> None:
                try:
                    proc.stdin.write(stdin)  # type: ignore[union-attr]
                except (BrokenPipeError, OSError):
                    pass
                finally:
                    try:
                        proc.stdin.close()  # type: ignore[union-attr]
                    except OSError:
                        pass

            writer = threading.Thread(target=_feed, daemon=True)
            writer.start()
        else:
            writer = None

        timed_out = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
    except BaseException:
        # Ctrl-C or a cancel signal (issue #211) after the child was started.
        # It is in its own session or job, so nothing else will stop it: kill
        # it, then let the interrupt go on.
        _kill_tree(proc, tree, kill_group)
        raise
`````

## PAIR 3
FILE: tests/test_cancel.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""dirtywork.cancel: the SIGTERM/SIGHUP gate (issue #211). POSIX only."""
from __future__ import annotations

import functools
import os
import signal
import threading

import pytest

from dirtywork import cancel

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


@pytest.fixture
def sentinel():
    """Catch SIGTERM and SIGHUP while a test runs. A signal the code under
    test fails to handle lands here instead of killing pytest, and the
    handler's identity proves the previous handlers were put back."""
    seen = []

    def handler(signum, frame):
        seen.append(signum)

    handler.seen = seen
    previous = {s: signal.signal(s, handler) for s in (signal.SIGTERM, signal.SIGHUP)}
    yield handler
    for signum, old in previous.items():
        signal.signal(signum, old)


def no_escape(call):
    """Wrap a test, or a call such as main(): an interrupt that gets out of it
    becomes an AssertionError. pytest would take a KeyboardInterrupt for the
    user's own Ctrl-C and abort the whole session, naming no test."""
    @functools.wraps(call)
    def guarded(*args, **kwargs):
        try:
            return call(*args, **kwargs)
        except KeyboardInterrupt as e:
            raise AssertionError(f"{type(e).__name__} escaped: {e}") from None
    return guarded


@pytest.mark.parametrize("name,code", [("SIGTERM", 143), ("SIGHUP", 129)])
@no_escape
def test_released_gate_raises_run_cancelled_once(sentinel, name, code):
    signum = getattr(signal, name)
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled) as caught:
            signal.raise_signal(signum)
        assert isinstance(caught.value, KeyboardInterrupt)
        assert (caught.value.signum, caught.value.exit_code) == (signum, code)
        assert str(caught.value) == f"cancelled by {name}"
        signal.raise_signal(signum)          # the gate raised once: now only remembered
    assert sentinel.seen == []


@no_escape
def test_gate_starts_held_and_release_raises_the_first_remembered_signal(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)
        signal.raise_signal(signal.SIGHUP)
        with pytest.raises(cancel.RunCancelled) as caught:
            cancel.release()
        assert caught.value.signum == signal.SIGTERM
        signal.raise_signal(signal.SIGTERM)   # still held after raising


@no_escape
def test_release_raises_a_held_signal_once(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)   # held: remembered
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
        cancel.release()                      # forgotten: nothing to raise a second time
    assert sentinel.seen == []


@no_escape
def test_hold_defers_and_a_clean_release_reopens_the_gate(sentinel):
    with cancel.signals_cancel_run():
        cancel.release()
        cancel.hold()
        signal.raise_signal(signal.SIGTERM)
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
    with cancel.signals_cancel_run():
        cancel.release()
        cancel.hold()
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            signal.raise_signal(signal.SIGTERM)


@no_escape
def test_previous_handlers_are_restored_even_when_the_body_raises(sentinel):
    with pytest.raises(RuntimeError):
        with cancel.signals_cancel_run():
            assert signal.getsignal(signal.SIGTERM) is not sentinel
            assert signal.getsignal(signal.SIGHUP) is not sentinel
            raise RuntimeError("boom")
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
    cancel.hold()
    cancel.release()                          # no gate: both do nothing


@no_escape
def test_nested_gates_restore_the_outer_gate(sentinel):
    with cancel.signals_cancel_run():
        outer = signal.getsignal(signal.SIGTERM)
        with cancel.signals_cancel_run():
            cancel.release()
            with pytest.raises(cancel.RunCancelled):
                signal.raise_signal(signal.SIGTERM)
        assert signal.getsignal(signal.SIGTERM) == outer
        signal.raise_signal(signal.SIGTERM)   # the outer gate is still held
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
    assert signal.getsignal(signal.SIGTERM) is sentinel


def _use_a_gate_in_another_thread():
    """Enter a gate and call its functions off the main thread; return what
    went wrong there."""
    problems = []

    def body():
        installed = signal.getsignal(signal.SIGTERM)
        try:
            with cancel.signals_cancel_run():
                cancel.release()
                cancel.hold()
                if signal.getsignal(signal.SIGTERM) is not installed:
                    problems.append("handler replaced")
        except BaseException as e:
            problems.append(repr(e))

    thread = threading.Thread(target=body)
    thread.start()
    thread.join()
    return problems


@no_escape
def test_gate_is_not_installed_off_the_main_thread(sentinel):
    assert _use_a_gate_in_another_thread() == []
    assert signal.getsignal(signal.SIGTERM) is sentinel


@no_escape
def test_another_thread_leaves_the_main_threads_gate_alone(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)             # remembered by the main thread's gate
        assert _use_a_gate_in_another_thread() == []    # not raised there, not taken there
        signal.raise_signal(signal.SIGHUP)              # and the gate is still held
        with pytest.raises(cancel.RunCancelled) as caught:
            cancel.release()                            # still the main thread's to raise
        assert caught.value.signum == signal.SIGTERM
    with cancel.signals_cancel_run():
        cancel.release()
        assert _use_a_gate_in_another_thread() == []
        with pytest.raises(cancel.RunCancelled):
            signal.raise_signal(signal.SIGTERM)         # the other thread's hold() did not close the gate


@no_escape
def test_gate_skips_a_signal_the_platform_lacks(sentinel, monkeypatch):
    hup = signal.SIGHUP
    monkeypatch.delattr(signal, "SIGHUP")
    with cancel.signals_cancel_run():
        assert signal.getsignal(signal.SIGTERM) is not sentinel
        assert signal.getsignal(hup) is sentinel      # untouched


@no_escape
def test_gate_leaves_an_ignored_signal_ignored(sentinel):
    signal.signal(signal.SIGHUP, signal.SIG_IGN)       # as under nohup
    with cancel.signals_cancel_run():
        cancel.release()
        assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
        signal.raise_signal(signal.SIGHUP)             # ignored: nothing raised
    assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN


@no_escape
def test_redeliver_received_sends_the_first_signal_to_the_previous_handler_once(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGHUP)              # held, never raised, dropped by the run
        signal.raise_signal(signal.SIGTERM)
    assert sentinel.seen == []
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGHUP]             # the first one, to the handler that was there before
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGHUP]             # once
    with cancel.signals_cancel_run():
        pass
    cancel.redeliver_received()                         # a gate that received nothing hands nothing on
    assert sentinel.seen == [signal.SIGHUP]


@no_escape
def test_redeliver_received_also_covers_a_signal_that_was_raised(sentinel):
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            signal.raise_signal(signal.SIGTERM)
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGTERM]


@pytest.mark.parametrize("when", ["before", "after"])
@no_escape
def test_release_does_not_lose_a_signal_that_lands_inside_it(sentinel, monkeypatch, when):
    take = cancel._Gate.take

    def take_with_a_signal_beside_it(gate):
        if when == "before":
            signal.raise_signal(signal.SIGTERM)
        signum = take(gate)
        if when == "after":
            signal.raise_signal(signal.SIGTERM)
        return signum

    with cancel.signals_cancel_run():
        monkeypatch.setattr(cancel._Gate, "take", take_with_a_signal_beside_it)
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
        monkeypatch.undo()
        signal.raise_signal(signal.SIGTERM)             # raised once: held again
        with pytest.raises(cancel.RunCancelled):
            cancel.release()                            # and that one was remembered
    assert sentinel.seen == []


@no_escape
def test_a_new_gate_forgets_what_an_earlier_gate_received(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)             # received, and nobody asked for it again
    with cancel.signals_cancel_run():
        cancel.redeliver_received()                     # nothing to hand on: it was the earlier run's
        cancel.release()                                # and nothing is remembered: the gate just opens
    assert sentinel.seen == []


@no_escape
def test_a_signal_while_the_handlers_are_put_back_is_only_remembered(sentinel, monkeypatch):
    restore = signal.signal

    def signal_then_restore(signum, handler):
        signal.raise_signal(signum)                     # meets the gate's handler just before it goes
        return restore(signum, handler)

    with cancel.signals_cancel_run():
        cancel.release()                                # the gate is raising when the body ends
        monkeypatch.setattr(signal, "signal", signal_then_restore)
    monkeypatch.undo()
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
    assert sentinel.seen == []
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGTERM]            # the first of the two, handed on
`````

## PAIR 4
FILE: tests/test_procs.py
KIND: edit_file
old is lines 59-60 at the base; the nearest definition above the change is `test_run_capped_stdin_is_devnull_by_default` (line 57).

OLD:
`````text
    assert result.output.strip() == b"got:"
    assert result.timed_out is False
`````

NEW:
`````text
    assert result.output.strip() == b"got:"
    assert result.timed_out is False


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
def test_run_capped_kills_the_child_when_the_wait_is_interrupted(monkeypatch):
    import signal
    spawned = []

    class InterruptedWait(subprocess.Popen):
        def wait(self, timeout=None):
            if not spawned:
                spawned.append(self)
                raise KeyboardInterrupt
            return super().wait(timeout=timeout)

    monkeypatch.setattr(procs.subprocess, "Popen", InterruptedWait)
    with pytest.raises(KeyboardInterrupt):
        run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
def test_run_capped_kills_the_child_when_interrupted_before_the_wait(monkeypatch):
    # the interrupt lands between the spawn and the wait
    import signal
    import threading
    spawned = []
    fired = []
    real_start = threading.Thread.start

    class Recorded(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            spawned.append(self)

    def start(self):
        if not fired:
            fired.append(1)
            raise KeyboardInterrupt
        return real_start(self)

    monkeypatch.setattr(procs.subprocess, "Popen", Recorded)
    monkeypatch.setattr(procs.threading.Thread, "start", start)
    with pytest.raises(KeyboardInterrupt):
        run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL
    spawned[0].stdout.close()
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_cancel.py tests/test_procs.py` (expect `42 passed, 2 skipped`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3147 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Review notes for this brief. Edits no test can see, to be checked in the byte replay: the `if handler is not None:` guard when the old handlers are put back (`dirtywork/cancel.py`); the re-indented block of about 40 lines in `run_capped` (`dirtywork/procs.py`), where a slip of whitespace that still parses is invisible to every test (by reading, no mutant). The largest single block is 10,160 bytes. After the first signal is raised every later SIGTERM or SIGHUP is only remembered. `tests/test_cancel.py` defines the `sentinel` fixture that M1-W5b's tests import.

#### Brief M1-W5a-fix

A review fix for PR #233, stacked on M1-W5a (this brief was run after M1-W5a and before M1-W5b). An external review found (priority P2) that `run_capped` in `dirtywork/procs.py` starts its child-killing cleanup only after `_spawn()` has returned, so a SIGTERM or SIGHUP that lands while `subprocess.Popen` is starting the child escapes and the child keeps running. The brief makes `cancel.hold()` report whether the gate was open, and makes `run_capped` hold the gate across the spawn and release it inside the `try` that kills the child tree. It adds 3 tests. It does not cover Ctrl-C (SIGINT), which does not go through the gate.

Files: `dirtywork/cancel.py`, `dirtywork/procs.py`, `tests/test_procs.py`.

- [x] Dry run done: commit `fb848b5` on `ce2535a` (scratch clone, not in the repository).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W5a (`--branch-from @issue-211-brief-m1-w5a-a-1210081447-4bfafd96`).
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Red check: the new tests fail on the unfixed code (2 failed, 26 passed, 2 skipped).
- [x] Ledger: `docs/superpowers/bench/2026-12-11-issue-112-m1-w5a-fix-ledger.md`.
- [x] PR: committed on the PR #233 branch.
- [x] Contract and doc text by Claude in the same PR: none.

Save as `brief-112-m1-w5a-fix.txt` (7150 bytes, 5 edit pairs, 0 new files).

<!-- brief m1-w5a-fix -->
```````text
Issue #211, brief M1-W5a-fix (a review fix for PR #233). `run_capped` in `dirtywork/procs.py` kills its child only when the interrupt arrives after `_spawn` has returned; a cancel signal that lands while `subprocess.Popen` is still starting the child escapes, and the child keeps running. This brief makes `cancel.hold()` report whether the gate was open, and makes `run_capped` hold the gate across the spawn so the signal is raised inside the `try` that kills the child tree.

Touch ONLY these files: `dirtywork/cancel.py`, `dirtywork/procs.py`, `tests/test_procs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/procs.py`, not `/work/dirtywork/procs.py`.
All files already exist: NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 73-77 at the base; the nearest definition above the change is `hold` (line 73).

OLD:
`````text
def hold() -> None:
    """From now on a cancel signal is remembered, not raised."""
    gate = _gate()
    if gate is not None:
        gate.held = True
`````

NEW:
`````text
def hold() -> bool:
    """From now on a cancel signal is remembered, not raised. Return whether
    the gate was open, so a caller that holds only for a short section knows
    to release() after it (and not to open a gate someone else held)."""
    gate = _gate()
    if gate is None:
        return False
    was_open = not gate.held
    gate.held = True
    return was_open
`````

## PAIR 2
FILE: dirtywork/procs.py
KIND: edit_file
old is line 8 at the base.

OLD:
`````text
from . import osfs
`````

NEW:
`````text
from . import cancel, osfs
`````

## PAIR 3
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 189-194 at the base; the nearest definition above the change is `run_capped` (line 181).

OLD:
`````text
    spawned = _spawn(argv, cwd=cwd, env=env, stdin=stdin, kill_group=kill_group)
    if isinstance(spawned, Captured):
        return spawned
    proc, tree = spawned

    try:
`````

NEW:
`````text
    # Issue #211: from the fork inside Popen until the try below owns the
    # child, a cancel must not raise -- the child would have no owner and,
    # in its own session or job, would outlive the run. Hold it across the
    # handoff; it is raised inside the try, where the tree is killed. A
    # Ctrl-C does not go through the gate, so it is not held here.
    reopen = cancel.hold()
    try:
        spawned = _spawn(argv, cwd=cwd, env=env, stdin=stdin, kill_group=kill_group)
    except BaseException:
        if reopen:
            cancel.release()
        raise
    if isinstance(spawned, Captured):
        if reopen:
            cancel.release()                # nothing was started: nothing to kill
        return spawned
    proc, tree = spawned

    try:
        if reopen:
            cancel.release()                # a cancel held during the spawn raises here
`````

## PAIR 4
FILE: tests/test_procs.py
KIND: edit_file
old is line 11 at the base.

OLD:
`````text
from dirtywork.procs import Captured, MAX_CAPTURE_BYTES, run_capped, _spawn_windows, _kill_tree, _Tree, _fail
`````

NEW:
`````text
from dirtywork.procs import Captured, MAX_CAPTURE_BYTES, run_capped, _spawn_windows, _kill_tree, _Tree, _fail

from .test_cancel import sentinel  # noqa: F401  (fixture)
`````

## PAIR 5
FILE: tests/test_procs.py
KIND: edit_file
old is line 106 at the base; the nearest definition above the change is `start` (line 95), inside `test_run_capped_kills_the_child_when_interrupted_before_the_wait` (line 82).

OLD:
`````text
    spawned[0].stdout.close()
`````

NEW:
`````text
    spawned[0].stdout.close()


@pytest.mark.skipif(os.name == "nt", reason="POSIX fork and process groups")
def test_a_cancel_during_the_spawn_handoff_still_kills_the_child(monkeypatch, sentinel):
    # A real SIGTERM, sent by the forked child before it execs: it lands while
    # Popen waits for the exec, before run_capped holds the child.
    import signal
    from dirtywork import cancel
    parent = os.getpid()
    spawned = []

    def signal_the_parent_then_exec():
        os.kill(parent, signal.SIGTERM)
        time.sleep(0.2)

    class SignalledDuringSpawn(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            kwargs["preexec_fn"] = signal_the_parent_then_exec
            try:
                super().__init__(*args, **kwargs)
            finally:
                spawned.append(self)

    monkeypatch.setattr(procs.subprocess, "Popen", SignalledDuringSpawn)
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL
    spawned[0].stdout.close()
    assert sentinel.seen == []


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
def test_a_cancel_right_after_popen_returns_still_kills_the_child(monkeypatch, sentinel):
    import signal
    from dirtywork import cancel
    spawned = []

    class SignalledAfterSpawn(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            spawned.append(self)
            signal.raise_signal(signal.SIGTERM)

    monkeypatch.setattr(procs.subprocess, "Popen", SignalledAfterSpawn)
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL
    spawned[0].stdout.close()


def test_run_capped_leaves_the_gate_as_it_found_it(sentinel):
    import signal
    from dirtywork import cancel
    with cancel.signals_cancel_run():
        cancel.release()
        run_capped([sys.executable, "-c", "pass"], timeout=10)
        with pytest.raises(cancel.RunCancelled):        # still open: a cancel raises
            signal.raise_signal(signal.SIGTERM)
    with cancel.signals_cancel_run():
        cancel.hold()
        run_capped([sys.executable, "-c", "pass"], timeout=10)
        signal.raise_signal(signal.SIGTERM)             # still held: remembered, not raised
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_cancel.py tests/test_procs.py` (expect `45 passed, 2 skipped`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3151 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

#### Brief M1-W5b

Wires the gate into `dirtywork/__main__.py` by launch phase, as the rulings and the dry-run choices above define them: a SIGTERM or SIGHUP before a slug exits 128 plus the signal number (143 for SIGTERM) with nothing created and no stdout JSON; from the slug until the sandbox has started the signal is held, then the run ends `interrupted` with the JSON and the worktree kept; after `run.json`, before and during the runner loop, the same, with the container cleaned up; a sandbox that fails to start while a signal is held ends `sandbox_error` and removes the run's own worktree and branch; Ctrl-C after `run.json` ends `interrupted` and before the sandbox started removes the run's own worktree; a signal while the run is ending changes nothing; `run_once` (used by `dirtywork bench`) hands the first signal on afterwards. `_fail_run` and `_fail_setup` record the outcome before writing stderr. Since the amendment of 2026-12-10 (D55, ruled by Jim on spec question 39, "Accept the tolerant-stderr proposal for question 39"), `main()` installs for the whole of `run` and `resume` one tolerant stderr, `_TolerantStream` in `dirtywork/__main__.py`: its `write` and `flush` ignore `OSError` and `ValueError`, it drops the text when there is no underlying stream, other attributes pass through to the inner stream, and the previous `sys.stderr` is back when `main` returns or raises. So, by design, no stderr write on the run path can stop the run record, the JSON, the result file or, in Docker mode, the export (shown for `docker.py:474` and `:472`; `docker.py:465`, `export.py:382` and `export.py:451` on a dead terminal are not verified). It replaces the per-call helpers of the first version (D28, ruled 2026-12-09); their call lines are plain `_err(...)` and prints again, and D28's requirement still holds. It proves acceptance sentence 3 of issue #211, with the choices listed in the opening of this section, accepted 2026-12-09 (D55: ruled 2026-12-10). In the suite this is shown against a fake `DockerSandbox`; on a real Docker daemon case X of the SIGHUP check, which failed on `ec703f4`, passes on `51d586a` (see "Dry run").

Files: `dirtywork/__main__.py`, `tests/test_signals.py` (new), `tests/test_signals_loop.py` (new), `tests/test_signals_start.py` (new), `tests/test_signals_stderr.py` (new).

- [x] Dry run done: commit `51d586a` on `6b38c25` (rebuilt on 2026-12-10 for spec question 39; was `ec703f4` from 2026-12-09 and `c53a82d` before).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W5a.
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Real-Docker SIGHUP check on the worker's result, before the result is accepted (Jim, 2026-12-09); this plan runs it before any verdict is recorded: `python3 /private/tmp/claude-501/s/578456875615/scratchpad/m1/sighup/sighup_check.py <tree>` on a tree that holds the result, with the image `dirtywork-worker-pytest:0.14` local (the script is in the scratchpad, not in the repository; copy it somewhere durable first, and read its options in "Dry run"). Cases A to F and X must pass. Case X failed on `ec703f4` and passes on the dry-run tree `51d586a` since 2026-12-10, after Jim ruled on spec question 39 (see "Dry run"), so a failing case on the worker's result is a finding; record the result as it is, and do not record `accept` for M1-W5b while a case fails. Check that nothing named for the check is left in Docker afterwards.
- [x] Ledger row.
- [x] PR.
- [x] Contract text by Claude in the same PR: replace the parenthesis at lines 507 to 509 of `machine-contract.md` (as read at `f272abe`) and qualify lines 461 to 467. Exit `1`: an interrupt, Ctrl-C or SIGTERM or SIGHUP, ends the run `interrupted` with the same JSON from the moment `run.json` exists (a Ctrl-C in the last moments, after the final `run.json` update, is still a traceback as at base), the container removed, and the worktree kept, except that Ctrl-C before the sandbox started removes a new run's own worktree and branch, and a sandbox that fails to start ends `sandbox_error` with them removed; any other error before the sandbox has started keeps its own status (`model_error`), and a preflight refusal while a signal is held still exits `2`. Exit `128 + N` (143 for SIGTERM, 129 for SIGHUP): the signal came before the run had a slug; nothing created, nothing on stdout; a `--branch-from @<slug>` snapshot that had started is completed first and its commit stays. Once a slug exists the signal is held until the sandbox has started. A signal that arrives while the run is already writing its result does not change the result. Handlers are installed only for signals the platform has, only for `run` and `resume` on the main thread, and a signal the process was started ignoring (as under `nohup`) stays ignored. A signal that arrives before the handlers are installed, early in process start, ends the process by the signal with no file; the length of that interval is not guaranteed. With `--result-file`, a cancel before a slug does write the file (`exit_code` 143 or 129, empty `stdout`); the last-resort exit path of `main` (a cancel that escapes every phase, exit 128 + N) writes none. A second signal after the first changes nothing. If stderr cannot be written (a hung-up terminal), `run` and `resume` carry on, because every stderr write goes to a stream that ignores a failed write: the run is still recorded and finished, the JSON goes to stdout, the result file holds the result and, in Docker mode, a hang-up in the runner loop still exports the worker's files (a stderr closed at start gets no text at all, so stdout is the one JSON object); after a failed write to a hung-up terminal the process exit status is 120 whatever the command returned (with a stderr closed at start it is the command's own code; a `resume` with a closed stderr is not verified), and the result file holds the real code (host mode measured on 2026-12-09; the tolerant stderr and the Docker export on a hang-up through a shell, including a hang-up that reaches the whole process group, checked on 2026-12-10; a `finalize()` that fails for another reason before the export can still lose the work, see "Still open", item 9). Also stale after this brief: `docs/transcript-schema.md` 293 (`interrupted` is described as "Ctrl-C during the loop"), line number read at `6903a10` and to be re-read. Add the needle `SIGTERM`.

Save as `brief-112-m1-w5b.txt` (67334 bytes, 20 pairs: 16 edits, 4 new files).

<!-- brief m1-w5b -->
```````text
Issue #211, brief M1-W5b. Wires the cancel gate into `dirtywork/__main__.py` by launch phase. Before a slug exists a SIGTERM exits 143 with nothing created; from the slug until the sandbox has started the signal is held; after that it ends the run as `interrupted` with the JSON on stdout, the worktree kept and the container removed. A run interrupted before its sandbox started rolls back the worktree it owns, and a stderr that can no longer be written does not lose the result.

Touch ONLY these files: `dirtywork/__main__.py`, `tests/test_signals.py`, `tests/test_signals_loop.py`, `tests/test_signals_start.py`, `tests/test_signals_stderr.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Existing files (`dirtywork/__main__.py`): NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given. New files (`tests/test_signals.py`, `tests/test_signals_loop.py`, `tests/test_signals_start.py`, `tests/test_signals_stderr.py`): write_file once each, with exactly the CONTENT below and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 25 at the base.

OLD:
`````text
from . import __version__
`````

NEW:
`````text
from . import __version__
from . import cancel
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 347-354 at the base; the nearest definition above the change is `_resolve_branch_from` (line 307).

OLD:
`````text
        if host_worktree_dirty(worktree):
            try:
                sha = snapshot_worktree(worktree, branch, f"wip: dirtywork run {slug}")
            except WorkspaceError as e:
                raise PreflightFailure(str(e))
            if sha:
                print(f"snapshot {sha} on {branch} (from @{slug})", file=sys.stderr)
    return branch, slug
`````

NEW:
`````text
        if host_worktree_dirty(worktree):
            # Issue #211: the snapshot moves the source branch and then
            # refreshes its index. A cancel must not land between the two: it
            # is held here and raised below, once the snapshot is whole.
            cancel.hold()
            try:
                sha = snapshot_worktree(worktree, branch, f"wip: dirtywork run {slug}")
            except WorkspaceError as e:
                raise PreflightFailure(str(e))
            if sha:
                print(f"snapshot {sha} on {branch} (from @{slug})", file=sys.stderr)
            cancel.release()
    return branch, slug


def _new_slug(task: str) -> str:
    """Make the run's slug, and hold cancellation from here (issue #211).
    Before a slug exists a SIGTERM or SIGHUP ends the command with nothing
    created. Once it exists the signal is remembered, the worktree and
    run.json are written whole, and the run then ends `interrupted`. An error
    in that window keeps its own outcome: the remembered signal changes nothing."""
    cancel.hold()
    return make_slug(task, datetime.now())
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 365 at the base; the nearest definition above the change is `_workspace_new` (line 357).

OLD:
`````text
    slug = make_slug(args.task, datetime.now())
`````

NEW:
`````text
    slug = _new_slug(args.task)
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 480-481 at the base; the nearest definition above the change is `_build_sandbox` (line 457).

OLD:
`````text
            sandbox.start(ctx.worktree, ctx.repo, ctx.slug, ctx.base_commit, branch=ctx.branch, seed_from_worktree=ctx.seed_from_worktree)
        except Exception:
`````

NEW:
`````text
            sandbox.start(ctx.worktree, ctx.repo, ctx.slug, ctx.base_commit, branch=ctx.branch, seed_from_worktree=ctx.seed_from_worktree)
        except BaseException:
`````

## PAIR 5
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 682-685 at the base; the nearest definition above the change is `_fail_setup` (line 685).

OLD:
`````text
    return result.status


def _fail_setup(e: Exception, ctx: RunContext, *, run_dir, transcript, transcript_path) -> int:
`````

NEW:
`````text
    return result.status


def _roll_back_worktree(ctx: RunContext) -> None:
    """Remove the worktree and branch this run created, for a run that ends
    before its sandbox started: nothing ran in it, so there is nothing to keep
    and nothing to resume. A resume works in the prior run's worktree, which it
    does not own and never removes."""
    if ctx.owns_worktree:
        remove_worktree(ctx.repo, ctx.slug)


def _fail_setup(e: Exception, ctx: RunContext, *, run_dir, transcript, transcript_path) -> int:
`````

## PAIR 6
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 697-709 at the base; the nearest definition above the change is `_fail_setup` (line 685).

OLD:
`````text
    if ctx.owns_worktree:
        remove_worktree(ctx.repo, ctx.slug)
    _err(message)
    _update_run_json(run_dir, status="sandbox_error", **contract)
    print(json.dumps(_emit_result(
        status="sandbox_error", worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=None, usage={}, final_message=message, base_commit=ctx.base_commit,
        resumed_from=ctx.resumed_from, provider=ctx.provider, **contract,
    ), indent=2))
    return 1


def _fail_run(e: Exception, ctx: RunContext, *, sandbox, sandbox_started: bool, transcript,
`````

NEW:
`````text
    _roll_back_worktree(ctx)
    _update_run_json(run_dir, status="sandbox_error", **contract)
    _err(message)
    print(json.dumps(_emit_result(
        status="sandbox_error", worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=None, usage={}, final_message=message, base_commit=ctx.base_commit,
        resumed_from=ctx.resumed_from, provider=ctx.provider, **contract,
    ), indent=2))
    return 1


def _fail_run(e: BaseException, ctx: RunContext, *, sandbox, sandbox_started: bool, transcript,
`````

## PAIR 7
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 721 at the base; the nearest definition above the change is `_fail_run` (line 709).

OLD:
`````text
    if isinstance(e, SandboxError):
`````

NEW:
`````text
    if isinstance(e, KeyboardInterrupt):
        # Issue #211: a cancel signal (cancel.RunCancelled) or Ctrl-C outside
        # the runner loop. The same status the loop's own interrupt path records.
        fail_status, message = "interrupted", str(e) or "interrupted"
    elif isinstance(e, SandboxError):
`````

## PAIR 8
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 745-754 at the base; the nearest definition above the change is `_fail_run` (line 709).

OLD:
`````text
            pass
    _err(message)

    run_json_fields = dict(contract, status=fail_status)
    extra_fields = dict(contract, base_commit=ctx.base_commit,
                        resumed_from=ctx.resumed_from)
    if export_status is not None:
        run_json_fields["export_status"] = export_status
        extra_fields["export_status"] = export_status
    _update_run_json(run_dir, **run_json_fields)
`````

NEW:
`````text
            pass

    run_json_fields = dict(contract, status=fail_status)
    extra_fields = dict(contract, base_commit=ctx.base_commit,
                        resumed_from=ctx.resumed_from)
    if export_status is not None:
        run_json_fields["export_status"] = export_status
        extra_fields["export_status"] = export_status
    _update_run_json(run_dir, **run_json_fields)
    _err(message)
`````

## PAIR 9
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 895 at the base; the nearest definition above the change is `_workspace_resume` (line 887).

OLD:
`````text
    slug = make_slug(prior["task"], datetime.now())
`````

NEW:
`````text
    slug = _new_slug(prior["task"])
`````

## PAIR 10
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 922-923 at the base; the nearest definition above the change is `_execute` (line 916).

OLD:
`````text
        if ctx.owns_worktree:
            remove_worktree(ctx.repo, ctx.slug)
`````

NEW:
`````text
        _roll_back_worktree(ctx)
`````

## PAIR 11
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 941-955 at the base; the nearest definition above the change is `_execute` (line 916).

OLD:
`````text
    runner = None
    try:
        if args.run_info_file is not None:
            _write_run_info(args.run_info_file, ctx, run_dir=run_dir,
                            transcript_path=transcript_path)
        transcript = Transcript(transcript_path)  # constructed BEFORE the sandbox so sandbox_reset events reach it
        sandbox, sandbox_info = _build_sandbox(
            args, ctx=ctx, run_dir=run_dir, transcript=transcript
        )
        sandbox_started = True
        policy_context = policy_context_for(ctx.sandbox_mode, ctx.worktree)

        registry = default_registry(transcript=transcript)

        def finalize():
`````

NEW:
`````text
    runner = None
    result = None
    try:
        if args.run_info_file is not None:
            _write_run_info(args.run_info_file, ctx, run_dir=run_dir,
                            transcript_path=transcript_path)
        transcript = Transcript(transcript_path)  # constructed BEFORE the sandbox so sandbox_reset events reach it
        sandbox, sandbox_info = _build_sandbox(
            args, ctx=ctx, run_dir=run_dir, transcript=transcript
        )
        sandbox_started = True
        # Issue #211: a SIGTERM or SIGHUP held since the slug was made is
        # raised here. run.json exists and the sandbox is whole and bound, so
        # the run can end `interrupted` with its JSON and a clean teardown.
        cancel.release()
        policy_context = policy_context_for(ctx.sandbox_mode, ctx.worktree)

        registry = default_registry(transcript=transcript)

        def finalize():
            cancel.hold()   # the run is ending: a late signal must not cut the export or replace the status
`````

## PAIR 12
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1010-1019 at the base; the nearest definition above the change is `finalize` (line 955), inside `_execute` (line 916).

OLD:
`````text
        result = runner.run(system_prompt, ctx.task)
        if result.extra.get("changed_reason"):
            print(f"dirtywork: change guard off: {result.extra['changed_reason']}", file=sys.stderr)
    except Exception as e:
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            return _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
                                transcript_path=transcript_path)
        return _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                          transcript=transcript, run_dir=run_dir,
                          transcript_path=transcript_path, runner=runner)
`````

NEW:
`````text
        result = runner.run(system_prompt, ctx.task)
        cancel.hold()
        if result.extra.get("changed_reason"):
            print(f"dirtywork: change guard off: {result.extra['changed_reason']}", file=sys.stderr)
    except Exception as e:
        cancel.hold()   # the error is the outcome: a signal, held before it or arriving now, changes nothing
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            return _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
                                transcript_path=transcript_path)
        return _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                          transcript=transcript, run_dir=run_dir,
                          transcript_path=transcript_path, runner=runner)
    except KeyboardInterrupt as e:
        # A cancel signal or Ctrl-C outside the runner loop (the loop handles
        # its own). With no result yet, end `interrupted` through the one
        # failure path. With a result, the run already ended: keep it.
        cancel.hold()
        if result is None:
            if not sandbox_started:
                # A Ctrl-C before the sandbox started: still `interrupted`, but
                # the worktree is rolled back as on a setup failure. In Docker
                # mode it holds no checkout yet, and a resume would mirror that.
                # SIGTERM and SIGHUP never get here: they are held until the sandbox is whole.
                _roll_back_worktree(ctx)
            return _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                              transcript=transcript, run_dir=run_dir,
                              transcript_path=transcript_path, runner=runner)
`````

## PAIR 13
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1280-1302 at the base; the nearest definition above the change is `_StdoutTee` (line 1280).

OLD:
`````text
class _StdoutTee:
    """A pass-through for sys.stdout that also keeps what was written, so
    --result-file can hold exactly the text this invocation printed. If stdout
    itself can no longer be written (the launcher closed its pipe, the terminal
    hung up, the stream is closed) or is absent (sys.stdout is None when fd 1
    was closed at start), the text is still kept and the run goes on: that is
    the case the file exists for."""

    def __init__(self, inner):
        self._inner = inner
        self._parts = []

    def write(self, text):
        self._parts.append(text)
        if self._inner is not None:
            try:
                self._inner.write(text)
            except (OSError, ValueError):
                pass
        return len(text)

    def __getattr__(self, name):
        return getattr(self._inner, name)
`````

NEW:
`````text
class _TolerantStream:
    """A pass-through for a text stream whose writes never fail the run. If the
    stream can no longer be written (the launcher closed its pipe, the terminal
    hung up, the stream is closed) or is absent (the standard stream is None
    when its fd was closed at start), the text is dropped and the run goes on.
    Everything else (isatty, fileno, encoding) is the inner stream's."""

    def __init__(self, inner):
        self._inner = inner

    def write(self, text):
        if self._inner is not None:
            try:
                self._inner.write(text)
            except (OSError, ValueError):
                pass
        return len(text)

    def flush(self):
        if self._inner is not None:
            try:
                self._inner.flush()
            except (OSError, ValueError):
                pass

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _StdoutTee(_TolerantStream):
    """_TolerantStream for sys.stdout that also keeps what was written, so
    --result-file can hold exactly the text this invocation printed: that is
    the case the file exists for when stdout is gone."""

    def __init__(self, inner):
        super().__init__(inner)
        self._parts = []

    def write(self, text):
        self._parts.append(text)
        return super().write(text)
`````

## PAIR 14
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 1349 at the base; the nearest definition above the change is `run_once` (line 1333).

OLD:
`````text
                               f"{err_buf.getvalue().strip()}") from None
`````

NEW:
`````text
                               f"{err_buf.getvalue().strip()}") from None
    # Issue #211: the run consumed a SIGTERM or SIGHUP to end cleanly. This
    # caller is `dirtywork bench`, which that signal must still stop: send it
    # again now that the case has cleaned up and the old handlers are back.
    cancel.redeliver_received()
`````

## PAIR 15
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1371-1376 at the base; the nearest definition above the change is `main` (line 1357).

OLD:
`````text
    return _with_result_file(args)


def _run_or_resume(args) -> int:
    """The body of `run` and `resume`: preflight (exit 2), then _execute."""
    try:
`````

NEW:
`````text
    # A run survives SIGHUP (issue #211), so on a terminal that is gone every
    # stderr write raises: for the whole of run and resume the stream is tolerant.
    with contextlib.redirect_stderr(_TolerantStream(sys.stderr)):
        with cancel.signals_cancel_run():
            try:
                return _with_result_file(args)
            except cancel.RunCancelled as e:
                # Last resort: the signal landed in one of the few-instruction
                # windows no phase owns. Never let it out of main() as a traceback.
                return e.exit_code


def _run_or_resume(args) -> int:
    """The body of `run` and `resume`: preflight (exit 2), then _execute."""
    try:
        cancel.release()        # handlers were installed held; from here a cancel raises
`````

## PAIR 16
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1386-1388 at the base; the nearest definition above the change is `_run_or_resume` (line 1374).

OLD:
`````text
    except (PreflightFailure, WorkspaceError) as e:
        _err(str(e))
        return 2
`````

NEW:
`````text
    except (PreflightFailure, WorkspaceError) as e:
        cancel.hold()
        _err(str(e))
        return 2
    except cancel.RunCancelled as e:
        # Before a slug exists: nothing was created and nothing is printed.
        return e.exit_code
`````

## PAIR 17
FILE: tests/test_signals.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""SIGTERM and SIGHUP by launch phase, through main() (issue #211): from before
a slug exists up to the runner loop; tests/test_signals_loop.py goes on from
there. POSIX only. No real Docker, no model: host mode with a scripted
provider, or the fake DockerSandbox. Signals are sent with signal.raise_signal
from a faked step."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from dirtywork import procs
from dirtywork.procs import Captured
from dirtywork.sandbox import RunArtifacts, SandboxError
from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox

from .provider_doubles import text_body, tool_call_body
from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_main import (_ScriptedClient, _docker_mode_scaffold, _fake_docker_sandbox_class,
                        _first_run, _host_repo, _install_host_harness, _read_only_run_json)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

BOTH = [("SIGTERM", 143), ("SIGHUP", 129)]


def _host_argv(repo, *extra):
    return ["run", "--repo", str(repo), "--sandbox", "none", *extra, "some task"]


def _signal_once(name="SIGTERM"):
    """A callable that sends this process the signal the first time it runs."""
    fired = []

    def fire(*args, **kwargs):
        if not fired:
            fired.append(1)
            signal.raise_signal(getattr(signal, name))

    return fire


def _signal_then(original, name="SIGTERM"):
    """`original`, preceded by one signal: the step itself still completes."""
    fire = _signal_once(name)

    def wrapped(*args, **kwargs):
        fire()
        return original(*args, **kwargs)

    return wrapped


def _ctrl_c(*args, **kwargs):
    raise KeyboardInterrupt


def _ctrl_c_noting_worktrees(repo, present):
    """A Ctrl-C that first notes which worktrees exist at the moment it lands."""
    def fire(*args, **kwargs):
        present.extend(sorted(p.name for p in (repo / ".worktrees").iterdir()))
        raise KeyboardInterrupt

    return fire


def _start_failure(name=None):
    """A sandbox start that fails. With `name`, that signal arrives first: it
    is held, because the sandbox is not whole yet."""
    def start(*args, **kwargs):
        if name is not None:
            signal.raise_signal(getattr(signal, name))
        raise SandboxError("boom at start")

    return start


class _DeadStderr:
    """A stderr whose every write and flush fails, as on a terminal that hung
    up. on_write, if given, is called with the text before the failure."""

    def __init__(self, exc, on_write=None):
        self._exc = exc
        self._on_write = on_write

    def write(self, text):
        if self._on_write:
            self._on_write(text)
        raise self._exc

    def flush(self):
        raise self._exc


_DEAD = [OSError(5, "Input/output error"), ValueError("I/O operation on closed file")]


def _stderr_gone(monkeypatch, tmp_path):
    """Make stderr fail as on a terminal that hung up. Returns a list that
    receives run.json's status (None before it exists) at each failed write."""
    recorded = []

    def note(text):
        found = list((tmp_path / "runs").rglob("run.json"))
        recorded.append(json.loads(found[0].read_text())["status"] if found else None)

    monkeypatch.setattr(sys, "stderr", _DeadStderr(OSError(5, "Input/output error"), note))
    return recorded


def _assert_ended_interrupted(payload, rc):
    """Exit 1, with `interrupted` on stdout, in run.json and as the one run_end."""
    assert rc == 1
    assert payload["status"] == "interrupted"
    run_dir = Path(payload["run_dir"])
    assert json.loads((run_dir / "run.json").read_text())["status"] == "interrupted"
    events = [json.loads(line) for line in Path(payload["transcript"]).read_text().splitlines()]
    assert [e["event"] for e in events].count("run_end") == 1
    assert events[-1]["event"] == "run_end" and events[-1]["status"] == "interrupted"
    return events


def _assert_interrupted(payload, rc):
    events = _assert_ended_interrupted(payload, rc)
    assert Path(payload["worktree"]).is_dir()                 # the worktree is preserved
    return events


def _branches(repo, name):
    listed = subprocess.run(["git", "-C", str(repo), "branch", "--list", name,
                             "--format=%(refname:short)"], capture_output=True, text=True)
    assert listed.returncode == 0
    return listed.stdout.split()


def _assert_rolled_back(payload, repo):
    """The run's own worktree and branch are gone."""
    assert not Path(payload["worktree"]).exists()
    assert _branches(repo, payload["branch"]) == []


def _assert_setup_failure(payload, rc, repo):
    """The sandbox never started: `sandbox_error`, and the run's own worktree
    and branch are rolled back."""
    assert rc == 1
    assert (payload["status"], payload["final_message"]) == ("sandbox_error", "boom at start")
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "sandbox_error"
    _assert_rolled_back(payload, repo)


def _assert_handlers_restored(sentinel, seen=()):
    """The handlers from before main() are back. `seen` is what they received:
    nothing from main() itself, the consumed signal after run_once()."""
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
    assert sentinel.seen == list(seen)


def _docker_fakes(m, monkeypatch, *, on_start=None, on_stop=None):
    """A fake DockerSandbox whose instances and finalize calls are recorded."""
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))
    made, finalized = [], []

    def finalize(self):
        finalized.append(self)
        return RunArtifacts(export_status="ok")

    Base = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)

    class Tracked(Base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

        def start(self, *args, **kwargs):
            if on_start is not None:
                on_start()

        def stop(self):
            super().stop()
            if on_stop is not None:
                on_stop()

    monkeypatch.setattr(m, "DockerSandbox", Tracked)
    return made, finalized


# ---- before a slug exists -------------------------------------------------

@pytest.mark.parametrize("name,code", BOTH)
def test_signal_before_a_slug_exits_128_plus_n_and_creates_nothing(
        tmp_path, monkeypatch, capsys, sentinel, name, code):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "preflight_repo", _signal_once(name))
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(_host_argv(repo, "--result-file", str(result)))
    assert rc == code
    assert capsys.readouterr().out == ""
    assert not (repo / ".worktrees").exists()
    assert not (tmp_path / "runs").exists()
    assert json.loads(result.read_text()) == {"exit_code": code, "stdout": ""}
    _assert_handlers_restored(sentinel)


def test_sigterm_stops_an_in_flight_preflight_child(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    waited = []

    class SignalDuringWait(subprocess.Popen):
        def wait(self, timeout=None):
            if self.args[:1] == ["sleep"] and not waited:
                waited.append(self)
                signal.raise_signal(signal.SIGTERM)
            return super().wait(timeout=timeout)

    monkeypatch.setattr(procs.subprocess, "Popen", SignalDuringWait)
    # A stand-in for `docker pull`: a long child started through the one
    # function every docker call uses.
    monkeypatch.setattr(m, "resolve_image",
                        lambda *a, **k: procs.run_capped(["sleep", "30"], timeout=30))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    assert rc == 143
    assert capsys.readouterr().out == ""
    assert waited[0].wait(timeout=5) == -signal.SIGKILL       # the child was stopped
    assert not (repo / ".worktrees").exists()
    assert not (tmp_path / "runs").exists()
    _assert_handlers_restored(sentinel)


def test_sigterm_on_resume_before_a_slug_creates_nothing(tmp_path, monkeypatch, capsys, sentinel):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    monkeypatch.setattr(m, "commit_exists", _signal_then(m.commit_exists))
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    assert rc == 143
    assert capsys.readouterr().out == ""
    assert len(list((tmp_path / "runs").iterdir())) == 1
    assert "resumed_by" not in json.loads((Path(first["run_dir"]) / "run.json").read_text())
    _assert_handlers_restored(sentinel)


def test_sigterm_inside_a_branch_from_snapshot_leaves_the_snapshot_whole(
        tmp_path, monkeypatch, capsys, sentinel):
    import dirtywork.workspace as workspace
    m = _install_host_harness(monkeypatch, tmp_path, [
        tool_call_body("write_file", {"path": "new.txt", "content": "x\n"}), text_body()])
    repo = _host_repo(tmp_path)
    assert no_escape(m.main)(_host_argv(repo)) == 0
    first = json.loads(capsys.readouterr().out)

    def git(*args):
        return subprocess.run(["git", "-C", first["worktree"], *args],
                              capture_output=True, text=True).stdout

    head_before = git("rev-parse", "HEAD")
    assert "new.txt" in git("status", "--porcelain")            # the source worktree is dirty
    # the signal lands after the branch has moved and before its index is refreshed
    monkeypatch.setattr(workspace, "host_read_tree", _signal_then(workspace.host_read_tree))
    rc = no_escape(m.main)(_host_argv(repo, "--branch-from", "@" + Path(first["run_dir"]).name))
    assert rc == 143
    assert capsys.readouterr().out == ""
    assert git("rev-parse", "HEAD") != head_before              # the snapshot commit is there
    assert git("status", "--porcelain") == ""                   # and its index was refreshed: whole
    assert len(list((tmp_path / "runs").iterdir())) == 1        # no second run was created
    _assert_handlers_restored(sentinel)


def test_signal_while_an_exit_2_result_file_is_written_does_not_disturb_it(
        tmp_path, monkeypatch, capsys, sentinel):
    # red without cancel.hold() in the preflight-failure clause
    import dirtywork.__main__ as m
    monkeypatch.setattr(m, "write_json_atomic", _signal_then(m.write_json_atomic))
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(["run", "--repo", str(tmp_path / "nope"), "--result-file", str(result), "t"])
    assert rc == 2
    assert capsys.readouterr().out == ""
    assert json.loads(result.read_text()) == {"exit_code": 2, "stdout": ""}
    _assert_handlers_restored(sentinel)


# ---- a slug exists, run.json does not: deferred ---------------------------

@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP"])
@pytest.mark.parametrize("step", ["create_worktree", "worktree_base_commit", "create_run_dir"])
def test_signal_between_slug_and_run_json_is_deferred_then_interrupted(
        tmp_path, monkeypatch, capsys, sentinel, step, name):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, step, _signal_then(getattr(m, step), name))
    info = tmp_path / "run-info.json"
    rc = no_escape(m.main)(_host_argv(repo, "--run-info-file", str(info)))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == f"cancelled by {name}"
    assert payload["turns"] is None
    assert _ScriptedClient.instances[-1].calls == 0            # no model turn happened
    assert json.loads(info.read_text())["slug"] == Path(payload["run_dir"]).name
    _assert_handlers_restored(sentinel)


def test_sigterm_on_resume_before_run_json_is_deferred_then_interrupted(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    monkeypatch.setattr(m, "create_run_dir", _signal_then(m.create_run_dir))
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["worktree"] == first["worktree"]
    prior = json.loads((Path(first["run_dir"]) / "run.json").read_text())
    assert prior["resumed_by"] == Path(payload["run_dir"]).name
    _assert_handlers_restored(sentinel)


def test_held_signal_and_a_run_dir_failure_exit_2_with_nothing_left(
        tmp_path, monkeypatch, capsys, sentinel):
    # No run directory means no run.json, so there is nothing to mark
    # `interrupted`: exit 2, worktree removed.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "make_slug", lambda task, now: "fixed-slug")
    (tmp_path / "runs" / "fixed-slug").mkdir(parents=True)
    monkeypatch.setattr(m, "create_worktree", _signal_then(m.create_worktree))
    rc = no_escape(m.main)(_host_argv(repo))
    assert rc == 2
    assert capsys.readouterr().out == ""
    assert not (repo / ".worktrees" / "dw-fixed-slug").exists()
    assert list((tmp_path / "runs" / "fixed-slug").iterdir()) == []
    _assert_handlers_restored(sentinel)
`````

## PAIR 18
FILE: tests/test_signals_loop.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""SIGTERM and SIGHUP through main() (issue #211), continued from
tests/test_signals.py: during the runner loop, while the run is ending, and
main() called in-process. POSIX only. No real Docker, no model: host mode with
a scripted provider, or the fake DockerSandbox. Signals are sent with
signal.raise_signal from a faked step, except in the one real-process test,
which sends SIGTERM from outside."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import threading
from pathlib import Path

import pytest

from dirtywork import cancel
from dirtywork.__main__ import DEFAULT_MODEL
from dirtywork.llm import LLMError
from dirtywork.runner import RunResult

from .provider_doubles import patch_provider, text_body, tool_call_body
from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_docker_lifecycle import _ScriptedHandler, _start_fake_llm_server
from .test_main import (_ScriptedClient, _docker_mode_scaffold, _host_repo,
                        _install_host_harness, _read_only_run_json)
from .test_result_file import REPO_ROOT, _real_run_argv, _real_run_env
from .test_signals import (_assert_handlers_restored, _assert_interrupted, _docker_fakes,
                           _host_argv, _signal_once, _signal_then, _start_failure, _stderr_gone)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def _client_that_signals(monkeypatch, m, name="SIGTERM"):
    """A scripted provider whose first reply sends the signal: the run is in
    the loop, waiting on the model, when it arrives."""
    fire = _signal_once(name)

    class Waiting(_ScriptedClient):
        def reply(self, model, messages, tools):
            fire()
            return text_body()

    patch_provider(monkeypatch, m, lambda base_url=None: Waiting(base_url))


# ---- during the loop ------------------------------------------------------

def test_sigterm_while_waiting_on_the_model_is_interrupted(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    _client_that_signals(monkeypatch, m)
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    events = _assert_interrupted(payload, rc)
    assert any(e["event"] == "run_start" for e in events)     # the loop had started
    assert isinstance(payload["turns"], int)
    _assert_handlers_restored(sentinel)


def test_sigterm_during_the_loop_leaves_no_container(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch)
    _client_that_signals(monkeypatch, m)
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    events = _assert_interrupted(payload, rc)
    assert any(e["event"] == "run_start" for e in events)     # the loop had started
    assert len(made) == 1 and made[0].stopped                  # the container is torn down
    assert finalized == made                                    # exported once, before teardown
    _assert_handlers_restored(sentinel)


def test_sigterm_inside_a_tool_call_is_interrupted(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path, [tool_call_body("bash", {"command": "echo hi"})])
    repo = _host_repo(tmp_path)
    fire = _signal_once()
    real_bash = m.HostSandbox.bash

    def bash(self, command, timeout=120):
        if command == "echo hi":
            fire()
        return real_bash(self, command, timeout)

    monkeypatch.setattr(m.HostSandbox, "bash", bash)
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    _assert_handlers_restored(sentinel)


class _BlockingChat(_ScriptedHandler):
    """The stub model server, except that a chat request reports its arrival
    and then waits: the run is provably blocked on the model when the test
    sends the signal. No sleep, no polling."""

    def do_POST(self):
        self.server.chat_seen.set()
        self.server.let_go.wait(60)
        try:
            super().do_POST()
        except OSError:
            pass                                    # the cancelled client has gone


def test_sigterm_from_outside_a_real_process_blocked_on_the_model(tmp_path):
    """Every other signal test raises the signal from Python code on the main
    thread. This one sends it from another process while `python -m dirtywork
    run` is blocked in a socket read, and reads the exit status that
    `sys.exit(main())` produced."""
    repo = _host_repo(tmp_path)
    info, result = tmp_path / "info.json", tmp_path / "result.json"
    server, _ = _start_fake_llm_server(DEFAULT_MODEL, [])
    server.chat_seen, server.let_go = threading.Event(), threading.Event()
    server.RequestHandlerClass = _BlockingChat      # looked up per request; none has arrived yet
    proc = subprocess.Popen(
        _real_run_argv(repo, server, "--run-info-file", str(info), "--result-file", str(result)),
        env=_real_run_env(tmp_path), cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert server.chat_seen.wait(60), "the run never reached the model"
        assert json.loads(info.read_text())["host_pid"] == proc.pid     # there before the first turn ended
        proc.send_signal(signal.SIGTERM)
        out, err = proc.communicate(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
        server.let_go.set()
        server.shutdown()
    data = json.loads(result.read_text())
    assert proc.returncode == data["exit_code"] == 1, err.decode("utf-8", "replace")[-2000:]
    assert out == data["stdout"].encode()
    payload = json.loads(out)
    assert payload["status"] == "interrupted"
    assert Path(payload["worktree"]).is_dir()
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "interrupted"


# ---- the run is ending or has ended ---------------------------------------

def test_signal_during_the_final_export_does_not_replace_the_status(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "finalize", _signal_then(m.HostSandbox.finalize))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0 and payload["status"] == "completed"
    _assert_handlers_restored(sentinel)


def test_signal_after_the_run_ended_keeps_its_real_result(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.Runner, "run", lambda self, sp, t: RunResult("completed", 1, "ok", {}))
    monkeypatch.setattr(m, "_update_run_json", _signal_then(m._update_run_json))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0 and payload["status"] == "completed"
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "completed"
    _assert_handlers_restored(sentinel)


def test_signal_while_a_failed_run_is_recorded_keeps_the_failure(tmp_path, monkeypatch, capsys, sentinel):
    # red without cancel.hold() in _execute's `except Exception`
    # (the signal would raise inside _fail_run and main() would return 143)
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def boom(self, system_prompt, task):
        raise LLMError("connection dropped")

    monkeypatch.setattr(m.Runner, "run", boom)
    monkeypatch.setattr(m, "_update_run_json", _signal_then(m._update_run_json))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1 and payload["status"] == "model_error"
    assert _read_only_run_json(tmp_path)["status"] == "model_error"
    _assert_handlers_restored(sentinel)


def test_ctrl_c_after_the_runner_returned_keeps_the_result_and_exports_once(
        tmp_path, monkeypatch, capsys, sentinel):
    # red without the `result is None` test in _execute's `except KeyboardInterrupt`:
    # the finished run would be recorded `interrupted` and exported a second time
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch)
    patch_provider(monkeypatch, m, _ScriptedClient)
    returned = []
    real_run, real_hold = m.Runner.run, cancel.hold

    def run(self, system_prompt, task):
        result = real_run(self, system_prompt, task)
        returned.append(result.status)
        return result

    def hold():
        real_hold()
        if returned == ["completed"]:                           # the first step after runner.run returned
            returned.append("ctrl-c")
            raise KeyboardInterrupt

    monkeypatch.setattr(m.Runner, "run", run)
    monkeypatch.setattr(cancel, "hold", hold)
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    assert returned == ["completed", "ctrl-c"]
    assert rc == 0 and payload["status"] == "completed"
    assert _read_only_run_json(tmp_path)["status"] == "completed"
    assert finalized == made and made[0].stopped                # exported once, then torn down
    _assert_handlers_restored(sentinel)


def test_interrupted_is_recorded_before_stderr_is_written(tmp_path, monkeypatch, capsys, sentinel):
    # A hung-up terminal makes the stderr write fail. run.json says `interrupted`
    # by then, and the stdout JSON and the result file still go out.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context, "SIGHUP"))
    recorded = _stderr_gone(monkeypatch, tmp_path)
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(_host_argv(repo, "--result-file", str(result)))
    out = capsys.readouterr().out
    _assert_interrupted(json.loads(out), rc)
    assert recorded[-1] == "interrupted"                         # recorded first, then the failed write
    assert json.loads(result.read_text()) == {"exit_code": 1, "stdout": out}
    _assert_handlers_restored(sentinel)


# ---- main() called in-process (dirtywork bench) and off the main thread ----

def test_run_once_reports_interrupted_then_hands_the_signal_on(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    payload = no_escape(m.run_once)(_host_argv(repo))
    assert payload["status"] == "interrupted"
    # bench: the case ended cleanly, and the signal still reached the handler
    # that was there before the run (by default it would end the process)
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_run_once_raises_for_a_cancel_before_a_slug_and_hands_the_signal_on(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "preflight_repo", _signal_once())
    with pytest.raises(RuntimeError, match="exit 143"):
        no_escape(m.run_once)(_host_argv(repo))
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_run_once_hands_on_a_signal_the_run_did_not_act_on(tmp_path, monkeypatch, sentinel):
    # a signal during the final export changes nothing in the run: handing it
    # on is the only way bench learns of it
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "finalize", _signal_then(m.HostSandbox.finalize))
    payload = no_escape(m.run_once)(_host_argv(repo))
    assert payload["status"] == "completed"                     # the run kept its real result
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_run_once_hands_on_a_signal_held_while_the_sandbox_failed_to_start(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "start", _start_failure("SIGTERM"))
    payload = no_escape(m.run_once)(_host_argv(repo))
    assert payload["status"] == "sandbox_error"                 # the error's outcome, not the signal's
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_a_signal_in_one_run_once_does_not_leak_into_the_next(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    first = no_escape(m.run_once)(_host_argv(repo))
    second = no_escape(m.run_once)(_host_argv(repo))           # the sentinel swallowed the signal: go on
    assert (first["status"], second["status"]) == ("interrupted", "completed")
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])  # handed on once, not twice


def test_a_cancel_no_phase_caught_leaves_main_as_its_exit_code(tmp_path, monkeypatch, capsys, sentinel):
    # red without the last-resort clause in main(): the few-instruction windows
    # it serves cannot be hit on purpose, so the cancel is raised in their place
    import dirtywork.__main__ as m

    def cancelled(args):
        raise cancel.RunCancelled(signal.SIGTERM)

    monkeypatch.setattr(m, "_with_result_file", cancelled)
    assert no_escape(m.main)(_host_argv(tmp_path)) == 143
    assert capsys.readouterr().out == ""
    _assert_handlers_restored(sentinel)


def test_handlers_are_installed_only_while_main_runs(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    seen = {}

    def spy(self, system_prompt, task):
        seen["handler"] = signal.getsignal(signal.SIGTERM)
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m.Runner, "run", spy)
    assert no_escape(m.main)(_host_argv(repo)) == 0
    assert seen["handler"] is not sentinel
    _assert_handlers_restored(sentinel)


def test_main_off_the_main_thread_installs_no_handlers(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    seen, box = {}, {}

    def spy(self, system_prompt, task):
        seen["handler"] = signal.getsignal(signal.SIGTERM)
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m.Runner, "run", spy)
    thread = threading.Thread(target=lambda: box.setdefault("rc", m.main(_host_argv(repo))))
    thread.start()
    thread.join()
    assert box == {"rc": 0}
    assert seen["handler"] is sentinel
    _assert_handlers_restored(sentinel)
`````

## PAIR 19
FILE: tests/test_signals_start.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""SIGTERM and SIGHUP by launch phase, through main() (issue #211), continued
from tests/test_signals.py: a failed sandbox start, a signal after run.json
exists but before the loop, and Ctrl-C inside the sandbox start;
tests/test_signals_loop.py goes on from there. POSIX only. No real Docker, no
model: host mode with a scripted provider, or the fake DockerSandbox. Signals
are sent with signal.raise_signal from a faked step."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from .provider_doubles import text_body, tool_call_body
from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_main import (_ScriptedClient, _docker_mode_scaffold, _first_run, _host_repo,
                        _install_host_harness)
from .test_signals import (_DEAD, _DeadStderr, _assert_ended_interrupted, _assert_handlers_restored,
                           _assert_interrupted, _assert_rolled_back, _assert_setup_failure,
                           _branches, _ctrl_c, _ctrl_c_noting_worktrees, _docker_fakes,
                           _host_argv, _signal_once, _signal_then, _start_failure,
                           _stderr_gone)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


# ---- the held window ends in an error: the error keeps its outcome --------

@pytest.mark.parametrize("held", [None, "SIGTERM", "SIGHUP"])
def test_sandbox_start_failure_is_a_setup_failure_with_or_without_a_held_signal(
        tmp_path, monkeypatch, capsys, sentinel, held):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "start", _start_failure(held))
    rc = no_escape(m.main)(_host_argv(repo))
    _assert_setup_failure(json.loads(capsys.readouterr().out), rc, repo)
    _assert_handlers_restored(sentinel)


@pytest.mark.parametrize("held", [None, "SIGHUP"])
def test_setup_failure_is_recorded_before_stderr_is_written(
        tmp_path, monkeypatch, capsys, sentinel, held):
    # A hung-up terminal makes the stderr write fail. run.json says
    # `sandbox_error` by then, and the stdout JSON and the result file still go out.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "start", _start_failure(held))
    recorded = _stderr_gone(monkeypatch, tmp_path)
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(_host_argv(repo, "--result-file", str(result)))
    out = capsys.readouterr().out
    _assert_setup_failure(json.loads(out), rc, repo)
    assert recorded[-1] == "sandbox_error"                       # recorded first, then the failed write
    assert json.loads(result.read_text()) == {"exit_code": 1, "stdout": out}
    _assert_handlers_restored(sentinel)


def test_sandbox_start_failure_with_a_held_signal_leaves_no_container(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_start=_start_failure("SIGTERM"))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    _assert_setup_failure(json.loads(capsys.readouterr().out), rc, repo)
    assert len(made) == 1 and made[0].stopped                  # the half-started container is torn down
    assert finalized == []                                      # it never started: nothing to export
    _assert_handlers_restored(sentinel)


# ---- run.json exists, before the loop -------------------------------------

@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP"])
def test_signal_after_run_json_before_the_loop_is_interrupted(
        tmp_path, monkeypatch, capsys, sentinel, name):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context, name))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == f"cancelled by {name}"
    assert _ScriptedClient.instances[-1].calls == 0
    _assert_handlers_restored(sentinel)


def test_sigterm_before_the_loop_leaves_no_container(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert len(made) == 1 and made[0].stopped                  # the container is torn down
    assert finalized == made                                    # exported once, before teardown
    assert payload["export_status"] == "ok"
    _assert_handlers_restored(sentinel)


def test_sigterm_inside_sandbox_start_waits_for_a_whole_sandbox_then_stops_it(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_start=_signal_once())
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert len(made) == 1 and made[0].stopped
    assert finalized == made
    _assert_handlers_restored(sentinel)


def test_second_signal_during_teardown_is_ignored(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_stop=_signal_once())
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert made[0].stopped
    _assert_handlers_restored(sentinel)


def test_ctrl_c_before_the_loop_ends_interrupted_with_json(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _ctrl_c)
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"


def test_signal_while_a_ctrl_c_before_the_loop_is_recorded_keeps_interrupted(
        tmp_path, monkeypatch, capsys, sentinel):
    # red without cancel.hold() in _execute's `except KeyboardInterrupt` (the
    # signal would raise inside _fail_run, main() would return 143 with no
    # JSON and run.json would stay `running`)
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _ctrl_c)
    monkeypatch.setattr(m, "_update_run_json", _signal_then(m._update_run_json))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"            # the Ctrl-C, not the late signal
    _assert_handlers_restored(sentinel)


# ---- Ctrl-C before the sandbox started: interrupted, nothing kept ----------

def test_ctrl_c_inside_sandbox_start_stops_the_half_started_sandbox(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    present = []
    made, finalized = _docker_fakes(m, monkeypatch,
                                    on_start=_ctrl_c_noting_worktrees(repo, present))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_ended_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"
    assert made[0].stopped
    assert finalized == []                                      # it never started: nothing to export
    # The worktree was made without a checkout and nothing was exported into
    # it. Kept, it would be resumable, and the resume would see every file deleted.
    assert present == [Path(payload["worktree"]).name]
    _assert_rolled_back(payload, repo)
    _assert_handlers_restored(sentinel)


def test_ctrl_c_inside_host_sandbox_start_rolls_the_worktree_back(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    present = []
    monkeypatch.setattr(m.HostSandbox, "start", _ctrl_c_noting_worktrees(repo, present))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_ended_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"
    assert _ScriptedClient.instances[-1].calls == 0            # no model turn happened
    assert present == [Path(payload["worktree"]).name]
    _assert_rolled_back(payload, repo)
    _assert_handlers_restored(sentinel)


def test_ctrl_c_inside_sandbox_start_on_resume_leaves_the_prior_worktree(
        tmp_path, monkeypatch, capsys, sentinel):
    # A resume works in the prior run's worktree. It does not own it, so it
    # asks for no rollback, and the prior run's work and branch stay.
    m, repo, rc = _first_run(monkeypatch, tmp_path, [
        tool_call_body("write_file", {"path": "new.txt", "content": "x\n"}), text_body()])
    first = json.loads(capsys.readouterr().out)
    present, removed = [], []
    monkeypatch.setattr(m.HostSandbox, "start", _ctrl_c_noting_worktrees(repo, present))
    monkeypatch.setattr(m, "remove_worktree", lambda repo, slug: removed.append(slug))
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"
    assert payload["resumed_from"] == Path(first["run_dir"]).name
    assert (payload["worktree"], payload["branch"]) == (first["worktree"], first["branch"])
    assert present == [Path(first["worktree"]).name]
    assert removed == []
    assert (Path(first["worktree"]) / "new.txt").read_text() == "x\n"
    assert _branches(repo, first["branch"]) == [first["branch"]]
    _assert_handlers_restored(sentinel)


# ---- a dead stderr before run.json -----------------------------------------

def _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, exc, held=None):
    """One host run, with stderr dead from the start of main() and an optional
    signal held since the slug. Returns (rc, stdout text, payload, result file)."""
    repo = _host_repo(tmp_path)
    if held:
        monkeypatch.setattr(m, "create_worktree", _signal_then(m.create_worktree, held))
    monkeypatch.setattr(sys, "stderr", _DeadStderr(exc))
    result = tmp_path / "result.json"
    # a known window: no warning before the worktree exists
    argv = _host_argv(repo, "--context-window", "32768", "--result-file", str(result))
    rc = no_escape(m.main)(argv)
    out = capsys.readouterr().out
    return rc, out, json.loads(out or "null"), result


def _assert_recorded_and_finished(rc, out, payload, result, status):
    assert payload["status"] == status
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == status
    assert Path(payload["worktree"]).is_dir()
    assert json.loads(result.read_text()) == {"exit_code": rc, "stdout": out}


@pytest.mark.parametrize("exc", _DEAD, ids=["oserror", "valueerror"])
def test_dead_stderr_before_run_json_still_records_and_finishes_the_run(
        tmp_path, monkeypatch, capsys, sentinel, exc):
    # The `transcript:` and `worktree:` lines are written after the worktree
    # exists and before run.json: a failed write must not skip the record.
    m = _install_host_harness(monkeypatch, tmp_path)
    rc, out, payload, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, exc)
    assert rc == 0
    _assert_recorded_and_finished(rc, out, payload, result, "completed")
    _assert_handlers_restored(sentinel)


@pytest.mark.parametrize("exc", _DEAD, ids=["oserror", "valueerror"])
def test_dead_stderr_with_a_held_sighup_ends_interrupted_with_its_record(
        tmp_path, monkeypatch, capsys, sentinel, exc):
    m = _install_host_harness(monkeypatch, tmp_path)
    rc, out, payload, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, exc, "SIGHUP")
    assert rc == 1
    _assert_recorded_and_finished(rc, out, payload, result, "interrupted")
    _assert_handlers_restored(sentinel)


def test_dead_stderr_does_not_stop_the_task_size_advice_from_running_the_task(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    monkeypatch.setattr(m, "TASK_WARN_FRACTION", 0)             # the advisory line fires
    advised = []
    real_warn = m._warn_task_size
    monkeypatch.setattr(m, "_warn_task_size", lambda ctx: (advised.append("warn"), real_warn(ctx)))
    rc, out, payload, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, OSError(5, "gone"))
    assert "warn" in advised and rc == 0
    _assert_recorded_and_finished(rc, out, payload, result, "completed")
    _assert_handlers_restored(sentinel)


@pytest.mark.parametrize("step, error", [("worktree_base_commit", "WorkspaceError"),
                                         ("create_run_dir", "RunDirError")])
def test_dead_stderr_keeps_exit_2_for_a_refusal_after_the_worktree_exists(
        tmp_path, monkeypatch, capsys, sentinel, step, error):
    m = _install_host_harness(monkeypatch, tmp_path)

    def refuse(*args, **kwargs):
        raise getattr(m, error)("refused")

    monkeypatch.setattr(m, step, refuse)
    rc, out, _, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, OSError(5, "gone"))
    assert (rc, out) == (2, "")
    assert json.loads(result.read_text()) == {"exit_code": 2, "stdout": ""}
    _assert_handlers_restored(sentinel)


def test_the_transcript_and_worktree_lines_reach_a_live_stderr(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    rc = no_escape(m.main)(_host_argv(_host_repo(tmp_path), "--context-window", "32768"))
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert captured.err.splitlines()[:2] == [f"transcript: {payload['transcript']}",
                                             f"worktree:   {payload['worktree']}"]
    assert rc == 0
`````

## PAIR 20
FILE: tests/test_signals_stderr.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""One tolerant stderr for `run` and `resume` (issue #211): main() swaps
sys.stderr for a stream whose writes never fail the run, so no stderr line on
the run path needs its own guard. POSIX only. Host mode with a scripted
provider, or the fake DockerSandbox."""
from __future__ import annotations

import contextlib
import io
import json
import os
import signal
import sys
from pathlib import Path

import pytest

from dirtywork import __main__ as m, cancel
from dirtywork.sandbox import RunArtifacts

from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_main import _docker_mode_scaffold, _host_repo, _install_host_harness
from .test_signals import _DEAD, _DeadStderr, _docker_fakes, _host_argv

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def _main_with_stderr(m, monkeypatch, tmp_path, stderr, *extra):
    monkeypatch.setattr(sys, "stderr", stderr)
    return no_escape(m.main)(_host_argv(_host_repo(tmp_path), *extra))


@pytest.mark.parametrize("exc", _DEAD, ids=["oserror", "valueerror"])
def test_dead_stderr_during_finalize_does_not_stop_the_export(
        tmp_path, monkeypatch, capsys, sentinel, exc):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    _docker_fakes(m, monkeypatch)

    def finalize(self):
        print("exporting", file=sys.stderr)
        return RunArtifacts(export_status="ok", diff_stat="1 file changed")

    monkeypatch.setattr(m.DockerSandbox, "finalize", finalize)
    monkeypatch.setattr(sys, "stderr", _DeadStderr(exc))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    assert (rc, payload["status"]) == (0, "completed")
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert (run_json["export_status"], run_json["diff_stat"]) == ("ok", "1 file changed")


def test_dead_stderr_at_the_change_guard_line_keeps_a_finished_run_finished(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    real_run = m.Runner.run

    def run(self, system_prompt, task):
        result = real_run(self, system_prompt, task)
        result.extra["changed_reason"] = "no git here"
        return result

    monkeypatch.setattr(m.Runner, "run", run)
    rc = _main_with_stderr(m, monkeypatch, tmp_path, _DeadStderr(OSError(5, "gone")))
    payload = json.loads(capsys.readouterr().out)
    assert (rc, payload["status"]) == (0, "completed")


def test_dead_stderr_at_the_context_window_warning_does_not_raise_out_of_main(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    rc = _main_with_stderr(m, monkeypatch, tmp_path, _DeadStderr(OSError(5, "gone")))
    assert (rc, json.loads(capsys.readouterr().out)["status"]) == (0, "completed")


def test_no_stderr_at_start_keeps_stdout_to_the_one_json_object(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    monkeypatch.setattr(m, "TASK_WARN_FRACTION", 0)             # every advisory line fires
    rc = _main_with_stderr(m, monkeypatch, tmp_path, None)
    out = capsys.readouterr().out
    assert rc == 0 and json.loads(out)["status"] == "completed"
    assert out.startswith("{") and out.endswith("}\n")          # nothing else on stdout


def test_stderr_is_restored_after_main_returns_and_after_it_raises(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    before = io.StringIO()
    monkeypatch.setattr(sys, "stderr", before)
    no_escape(m.main)(_host_argv(_host_repo(tmp_path)))
    assert sys.stderr is before
    inside = []

    def boom(args):
        inside.append(sys.stderr)
        raise ZeroDivisionError

    monkeypatch.setattr(m, "_run_or_resume", boom)
    with pytest.raises(ZeroDivisionError):
        m.main(_host_argv(tmp_path))
    assert inside[0] is not before                              # replaced for the run
    assert sys.stderr is before


def test_the_text_still_reaches_a_redirected_stderr(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        no_escape(m.main)(_host_argv(_host_repo(tmp_path), "--context-window", "32768"))
    payload = json.loads(capsys.readouterr().out)
    assert buf.getvalue().splitlines()[:2] == [f"transcript: {payload['transcript']}",
                                               f"worktree:   {payload['worktree']}"]


@pytest.mark.parametrize("inner", [None, *map(_DeadStderr, _DEAD)], ids=["none", "oserror", "valueerror"])
def test_the_wrapper_drops_text_for_a_dead_or_absent_stream(inner):
    stream = m._TolerantStream(inner)
    assert stream.write("abc") == 3
    stream.flush()


@pytest.mark.parametrize("exc", [RuntimeError("boom"), cancel.RunCancelled(signal.SIGHUP)],
                         ids=["runtimeerror", "runcancelled"])
def test_the_wrapper_lets_every_other_error_out(exc):
    stream = m._TolerantStream(_DeadStderr(exc))
    with pytest.raises(type(exc)):
        stream.write("abc")
    with pytest.raises(type(exc)):
        stream.flush()


def test_the_wrapper_passes_other_attributes_to_the_inner_stream():
    assert m._TolerantStream(io.StringIO()).isatty() is False
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_signals.py tests/test_signals_loop.py tests/test_signals_start.py tests/test_signals_stderr.py` (expect `68 passed`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3215 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Review notes for this brief. It is the largest of the six briefs, 67,334 bytes, about 2.5 times the 26,726 bytes of the largest reproduced byte-identical so far (issue #139 W1); M1-W1 at 32,763 bytes is now above that figure too. M1-W5b is the one most likely to need a resume with feedback. The context window recorded for this model in the issue #225 run was 262144 tokens. The largest single block is 14,963 bytes (the content of `tests/test_signals_loop.py`). Edits no test can see, to be checked in the byte replay: the annotation `e: BaseException` on `_fail_run` in `dirtywork/__main__.py`. Behaviour no test pins, so the replay cannot check it either: a refusal while a signal is held still exits 2 on the Docker name check and the `git worktree add` paths (only the run-directory path has a test with a held signal); `model_error` with the worktree kept when a non-sandbox error ends the held window with a signal held; no result file on the last-resort path in `main`. D28 (ruled 2026-12-09) is met in this brief by the one tolerant stderr of D55 (ruled 2026-12-10). The review of the prototype left two minor findings, settled as dry-run choices and not by Jim: the wrapper's attribute pass-through is pinned by one added test, and the two `with` statements in `main()` stay as two statements (a review mutant that nests them the other way survived on the prototype, so no test pins their order). Compare `_TolerantStream` and its installation in `main()` byte for byte. A refusal before a slug with a dead stderr now returns 2 and writes the result file where `c53a82d` raised out of `main` (`ec703f4` already returned 2). Not run: the ENOSPC case (no `/dev/full` on macOS). Not covered by the tolerant stderr ("Still open", items 1, 3, 7, 9, 10 and 11): the process exit status 120 after a failed write, a `finalize()` that raises for another reason, a dead stdout without `--result-file`, an argparse refusal, the commands that return before the wrapper, and more than one run at a time in one process.

#### Brief M1-W5b-fix

A review fix for PR #234, stacked on M1-W5b. An external review found (priority P2) that a Ctrl-C during watchdog startup left the sandbox unstopped: `_build_sandbox` in `dirtywork/__main__.py` guarded only `sandbox.start()`, so a Ctrl-C while the watchdog thread started, or before `_execute` had bound the function's result, ended the run `interrupted` and rolled the new worktree back without calling `sandbox.stop()`. The brief splits the function: `_make_sandbox` only constructs the backend, `_execute` binds it, and `_build_sandbox` starts it and stops it again if anything in the setup fails, so the existing `finally` in `_execute` stops the sandbox on every way out. It adds 2 tests. It does not cover the other Ctrl-C windows found by the review sweep (spec question 44).

Files: `dirtywork/__main__.py`, `tests/test_signals.py`, `tests/test_signals_start.py`.

- [x] Dry run done: commit `daeae8c` on `bc1b817` (scratch clone, not in the repository; the base's tree is identical to `b75ff71`'s).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active, stacked on M1-W5b (`--branch-from @issue-211-brief-m1-w5b-wires-1210083215-1d16f041`).
- [x] Byte review against the dry-run commit and the full suite on the host.
- [x] Red check: the new tests fail on the unfixed code (2 failed, 38 passed).
- [x] Ledger: `docs/superpowers/bench/2026-12-11-issue-112-m1-w5b-fix-ledger.md`.
- [x] PR: committed on the PR #234 branch.
- [x] Contract and doc text by Claude in the same PR: none.

Save as `brief-112-m1-w5b-fix.txt` (8646 bytes, 7 edit pairs, 0 new files).

<!-- brief m1-w5b-fix -->
```````text
Issue #211, brief M1-W5b-fix (a review fix for PR #234). `_build_sandbox` in `dirtywork/__main__.py` guards only `sandbox.start()`; a Ctrl-C while the watchdog thread starts, or before `_execute` has bound the result, ends the run `interrupted` without ever calling `sandbox.stop()`. This brief splits the function: `_make_sandbox` only constructs the backend, `_execute` binds it, and `_build_sandbox` starts it, so the existing `finally` in `_execute` stops the sandbox on every way out.

Touch ONLY these files: `dirtywork/__main__.py`, `tests/test_signals.py`, `tests/test_signals_start.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
All three files exist: NEVER write_file or append_file; use edit_file with the exact old/new text below, one pair at a time, in the order given.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 473-478 at the base; the nearest definition above the change is `_build_sandbox` (line 473).

OLD:
`````text
def _build_sandbox(args, ctx: RunContext, *, run_dir: Path, transcript):
    """Construct and start the backend named by --sandbox, returning
    (sandbox, sandbox_info) for Runner's run_info. A docker-mode failure
    during start() is cleaned up here (best-effort stop(), so a half-created
    container/volume is not left running) before the exception propagates —
    callers only need to decide what to report, not what to tear down."""
`````

NEW:
`````text
def _make_sandbox(args, ctx: RunContext, *, run_dir: Path, transcript):
    """Construct, but do not start, the backend named by --sandbox; returns
    (sandbox, DockerConfig or None). The constructor creates nothing outside
    this process, so the caller binds the result before _build_sandbox starts
    it: from then on the caller's teardown owns whatever the start creates
    (issue #211)."""
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 494-504 at the base; the nearest definition above the change is `_build_sandbox` (line 473).

OLD:
`````text
        sandbox = DockerSandbox(cfg, run_dir=run_dir, transcript=transcript, image_ref=ctx.image_ref)
        try:
            sandbox.start(ctx.worktree, ctx.repo, ctx.slug, ctx.base_commit, branch=ctx.branch, seed_from_worktree=ctx.seed_from_worktree)
        except BaseException:
            try:
                sandbox.stop()
            except Exception:
                pass
            raise
        sandbox.watchdog.start()  # only place a real Watchdog thread is started
        sandbox_info = {
`````

NEW:
`````text
        return DockerSandbox(cfg, run_dir=run_dir, transcript=transcript, image_ref=ctx.image_ref), cfg
    return HostSandbox(ctx.worktree, max_worktree_mb=args.max_worktree_mb,
                       max_worktree_files=args.max_worktree_files), None


def _build_sandbox(sandbox, cfg, args, ctx: RunContext):
    """Start `sandbox` (from _make_sandbox), returning sandbox_info for
    Runner's run_info. A failure or an interrupt anywhere in the setup
    (start(), the watchdog thread, sandbox_info) is cleaned up here
    (best-effort stop(), so a half-created container/volume is not left
    running) before the exception propagates — callers only need to decide
    what to report, not what to tear down."""
    try:
        sandbox.start(ctx.worktree, ctx.repo, ctx.slug, ctx.base_commit, branch=ctx.branch, seed_from_worktree=ctx.seed_from_worktree)
        if ctx.sandbox_mode != "docker":
            return "none"
        sandbox.watchdog.start()  # only place a real Watchdog thread is started
        return {
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 514-519 at the base; the nearest definition above the change is `_build_sandbox` (line 473).

OLD:
`````text
    else:
        sandbox = HostSandbox(ctx.worktree, max_worktree_mb=args.max_worktree_mb,
                               max_worktree_files=args.max_worktree_files)
        sandbox.start(ctx.worktree, ctx.repo, ctx.slug, ctx.base_commit, branch=ctx.branch, seed_from_worktree=ctx.seed_from_worktree)
        sandbox_info = "none"
    return sandbox, sandbox_info
`````

NEW:
`````text
    except BaseException:
        try:
            sandbox.stop()
        except Exception:
            pass
        raise
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 975-977 at the base; the nearest definition above the change is `_execute` (line 944).

OLD:
`````text
        sandbox, sandbox_info = _build_sandbox(
            args, ctx=ctx, run_dir=run_dir, transcript=transcript
        )
`````

NEW:
`````text
        # Bound before it is started: the `finally` below then stops it on
        # every way out, a Ctrl-C between start() and the binding included.
        sandbox, cfg = _make_sandbox(args, ctx=ctx, run_dir=run_dir, transcript=transcript)
        sandbox_info = _build_sandbox(sandbox, cfg, args, ctx)
`````

## PAIR 5
FILE: tests/test_signals.py
KIND: edit_file
old is line 164 at the base; the nearest definition above the change is `_docker_fakes` (line 164).

OLD:
`````text
def _docker_fakes(m, monkeypatch, *, on_start=None, on_stop=None):
`````

NEW:
`````text
def _docker_fakes(m, monkeypatch, *, on_start=None, on_stop=None, on_watchdog_start=None):
`````

## PAIR 6
FILE: tests/test_signals.py
KIND: edit_file
old is line 179 at the base; the nearest definition above the change is `__init__` (line 177), inside `_docker_fakes` (line 164).

OLD:
`````text
            made.append(self)
`````

NEW:
`````text
            made.append(self)
            if on_watchdog_start is not None:
                self.watchdog.start = on_watchdog_start
`````

## PAIR 7
FILE: tests/test_signals_start.py
KIND: edit_file
old is lines 206-209 at the base; the nearest definition above the change is `test_ctrl_c_inside_sandbox_start_on_resume_leaves_the_prior_worktree` (line 186).

OLD:
`````text
    _assert_handlers_restored(sentinel)


# ---- a dead stderr before run.json -----------------------------------------
`````

NEW:
`````text
    _assert_handlers_restored(sentinel)


def test_ctrl_c_as_the_watchdog_starts_stops_the_sandbox(tmp_path, monkeypatch, capsys, sentinel):
    # start() has returned, the sandbox is not yet the caller's: red when the
    # teardown only owns the sandbox once _build_sandbox has returned.
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_watchdog_start=_ctrl_c)
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_ended_interrupted(payload, rc)
    assert len(made) == 1 and made[0].stopped                  # the container is torn down
    assert finalized == []                                      # it never started: nothing to export
    _assert_rolled_back(payload, repo)
    _assert_handlers_restored(sentinel)


def test_ctrl_c_as_the_watchdog_starts_on_resume_stops_the_sandbox(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    _docker_fakes(m, monkeypatch)
    assert m.main(["run", "--repo", str(repo), "some task"]) == 0
    first = json.loads(capsys.readouterr().out)
    made, finalized = _docker_fakes(m, monkeypatch, on_watchdog_start=_ctrl_c)
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)                            # the prior worktree is kept
    assert len(made) == 1 and made[0].stopped
    assert finalized == []
    _assert_handlers_restored(sentinel)


# ---- a dead stderr before run.json -----------------------------------------
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_signals.py tests/test_signals_start.py` (expect `40 passed`).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3221 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

#### Brief M1-W6

A follow-up brief added on 2026-12-11, after the six planned M1 briefs and their two review-fix briefs. It answers spec questions 41 and 44, the data-loss row: a second Ctrl-C while a Docker run is finishing could delete the volume that held the only complete copy of the worker's output, and released 0.14.1 has that bug. The volume is now kept from the start of `DockerSandbox.finalize()` until the export has finished, `stop()` prints the recovery command, and `export_run` and `runs export` clean up the export container. It took one run and one resume with feedback. The ledger is `docs/superpowers/bench/2026-12-11-issue-112-m1-w6-ledger.md`.

Files: `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `dirtywork/runs.py`, `tests/test_docker_sandbox.py`, `tests/test_export_flow.py`, `tests/test_runs.py`, `tests/test_docker_finalize_keeps_volume.py` (new).

Save as `brief-112-m1-w6.txt` (16111 bytes, 13 edit pairs, 7 files).

<!-- brief m1-w6 -->
```````text
Issue #211, brief M1-W6 (spec questions 41 and 44). A second Ctrl-C while a Docker run is finishing loses the worker's output: `DockerSandbox.stop()` removes the volume unless the export is known to have failed, so an interrupt in the middle of `finalize()` or `export_run` can delete the only complete copy of the work. The volume is now kept from the start of `finalize()` until the export has finished, and `stop()` prints how to recover (`dirtywork runs export <slug>`). An interrupted `export_run` removes its own export container, and `runs export` clears a leftover one.

Touch ONLY these files: `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `dirtywork/runs.py`, `tests/test_docker_sandbox.py`, `tests/test_export_flow.py`, `tests/test_runs.py`, `tests/test_docker_finalize_keeps_volume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Six files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below, one pair at a time, in the order given. One file is new (`tests/test_docker_finalize_keeps_volume.py`): write_file it exactly once, with exactly the CONTENT below and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is line 239 at the base; the nearest definition above the change is `__init__` (line 209).

OLD:
`````text
        self._export_failed = False
`````

NEW:
`````text
        # The export has not finished, so the volume may hold the only complete
        # copy of the work and stop() keeps it. True from the start of
        # finalize() until export_run has returned a finished export.
        self._export_unfinished = False
`````

## PAIR 2
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 409-413 at the base; the nearest definition above the change is `_stop_volume` (line 408).

OLD:
`````text
        if self.volume is not None and not self.cfg.keep_volume and not self._export_failed:
            try:
                self._run(["volume", "rm", self.volume], timeout=docker_cli.T_QUERY)
            except docker_cli.DockerError:
                pass
`````

NEW:
`````text
        if self.volume is None or self.cfg.keep_volume:
            return
        if self._export_unfinished:
            print(f"docker volume {self.volume} kept: the export did not finish. "
                  f"If the worktree is missing the work, run "
                  f"`dirtywork runs export {self._slug}` to recover it.",
                  file=sys.stderr)
            return
        try:
            self._run(["volume", "rm", self.volume], timeout=docker_cli.T_QUERY)
        except docker_cli.DockerError:
            pass
`````

## PAIR 3
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 458-459 at the base; the nearest definition above the change is `finalize` (line 422).

OLD:
`````text
        output, and it must still run."""
        sweep_argv = docker_args.exec_argv(
`````

NEW:
`````text
        output, and it must still run."""
        self._export_unfinished = True
        sweep_argv = docker_args.exec_argv(
`````

## PAIR 4
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 505-509 at the base; the nearest definition above the change is `finalize` (line 422).

OLD:
`````text
            self._export_failed = True
            if aside is not None:
                self._restore_prior_worktree(aside)
            return artifacts
        if aside is not None:
`````

NEW:
`````text
            # (_export_unfinished stays True: stop() keeps the volume.)
            if aside is not None:
                self._restore_prior_worktree(aside)
            return artifacts
        self._export_unfinished = False
        if aside is not None:
`````

## PAIR 5
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is line 599 at the base; the nearest definition above the change is `_fail` (line 354).

OLD:
`````text
        return _fail(f"docker step failed: {e}")
`````

NEW:
`````text
        return _fail(f"docker step failed: {e}")
    except BaseException:
        # Anything not handled above (a bug, Ctrl-C): do not strand the export
        # container (`runs export` would then fail on the name), keep the
        # volume, and let the original exception through unchanged.
        try:
            _cleanup(keep_volume=True)
        except Exception:
            pass
        raise
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is line 680 at the base; the nearest definition above the change is `cmd_export` (line 676).

OLD:
`````text
    docker-sandbox run."""
`````

NEW:
`````text
    docker-sandbox run.

    One exception to "never remove anything this invocation did not create"
    (DockerSandbox.check_name_collision): a leftover `<container>-export` from an
    interrupted export of this same run is removed first. It is the run's own
    by-product and holds no data (export_create_argv mounts the volume and the
    objects dir read-only; its tmpfs scratch is rebuilt by every export). The
    removal goes through _clean_docker_resource, so it only touches that exact
    name and only when its labels match this run and repo."""
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 741-742 at the base; the nearest definition above the change is `cmd_export` (line 676).

OLD:
`````text
                                   max_worktree_files=args.max_worktree_files)
    uid, gid = _uid_gid()
`````

NEW:
`````text
                                   max_worktree_files=args.max_worktree_files)
    leftover = f"{docker_args.container_name(args.slug)}-export"
    clean_log: list = []
    _clean_docker_resource("container", leftover, data["repo"], args.slug, clean_log)
    if ("removed-container", leftover) in clean_log:
        print(f"removed leftover export container {leftover} from an interrupted export",
              file=sys.stderr)
    uid, gid = _uid_gid()
`````

## PAIR 8
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is line 1606 at the base; the nearest definition above the change is `test_finalize_sweep_docker_error_is_contained_export_still_runs` (line 1603).

OLD:
`````text
    # so would leave _export_failed False while nothing was ever exported,
`````

NEW:
`````text
    # so would skip the export while nothing was ever exported,
`````

## PAIR 9
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is line 1635 at the base; the nearest definition above the change is `fake_export_run` (line 1624).

OLD:
`````text
    assert sb._export_failed is False
`````

NEW:
`````text
    assert sb._export_unfinished is False
`````

## PAIR 10
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is line 1727 at the base; the nearest definition above the change is `track_host_read_tree` (line 1718).

OLD:
`````text
    assert sb._export_failed is True
`````

NEW:
`````text
    assert sb._export_unfinished is True
`````

## PAIR 11
FILE: tests/test_export_flow.py
KIND: edit_file
old is line 934 at the base; the nearest definition above the change is `test_export_run_nested_splice_rc128` (line 905).

OLD:
`````text
    assert artifacts.export_status.startswith("export_failed: nested repository splice failed at a")
`````

NEW:
`````text
    assert artifacts.export_status.startswith("export_failed: nested repository splice failed at a")


def _export_interrupted_mid_flow(tmp_path, empty_worktree, *, rm_raises=False):
    fake = FakeDocker()
    fake.script(["create"], _ok())
    fake.script(["exec"], _ok())

    def custom_run(argv, *, timeout, stdin=None):
        if "add" in argv and "-A" in argv:
            fake.calls.append((list(argv), timeout, stdin))
            raise KeyboardInterrupt()
        if rm_raises and argv[:2] == ["rm", "-f"]:
            fake.calls.append((list(argv), timeout, stdin))
            raise RuntimeError("cleanup broke")
        return fake.run(argv, timeout=timeout, stdin=stdin)

    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    with pytest.raises(KeyboardInterrupt):
        export_run(
            DockerConfig(), slug="abc123", base_commit="deadbeef" * 5, worktree=empty_worktree,
            run_dir=run_dir, objects_dir=Path("/repo/.git/objects"),
            image_ref="dirtywork/worker@sha256:" + "a" * 64, uid=501, gid=20,
            repo_label="deadbeef", run=custom_run, popen=fake.popen,
        )
    return fake


def test_export_run_interrupt_removes_export_container_keeps_volume(tmp_path, empty_worktree):
    fake = _export_interrupted_mid_flow(tmp_path, empty_worktree)
    assert any(c[0] == ["rm", "-f", "dw-abc123-export"] for c in fake.calls)
    assert not any(c[0][:2] == ["volume", "rm"] for c in fake.calls)


def test_export_run_interrupt_survives_a_failing_cleanup(tmp_path, empty_worktree):
    # the KeyboardInterrupt (checked by pytest.raises in the helper) must not
    # be replaced by the cleanup's own RuntimeError
    fake = _export_interrupted_mid_flow(tmp_path, empty_worktree, rm_raises=True)
    assert any(c[0] == ["rm", "-f", "dw-abc123-export"] for c in fake.calls)
`````

## PAIR 12
FILE: tests/test_runs.py
KIND: edit_file
old is line 1785 at the base; the nearest definition above the change is `concurrent_export` (line 1775).

OLD:
`````text
    assert updated['review_started_at'] == 'earlier'
`````

NEW:
`````text
    assert updated['review_started_at'] == 'earlier'


def _export_with_container_fake(monkeypatch, repo, *, leftover_present):
    """docker_cli.run fake for cmd_export: records argvs; the `-export` container
    exists (labelled for slug1 + repo) until it is `rm -f`ed."""
    calls = []
    state = {"present": leftover_present}
    label = f"slug1\t{docker_args.repo_label(Path(repo))}".encode()

    def fake_run(argv, timeout=None):
        calls.append(list(argv))
        if argv[:1] == ["inspect"]:
            if state["present"]:
                return FakeCaptured(0, label)
            return FakeCaptured(1, b"Error: No such object: " + argv[-1].encode())
        if argv[:2] == ["rm", "-f"]:
            state["present"] = False
        return FakeCaptured(0)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir",
                        lambda repo: Path(repo) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image",
                        lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run",
                        lambda cfg, **kw: RunArtifacts(export_status="ok"))
    return calls


def test_cmd_export_removes_leftover_export_container_first(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    calls = _export_with_container_fake(monkeypatch, repo, leftover_present=True)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert [c for c in calls if c[:2] == ["rm", "-f"]] == [["rm", "-f", "dw-slug1-export"]]
    assert "removed leftover export container dw-slug1-export" in capsys.readouterr().err


def test_cmd_export_without_leftover_removes_nothing(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    calls = _export_with_container_fake(monkeypatch, repo, leftover_present=False)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert not [c for c in calls if c[:1] == ["rm"]]
    assert "leftover" not in capsys.readouterr().err
`````

## PAIR 13
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""finalize() must keep the volume unless the export finished: until then it
holds the only complete copy of the worker's output."""
from __future__ import annotations

import pytest

from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.export import RunArtifacts
from tests.test_docker_sandbox import (  # noqa: F401  (fixtures)
    docker, started, _fake_repo,
)


def _volume_rms(fake):
    return [c[0] for c in fake.calls if c[0][:2] == ["volume", "rm"]]


def _stub_export(monkeypatch, status="ok"):
    monkeypatch.setattr(
        docker_mod.export, "export_run",
        lambda cfg, **kw: RunArtifacts(export_status=status))
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda wt: None)


def _raise_once_on(sb, pred, exc):
    real = sb._run
    state = {"fired": False}

    def run(argv, *, timeout, stdin=None):
        if not state["fired"] and pred(argv):
            state["fired"] = True
            raise exc
        return real(argv, timeout=timeout, stdin=stdin)

    sb._run = run


def _is_sweep(argv):
    return "-regextype" in argv


def _is_container_rm(argv):
    return argv[:2] == ["rm", "-f"]


@pytest.mark.parametrize("pred,exc", [
    (_is_sweep, KeyboardInterrupt()),
    (_is_container_rm, KeyboardInterrupt()),
    (_is_sweep, RuntimeError("boom")),
], ids=["interrupt-at-sweep", "interrupt-at-container-rm", "runtime-error-at-sweep"])
def test_exception_before_export_keeps_volume(started, monkeypatch, pred, exc):
    sb, fake, _ = started
    _stub_export(monkeypatch)
    _raise_once_on(sb, pred, exc)
    with pytest.raises(type(exc)):
        sb.finalize()
    sb.stop()
    assert _volume_rms(fake) == []


def test_interrupt_inside_export_run_keeps_volume(started, monkeypatch):
    sb, fake, _ = started

    def ki(cfg, **kw):
        raise KeyboardInterrupt()

    monkeypatch.setattr(docker_mod.export, "export_run", ki)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    sb.stop()
    assert _volume_rms(fake) == []


def test_kept_volume_hint_names_volume_and_command_once(started, monkeypatch, capsys):
    sb, _, _ = started
    _stub_export(monkeypatch)
    _raise_once_on(sb, _is_sweep, KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert capsys.readouterr().err == ""
    sb.stop()
    sb.stop()  # stop() returns early on a second call
    err = capsys.readouterr().err
    assert err.count(sb.volume) == 1
    assert f"dirtywork runs export {sb._slug}" in err


def test_exception_after_finished_export_does_not_keep_volume_or_hint(started, monkeypatch, capsys):
    sb, fake, _ = started
    _stub_export(monkeypatch)

    def boom(wt):
        raise RuntimeError("read-tree failed")

    monkeypatch.setattr(docker_mod, "host_read_tree", boom)
    with pytest.raises(RuntimeError):
        sb.finalize()
    assert sb._export_unfinished is False
    sb.stop()
    assert len(_volume_rms(fake)) == 1
    assert "kept" not in capsys.readouterr().err


def test_successful_finalize_still_removes_volume(started, monkeypatch):
    sb, fake, _ = started
    _stub_export(monkeypatch)
    sb.finalize()
    sb.stop()
    assert len(_volume_rms(fake)) == 1


def test_export_failed_still_keeps_volume(started, monkeypatch, capsys):
    sb, fake, _ = started
    _stub_export(monkeypatch, status="export_failed: nope")
    sb.finalize()
    sb.stop()
    assert _volume_rms(fake) == []
    assert f"dirtywork runs export {sb._slug}" in capsys.readouterr().err
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_docker_finalize_keeps_volume.py tests/test_docker_sandbox.py tests/test_export_flow.py tests/test_runs.py` (expect `354 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

Then call finish.
```````

Resume feedback, as sent with `dirtywork resume <first slug> --feedback-file` (1269 bytes, one edit pair). Save as `feedback-112-m1-w6-resume.txt`.

<!-- feedback m1-w6-resume -->
```````text
Review feedback for brief M1-W6. One comment in `tests/test_docker_sandbox.py` (about line 1606, inside `test_finalize_sweep_docker_error_is_contained_export_still_runs`) is not the text the brief gave, and it is now false: after this change an exception that leaves `finalize()` keeps `_export_unfinished` True.

Touch ONLY `tests/test_docker_sandbox.py`. Make exactly one edit_file call with the exact old/new text below. Do not change anything else in this file or in any other file.

OLD (these three lines occur exactly once):
`````text
    # so would leave _export_unfinished False while nothing was ever exported,
    # and stop() would then delete the volume out from under a transient
    # docker hiccup, destroying the run's real output. The sweep is
`````

NEW:
`````text
    # so would end the run with nothing exported over a transient docker
    # hiccup: the volume is kept (_export_unfinished stays True), but the
    # run's real output never reaches the host. The sweep is
`````

## VERIFY
1. `python3 -m pytest -q -p no:cacheprovider tests/test_docker_sandbox.py` (expect `186 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

Then call finish.
```````

#### Brief M1-W6R1

A review-fix brief added on 2026-12-12. An external review of PR #236 (the M1-W6 change) asked for changes. It had two blocking findings: two `dirtywork runs export` of one run at the same time could destroy the work, and a Ctrl-C at the end of a resumed run could still lose the new edits. It had two smaller ones: `runs export` could refuse after an interrupt, and the git index was wrong after `runs export`. All four were reproduced with failing tests before anything was changed. The fix is three briefs, M1-W6R1 to M1-W6R3, one run each, stacked on the PR's branch. This is the first. The export never removes the Docker volume any more: whoever called it does, after the work is safe on the host. An interrupted export puts the worktree back as it was, and a second `finalize()` does not export twice. The ledger for all three runs is `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r-ledger.md`.

Files: `dirtywork/runs.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_export_flow.py`, `tests/test_volume_outlives_export.py` (new), `tests/test_volume_outlives_export_amendments.py` (new).

Save as `brief-m1-w6r1.txt` (35564 bytes, 13 edit pairs, 6 files).

<!-- brief m1-w6r1 -->
```````text
Issue #211, brief M1-W6R1 (the volume goes last). This is review fix 1 of 3 for the change that keeps the Docker volume when a run is interrupted while it finishes. Until now the export step removed the Docker volume itself as its last action, so an interrupt right after that could leave the newest work nowhere. Now the export never removes the volume: the caller does, after the work is safe on the host; an interrupted export puts the worktree back as it was; and a second call of the finishing step does not export twice.

Touch ONLY these files: `dirtywork/runs.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_export_flow.py`, `tests/test_volume_outlives_export.py`, `tests/test_volume_outlives_export_amendments.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Four files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below, one pair at a time, in the order given. Two files are new (`tests/test_volume_outlives_export.py` and `tests/test_volume_outlives_export_amendments.py`): write each one with ONE write_file call holding the whole content, never in pieces and never with append_file, with exactly the CONTENT below and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 782-789 at the base; the nearest definition above the change is `merge_export` (line 763).

OLD:
`````text
        print(f"error: export failed: {artifacts.export_status}\n"
              f"the volume was kept, so this command can be retried after raising a limit",
              file=sys.stderr)
        return 1
    print(f"exported '{args.slug}' into {worktree}")
    if artifacts.diff_stat:
        print(artifacts.diff_stat)
    return 0
`````

NEW:
`````text
        print(f"error: export failed: {artifacts.export_status}\n"
              f"the volume was kept, so this command can be retried after raising a limit",
              file=sys.stderr)
        return 1
    if not args.keep_volume:
        # export_run never removes the volume; the work is on the host and run.json
        # says so, so the volume goes last (labels are checked, as in `runs clean`).
        volume_log: list = []
        _clean_docker_resource("volume", volume, data["repo"], args.slug, volume_log)
        if any(kind == "skip-volume" for kind, _ in volume_log):
            print(f"warning: the work is exported, but docker volume {volume} could not be "
                  f"removed; remove it with: docker volume rm {volume}", file=sys.stderr)
    print(f"exported '{args.slug}' into {worktree}")
    if artifacts.diff_stat:
        print(artifacts.diff_stat)
    return 0
`````

## PAIR 2
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 237-246 at the base; the nearest definition above the change is `__init__` (line 209).

OLD:
`````text
        self.watchdog = None
        self._objects_dir = None
        # The export has not finished, so the volume may hold the only complete
        # copy of the work and stop() keeps it. True from the start of
        # finalize() until export_run has returned a finished export.
        self._export_unfinished = False
        self._reset_this_call = False  # Track if reset happened in current bash call
        self._shutting_down = False
        # Lock order: _reap_lock -> _reset_lock -> _notices_lock
        self._reap_lock = threading.Lock()
`````

NEW:
`````text
        self.watchdog = None
        self._objects_dir = None
        # The export has not finished, so the volume may hold the only complete
        # copy of the work and stop() keeps it. True from the start of
        # finalize() until export_run has returned a finished export. stop()
        # (via _stop_volume) is the only place a run's volume is removed;
        # export_run never removes it.
        self._export_unfinished = False
        self._finalized = None  # the RunArtifacts of a fully successful finalize()
        self._exported = None  # (artifacts, aside) of an export that came back ok
        self._reset_this_call = False  # Track if reset happened in current bash call
        self._shutting_down = False
        # Lock order: _reap_lock -> _reset_lock -> _notices_lock
        self._reap_lock = threading.Lock()
`````

## PAIR 3
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 432-439 at the base; the nearest definition above the change is `finalize` (line 432).

OLD:
`````text
    def finalize(self) -> export.RunArtifacts:
        """Spec §2 steps 10-11: stop the worker container (but NOT the
        volume — export needs it), export into the still-empty host
        worktree, then host_read_tree — the one host git command allowed to
        touch anything the worker produced. `RunArtifacts.untracked` stays ""
        in docker mode: the export's `git add -A` before `write-tree` already
        folds new files into `diff_stat`/`diff.patch`, so there is nothing
        separate to report.
`````

NEW:
`````text
    def finalize(self) -> export.RunArtifacts:
        """Spec §2 steps 10-11: stop the worker container (but NOT the
        volume — export needs it), export into the still-empty host
        worktree, then host_read_tree — the one host git command allowed to
        touch anything the worker produced. The volume stays: export_run
        never removes it, stop() does, once the export has finished. A second
        call after a fully successful finalize returns the first result and
        does nothing else. `RunArtifacts.untracked` stays ""
        in docker mode: the export's `git add -A` before `write-tree` already
        folds new files into `diff_stat`/`diff.patch`, so there is nothing
        separate to report.
`````

## PAIR 4
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 465-472 at the base; the nearest definition above the change is `finalize` (line 432).

OLD:
`````text
        boundary: a `DockerError` here (timeout, daemon hiccup) is caught
        and reported, never allowed to escape and skip export -- the salvage
        path (export -> host_read_tree) is what actually protects the run's
        output, and it must still run."""
        self._export_unfinished = True
        sweep_argv = docker_args.exec_argv(
            self.container, ["/usr/bin/find", "/work", "-type", "f", "-regextype",
                             "posix-extended", "-regex", TMP_FIND_REGEX, "-print", "-delete"])
`````

NEW:
`````text
        boundary: a `DockerError` here (timeout, daemon hiccup) is caught
        and reported, never allowed to escape and skip export -- the salvage
        path (export -> host_read_tree) is what actually protects the run's
        output, and it must still run."""
        if self._finalized is not None:
            return self._finalized
        if self._exported is not None:
            return self._finish_export(*self._exported)
        self._export_unfinished = True
        sweep_argv = docker_args.exec_argv(
            self.container, ["/usr/bin/find", "/work", "-type", "f", "-regextype",
                             "posix-extended", "-regex", TMP_FIND_REGEX, "-print", "-delete"])
`````

## PAIR 5
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 497-513 at the base; the nearest definition above the change is `finalize` (line 432).

OLD:
`````text
                worktree=self._worktree, run_dir=self.run_dir, objects_dir=self._objects_dir,
                image_ref=self.image_ref, uid=self.uid, gid=self.gid, repo_label=label,
                run=self._run, popen=self._popen,
            )
        except BaseException:
            # export_run converts its own failures to export_failed; anything
            # that still escapes (a bug, Ctrl-C) must not leave the prior work
            # stranded in the stash.
            if aside is not None:
                self._restore_prior_worktree(aside)
            raise
        artifacts.watchdog_violation = watchdog_violation
        artifacts.watchdog_violation_kind = watchdog_violation_kind
        if artifacts.export_status.startswith("export_failed"):
            # Leave the host worktree as it was: on a fresh run that is the
            # .git file only (read-tree after a failed export would make host
            # `git status` claim mass deletions that never happened); on a
`````

NEW:
`````text
                worktree=self._worktree, run_dir=self.run_dir, objects_dir=self._objects_dir,
                image_ref=self.image_ref, uid=self.uid, gid=self.gid, repo_label=label,
                run=self._run, popen=self._popen,
            )
            artifacts.watchdog_violation = watchdog_violation
            artifacts.watchdog_violation_kind = watchdog_violation_kind
            if not artifacts.export_status.startswith("export_failed"):
                self._exported = (artifacts, aside)
        except BaseException:
            # export_run converts its own failures to export_failed; anything
            # that still escapes (a bug, Ctrl-C) must not leave the prior work
            # stranded in the stash. Once the export is remembered as finished
            # the new files stay and a second finalize() ends the bookkeeping.
            if aside is not None and self._exported is None:
                self._restore_prior_worktree(aside)
            raise
        if artifacts.export_status.startswith("export_failed"):
            # Leave the host worktree as it was: on a fresh run that is the
            # .git file only (read-tree after a failed export would make host
            # `git status` claim mass deletions that never happened); on a
`````

## PAIR 6
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 516-527 at the base; the nearest definition above the change is `finalize` (line 432).

OLD:
`````text
            # (_export_unfinished stays True: stop() keeps the volume.)
            if aside is not None:
                self._restore_prior_worktree(aside)
            return artifacts
        self._export_unfinished = False
        if aside is not None:
            shutil.rmtree(aside, ignore_errors=True)
        host_read_tree(self._worktree)
        return artifacts

    def _stash_prior_worktree(self) -> Path:
        """Resume: export_run requires a host worktree holding only the .git
`````

NEW:
`````text
            # (_export_unfinished stays True: stop() keeps the volume.)
            if aside is not None:
                self._restore_prior_worktree(aside)
            return artifacts
        return self._finish_export(artifacts, aside)

    def _finish_export(self, artifacts, aside):
        """The bookkeeping after a finished export; safe to repeat. A second
        finalize() after an interrupt here ends up in it again instead of
        exporting twice."""
        self._export_unfinished = False
        if aside is not None:
            shutil.rmtree(aside, ignore_errors=True)
        host_read_tree(self._worktree)
        self._finalized = artifacts
        return artifacts

    def _stash_prior_worktree(self) -> Path:
        """Resume: export_run requires a host worktree holding only the .git
`````

## PAIR 7
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 297-305 at the base; the nearest definition above the change is `export_run` (line 295).

OLD:
`````text
               popen=subprocess.Popen) -> RunArtifacts:
    """Spec §7: the whole export flow, run against a FRESH container (never
    the worker's own). Any ExportError leaves the worktree cleaned back to
    just the .git file and the volume intact (`runs export <slug>` can
    retry after the operator raises a limit)."""
    diff_stat = ""
    patch_path = None
    dropped_git_entries: list = []
    escaping_symlinks: list = []
`````

NEW:
`````text
               popen=subprocess.Popen) -> RunArtifacts:
    """Spec §7: the whole export flow, run against a FRESH container (never
    the worker's own). Any ExportError leaves the worktree cleaned back to
    just the .git file and the volume intact (`runs export <slug>` can
    retry after the operator raises a limit).

    The Docker volume is the last thing to go: this function never removes
    it. Whoever called it removes the volume, and only after the exported
    work is safe on the host. An interrupted export leaves the worktree as it
    was before the export began and keeps the volume."""
    diff_stat = ""
    patch_path = None
    dropped_git_entries: list = []
    escaping_symlinks: list = []
`````

## PAIR 8
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 338-359 at the base; the nearest definition above the change is `export_run` (line 295).

OLD:
`````text
        except docker_cli.DockerError:
            pass
        return RunArtifacts(export_status=f"export_failed: cannot start export tether: {e}")

    def _cleanup(keep_volume: bool) -> None:
        try:
            run(["rm", "-f", name], timeout=docker_cli.T_LIFECYCLE)
        except docker_cli.DockerError:
            pass
        lifecycle.close_tether(tether)
        if not keep_volume:
            try:
                run(["volume", "rm", docker_args.volume_name(slug)], timeout=docker_cli.T_QUERY)
            except docker_cli.DockerError:
                pass

    def _fail(reason: str) -> RunArtifacts:
        _cleanup(keep_volume=True)  # export_failed always keeps the volume for retry
        _cleanup_to_dot_git_only(worktree)
        return RunArtifacts(
            diff_stat=diff_stat, patch_path=patch_path,
            worktree_bytes=worktree_bytes, worktree_files=worktree_files,
`````

NEW:
`````text
        except docker_cli.DockerError:
            pass
        return RunArtifacts(export_status=f"export_failed: cannot start export tether: {e}")

    def _cleanup() -> None:
        try:
            run(["rm", "-f", name], timeout=docker_cli.T_LIFECYCLE)
        except docker_cli.DockerError:
            pass
        lifecycle.close_tether(tether)

    def _fail(reason: str) -> RunArtifacts:
        _cleanup()  # the volume is never removed here; export_failed keeps it for retry
        _cleanup_to_dot_git_only(worktree)
        return RunArtifacts(
            diff_stat=diff_stat, patch_path=patch_path,
            worktree_bytes=worktree_bytes, worktree_files=worktree_files,
`````

## PAIR 9
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 586-594 at the base; the nearest definition above the change is `_fail` (line 354).

OLD:
`````text
        worktree_bytes = report.bytes
        worktree_files = report.files
        escaping_symlinks = report.escaping_symlinks

        _cleanup(keep_volume=cfg.keep_volume)

    except (SandboxError, OSError) as e:
        # OSError alongside SandboxError: popen()/os.open()/file writes in
        # the steps above are raw OS calls with no docker_cli wrapper to
`````

NEW:
`````text
        worktree_bytes = report.bytes
        worktree_files = report.files
        escaping_symlinks = report.escaping_symlinks

        _cleanup()

    except (SandboxError, OSError) as e:
        # OSError alongside SandboxError: popen()/os.open()/file writes in
        # the steps above are raw OS calls with no docker_cli wrapper to
`````

## PAIR 10
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 600-608 at the base; the nearest definition above the change is `_fail` (line 354).

OLD:
`````text
    except BaseException:
        # Anything not handled above (a bug, Ctrl-C): do not strand the export
        # container (`runs export` would then fail on the name), keep the
        # volume, and let the original exception through unchanged.
        try:
            _cleanup(keep_volume=True)
        except Exception:
            pass
        raise
`````

NEW:
`````text
    except BaseException:
        # Anything not handled above (a bug, Ctrl-C): do not strand the export
        # container (`runs export` would then fail on the name), keep the
        # volume, and let the original exception through unchanged.
        # The worktree held only the .git file when this export began (checked at
        # the top of the function), so everything else in it is this export's own
        # partial write; the volume still holds the complete copy. The wipe is local
        # and fast, so it goes first: a second Ctrl-C in the docker call must not skip it.
        try:
            _cleanup_to_dot_git_only(worktree)
        except Exception:
            pass
        try:
            _cleanup()
        except Exception:
            pass
        raise
`````

## PAIR 11
FILE: tests/test_export_flow.py
KIND: edit_file
old is lines 87-95 at the base; the nearest definition above the change is `test_export_run_happy_path` (line 54).

OLD:
`````text
    assert artifacts.worktree_files == 1
    assert (empty_worktree / "hello.txt").read_bytes() == b"hi there"
    assert artifacts.patch_path == str(run_dir / "diff.patch")
    assert (run_dir / "diff.patch").read_bytes() == b"diff --git a/x b/x\n+hi\n"
    assert any(c[0][:2] == ["volume", "rm"] for c in fake.calls)

    create_argv = next(c[0] for c in fake.calls if c[0][0] == "create")
    assert create_argv[create_argv.index("--network") + 1] == "none"
    assert any(a.startswith("type=volume") and "readonly" in a and "dw-abc123-work" in a
`````

NEW:
`````text
    assert artifacts.worktree_files == 1
    assert (empty_worktree / "hello.txt").read_bytes() == b"hi there"
    assert artifacts.patch_path == str(run_dir / "diff.patch")
    assert (run_dir / "diff.patch").read_bytes() == b"diff --git a/x b/x\n+hi\n"
    # the volume is the caller's to remove, after the export is safe on the host
    assert not any(c[0][:2] == ["volume", "rm"] for c in fake.calls)

    create_argv = next(c[0] for c in fake.calls if c[0][0] == "create")
    assert create_argv[create_argv.index("--network") + 1] == "none"
    assert any(a.startswith("type=volume") and "readonly" in a and "dw-abc123-work" in a
`````

## PAIR 12
FILE: tests/test_volume_outlives_export.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""M1-W6 commit 1: the Docker volume is removed last, by the caller of export_run, never by
export_run itself. An interrupted export leaves the worktree as it was and keeps the volume."""
from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox import docker_args, export as export_mod
from dirtywork.sandbox.docker_args import DockerConfig
from dirtywork.sandbox.export import EXPORT_GIT_ENTRIES_SCRIPT, RunArtifacts, export_run, worktree_is_pristine
from tests.docker_fakes import FakeDocker, _ok
from tests.test_docker_sandbox import docker, _fake_repo, _started_worktree  # noqa: F401
from tests.test_runs import FakeCaptured, _docker_run_json, _empty_worktree, _export_args, repo  # noqa: F401

BASE = "deadbeef" * 5
SLUG = "new1"
XNAME = "dw-new1-export"


def _tar(*files) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, content in files:
            i = tarfile.TarInfo(name)
            i.size = len(content)
            t.addfile(i, io.BytesIO(content))
    return buf.getvalue()


def _index_of(tar_bytes) -> bytes:
    """`git ls-files -s -z` output listing exactly the files of the scripted archive."""
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as t:
        return b"".join(b"100644 " + b"b" * 40 + b" 0\t" + m.name.encode() + b"\0" for m in t.getmembers())


def _script_export(fake, name, tar_bytes):
    fake.script(["exec", "-w", "/work", name, "/bin/sh", "-c", EXPORT_GIT_ENTRIES_SCRIPT], _ok(b""))
    fake.script(["exec", "-w", "/work", name, "/usr/bin/git", "ls-files", "-s", "-z"], _ok(_index_of(tar_bytes)))
    fake.script(["exec", "-w", "/work", name, "/usr/bin/git", "write-tree"], _ok(b"tree1\n"))
    fake.script(["exec", "-w", "/work", name, "/usr/bin/git", "diff", "--stat", BASE, "tree1"],
                _ok(b" 1 file changed\n"))
    fake.script_popen_stdout(["docker", "exec", "-w", "/work", name, "/usr/bin/git", "diff", BASE, "tree1"], b"diff\n")
    fake.script_popen_stdout(["docker", "exec", "-w", "/work", name, "/usr/bin/git", "archive",
                              "--format=tar", "tree1"], tar_bytes)


def _volume_rms(fake):
    return [c[0] for c in fake.calls if c[0][:2] == ["volume", "rm"]]


def _started(docker, tmp_path, *, seeded):
    sb, fake, _ = docker
    repo_dir, worktree = _started_worktree(tmp_path)
    if seeded:
        sb.start(worktree, repo_dir, SLUG, BASE, branch="dirtywork/orig", seed_from_worktree=True)
        (worktree / "old.txt").write_text("PRIOR WORK")
    else:
        sb.start(worktree, repo_dir, SLUG, BASE)
    _script_export(fake, XNAME, _tar(("new.txt", b"NEW WORK")))
    fake.calls.clear()
    return sb, fake, worktree


def test_resumed_interrupt_after_extraction_keeps_volume_and_prior_content(docker, tmp_path, monkeypatch, capsys):
    # regression guard: also passes at 60289a8 (finalize restores the stash itself); it pins the rule end to end
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    fired = []

    def rm_export(argv):
        if argv[-1] == XNAME and not fired:
            fired.append(1)
            raise KeyboardInterrupt()
        return _ok()

    fake.script(["rm", "-f"], rm_export)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert _volume_rms(fake) == []
    assert (wt / "old.txt").read_text() == "PRIOR WORK"
    assert not (wt / "new.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err.count(sb.volume) == 1


def test_fresh_interrupt_in_the_middle_of_extraction_leaves_the_worktree_pristine(tmp_path, monkeypatch):
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /somewhere\n")
    fake = FakeDocker()
    _script_export(fake, XNAME, _tar(("a.txt", b"A"), ("b.txt", b"B")))
    real_open, seen = export_mod.open_nofollow, []

    def interrupting_open(path, *a, **kw):
        if str(path).startswith(str(wt)):
            seen.append(path)
            if len(seen) == 2:
                raise KeyboardInterrupt()
        return real_open(path, *a, **kw)

    monkeypatch.setattr(export_mod, "open_nofollow", interrupting_open)
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    with pytest.raises(KeyboardInterrupt):
        export_run(DockerConfig(), slug=SLUG, base_commit=BASE, worktree=wt, run_dir=run_dir,
                   objects_dir=Path("/repo/.git/objects"), image_ref="dirtywork/worker@sha256:" + "a" * 64,
                   uid=501, gid=20, repo_label="deadbeef", run=fake.run, popen=fake.popen)
    assert len(seen) == 2  # the first file really was written before the interrupt
    assert worktree_is_pristine(wt)
    assert _volume_rms(fake) == []


def test_successful_finalize_then_stop_removes_the_volume_once_and_last(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=False)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    assert sb.finalize().export_status == "ok"
    assert _volume_rms(fake) == []
    sb.stop()
    argvs = [c[0] for c in fake.calls]
    assert len(_volume_rms(fake)) == 1
    assert argvs.index(["rm", "-f", XNAME]) < argvs.index(_volume_rms(fake)[0])
    assert argvs[-1] == _volume_rms(fake)[0]


def test_second_finalize_after_success_returns_the_same_object_and_does_nothing(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=False)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    first = sb.finalize()
    calls = len(fake.calls)
    before = {p.name: p.stat().st_mtime_ns for p in wt.iterdir()}
    assert sb.finalize() is first
    assert len(fake.calls) == calls
    assert {p.name: p.stat().st_mtime_ns for p in wt.iterdir()} == before


def test_failed_finalize_is_not_remembered(docker, tmp_path, monkeypatch):
    # regression guard: only a fully successful finalize is remembered, a failed one may be retried
    sb, fake, wt = _started(docker, tmp_path, seeded=False)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    monkeypatch.setattr(docker_mod.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"))
    assert sb.finalize().export_status == "export_failed: x"
    monkeypatch.setattr(docker_mod.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="ok"))
    assert sb.finalize().export_status == "ok"


def _cmd_export_env(tmp_path, repo, monkeypatch, *, rm_rc=0, **run_json):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt, **run_json)
    label = f"slug1\t{docker_args.repo_label(Path(repo))}".encode()
    calls = []

    def fake_run(argv, timeout=None):
        argv = list(argv)
        if argv[:2] == ["volume", "rm"]:
            calls.append((argv, json.loads((run_dir / "run.json").read_text()).get("export_status")))
            return FakeCaptured(rm_rc)
        if argv[:2] == ["volume", "inspect"] or argv[:1] == ["inspect"]:
            return FakeCaptured(0, label)
        return FakeCaptured(0)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", lambda r: Path(r) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image", lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="ok"))
    return calls


def test_cmd_export_removes_the_volume_only_after_run_json_says_ok(tmp_path, repo, monkeypatch, capsys):
    calls = _cmd_export_env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert calls == [(["volume", "rm", "dw-slug1-work"], "ok")]
    assert "could not be removed" not in capsys.readouterr().err


# regression guard: passes at 60289a8 too (nothing removed the volume there outside export_run)
def test_cmd_export_keep_volume_removes_nothing(tmp_path, repo, monkeypatch):
    calls = _cmd_export_env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert calls == []


def test_cmd_export_failed_removal_warns_and_still_returns_0(tmp_path, repo, monkeypatch, capsys):
    _cmd_export_env(tmp_path, repo, monkeypatch, rm_rc=1)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert ("warning: the work is exported, but docker volume dw-slug1-work could not be removed; "
            "remove it with: docker volume rm dw-slug1-work") in capsys.readouterr().err
`````

## PAIR 13
FILE: tests/test_volume_outlives_export_amendments.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""M1-W6 commit 1, round 2: a second Ctrl-C in the handler, a second finalize() after an interrupt in the
bookkeeping, an interrupt in the last statement of export_run, and the 'could not be removed' warning."""
from __future__ import annotations

from pathlib import Path

import pytest

from dirtywork import runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox import export as export_mod
from dirtywork.sandbox.docker_args import DockerConfig
from dirtywork.sandbox.export import export_run, worktree_is_pristine
from tests.docker_fakes import FakeDocker, _ok
from tests.test_docker_sandbox import docker  # noqa: F401
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401
from tests.test_volume_outlives_export import (SLUG, XNAME, BASE, _cmd_export_env, _script_export, _started, _tar,
                                               _volume_rms)


def test_second_interrupt_in_the_handler_still_leaves_the_worktree_pristine(tmp_path, monkeypatch):
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /somewhere\n")
    fake = FakeDocker()
    _script_export(fake, XNAME, _tar(("a.txt", b"A"), ("b.txt", b"B")))
    real_open, seen = export_mod.open_nofollow, []

    def interrupting_open(path, *a, **kw):
        if str(path).startswith(str(wt)):
            seen.append(path)
            if len(seen) == 2:
                raise KeyboardInterrupt()
        return real_open(path, *a, **kw)

    def rm_interrupts(argv):  # the second Ctrl-C lands in the docker call of the handler
        if seen:
            raise KeyboardInterrupt()
        return _ok()

    monkeypatch.setattr(export_mod, "open_nofollow", interrupting_open)
    fake.script(["rm", "-f"], rm_interrupts)
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    with pytest.raises(KeyboardInterrupt):
        export_run(DockerConfig(), slug=SLUG, base_commit=BASE, worktree=wt, run_dir=run_dir,
                   objects_dir=Path("/repo/.git/objects"), image_ref="dirtywork/worker@sha256:" + "a" * 64,
                   uid=501, gid=20, repo_label="deadbeef", run=fake.run, popen=fake.popen)
    assert len(seen) == 2
    assert worktree_is_pristine(wt)


@pytest.mark.parametrize("seeded", [False, True])
def test_second_finalize_after_an_interrupt_in_the_bookkeeping_does_not_export_again(docker, tmp_path, monkeypatch, seeded):
    sb, fake, wt = _started(docker, tmp_path, seeded=seeded)
    reads = []

    def read_tree(w):
        reads.append(w)
        if len(reads) == 1:
            raise KeyboardInterrupt()

    monkeypatch.setattr(docker_mod, "host_read_tree", read_tree)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert (wt / "new.txt").read_text() == "NEW WORK"
    fake.calls.clear()
    artifacts = sb.finalize()
    assert artifacts.export_status == "ok"
    assert fake.calls == []
    assert len(reads) == 2
    assert sb._export_unfinished is False
    assert (wt / "new.txt").read_text() == "NEW WORK" and not stash_dir_for(wt, SLUG).exists()
    assert sb.finalize() is artifacts
    sb.stop()
    assert len(_volume_rms(fake)) == 1


def test_interrupt_in_the_last_statement_of_export_run_keeps_the_volume_and_the_prior_content(docker, tmp_path, monkeypatch, capsys):
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    real = export_mod.RunArtifacts

    def artifacts_factory(*a, **kw):
        if kw.get("export_status") == "ok":
            raise KeyboardInterrupt()
        return real(*a, **kw)

    monkeypatch.setattr(export_mod, "RunArtifacts", artifacts_factory)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert _volume_rms(fake) == []
    assert (wt / "old.txt").read_text() == "PRIOR WORK" and not (wt / "new.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err.count(sb.volume) == 1


def test_interrupt_after_export_run_returned_puts_the_prior_content_back_and_a_second_finalize_finishes(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    real, sets = export_mod.RunArtifacts, []

    class Interrupting(real):
        def __setattr__(self, name, value):
            if name == "watchdog_violation":
                sets.append(1)
                if len(sets) == 2:  # the first is the dataclass init inside export_run, the second is finalize
                    raise KeyboardInterrupt()
            super().__setattr__(name, value)

    monkeypatch.setattr(export_mod, "RunArtifacts", Interrupting)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert (wt / "old.txt").read_text() == "PRIOR WORK" and not (wt / "new.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()
    assert _volume_rms(fake) == []
    artifacts = sb.finalize()
    assert artifacts.export_status == "ok"
    assert (wt / "new.txt").read_text() == "NEW WORK" and not (wt / "old.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()


def _inspect_says_absent(monkeypatch):
    base = runs.docker_cli.run

    def fake_run(argv, timeout=None):
        if argv[:3] == ["volume", "inspect", "--format"]:
            return FakeCaptured(1, b"Error: No such volume: dw-slug1-work")
        return base(argv, timeout=timeout)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)


def test_cmd_export_says_nothing_when_the_volume_is_already_gone(tmp_path, repo, monkeypatch, capsys):
    calls = _cmd_export_env(tmp_path, repo, monkeypatch)
    _inspect_says_absent(monkeypatch)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert calls == [] and "could not be removed" not in capsys.readouterr().err


def test_cmd_export_warns_when_the_volume_cannot_be_inspected(tmp_path, repo, monkeypatch, capsys):
    _cmd_export_env(tmp_path, repo, monkeypatch)
    base = runs.docker_cli.run

    def fake_run(argv, timeout=None):
        if argv[:3] == ["volume", "inspect", "--format"]:
            return FakeCaptured(1, b"Cannot connect to the Docker daemon")
        return base(argv, timeout=timeout)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert "docker volume dw-slug1-work could not be removed" in capsys.readouterr().err
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each of the two new files end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_volume_outlives_export.py', 'tests/test_volume_outlives_export_amendments.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_flow.py tests/test_volume_outlives_export.py tests/test_volume_outlives_export_amendments.py` (expect `44 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote dropped or added on the block's last line.

Then call finish.
```````

#### Brief M1-W6R2

The second review-fix brief of 2026-12-12 (see M1-W6R1 for the review). Only one `dirtywork runs export` of a run works at a time: a lock file `.export.lock` in the run directory, taken without waiting, and `run.json` is read again once the lock is held. After a successful export the worktree's git index is read, so `git status` there is right. The ledger is `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r-ledger.md`.

Files: `dirtywork/rundir.py`, `dirtywork/runs.py`, `tests/test_export_lock_and_index.py` (new), `tests/test_export_lock_reopens_the_run.py` (new).

Save as `brief-m1-w6r2.txt` (16846 bytes, 9 edit pairs, 4 files).

<!-- brief m1-w6r2 -->
```````text
Issue #211, brief M1-W6R2 (one export at a time). This is review fix 2 of 3. Two "dirtywork runs export" commands of the same run at the same time could destroy the work. A lock file in the run directory now lets only one export of a run go at a time, the run metadata is read again once the lock is held, and after a successful export the git index of the worktree is read so that "git status" is right.

Touch ONLY these files: `dirtywork/rundir.py`, `dirtywork/runs.py`, `tests/test_export_lock_and_index.py`, `tests/test_export_lock_reopens_the_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/rundir.py`, not `/work/dirtywork/rundir.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Some lines are long; copy them whole.
Apply the pairs one at a time, in order, each with its own edit_file call. Never batch several pairs into one call. Never use append_file for a pair.
Two files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below. Two files are new (`tests/test_export_lock_and_index.py`, `tests/test_export_lock_reopens_the_run.py`): write each one with ONE write_file call holding the whole content, exactly the CONTENT below and one newline after its last line, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file at the base, and still exactly once when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 113-117 at the base; the nearest definition above the change is `run_json_signature` (line 108).

OLD:
`````text
@contextmanager
def _run_json_lock(run_dir: Path):
    # Keep the inode in place: unlinking a lock lets a second writer lock a
    # different inode. OS locks are released even if the process is killed.
    lock = run_dir / ".run.json.lock"
`````

NEW:
`````text
class ExportInProgress(OSError):
    """Another `runs export` of this run holds the export lock."""


@contextmanager
def _file_lock(lock: Path, wait: float, busy_exc, busy_msg: str):
    # Keep the inode in place: unlinking a lock lets a second writer lock a
    # different inode. OS locks are released even if the process is killed.
`````

## PAIR 2
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 137-144 at the base; the nearest definition above the change is `release` (line 135).

OLD:
`````text
        deadline = time.monotonic() + 5
        while True:
            try:
                acquire()
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise OSError(f"run metadata is busy: {lock}")
`````

NEW:
`````text
        deadline = time.monotonic() + wait
        while True:
            try:
                acquire()
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise busy_exc(f"{busy_msg}: {lock}")
`````

## PAIR 3
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 151-154 at the base; the nearest definition above the change is `release` (line 135).

OLD:
`````text
        os.close(fd)


def write_json_atomic(path: Path, data) -> None:
`````

NEW:
`````text
        os.close(fd)


def _run_json_lock(run_dir: Path):
    return _file_lock(run_dir / ".run.json.lock", 5, OSError, "run metadata is busy")


def export_lock(run_dir: Path):
    """Exclusive, non-waiting lock for one `runs export` of a run at a time.
    A different file from the run.json lock, which update_run_json takes while
    this one is held."""
    return _file_lock(run_dir / ".export.lock", 0, ExportInProgress, "export is in progress")


def write_json_atomic(path: Path, data) -> None:
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 12-14 at the base.

OLD:
`````text
from __future__ import annotations

import html
`````

NEW:
`````text
from __future__ import annotations

import contextlib
import html
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 24-25 at the base.

OLD:
`````text
from . import rundir
from .review import effective_run_status, record_note, record_verdict, start_review
`````

NEW:
`````text
from . import rundir, workspace
from .review import effective_run_status, record_note, record_verdict, start_review
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 701-704 at the base; the nearest definition above the change is `cmd_export` (line 676).

OLD:
`````text
              f"wait for it to finish before exporting", file=sys.stderr)
        return 2

    volume = data.get("volume") or ""
`````

NEW:
`````text
              f"wait for it to finish before exporting", file=sys.stderr)
        return 2

    with contextlib.ExitStack() as stack:
        try:
            stack.enter_context(rundir.export_lock(run_dir))
        except rundir.ExportInProgress:
            print(f"error: another 'runs export' of '{args.slug}' is in progress; "
                  f"wait for it to finish", file=sys.stderr)
            return 2
        except OSError as e:
            print(f"error: cannot lock run '{args.slug}' for export: {e}", file=sys.stderr)
            return 2
        # run.json may have changed while another export held the lock
        try:
            run_dir, data = _open_run(args.slug)
        except RunsError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        return _export_locked(args, run_dir, data)


def _export_locked(args, run_dir, data) -> int:
    """The body of cmd_export, run while the export lock is held."""
    volume = data.get("volume") or ""
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 784-787 at the base; the nearest definition above the change is `merge_export` (line 763).

OLD:
`````text
              file=sys.stderr)
        return 1
    if not args.keep_volume:
        # export_run never removes the volume; the work is on the host and run.json
`````

NEW:
`````text
              file=sys.stderr)
        return 1
    try:
        workspace.host_read_tree(worktree)
    except WorkspaceError as e:
        print(f"warning: the work is exported into {worktree}, but its git index could not be "
              f"read: {e}; run: git -C {worktree} read-tree HEAD", file=sys.stderr)
    if not args.keep_volume:
        # export_run never removes the volume; the work is on the host and run.json
`````

## PAIR 8
FILE: tests/test_export_lock_and_index.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""M1-W6 commit 2: one `runs export` per run at a time, and the git index is read after the export."""
from __future__ import annotations

import io
import os
import subprocess
import tarfile
import threading
from pathlib import Path

import pytest

from dirtywork import rundir, runs, workspace
from dirtywork.sandbox import RunArtifacts, export
from tests.test_runs import FakeCaptured, _docker_run_json, _empty_worktree, _export_args, repo  # noqa: F401

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
TREE = {"a.txt": b"one edited\n", "b.txt": b"two\n", "new.txt": b"new\n"}


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, env=ENV, capture_output=True, text=True, check=True).stdout


def _tar(files) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files.items():
            i = tarfile.TarInfo(name)
            i.size = len(data)
            i.mode = 0o644
            t.addfile(i, io.BytesIO(data))
    return buf.getvalue()


def _env(tmp_path, repo, monkeypatch, export_fn=None, *, wt=None, fake_read_tree=True, **run_json):
    """A docker run whose worktree is the fake `.git`-file one; docker is faked and every call recorded."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = wt or _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt, **run_json)
    calls = []

    def fake_run(argv, timeout=None):
        calls.append(list(argv))
        return FakeCaptured(0)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", lambda r: Path(r) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image", lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run", export_fn or (lambda cfg, **kw: RunArtifacts(export_status="ok")))
    if fake_read_tree:
        monkeypatch.setattr(runs.workspace, "host_read_tree", lambda w: None)
    return wt, run_dir, calls


def test_second_export_while_the_first_runs_is_refused_without_touching_docker(tmp_path, repo, monkeypatch, capsys):
    inside, release = threading.Event(), threading.Event()

    def slow_export(cfg, *, worktree, **kw):
        (worktree / "hello.txt").write_text("exported")
        inside.set()
        assert release.wait(30)
        return RunArtifacts(export_status="ok")

    wt, run_dir, calls = _env(tmp_path, repo, monkeypatch, slow_export)
    first = []
    t = threading.Thread(target=lambda: first.append(runs.cmd_export(_export_args("slug1"))), name="first")
    t.start()
    try:
        assert inside.wait(30)
        calls.clear()
        capsys.readouterr()
        assert runs.cmd_export(_export_args("slug1")) == 2
        err = capsys.readouterr().err
        assert "error: another 'runs export' of 'slug1' is in progress; wait for it to finish" in err
        assert calls == []
    finally:
        release.set()
        t.join(30)
    assert first == [0]
    assert (wt / "hello.txt").read_text() == "exported"


def test_lock_is_free_after_success(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    with rundir.export_lock(run_dir):
        pass


def test_lock_is_free_after_each_early_error_return(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    (wt / "stray.txt").write_text("x")  # not pristine: _export_locked returns 2 while the lock is held
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert "is not empty" in capsys.readouterr().err
    with rundir.export_lock(run_dir):
        pass
    (wt / "stray.txt").unlink()
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert "in progress" not in capsys.readouterr().err


def test_held_lock_refuses_then_released_lock_runs(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch)
    with rundir.export_lock(run_dir):
        assert runs.cmd_export(_export_args("slug1")) == 2
        assert "in progress" in capsys.readouterr().err
        assert calls == []
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0


def test_other_lock_error_is_reported(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch)

    def broken(run_dir):
        raise OSError("disk on fire")

    monkeypatch.setattr(rundir, "export_lock", broken)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert "error: cannot lock run 'slug1' for export: disk on fire" in capsys.readouterr().err
    assert calls == []


def test_export_lock_is_a_different_file_from_the_run_json_lock(tmp_path):
    # regression guard: update_run_json takes .run.json.lock inside the export lock
    with rundir.export_lock(tmp_path):
        rundir.write_run_json(tmp_path, {"status": "completed"})
        rundir.update_run_json(tmp_path, lambda d: d)
    assert (tmp_path / ".export.lock").exists() and (tmp_path / ".run.json.lock").exists()


def test_cmd_export_leaves_a_correct_git_index_in_a_real_worktree(tmp_path, monkeypatch, capsys):
    real = tmp_path / "realrepo"
    real.mkdir()
    _git(real, "init", "-q", "-b", "main")
    (real / "a.txt").write_text("one\n")
    (real / "b.txt").write_text("two\n")
    _git(real, "add", "-A")
    _git(real, "commit", "-q", "-m", "init")
    wt = workspace.create_worktree(real, "slug1", None, no_checkout=True)

    def fake_export_run(cfg, *, worktree, **kw):
        rep = export.extract_validated(io.BytesIO(_tar(TREE)), worktree, max_files=100, max_bytes=10_000_000)
        return RunArtifacts(export_status="ok", worktree_files=rep.files, worktree_bytes=rep.bytes)

    _env(tmp_path, real, monkeypatch, fake_export_run, wt=wt, fake_read_tree=False,
         base_commit=_git(real, "rev-parse", "HEAD").strip())
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert set(_git(wt, "status", "--porcelain").splitlines()) == {" M a.txt", "?? new.txt"}


def test_unreadable_index_warns_and_still_returns_0_and_removes_the_volume(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)

    def failing(w):
        raise workspace.WorkspaceError("boom")

    monkeypatch.setattr(runs.workspace, "host_read_tree", failing)
    cleaned = []
    monkeypatch.setattr(runs, "_clean_docker_resource",
                        lambda kind, name, r, slug, log: (cleaned.append((kind, name)), log.append(("removed-volume", name))))
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (f"warning: the work is exported into {wt}, but its git index could not be read: boom; "
            f"run: git -C {wt} read-tree HEAD") in capsys.readouterr().err
    assert ("volume", "dw-slug1-work") in cleaned
`````

## PAIR 9
FILE: tests/test_export_lock_reopens_the_run.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""M1-W6 commit 2, round 2: run.json is read again once the export lock is held."""
from __future__ import annotations

import contextlib

from dirtywork import rundir, runs
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401


def _rewriting_lock(monkeypatch, write):
    @contextlib.contextmanager
    def lock(run_dir):
        write(run_dir)  # what another export, which held the lock before us, may have done to run.json
        yield

    monkeypatch.setattr(rundir, "export_lock", lock)


def test_export_locked_gets_the_run_json_read_after_the_lock_was_taken(tmp_path, repo, monkeypatch):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    _rewriting_lock(monkeypatch, lambda d: rundir.update_run_json(d, lambda data: {**data, "export_status": "ok", "marker": 1}))
    seen = []
    monkeypatch.setattr(runs, "_export_locked", lambda args, d, data: (seen.append((d, data)), 0)[1])
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert len(seen) == 1
    assert seen[0][0] == run_dir
    assert seen[0][1]["marker"] == 1 and seen[0][1]["export_status"] == "ok"


def test_unreadable_run_json_after_the_lock_is_reported_and_nothing_runs(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch)
    _rewriting_lock(monkeypatch, lambda d: (d / "run.json").write_text("[]"))
    ran = []
    monkeypatch.setattr(runs, "_export_locked", lambda *a: ran.append(1) or 0)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert "error: run.json for 'slug1' is not a JSON object" in capsys.readouterr().err
    assert ran == [] and calls == []
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each of the two new files end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_export_lock_and_index.py', 'tests/test_export_lock_reopens_the_run.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_lock_and_index.py tests/test_export_lock_reopens_the_run.py` (expect `10 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote dropped or added on the block's last line.

Then call finish.
```````

#### Brief M1-W6R3

The third review-fix brief of 2026-12-12 (see M1-W6R1 for the review). `dirtywork runs export` can now finish a resumed run whose export never finished: it moves the worktree's earlier content into the stash folder `<worktree>.pre-resume-<slug>`, exports, moves the content back if the export fails, and keeps it and says where it is if the export succeeds. The two stash helpers move into `dirtywork/sandbox/export.py` so that `DockerSandbox` and `runs export` share them. The ledger is `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r-ledger.md`.

Files: `dirtywork/runs.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_export_finishes_interrupted_resume.py` (new).

Save as `brief-m1-w6r3.txt` (14374 bytes, 7 edit pairs, 4 files).

<!-- brief m1-w6r3 -->
```````text
Issue #211, brief M1-W6R3 (export finishes a resume). Review fix 3 of 3. After an interrupted or failed export of a RESUMED run, the worktree holds the earlier content, and "dirtywork runs export" refused it. It now moves that content aside into the stash folder, exports, puts it back if the export fails, and keeps it (and says where) if the export succeeds. The two stash helpers move into `dirtywork/sandbox/export.py` so both callers share them.

Touch ONLY these files: `dirtywork/runs.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_export_finishes_interrupted_resume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Three files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below. One file is new (`tests/test_export_finishes_interrupted_resume.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file, and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 739-742 at the base; the nearest definition above the change is `_export_locked` (line 724).

OLD:
`````text
    if not pristine:
        print(f"error: worktree {worktree} is not empty (it holds more than the .git file); "
              f"the export refuses to overwrite work already on disk", file=sys.stderr)
        return 2
`````

NEW:
`````text
    aside = None
    if not pristine:
        if data.get("resumed_from") and data.get("export_status") != "ok":
            # A resume whose export never finished: the worktree still holds the prior
            # export the resume started from. It is moved aside just before the export.
            aside = stash_dir_for(worktree, args.slug)
            if aside.exists():
                print(f"error: worktree {worktree} is not empty and a stash from the interrupted run "
                      f"is still at {aside}; dirtywork will not guess which one is newer. Check both, "
                      f"leave only the .git file in the worktree, then run this command again",
                      file=sys.stderr)
                return 2
        else:
            print(f"error: worktree {worktree} is not empty (it holds more than the .git file); "
                  f"the export refuses to overwrite work already on disk", file=sys.stderr)
            return 2
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 778-783 at the base; the nearest definition above the change is `_export_locked` (line 724).

OLD:
`````text
    uid, gid = _uid_gid()
    artifacts = export.export_run(
        cfg, slug=args.slug, base_commit=data["base_commit"], worktree=worktree,
        run_dir=run_dir, objects_dir=objects_dir, image_ref=image_ref, uid=uid, gid=gid,
        repo_label=docker_args.repo_label(repo),
    )
`````

NEW:
`````text
    uid, gid = _uid_gid()

    def _move_back() -> None:
        try:
            export.restore_worktree_content(worktree, aside)
        except OSError as e:
            print(f"warning: the worktree's earlier content could not be moved back from {aside}: {e}",
                  file=sys.stderr)

    if aside is not None:
        export.stash_worktree_content(worktree, aside)
    try:
        artifacts = export.export_run(
            cfg, slug=args.slug, base_commit=data["base_commit"], worktree=worktree,
            run_dir=run_dir, objects_dir=objects_dir, image_ref=image_ref, uid=uid, gid=gid,
            repo_label=docker_args.repo_label(repo),
        )
    except BaseException:
        if aside is not None:
            _move_back()
        raise
    if aside is not None and artifacts.export_status != "ok":
        _move_back()
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is line 821 at the base; the nearest definition above the change is `merge_export` (line 785).

OLD:
`````text
    print(f"exported '{args.slug}' into {worktree}")
`````

NEW:
`````text
    if aside is not None:
        print(f"the worktree's earlier content is kept at {aside}; delete it once you have checked "
              f"the export (resume and snapshot refuse while it is there)")
    print(f"exported '{args.slug}' into {worktree}")
`````

## PAIR 4
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 558-562 at the base; the nearest definition above the change is `_stash_prior_worktree` (line 547).

OLD:
`````text
        aside.mkdir()  # exists → FileExistsError: never reuse or clear a stash
        for entry in self._worktree.iterdir():
            if entry.name == ".git" and entry.is_file() and not entry.is_symlink():
                continue
            os.rename(str(entry), str(aside / entry.name))
`````

NEW:
`````text
        export.stash_worktree_content(self._worktree, aside)
`````

## PAIR 5
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 568-571 at the base; the nearest definition above the change is `_restore_prior_worktree` (line 565).

OLD:
`````text
        export._cleanup_to_dot_git_only(self._worktree)
        for entry in aside.iterdir():
            os.rename(str(entry), str(self._worktree / entry.name))
        aside.rmdir()
`````

NEW:
`````text
        export.restore_worktree_content(self._worktree, aside)
`````

## PAIR 6
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is line 190 at the base; the nearest definition above the change is `worktree_is_pristine` (line 190).

OLD:
`````text
def worktree_is_pristine(path: Path) -> bool:
`````

NEW:
`````text
def stash_worktree_content(worktree: Path, aside: Path) -> None:
    """Move everything in `worktree` except the .git file into the new folder `aside`.
    `aside` must not exist yet (mkdir fails: a stash is never reused or cleared)."""
    aside.mkdir()
    for entry in worktree.iterdir():
        if entry.name == ".git" and entry.is_file() and not entry.is_symlink():
            continue
        os.rename(str(entry), str(aside / entry.name))


def restore_worktree_content(worktree: Path, aside: Path) -> None:
    """Undo stash_worktree_content: clear what is in the worktree, move the stash back, remove it."""
    _cleanup_to_dot_git_only(worktree)
    for entry in aside.iterdir():
        os.rename(str(entry), str(worktree / entry.name))
    aside.rmdir()


def worktree_is_pristine(path: Path) -> bool:
`````

## PAIR 7
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""M1-W6 commit 3: `runs export` can finish an interrupted resume (the worktree holds the prior export)."""
from __future__ import annotations

import json

import pytest

from dirtywork import runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import RunArtifacts
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401


def _prior(wt):
    (wt / "old.txt").write_text("prior")
    (wt / "sub").mkdir()
    (wt / "sub" / "deep.txt").write_text("deep")


def _prior_is_back(wt, slug="slug1"):
    return ((wt / "old.txt").read_text() == "prior" and (wt / "sub" / "deep.txt").read_text() == "deep"
            and not stash_dir_for(wt, slug).exists())


def _exporting(seen=None):
    def fn(cfg, *, worktree, **kw):
        if seen is not None:
            seen.append(sorted(p.name for p in worktree.iterdir()))
        (worktree / "new.txt").write_text("exported")
        return RunArtifacts(export_status="ok")
    return fn


def test_interrupted_resume_is_finished_and_the_prior_content_is_kept_in_the_stash(tmp_path, repo, monkeypatch, capsys):
    seen = []
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _exporting(seen), resumed_from="prev", export_status="export_failed: x")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 0
    out = capsys.readouterr().out
    aside = stash_dir_for(wt, "slug1")
    assert seen == [[".git"]]
    assert (wt / "new.txt").read_text() == "exported" and not (wt / "old.txt").exists()
    assert (aside / "old.txt").read_text() == "prior" and (aside / "sub" / "deep.txt").read_text() == "deep"
    notice = (f"the worktree's earlier content is kept at {aside}; delete it once you have checked the export "
              f"(resume and snapshot refuse while it is there)")
    exported = f"exported 'slug1' into {wt}"
    assert notice in out.splitlines() and exported in out.splitlines()
    assert out.index(notice) < out.index(exported)


def test_failed_export_in_stash_mode_puts_the_prior_content_back(tmp_path, repo, monkeypatch, capsys):
    def failing(cfg, *, worktree, **kw):
        (worktree / "partial.txt").write_text("x")
        return RunArtifacts(export_status="export_failed: too many files")

    wt, _, _ = _env(tmp_path, repo, monkeypatch, failing, resumed_from="prev")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 1
    assert "error: export failed:" in capsys.readouterr().err
    assert _prior_is_back(wt) and not (wt / "partial.txt").exists()


def test_interrupt_in_stash_mode_puts_the_prior_content_back(tmp_path, repo, monkeypatch):
    def interrupted(cfg, *, worktree, **kw):
        (worktree / "partial.txt").write_text("x")
        raise KeyboardInterrupt

    wt, _, _ = _env(tmp_path, repo, monkeypatch, interrupted, resumed_from="prev")
    _prior(wt)
    with pytest.raises(KeyboardInterrupt):
        runs.cmd_export(_export_args("slug1"))
    assert _prior_is_back(wt) and not (wt / "partial.txt").exists()


@pytest.mark.parametrize("run_json", [{}, {"resumed_from": "prev", "export_status": "ok"}])
def test_other_runs_with_content_in_the_worktree_are_refused_unchanged(tmp_path, repo, monkeypatch, capsys, run_json):
    # Regression guard: not a resume, or a resume whose export already finished.
    wt, _, calls = _env(tmp_path, repo, monkeypatch, **run_json)
    _prior(wt)
    calls.clear()
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert f"error: worktree {wt} is not empty (it holds more than the .git file); " in capsys.readouterr().err
    assert _prior_is_back(wt) and calls == []


def test_existing_stash_is_refused_and_nothing_is_moved(tmp_path, repo, monkeypatch, capsys):
    ran = []
    wt, _, calls = _env(tmp_path, repo, monkeypatch, lambda cfg, **kw: ran.append(1), resumed_from="prev")
    _prior(wt)
    aside = stash_dir_for(wt, "slug1")
    aside.mkdir()
    (aside / "mine.txt").write_text("keep")
    assert runs.cmd_export(_export_args("slug1")) == 2
    err = capsys.readouterr().err
    assert (f"error: worktree {wt} is not empty and a stash from the interrupted run is still at {aside}; "
            f"dirtywork will not guess which one is newer. Check both, leave only the .git file in the worktree, "
            f"then run this command again\n") == err
    assert (wt / "old.txt").read_text() == "prior" and (aside / "mine.txt").read_text() == "keep"
    assert ran == [] and not any(c[:2] == ["volume", "rm"] for c in calls)


def test_failed_export_warns_when_the_prior_content_cannot_be_moved_back(tmp_path, repo, monkeypatch, capsys):
    def failing(cfg, *, worktree, **kw):
        return RunArtifacts(export_status="export_failed: too many files")

    def cannot_restore(worktree, aside):
        raise OSError("disk on fire")

    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch, failing, resumed_from="prev")
    _prior(wt)
    monkeypatch.setattr(runs.export, "restore_worktree_content", cannot_restore)
    assert runs.cmd_export(_export_args("slug1")) == 1
    err = capsys.readouterr().err
    aside = stash_dir_for(wt, "slug1")
    assert f"warning: the worktree's earlier content could not be moved back from {aside}: disk on fire" in err
    assert "error: export failed: export_failed: too many files" in err
    assert json.loads((run_dir / "run.json").read_text())["export_status"] == "export_failed: too many files"


def test_interrupt_with_a_move_back_that_fails_still_propagates_and_warns(tmp_path, repo, monkeypatch, capsys):
    def interrupted(cfg, *, worktree, **kw):
        raise KeyboardInterrupt

    def cannot_restore(worktree, aside):
        raise OSError("disk on fire")

    wt, _, _ = _env(tmp_path, repo, monkeypatch, interrupted, resumed_from="prev")
    _prior(wt)
    monkeypatch.setattr(runs.export, "restore_worktree_content", cannot_restore)
    with pytest.raises(KeyboardInterrupt):
        runs.cmd_export(_export_args("slug1"))
    aside = stash_dir_for(wt, "slug1")
    assert f"warning: the worktree's earlier content could not be moved back from {aside}: disk on fire\n" in capsys.readouterr().err
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_export_finishes_interrupted_resume.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_finishes_interrupted_resume.py` (expect `8 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote dropped or added on the block's last line.

Then call finish.
```````

#### Brief M1-W6R4

The fourth review-fix brief of 2026-12-12 (see M1-W6R1 for the review). It did not come from the external review: the real-Docker check of fixes 1 to 3 showed that `dirtywork runs export` interrupted with Ctrl-C ended with a Python traceback. The work was safe, but the output said nothing useful. The command now prints one line on stderr and exits with code 130. The line differs depending on whether the work had already reached the worktree. The notice about a resumed run's earlier content is now printed whenever its stash folder is there after an export. A first build with a single message was rejected in review, because that message was untrue when the interrupt came after the export had finished; this brief is the second design.

Files: `dirtywork/runs.py`, `tests/test_export_finishes_interrupted_resume.py`, `tests/test_export_lock_reopens_the_run.py`, `tests/test_export_interrupt_message.py` (new).

Save as `brief-m1-w6r4.txt` (15215 bytes, 8 edit pairs, 4 files).

<!-- brief m1-w6r4 -->
```````text
Issue #211, brief M1-W6R4 (a line, not a traceback). Review fix 4 of 4. "dirtywork runs export" interrupted with Ctrl-C ended with a Python traceback. The work was safe, but the output said nothing useful. It now prints one line that says where things stand and what to do, and exits with code 130. The line differs depending on whether the work had already reached the worktree. The notice about a resumed run's earlier content is now printed whenever its stash folder is there.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_export_finishes_interrupted_resume.py`, `tests/test_export_lock_reopens_the_run.py`, `tests/test_export_interrupt_message.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Three files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below. One file is new (`tests/test_export_interrupt_message.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file, and one newline after its last line.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 711-721 at the base; the nearest definition above the change is `cmd_export` (line 677).

OLD:
`````text
            return 2
        except OSError as e:
            print(f"error: cannot lock run '{args.slug}' for export: {e}", file=sys.stderr)
            return 2
        # run.json may have changed while another export held the lock
        try:
            run_dir, data = _open_run(args.slug)
        except RunsError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        return _export_locked(args, run_dir, data)
`````

NEW:
`````text
            return 2
        except OSError as e:
            print(f"error: cannot lock run '{args.slug}' for export: {e}", file=sys.stderr)
            return 2
        # run.json may have changed while another export held the lock
        try:
            run_dir, data = _open_run(args.slug)
        except RunsError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        progress: dict = {}
        try:
            return _export_locked(args, run_dir, data, progress)
        except KeyboardInterrupt:
            # The volume is removed only after the work is in the worktree (see _export_locked),
            # so nothing is lost whatever was interrupted: say where things stand, not a traceback.
            if "exported" in progress:
                worktree, volume = progress["exported"]
                kept = stash_dir_for(worktree, args.slug)
                print(f"interrupted: the work of '{args.slug}' is exported into {worktree}, but the last "
                      f"steps did not finish. If git status there looks wrong, run: "
                      f"git -C {worktree} read-tree HEAD."
                      + ("" if args.keep_volume else f" If docker volume {volume} still exists, remove it "
                                                     f"with: docker volume rm {volume}.")
                      + (f" The worktree's earlier content is kept at {kept}." if kept.exists() else ""),
                      file=sys.stderr)
            else:
                print(f"interrupted: 'runs export' of '{args.slug}' did not finish. If the worktree is "
                      f"missing the work, run this command again; the docker volume is kept until an "
                      f"export has finished", file=sys.stderr)
            return 130
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 724-726 at the base; the nearest definition above the change is `_export_locked` (line 724).

OLD:
`````text
def _export_locked(args, run_dir, data) -> int:
    """The body of cmd_export, run while the export lock is held."""
    volume = data.get("volume") or ""
`````

NEW:
`````text
def _export_locked(args, run_dir, data, progress) -> int:
    """The body of cmd_export, run while the export lock is held. Sets progress["exported"]
    once the work is in the worktree, for cmd_export's interrupt message."""
    volume = data.get("volume") or ""
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 811-812 at the base; the nearest definition above the change is `_move_back` (line 792).

OLD:
`````text
    if aside is not None and artifacts.export_status != "ok":
        _move_back()
`````

NEW:
`````text
    if aside is not None and artifacts.export_status != "ok":
        _move_back()
    if artifacts.export_status == "ok":
        progress["exported"] = (worktree, volume)
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 850-852 at the base; the nearest definition above the change is `merge_export` (line 814).

OLD:
`````text
    if aside is not None:
        print(f"the worktree's earlier content is kept at {aside}; delete it once you have checked "
              f"the export (resume and snapshot refuse while it is there)")
`````

NEW:
`````text
    kept = stash_dir_for(worktree, args.slug)
    if kept.exists():
        print(f"the worktree's earlier content is kept at {kept}; delete it once you have checked "
              f"the export (resume and snapshot refuse while it is there)")
`````

## PAIR 5
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 70-73 at the base; the nearest definition above the change is `interrupted` (line 65).

OLD:
`````text
    _prior(wt)
    with pytest.raises(KeyboardInterrupt):
        runs.cmd_export(_export_args("slug1"))
    assert _prior_is_back(wt) and not (wt / "partial.txt").exists()
`````

NEW:
`````text
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 130
    assert _prior_is_back(wt) and not (wt / "partial.txt").exists()
`````

## PAIR 6
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 121-123 at the base; the nearest definition above the change is `test_interrupt_with_a_move_back_that_fails_still_propagates_and_warns` (line 121).

OLD:
`````text
def test_interrupt_with_a_move_back_that_fails_still_propagates_and_warns(tmp_path, repo, monkeypatch, capsys):
    def interrupted(cfg, *, worktree, **kw):
        raise KeyboardInterrupt
`````

NEW:
`````text
def test_interrupt_with_a_move_back_that_fails_warns_and_returns_130(tmp_path, repo, monkeypatch, capsys):
    def interrupted(cfg, *, worktree, **kw):
        raise KeyboardInterrupt
`````

## PAIR 7
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 130-134 at the base; the nearest definition above the change is `cannot_restore` (line 125).

OLD:
`````text
    monkeypatch.setattr(runs.export, "restore_worktree_content", cannot_restore)
    with pytest.raises(KeyboardInterrupt):
        runs.cmd_export(_export_args("slug1"))
    aside = stash_dir_for(wt, "slug1")
    assert f"warning: the worktree's earlier content could not be moved back from {aside}: disk on fire\n" in capsys.readouterr().err
`````

NEW:
`````text
    monkeypatch.setattr(runs.export, "restore_worktree_content", cannot_restore)
    assert runs.cmd_export(_export_args("slug1")) == 130
    aside = stash_dir_for(wt, "slug1")
    err = capsys.readouterr().err
    assert f"warning: the worktree's earlier content could not be moved back from {aside}: disk on fire\n" in err
    assert err.splitlines()[-1].startswith("interrupted: 'runs export' of 'slug1' did not finish.")
`````

## PAIR 8
FILE: tests/test_export_lock_reopens_the_run.py
KIND: edit_file
old is lines 23-25 at the base; the nearest definition above the change is `test_export_locked_gets_the_run_json_read_after_the_lock_was_taken` (line 20).

OLD:
`````text
    seen = []
    monkeypatch.setattr(runs, "_export_locked", lambda args, d, data: (seen.append((d, data)), 0)[1])
    assert runs.cmd_export(_export_args("slug1")) == 0
`````

NEW:
`````text
    seen = []
    monkeypatch.setattr(runs, "_export_locked", lambda args, d, data, progress: (seen.append((d, data)), 0)[1])
    assert runs.cmd_export(_export_args("slug1")) == 0
`````

## PAIR 9
FILE: tests/test_export_interrupt_message.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""M1-W6 step 4: Ctrl-C on `runs export` ends with one message on stderr and exit 130, not a traceback."""
from __future__ import annotations

from dirtywork import rundir, runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import RunArtifacts
from tests.test_export_finishes_interrupted_resume import _exporting, _prior, _prior_is_back
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401

MESSAGE = ("interrupted: 'runs export' of 'slug1' did not finish. If the worktree is missing the work, "
           "run this command again; the docker volume is kept until an export has finished\n")


def _after(wt, *, volume=True, kept=None):
    text = (f"interrupted: the work of 'slug1' is exported into {wt}, but the last steps did not finish. "
            f"If git status there looks wrong, run: git -C {wt} read-tree HEAD.")
    if volume:
        text += " If docker volume dw-slug1-work still exists, remove it with: docker volume rm dw-slug1-work."
    if kept:
        text += f" The worktree's earlier content is kept at {kept}."
    return text + "\n"


def _interrupted(*a, **kw):
    raise KeyboardInterrupt


def _volume_rms(calls):
    return [c for c in calls if c[:2] == ["volume", "rm"]]


def _check(capsys, expected):
    captured = capsys.readouterr()
    assert captured.err == expected and captured.out == ""


def test_interrupt_inside_the_export_gives_the_before_message_and_130_and_frees_the_lock(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, MESSAGE)
    assert _volume_rms(calls) == []
    monkeypatch.setattr(runs.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="ok"))
    assert runs.cmd_export(_export_args("slug1")) == 0


def test_interrupt_after_the_export_returned_ok_keeps_the_work_and_the_volume(tmp_path, repo, monkeypatch, capsys):
    def exporting(cfg, *, worktree, **kw):
        (worktree / "new.txt").write_text("exported")
        return RunArtifacts(export_status="ok")

    wt, _, calls = _env(tmp_path, repo, monkeypatch, exporting, fake_read_tree=False)
    monkeypatch.setattr(runs.workspace, "host_read_tree", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, _after(wt))
    assert (wt / "new.txt").read_text() == "exported"
    assert _volume_rms(calls) == []


def test_interrupt_in_stash_mode_gives_the_message_and_puts_the_prior_content_back(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _interrupted, resumed_from="prev", export_status="export_failed: x")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, MESSAGE)
    assert _prior_is_back(wt) and not stash_dir_for(wt, "slug1").exists()
    assert _volume_rms(calls) == []


def test_interrupt_in_update_run_json_after_a_good_export_names_the_volume(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, _after(wt))
    assert _volume_rms(calls) == []


def test_the_after_message_has_no_volume_sentence_with_keep_volume(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 130
    _check(capsys, _after(wt, volume=False))


def test_the_after_message_names_the_stash_folder_in_stash_mode(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), resumed_from="prev", export_status="export_failed: x")
    _prior(wt)
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    kept = stash_dir_for(wt, "slug1")
    _check(capsys, _after(wt, kept=kept))
    assert (kept / "old.txt").read_text() == "prior"


def test_interrupt_after_a_failed_export_gives_the_before_message(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"))
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, MESSAGE)


def test_a_leftover_stash_folder_is_named_in_the_notice_and_left_alone(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), resumed_from="prev", export_status="export_failed: x")
    kept = stash_dir_for(wt, "slug1")
    kept.mkdir()
    (kept / "old.txt").write_text("prior")
    assert runs.cmd_export(_export_args("slug1")) == 0
    out = capsys.readouterr().out
    assert (f"the worktree's earlier content is kept at {kept}; delete it once you have checked the export "
            f"(resume and snapshot refuse while it is there)") in out.splitlines()
    assert (kept / "old.txt").read_text() == "prior" and (wt / "new.txt").read_text() == "exported"
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_export_interrupt_message.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_finishes_interrupted_resume.py tests/test_export_lock_reopens_the_run.py tests/test_export_interrupt_message.py` (expect `18 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote dropped or added on the block's last line.

Then call finish.
```````

#### Run

The six runs go in order. A run starts only after the previous result has been reviewed and its verdict recorded (see "Review"; ruled 2026-12-09). Start the sampler first, in the background (it blocks in the foreground), before each of the six runs and stop it after each (`<brief id>` is `m1-w1`, `m1-w2`, `m1-w3`, `m1-w4`, `m1-w5a`, `m1-w5b`). It appends `ts,free_gb,inactive_gb,lms_models_loaded,lms_status` every 5 seconds to the CSV and writes `<csv>.pid`:

```
cd /Users/jimschneider/repos/dirtywork
tools/soak_sampler.sh docs/superpowers/bench/<date>-issue-112-<brief id>-sampler.csv &
```

M1-W1, from `main`, with the brief passed from its file (released 0.14.1 through `pipx run --spec`; confirm flag spellings with `dirtywork run --help` for the release in use):

```
pipx run --spec 'dirtywork==0.14.1' dirtywork run "$(cat brief-112-m1-w1.txt)" \
  --repo /Users/jimschneider/repos/dirtywork \
  --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 \
  --sandbox docker --image dirtywork-worker-pytest:0.14 \
  --reasoning-effort none --max-tokens 16384 \
  --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

M1-W2, M1-W3, M1-W4, M1-W5a and M1-W5b, in that order, each stacked on the previous run's branch. The run prints its slug; use it as `@<slug of the previous brief>`. The previous run's worktree must hold only that run's reviewed change first (see Preconditions). Doc commits and counts: the full-suite counts in "Dry run" were measured on a stack with no doc commit. The contract needle test is one new function, added in the first doc commit and extended after; if a doc commit lands on a run's branch before the next brief is launched with `--branch-from`, every later full-suite count, on the host and in the container, is the row's plus one (for M1-W2: 3125 host, 3105 container, not 3124 and 3104). Making all six runs before any doc commit avoids the offset.

```
pipx run --spec 'dirtywork==0.14.1' dirtywork run "$(cat brief-112-m1-w2.txt)" \
  --repo /Users/jimschneider/repos/dirtywork \
  --branch-from @<slug of the M1-W1 run> \
  --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 \
  --sandbox docker --image dirtywork-worker-pytest:0.14 \
  --reasoning-effort none --max-tokens 16384 \
  --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

For the later briefs change the brief file name (`brief-112-m1-w3.txt` and so on) and the slug after `--branch-from @`. When each run exits, on every exit path, stop the sampler:

```
tools/soak_sampler.sh docs/superpowers/bench/<date>-issue-112-<brief id>-sampler.csv --stop
```

#### Review

For each run, in order, start the review timer first (`pipx run --spec 'dirtywork==0.14.1' dirtywork runs review-start <slug>`), then:

1. Byte comparison. The run leaves its changes uncommitted, so compare the worktree, not the branch tip: `git -C <run worktree> diff <previous run's tip> -- dirtywork tests` must equal the dry-run diff `<parent>..<commit>` limited to the same paths, from the table in "Dry run" (for M1-W1 the previous tip is the `main` commit the run started from, which must differ from `6903a10` only under `docs/`). Briefs that add files (M1-W3, M1-W4, M1-W5a, M1-W5b) leave them untracked in the run worktree, because the Docker export ends with `host_read_tree` (`dirtywork/sandbox/docker.py`, index-only against the base tree; read in the code, not confirmed with a Docker run), so `git diff` does not list them: compare each new file with `cmp` against `git -C <dry clone> show <commit>:<path>` (or compare the run directory's `diff.patch`), and check that `git -C <run worktree> status --porcelain` lists no other untracked file. The dry-run clone is the scratch clone named there; if it is gone, replay the brief on a clean export of its parent and compare. Any difference, any other touched file and any rewritten passing test is a finding. Check the edits no test can see, listed under each brief.
2. Read the run transcript for tool errors and `firewall_denial` events; note every denial and its reason code. 0.14.1 lacks the issue #225 path rule, so a `path_outside_workspace` denial would mean the relative-path line in the brief was not followed.
3. Full suite on the host, from the scratch Python 3.12 venv recipe in the project notes: `python3 -m pytest -q -p no:cacheprovider`. Expect the host count of the brief's row in "Dry run" (3109, 3124, 3131, 3148, 3167, 3235 passed in order, each with 9 skipped and 38 deselected). Inside the worker container the verify block of the brief expects the container count of the same row. Run `git diff --check`.
4. One mutation spot-check: break one production rule the brief claims to protect and confirm the new tests fail, then restore it. Suggestions, not verified here: M1-W1, let `record_verdict` skip the timer check; M1-W2, make the note refuse a superseded run; M1-W3, write the run-info file after the sandbox start; M1-W4, make the tee drop one write; M1-W5a, drop `_last_received = None` on entry to the gate; M1-W5b, drop `cancel.hold()` after `runner.run` returns.
5. Ledger row under `docs/superpowers/bench/` (see "Ledger").
6. Only M1-W5b: the real-Docker SIGHUP check on the result, before the verdict (Jim, 2026-12-09; see "Brief M1-W5b"). Record its outcome in the ledger, including any failing case. Cases A to F and X must pass on the result (X passed on the dry-run tree on 2026-12-10, after Jim's ruling on spec question 39); a failing case is a finding, and `accept` is not recorded for M1-W5b while one fails.
7. Record the verdict (`pipx run --spec 'dirtywork==0.14.1' dirtywork runs verdict <slug> accept|reject|cleanup --note "<what was reviewed>"`; for M1-W5b not `accept` while a case of the real-Docker SIGHUP check fails) before the next run starts (ruled 2026-12-09). The next brief is not launched until this is done, so each `--branch-from` run starts from a reviewed and judged result.

#### Fallback

If a worker's result is wrong or its verify gate fails, resume once with feedback that names the exact pair or finding: `pipx run --spec 'dirtywork==0.14.1' dirtywork resume <slug> --feedback "<the specific finding>" --base-url http://localhost:1234/v1 --reasoning-effort none --max-turns 60 --timeout 1800`. A resume inherits model, image, tmpfs sizes, commit permission, verify settings and max tokens from the prior run, but not `--max-turns` (default 40), `--reasoning-effort` or `--base-url`, so they are passed again. If that also fails, fall back to a Claude implementer for that brief and say so explicitly in its PR. A later brief in the stack is then re-based on the repaired branch, and its dry-run diff must still apply byte for byte; if it does not, regenerate that brief from a new dry run and say so.

#### After all six

- The existing stdout JSON contract tests pass unchanged, and no runtime dependency is added (acceptance of issue #211): check `pyproject.toml` has no `dependencies` key and run the contract tests.
- The contract needle test, which Claude adds to `tests/test_contract.py` and extends in each brief's doc commit (red until the sentence is in): a tuple of `activity_state`, `runs note`, `--run-info-file`, `--result-file` and `SIGTERM`, each asserted to be in `machine-contract.md`. None of the five is in the base file. `dirtywork/contract/SKILL.md` gets the two flags only after M1-W3 and M1-W4 have landed and must stay within 200 lines (it has 144 at `6903a10`, by the test's own count of newlines).
- Follow-ups that are in no brief. Jim asked on 2026-12-09 to keep visible the follow-ups listed when he wrote (questions 27 to 34); questions 35 to 40 were found after that, and questions 41 to 43 on 2026-12-10: the leaked volume after Ctrl-C during Docker sandbox start (question 28); a Docker-marked SIGTERM test (question 29); the resume preflight check for a never-checked-out Docker worktree (question 27; bears on M3); the shared "eligible and not superseded" and "running and host alive" rules, the literal `2,000` and the argparse `choices` of `runs verdict` (question 33; the shared resume rule is question 24, M3); a Ctrl-C between the slug and `run.json` (question 34; the stderr half of question 34 is fixed, D28); the exit status 120 after a failed stderr write (question 35, open); stderr closed at start (question 36, settled for `run` by D55 on 2026-12-10, a `resume` not verified); the unguarded stderr writes outside the window (question 37, settled for `run` and `resume` by D55); a `WorkspaceError` after `create_worktree` (question 38); the loss of the worker's files on a terminal hang-up through a shell in the Docker runner loop (question 39, ruled 2026-12-10 and settled for the known trigger; what remains open is a `finalize()` that fails for another reason, question 41, a dead stdout without `--result-file`, question 42, and the process-global stderr swap, question 43); a hang-up through a shell during sandbox start that ends `sandbox_error` after 60 seconds, nothing lost (question 40); the Windows runs of the signal tests (question 32). The unguarded `transcript:` and `worktree:` lines are no longer a follow-up: they are fixed in M1-W5b.

### M2: server skeleton, read-only tools (issue #212)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Prerequisite: the derived worker image with the extra.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M2-W0 | Infrastructure: `[project.optional-dependencies] mcp`, the package entry in the explicit `packages` list, CI install of the extra in the test jobs, the wheel-smoke "no runtime dependencies" assertion, a second wheel-smoke install with the extra (issue #217 relies on it; spec section 10, D4), a derived worker image recipe. Claude builds and checks the image by hand (no network in the worker). | `pyproject.toml`, `.github/workflows/ci.yml`, `docker/` (derived-image recipe; exact file unknown) | Wheel-smoke assertion; the extra installs in CI; the wheel installs with the extra | Wheel without extra behaves as today; no runtime dependencies; prepares issue #217's wheel-smoke line | small. Claude writes it only after the worker fails a resume-with-feedback (repo `CLAUDE.md`); say so in the PR | record of import path and dependency list |
| M2-W1 | `dirtywork mcp` entry, lazy SDK import, exit 2 with an "install dirtywork[mcp]" message, stdio only, logging to stderr and a file under `~/.dirtywork/` | `dirtywork/__main__.py` (new subcommand), new server package (location unknown; spec section 10, question 10) | No-extra test of the lazy import and exit 2; stdout-purity test | Wheel without extra; stdout purity | medium | none |
| M2-W2 | Tools `dirtywork_runs_list` and `dirtywork_run_show` (diff cap about 40 KB, truncation flag, `diff.patch` path), untrusted-text labels and size bounds, the contract and skill as a prompt or resource (serve `render_skill`) | new server modules; reads through the M1 status reader | SDK test client against fixture run directories, on protocol revisions 2025-11-25 and 2026-07-28 | SDK client lists and calls tools; both revisions | medium to large; split if over about 25 pairs | contract section stub |

### M3: start, wait, cancel (issue #213)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M1 and M2.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M3-W1 | Launch policy as pure functions, one per line:<br>- repo allowlist after symlink resolution;<br>- input bounds (64,000 characters for `task` and `feedback`, slugs through `rundir.run_dir_for`, a `launch_id` through the same function against the launches directory, `wait_seconds` clamp);<br>- recorded-repo check for slug tools and for a launch record;<br>- resume containment check (recorded `sandbox` equals the server's mode; commit permission refused when the CLI's own rule, `bool(prior.get("allow_commit", False))`, would resolve it on and the server has none; a missing key is false; spec section 10, question 24);<br>- `branch_from @<slug>` cross-repo refusal;<br>- the cap's count rule (live-run rows plus pending-launch rows against the cap).<br>The lock and the launch store are not here; they are M3-W2a. | new policy module | Allowlist and bounds cases; resume containment (host-mode record against a Docker-mode policy, Docker record against a host-mode policy, `allow_commit` true without commit permission, a non-boolean truthy `allow_commit` refused, missing `allow_commit` key accepted, a record with no `sandbox` key refused); count rule (stale `running` not counted, pending launch counted, pending with a dead pid not counted, no double count once a run-info file exists) | Repo outside allowlist refused; cap counting; the resume containment lines added in review (spec section 5) | medium | none |
| M3-W2a | Launch store, launch states and admission. Store: `~/.dirtywork/launches/<launch_id>/` with `launch.json` (atomic writes; fields as spec section 4.5; written before the spawn and replaced with the pid under the admission lock), the child's stdout and stderr, and the run-info and result files, created with mode 0700 under the same rule as `ensure_runs_dir`. States: the ordered definition of spec section 4.5 (`starting`, slug reached, `preflight_error`, `launch_failed`, with the launch age bound). Admission: one machine-wide lock (helper shared with `_run_json_lock` in `dirtywork/rundir.py`, not copied, taking the lock path and the wait bound as parameters); under it, the policy checks that read a run record on a fresh read, the refusal of a second `resume_start` of the same slug, the count, the reservation and the spawn through the launcher interface; a count that calls the shared status reader for every record (once M1-W1 lands, spec D33, the reader itself opens a transcript only for a record that says `running` or has no status, so M3 adds no caller-side skip). | new launch-store module; admission module; `dirtywork/rundir.py` if the shared lock helper lives there (unverified) | State, cap, failure-path and admission tests of the M3-W2a lists under this table | the cap lines and the `starting` lines added in review (spec section 5); cap held across two servers | medium to large; the dry run decides | none |
| M3-W2b | The real launcher behind the launcher interface. M3-W2b stacks on M3-W2a. Launcher: detached child in its own session; every launch-time setting passed explicitly on `run` and on `resume` (image, tmpfs sizes and provider on `resume`; sandbox mode on `run`); `task` after `--` and feedback as `--feedback=TEXT`; flag mapping derived from the CLI's flag definitions (`resume` takes no `--sandbox`, `--repo` or `--branch-from`). Reaping: one waiter per child, not a tool call, writing the exit code into `launch.json`. | new launcher module | Start-and-wait, launch-handle, failure-path and argv tests of the M3-W2b list under this table | start/wait/completed; preflight exit 2; restart; the launch-handle lines added in review (spec section 5) | medium to large; the dry run decides | none |
| M3-W3 | Tools, one per line:<br>- `dirtywork_run_start`;<br>- `dirtywork_resume_start` (returns the policy refusal for a containment mismatch and is refused at the cap);<br>- `dirtywork_run_wait` (exactly one of `slug` or `launch_id`);<br>- `dirtywork_run_cancel` (exactly one of `slug` or `launch_id`; by `host_pid` with a pid-reuse guard, unknown today, spec section 4.5; for a launch with no slug it signals the child pid in the launch record under the same guard, and a record with no pid signals nothing and returns `starting` with a reason);<br>- a pending-launch listing, if question 25 keeps a listing, in the form spec section 10, question 25 settles.<br>Also: unknown-argument rejection; the recorded-repo check wired into the M2 `dirtywork_run_show` tool; `--allow-repo` and the policy flags parsed on `dirtywork mcp`; how `run_cancel` signals a run on native Windows is unknown and must be decided before the tests run in `windows-unit`. | new tool modules; the M2 server entry module and `dirtywork_run_show` | Cancel to `interrupted`, including before the runner loop; `sandbox` or `base_url` rejected; resume outside allowlist refused; `run_show` of a run outside the allowlist refused; `--allow-repo` and policy-flag parsing; cancel by `launch_id` before a slug exists ends as `launch_failed` and frees the slot; a Docker-mode server refuses `resume_start` of a host-mode run and of a run whose record would resolve commit permission on, with nothing spawned (the host-mode-refuses-Docker case is policy-level only, in M3-W1); a `launch_id` for a repo outside the allowlist refused; a malformed `launch_id` refused; `resume_start` refused at the cap; `run_cancel` by `launch_id` on a record with no pid signals nothing and returns `starting` with a reason; the pending-launch listing, if question 25 keeps a listing | Cancel and policy acceptance; the resume containment and cancel-by-handle lines added in review (spec section 5) | medium | ledger for the live run |

M3-W2a tests, over a fake launcher in a temporary home, grouped as in spec section 8:
- Launch handle: `starting` then the slug by `launch_id`; `starting` then `preflight_error` by `launch_id`; a second launcher instance resolves a pending `launch_id`; an exited child is not reported as `starting`.
- Cap: cap 1 with one child held in preflight refuses a second start and names the pending launch; two launchers started at the same instant with cap 1, exactly one spawns, and the same for two starts inside one launcher instance; a preflight exit 2 frees the slot; a pending record with a dead pid is not counted; a second `resume_start` of the same slug while the first is in preflight is refused and names the launch (spec D16); an admission over a runs directory with many ended runs opens none of their transcripts (the status reader skips ended records once M1-W1 lands, spec D33; the test checks that the admission adds no read of its own); a lock timeout gives a distinct retryable result.
- Failure paths: a launch whose `launch.json` write fails after the spawn terminates the child and refuses the start; a record with no pid counts as pending until its age bound passes; a spawn that raises marks the record failed; a pending record older than the age bound with a live pid reads `launch_failed`, and a run-info file that appears later reads as the run.

M3-W2b tests, over a fake child in a temporary home, grouped as in spec section 8:
- Start and wait: start, wait, completed; preflight exit 2; restart picks up a running slug.
- Launch handle: child stdout and stderr land in the launch directory and nothing is created under the runs directory by the server; a start whose response is discarded, then a second launcher instance lists, waits on and cancels the launch (subject to spec section 10, question 25).
- Failure paths: instance B cancels a no-slug launch spawned by instance A while A stays idle (both report `launch_failed`, slot free); an argument-parsing exit 2 reads `launch_failed` with the stderr tail and the exit code; a child that exited is `launch_failed` once the waiter has written its exit code, whether or not its pid is reused.
- Argv: both argvs carry the server's base URL, provider, network, memory, cpus, image and tmpfs sizes where accepted, `run` also sandbox mode, and `--allow-commit` appears exactly when the server has commit permission; a `task` and a feedback that start with `-` reach the child as values; the parser-defaults test (covers nine flags only, not `--allow-commit`, `--verify` or sandbox mode) and a test that runs `_load_resume_target` on a sentinel record, with a truthy and a falsy `allow_commit` (spec section 4.6).

M3's briefs wait for Jim's answers to spec section 10, questions 7, 8, 11, 14, 15, 16 (only the part on how `run_cancel` signals a run on native Windows; the M1 part was settled on 2026-12-08), 17, 18, 20, 22, 23, 24, 25 and 26, and 21 only if Jim's answer changes the M3 count. Questions 27 and 30, added on 2026-12-08, also bear on M3. Questions 5, 6, 12, 13 and 19 were ruled on 2026-12-08 for M1 and are not in this list.

Between M2 and M3, `dirtywork_run_show` is unrestricted. Whether `dirtywork_runs_list` is filtered by the allowlist is unknown (spec section 10, question 14).

Claude additionally: one live run on the maintainer's Mac through Claude Code (not a worker task), and the settled `run_wait` maximum once Claude Code's MCP docs are read. In the same live run Claude compares the spawned pid with `host_pid`, times preflight, and reads `dirtywork/sandbox/docker_args.py` in full for the run-directory mount question; each result goes into spec section 6. The added acceptance lines go beyond issue #213's list until Jim rules on spec section 10, question 18.

### M4: review tools (issue #214)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M1 and M2.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M4-W1 | `dirtywork_review_start` and `dirtywork_verdict` over the shared rules in `dirtywork/review.py`: `reject` with optional note, or a note alone; `accept` and `cleanup` refused; recorded-repo allowlist check | new tool module | `accept`/`cleanup` refused; neither a timer nor an explicit duration refused; any existing verdict refused; a superseded run refused; note alone recorded; nothing outside `run.json` changes | All five acceptance lines of issue #214 | small to medium, one brief | ledger row |

### M5: client setup and docs (issue #215)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M3 and M4.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M5-W1 | `dirtywork mcp --print-config` with the client name (claude, vscode or cursor); one `mcpServers` shape, per-client file location in the text | the server entry module from M2 | Snippet content per client | Snippet printing | small | operating guide section (`docs/operating.md`), "MCP server" section in `dirtywork/contract/machine-contract.md` listing every tool and launch-time-only flag, short section in `dirtywork/contract/SKILL.md`, MCP pointers in `docs/orchestrator-setup.md`, README requirements qualifier; user-scope config advice with the project-scope `.mcp.json` warning; the statement that the limits protect MCP-only clients and that host mode gives command execution through the task text; install paths (`pipx install 'dirtywork[mcp]'`, and `uvx --from` with extras only after it is confirmed against uv's docs, a step done before documenting it) |

Claude also tries each printed snippet in its client and records which and when. Issue #112 tier 1 (the wrapper pattern) has no text in `docs/orchestrator-setup.md` by keyword search; M5's work on `docs/orchestrator-setup.md` waits on Jim's answer to spec section 10, question 3; tier 1 is not part of M5 by default. An automated check that the contract lists every tool and flag is wanted; how is unspecified.

### M6: Windows via WSL2 (issue #216)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M2 and M5.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M6-W1 | stderr warning when an allowed repo is under `/mnt/`; make the MCP tests run in the advisory `windows-unit` job (install the extra there; whether the SDK installs on `windows-latest` is unknown, and if it does not, issue #216's acceptance stays unmet and Jim decides) | server entry or policy module; `.github/workflows/ci.yml` | `/mnt/` warning test; protocol tests with a fake child | Windows job runs MCP tests and its per-file summary (`tools/junit_summary.py`) shows the MCP results; warning covered | small | WSL docs section (filesystem note, NAT and mirrored networking, speed as general guidance with `dirtywork bench`, `wsl.exe` bridge marked untested, call for a Windows tester) |

`windows-unit` is outside `gate`, so these tests are advisory. The outside report of the `wsl.exe` bridge is not in our control; the docs keep it untested until one arrives.

### M7: release and dogfood over MCP (issue #217)

No worker brief. These are Claude-led steps, each needing Jim's explicit go-ahead where the project rules say so:
- check that wheel-smoke is green with and without the extra on the release commit (the with-extra step lands in M2-W0);
- release with the extra published (release number and the dogfood task are unknown; spec section 10, question 2);
- drive one real roadmap task from Claude Code through the MCP tools; ledger row recording it was driven over MCP; a post if the run earns one (verify the Pages build and sitemap URLs after any `docs/` merge);
- close issue #112's second tier once this lands.

## Ledger

One file per run under `docs/superpowers/bench/`, named `<date>-issue-112-<brief id>-ledger.md`. M1 has six: `<date>-issue-112-m1-w1-ledger.md`, `<date>-issue-112-m1-w2-ledger.md`, `<date>-issue-112-m1-w3-ledger.md`, `<date>-issue-112-m1-w4-ledger.md`, `<date>-issue-112-m1-w5a-ledger.md` and `<date>-issue-112-m1-w5b-ledger.md`, plus `2026-12-11-issue-112-m1-w5a-fix-ledger.md` for the review fix to PR #233 (brief M1-W5a-fix) and `2026-12-11-issue-112-m1-w5b-fix-ledger.md` for the review fix to PR #234 (brief M1-W5b-fix), each with its sampler CSV beside it, following the issue #139 ledgers. The Verdict column carries the verdict recorded with `runs verdict`; M1-W5b's ledger also names the result of the real-Docker SIGHUP check. One row per attempt, columns as in the issue #139 W1 ledger:

| Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |

M3's live Claude Code run and M7's dogfood run add a note that they were driven over MCP. No ledger file is created in M0.

## Acceptance for issue #210

| Criterion | Where it is met |
|-----------|-----------------|
| Spec and plan merged | `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md` and this plan, in the M0 docs PR (PR #223, merged as `6903a10`). |
| Every decision appears in the spec with its date | Spec section 2.1: the six decisions, each dated 2026-11-29. |
| Every unverified item names the milestone that settles it | Spec section 6, "Settled by" column; the four items issue #210 names (SDK import path and floor, Claude Code MCP timeouts, `uvx --from` with extras, the `wsl.exe` bridge) are listed first and map to M2, M3, M5 and M6. Two items about out-of-scope work (Tasks support, WSL on a hosted Windows runner) had no milestone in any source; the spec assigns M7 and M6 (spec section 10, D3). |
| No code changes | The M0 PR added two files under `docs/superpowers/` and touched nothing else. |

Also recorded, as issue #210 asks: the narrowing of issue #112's tool set (no `runs clean`) and the start-then-wait design, in spec section 2.2 and 4.4.
