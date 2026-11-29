import asyncio
import pathlib

import pytest
import typer

from rbx import utils
from rbx.box.packaging.polygon.importer import PolygonImporter
from rbx.box.schema import (
    ExpectedOutcome,
    Generator,
    GeneratorScript,
    Package,
    Solution,
    TestcaseGroup,
)
from rbx.box.statements.schema import Statement, StatementType

SHORT_NAME = 'a-very-long-polygon-problem-short-name'

# What Polygon writes for a standard package, trimmed to what the importer
# reads. Test 3 is present (as in a full package), test 4 is not (as in a
# standard one, which leaves generated tests to `doall.sh`).
PROBLEM_XML = f"""<?xml version="1.0" encoding="utf-8" standalone="no"?>
<problem revision="2" short-name="{SHORT_NAME}">
    <names>
        <name language="english" value="Sum"/>
        <name language="portuguese" value="Soma"/>
    </names>
    <statements>
        <statement charset="UTF-8" language="english" mathjax="true" path="statements/english/problem.tex" type="application/x-tex"/>
        <statement language="english" path="statements/.pdf/english/problem.pdf" type="application/pdf"/>
        <statement language="portuguese" path="statements/.pdf/portuguese/problem.pdf" type="application/pdf"/>
    </statements>
    <judging input-file="" output-file="">
        <testset name="tests">
            <time-limit>2500</time-limit>
            <memory-limit>268435456</memory-limit>
            <test-count>4</test-count>
            <input-path-pattern>tests/%02d</input-path-pattern>
            <answer-path-pattern>tests/%02d.a</answer-path-pattern>
            <tests>
                <test method="manual" sample="true"/>
                <test method="manual"/>
                <test cmd="gen 10" method="generated"/>
                <test cmd="gen 20" method="generated"/>
            </tests>
        </testset>
    </judging>
    <files>
        <resources>
            <file path="files/testlib.h" type="h.g++"/>
        </resources>
        <executables>
            <executable>
                <source path="files/gen.cpp" type="cpp.g++17"/>
            </executable>
        </executables>
    </files>
    <assets>
        <checker name="std::ncmp.cpp" type="testlib">
            <source path="files/check.cpp" type="cpp.g++17"/>
        </checker>
        <solutions>
            <solution tag="accepted"><source path="solutions/ac.cpp" type="cpp.g++17"/></solution>
            <solution tag="main"><source path="solutions/main.cpp" type="cpp.g++17"/></solution>
            <solution tag="rejected"><source path="solutions/wa.py" type="python.3"/></solution>
            <solution tag="failed"><source path="solutions/re.cpp" type="cpp.g++17"/></solution>
            <solution tag="time-limit-exceeded-or-accepted"><source path="solutions/slow.cs" type="csharp.mono"/></solution>
        </solutions>
    </assets>
</problem>
"""

FILES = {
    'tests/01': '1 2\n',
    'tests/01.a': '3\n',
    'tests/02': '5 5\n',
    'tests/02.a': '10\n',
    'tests/03': '10\n',
    'tests/03.a': '10\n',
    'files/testlib.h': '// testlib\n',
    'files/gen.cpp': 'int main() {}\n',
    'files/check.cpp': '#include "testlib.h"\nint main() {}\n',
    'solutions/main.cpp': 'int main() {}\n',
    'solutions/ac.cpp': 'int main() {}\n',
    'solutions/wa.py': 'print(0)\n',
    'solutions/re.cpp': 'int main() { return 1; }\n',
    'solutions/slow.cs': 'class P {}\n',
    # A LaTeX banner comment, which reads as a Jinja line statement in rbxTeX.
    'statement-sections/english/legend.tex': '%-------\nSum $A$ and $B$.\n',
    'statement-sections/english/input.tex': 'Two integers.\n',
    'statement-sections/english/output.tex': 'Their sum.\n',
    'statement-sections/english/notes.tex': '\n',
    'statement-sections/english/name.tex': 'Sum\n',
    'statement-sections/english/example.01': '1 2\n',
    'statement-sections/english/example.01.a': '3\n',
    'statement-sections/english/fig.png': 'png',
    'statement-sections/english/figs/sub.png': 'png',
    # A setter's resource, which would collide with rbx's own template.
    'statement-sections/english/icpc.sty': '% style\n',
    'statements/.pdf/english/problem.pdf': '%PDF-1.4 en\n',
    'statements/.pdf/portuguese/problem.pdf': '%PDF-1.4 pt\n',
}


