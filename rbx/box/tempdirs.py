"""Where rbx keeps its temporary files.

rbx used to write them to the system temp dir: sandbox boxes, file caches, the
transient cache database, package trees, runner probes, and -- through the
environment its children inherit -- every compiler's intermediates. On a machine
whose `/tmp` is a small tmpfs that made builds fail with "disk is full" while the
setter's own disk had room, and none of it was visible from the folders rbx owns
or reachable by `rbx clear`.

Temporary files now live next to what they belong to:

```
<app>/tmp/<session>/            catch-all: `tempfile.tempdir`, and TMPDIR for children
<app>/tmp/viewer/               files handed to external programs (age-pruned)
<problem>/.rbx/tmp/<session>/   problem-bound temp files
<contest>/.rbx/tmp/<session>/   contest-bound temp files
```

Docker boxes are the exception: they must sit outside every Docker mount, which
`~` -- and so all of the above -- usually is, so they stay in `system_tmp()`.

**Sessions.** A process owns one session folder per root it touches, created on
first use and locked (`flock`, exclusive) until it exits. A session is built under
a hidden staging name and renamed into place only once its lock is held, so every
visible session is locked by a live process -- or by nobody, if its owner died.
Creating a session prunes the siblings whose lock is free. A clean exit removes the
process's own sessions; a killed one leaves them for the next rbx command in that
scope to reap.

See `docs/plans/2026-11-29-scoped-temp-dirs-design.md`.
"""

import atexit
import contextlib
import dataclasses
import errno
import fcntl
import os
import pathlib
import shutil
import tempfile
import threading
import time
from typing import Dict, Iterator, Optional, Set

# The folder sessions live in, under a cache dir or the app dir.
TMP_DIR_NAME = 'tmp'
SESSION_LOCK = '.session.lock'
SESSION_PREFIX = 's-'
STAGING_PREFIX = '.new-'
# A staging folder is never reaped younger than this, whatever its lock state:
# between creating its lock file and locking it, the creator does not hold the
# lock yet. One that old belongs to an owner that died mid-creation.
STAGING_GRACE_SECONDS = 60
# Attempts at creating a session before giving up on it.
CREATE_ATTEMPTS = 5
VIEWER_DIR_NAME = 'viewer'
VIEWER_MAX_AGE_SECONDS = 24 * 3600

# Exported by `redirect_process_tempdir`, so a child rbx process -- which inherits
# the redirected TMPDIR -- still knows where the real system temp dir is.
SYSTEM_TMPDIR_ENV = 'RBX_SYSTEM_TMPDIR'
# What TMPDIR was before the redirect ('' when it was unset), so programs that
# outlive rbx can be started with it back. See `external_env`.
ORIGINAL_TMPDIR_ENV = 'RBX_ORIGINAL_TMPDIR'


@dataclasses.dataclass
class _Session:
    path: pathlib.Path
    lock_fd: int
    # A forked child inherits `_sessions` and the atexit hook; it must never
    # remove the sessions its parent is still using (`rbx ui` forks a pty child
    # whose `execvp` can fail and unwind through the interpreter).
    owner_pid: int


_sessions: Dict[pathlib.Path, _Session] = {}
_sessions_lock = threading.Lock()
_atexit_registered = False
_viewer_pruned = False
_warned_fallback: Set[pathlib.Path] = set()


# -- the system temp dir -------------------------------------------------------


def system_tmp() -> pathlib.Path:
    """The system temp dir as it was before rbx redirected `tempfile`.

    For what genuinely has to stay there -- Docker boxes, which must not live
    under any Docker mount.
    """
    inherited = os.environ.get(SYSTEM_TMPDIR_ENV)
    if inherited:
        return pathlib.Path(inherited)
    return pathlib.Path(tempfile.gettempdir())


# -- sessions ------------------------------------------------------------------


def _session_name() -> str:
    return f'{SESSION_PREFIX}{os.getpid()}-{os.urandom(4).hex()}'


def _try_lock(path: pathlib.Path) -> Optional[int]:
    """An fd holding an exclusive lock on `path`, or None if someone holds it.

    Raises FileNotFoundError when `path` does not exist.
    """
    fd = os.open(path, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        os.close(fd)
        if e.errno in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
            return None
        raise
    return fd


def _create_session(root: pathlib.Path) -> _Session:
    root.mkdir(parents=True, exist_ok=True)
    name = _session_name()
    staging = root / f'{STAGING_PREFIX}{name}'
    staging.mkdir()
    lock_path = staging / SESSION_LOCK
    fd: Optional[int] = None
    try:
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o644)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        final = root / name
        # The lock follows the inode, so the folder is locked the moment it
        # becomes visible under its final name.
        staging.rename(final)
    except BaseException:
        if fd is not None:
            os.close(fd)
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return _Session(path=final, lock_fd=fd, owner_pid=os.getpid())


