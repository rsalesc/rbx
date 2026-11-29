"""The MOJ statement documents: `docs/enunciado.md` and `docs/notes/<sample>.md`,
plus their translations at `docs/enunciado.<lang>.md` and
`docs/notes/<sample>.<lang>.md`.

Everything here is dictated by what `mojtools` does with the files, so the four
facts worth carrying in your head:

- **The renderer is pandoc** (`render-statement.sh`), the same one the editor's
  *Pré-visualizar* runs. So pandoc-flavored Markdown is the target dialect, and
  `$…$` reaches the student as MathML with no conversion.
- **The title comes from the field, not the document.** `render-statement.sh`
  injects an `<h1>` from `.moj-meta.json`'s `display_title` (or `titles[<lang>]`
  for a translation) and strips a legacy `% Title` first line, so the document
  must carry no title of its own.
- **`## Entrada`/`## Saída` are the release gate.** `validate-problem.sh` greps
  them out of the RAW file as `^\\s*#{1,3}\\s*(entrada|input)` and
  `…(saída|saida|salida|output)`, so a statement that simply has no input
  section still needs the heading. The one exception is an interactive problem
  (one that ships `scripts/arbitro.*`): a `## Interação` (`Interaction`,
  `Interacción`) section waives either heading, so an empty input or output
  block is left out. The gate applies to every translation too.
- **Portuguese is the canonical slot, and the languages are an allowlist.**
  `statement-langs.sh` reads `docs/enunciado.md` as Portuguese and looks for a
  translation only at `docs/enunciado.<lang>.md` for `<lang>` in `pt en es` --
  so an `enunciado.pt.md` or an `enunciado.ru.md` is never read.
"""

import dataclasses
import enum
import pathlib
import re
from typing import Callable, Dict, List, Mapping, Optional, Sequence

import typer
from rich import cells

from rbx import console
from rbx.box import naming as box_naming
from rbx.box import package
from rbx.box.packaging.moj import naming, statement_assets
from rbx.box.packaging.moj.statement_diagnostics import (
    StatementDiagnostics,
    explanation_block,
)
from rbx.box.statements import export
from rbx.box.statements.markdown_export import (
    check_moj_gate,
    convert_tex_to_markdown,
)
from rbx.box.statements.schema import Statement
from rbx.box.testcase_sample_utils import StatementSample

# The group rbx reserves for samples. Sample test names ignore it (they are
# `sample%03d`), but `naming.testcase_name` still wants a group.
SAMPLES_GROUP = 'samples'

# `validate-problem.sh` matches `entrada|input` and `saída|saida|salida|output`
# case insensitively, so a translated statement passes the gate with its own
# headings and a reader never sees a section titled in the wrong language.
_HEADINGS = {
    'pt': {
        'input': 'Entrada',
        'output': 'Saída',
        'interaction': 'Interação',
        'scoring': 'Pontuação',
        'notes': 'Notas',
        'see_interaction': 'Veja a seção *Interação* abaixo.',
    },
    'en': {
        'input': 'Input',
        'output': 'Output',
        'interaction': 'Interaction',
        'scoring': 'Scoring',
        'notes': 'Notes',
        'see_interaction': 'See the *Interaction* section below.',
    },
    'es': {
        'input': 'Entrada',
        'output': 'Salida',
        'interaction': 'Interacción',
        'scoring': 'Puntuación',
        'notes': 'Notas',
        'see_interaction': 'Consulte la sección *Interacción* más abajo.',
    },
}

# The examples a problem with `SAMPLE=no` writes into its own text, under the
# `## Exemplo` section MOJ's docs prescribe for it (docs/PACOTE.html, "Problema sem
# exemplo"). The input/output words are the ones MOJ's own examples box uses
# (`stmt_label` in mojtools' statement-langs.sh).
_EXAMPLE_LABELS = {
    'pt': {
        'section': 'Exemplo',
        'sample': 'Exemplo {}',
        'input': 'Entrada',
        'output': 'Saída',
        'legend': 'Linhas recuadas são do árbitro; as demais, do seu programa.',
    },
    'en': {
        'section': 'Example',
        'sample': 'Example {}',
        'input': 'Input',
        'output': 'Output',
        'legend': "Indented lines are the interactor's; the others are your program's.",
    },
    'es': {
        'section': 'Ejemplo',
        'sample': 'Ejemplo {}',
        'input': 'Entrada',
        'output': 'Salida',
        'legend': 'Las líneas con sangría son del árbitro; las demás, de tu programa.',
    },
}

