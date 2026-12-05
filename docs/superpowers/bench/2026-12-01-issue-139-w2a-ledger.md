# Issue #139 W2a: Runner-level denial and contract tests — run ledger

Issue: [#139](https://github.com/jimboschneider/dirtywork/issues/139). Brief W2a of the plan `docs/superpowers/plans/2026-11-29-issue-139-firewall-static-tools.md` (spec section 8.3). Stacked on W1: base `f66971d` (the W1 run branch), started with `--branch-from @add-regression-tests-for-issue-1201083409-8d4c67a5`. Branch: `dirtywork/add-regression-tests-for-issue-1201084059-ef19e57f`. Tests only: one file, `tests/test_runner.py`.

The change: a recording sandbox (`_AllMethodsSandbox`) and 54 Runner-level test cases proving that a denied static or file call never reaches its implementation (forced DENY on benign calls for all nine tools, outside paths, `.git` writes), that a file-tool denial carries the same contract as a `bash` denial, that the tool receives the canonical arguments, and that a NUL-rejected call next to a valid one in the same batch leaves the valid one running.

## Worker setup

Released `dirtywork==0.14.1` through `pipx run --spec`. Host: Bionic 1.2.3 on `http://localhost:1234/v1`. Model: `qwen/qwen3.6-35b-a3b` on the Splash 1.7.3 engine with the `Qwen3.6-35B-A3B-DFlash2` draft model, 262,144 context. Reasoning on, `--max-tokens 16384`. Sandbox: Docker, image `dirtywork-worker-pytest:0.13`. Verify gate: `python3 -m pytest -q -p no:cacheprovider`, two rounds, `--max-turns 60 --timeout 1800`.

Brief shape: 7 `edit_file` pairs, 15.7 KB: the import line, then six pairs chained on the end of the file. Generated from the dry run's edit pairs and replayed byte-for-byte before launch.

## Result

| Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `issue-1201084059-ef19e57f` | completed | 16 | 179.7 | 200,272 | 5,382 | 29.9 | 0 | accept |

Wall and usage come from the transcript's `run_end`. Completion tokens include the hidden reasoning the server counts inside `completion_tokens`; the rate divides completion tokens by whole-run wall time, verification included, and is not decode throughput.

Tool calls: `edit_file` 7, `bash` 6, `read_file` 4, `finish` 1; tool errors 0; truncations 0; trimmed turns 0; timeouts 0; firewall denials 0. `files_changed` = `tests/test_runner.py` only. In-container verify: exit 0.

Sampler ([CSV](2026-12-01-issue-139-w2a-sampler.csv)): 37 samples at 5 s, free 0.12–1.84 GB, inactive 51.68–52.96 GB, two models resident throughout (the worker and Bionic's bundled `phonon-40m-multilingual`).

## Host validation

- Comparison with the dry-run tree: one line differs. The worker left two blank lines between the loop that installs the recording methods and `def _gate_run`; the dry run had one. Two is the spacing the rest of the file uses between top-level definitions, so the worker's version is kept as delivered. **No orchestrator edits.**
- Full suite in the run's worktree: **2,896 passed, 9 skipped, 38 deselected in 141.37 s**. W1 state: 2,842 passed. The delta of 54 is the new test cases.
- `git diff --check`: clean.
- The W2b brief was replayed onto a copy of this tree before W2b was launched: all seven pairs applied, `tests/test_runner.py` gave 458 passed, and the result differs from the W2b dry run only by the same blank line.
- Mutation checks, from the dry run: the DENY branch disabled failed 45 of the 54 new cases; raw arguments handed to the registry failed all 9 hand-off cases; an empty NUL field set failed all 4 NUL-contract cases; a changed strike entry failed the reset test; the `.git` write rule and the outside-path rule disabled failed their 12 and 20 cases. Not re-run on the worker's tree, which differs from the mutated tree by one blank line.

## Not verified

- A Linux run of the suite on this tree; CI on the pull request is the first. The brief's Linux figure (2,891 passed, 14 skipped) is computed from the observed 0.14.1 baseline.
- Python 3.11, the project floor: the host suite ran on Python 3.12.
