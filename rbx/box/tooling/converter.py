import pathlib
from typing import Any, Callable, Dict, Optional, Tuple, Type

import typer

from rbx import console
from rbx.box import cd, package_utils
from rbx.box.environment import VerificationLevel
from rbx.box.packaging.importer import BaseImporter
from rbx.box.packaging.packager import BasePackager, run_packager
from rbx.box.packaging.polygon.importer import PolygonImporter

PackagerSpec = Tuple[Type[BasePackager], Dict[str, Any]]


def _polygon(main_language: Optional[str]) -> PackagerSpec:
    from rbx.box.packaging.polygon.packager import PolygonPackager

    return PolygonPackager, {'main_language': main_language}


def _boca(main_language: Optional[str]) -> PackagerSpec:
    from rbx.box.packaging.boca.packager import BocaPackager

    return BocaPackager, {'language': main_language}


def _domjudge(main_language: Optional[str]) -> PackagerSpec:
    from rbx.box.packaging.domjudge.packager import DomjudgePackager

    return DomjudgePackager, {'language': main_language}


def _moj(main_language: Optional[str]) -> PackagerSpec:
    from rbx.box.packaging.moj.packager import JudgeCalibrated, MojPackager

    # A converted package has no `moj` limits profile to pin -- that takes a
    # `rbx time -p moj` run -- so MOJ calibrates the limits on the judge, as
    # `rbx package moj --calibrate` does.
    return MojPackager, {
        'main_language': main_language,
        'timing_mode': JudgeCalibrated(),
    }


def _pkg(main_language: Optional[str]) -> PackagerSpec:
    from rbx.box.packaging.pkg.packager import PkgPackager

    return PkgPackager, {}


PACKAGER_REGISTRY: Dict[str, Callable[[Optional[str]], PackagerSpec]] = {
    'polygon': _polygon,
    'boca': _boca,
    'domjudge': _domjudge,
    'moj': _moj,
    'pkg': _pkg,
}

IMPORTER_REGISTRY = {
    'polygon': PolygonImporter,
}


def get_packager(destination: str, main_language: Optional[str]) -> PackagerSpec:
    if destination not in PACKAGER_REGISTRY:
        console.console.print(
            f'[error]Unknown packager: [item]{destination}[/item]. Known ones: '
            f'[item]{", ".join(PACKAGER_REGISTRY)}[/item].[/error]'
        )
        raise typer.Exit(1)
    return PACKAGER_REGISTRY[destination](main_language)


def get_importer(source: str, **kwargs) -> BaseImporter:
    if source not in IMPORTER_REGISTRY:
        console.console.print(
            f'[error]Unknown importer: [item]{source}[/item]. Known ones: '
            f'[item]{", ".join(IMPORTER_REGISTRY)}[/item].[/error]'
        )
        raise typer.Exit(1)
    return IMPORTER_REGISTRY[source](**kwargs)


def _write_inherited_limits_profile(profile: str):
    from rbx import utils
    from rbx.box import package
    from rbx.box.schema import LimitsProfile

    limits_path = package.get_limits_file(profile)
    limits_path.parent.mkdir(parents=True, exist_ok=True)
    limits_path.write_text(utils.model_to_yaml(LimitsProfile(inheritFromPackage=True)))


async def convert(
    pkg_dir: pathlib.Path,
    into_dir: pathlib.Path,
    source: str,
    destination: str,
    main_language: Optional[str] = None,
) -> pathlib.Path:
    """Import `pkg_dir` into an rbx package at `into_dir`, then package it for
    `destination` exactly as `rbx package <destination>` would, and return the
    built package."""
    importer = get_importer(source, main_language=main_language)
    packager_cls, packager_kwargs = get_packager(destination, main_language)
    await importer.import_package(pkg_dir, into_dir)

    with cd.new_package_cd(into_dir):
        package_utils.clear_package_cache()

        if destination == 'moj':
            from rbx.box.packaging.moj.packager import check_timing_setup

            check_timing_setup(packager_kwargs['timing_mode'])
        if destination == 'boca':
            # BOCA packages only from a `boca` limits profile, which a fresh
            # import has none of: pin the source judge's limits, which is what
            # the package carries.
            _write_inherited_limits_profile('boca')

        # Nothing is verified: the source judge already did that, and the
        # tests and solutions are taken as they came.
        result_path = await run_packager(
            packager_cls,
            verification=VerificationLevel.NONE.value,
            **packager_kwargs,
        )
        assert result_path is not None
        return result_path
