import pathlib
import re
import shutil
from typing import Dict, List, Optional, Tuple

import typer

from rbx import console, utils
from rbx.box import cd, environment, lang, presets
from rbx.box.packaging.importer import BaseImporter
from rbx.box.packaging.polygon.xml_schema import (
    File,
    Problem,
    Statement,
    Test,
    Testset,
)
from rbx.box.schema import (
    CodeItem,
    ExpectedOutcome,
    Generator,
    GeneratorScript,
    Interactor,
    Package,
    Solution,
    TaskType,
    TestcaseGroup,
)
from rbx.box.statements.schema import Statement as BoxStatement
from rbx.box.statements.schema import StatementType

_MAX_NAME_LENGTH = 32


def _package_name(short_name: str) -> str:
    """The Polygon short name, fit to rbx's name rules: Polygon allows longer
    ones (`icpc-brazil-first-phase-m-microondas`) than rbx's 32 characters."""
    name = re.sub(r'[^a-zA-Z0-9\-_]', '-', short_name)
    name = name.lstrip('-_')[:_MAX_NAME_LENGTH].rstrip('-_')
    if len(name) < 3:
        name = 'problem'
    if name != short_name:
        console.console.print(
            f'[warning]Polygon name [item]{short_name}[/item] is not a valid rbx '
            f'problem name; importing it as [item]{name}[/item].[/warning]'
        )
    return name


def _get_main_testset(problem: Problem) -> Testset:
    for testset in problem.judging.testsets:
        if testset.name == 'tests':
            return testset
    console.console.print(
        '[error][item]tests[/item] testset not found[/error]',
    )
    raise typer.Exit(1)


def _input_path(testset: Testset, index: int) -> pathlib.Path:
    return pathlib.Path(testset.inputPattern % index)


def _answer_path(testset: Testset, index: int) -> pathlib.Path:
    assert testset.answerPattern is not None
    return pathlib.Path(testset.answerPattern % index)


def _find_executable_source(problem: Problem, name: str) -> Optional[File]:
    """The source of the executable a generator command names (`gen` in `gen 1 2`)."""
    for executable in problem.executables:
        if pathlib.PurePosixPath(executable.source.path).stem == name:
            return executable.source
    return None


def _copy_generator(
    problem: Problem, name: str, pkg_path: pathlib.Path, into_path: pathlib.Path
) -> Generator:
    source = _find_executable_source(problem, name)
    if source is None:
        console.console.print(
            f'[error]Generator [item]{name}[/item] is called by a test but is not '
            'among the package executables.[/error]'
        )
        raise typer.Exit(1)
    # At the root, beside the headers `_copy_headers` puts there: a Polygon
    # generator includes them as siblings (`#include "testlib.h"`), as every
    # source does in Polygon's flat `files/`.
    dest = pathlib.Path(pathlib.PurePosixPath(source.path).name)
    shutil.copy(pkg_path / source.path, into_path / dest)
    return Generator(name=name, path=dest)