# The gap between the program's column and the interactor's in a transcript: an
# interactor line starts this far past the program's widest line, so the two
# sides of the conversation read apart inside one code block.
INTERACTOR_GAP = ' '

# MOJ is a Brazilian judge and its own tooling is Portuguese, so an
# unrecognized language falls back to it rather than to English.
_DEFAULT_HEADING_LANGUAGE = 'pt'

# The language of the canonical, unsuffixed slot (`docs/enunciado.md`). A
# statement in this language is never a translation: MOJ has no
# `enunciado.pt.md`, so one would simply never be read.
CANONICAL_LANGUAGE = 'pt'

# `STMT_LANGS_ALL` in mojtools' `statement-langs.sh`. A translation in any other
# language lands in the package and is ignored by every reader.
SUPPORTED_LANGUAGES = ('pt', 'en', 'es')


def moj_language(language: Optional[str]) -> str:
    """The MOJ language id of an rbx statement language: its ISO 639-1 subtag.

    rbx language codes may be region-qualified (`pt-br`), and MOJ's allowlist
    and gate care only about the word.
    """
    return (language or '').split('-')[0].lower()


def enunciado_path(language: Optional[str] = None) -> pathlib.PurePosixPath:
    """Where a statement body lands, relative to the package root.

    The canonical slot for no language, `docs/enunciado.<lang>.md` for a
    translation -- exactly the two spellings `statement-langs.sh` looks for.
    """
    suffix = f'.{language}' if language else ''
    return pathlib.PurePosixPath('docs') / f'enunciado{suffix}.md'


class MainReason(enum.Enum):
    """Why a statement fills MOJ's canonical slot."""

    # The Portuguese statement: what the slot means to MOJ.
    PORTUGUESE = 'portuguese'
    # No Portuguese statement, so the topmost declared one.
    TOPMOST = 'topmost'
    # Named with `--language`.
    FORCED = 'forced'


@dataclasses.dataclass(frozen=True)
class StatementSelection:
    """Which statements a MOJ package ships, and where.

    `main` fills the canonical slot, picked for `reason`; `translations` is one
    statement per MOJ language, keyed by that language, and holds `main` again
    when MOJ has a dedicated slot for its language; `skipped` are the statements
    the package drops, each paired with the reason the setter is told;
    `warnings` are about the choice of `main` itself.
    """

    main: Optional[Statement]
    translations: Dict[str, Statement]
    skipped: List[tuple[Statement, str]]
    reason: Optional[MainReason] = None
    warnings: List[str] = dataclasses.field(default_factory=list)


# How the statement's figures travel to MOJ. A code-level switch on purpose: both
# shapes are valid packages, MOJ shows the reader the same statement either way,
# and nothing about a problem says which one it wants -- so this is a decision
# about the packager, not a knob for `problem.rbx.yml`.
#
# `True` (the default) inlines each figure into the document as a `data:` URI and
# ships no image files at all:
#
#     docs/enunciado.md      ![](data:image/png;base64,iVBORw0KGgo…)
#
# The statement then renders identically anywhere pandoc runs -- with no resource
# path, in a preview, pasted somewhere else entirely -- which is what makes it the
# default: it removes the one thing about a MOJ statement that depends on files
# landing where the renderer expects them. The cost is blunt: base64 is ~4/3 the
# size, a figure cited from both the body and a note is carried twice, and the raw
# Markdown stops being readable by a human.
#
# `False` ships the image files beside the documents and leaves the references
# pointing at them:
#
#     docs/enunciado.md      ![](assets/fig.png)
#     docs/assets/fig.png
#
# which is the shape mojtools was built around -- `render-statement.sh` passes
# `--resource-path=<pkg>/docs` precisely so pandoc can find them, and it is the
# renderer, not rbx, that base64-embeds each figure into the HTML a student
# reads. Keeping the files also keeps them inspectable in the tarball, keeps the
# Markdown readable in MOJ's editor, and lets one figure cited twice be sent once.
INLINE_IMAGES_AS_BASE64 = True


