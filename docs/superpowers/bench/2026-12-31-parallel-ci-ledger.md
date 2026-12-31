# Unit tests in parallel in CI: run ledger

One brief, run by the released dirtywork 0.16.1 with `qwen/qwen3.6-35b-a3b` on Bionic, in the Docker sandbox (6 CPUs, 16 GB), with the full Python suite and the dashboard tests as the gate. One attempt. Before the commit the changed file was compared with a version that was written first, and was byte-identical to it. Times are US Central (CST). The plan and the brief are in `docs/superpowers/plans/2026-12-31-parallel-ci.md`.

| Run | Pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| C1 | 1 | 1 | 3,558 | `d5f9ffa5f28ed094` | completed | 3 | 51.2 | 13,058 | 485 | 9.5 | 0 | 0 | 5,545 passed, 20 skipped, 45.43 s, round 1 | 0.23 | accept |

- C1: record `one-change-to-the-ci-1231122139-28163bdd`, 12:21:39 to 12:22:31, 11 samples: free 0.23 to 1.99 GB, inactive 11.83 to 13.42 GB (`2026-12-31-parallel-ci-C1-sampler.csv`). Three tool calls: `edit_file`, `bash`, `finish`.

## On the Mac, before the pull request

`scripts/check.sh`, unchanged, on the tree of `main` after 0.16.1, two copies at the same time:

| `PYTEST_ADDOPTS` | Result | Seconds for the whole script |
| --- | --- | ---: |
| `-n 3` | 5,564 passed, 1 skipped; dashboard tests passed | 123 |
| `-n 4` | 5,564 passed, 1 skipped; dashboard tests passed | 121 |

One process alone takes about 335 s there, and 3 processes alone 119 s.

## On GitHub's runners

The checks of the pull request, run three times on the same commit (`734903c`). Every job passed every time. Seconds:

| | pytest, macOS 3.12 | of that `check.sh` | pytest, Ubuntu 3.11 | of that `check.sh` | pytest, Ubuntu 3.13 | of that `check.sh` | docker live suite |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Before, six runs | 495 to 583 | 481 to 568 | 198 to 251 | 187 to 241 | 198 to 251 | 187 to 241 | 212 to 230 |
| Attempt 1 | 213 | 201 | 87 | 74 | 76 | 62 | 224 |
| Attempt 2 | 192 | 179 | 72 | 60 | 95 | 82 | 220 |
| Attempt 3 | 225 | 214 | 67 | 60 | 79 | 71 | 245 |

The unit suite ran nine times in parallel there, without a failure. The slowest job is now the docker live suite, which this change does not touch, so a pull request waits about four minutes where it waited about nine.