def _populate_tests(
    problem: Problem,
    testset: Testset,
    pkg: Package,
    pkg_path: pathlib.Path,
    into_path: pathlib.Path,
):
    """Import the testset as two groups, `samples` and `tests`, in Polygon order.

    A full (linux/windows) package carries every test, and each one is copied
    with its answer. A standard package -- what Polygon builds by default --
    carries only the manual ones: a generated test it lacks is rebuilt from its
    `cmd` instead, which turns its group into a generator script (`@copy` for the
    tests the package has, a call to the imported generator for the rest), so the
    order is kept either way.
    """
    if not testset.answerPattern:
        console.console.print(
            '[error][item]answer pattern[/item] not found for testset[/error]',
        )
        raise typer.Exit(1)

    tests_per_group: Dict[str, List[Tuple[int, Test]]] = {'samples': [], 'tests': []}
    for d, test in enumerate(testset.tests):
        group = 'samples' if test.sample else 'tests'
        tests_per_group[group].append((d + 1, test))

    # Wide enough that `testcaseGlob`'s lexicographic order is Polygon's order.
    width = max(3, len(str(len(testset.tests))))
    generators: Dict[str, Generator] = {}
    pkg.testcases = []
    for group, tests in tests_per_group.items():
        if not tests:
            continue
        group_dir = pathlib.Path('tests') / group
        script_lines = []
        all_present = True
        for i, test in tests:
            input_path = pkg_path / _input_path(testset, i)
            if input_path.is_file():
                dest_name = f'{i:0{width}d}.in'
                dest_input_path = into_path / group_dir / dest_name
                dest_input_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(input_path, dest_input_path)
                answer_path = pkg_path / _answer_path(testset, i)
                if answer_path.is_file():
                    shutil.copy(answer_path, dest_input_path.with_suffix('.ans'))
                script_lines.append(f'@copy {(group_dir / dest_name).as_posix()}')
                continue

            all_present = False
            if test.method != 'generated' or not test.cmd:
                console.console.print(
                    f'[error]Test [item]#{i}[/item] is missing from the package '
                    f'([item]{_input_path(testset, i)}[/item]) and has no generator '
                    'command to rebuild it from.[/error]'
                )
                raise typer.Exit(1)
            if test.from_file is not None:
                # rbx calls a generator for its stdout, while this one writes
                # several files: rebuilt from `cmd`, the test would be wrong.
                console.console.print(
                    f'[error]Test [item]#{i}[/item] comes from file '
                    f'[item]{test.from_file}[/item] of the multi-file generator '
                    f'[item]{test.cmd}[/item], which rbx cannot rebuild. Import a '
                    'full (linux or windows) Polygon package instead, which '
                    'carries every test.[/error]'
                )
                raise typer.Exit(1)
            name = test.cmd.split()[0]
            if name not in generators:
                generators[name] = _copy_generator(problem, name, pkg_path, into_path)
            script_lines.append(test.cmd.strip())

        if all_present:
            pkg.testcases.append(
                TestcaseGroup(name=group, testcaseGlob=f'{group_dir.as_posix()}/*.in')
            )
            continue

        script_path = pathlib.Path('tests') / f'{group}.txt'
        (into_path / script_path).parent.mkdir(parents=True, exist_ok=True)
        (into_path / script_path).write_text('\n'.join(script_lines) + '\n')
        pkg.testcases.append(
            TestcaseGroup(name=group, generatorScript=GeneratorScript(path=script_path))
        )

    pkg.generators = list(generators.values())


def _populate_titles(problem: Problem, pkg: Package):
    titles = {}
    for name in problem.names:
        iso639_code = _language_code(name.language)
        if iso639_code is not None:
            titles[iso639_code] = name.value
    pkg.titles = titles


# Polygon's statement sections, in the order rbx's templates lay out the blocks
# of the same names.
_STATEMENT_SECTIONS = [
    ('legend', 'legend.tex'),
    ('input', 'input.tex'),
    ('output', 'output.tex'),
    ('interaction', 'interaction.tex'),
    ('scoring', 'scoring.tex'),
    ('notes', 'notes.tex'),
]

# What a statement can cite with `\includegraphics`. Anything else in a sections
# directory -- a setter's `.sty`, a `.ftl` -- stays out: the statement is
# rendered with rbx's template, whose own files it would collide with.
_FIGURE_SUFFIXES = {
    '.png',
    '.jpg',
    '.jpeg',
    '.gif',
    '.bmp',
    '.svg',
    '.pdf',
    '.eps',
    '.webp',
}


def _language_code(language: str) -> Optional[str]:
    """The ISO 639-1 code of a Polygon language name (`english` -> `en`)."""
    try:
        return lang.lang_to_code(language)
    except Exception:
        console.console.print(
            f'[warning]Polygon language [item]{language}[/item] has no ISO 639-1 '
            'code; skipping what the package has in it.[/warning]'
        )
        return None


def _read_section(path: pathlib.Path, charset: str) -> Optional[str]:
    try:
        return path.read_text(encoding=charset)
    except (LookupError, UnicodeDecodeError):
        return None