def _image_rewriter(
    docs_root: Optional[pathlib.Path],
) -> Optional[Callable[[str], str]]:
    """The image-reference rewrite these documents need, if any.

    ``None`` -- the untouched references -- whenever the packager is shipping the
    files, and also whenever the caller passed no ``docs_root``: inlining reads
    the *materialized* figures, so a caller with no directory to read them from
    could only be handed a document citing images it never shipped.
    """
    if not INLINE_IMAGES_AS_BASE64 or docs_root is None:
        return None
    return statement_assets.base64_inliner(docs_root)


def discard_inlined_assets(bundle: export.StatementBundle, root: pathlib.Path) -> None:
    """Drop the materialized asset files once the documents carry them inline.

    A no-op in the shipping-files mode, so the packager may call it
    unconditionally and this module stays the only place that reads the switch.
    """
    if INLINE_IMAGES_AS_BASE64:
        statement_assets.discard_assets(bundle, root)


def _example_labels(language: Optional[str]) -> Dict[str, str]:
    return _EXAMPLE_LABELS.get(
        moj_language(language), _EXAMPLE_LABELS[_DEFAULT_HEADING_LANGUAGE]
    )


def _headings(language: Optional[str]) -> Dict[str, str]:
    """The section titles for a statement language.

    Matched on the language *subtag* (`pt-br` -> `pt`), since rbx language codes
    are region-qualified and MOJ's gate cares only about the word.
    """
    return _HEADINGS.get(moj_language(language), _HEADINGS[_DEFAULT_HEADING_LANGUAGE])


def _find_language(statements: List[Statement], language: str) -> Statement:
    """The topmost statement declared in `language`, or a clean exit naming the
    languages the problem does have."""
    for statement in statements:
        if statement.language == language:
            return statement
    available = '[/item], [item]'.join(
        sorted({statement.language for statement in statements})
    )
    console.console.print(
        f'[error]No statement in language [item]{language}[/item].'
        f'[/error]\n[error]This problem has statements in: '
        f'[item]{available}[/item].[/error]'
    )
    raise typer.Exit(1)


def _select_main(
    statements: List[Statement], main_language: Optional[str]
) -> tuple[Statement, MainReason, List[str]]:
    """The statement for the canonical slot, why it was picked, and the warnings
    that pick deserves.

    - `main_language` (`--language`) always wins, and naming a language the
      problem has no statement in is an error. Shadowing a Portuguese statement
      is honored; `select_statements` reports it when it skips that statement.
    - Without it, the Portuguese statement is preferred, since that is what the
      slot *means* to MOJ. When it is not the topmost declared one, the topmost
      is warned about: it still ships in its own slot if MOJ has one for it, and
      is an error otherwise -- the setter put it first, and silently dropping it
      would package something other than what they meant. `--language` resolves
      it either way.
    - A problem with no Portuguese statement falls back to the topmost declared
      one, as everywhere else in rbx.
    """
    if main_language is not None:
        return _find_language(statements, main_language), MainReason.FORCED, []

    topmost = statements[0]
    portuguese = next(
        (s for s in statements if moj_language(s.language) == CANONICAL_LANGUAGE),
        None,
    )
    if portuguese is None:
        return topmost, MainReason.TOPMOST, []
    if portuguese is topmost:
        return portuguese, MainReason.PORTUGUESE, []

    top_language = moj_language(topmost.language)
    if top_language not in SUPPORTED_LANGUAGES:
        supported = '[/item], [item]'.join(SUPPORTED_LANGUAGES)
        console.console.print(
            f'[error]The topmost statement is in [item]{topmost.language}[/item], '
            f'which MOJ has no slot for: it reads Portuguese from '
            f'[item]docs/enunciado.md[/item] and takes only '
            f'[item]{supported}[/item] statements.[/error]\n'
            f'[error]Pass [item]-l {portuguese.language}[/item] to ship the '
            f'Portuguese statement as the main one and leave '
            f'[item]{topmost.language}[/item] out, or '
            f'[item]-l {topmost.language}[/item] to put it in the main slot, which '
            f'MOJ serves as Portuguese.[/error]'
        )
        raise typer.Exit(1)
    warning = (
        f'The topmost statement is in [item]{topmost.language}[/item], but MOJ '
        f'reads its main slot, [item]docs/enunciado.md[/item], as Portuguese: the '
        f'[item]{portuguese.language}[/item] statement fills it, and '
        f'[item]{topmost.language}[/item] ships as a translation. Pass '
        f'[item]-l {topmost.language}[/item] to put it in the main slot instead.'
    )
    return portuguese, MainReason.PORTUGUESE, [warning]


