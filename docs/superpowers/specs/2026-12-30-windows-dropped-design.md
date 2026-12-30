# Direct Windows support is dropped

2026-12-30. Issue #96. Approved by Jim at 13:54 CST. It replaces
[the design of the same day](2026-12-30-issue-96-windows-tier2-design.md), which kept Docker runs
directly on Windows alive.

## Why

People on Windows are told to use WSL2, where dirtywork runs on the Linux path that CI tests. Directly
on Windows the program still had about 340 lines of its own code, some of it in files that keep the
worker away from the host. Nobody here can try that code on a real Windows machine, and every new test
had to be kept working there, for a way of running that the docs advise against.

## What changes

1. **Every command is refused directly on Windows**, Docker runs included. The check stands once, at the
   start of `main()`, before a file or a process is touched. It prints
   `error: dirtywork does not run directly on Windows. Use dirtywork inside WSL2.` and exits 2.
   `--version` and `--help` still answer.
2. **The Windows-only code goes**, with its tests, the skip marks for Windows and the Windows job in CI.

## Approaches

- **Refuse only the commands that start a worker.** Commands such as `runs list` would go on. But they
  ask whether a process is alive, and without the Windows branch that question is a Ctrl-C for the whole
  console there. So this keeps a part of the Windows code. Not chosen.
- **Refuse every command (chosen).** One check, one text, and nothing behind it can run on Windows. The
  price: records of old runs made there are read or removed by hand.

## Order

Two pull requests. The first refuses, and changes the docs. The second removes what can no longer run.
In between, the Windows job in CI still runs once with the refusal in it. That is the only chance to see
the refusal on a real Windows, so its tests must pass there.

## Not in it

- Inside WSL2 nothing changes.
- The batch of 14 briefs that made the Windows tests readable is taken back. Its ledger stays as the
  record of the first real use of `dirtywork batch`.
- Issue #274 (line ends on checkout) stays open: a rule in `.gitattributes` causes it on every system.