def _write_polygon_package(root: pathlib.Path, xml: str = PROBLEM_XML):
    (root / 'problem.xml').parent.mkdir(parents=True, exist_ok=True)
    (root / 'problem.xml').write_text(xml)
    for path, content in FILES.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(content)


def _import(pkg_path: pathlib.Path, into_path: pathlib.Path) -> Package:
    into_path.mkdir(parents=True, exist_ok=True)
    # A private loop, not `asyncio.run`: that one unsets the thread's current
    # loop on exit, and later `syncer.sync` tests in the same process then fail
    # with "There is no current event loop".
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(
            PolygonImporter(main_language=None).import_package(pkg_path, into_path)
        )
    finally:
        loop.close()
    return utils.model_from_yaml(Package, (into_path / 'problem.rbx.yml').read_text())


@pytest.fixture
def imported(cleandir: pathlib.Path):
    _write_polygon_package(cleandir / 'polygon')
    into = cleandir / 'rbx'
    return into, _import(cleandir / 'polygon', into)


def test_limits_and_titles_come_from_the_package(imported):
    _, pkg = imported
    assert pkg.timeLimit == 2500
    assert pkg.memoryLimit == 256
    assert pkg.titles == {'en': 'Sum', 'pt': 'Soma'}


def test_a_name_too_long_for_rbx_is_shortened(imported):
    _, pkg = imported
    assert pkg.name == SHORT_NAME[:32]


def test_a_group_with_every_test_present_is_copied(imported):
    into, pkg = imported
    assert pkg.testcases[0] == TestcaseGroup(
        name='samples', testcaseGlob='tests/samples/*.in'
    )
    assert (into / 'tests/samples/001.in').read_text() == '1 2\n'
    assert (into / 'tests/samples/001.ans').read_text() == '3\n'


def test_a_missing_generated_test_is_rebuilt_from_its_command(imported):
    # Polygon order is kept: the tests the package has are copied in place, and
    # the one it lacks is called from the imported generator.
    into, pkg = imported
    assert pkg.testcases[1] == TestcaseGroup(
        name='tests',
        generatorScript=GeneratorScript(path=pathlib.Path('tests/tests.txt')),
    )
    assert (into / 'tests/tests.txt').read_text() == (
        '@copy tests/tests/002.in\n@copy tests/tests/003.in\ngen 20\n'
    )
    assert pkg.generators == [Generator(name='gen', path=pathlib.Path('gen.cpp'))]
    assert (into / 'gen.cpp').is_file()


def test_a_missing_manual_test_is_refused(cleandir: pathlib.Path):
    _write_polygon_package(cleandir / 'polygon')
    (cleandir / 'polygon/tests/02').unlink()

    with pytest.raises(typer.Exit):
        _import(cleandir / 'polygon', cleandir / 'rbx')


def test_solutions_are_imported_main_first_by_tag(imported):
    into, pkg = imported
    assert pkg.solutions == [
        Solution(path=pathlib.Path('sols/main.cpp'), outcome=ExpectedOutcome.ACCEPTED),
        Solution(path=pathlib.Path('sols/ac.cpp'), outcome=ExpectedOutcome.ACCEPTED),
        Solution(path=pathlib.Path('sols/wa.py'), outcome=ExpectedOutcome.INCORRECT),
        Solution(
            path=pathlib.Path('sols/re.cpp'), outcome=ExpectedOutcome.RUNTIME_ERROR
        ),
    ]
    # No language in the environment handles C#.
    assert not (into / 'sols/slow.cs').exists()