def select_statements(main_language: Optional[str] = None) -> StatementSelection:
    """Which statements a MOJ package ships, and where each lands.

    The main statement (see `_select_main`) fills `docs/enunciado.md` whatever
    its language, and the body and `display_title` both resolve from it, so they
    can never come from different languages. When MOJ has a dedicated slot for
    the main statement's language (`en`/`es`), it fills that one too: MOJ serves
    the main slot as Portuguese, so without the copy an English reader would get
    the English text labelled `pt-BR`, and a contest offering only English would
    have no English statement at all.

    Every other statement in a language MOJ supports ships as a translation,
    one per language (the topmost declared wins); the rest are skipped, each
    with the reason the packager reports. A Portuguese statement that is not the
    main one -- only `--language` can make that happen -- is skipped too: MOJ
    reads Portuguese only from the canonical slot, so shipping it as
    `enunciado.pt.md` would be shipping a file nothing reads.
    """
    pkg = package.find_problem_package_or_die()
    # The Markdown is converted from the statement's blocks, which only an rbx
    # statement (rbxTeX, rbxMarkdown) has: a PDF (what a Polygon import falls
    # back to), TeX or Markdown one cannot be turned into a MOJ statement.
    skipped: List[tuple[Statement, str]] = [
        (
            statement,
            'MOJ statements are converted from [item]rbxTeX[/item] or '
            f'[item]rbxMarkdown[/item], and this one is [item]{statement.type.name}'
            '[/item]',
        )
        for statement in pkg.expanded_statements
        if not statement.type.is_rbx()
    ]
    statements = [
        statement for statement in pkg.expanded_statements if statement.type.is_rbx()
    ]
    if not statements:
        return StatementSelection(main=None, translations={}, skipped=skipped)

    main, reason, warnings = _select_main(statements, main_language)
    main_moj_language = moj_language(main.language)
    translations: Dict[str, Statement] = {}
    if main_moj_language in SUPPORTED_LANGUAGES and (
        main_moj_language != CANONICAL_LANGUAGE
    ):
        translations[main_moj_language] = main
    for statement in statements:
        if statement is main:
            continue
        language = moj_language(statement.language)
        if language not in SUPPORTED_LANGUAGES:
            supported = '[/item], [item]'.join(SUPPORTED_LANGUAGES)
            skipped.append(
                (statement, f'MOJ supports only [item]{supported}[/item] statements')
            )
        elif language == CANONICAL_LANGUAGE and main_moj_language != language:
            skipped.append(
                (
                    statement,
                    f'[item]-l {main_language}[/item] puts the '
                    f'[item]{main.language}[/item] statement in '
                    '[item]docs/enunciado.md[/item], the only slot MOJ reads '
                    'Portuguese from. Drop [item]-l[/item] to ship the Portuguese '
                    'statement as the main one',
                )
            )
        elif language == main_moj_language:
            skipped.append(
                (
                    statement,
                    f'MOJ takes one [item]{language}[/item] statement, and the main '
                    f'one ([item]{main.variant}[/item]) already fills its slot',
                )
            )
        elif language in translations:
            skipped.append(
                (
                    statement,
                    f'MOJ takes one [item]{language}[/item] statement, and '
                    f'[item]{translations[language].variant}[/item] was declared first',
                )
            )
        else:
            translations[language] = statement
    return StatementSelection(
        main=main,
        translations=translations,
        skipped=skipped,
        reason=reason,
        warnings=warnings,
    )


