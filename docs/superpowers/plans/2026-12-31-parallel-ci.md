# Unit tests in parallel in CI: plan

Date: 2026-12-31. The owner asked whether the GitHub Actions could be faster, the macOS job above all, and said to do it after the release of 0.16.1.

## Why

A pull request waits for `gate`, and `gate` waits for the slowest job. Measured on the six newest green CI runs before this change:

| Job | Seconds | Of that, `scripts/check.sh` |
| --- | ---: | ---: |
| pytest (3.12, macos-latest) | 495 to 583 | 481 to 568 |
| pytest (3.11 and 3.13, ubuntu-latest) | 198 to 251 | 187 to 241 |
| docker live suite | 212 to 230 | |
| wheel smoke | 14 to 24 | |
| website | 4 to 9 | |
| gate | 2 to 4 | |

So the wait is about nine minutes, and nearly all of it is the unit suite, which runs in one process. GitHub's standard runners for public repositories have 3 cores on macOS and 4 on Linux (GitHub's page "GitHub-hosted runners reference", read on 2026-12-31).

The suite is safe to run in parallel: it has been the gate of every dogfood run for weeks with 6 processes inside the worker's image, and it runs with 12 on the development Mac. There, the same tree took 335 s in one process, 119 s with 3 processes and 45 s with 12.

## What changes

One file, `.github/workflows/ci.yml`, and in it only the `test` job:

- it installs `pytest-xdist` beside `pytest`;
- the step that runs `scripts/check.sh` gets `PYTEST_ADDOPTS: "-n auto"`, which is one process per core.

`scripts/check.sh` stays as it is. People and the cloud Stop hook run it as before, in one process, unless they set that variable themselves and have `pytest-xdist`.

## Not in this change

- Cancelling the checks of a pull request when a newer push arrives.
- Skipping the heavy jobs for a pull request that changes only text.
- The jobs `docker-live`, `wheel-smoke`, `website` and `gate`, and the triggers.

## Risks

- A test that depends on timing can fail beside others on a small runner, where it passed alone. That shows only on GitHub's runners, so the checks of the pull request are run several times before the merge; the ledger has every result.
- `pytest-xdist` is installed without a pinned version, as `pytest` is.
- With several processes the tests run in another order, and a failure report names the process that ran the test.

## Checks before the merge

- The workflow file is byte-identical to a reference that was written first.
- `scripts/check.sh` with `PYTEST_ADDOPTS="-n 3"` and with `-n 4` passes on the Mac, unchanged.
- The pull request's checks pass on every attempt, and the times are in the ledger (`docs/superpowers/bench/2026-12-31-parallel-ci-ledger.md`).

## Brief C1

Run with the invocation in `CLAUDE.md`, by dirtywork 0.16.1.

``````text
One change to the CI workflow of this repository: the `test` job runs the unit suite in parallel. It installs `pytest-xdist` beside `pytest` and gives the step that runs `scripts/check.sh` the environment variable `PYTEST_ADDOPTS: "-n auto"`. The script itself, the other jobs and the triggers stay as they are.

Touch ONLY these files: `.github/workflows/ci.yml`.
Use paths relative to the working directory, with no leading slash: `.github/workflows/ci.yml`, not `/work/.github/workflows/ci.yml`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: .github/workflows/ci.yml
KIND: edit_file
old is lines 30-35 at the base. OLD has 6 lines, NEW has 10 lines.

OLD:
`````text
          python-version: ${{ matrix.python }}
      - run: python -m pip install pytest
      # The same script that people and the cloud Stop hook run: the unit suite and
      # the dashboard tests. The live suite (-m live) needs a running LM Studio and
      # is excluded by the default addopts in pyproject.toml.
      - run: bash scripts/check.sh
`````

NEW:
`````text
          python-version: ${{ matrix.python }}
      - run: python -m pip install pytest pytest-xdist
      # The same script that people and the cloud Stop hook run: the unit suite and
      # the dashboard tests. The live suite (-m live) needs a running LM Studio and
      # is excluded by the default addopts in pyproject.toml. Only here the unit
      # suite runs in parallel, one process per core: in one process it took nine
      # minutes on macOS, and the gate waited for it.
      - run: bash scripts/check.sh
        env:
          PYTEST_ADDOPTS: "-n auto"
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py` (expect `no failure`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
