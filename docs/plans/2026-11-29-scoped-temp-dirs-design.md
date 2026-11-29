# Scoped temp directories

Status: approved 2026-11-29. PRs 1 (#1054) and 3 (#1056) shipped; PR 2 (#1055,
the FileCacher duplication below) is deferred for more thought.

## Problem

A setter on a Linux server kept failing `rbx package polygon --cms` with
`sqlite3.OperationalError: database or disk is full`, while their home disk had
plenty of room and every cache folder rbx owns looked small. The full disk was
`/tmp`, a small tmpfs.

Reproduced on a 400 MB tmpfs with the `polygon-default-preset` fixture:

1. One build peaks at **524 MB** in `/tmp` for an A+B problem: the sandbox box
   that compiles the precompiled headers (`bits/stdc++.h.gch` 154M,
   `testlib.h.gch` 84M) plus a second full copy of them in the file cacher's
   private temp dir.
2. The run fails on whichever write hits the wall first -- `OSError: No space
   left on device`, SQLite's `database or disk is full`, or `Failed to
   precompile header`.
3. The failing run leaves its sandbox box behind (176 MB), so the next retry has
   less room and fails sooner: 176 MB, 352 MB, ...

After the crash the `atexit` hooks remove everything except the leaked box, so a
look at `/tmp` afterwards shows little. Nothing rbx writes to `/tmp` is visible
from the setter's own folders, and `rbx clear` reaches none of it.

## Causes

- **Leaks.** `package.get_new_sandbox` and `global_package.get_new_global_sandbox`
  clean the box up only after a successful `yield`; an exception inside the block
  (a full disk during a compile, say) strands the box. `StupidSandbox` registers
  no `atexit`. The DomJudge runner's probe build dir (`mkdtemp`) is never removed.
  Anything that only cleans up in `atexit` also leaks when the process is killed
  (SIGKILL, SIGHUP from a dropped ssh session, the OOM killer); Ctrl-C is fine.
- **Duplication.** `FileCacher.put_file_from_fobj` streams every file it stores
  into its private `temp_dir`, copies it into the storage backend, then renames
  the temp copy into `file_dir` and keeps it until exit. `FileCacher` defaults to
  `shared=False`, so `file_dir` is a fresh `mkdtemp()` under `/tmp`. Every file
  stored during a run -- compiled binaries, precompiled headers, every generated
  test -- therefore lives twice, once in `/tmp`.
- **Location.** About thirty call sites use the system temp dir: sandbox boxes,
  file caches, the transient cache database, packager trees, runner probes, and
  more. Children inherit rbx's environment, so g++ writes its intermediates there
  too.

## Design

### Where temp files go

```
<app>/tmp/<session>/            catch-all (tempfile.tempdir, TMPDIR for children)
                                and every sandbox box, problem ones included
