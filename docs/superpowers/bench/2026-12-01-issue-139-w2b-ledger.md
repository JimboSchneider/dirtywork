# Issue #139 W2b: Runner-level second-line and allowed-behaviour tests — run ledger

Issue: [#139](https://github.com/jimboschneider/dirtywork/issues/139). Brief W2b of the plan `docs/superpowers/plans/2026-11-29-issue-139-firewall-static-tools.md` (spec section 8.4). Stacked on W2a: base `3ea44ff` (the W2a run branch), started with `--branch-from @add-regression-tests-for-issue-1201084059-ef19e57f`. Branch: `dirtywork/add-regression-tests-for-issue-1201084800-291cbb3d`. Tests only: one file, `tests/test_runner.py`.

The change: 152 Runner-level test cases. An allowed-behaviour matrix for the host and Docker policy contexts, and proofs that the tools' own protections still fire after the gate ALLOWs: symlink escape, symlink into `.git`, final-component symlinks, directory and FIFO targets, oversized UTF-8 content, the read cap, a case-variant `.git` write on a case-insensitive volume, and an option-like path.

## Worker setup

Released `dirtywork==0.14.1` through `pipx run --spec`. Host: Bionic 1.2.3 on `http://localhost:1234/v1`. Model: `qwen/qwen3.6-35b-a3b` on the Splash 1.7.3 engine with the `Qwen3.6-35B-A3B-DFlash2` draft model, 262,144 context. Reasoning on, `--max-tokens 16384`. Sandbox: Docker, image `dirtywork-worker-pytest:0.13`. Verify gate: `python3 -m pytest -q -p no:cacheprovider`, two rounds, `--max-turns 60 --timeout 1800`.

Brief shape: 7 `edit_file` pairs, 22.1 KB: two import lines, then five pairs chained on the end of the file. Generated from the dry run's edit pairs and replayed byte-for-byte before launch, and replayed again onto a copy of the actual W2a tree.

## Result

| Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `issue-1201084800-291cbb3d` | completed | 22 | 209.0 | 348,637 | 10,505 | 50.3 | 0 | accept |

Wall and usage come from the transcript's `run_end`. Completion tokens include the hidden reasoning the server counts inside `completion_tokens`; the rate divides completion tokens by whole-run wall time, verification included, and is not decode throughput.

Tool calls: `bash` 8, `edit_file` 7, `read_file` 7, `finish` 1; tool errors 0; truncations 0; trimmed turns 0; timeouts 0; firewall denials 0. `files_changed` = `tests/test_runner.py` only. In-container verify: exit 0.

Sampler ([CSV](2026-12-01-issue-139-w2b-sampler.csv)): 43 samples at 5 s, free 0.12–1.84 GB, inactive 47.15–50.16 GB, two models resident throughout (the worker and Bionic's bundled `phonon-40m-multilingual`).

## Host validation

- Comparison with the dry-run tree: the only difference is the one blank line inherited from W2a (its ledger explains it). Everything W2b added is byte-identical to the dry run. **No orchestrator edits.**
- Full suite in the run's worktree: **3,048 passed, 9 skipped, 38 deselected in 144.08 s**. W2a state: 2,896 passed. The delta of 152 is the new test cases; on this case-insensitive volume the 14 case-variant cases run instead of skipping.
- `git diff --check`: clean.
- Mutation checks, from the dry run: the DENY branch disabled, the case fold undone, a changed canonical hand-off, `O_NOFOLLOW` removed, the containment check removed, the `.git` writing guard removed, the write, read and `apply_edits` limits raised, the regular-file checks removed, and a mangled option-like path each failed the tests that pin them. Not re-run on the worker's tree, which differs from the mutated tree by one blank line.

## Not verified

- A Linux run of the suite on this tree; CI on the pull request is the first. The brief's Linux figure (3,029 passed, 28 skipped) is computed from the observed 0.14.1 baseline: the 14 case-variant cases skip on a case-sensitive volume.
- The error texts asserted for directory and FIFO targets were measured on macOS only; Linux CI is the first check of them.
- Python 3.11, the project floor: the host suite ran on Python 3.12.