def _import_tex_statement(
    statement: Statement, pkg_path: pathlib.Path, into_path: pathlib.Path
) -> Optional[BoxStatement]:
    """Rebuild a Polygon statement as rbxTeX, one block per section, with its
    figures beside it. None when the package has no sections for it, or when
    they cannot be decoded with the charset it declares."""
    sections_dir = pkg_path / 'statement-sections' / statement.language
    iso639_code = _language_code(statement.language)
    if not sections_dir.is_dir() or iso639_code is None:
        return None

    charset = statement.charset or 'utf-8'
    blocks = []
    for block, file in _STATEMENT_SECTIONS:
        section_path = sections_dir / file
        if not section_path.is_file():
            continue
        content = _read_section(section_path, charset)
        if content is None:
            console.console.print(
                f'[warning]Cannot read [item]{section_path.relative_to(pkg_path)}'
                f'[/item] as [item]{charset}[/item]; falling back to the '
                f'[item]{statement.language}[/item] PDF statement, if any.[/warning]'
            )
            return None
        content = content.strip()
        if not content:
            continue
        # Raw: rbxTeX is a Jinja template whose line statements start with `%-`
        # and comments with `\#{`, both plain LaTeX in a Polygon section (a
        # `%-----` banner would fail the build, a `\#{x}` would vanish).
        blocks.append(
            f'%- block {block}\n\\BLOCK{{raw}}\n{content}\n\\BLOCK{{endraw}}\n'
            '%- endblock\n'
        )

    statement_dir = pathlib.Path('statement') / iso639_code
    (into_path / statement_dir).mkdir(parents=True, exist_ok=True)
    for asset in sorted(sections_dir.rglob('*')):
        if not asset.is_file() or asset.suffix.lower() not in _FIGURE_SUFFIXES:
            continue
        dest = into_path / statement_dir / asset.relative_to(sections_dir)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(asset, dest)

    statement_path = statement_dir / 'statement.rbx.tex'
    (into_path / statement_path).write_text('\n'.join(blocks))
    return BoxStatement(
        language=iso639_code, file=statement_path, type=StatementType.rbxTeX
    )


def _import_pdf_statement(
    statement: Statement, pkg_path: pathlib.Path, into_path: pathlib.Path
) -> Optional[BoxStatement]:
    iso639_code = _language_code(statement.language)
    if iso639_code is None:
        return None
    statement_path = pathlib.Path('statement') / iso639_code / 'statement.pdf'
    (into_path / statement_path).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(pkg_path / statement.path, into_path / statement_path)
    return BoxStatement(
        language=iso639_code, file=statement_path, type=StatementType.PDF
    )


def _populate_statements(
    problem: Problem,
    pkg: Package,
    pkg_path: pathlib.Path,
    into_path: pathlib.Path,
    main_language: Optional[str] = None,
):
    """One statement per Polygon language: its TeX sections as rbxTeX when the
    package has them, which every packager can render, else its PDF."""
    languages: List[str] = []
    tex_per_language: Dict[str, Statement] = {}
    pdf_per_language: Dict[str, Statement] = {}
    for statement in problem.statements:
        if statement.language not in languages:
            languages.append(statement.language)
        if statement.type == 'application/x-tex':
            tex_per_language.setdefault(statement.language, statement)
        if statement.type == 'application/pdf':
            pdf_per_language.setdefault(statement.language, statement)

    name_per_language = {name.language: name for name in problem.names}
    pkg_statements: List[BoxStatement] = []
    found_main = False
    for language in languages:
        pkg_statement = None
        if language in tex_per_language:
            pkg_statement = _import_tex_statement(
                tex_per_language[language], pkg_path, into_path
            )
        if pkg_statement is None and language in pdf_per_language:
            pkg_statement = _import_pdf_statement(
                pdf_per_language[language], pkg_path, into_path
            )
        if pkg_statement is None:
            continue

        if main_language is not None:
            is_main = main_language == pkg_statement.language
        else:
            name = name_per_language.get(language)
            is_main = name is not None and name.main
        if is_main and not found_main:
            # The first statement is the main one.
            pkg_statements.insert(0, pkg_statement)
            found_main = True
            continue

        pkg_statements.append(pkg_statement)

    pkg.statements = pkg_statements

    if main_language is not None and not found_main:
        console.console.print(
            f'[error]Main statement of language [item]{main_language}[/item] not found.[/error]',
        )
        console.console.print(
            'If you want no statement in your imported package, '
            'leave the [item]--main-language[/item] flag unset.'
        )
        raise typer.Exit(1)

    if not pkg_statements:
        console.console.print(
            '[warning]Imported problem has no statements. Continuing without a statement.[/warning]',
        )


