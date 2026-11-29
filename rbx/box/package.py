import contextlib
import functools
import pathlib
import sys
from typing import (
    Dict,
    Iterator,
    List,
    Optional,
    Set,
    Tuple,
    TypeVar,
)

import ruyaml
import typer
from filelock import BaseAsyncFileLock

from rbx import console, utils
from rbx.box import (
    cd,
    environment,
    global_package,
    path_resolution,
    tempdirs,
    yaml_include,
)
from rbx.box.environment import (
    get_language_by_extension_or_nil,
    get_sandbox_type,
)
from rbx.box.fields import Vars
from rbx.box.formatting import href
from rbx.box.global_package import get_cache_fingerprint
from rbx.box.sanitizers import issue_stack
from rbx.box.schema import (
    Checker,
    CodeItem,
    ExpectedOutcome,
    Generator,
    Interactor,
    Package,
    ScoreType,
    Solution,
    Stress,
    TestcaseGroup,
    TestcaseSubgroup,
)
from rbx.box.statements.schema import Statement
from rbx.box.yaml_validation import load_yaml_model
from rbx.config import CACHE_DIR_NAME, get_builtin_checker
from rbx.grading.caching import DependencyCache
from rbx.grading.judge.cacher import FileCacher
from rbx.grading.judge.lock import make_async_file_lock
from rbx.grading.judge.sandbox import SandboxBase
from rbx.grading.judge.storage import FilesystemStorage, Storage

YAML_NAME = 'problem.rbx.yml'
_DEFAULT_CHECKER = 'wcmp.cpp'
_NOOP_CHECKER = 'noop.cpp'
TEMP_DIR = None


@functools.cache
def find_problem_yaml(root: pathlib.Path = pathlib.Path()) -> Optional[pathlib.Path]:
    root = utils.abspath(root)
    problem_yaml_path = root / YAML_NAME
    while root != pathlib.PosixPath('/') and not problem_yaml_path.is_file():
        root = root.parent
        problem_yaml_path = root / YAML_NAME
    if not problem_yaml_path.is_file():
        return None
    return problem_yaml_path


@functools.cache
def find_problem_package(root: pathlib.Path = pathlib.Path()) -> Optional[Package]:
    problem_yaml_path = find_problem_yaml(root)
    if not problem_yaml_path:
        return None
    pkg = load_yaml_model(problem_yaml_path, Package)
    # Lazy import: contest_package imports this module.
    from rbx.box.contest.contest_package import find_contest_languages

    pkg.set_inherited_languages(find_contest_languages(problem_yaml_path.parent))
    return pkg


def find_problem_package_or_die(root: pathlib.Path = pathlib.Path()) -> Package:
    package = find_problem_package(root)
    if package is None:
        console.console.print(f'[error]Problem not found in {root.absolute()}[/error]')
        raise typer.Exit(1)
    return package


