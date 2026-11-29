"""Per-process temp sessions: created on demand, locked while alive, reaped when dead."""

import os
import pathlib
import signal
import subprocess
import sys
import tempfile
import textwrap
import time

import pytest

from rbx.box import global_package, tempdirs


@pytest.fixture
def root(tmp_path: pathlib.Path) -> pathlib.Path:
    yield tmp_path / 'tmp'
    tempdirs.release_sessions(keep=tempdirs.global_root())


def _child_session(root: pathlib.Path) -> subprocess.Popen:
    """A separate process that creates a session under `root` and waits."""
    code = textwrap.dedent(
        f"""
        import pathlib, sys, time
        from rbx.box import tempdirs
        path = tempdirs.session_dir(pathlib.Path({str(root)!r}))
        print(path, flush=True)
        time.sleep(60)
        """
    )
    return subprocess.Popen(
        [sys.executable, '-c', code], stdout=subprocess.PIPE, text=True
    )


def test_a_session_is_created_locked_and_reused(root: pathlib.Path):
    first = tempdirs.session_dir(root)
    assert first.parent == root.resolve()
    assert first.name.startswith(tempdirs.SESSION_PREFIX)
    assert (first / tempdirs.SESSION_LOCK).is_file()
    # Somebody else trying to take the lock finds it held.
    assert tempdirs._try_lock(first / tempdirs.SESSION_LOCK) is None  # noqa: SLF001
    assert tempdirs.session_dir(root) == first


def test_a_session_is_recreated_after_a_wipe(root: pathlib.Path):
    import shutil

    first = tempdirs.session_dir(root)
    shutil.rmtree(root)
    second = tempdirs.session_dir(root)
    assert second != first
    assert second.is_dir() and (second / tempdirs.SESSION_LOCK).is_file()


def test_release_removes_the_folder(root: pathlib.Path):
    session = tempdirs.session_dir(root)
    (session / 'file').write_text('x')
    tempdirs.release_sessions(keep=tempdirs.global_root())
    assert not session.exists()


def test_a_killed_process_session_is_pruned_by_the_next_one(root: pathlib.Path):
    child = _child_session(root)
    try:
        assert child.stdout is not None
        dead = pathlib.Path(child.stdout.readline().strip())
        assert dead.is_dir()
    finally:
        child.send_signal(signal.SIGKILL)
        child.wait()

    # The child never ran its exit hooks.
    assert dead.is_dir()
    tempdirs.session_dir(root)
    assert not dead.exists()


def test_a_live_process_session_is_never_pruned(root: pathlib.Path):
    child = _child_session(root)
    try:
        assert child.stdout is not None
        alive = pathlib.Path(child.stdout.readline().strip())
        assert tempdirs.prune_dead_sessions(root.resolve()) == 0
        tempdirs.session_dir(root)
        assert alive.is_dir()
    finally:
        child.send_signal(signal.SIGKILL)
        child.wait()


def test_a_staging_folder_is_left_alone_while_young(root: pathlib.Path):
    staging = root / f'{tempdirs.STAGING_PREFIX}s-1-abcd'
    staging.mkdir(parents=True)
    assert tempdirs.prune_dead_sessions(root) == 0
    old = time.time() - tempdirs.STAGING_GRACE_SECONDS - 5
    os.utime(staging, (old, old))
    assert tempdirs.prune_dead_sessions(root) == 1
    assert not staging.exists()


def test_redirect_points_tempfile_and_children_at_the_global_session():
    with tempdirs.preserved_process_tempdir():
        before = pathlib.Path(tempfile.gettempdir())
        os.environ.pop(tempdirs.SYSTEM_TMPDIR_ENV, None)
        os.environ.pop(tempdirs.ORIGINAL_TMPDIR_ENV, None)

        tempdirs.redirect_process_tempdir()

        target = tempdirs.global_tmp()
        assert pathlib.Path(tempfile.gettempdir()) == target
        assert os.environ['TMPDIR'] == str(target)
        assert tempdirs.system_tmp() == before
        out = subprocess.check_output(
            [sys.executable, '-c', 'import tempfile; print(tempfile.gettempdir())'],
            text=True,
        )
        assert pathlib.Path(out.strip()) == target


def test_external_programs_get_the_original_tmpdir_back():
    with tempdirs.preserved_process_tempdir():
        os.environ.pop(tempdirs.SYSTEM_TMPDIR_ENV, None)
        os.environ.pop(tempdirs.ORIGINAL_TMPDIR_ENV, None)
        os.environ['TMPDIR'] = '/some/original'

        assert tempdirs.external_env() is None
        tempdirs.redirect_process_tempdir()
        env = tempdirs.external_env()

        assert env is not None
        assert env['TMPDIR'] == '/some/original'
        assert tempdirs.ORIGINAL_TMPDIR_ENV not in env
        assert tempdirs.SYSTEM_TMPDIR_ENV not in env


def test_a_child_rbx_process_inherits_the_real_system_tmp():
    """A nested rbx sees the parent's session as TMPDIR, but must still know
    where the system temp dir is -- Docker boxes go there."""
    with tempdirs.preserved_process_tempdir():
        os.environ.pop(tempdirs.SYSTEM_TMPDIR_ENV, None)
        os.environ.pop(tempdirs.ORIGINAL_TMPDIR_ENV, None)
        before = tempdirs.system_tmp()
        tempdirs.redirect_process_tempdir()
        out = subprocess.check_output(
            [
                sys.executable,
                '-c',
                'from rbx.box import tempdirs; print(tempdirs.system_tmp())',
            ],
            text=True,
        )
        assert pathlib.Path(out.strip()) == before