def get_main_statement(main_language: Optional[str] = None) -> Optional[Statement]:
    """The statement that fills `docs/enunciado.md`; see `select_statements`."""
    return select_statements(main_language).main


def _title_of(statement: Optional[Statement]) -> str:
    """A statement's title, resolved through the shared naming helper.

    `naming.get_problem_title` is what BOCA uses: it honors a statement's own
    `title` override, falls back to the package title and then to the package
    name, and raises an actionable error when a package has several titles and no
    statement to disambiguate them.
    """
    language = statement.language if statement is not None else None
    return box_naming.get_problem_title(language, statement, fallback_to_title=True)


def get_display_title(main_language: Optional[str] = None) -> str:
    """MOJ's `display_title`, resolved from the main statement.

    Anything reporting what a MOJ upload would be titled -- the packager, `rbx
    tooling moj summary` -- resolves through here, so they agree with the package
    that eventually gets built.
    """
    main = get_main_statement(main_language)
    if main is None:
        language = _title_language_without_statement(main_language)
        if language is not None:
            return box_naming.get_problem_title(language)
    return _title_of(main)


def _title_language_without_statement(main_language: Optional[str]) -> Optional[str]:
    """The title to show when no statement ships, picked as the main statement
    would have been: `--language`, else the Portuguese one, since MOJ serves
    `display_title` as Portuguese. None leaves it to `_title_of`, which takes a
    lone title and refuses to guess among several."""
    pkg = package.find_problem_package_or_die()
    if main_language is not None and main_language in pkg.titles:
        return main_language
    for language in pkg.titles:
        if moj_language(language) == CANONICAL_LANGUAGE:
            return language
    return None


def get_translated_titles(main_language: Optional[str] = None) -> Dict[str, str]:
    """MOJ's `titles`: the title of each shipped translation, by MOJ language.

    A translation contributes an entry only when it has a title *of its own* --
    the statement's `title`, else the package's `titles[<lang>]` -- and that
    title differs from `display_title`. `statement-langs.sh` falls back to
    `display_title` for a translation with no entry, so an identical one is
    noise, and `naming.get_problem_title`'s last resort (the package *name*) is
    deliberately not taken: it would replace that fallback with a name the
    setter never meant as a title.
    """
    pkg = package.find_problem_package_or_die()
    selection = select_statements(main_language)
    if not selection.translations:
        return {}
    display_title = _title_of(selection.main)
    titles = {}
    for language, statement in selection.translations.items():
        title = statement.title or pkg.titles.get(statement.language)
        if title is not None and title != display_title:
            titles[language] = title
    return titles


def report_selection(selection: StatementSelection) -> None:
    """Warn about the choice of the main statement, and about every statement
    the package drops, and why."""
    for warning in selection.warnings:
        console.console.print(f'[warning]{warning}[/warning]')
    for statement, reason in selection.skipped:
        console.console.print(
            f'[warning]Not shipping the [item]{statement.language}[/item] '
            f'statement ([item]{statement.variant}[/item]): {reason}.[/warning]'
        )


def _main_slot_note(selection: StatementSelection) -> str:
    assert selection.main is not None
    language = selection.main.language
    if selection.reason == MainReason.FORCED:
        note = f'main, chosen with -l {language}'
    elif selection.reason == MainReason.TOPMOST:
        note = 'main, the topmost statement: there is no Portuguese one'
    else:
        note = 'main'
    if moj_language(language) != CANONICAL_LANGUAGE:
        note += '; MOJ serves this slot as Portuguese'
    return note