def find_problem(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    found = find_problem_yaml(root)
    if found is None:
        console.console.print(f'[error]Problem not found in {root.absolute()}[/error]')
        raise typer.Exit(1)
    return found.parent


def within_problem(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        original_cwd = pathlib.Path.cwd().resolve()
        problem_dir = find_problem()
        kwargs = path_resolution.resolve_package_paths(
            func, args, kwargs, original_cwd, problem_dir.resolve()
        )
        with cd.new_package_cd(problem_dir):
            issue_level_token = issue_stack.issue_level_var.set(
                issue_stack.IssueLevel.DETAILED
            )
            ret = func(**kwargs)
            issue_stack.print_current_report()
            issue_stack.issue_level_var.reset(issue_level_token)
            return ret

    return wrapper


def relpath(path: pathlib.Path, root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    path = utils.abspath(path)
    root = utils.abspath(root)
    return utils.relpath(path, root)


def save_package(
    package: Optional[Package] = None, root: pathlib.Path = pathlib.Path()
) -> None:
    package = package or find_problem_package_or_die(root)
    problem_yaml_path = find_problem_yaml(root)
    if not problem_yaml_path:
        console.console.print(f'[error]Problem not found in {root.absolute()}[/error]')
        raise typer.Exit(1)
    yaml_include.die_if_write_would_inline_includes(problem_yaml_path)
    problem_yaml_path.write_text(utils.model_to_yaml(package))


def get_ruyaml(root: pathlib.Path = pathlib.Path()) -> Tuple[ruyaml.YAML, ruyaml.Any]:
    problem_yaml_path = find_problem_yaml(root)
    if problem_yaml_path is None:
        console.console.print(f'[error]Problem not found in {root.absolute()}[/error]')
        raise typer.Exit(1)
    # Include-tolerant: plain ruyaml raises on `<<: !include`, and callers of
    # this only navigate the tree.
    res = yaml_include.make_yaml()
    return res, res.load(problem_yaml_path.read_text())


@functools.cache
def get_problem_cache_path(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    return find_problem(root) / CACHE_DIR_NAME


@functools.cache
def get_problem_cache_dir(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    cache_dir = get_problem_cache_path(root)
    cache_dir.mkdir(parents=True, exist_ok=True)
    fingerprint_file = cache_dir / 'fingerprint'
    if not fingerprint_file.is_file():
        fingerprint_file.write_text(get_cache_fingerprint())
    # From here on this process is a user of the cache, and nobody gets to wipe
    # it until we exit.
    global_package.hold_cache_dir(cache_dir)
    return cache_dir


@functools.cache
def get_problem_remote_dir(
    platform: Optional[str] = None, root: pathlib.Path = pathlib.Path()
) -> pathlib.Path:
    remote_dir = get_problem_cache_dir(root) / '.remote'
    remote_dir.mkdir(parents=True, exist_ok=True)

    if platform is not None:
        remote_dir = remote_dir / platform
        remote_dir.mkdir(parents=True, exist_ok=True)
    return remote_dir


@functools.cache
def get_problem_storage_dir(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    storage_dir = get_problem_cache_dir(root) / '.storage'
    storage_dir.mkdir(parents=True, exist_ok=True)
    return storage_dir


def get_problem_runs_dir(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    runs_dir = get_problem_cache_dir(root) / 'runs'
    runs_dir.mkdir(parents=True, exist_ok=True)
    return runs_dir


def get_problem_iruns_dir(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    iruns_dir = get_problem_runs_dir(root) / '.irun'
    iruns_dir.mkdir(parents=True, exist_ok=True)
    return iruns_dir


def get_limits_dir(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    limits_dir = root / '.limits'
    return limits_dir


def get_limits_file(profile: str, root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    return get_limits_dir(root) / f'{profile}.yml'


def get_problem_preprocessed_path(
    item: pathlib.Path, root: pathlib.Path = pathlib.Path()
) -> pathlib.Path:
    root_resolved = utils.abspath(root)
    item_resolved = utils.abspath(item)

    if not item_resolved.is_relative_to(root_resolved):
        final_path = pathlib.Path('remote') / item_resolved.name
    else:
        final_path = item_resolved.relative_to(root_resolved)
    path = get_problem_cache_dir(root) / '.preprocessed' / final_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@functools.cache
def get_preprocessed_file_lock(
    root: pathlib.Path = pathlib.Path(),
) -> BaseAsyncFileLock:
    return make_async_file_lock(get_problem_cache_dir(root) / '.preprocessed' / '.lock')


async def write_preprocessed_file(
    path: pathlib.Path, content: str, root: pathlib.Path = pathlib.Path()
) -> pathlib.Path:
    async with get_preprocessed_file_lock(root):
        path = get_problem_preprocessed_path(path, root)
        path.write_text(content)
        return path


@functools.cache
def get_cache_storage(root: pathlib.Path = pathlib.Path()) -> Storage:
    return FilesystemStorage(get_problem_storage_dir(root), compress=False)


@functools.cache
def get_dependency_cache(root: pathlib.Path = pathlib.Path()) -> DependencyCache:
    return DependencyCache(
        get_problem_cache_dir(root),
        get_file_cacher(root),
        temp_root=tempdirs.problem_tmp(root),
    )


@functools.cache
def get_file_cacher(root: pathlib.Path = pathlib.Path()) -> FileCacher:
    return FileCacher(get_cache_storage(root), temp_root=tempdirs.problem_tmp(root))


@utils.loop_agnostic_async_cache
async def get_digest_as_string(
    digest: Optional[str], root: pathlib.Path = pathlib.Path()
) -> Optional[str]:
    if not digest:
        return None
    cacher = get_file_cacher(root)
    try:
        content = await cacher.get_file_content(digest)
        return content.decode()
    except KeyError:
        return None


@contextlib.contextmanager
def get_new_sandbox(root: pathlib.Path = pathlib.Path()) -> Iterator[SandboxBase]:
    # Boxes go to the *global* temp session, not the problem's, although they
    # belong to it: a box is the cwd of every program rbx runs, and version
    # managers (mise, asdf, pyenv) resolve their shims by walking up from the
    # cwd. Inside the problem tree they would find the setter's repo config --
    # and could, say, install an interpreter in the middle of a timed run. The
    # problem tree may also sit on a slow or synced filesystem (WSL's /mnt/c,
    # NFS, Dropbox) that every run's I/O would then go through.
    sandbox = get_sandbox_type()(
        file_cacher=get_file_cacher(root),
        temp_dir=TEMP_DIR if TEMP_DIR is not None else tempdirs.global_tmp(),
    )
    # In a `finally`: a run that fails inside the block -- a full disk during a
    # compile, say -- would otherwise strand its box, and the next retry would
    # find even less room.
    try:
        yield sandbox
    finally:
        sandbox.cleanup(delete=True)


@functools.cache
def get_build_path(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    return find_problem(root) / environment.get_build_dir()


@functools.cache
def get_build_tests_path(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    return get_build_path(root) / 'tests'


@functools.cache
def get_build_testgroup_path(
    group: str, root: pathlib.Path = pathlib.Path()
) -> pathlib.Path:
    res = get_build_tests_path(root) / group
    res.mkdir(exist_ok=True, parents=True)
    return res


@functools.cache
def get_statements_build_path(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    return get_build_path(root) / 'statements'


@functools.cache
def get_scoring(root: pathlib.Path = pathlib.Path()) -> ScoreType:
    package = find_problem_package_or_die(root)
    return package.score_type


@functools.cache
def get_generator_or_nil(
    name: str, root: pathlib.Path = pathlib.Path()
) -> Optional[Generator]:
    package = find_problem_package_or_die(root)
    for generator in package.generators:
        if generator.name == name:
            return generator

    path = pathlib.Path(root / name)
    if path.is_file():
        return Generator(name=name, path=path)

    path_pattern = path.with_suffix('.*')
    matching_items = get_globbed_code_items([CodeItem(path=path_pattern)], root)
    matching_files = [item.path for item in matching_items]

    if len(matching_files) > 1:
        console.console.print(
            f'[error]Multiple candidate generators found for [item]{name}[/item]: {matching_files}[/error]'
        )
        console.console.print(
            'Please specify the generator path explicitly, including the extension, or rename the conflicting files.'
        )
        raise typer.Exit(1)

    if matching_files:
        return Generator(name=name, path=matching_files[0])

    return None


@functools.cache
def get_generator(name: str, root: pathlib.Path = pathlib.Path()) -> Generator:
    generator = get_generator_or_nil(name, root)
    if generator is None:
        console.console.print(f'[error]Generator [item]{name}[/item] not found[/error]')
        raise typer.Exit(1)
    return generator


@functools.cache
def get_validator(root: pathlib.Path = pathlib.Path()) -> CodeItem:
    package = find_problem_package_or_die(root)
    if package.validator is None:
        console.console.print(
            '[error]Problem does not have a validator configured.[/error]'
        )
        raise typer.Exit(1)
    return package.validator


@functools.cache
def get_validator_or_nil(root: pathlib.Path = pathlib.Path()) -> Optional[CodeItem]:
    package = find_problem_package_or_die(root)
    if package.validator is None:
        return None
    return package.validator


@functools.cache
def get_all_validators(root: pathlib.Path = pathlib.Path()) -> List[CodeItem]:
    package = find_problem_package_or_die(root)
    validator = get_validator_or_nil(root)
    return get_globbed_code_items(
        ([validator] if validator is not None else []) + package.extraValidators,
        root,
    )


@functools.cache
def get_default_checker(root: pathlib.Path = pathlib.Path()) -> Checker:
    package = find_problem_package_or_die(root)
    if package.is_communication:
        return Checker(path=get_builtin_checker(_NOOP_CHECKER).absolute())
    return Checker(path=get_builtin_checker(_DEFAULT_CHECKER).absolute())


@functools.cache
def get_checker_or_nil(root: pathlib.Path = pathlib.Path()) -> Optional[Checker]:
    package = find_problem_package_or_die(root)
    if package.checker is None:
        return None
    if not (root / package.checker.path).is_file():
        return package.checker.fallback_to
    return package.checker


@functools.cache
def get_checker(root: pathlib.Path = pathlib.Path()) -> Checker:
    return get_checker_or_nil(root) or get_default_checker(root)


def get_checker_or_builtin(
    custom_checker: Optional[Checker] = None, root: pathlib.Path = pathlib.Path()
) -> Checker:
    checker = custom_checker or get_checker(root)
    if not checker.path.is_file():
        builtin_checker = get_builtin_checker(checker.path.name)
        if not builtin_checker.is_file():
            console.console.print(
                f'[error]Builtin checker {href(checker.path)} not found[/error]'
            )
            raise typer.Exit(1)
        return checker.model_copy(update={'path': builtin_checker})
    return checker


@functools.cache
def get_interactor_or_nil(root: pathlib.Path = pathlib.Path()) -> Optional[Interactor]:
    package = find_problem_package_or_die(root)
    if not package.is_communication:
        return None
    return package.interactor


@functools.cache
def get_interactor(root: pathlib.Path = pathlib.Path()) -> Interactor:
    interactor = get_interactor_or_nil(root)
    if interactor is None:
        console.console.print(
            '[error]Problem does not have an interactor configured.[/error]'
        )
        raise typer.Exit(1)
    return interactor


CodeItemLike = TypeVar('CodeItemLike', bound=CodeItem)


def get_globbed_code_items(
    items: List[CodeItemLike],
    root: pathlib.Path = pathlib.Path(),
    preexisting_items: Optional[List[CodeItemLike]] = None,
) -> List[CodeItemLike]:
    preexisting_items = (
        get_globbed_code_items(preexisting_items, root) if preexisting_items else []
    )
    res = []
    seen_paths = {item.path for item in preexisting_items}

    def add_item(entry: CodeItemLike):
        if entry.path in seen_paths:
            return
        seen_paths.add(entry.path)
        res.append(entry)

    for entry in items:
        if '*' in str(entry.path):
            for file in sorted(root.glob(str(entry.path))):
                relative_file = file.relative_to(root)
                if (
                    entry.language is None
                    and get_language_by_extension_or_nil(relative_file.suffix[1:])
                    is None
                ):
                    # Cannot infer valid language for this globbed item, skip it.
                    continue
                add_item(entry.model_copy(update={'path': relative_file}, deep=True))
        else:
            add_item(entry)
    return res


@functools.cache
def get_solutions(root: pathlib.Path = pathlib.Path()) -> List[Solution]:
    package = find_problem_package_or_die(root)
    return get_globbed_code_items(package.solutions, root)


@functools.cache
def get_main_solution(root: pathlib.Path = pathlib.Path()) -> Optional[Solution]:
    for solution in get_solutions(root):
        if solution.outcome == ExpectedOutcome.ACCEPTED:
            return solution
    return None


@functools.cache
def get_solution(name: str, root: pathlib.Path = pathlib.Path()) -> Solution:
    for solution in get_solutions(root):
        if str(solution.path) == name:
            return solution
    console.console.print(f'[error]Solution [item]{name}[/item] not found[/error]')
    raise typer.Exit(1)


@functools.cache
def get_solution_or_nil(
    name: str, root: pathlib.Path = pathlib.Path()
) -> Optional[Solution]:
    for solution in get_solutions(root):
        if str(solution.path) == name:
            return solution
    return None


def get_solution_or_adhoc(
    path: pathlib.Path, root: pathlib.Path = pathlib.Path()
) -> Solution:
    """The solution at `path`: the listed one, or an ad-hoc one expecting ANY.

    How `rbx run` and `rbx compile` treat a path the package does not list, so
    both build it the same way -- linked with the grader, in a grader problem.
    """
    solution = get_solution_or_nil(str(path), root)
    if solution is not None:
        return solution
    return Solution(path=path, outcome=ExpectedOutcome.ANY)


def get_listed_non_solution_paths(
    root: pathlib.Path = pathlib.Path(),
) -> Set[pathlib.Path]:
    """Every code path the package lists in a role other than a solution."""
    pkg = find_problem_package_or_die(root)
    items: List[CodeItem] = list(pkg.generators) + list(pkg.extraValidators)
    items += list(pkg.outputValidators)
    for item in (
        pkg.checker,
        pkg.checker.fallback_to if pkg.checker is not None else None,
        pkg.interactor,
        pkg.grader,
        pkg.validator,
        pkg.visualizer,
        pkg.solutionVisualizer,
    ):
        if item is not None:
            items.append(item)
    for group in pkg.testcases:
        if group.validator is not None:
            items.append(group.validator)
        for subgroup in [group, *group.subgroups]:
            items += list(subgroup.extraValidators) + list(subgroup.outputValidators)
            for item in (subgroup.visualizer, subgroup.solutionVisualizer):
                if item is not None:
                    items.append(item)
    return {item.path for item in get_globbed_code_items(items, root)}


@functools.cache
def get_stress(name: str, root: pathlib.Path = pathlib.Path()) -> Stress:
    pkg = find_problem_package_or_die(root)
    for stress in pkg.stresses:
        if stress.name == name:
            return stress
    console.console.print(f'[error]Stress [item]{name}[/item] not found[/error]')
    raise typer.Exit(1)


@functools.cache
def get_testgroup(name: str, root: pathlib.Path = pathlib.Path()) -> TestcaseGroup:
    pkg = find_problem_package_or_die(root)
    for testgroup in pkg.testcases:
        if testgroup.name == name:
            return testgroup
    console.console.print(f'[error]Test group [item]{name}[/item] not found[/error]')
    raise typer.Exit(1)


@functools.cache
def get_test_groups_by_name(
    root: pathlib.Path = pathlib.Path(),
) -> Dict[str, TestcaseSubgroup]:
    pkg = find_problem_package_or_die(root)
    res = {}

    for testgroup in pkg.testcases:
        res[testgroup.name] = testgroup
        for subgroup in testgroup.subgroups:
            res[f'{testgroup.name}.{subgroup.name}'] = subgroup

    return res


@functools.cache
def get_expanded_vars_for_group(
    group_name: Optional[str], root: pathlib.Path = pathlib.Path()
) -> Vars:
    """Package vars with the named group's overrides applied, cached per group.

    Expansion re-evaluates every interpolated var, so it is too costly to redo
    once per validated testcase; there is at most one distinct result per group.
    The returned dict is shared between callers and must not be mutated.
    """
    return find_problem_package_or_die(root).expanded_vars_for_group(group_name)


def get_statement_or_nil(
    name: str, root: pathlib.Path = pathlib.Path()
) -> Optional[Statement]:
    pkg = find_problem_package_or_die(root)
    for statement in pkg.expanded_statements:
        if statement.name == name:
            return statement
    return None


def get_statement_chunks_folder(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    dir = get_statements_build_path(root) / '.chunks'
    dir.mkdir(parents=True, exist_ok=True)
    return dir


def get_relative_source_path(code: CodeItem) -> pathlib.Path:
    """Package-relative path where ``code.path`` is mirrored inside the sandbox.

    Falls back to the bare basename for paths outside the package root (e.g.
    remote/temporary files), which preserves the legacy flat placement.
    """
    try:
        return utils.relcwd(code.path)
    except ValueError:
        return pathlib.Path(code.path.name)


# Return each declared file and to where it should be moved inside the sandbox.
# ``src`` and ``dest`` are the same package-relative path: the package directory
# structure is mirrored, and ``cwd`` is the package root.
def _get_declared_files(
    code: CodeItem, declared: Optional[List[str]], label: str
) -> List[Tuple[pathlib.Path, pathlib.Path]]:
    package_root = utils.abspath(pathlib.Path())

    res = []
    for entry in declared or []:
        entry_path = utils.abspath(pathlib.Path(entry))
        if not entry_path.is_file():
            console.console.print(
                f'[error]{label} [item]{entry}[/item] for '
                f'code {code.href()} does not exist.[/error]',
            )
            raise typer.Exit(1)
        if not entry_path.is_relative_to(package_root):
            console.console.print(
                f'[error]{label} [item]{entry}[/item] for '
                f'code {code.href()} is not under the package directory.[/error]',
            )
            raise typer.Exit(1)

        rel = entry_path.relative_to(package_root)
        res.append((rel, rel))
    return res


def get_compilation_files(code: CodeItem) -> List[Tuple[pathlib.Path, pathlib.Path]]:
    return _get_declared_files(code, code.compilationFiles, 'Compilation file')


def get_execution_files(code: CodeItem) -> List[Tuple[pathlib.Path, pathlib.Path]]:
    return _get_declared_files(code, code.executionFiles, 'Execution file')


@functools.cache
def get_shared_dir(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    shared_dir = get_problem_cache_dir(root) / '.shared'
    shared_dir.mkdir(parents=True, exist_ok=True)
    return shared_dir


@functools.cache
def get_empty_sentinel_path(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    path = get_shared_dir(root) / '.empty'
    path.write_text('')
    return path


@functools.cache
def get_merged_capture_path(root: pathlib.Path = pathlib.Path()) -> pathlib.Path:
    path = get_shared_dir(root) / '.merged_capture'
    path.write_text('')
    return path


@functools.cache
def is_cache_valid(root: pathlib.Path = pathlib.Path()):
    cache_dir = get_problem_cache_path(root)
    return global_package.is_cache_valid(cache_dir)


def clear_package_cache():
    pkgs = [sys.modules[__name__]]

    for pkg in pkgs:
        for fn in pkg.__dict__.values():
            if hasattr(fn, 'cache_clear'):
                fn.cache_clear()