def test_viewer_files_older_than_a_day_are_pruned(tmp_path: pathlib.Path):
    viewer = tmp_path / 'viewer'
    viewer.mkdir()
    old_file = viewer / 'old.txt'
    old_file.write_text('x')
    old_dir = viewer / 'old-dir'
    old_dir.mkdir()
    (old_dir / 'inner').write_text('x')
    new_file = viewer / 'new.txt'
    new_file.write_text('x')
    old = time.time() - tempdirs.VIEWER_MAX_AGE_SECONDS - 60
    os.utime(old_file, (old, old))
    os.utime(old_dir, (old, old))

    assert tempdirs.prune_viewer_files(viewer) == 2
    assert not old_file.exists() and not old_dir.exists()
    assert new_file.exists()


def test_a_wipe_keeps_this_process_session_and_reaps_dead_ones(tmp_path):
    cache_dir = tmp_path / 'cache'
    cache_dir.mkdir()
    ours = tempdirs.session_dir(cache_dir / tempdirs.TMP_DIR_NAME)
    (ours / 'in-use').write_text('x')
    dead = cache_dir / tempdirs.TMP_DIR_NAME / 's-0-dead'
    dead.mkdir()
    (dead / tempdirs.SESSION_LOCK).touch()
    (cache_dir / 'other').mkdir()

    global_package.wipe_cache_dir(cache_dir)

    assert (ours / 'in-use').is_file()
    assert not dead.exists()
    assert not (cache_dir / 'other').exists()
    tempdirs.release_sessions(keep=tempdirs.global_root())


def test_a_young_staging_folder_is_safe_even_with_a_free_lock(root: pathlib.Path):
    """Between creating a staging folder's lock file and locking it, the creator
    does not hold the lock; a pruner must not take that for a dead owner."""
    staging = root / f'{tempdirs.STAGING_PREFIX}s-1-abcd'
    staging.mkdir(parents=True)
    (staging / tempdirs.SESSION_LOCK).touch()
    assert tempdirs.prune_dead_sessions(root) == 0
    assert staging.is_dir()


def test_a_forked_child_never_removes_its_parent_sessions(root: pathlib.Path):
    """`rbx ui` forks a pty child; if its exec fails, the child unwinds through
    the interpreter and runs the inherited atexit hook."""
    ours = tempdirs.session_dir(root)
    pid = os.fork()
    if pid == 0:  # pragma: no cover - runs in the child
        try:
            tempdirs.release_sessions()
        finally:
            os._exit(0)
    os.waitpid(pid, 0)
    assert ours.is_dir()
    assert (ours / tempdirs.SESSION_LOCK).is_file()


def test_an_unwritable_root_falls_back_to_the_system_tmp(
    tmp_path: pathlib.Path, capsys
):
    if os.geteuid() == 0:
        pytest.skip('root ignores directory permissions')
    parent = tmp_path / 'readonly'
    parent.mkdir()
    parent.chmod(0o500)
    try:
        assert tempdirs.session_dir(parent / 'tmp') == tempdirs.system_tmp()
        assert tempdirs.session_dir(parent / 'tmp') == tempdirs.system_tmp()
    finally:
        parent.chmod(0o700)
    assert capsys.readouterr().out.count('Could not create a temp folder') == 1


def test_concurrent_creators_and_pruners_never_fail(root: pathlib.Path):
    """Several processes creating, releasing and pruning sessions in one root."""
    code = textwrap.dedent(
        f"""
        import pathlib
        from rbx.box import tempdirs
        root = pathlib.Path({str(root)!r})
        for _ in range(40):
            path = tempdirs.session_dir(root)
            assert path.parent == root.resolve(), path
            assert (path / tempdirs.SESSION_LOCK).is_file()
            tempdirs.release_sessions()
        """
    )
    workers = [subprocess.Popen([sys.executable, '-c', code]) for _ in range(6)]
    assert [worker.wait(timeout=120) for worker in workers] == [0] * 6
    assert [p for p in root.iterdir() if p.name.startswith('s-')] == []


def test_a_forked_child_gets_its_own_session(root: pathlib.Path):
    parent = tempdirs.session_dir(root)
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:  # pragma: no cover - runs in the child
        try:
            os.close(read)
            os.write(write, str(tempdirs.session_dir(root)).encode())
        finally:
            os._exit(0)
    os.close(write)
    child = pathlib.Path(os.read(read, 4096).decode())
    os.close(read)
    os.waitpid(pid, 0)
    assert child != parent
    assert child.name.startswith(f'{tempdirs.SESSION_PREFIX}{pid}-')
    assert parent.is_dir()


def test_prune_never_touches_a_folder_named_after_this_process(root: pathlib.Path):
    """On NFS flock is per process, so a session another thread just created
    would look unlocked to this one."""
    mine = root / f'{tempdirs.SESSION_PREFIX}{os.getpid()}-feedbeef'
    mine.mkdir(parents=True)
    (mine / tempdirs.SESSION_LOCK).touch()
    old = time.time() - tempdirs.STAGING_GRACE_SECONDS - 5
    os.utime(mine, (old, old))
    assert tempdirs.prune_dead_sessions(root) == 0
    assert mine.is_dir()