def report_slots(selection: StatementSelection) -> None:
    """Say which statement went into which slot.

    Printed last, so a setter who passed `-l` sees exactly what it did to the
    package: which statement MOJ serves as Portuguese, and which slots the rest
    landed in.
    """
    if selection.main is None:
        return
    rows = [(str(enunciado_path()), selection.main, _main_slot_note(selection))]
    for language, statement in selection.translations.items():
        rows.append((str(enunciado_path(language)), statement, ''))
    width = max(len(path) for path, _, _ in rows)
    lines = ['MOJ statement slots:']
    for path, statement, note in rows:
        suffix = f' -- {note}' if note else ''
        lines.append(
            f'  [item]{path.ljust(width)}[/item]  {statement.language} '
            f'([item]{statement.variant}[/item]){suffix}'
        )
    console.console.print('\n'.join(lines))


def moj_layout() -> statement_assets.RasterizingLayout:
    """Where MOJ's statement assets and documents go.

    ```
    docs/enunciado.md              body
    docs/notes/sample001.md        per-sample explanations, paired by test name
    docs/assets/…                  statement-scope assets
    docs/samples/{index}/…         sample-scope assets
    ```
    """
    return statement_assets.RasterizingLayout(
        export.SubtreeLayout(
            asset_roots={
                export.AssetScope.STATEMENT: 'docs/assets',
                export.AssetScope.TIKZ: 'docs/assets/tikz',
                export.AssetScope.EXTERNAL: 'docs/assets/external',
                # The one root that must stay per-sample: many files land in it,
                # and two samples shipping `diagram.png` would collide.
                export.AssetScope.SAMPLE: 'docs/samples/{index:03d}',
            },
            document_dirs={
                'body': 'docs',
                # Constant `docs`, NOT `docs/notes`, even though that is where the
                # note file lands. `gen-problem-json.sh` renders every note with
                # `--resource-path="$PKG/docs"` regardless of which sample it
                # belongs to, so `docs` is the base its image references resolve
                # against. A base of `docs/notes` would derive `../assets/f.png`
                # and break every note image.
                'sample_explanation': 'docs',
            },
        )
    )


# The blocks `build_enunciado` ships, in the order the statement templates
# render them: legend, then `\inputdesc`, `\outputdesc`, `\interactiondesc`,
# `\scoringdesc`, and the notes. An interactive problem's protocol lives in
# `interaction`, often with empty input/output blocks, so leaving it out drops
# the very part a contestant needs.
BODY_BLOCKS = ('legend', 'input', 'output', 'interaction', 'scoring', 'notes')

# Blocks a statement defines that are never meant to be shown: TeX setup
# (`defs`, `preamble`, `macros`) and the editorial. Every other non-empty block
# that is not in `BODY_BLOCKS` is left out of the MOJ document, and the packager
# reports it (`unshipped_blocks`) rather than dropping it silently.
HIDDEN_BLOCKS = frozenset({'defs', 'preamble', 'macros', 'editorial'})


def unshipped_blocks(blocks: Mapping[str, str]) -> List[str]:
    """The non-empty blocks `build_enunciado` leaves out, in a stable order."""
    return sorted(
        name
        for name, content in blocks.items()
        if name not in BODY_BLOCKS
        and name not in HIDDEN_BLOCKS
        and (content or '').strip()
    )


def _to_markdown(
    tex: str,
    *,
    block: str,
    rewrite_image_url: Optional[Callable[[str], str]],
    diagnostics: Optional[StatementDiagnostics],
) -> str:
    """Convert one block's TeX, handing what pandoc dropped to `diagnostics`."""
    conversion = convert_tex_to_markdown(tex, rewrite_image_url=rewrite_image_url)
    if diagnostics is not None:
        diagnostics.add_pandoc(block, conversion.diagnostics)
    return conversion.markdown.strip()


def _convert(
    blocks: Mapping[str, str],
    name: str,
    rewrite_image_url: Optional[Callable[[str], str]] = None,
    diagnostics: Optional[StatementDiagnostics] = None,
) -> str:
    """Convert one block to Markdown and check it against MOJ's gate."""
    content = (blocks.get(name) or '').strip()
    if not content:
        return ''
    markdown = _to_markdown(
        content,
        block=name,
        rewrite_image_url=rewrite_image_url,
        diagnostics=diagnostics,
    )
    check_moj_gate(markdown, block_name=name)
    return markdown