# The reverse of the Polygon packager's tags. rbx has no presentation error
# (testlib's `_pe` is a wrong answer there), and `failed` is Polygon's runtime
# error.
_SOLUTION_OUTCOMES = {
    'main': ExpectedOutcome.ACCEPTED,
    'accepted': ExpectedOutcome.ACCEPTED,
    'rejected': ExpectedOutcome.INCORRECT,
    'wrong-answer': ExpectedOutcome.WRONG_ANSWER,
    'presentation-error': ExpectedOutcome.WRONG_ANSWER,
    'time-limit-exceeded': ExpectedOutcome.TIME_LIMIT_EXCEEDED,
    'time-limit-exceeded-or-accepted': ExpectedOutcome.ACCEPTED_OR_TLE,
    'time-limit-exceeded-or-memory-limit-exceeded': ExpectedOutcome.TLE_OR_MLE,
    'memory-limit-exceeded': ExpectedOutcome.MEMORY_LIMIT_EXCEEDED,
    'failed': ExpectedOutcome.RUNTIME_ERROR,
}


def _populate_solutions(
    problem: Problem, pkg: Package, pkg_path: pathlib.Path, into_path: pathlib.Path
):
    """Copy every solution into `sols/`, the main one first, since rbx takes the
    first accepted solution as the main one."""
    solutions: List[Solution] = []
    for polygon_solution in sorted(problem.solutions, key=lambda s: s.tag != 'main'):
        source_path = pkg_path / polygon_solution.source.path
        dest = pathlib.Path('sols') / source_path.name
        (into_path / dest).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source_path, into_path / dest)
        solutions.append(
            Solution(path=dest, outcome=_SOLUTION_OUTCOMES[polygon_solution.tag])
        )
    pkg.solutions = solutions


def _clear_environment_caches():
    for module in (presets, environment):
        for fn in vars(module).values():
            if hasattr(fn, 'cache_clear'):
                fn.cache_clear()


def _drop_unsupported_solutions(pkg: Package, into_path: pathlib.Path):
    """Drop the solutions in a language the environment does not declare
    (Polygon's C#, Pascal, ...): every packager has to compile or file each
    solution it ships, and refuses one it has no language for.

    Resolved from inside the imported package, so against the environment it
    will be built with, and with that resolution cleared again on the way out.
    """
    with cd.new_package_cd(into_path):
        _clear_environment_caches()
        try:
            kept: List[Solution] = []
            for solution in pkg.solutions:
                extension = solution.path.suffix.removeprefix('.')
                if environment.get_language_by_extension_or_nil(extension) is None:
                    console.console.print(
                        f'[warning]Skipping solution [item]{solution.path.name}[/item]: '
                        f'no language in the environment handles [item].{extension}[/item] '
                        'files.[/warning]'
                    )
                    (into_path / solution.path).unlink()
                    continue
                kept.append(solution)
            pkg.solutions = kept
        finally:
            _clear_environment_caches()


def _is_cpp_source(source: File) -> bool:
    if source.type is None:
        return False
    return 'cpp' in source.type