def _forget_sessions_in_child() -> None:
    """After fork(): the parent's sessions are not this process's.

    The child would otherwise write into them (and lose them when the parent
    exits) and could deadlock on a lock another thread held at fork time.
    Closing the inherited descriptors is safe: the parent's flock lives on in
    its own.
    """
    global _sessions_lock
    _sessions_lock = threading.Lock()
    for session in _sessions.values():
        with contextlib.suppress(OSError):
            os.close(session.lock_fd)
    _sessions.clear()


if hasattr(os, 'register_at_fork'):
    os.register_at_fork(after_in_child=_forget_sessions_in_child)


def _register_atexit() -> None:
    global _atexit_registered
    if not _atexit_registered:
        atexit.register(release_sessions)
        _atexit_registered = True


def session_dir(root: pathlib.Path) -> pathlib.Path:
    """This process's session folder under `root`, created on first use.

    Recreated if something removed it since -- a wipe of the cache it lives in,
    say -- so a caller can always write to what this returns.

    If no session can be created (an unwritable or full disk), this warns once
    and returns the system temp dir: rbx then behaves as it did before temp
    sessions existed, rather than refusing to run.
    """
    key = root.resolve()
    with _sessions_lock:
        session = _sessions.get(key)
        if session is not None:
            if (session.path / SESSION_LOCK).is_file():
                return session.path
            _release(session)
            del _sessions[key]

        _register_atexit()
        error: Optional[OSError] = None
        for _ in range(CREATE_ATTEMPTS):
            try:
                session = _create_session(key)
                break
            except OSError as e:
                # Usually a lost race with a concurrent creator or pruner over
                # the same root; just try again with a fresh name.
                error = e
        else:
            return _fall_back(key, error)
        _sessions[key] = session
    prune_dead_sessions(key)
    return session.path


def _fall_back(root: pathlib.Path, error: Optional[OSError]) -> pathlib.Path:
    if root not in _warned_fallback:
        _warned_fallback.add(root)
        from rbx import console

        console.console.print(
            f'[warning]Could not create a temp folder under '
            f'[item]{root}[/item] ({error}); using the system temp dir '
            f'instead.[/warning]'
        )
    return system_tmp()


def _release(session: _Session, remove: bool = True) -> None:
    if remove:
        shutil.rmtree(session.path, ignore_errors=True)
    with contextlib.suppress(OSError):
        os.close(session.lock_fd)


def release_sessions(keep: Optional[pathlib.Path] = None) -> None:
    """Remove this process's sessions (all but the one under `keep`).

    Runs at exit. Tests call it between cases with `keep` set to the global root,
    so a worker does not hold a lock -- and a file descriptor -- for every
    problem it ever touched.
    """
    keep_key = keep.resolve() if keep is not None else None
    with _sessions_lock:
        for key in list(_sessions):
            if key == keep_key:
                continue
            session = _sessions.pop(key)
            if session.owner_pid != os.getpid():
                continue  # the parent's, inherited through fork(): not ours
            _release(session)


def prune_dead_sessions(root: pathlib.Path) -> int:
    """Remove the sessions under `root` whose owner is gone. Returns how many.

    A session's lock is held for as long as its owner lives, so getting it means
    the owner is dead -- killed, typically, since a clean exit removes its own.
    A live session is never touched, however old.
    """
    root = root.resolve()
    if not root.is_dir():
        return 0
    with _sessions_lock:
        ours = {session.path for session in _sessions.values()}
    own = f'{SESSION_PREFIX}{os.getpid()}-'
    own_prefixes = (own, f'{STAGING_PREFIX}{own}')
    removed = 0
    for entry in root.iterdir():
        name = entry.name
        staging = name.startswith(STAGING_PREFIX)
        if not (staging or name.startswith(SESSION_PREFIX)):
            continue
        if entry in ours or not entry.is_dir():
            continue
        if name.startswith(own_prefixes):
            # This process's own, made by another thread after `ours` was taken.
            # On NFS, where flock is per process, it would look unlocked to us.
            continue
        if staging or not (entry / SESSION_LOCK).exists():
            # A staging folder may be mid-creation, its lock file made but not
            # locked yet; a session without a lock file is half-removed. Only
            # reap either once it is clearly abandoned.
            try:
                age = time.time() - entry.stat().st_mtime
            except FileNotFoundError:
                continue
            if age < STAGING_GRACE_SECONDS:
                continue
        try:
            fd = _try_lock(entry / SESSION_LOCK)
        except FileNotFoundError:
            fd = None  # no lock to take, and old enough (checked above)
        except OSError:
            continue
        else:
            if fd is None:  # held: its owner is alive
                continue
        try:
            shutil.rmtree(entry, ignore_errors=True)
            removed += 1
        finally:
            if fd is not None:
                os.close(fd)
    return removed


