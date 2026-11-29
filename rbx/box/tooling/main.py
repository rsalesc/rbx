import atexit
import pathlib
import shutil
import tempfile
import zipfile
from typing import Annotated, Optional

import syncer
import typer

from rbx import annotations, console
from rbx.box.tooling.boca import main as boca_main
from rbx.box.tooling.domjudge import main as domjudge_main
from rbx.box.tooling.moj import main as moj_main

app = typer.Typer(no_args_is_help=True, cls=annotations.AliasGroup)

app.add_typer(boca_main.app, name='boca')
app.add_typer(moj_main.app, name='moj', help='Inspect MOJ packaging for a contest.')
app.add_typer(
    domjudge_main.app,
    name='domjudge',
    help='Configure a DOMjudge server from this environment.',
)


@app.command(
    'convert',
    help='Convert a problem package between judge formats, e.g. a Polygon package '
    'into a MOJ one. A MOJ package is left for MOJ to calibrate its time limits.',
)
@syncer.sync
async def convert(
    pkg: Annotated[
        pathlib.Path,
        typer.Argument(help='The package to convert, as a zip or a directory.'),
    ],
    source: Annotated[
        str,
        typer.Option('-s', '--source', help='The format to convert from: polygon.'),
    ],
    dest: Annotated[
        str,
        typer.Option(
            '-d',
            '--dest',
            help='The format to convert to: polygon, boca, domjudge, moj or pkg.',
        ),
    ],
    output: Annotated[str, typer.Option('-o', '--output', help='The output path.')],
    language: Annotated[
        Optional[str],
        typer.Option(
            '--language',
            '-l',
            help='The main language of the problem.',
            autocompletion=annotations._adapt('language'),  # noqa: SLF001
        ),
    ] = None,
):
    from rbx.box.tooling import converter

    if pkg.suffix == '.zip':
        temp_dir = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(pkg, 'r') as zip_ref:
            zip_ref.extractall(temp_dir.name)
        pkg = pathlib.Path(temp_dir.name)

        atexit.register(temp_dir.cleanup)

    if not pkg.is_dir():
        console.console.print(f'[error]Package {pkg} is not a directory.[/error]')
        raise typer.Exit(1)

    with tempfile.TemporaryDirectory() as td:
        result_path = await converter.convert(
            pkg, pathlib.Path(td), source, dest, main_language=language
        )
        output_path = pathlib.Path(output)
        if output_path.suffix == '.zip':
            output_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(result_path, output_path)
        else:
            output_path.mkdir(parents=True, exist_ok=True)
            shutil.unpack_archive(result_path, output_path)
        console.console.print(
            f'[success]Converted package to [item]{output_path}[/item].[/success]'
        )