def _copy_checker(
    problem: Problem, pkg: Package, pkg_path: pathlib.Path, into_path: pathlib.Path
):
    if problem.checker is None:
        return
    if problem.checker.type != 'testlib' or not _is_cpp_source(problem.checker.source):
        console.console.print(
            f'[error][item]checker type[/item] not supported: [item]{problem.checker.type}[/item][/error]',
        )
        raise typer.Exit(1)
    shutil.copy(pkg_path / problem.checker.source.path, into_path / 'checker.cpp')

    pkg.checker = CodeItem(
        path=pathlib.Path('checker.cpp'),
    )


def _refuse_graders(problem: Problem):
    """Refuse a problem with a grader -- a resource Polygon compiles together
    with every solution (`for-types`) -- up front: its solutions do not compile
    without it, and the import does not bring it over."""
    graders = [
        file.path
        for file in problem.files
        if file.for_types is not None
        and any(asset.name == 'solution' for asset in file.assets)
    ]
    if graders:
        console.console.print(
            f'[error]Problems with a grader ([item]{", ".join(graders)}[/item]) '
            'cannot be imported from Polygon yet.[/error]'
        )
        raise typer.Exit(1)


def _copy_interactor(
    problem: Problem, pkg: Package, pkg_path: pathlib.Path, into_path: pathlib.Path
):
    if problem.interactor is None:
        return
    if not _is_cpp_source(problem.interactor.source):
        console.console.print(
            f'[error]Only C++ interactor is supported, got [item]{problem.interactor.source.type}[/item][/error]',
        )
        raise typer.Exit(1)
    shutil.copy(pkg_path / problem.interactor.source.path, into_path / 'interactor.cpp')

    pkg.type = TaskType.COMMUNICATION
    pkg.interactor = Interactor(
        path=pathlib.Path('interactor.cpp'),
        legacy=True,
    )


def _copy_headers(
    problem: Problem, pkg: Package, pkg_path: pathlib.Path, into_path: pathlib.Path
):
    headers = []
    for file in problem.files:
        if file.type is None or not file.type.startswith('h.'):
            continue
        header_path = pkg_path / file.path
        dest_path = into_path / header_path.name
        if header_path.name == 'rbx.h':
            dest_path = into_path / 'rbx.override.h'
        shutil.copy(header_path, dest_path)
        headers.append(dest_path.name)

    if pkg.checker is not None:
        pkg.checker.compilationFiles = headers

    if pkg.interactor is not None:
        pkg.interactor.compilationFiles = headers


class PolygonImporter(BaseImporter):
    def __init__(self, main_language: Optional[str]):
        self.main_language = main_language

    @classmethod
    def name(cls) -> str:
        return 'polygon'

    async def import_package(self, pkg_path: pathlib.Path, into_path: pathlib.Path):
        problem_xml = pkg_path / 'problem.xml'
        if not problem_xml.exists():
            console.console.print(
                '[error][item]problem.xml[/item] not found[/error]',
            )
            raise typer.Exit(1)

        problem = Problem.from_xml(problem_xml.read_bytes())
        _refuse_graders(problem)
        testset = _get_main_testset(problem)

        if testset.timelimit is None:
            testset.timelimit = 1000

        if testset.memorylimit is None:
            testset.memorylimit = 256 * 1024 * 1024

        pkg = Package(
            name=_package_name(problem.short_name),
            timeLimit=testset.timelimit,
            memoryLimit=testset.memorylimit // (1024 * 1024),
            outputLimit=64 * 1024,
        )

        _populate_tests(problem, testset, pkg, pkg_path, into_path)
        _populate_titles(problem, pkg)
        _populate_statements(problem, pkg, pkg_path, into_path, self.main_language)
        _populate_solutions(problem, pkg, pkg_path, into_path)
        _drop_unsupported_solutions(pkg, into_path)
        _copy_checker(problem, pkg, pkg_path, into_path)
        _copy_interactor(problem, pkg, pkg_path, into_path)
        _copy_headers(problem, pkg, pkg_path, into_path)

        (into_path / 'problem.rbx.yml').write_text(
            utils.model_to_yaml(pkg, root=into_path)
        )