# -- scopes --------------------------------------------------------------------


def global_root() -> pathlib.Path:
    from rbx import utils

    return utils.get_app_path() / TMP_DIR_NAME


def global_tmp() -> pathlib.Path:
    """Temp files that belong to no problem or contest."""
    return session_dir(global_root())


def problem_tmp(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    """Temp files that belong to the problem at `root`, under its `.rbx`.

    `get_problem_cache_dir` takes the cache's shared session lock, so nobody
    wipes the folder from under this process.
    """
    from rbx.box import package

    return session_dir(package.get_problem_cache_dir(root) / TMP_DIR_NAME)


def contest_tmp(root: pathlib.Path = pathlib.Path()) -> Optional[pathlib.Path]:
    """Temp files that belong to the contest at `root`; None outside a contest."""
    from rbx.box.contest import contest_package

    cache_dir = contest_package.get_contest_cache_dir(root)
    if cache_dir is None:
        return None
    return session_dir(cache_dir / TMP_DIR_NAME)


def nearest_tmp(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    """The problem's temp folder, else the contest's, else the global one."""
    from rbx.box import cd

    if cd.is_problem_package(root):
        return problem_tmp(root)
    return contest_tmp(root) or global_tmp()


# -- viewer files --------------------------------------------------------------


def viewer_tmp() -> pathlib.Path:
    """Where to put a file handed to a program that outlives rbx.

    `code`, `open` and `xdg-open` return at once and read the file later, so it
    cannot go when rbx exits. Entries older than a day are pruned the first time
    a process asks for this folder.
    """
    global _viewer_pruned
    path = global_root() / VIEWER_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    if not _viewer_pruned:
        _viewer_pruned = True
        prune_viewer_files(path)
    return path


def prune_viewer_files(path: Optional[pathlib.Path] = None) -> int:
    path = path if path is not None else global_root() / VIEWER_DIR_NAME
    if not path.is_dir():
        return 0
    cutoff = time.time() - VIEWER_MAX_AGE_SECONDS
    removed = 0
    for entry in path.iterdir():
        try:
            if entry.lstat().st_mtime >= cutoff:
                continue
        except FileNotFoundError:
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry, ignore_errors=True)
        else:
            entry.unlink(missing_ok=True)
        removed += 1
    return removed


# -- the process-wide catch-all ---------------------------------------------------


def redirect_process_tempdir() -> None:
    """Point `tempfile` and the TMPDIR children inherit at `global_tmp()`.

    Called once, at CLI startup. If the global session cannot be created (an
    unwritable app dir, a full disk), rbx keeps using the system temp dir rather
    than refusing to start.
    """
    original = system_tmp()
    try:
        target = global_tmp()
    except OSError:
        return
    os.environ.setdefault(SYSTEM_TMPDIR_ENV, str(original))
    os.environ.setdefault(ORIGINAL_TMPDIR_ENV, os.environ.get('TMPDIR', ''))
    tempfile.tempdir = str(target)
    os.environ['TMPDIR'] = str(target)


def external_env() -> Optional[Dict[str, str]]:
    """The environment for a program that may outlive rbx (an editor, a viewer).

    Such a program must not inherit a TMPDIR inside a session that is removed
    when rbx exits. None means "inherit as is" -- nothing was redirected.
    """
    if ORIGINAL_TMPDIR_ENV not in os.environ:
        return None
    env = dict(os.environ)
    original = env.pop(ORIGINAL_TMPDIR_ENV)
    env.pop(SYSTEM_TMPDIR_ENV, None)
    if original:
        env['TMPDIR'] = original
    else:
        env.pop('TMPDIR', None)
    return env


@contextlib.contextmanager
def preserved_process_tempdir() -> Iterator[None]:
    """Undo whatever `redirect_process_tempdir` does inside the block. For tests."""
    saved_tempdir = tempfile.tempdir
    saved_env = {
        name: os.environ.get(name)
        for name in ('TMPDIR', SYSTEM_TMPDIR_ENV, ORIGINAL_TMPDIR_ENV)
    }
    try:
        yield
    finally:
        tempfile.tempdir = saved_tempdir
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