def build_enunciado(
    blocks: Mapping[str, str],
    *,
    language: Optional[str],
    title: Optional[str] = None,
    docs_root: Optional[pathlib.Path] = None,
    examples: str = '',
    diagnostics: Optional[StatementDiagnostics] = None,
    interactive: bool = False,
) -> str:
    """Render `docs/enunciado.md` from a bundle's blocks.

    `examples` is a `build_examples` section, appended last -- where MOJ injects
    its own examples box for a problem that has one.

    `title` is accepted and deliberately unused: it documents that the caller's
    title has a home (`display_title` in `.moj-meta.json`) and that this
    document is not it.

    `docs_root` is the materialized `docs/` the body's image references resolve
    against, and is what `INLINE_IMAGES_AS_BASE64` needs to read the figures.
    Optional so a caller with no package on disk -- a test converting blocks, a
    statement with no images -- keeps working; without it the references are left
    as the bundle wrote them whatever the switch says.

    `diagnostics`, when given, collects what pandoc dropped from each block.

    `interactive` says the package ships an interactor (`scripts/arbitro.*`).
    Only then may an `## Interação` section stand in for an empty `## Entrada`
    or `## Saída`: MOJ warns about one that does so in a package without an
    arbiter.
    """
    del title  # See the docstring: MOJ injects the <h1> from display_title.

    headings = _headings(language)
    rewrite = _image_rewriter(docs_root)
    parts = [_convert(blocks, 'legend', rewrite, diagnostics)]

    # These two headings ARE the release gate, grepped out of the raw file by
    # validate-problem.sh, so they are emitted even for an empty block -- except
    # in an interactive problem with an `## Interação` section, which the gate
    # takes in place of either one.
    input_md = _convert(blocks, 'input', rewrite, diagnostics)
    output_md = _convert(blocks, 'output', rewrite, diagnostics)
    interaction_md = _convert(blocks, 'interaction', rewrite, diagnostics)
    for key, body in (('input', input_md), ('output', output_md)):
        if body or not (interactive and interaction_md):
            if not body and interaction_md:
                # No arbiter to let Interação stand in: point at the protocol
                # rather than show an empty section.
                body = headings['see_interaction']
            parts.append(f'## {headings[key]}\n\n{body}')
    if interaction_md:
        parts.append(f'## {headings["interaction"]}\n\n{interaction_md}')

    scoring = _convert(blocks, 'scoring', rewrite, diagnostics)
    if scoring:
        parts.append(f'## {headings["scoring"]}\n\n{scoring}')

    notes = _convert(blocks, 'notes', rewrite, diagnostics)
    if notes:
        parts.append(f'## {headings["notes"]}\n\n{notes}')

    parts.append(examples)

    return '\n\n'.join(part.strip() for part in parts if part.strip()) + '\n'


def _fenced(text: str) -> str:
    """`text` in a code block whose fence no run of backticks in it can close."""
    longest = max((len(run) for run in re.findall(r'`+', text)), default=0)
    fence = '`' * max(3, longest + 1)
    return f'{fence}\n{text.rstrip(chr(10))}\n{fence}'


def _transcript(sample: StatementSample) -> Optional[str]:
    """The sample's interaction as one block, in two left-aligned columns: the
    program's lines as they are, the interactor's pushed past the program's widest
    line by `INTERACTOR_GAP`. `None` without one."""
    if sample.interaction is None:
        return None
    # The program's stderr is not part of the conversation.
    entries = [entry for entry in sample.interaction.entries if entry.pipe != 2]
    width = max(
        (
            cells.cell_len(line)
            for entry in entries
            if entry.pipe == 1
            for line in entry.data.split('\n')
        ),
        default=0,
    )
    indent = ' ' * width + INTERACTOR_GAP
    lines: List[str] = []
    for entry in entries:
        prefix = indent if entry.pipe == 0 else ''
        lines.extend(prefix + line for line in entry.data.split('\n'))
    return '\n'.join(lines)