<app>/tmp/viewer/               files handed to external programs (age-pruned)
<problem>/.rbx/tmp/<session>/   problem-bound temp files (file cache, packages, ...)
<contest>/.rbx/tmp/<session>/   contest-bound temp files
<system tmp>/rbx-docker-<uid>/  Docker boxes (unchanged)
```

`rbx/box/tempdirs.py` exposes one accessor per scope -- `global_tmp()`,
`problem_tmp(root)`, `contest_tmp(root)` -- and `viewer_tmp()`. At CLI startup
`tempfile.tempdir` and `os.environ['TMPDIR']` point at `global_tmp()`, so nothing
reaches `/tmp` by accident: not a new `tempfile` call, not g++. Problem- and
contest-bound call sites pass `dir=` explicitly, so each one says which disk it
lands on.

The catch-all lives at `<app>/tmp`, beside the global cache rather than inside
it: `rbx clear -g` and the automatic wipe on a cache version change empty
`<app>/.rbx`, and they can run in the very process whose `tempfile.tempdir`
points at the catch-all.

**Sandbox boxes go to the global session, problem boxes included** (a change
made after review). A box is the cwd of every program rbx runs, and version
managers (mise, asdf, pyenv) resolve their shims by walking up from the cwd:
inside the problem tree they found the setter's repo config, and one was seen
installing an interpreter in the middle of a timed run. The problem tree may also
sit on a slow or synced filesystem (WSL's `/mnt/c`, NFS, Dropbox) that every run's
I/O would then go through. Everything else a problem owns -- its file cache, the
transient cache database, package trees -- stays in `<problem>/.rbx/tmp`.

The grading layer keeps not importing `rbx.box`: `StupidSandbox` already takes a
`temp_dir`; `FileCacher` and `DependencyCache` gain an optional `temp_root`. The
box layer passes the right folder. A grading object given none falls back to
`tempfile`'s default, which is the catch-all once the CLI has started.

### Sessions

Each process owns one session folder per scope it touches, named
`s-<pid>-<hex>` and created on first use. The folder holds `.session.lock`,
which the owner locks exclusively (`flock`) until it exits.

- **Creation.** A session is built under a hidden staging name (`.new-*`),
  locked, then renamed into place, so every visible `s-*` folder is locked by a
  live owner or by nobody. Creation retries on any error (a lost race with a
  concurrent creator or pruner); if it still fails -- an unwritable or full disk
  -- rbx warns once and uses the system temp dir, as it did before.
- **Pruning.** When a process creates a session folder, it tries a non-blocking
  exclusive lock on each sibling's `.session.lock`. Getting it means the owner is
  dead, and the sibling is deleted. A live session is never touched, however old.
  A staging folder, or a session without a lock file, is spared for its first
  minute whatever its lock state: between creating its lock file and locking it,
  a creator does not hold the lock yet.
- **Fork.** Sessions record their owner's pid. A forked child inherits the
  table and the exit hook, and must not remove its parent's live sessions.
- **Exit.** An `atexit` hook removes the process's own session folders. A killed
  process leaves them for the next rbx command in that scope to prune.
- **Wipes.** `<problem>/.rbx` can be wiped while this process holds a session in
  it (`rbx clear`, the version-skew revalidation). The accessor checks the folder
  still exists and recreates it if not.

### Viewer files

Files handed to an external program -- a visualizer's output (`rbx-session`),
the read-only copy for an editor, the BOCA viewer's files -- cannot be removed at
exit: `code`, `open` and `xdg-open` return at once and read the file later.
They go to `<app>/tmp/viewer/`, and entries older than 24 hours are pruned when
the folder is first used.

### Docker

`DockerSandbox` ignores the caller's `temp_dir` and puts boxes in
`docker_runtime.box_root()`, which must sit outside every mount: Docker Desktop
silently drops a bind mount nested in another. The default mount is `~`, which
contains both `<app>` and every problem, so boxes stay in the system temp dir.
`tempdirs` records the real system temp dir before redirecting `tempfile`, and
`box_root()` uses that.

### FileCacher duplication (deferred: #1055)

Once `put_file_from_fobj` has committed a file to a storage backend that can
hand out a symlink for it, the temp copy is replaced by a symlink to the stored
file -- the same thing `get_file` already does. The full copy stays only when
nothing else holds the file: in transient mode, or when storage keeps it
compressed.

### `rbx clear`

`rbx clear` empties the problem's temp folder with the rest of `.rbx`.
`rbx clear -g` also prunes dead sessions in `<app>/tmp` and expired viewer files.

## Shipping

1. **`fix/sandbox-leaks`** -- `try/finally` around the two sandbox context
   managers; the DomJudge probe dir is removed when the runner closes.
2. **`perf/filecacher-no-duplicate`** -- symlink instead of a full copy after a
   commit. Deferred; without it the duplicate copy still exists, but it now lives
   in the temp sessions rather than `/tmp`.
3. **`feat/scoped-temp-dirs`** -- `tempdirs`, the catch-all, every call site,
   viewer files, `rbx clear -g` pruning.

## Testing

- `tempdirs`: a session is created and locked; a dead sibling (a child process
  that created one, then was SIGKILLed) is pruned; a live one is not; the folder
  goes at exit; it comes back after a wipe; `box_root()` still resolves to the
  system temp dir after the redirect.
- Only the CLI callback redirects `tempfile.tempdir` and `TMPDIR`; the autouse
  `_isolate_global_state` fixture restores both, so one test cannot redirect the
  next one's temp files.
- PR 1: an exception inside `get_new_sandbox` still removes the box.
- PR 2: `put_file_from_path` leaves a symlink in `file_dir`, not a copy.
- Manual: the tmpfs reproduction above, before and after each PR -- retries stop
  accumulating, the peak halves, then `/tmp` stays empty and a SIGKILLed run is
  pruned by the next command.