def test_tex_sections_become_an_rbxtex_statement(imported):
    into, pkg = imported
    assert pkg.statements[0] == Statement(
        language='en',
        file=pathlib.Path('statement/en/statement.rbx.tex'),
        type=StatementType.rbxTeX,
    )
    # Each section is raw, so Jinja leaves its LaTeX alone.
    assert (into / 'statement/en/statement.rbx.tex').read_text() == (
        '%- block legend\n\\BLOCK{raw}\n%-------\nSum $A$ and $B$.\n'
        '\\BLOCK{endraw}\n%- endblock\n\n'
        '%- block input\n\\BLOCK{raw}\nTwo integers.\n\\BLOCK{endraw}\n'
        '%- endblock\n\n'
        '%- block output\n\\BLOCK{raw}\nTheir sum.\n\\BLOCK{endraw}\n'
        '%- endblock\n'
    )
    # Figures travel with it, subdirectories included; the examples come from
    # the `samples` group instead, and the `.sty` would clash with rbx's own.
    statement_dir = into / 'statement/en'
    assert sorted(
        p.relative_to(statement_dir).as_posix()
        for p in statement_dir.rglob('*')
        if p.is_file()
    ) == ['fig.png', 'figs/sub.png', 'statement.rbx.tex']


def test_sections_are_read_in_their_declared_charset(cleandir: pathlib.Path):
    _write_polygon_package(
        cleandir / 'polygon',
        PROBLEM_XML.replace('charset="UTF-8"', 'charset="windows-1252"'),
    )
    legend = cleandir / 'polygon/statement-sections/english/legend.tex'
    legend.write_bytes('Somme café.\n'.encode('windows-1252'))

    _import(cleandir / 'polygon', cleandir / 'rbx')

    text = (cleandir / 'rbx/statement/en/statement.rbx.tex').read_text()
    assert 'Somme café.' in text


def test_undecodable_sections_fall_back_to_the_pdf(cleandir: pathlib.Path):
    _write_polygon_package(cleandir / 'polygon')
    legend = cleandir / 'polygon/statement-sections/english/legend.tex'
    legend.write_bytes(b'\xff\xfe not utf-8\n')

    pkg = _import(cleandir / 'polygon', cleandir / 'rbx')

    assert pkg.statements[0] == Statement(
        language='en',
        file=pathlib.Path('statement/en/statement.pdf'),
        type=StatementType.PDF,
    )


def test_a_multifile_generator_test_is_refused(cleandir: pathlib.Path):
    # rbx runs a generator for its stdout; rebuilt from `cmd`, a test that comes
    # from one of several files a generator writes would be wrong.
    _write_polygon_package(
        cleandir / 'polygon',
        PROBLEM_XML.replace(
            '<test cmd="gen 20" method="generated"/>',
            '<test cmd="gen 20" from-file="2" method="generated"/>',
        ),
    )

    with pytest.raises(typer.Exit):
        _import(cleandir / 'polygon', cleandir / 'rbx')


def test_a_grader_is_refused(cleandir: pathlib.Path):
    grader = (
        '<file for-types="cpp.*" path="files/grader.cpp" type="cpp.g++17">'
        '<stages><stage name="compile"/></stages>'
        '<assets><asset name="solution"/></assets></file>'
    )
    _write_polygon_package(
        cleandir / 'polygon',
        PROBLEM_XML.replace('<resources>', f'<resources>{grader}'),
    )

    with pytest.raises(typer.Exit):
        _import(cleandir / 'polygon', cleandir / 'rbx')
    assert not (cleandir / 'rbx/problem.rbx.yml').exists()


def test_a_language_without_sections_falls_back_to_its_pdf(imported):
    into, pkg = imported
    assert pkg.statements[1] == Statement(
        language='pt',
        file=pathlib.Path('statement/pt/statement.pdf'),
        type=StatementType.PDF,
    )
    assert (into / 'statement/pt/statement.pdf').read_text() == '%PDF-1.4 pt\n'
