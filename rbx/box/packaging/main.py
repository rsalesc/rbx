import pathlib
import tempfile
from typing import List, Optional

import syncer
import typer

from rbx import annotations, console
from rbx.box import environment, package, tempdirs
from rbx.box.naming import get_problem_name_with_contest_info
from rbx.box.packaging.packager import run_packager

app = typer.Typer(no_args_is_help=True, cls=annotations.AliasGroup)


@app.command('polygon', help='Build a package for Polygon.')
@package.within_problem
@syncer.sync
async def polygon(
    verification: environment.VerificationParam,
    upload: bool = typer.Option(
        False,
        '--upload',
        '-u',
        help='If set, will upload the package to Polygon.',
    ),
    language: Optional[str] = typer.Option(
        None,
        '--language',
        '-l',
        help='If set, will use the given language as the main language. '
        'Leave unset if your problem has no statements.',
        autocompletion=annotations._adapt('language'),  # noqa: SLF001
    ),
    upload_as_english: bool = typer.Option(
        False,
        '--upload-as-english',
        help='If set, will force the main statement to be uploaded in English.',
    ),
    upload_only: Optional[List[str]] = typer.Option(  # noqa: B008  # type: ignore
        None,
        '--upload-only',
        help='Only upload the following types of assets to Polygon.',
    ),
    dont_upload: Optional[List[str]] = typer.Option(  # noqa: B008  # type: ignore
        None,
        '--upload-skip',
        help='Skip uploading the following types of assets to Polygon.',
    ),
    upload_tests_raw: bool = typer.Option(
        False,
        '--upload-tests-raw',
        help=(
            'Upload built test inputs directly instead of relying on '
            'Polygon-side generators. Skips generator uploads and clears '
            'the test script. All test inputs must be < 1 MiB. Forces a '
            'full local build. Requires --upload.'
        ),
    ),
    validate_statement: bool = typer.Option(
        False,
        '--validate-statement',
        help='If set, will validate the statement for Polygon.',
    ),
    cms: bool = typer.Option(
        False,
        '--cms',
        help=(
            'If set, the package also carries what CMS (cms-dev) reads when '
            'importing it with its Polygon loader: group scoring, problem '
            'statements, a manager for interactive problems and, for contests, '
            'problem directories.'
        ),
    ),
):
    from rbx.box.packaging.cms import settings as cms_settings
    from rbx.box.packaging.cms import support as cms_support
    from rbx.box.packaging.polygon.packager import PolygonPackager

    if cms:
        cms_support.ensure_supported(package.find_problem_package_or_die())
        cms_support.warn_about_process_limit(package.find_problem_package_or_die())
        cms_settings.warn_for_polygon(cms_settings.resolve())

    if upload and package.find_problem_package_or_die().is_fanout:
        console.console.print(
            '[error]Polygon cannot judge problems whose interactor talks to '
            'several processes ([item]interactor.processes[/item]), so they '
            'cannot be uploaded. Package them for CMS with '
            '[item]rbx package polygon --cms[/item] instead.[/error]'
        )
        raise typer.Exit(1)

    if upload_tests_raw and not upload:
        raise typer.BadParameter(
            '--upload-tests-raw requires --upload.',
            param_hint='--upload-tests-raw',
        )

    # A grader problem's tests carry a hidden header Polygon's generators cannot
    # produce, so they are always uploaded as built -- which needs the full build.
    if upload and package.find_problem_package_or_die().grader is not None:
        upload_tests_raw = True

    should_build = (not upload and not validate_statement) or upload_tests_raw

    await run_packager(
        PolygonPackager,
        verification=verification,
        samples_only=not should_build,
        skip_packaging=not should_build,
        main_language=language,
        cms=cms,
        # A `--cms` zip ships the PDF, so it needs no statement blocks unless
        # this same run uploads or validates them.
        export_blocks=not cms or upload or validate_statement,
    )

    if validate_statement:
        from rbx.box.packaging.polygon.statement_block_utils import validate_statements

        validate_statements(main_language=language, upload_as_english=upload_as_english)

    if upload:
        from rbx.box.packaging.polygon.upload import upload_problem

        await upload_problem(
            name=get_problem_name_with_contest_info(),
            main_language=language,
            upload_as_english=upload_as_english,
            upload_only=set(upload_only or []),
            dont_upload=set(dont_upload or []),
            raw_tests=upload_tests_raw,
        )


@app.command('boca', help='Build a package for BOCA.')
@package.within_problem
@syncer.sync
async def boca(
    verification: environment.VerificationParam,
    upload: bool = typer.Option(
        False,
        '--upload',
        '-u',
        help='If set, will upload the package to BOCA.',
    ),
    language: Optional[str] = typer.Option(
        None,
        '--language',
        '-l',
        help='If set, will use the given language as the main language. '
        'Leave unset if you want to use the language of the topmost statement.',
        autocompletion=annotations._adapt('language'),  # noqa: SLF001
    ),
):
    from rbx.box.packaging.boca.packager import BocaPackager

    result_path = await run_packager(
        BocaPackager, verification=verification, language=language
    )
    if result_path is None:
        return

    if upload:
        from rbx.box.tooling.boca.scraper import get_boca_scraper

        uploader = get_boca_scraper()
        uploader.login_and_upload(result_path)


