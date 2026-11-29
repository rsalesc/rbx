import collections
import contextlib
import dataclasses
import pathlib
import shutil
import tempfile
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Type

import typer

from rbx import console
from rbx.box import (
    environment,
    estimation_checksum,
    header,
    limits_info,
    naming,
    package,
    tempdirs,
)
from rbx.box.contest import contest_package
from rbx.box.contest.schema import ContestProblem, ContestStatement
from rbx.box.formatting import href
from rbx.box.generation_schema import GenerationTestcaseEntry
from rbx.box.schema import CodeItem, Package, ScoreType, TaskType, Testcase
from rbx.box.statements.build_statements import (
    execute_build_on_statements,
)
from rbx.box.statements.schema import (
    ConversionStep,
    Statement,
    StatementType,
)
from rbx.box.testcase_extractors import (
    extract_generation_testcases_from_groups,
    find_built_testcases,
)


@dataclasses.dataclass
class BuiltStatement:
    statement: Statement
    path: pathlib.Path
    output_type: StatementType


@dataclasses.dataclass
class BuiltContestStatement:
    statement: ContestStatement
    path: pathlib.Path
    output_type: StatementType


@dataclasses.dataclass
class BuiltProblemPackage:
    path: pathlib.Path
    package: Package
    problem: ContestProblem


class BasePackager(ABC):
    testcase_entries: List[GenerationTestcaseEntry]

    def __init__(self, testcase_entries: List[GenerationTestcaseEntry]):
        self.testcase_entries = testcase_entries

    @classmethod
    @abstractmethod
    def name(cls) -> str:
        pass

    @classmethod
    def task_types(cls) -> List[TaskType]:
        return [TaskType.BATCH]

    @classmethod
    def supports_graders(cls) -> bool:
        """Whether the judge can compile solutions together with a grader."""
        return False

    @classmethod
    def supports_fanout(cls, **packager_kwargs) -> bool:
        """Whether the judge can run several contestant processes against one
        interactor (`interactor.processes`).

        `packager_kwargs` are what the packager is built with, since a packager
        may only support it in some modes (Polygon, with `--cms`).
        """
        return False

    @classmethod
    def supports_points(cls) -> bool:
        """Whether the judge scores a problem by points (`scoring: points`).

        A judge that does not is also assumed not to read a checker's `quitp`.
        """
        return False

    @classmethod
    def check_before_build(cls, pkg: Package) -> None:
        """Refuse what this judge cannot run, before anything is built.

        Raise `typer.Exit` to refuse. The default refuses nothing.
        """
        return None

    # The contestant archive (`attachments` in problem.rbx.yml), set by
    # `run_packager` before `package()` runs; None when the problem has none.
    attachments_path: Optional[pathlib.Path] = None

    def languages(self):
        """The statement languages, in declaration order."""
        pkg = package.find_problem_package_or_die()
        return list(dict.fromkeys(st.language for st in pkg.expanded_statements))

    @classmethod
    def package_basename(cls):
        """`[<letter>-]<name>`: what this package is called.

        The variant prefix is commented out below for now, so two variants of
        the same problem share a basename again. When it is back, the name is
        `[<variant>-][<letter>-]<name>`: a contest variant is a *different
        contest* that happens to share problem directories with its siblings, so
        its id belongs in the name -- without it whatever consumes the basename
        -- an artifact on disk, a remote problem id -- has one variant overwrite
        the other.

        A classmethod because `rbx package moj --upload` resolves the remote
        problem id from this *before* the build, and so before there is an
        instance. It never used `self`.
        """
        pkg = package.find_problem_package_or_die()
        shortname = naming.get_problem_shortname_or_require()
        basename = f'{shortname}-{pkg.name}' if shortname is not None else pkg.name
        # Variant prefix temporarily disabled -- see #798.
        # variant_id = naming.get_selected_contest_variant_id()
        # if variant_id is None:
        #     return basename
        # return f'{variant_id}-{basename}'
        return basename

    def statement_types(self) -> List[StatementType]:
        return [StatementType.PDF]

    def statement_export_params(self) -> List[ConversionStep]:
        """Packager-forced statement conversion toggles applied at export time
        (design §2 decision 6: externalize/demacro are not user schema).

        Returning the externalize+demacro steps is how a packager declares "I
        consume statement *blocks*, not a PDF": the forced build is what writes
        the ``blocks.sub.yml`` / ``macros.json`` / externalized TikZ PDFs that
        ``rbx.box.statements.export.build_statement_bundle`` reads. A packager
        that ships a PDF wants the default, which is none.
        """
        return []

    @abstractmethod
    async def package(
        self,
        build_path: pathlib.Path,
        into_path: pathlib.Path,
        built_statements: List[BuiltStatement],
    ) -> pathlib.Path:
        pass

    def get_built_testcase_entries(self) -> List[GenerationTestcaseEntry]:
        return find_built_testcases(self.testcase_entries)

    # Helper methods.
    def get_built_testcases_per_group(
        self,
    ) -> Dict[str, List[Testcase]]:
        entries = self.get_built_testcase_entries()
        res = collections.defaultdict(list)
        for entry in entries:
            res[entry.group_entry.group].append(entry.metadata.copied_to)
        return dict(res)

    def get_flattened_built_testcases(self) -> List[Testcase]:
        entries = self.get_built_testcase_entries()
        return [entry.metadata.copied_to for entry in entries]

    def get_statement_for_language_or_null(self, lang: str) -> Optional[Statement]:
        pkg = package.find_problem_package_or_die()
        for statement in pkg.expanded_statements:
            if statement.language == lang:
                return statement
        return None

    def get_statement_for_language_or_die(self, lang: str) -> Statement:
        statement = self.get_statement_for_language_or_null(lang)
        if statement is None:
            raise ValueError(f'No statement for language {lang} found.')
        return statement


