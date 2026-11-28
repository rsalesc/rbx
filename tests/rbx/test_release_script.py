"""`scripts/release.py` pushes the bump commit and its tag, never other tags.

Regression for 2.8.0 / 2.8.3: `git push --tags` also pushed a stray local tag,
the pre-push `commitizen-branch` hook failed on it, and the release stopped
after the version tag was public but before anything reached PyPI.
"""

import pathlib
import subprocess

import pytest

from scripts import release

# Mirrors commitizen-branch (`cz check --rev-range origin/HEAD..HEAD`): it
# fails when the current branch has no commits ahead of origin/HEAD, whatever
# refs are being pushed.
COMMITIZEN_BRANCH_LIKE_HOOK = """#!/bin/sh
if [ -z "$(git rev-list origin/HEAD..HEAD)" ]; then
  echo "No commit found with range: 'origin/HEAD..HEAD'" >&2
  exit 3
fi
"""


def _git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ['git', *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def _remote_refs(remote: pathlib.Path) -> dict:
    out = _git(remote, 'for-each-ref', '--format=%(refname) %(objectname)')
    return dict(line.split() for line in out.splitlines())


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A clone with a bump commit + tag ready to push, and a stray local tag."""
    gitconfig = tmp_path / 'gitconfig'
    gitconfig.write_text('')
    monkeypatch.setenv('GIT_CONFIG_GLOBAL', str(gitconfig))
    monkeypatch.setenv('GIT_CONFIG_NOSYSTEM', '1')
    for var in ('AUTHOR', 'COMMITTER'):
        monkeypatch.setenv(f'GIT_{var}_NAME', 'Test')
        monkeypatch.setenv(f'GIT_{var}_EMAIL', 'test@example.com')

    remote = tmp_path / 'remote.git'
    _git(tmp_path, 'init', '--bare', '-b', 'main', str(remote))
    seed = tmp_path / 'seed'
    _git(tmp_path, 'clone', str(remote), str(seed))
    _git(seed, 'commit', '--allow-empty', '-m', 'feat: initial')
    _git(seed, 'push', 'origin', 'main')

    clone = tmp_path / 'clone'
    _git(tmp_path, 'clone', str(remote), str(clone))
    hook = clone / '.git' / 'hooks' / 'pre-push'
    hook.write_text(COMMITIZEN_BRANCH_LIKE_HOOK)
    hook.chmod(0o755)

    # A backup tag on a commit no remote branch contains.
    stray = _git(clone, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'wip')
    _git(clone, 'tag', 'backup/wip', stray)

    _git(clone, 'commit', '--allow-empty', '-m', 'bump: version 1.0.0 → 1.0.1')
    _git(clone, 'tag', '-a', '1.0.1', '-m', '1.0.1')

    monkeypatch.chdir(clone)
    return clone, remote


def test_push_release_pushes_only_head_and_its_tag(repo):
    clone, remote = repo

    release.push_release('1.0.1')

    head = _git(clone, 'rev-parse', 'HEAD')
    refs = _remote_refs(remote)
    assert refs['refs/heads/main'] == head
    assert refs['refs/tags/1.0.1'] == _git(clone, 'rev-parse', 'refs/tags/1.0.1')
    assert 'refs/tags/backup/wip' not in refs


def test_push_release_follows_the_upstream_branch(repo):
    # Like a bare `git push`: HEAD goes to the upstream, not to a new remote
    # branch named after the local one.
    clone, remote = repo
    _git(clone, 'branch', '-m', 'local-name')  # keeps tracking origin/main

    release.push_release('1.0.1')

    refs = _remote_refs(remote)
    assert refs['refs/heads/main'] == _git(clone, 'rev-parse', 'HEAD')
    assert 'refs/heads/local-name' not in refs


def test_old_push_sequence_fails_on_the_stray_tag(repo):
    # The hook models the real failure: once the bump is pushed, pushing all
    # tags trips it. This is what push_release avoids.
    clone, _ = repo
    _git(clone, 'push', '--follow-tags')
    with pytest.raises(subprocess.CalledProcessError):
        _git(clone, 'push', '--tags')


def test_push_release_refuses_a_tag_that_is_not_head(repo):
    _, remote = repo
    before = _remote_refs(remote)

    with pytest.raises(SystemExit) as exc:
        release.push_release('9.9.9')

    assert exc.value.code == 1
    assert _remote_refs(remote) == before
