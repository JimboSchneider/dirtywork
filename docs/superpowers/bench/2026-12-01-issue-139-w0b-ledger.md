# Issue #139 W0b: one helper for the `.git` component rule — run ledger

Issue: [#139](https://github.com/jimboschneider/dirtywork/issues/139). Brief W0b of the plan `docs/superpowers/plans/2026-11-29-issue-139-firewall-static-tools.md` (spec decision D9). Base: `a52b284` (`main`). Branch: `dirtywork/the-rule-a-path-component-1201083008-3bd14259`.

The change: `is_git_component(part)` in `dirtywork/firewall/paths.py` states the rule "a path component names the repository metadata directory, compared with `.git` case-insensitively" once. The six places that wrote the comparison out now call it: `dirtywork/firewall/paths.py`, `dirtywork/firewall/policy.py`, `dirtywork/guardrails.py`, `dirtywork/sandbox/docker.py` and two in `dirtywork/sandbox/export.py`. Behaviour is unchanged; one unit test of the helper is added in `tests/test_firewall_paths.py`.

## Worker setup

Released `dirtywork==0.14.1` through `pipx run --spec`, from `main` (no `--branch-from`). Host: Bionic 1.2.3 on `http://localhost:1234/v1`. Model: `qwen/qwen3.6-35b-a3b` on the Splash 1.7.3 engine with the `Qwen3.6-35B-A3B-DFlash2` draft model, 262,144 context; a 1,200-token generation just before the run measured about 395 tokens per second with reasoning off. The run itself left reasoning on, with `--max-tokens 16384`. Sandbox: Docker, image `dirtywork-worker-pytest:0.13`. Verify gate: `python3 -m pytest -q -p no:cacheprovider`, two rounds, `--max-turns 60 --timeout 1800`.

Brief shape: 12 `edit_file` pairs, 6.6 KB, generated from the dry run's edit pairs and replayed byte-for-byte on a fresh clone before launch.

## Result

| Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `component-1201083008-3bd14259` | completed | 6 | 177.8 | 103,473 | 2,788 | 15.7 | 0 | accept |

Wall and usage come from the transcript's `run_end`. Completion tokens include the hidden reasoning the server counts inside `completion_tokens`; the rate divides completion tokens by whole-run wall time, verification included, and is not decode throughput.

Tool calls: `edit_file` 12, `read_file` 7, `bash` 2, `finish` 1; tool errors 0; truncations 0; trimmed turns 0; timeouts 0; firewall denials 0.

`files_changed` = exactly the six files the brief named. In-container verify: exit 0.

Sampler ([CSV](2026-12-01-issue-139-w0b-sampler.csv)): 37 samples at 5 s, free 0.17–1.23 GB, inactive 56.58–61.32 GB, two models resident throughout (the worker and Bionic's bundled `phonon-40m-multilingual`). A scratch copy of `tools/soak_sampler.sh` read `/api/v0/models` instead of calling the `lms` CLI.

## Host validation

- Byte comparison with the dry-run tree: **identical as delivered**, all six files. No orchestrator edits.
- Full suite in the run's worktree: **2,743 passed, 9 skipped, 38 deselected in 139.28 s**. Base: 2,742 passed, 9 skipped, 38 deselected. The delta of 1 is the helper's unit test.
- `git diff --check`: clean.
- Mutation check, from the dry run on the same bytes: making the helper case-sensitive fails 29 existing tests. It was not re-run on the worker's tree, which is byte-identical to the tree it was run on.

## Not verified

- A Linux run of the suite on this tree; CI on the pull request is the first.
- A real Docker-sandbox run that exercises the helper through `_rel` or the export path.