class BaseContestPackager(ABC):
    @classmethod
    @abstractmethod
    def name(cls) -> str:
        pass

    @abstractmethod
    def package(
        self,
        built_packages: List[BuiltProblemPackage],
        build_path: pathlib.Path,
        into_path: pathlib.Path,
        built_statements: List[BuiltContestStatement],
    ) -> pathlib.Path:
        pass

    def check_contest(self) -> None:
        """Refuse a contest this packager cannot package.

        Runs before any problem is built, so a refusal costs nothing. Raise
        `typer.Exit` after saying why.
        """
        return

    def languages(self):
        """The contest statement languages, in declaration order."""
        pkg = contest_package.find_contest_package_or_die()
        return list(dict.fromkeys(st.language for st in pkg.expanded_statements))

    def statement_types(self) -> List[StatementType]:
        return [StatementType.PDF]

    def get_statement_for_language(self, lang: str) -> ContestStatement:
        contest = contest_package.find_contest_package_or_die()
        for statement in contest.expanded_statements:
            if statement.language == lang:
                return statement
        raise ValueError(f'No contest statement for language {lang} found.')


class ContestZipper(BaseContestPackager):
    def __init__(
        self, filename: str, zip_inner: bool = False, prefer_shortname: bool = True
    ):
        super().__init__()
        self.zip_inner = zip_inner
        self.filename = filename
        self.prefer_shortname = prefer_shortname

    def package(
        self,
        built_packages: List[BuiltProblemPackage],
        build_path: pathlib.Path,
        into_path: pathlib.Path,
        built_statements: List[BuiltContestStatement],
    ) -> pathlib.Path:
        for built_package in built_packages:
            if self.prefer_shortname:
                pkg_path = into_path / 'problems' / built_package.problem.short_name
            else:
                pkg_path = into_path / 'problems' / built_package.package.name

            if self.zip_inner:
                pkg_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(built_package.path, pkg_path.with_suffix('.zip'))
            else:
                pkg_path.mkdir(parents=True, exist_ok=True)
                shutil.unpack_archive(built_package.path, pkg_path, format='zip')

        # Zip all.
        shutil.make_archive(str(build_path / self.filename), 'zip', into_path)

        return build_path / pathlib.Path(self.filename).with_suffix('.zip')


def mentions_points(code: CodeItem) -> bool:
    """Whether a checker or interactor source awards partial points.

    Checked on the source as written: testlib itself declares `quitp` and
    `_points`, so any amalgamated or flattened copy would always match.
    """
    if not code.path.is_file():
        return False
    source = code.path.read_text(encoding='utf-8', errors='replace')
    return 'quitp' in source or '_points' in source


def _sources_awarding_points(pkg: Package) -> List[CodeItem]:
    sources: List[CodeItem] = [package.get_checker_or_builtin()]
    if pkg.is_communication and pkg.interactor is not None:
        sources.append(pkg.interactor)
    return [code for code in sources if mentions_points(code)]


def check_points_support(packager_cls: Type[BasePackager], pkg: Package) -> None:
    """Refuse a points problem on a judge without points, and warn about a
    `quitp` checker or interactor there."""
    if packager_cls.supports_points():
        return
    if pkg.score_type == ScoreType.POINTS:
        console.console.print(
            f'[error]Packager [item]{packager_cls.name()}[/item] does not support '
            'problems scored by points ([item]scoring: points[/item]): it judges '
            'a problem all or nothing, so the groups and their scores would be '
            'lost. Points problems can be packaged for Polygon, MOJ and CMS '
            '([item]rbx package polygon --cms[/item]).[/error]'
        )
        raise typer.Exit(1)
    for code in _sources_awarding_points(pkg):
        console.console.print(
            f'[warning]{code.href()} awards partial points with '
            f'[item]quitp[/item], which [item]{packager_cls.name()}[/item] does '
            'not read: a test it scores that way becomes a judging error there, '
            'not a wrong answer.[/warning]'
        )


