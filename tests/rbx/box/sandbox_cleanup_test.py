"""A sandbox box is removed on every way out of its context manager.

A run that fails inside the block -- a full disk during a compile, say -- used to
strand its box, so every retry on a nearly full disk found less room than the one
before it.
"""

import pathlib
from typing import List

import pytest

from rbx.box import global_package, package
from rbx.box.testing import testing_package


class _Boom(Exception):
    pass


def _fail_inside(factory, roots: List[pathlib.Path]) -> None:
    with pytest.raises(_Boom):
        with factory() as sandbox:
            root = pathlib.Path(sandbox.get_root_path())
            (root / 'leftover.txt').write_text('x')
            roots.append(root)
            raise _Boom()


def test_problem_sandbox_is_removed_when_the_block_raises(
    testing_pkg: testing_package.TestingPackage,
):
    roots: List[pathlib.Path] = []
    _fail_inside(package.get_new_sandbox, roots)
    assert roots and not roots[0].exists()


def test_global_sandbox_is_removed_when_the_block_raises():
    roots: List[pathlib.Path] = []
    _fail_inside(global_package.get_new_global_sandbox, roots)
    assert roots and not roots[0].exists()


def test_problem_sandbox_is_removed_on_success(
    testing_pkg: testing_package.TestingPackage,
):
    with package.get_new_sandbox() as sandbox:
        root = pathlib.Path(sandbox.get_root_path())
        assert root.is_dir()
    assert not root.exists()


def test_problem_boxes_live_outside_the_problem_tree(
    testing_pkg: testing_package.TestingPackage, monkeypatch: pytest.MonkeyPatch
):
    """A box is the cwd of every program rbx runs; inside the problem tree,
    version-manager shims would resolve the setter's repo config."""
    from rbx.box import tempdirs

    # The testing package pins boxes somewhere of its own; this is about the
    # default.
    monkeypatch.setattr(package, 'TEMP_DIR', None)
    with package.get_new_sandbox() as sandbox:
        root = pathlib.Path(sandbox.get_root_path()).resolve()
    assert root.parent == tempdirs.global_tmp().resolve()
    assert not root.is_relative_to(testing_pkg.root.resolve())