@app.command('domjudge', help='Build a package for DOMjudge.')
@package.within_problem
@syncer.sync
async def domjudge(
    verification: environment.VerificationParam,
    language: Optional[str] = typer.Option(
        None,
        '--language',
        '-l',
        help='If set, will use the given language as the main language. '
        'Leave unset if you want to use the language of the topmost statement.',
        autocompletion=annotations._adapt('language'),  # noqa: SLF001
    ),
):
    from rbx.box.packaging.domjudge.packager import DomjudgePackager

    await run_packager(DomjudgePackager, verification=verification, language=language)


@app.command('moj', help='Build a package for MOJ.')
@package.within_problem
@syncer.sync
async def moj(
    verification: environment.VerificationParam,
    upload: bool = typer.Option(
        False,
        '--upload',
        '-u',
        help='If set, will upload the package to MOJ.',
    ),
    language: Optional[str] = typer.Option(
        None,
        '--language',
        '-l',
        help="If set, puts the statement in the given language in MOJ's main slot, "
        '`docs/enunciado.md`, which MOJ always serves as Portuguese; an `en`/`es` '
        'statement also fills its own slot, and a Portuguese statement it '
        'displaces is left out. Leave unset to use the Portuguese statement, or '
        'the topmost one without it. Every other `en`/`es` statement ships in its '
        'own slot.',
        autocompletion=annotations._adapt('language'),  # noqa: SLF001
    ),
    calibrate: bool = typer.Option(
        False,
        '--calibrate',
        help='If set, let MOJ calibrate the time limits on the judge machine, by '
        "the Kattis rule with the problem's `timing.multipliers`, instead of "
        'pinning the ones estimated by `rbx time -p moj`. Refused when the '
        'multipliers set `fastestToTimeLimit`, which the Kattis rule lacks.',
    ),
    reference_only: bool = typer.Option(
        False,
        '--reference-only',
        '-ro',
        help='If set, ship only the reference (main) solution, dropping the others. '
        'MOJ runs every solution in the package when it calibrates, so this makes an '
        'upload much faster -- at the cost of nothing verifying the dropped solutions '
        'on the judge. For iterating; package again without it before going live.',
    ),
    strict_statement: bool = typer.Option(
        False,
        '--strict-statement',
        help='If set, fail when a statement uses TeX that MOJ may not show -- a '
        'construct outside what the Markdown converter supports, or one pandoc '
        'drops -- instead of warning and packaging anyway. Nothing is packaged or '
        'uploaded then. Same as `extensions.moj.strictStatement`.',
    ),
):
    from rbx.box.packaging.moj.packager import (
        JudgeCalibrated,
        MojPackager,
        ProfilePinned,
        check_timing_setup,
    )

    # The CLI knows only two of the three timing modes; the third (a uniform pin) is
    # what a remote timing run uploads and is never reachable from `rbx package moj`.
    timing_mode = JudgeCalibrated() if calibrate else ProfilePinned()

    # Before the build, not after it: a setter who has not estimated the limits yet
    # should not pay for a full verification run to hear about it.
    check_timing_setup(timing_mode)

    # A MOJ package holds one statement, and its `display_title` resolves from
    # the same one, so the body and the rendered <h1> can never disagree.
    if not upload:
        await run_packager(
            MojPackager,
            verification=verification,
            main_language=language,
            timing_mode=timing_mode,
            reference_only=reference_only,
            strict_statement=strict_statement,
        )
        return

    from rbx.box.packaging.moj.upload import resolve_problem_id, upload_package

    # Resolved *before* the build: a missing `moj login`, or a name MOJ will not
    # accept, should not cost a full verification run to find out about.
    problem_id = await resolve_problem_id(MojPackager.package_basename())

    # The tree is what gets uploaded, so it has to outlive `run_packager` --
    # which otherwise builds into a temp dir of its own and returns only the zip.
    with tempfile.TemporaryDirectory(
        prefix='rbx-moj-upload-', dir=tempdirs.problem_tmp()
    ) as tmp:
        directory = pathlib.Path(tmp) / 'package'
        await run_packager(
            MojPackager,
            verification=verification,
            main_language=language,
            timing_mode=timing_mode,
            reference_only=reference_only,
            strict_statement=strict_statement,
            into_dir=directory,
        )
        await upload_package(problem_id, directory)


@app.command('pkg', help='Build a package for PKG.')
@package.within_problem
@syncer.sync
async def pkg(
    verification: environment.VerificationParam,
):
    from rbx.box.packaging.pkg.packager import PkgPackager

    await run_packager(PkgPackager, verification=verification)