def build_examples(
    samples: Sequence[StatementSample],
    explanations: Mapping[int, str],
    *,
    language: Optional[str],
    docs_root: Optional[pathlib.Path] = None,
    diagnostics: Optional[StatementDiagnostics] = None,
) -> str:
    """The `## Exemplo` section of a problem whose package sets `SAMPLE=no`.

    MOJ then shows no examples box and no sample notes, so the examples live in
    the statement text instead. Each sample gets a numbered heading and its
    interaction in a single code block -- the program's lines as they are, the
    interactor's indented -- followed by its explanation. A sample with no
    recorded interaction shows its input and output instead, as statements do.

    Empty when there are no samples.
    """
    if not samples:
        return ''
    labels = _example_labels(language)
    rewrite = _image_rewriter(docs_root)
    parts = [f'## {labels["section"]}']
    if any(sample.interaction is not None for sample in samples):
        parts.append(labels['legend'])
    for index, sample in enumerate(samples):
        parts.append(f'### {labels["sample"].format(index + 1)}')
        transcript = _transcript(sample)
        if transcript is not None:
            parts.append(_fenced(transcript))
        else:
            parts.append(f'**{labels["input"]}**')
            parts.append(_fenced(sample.inputPath.read_text()))
            if sample.hasOutput and sample.outputPath.is_file():
                parts.append(f'**{labels["output"]}**')
                parts.append(_fenced(sample.outputPath.read_text()))
        explanation = (explanations.get(index) or '').strip()
        if explanation:
            markdown = _to_markdown(
                explanation,
                block=explanation_block(index),
                rewrite_image_url=rewrite,
                diagnostics=diagnostics,
            )
            check_moj_gate(markdown, block_name=f'explanation for example {index + 1}')
            parts.append(markdown)
    return '\n\n'.join(parts)


def sample_note_name(index: int) -> str:
    """The test name a sample explanation pairs with.

    `gen-problem-json.sh` pairs `docs/notes/<name>.md` to `tests/input/<name>`
    **by name**, so this must be the very name the packager gave the test.
    Derived through `naming.testcase_name` rather than by re-spelling
    `sample%03d`, so the two can never drift; the `+ 1` mirrors the packager's
    1-based per-group counter.
    """
    return naming.testcase_name(
        SAMPLES_GROUP, group_index=0, index=index + 1, is_sample=True
    )


def build_notes(
    explanations: Mapping[int, str],
    *,
    docs_root: Optional[pathlib.Path] = None,
    diagnostics: Optional[StatementDiagnostics] = None,
) -> Dict[str, str]:
    """Render each sample explanation, keyed by the sample's test name.

    `docs_root` is `docs/`, exactly as in `build_enunciado` -- a note's images
    resolve against it and not against `docs/notes/`, where the file itself
    lands; see `moj_layout`.
    """
    notes: Dict[str, str] = {}
    rewrite = _image_rewriter(docs_root)
    for index in sorted(explanations):
        content = (explanations[index] or '').strip()
        if not content:
            continue
        name = sample_note_name(index)
        markdown = _to_markdown(
            content,
            block=explanation_block(index),
            rewrite_image_url=rewrite,
            diagnostics=diagnostics,
        )
        check_moj_gate(markdown, block_name=f'explanation for {name}')
        notes[name] = markdown + '\n'
    return notes


def note_path(name: str, language: Optional[str] = None) -> pathlib.PurePosixPath:
    """Where a note file lands, relative to the package root.

    `docs/notes/<sample>.<lang>.md` for a translation's note (`stmt_note_file`
    prefers it and falls back to the unsuffixed Portuguese one). Note this is
    NOT the layout's `document_dir` for the slot: the file lives in
    `docs/notes/`, while its image references resolve against `docs/`.
    """
    suffix = f'.{language}' if language else ''
    return pathlib.PurePosixPath('docs') / 'notes' / f'{name}{suffix}.md'
