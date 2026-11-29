# Scoped temp directories Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Stop rbx from leaking, duplicating and scattering temp files in the system temp dir, per [the design](2026-11-29-scoped-temp-dirs-design.md).

**Architecture:** Three stacked branches. PR 1 makes the two sandbox context managers and the DomJudge probe clean up on every exit path. PR 2 makes `FileCacher` keep a symlink, not a full copy, of what it stores. PR 3 adds `rbx/box/tempdirs.py` (per-process session folders under `<app>/tmp`, `<problem>/.rbx/tmp`, `<contest>/.rbx/tmp`, locked by `flock` and pruned when their owner is dead), redirects `tempfile`/`TMPDIR` to the global one at CLI startup, and routes every problem- and contest-bound call site explicitly.

**Tech Stack:** Python 3.10+, `fcntl.flock`, `tempfile`, pytest, Typer.

Manual verification uses the Linux tmpfs harness from the investigation: a `python:3.13-slim` image with g++ and the branch's wheel, `docker run --tmpfs /tmp:size=400m,mode=1777,exec`, the `polygon-default-preset` fixture copied into the container's own filesystem, and `rbx-tmp-diag.sh`.

---

## PR 1 -- `fix/sandbox-leaks`

### Task 1: sandbox context managers clean up on every exit path

**Files:**
- Modify: `rbx/box/package.py:266-269` (`get_new_sandbox`)
- Modify: `rbx/box/global_package.py:194-199` (`get_new_global_sandbox`)
- Test: `tests/rbx/box/sandbox_cleanup_test.py`

**Step 1:** wrap the `yield` in `try/finally`:

```python
@contextlib.contextmanager
def get_new_sandbox(root: pathlib.Path = pathlib.Path()) -> Iterator[SandboxBase]:
    sandbox = get_sandbox_type()(file_cacher=get_file_cacher(root), temp_dir=TEMP_DIR)
    try:
        yield sandbox
    finally:
        sandbox.cleanup(delete=True)
```

Same shape for `get_new_global_sandbox`.

**Step 2:** test that raising inside each block removes the box directory
(`sandbox.get_root_path()` no longer exists), using `cleandir` / `pkg_from_testdata`.

**Step 3:** `uv run pytest tests/rbx/box/sandbox_cleanup_test.py -v` -> PASS.

### Task 2: the DomJudge probe build dir is removed

**Files:**
- Modify: `rbx/box/runners/domjudge/runner.py` (`prepare` + `_build_probe`)

Build and stage the probe inside one `tempfile.TemporaryDirectory(prefix='rbx-domjudge-probe-')`
held by `prepare` (`_build_probe` takes the dir), so the tree and zip go away once
`stage_problem` returns -- and on every exception. `self._packager` keeps working:
`solution_content` never reads the build dir.

Test: existing `tests/rbx/box/runners/domjudge/` suite still passes; add an assertion
that no `rbx-domjudge-probe-*` dir survives `prepare` in the fake-API test.

### Task 3: manual check + commit + PR

Tmpfs harness: four `rbx build` retries on a 400 MB tmpfs no longer accumulate boxes.
Commit `fix(sandbox): remove sandbox boxes and probe dirs when a run fails`.

## PR 2 -- `perf/filecacher-no-duplicate` (on top of PR 1)

### Task 4: symlink instead of a full copy after commit

**Files:**
- Modify: `rbx/grading/judge/cacher.py:383-454` (`put_file_from_fobj`)
- Test: `tests/rbx/grading/judge/cacher_test.py` (or the existing cacher test module)

After the backend commit, if not transient and `await self.backend.path_for_symlink(digest)`
returns a path, stage a symlink under `temp_dir` and `replace()` it over
`cache_file_path`, then unlink the temp copy. Otherwise keep today's rename.
`path_for_symlink` returns `None` for compressed entries and `NullStorage`, and
raises `KeyError` when the file is missing -- treat that as "keep the copy".

Tests: `put_file_from_path` on a `FilesystemStorage` leaves `file_dir/<digest>` as a
symlink to the stored file; under `cache_level(CACHE_TRANSIENTLY)` and with
compression it stays a regular file; `get_file_content` round-trips in all cases.

### Task 5: manual check + commit + PR

Tmpfs harness with 1 GB: peak in `/tmp` drops from ~524 MB to ~262 MB.
Commit `perf(cacher): keep a symlink instead of a full copy of stored files`.

## PR 3 -- `feat/scoped-temp-dirs` (on top of PR 2)

### Task 6: `rbx/box/tempdirs.py`

**Files:**
- Create: `rbx/box/tempdirs.py`
- Test: `tests/rbx/box/tempdirs_test.py`

API:

```python
SESSION_LOCK = '.session.lock'
VIEWER_MAX_AGE_SECONDS = 24 * 3600

def system_tmp() -> pathlib.Path: ...      # real system temp dir, recorded before any redirect
def session_dir(root: pathlib.Path) -> pathlib.Path: ...  # this process's session under `root`
def global_tmp() -> pathlib.Path: ...      # session_dir(get_app_path() / 'tmp')
def problem_tmp(root=pathlib.Path()) -> pathlib.Path: ...  # session_dir(get_problem_cache_dir(root) / 'tmp')
def contest_tmp(root=pathlib.Path()) -> Optional[pathlib.Path]: ...  # None outside a contest
def viewer_tmp() -> pathlib.Path: ...      # get_app_path() / 'tmp' / 'viewer', age-pruned once per process
def redirect_process_tempdir() -> None: ...  # tempfile.tempdir + os.environ['TMPDIR'] = global_tmp()
def prune_dead_sessions(root: pathlib.Path) -> int: ...
```

Behaviour:
- `session_dir(root)` memoises per resolved `root`; on first call it creates
  `root/s-<pid>-<hex>/`, opens `.session.lock` and holds `LOCK_EX` for the process
  lifetime, registers an `atexit` rmtree, then prunes dead siblings. On later calls,
  if the folder vanished (a wipe), it recreates it and re-takes the lock.
- `prune_dead_sessions(root)`: for each `s-*` sibling that is not ours, open its lock
  and try `LOCK_EX | LOCK_NB`; on success (owner dead) rmtree it; a sibling with no
  lock file older than a minute is also dead (crashed mid-creation).
- `system_tmp()` captures `tempfile.gettempdir()` at import time, before the redirect.

Tests: create + lock held; a SIGKILLed child's session is pruned; a live child's is
not; recreated after rmtree; `redirect_process_tempdir()` changes
`tempfile.gettempdir()` and `TMPDIR` while `system_tmp()` keeps the original;
viewer files older than 24 h are pruned, newer kept.

### Task 7: install the catch-all at CLI startup, keep tests isolated

**Files:**
- Modify: `rbx/box/cli/__init__.py` (root callback `main`, first thing after `load_dotenv`)
- Modify: `tests/rbx/conftest.py` (`_isolate_global_state` snapshots and restores
  `tempfile.tempdir` and `os.environ['TMPDIR']`)
- Modify: `rbx/testing_utils.py` (add `tempdirs` to `clear_all_functools_cache`)

### Task 8: the grading layer takes temp roots

**Files:**
- Modify: `rbx/grading/judge/cacher.py` (`FileCacher(..., temp_root=None)`: `mkdtemp(dir=temp_root)`)
- Modify: `rbx/grading/caching.py` (`DependencyCache(..., temp_root=None)` for the transient db)
- Modify: `rbx/box/package.py` (`get_file_cacher`, `get_dependency_cache`, `get_new_sandbox` pass `problem_tmp(root)`; drop `TEMP_DIR` or keep it as an override)
- Modify: `rbx/box/global_package.py` (global cacher, dependency cache, sandbox pass `global_tmp()`)
- Modify: `rbx/box/docker_runtime.py:167` (`box_root` uses `tempdirs.system_tmp()`)

### Task 9: route problem- and contest-bound call sites

`dir=problem_tmp()`: `retries.py:48`, `unit.py:409`, `cli/commands/assets.py:143`,
`statements/export.py:162`, `packaging/packager.py:433`, `packaging/main.py:276`,
`runners/domjudge/runner.py` probe, `runners/moj/runner.py:498,695,836,1516`.

`dir=contest_tmp()`: `packaging/contest_main.py:79`, `contest/main.py:237`.

Global ones (`presets`, `library_fetch`, `tooling`, `docker_runtime` build context,
`sharing.py`) need no change: the catch-all covers them.

### Task 10: viewer files

`dir=viewer_tmp()`: `utils.start_symlinkable_file` (drop its atexit session dir),
`config._readonly_copy`, `tooling/boca/ui/app.py:97`.

### Task 11: `rbx clear -g` prunes `<app>/tmp`

**Files:** `rbx/box/cli/commands/config_cmds.py` (`clear`): after clearing the global
cache, `prune_dead_sessions(get_app_path() / 'tmp')` and prune the viewer folder.

### Task 12: verify and commit

Unit tests for touched modules only (`tempdirs_test`, cacher, caching, sandbox,
packaging, runners, cli cache tests). Manual tmpfs harness: `/tmp` stays empty during
`rbx build` and `rbx package`; SIGKILL a run, the next command prunes its session.
Commit `feat(tempdirs): keep rbx temp files in the problem and global caches`.

## After PR 3

Adversarial review with subagents per PR, repeated e2e runs (`mise run test-e2e` with
`RBX_DOCKER=0`, plus the tmpfs harness), fix what they find, then a report of every
issue and caveat.