async def run_packager(
    packager_cls: Type[BasePackager],
    verification: environment.VerificationParam,
    samples_only: bool = False,
    skip_packaging: bool = False,
    into_dir: Optional[pathlib.Path] = None,
    **kwargs,
) -> Optional[pathlib.Path]:
    from rbx.box import builder

    header.generate_header()
    built_groups = set(['samples']) if samples_only else None

    # Before the build: a judge without graders cannot run this problem at all.
    if (
        package.find_problem_package_or_die().grader is not None
        and not packager_cls.supports_graders()
    ):
        console.console.print(
            f'[error]Packager [item]{packager_cls.name()}[/item] does not support '
            'problems with a grader. Graders can be packaged for Polygon and CMS '
            '([item]rbx package polygon --cms[/item]).[/error]'
        )
        raise typer.Exit(1)

    # Also before the build: only CMS runs several processes against one interactor.
    if package.find_problem_package_or_die().is_fanout and not (
        packager_cls.supports_fanout(**kwargs)
    ):
        console.console.print(
            f'[error]Packager [item]{packager_cls.name()}[/item] does not support '
            'problems whose interactor talks to several processes '
            '([item]interactor.processes[/item]). They can be packaged for CMS '
            '([item]rbx package polygon --cms[/item]).[/error]'
        )
        raise typer.Exit(1)

    # Also before the build: a judge without points would drop the scoring.
    check_points_support(packager_cls, package.find_problem_package_or_die())
    packager_cls.check_before_build(package.find_problem_package_or_die())

    if limits_info.get_saved_limits_profile(packager_cls.name()) is not None:
        console.console.print(
            f'[warning]Using saved limits profile for [item]{packager_cls.name()}[/item].[/warning]'
        )

    with limits_info.use_profile(packager_cls.name()):
        if not await builder.verify(verification=verification, groups=built_groups):
            console.console.print(
                '[error]Build or verification failed, check the report.[/error]'
            )
            raise typer.Exit(1)

    # After the build, not before: the heavy half of the checksum reads the
    # testset manifest, and only the build that just ran leaves one describing
    # the tests actually about to be packaged. Checking beforehand would compare
    # the saved limit against whatever some earlier build happened to leave in
    # `build/`.
    #
    # `--samples-only` restricts the build to one group, which the checksum
    # detects and answers at its light level -- the solution sources still get
    # checksummed, the tests do not.
    estimation_checksum.warn_if_stale(packager_cls.name())

    testcase_entries = await extract_generation_testcases_from_groups(built_groups)
    pkg = package.find_problem_package_or_die()

    if pkg.type not in packager_cls.task_types():
        console.console.print(
            f'[error]Packager [item]{packager_cls.name()}[/item] does not support task type [item]{pkg.type}[/item].[/error]'
        )
        raise typer.Exit(1)

    packager = packager_cls(testcase_entries=testcase_entries, **kwargs)

    statement_types = packager.statement_types()
    built_statements = []

    with limits_info.use_profile(packager_cls.name()):
        for statement_type in statement_types:
            tracked_statements: List[Statement] = []
            languages = packager.languages()
            for language in languages:
                tracked_statements.append(
                    packager.get_statement_for_language_or_die(language)
                )

            built_paths = await execute_build_on_statements(
                tracked_statements,
                verification,
                output=statement_type,
                extra_mergeable_params=packager.statement_export_params(),
                # Skip building samples since they were already
                # built by the packager.
                skip_building=True,
            )
            built_statements.extend(
                [
                    BuiltStatement(statement, statement_path, statement_type)
                    for statement, statement_path in zip(
                        tracked_statements, built_paths, strict=True
                    )
                ]
            )

    if skip_packaging:
        return None

    from rbx.box import attachments

    packager.attachments_path = await attachments.build()

    console.console.print(f'Packaging problem for [item]{packager.name()}[/item]...')
    with contextlib.ExitStack() as stack:
        # `into_dir` lets a caller keep the built *tree*, not just the archive:
        # `moj upload` uploads the directory, and the zip beside it cannot stand
        # in for the tree because unzipping drops the 0o755 bits the judge's
        # per-language scripts need.
        if into_dir is None:
            into_dir = pathlib.Path(
                stack.enter_context(
                    tempfile.TemporaryDirectory(dir=tempdirs.problem_tmp())
                )
            )
        stack.enter_context(limits_info.use_profile(packager_cls.name()))
        result_path = await packager.package(
            package.get_build_path(), into_dir, built_statements
        )

    console.console.print(
        f'[success]Problem packaged for [item]{packager.name()}[/item]![/success]'
    )
    from rbx.utils import format_size

    package_size = result_path.stat().st_size
    console.console.print(
        f'Package was saved at {href(result_path)} ([item]{format_size(package_size)}[/item])'
    )
    return result_path
