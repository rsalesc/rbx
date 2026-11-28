from rbx.box.packaging.boca.packager import BocaPackager
from rbx.box.packaging.polygon.packager import PolygonPackager
from rbx.box.statements.schema import ConversionType


def test_polygon_packager_forces_externalize_and_demacro():
    poly = PolygonPackager(testcase_entries=[])
    by_type = {step.type: step for step in poly.statement_export_params()}
    assert by_type[ConversionType.rbxToTex].externalize is True
    assert by_type[ConversionType.TexToPDF].externalize is True
    assert by_type[ConversionType.TexToPDF].demacro is True


def test_polygon_packager_for_cms_skips_the_block_export():
    # A `--cms` zip ships the PDF `rbx st b` builds; nothing reads the blocks.
    assert (
        PolygonPackager(testcase_entries=[], cms=True).statement_export_params() == []
    )


def test_polygon_packager_for_cms_keeps_the_export_when_blocks_are_read():
    # `--cms` together with `--upload` / `--validate-statement` still reads them.
    poly = PolygonPackager(testcase_entries=[], cms=True, export_blocks=True)
    assert poly.statement_export_params()


def test_non_polygon_packager_has_no_export_params():
    boca = BocaPackager(testcase_entries=[])
    assert boca.statement_export_params() == []
