# Statements Module (`rbx/box/statements/`)

Builds problem & contest statements (and contest documents) from rbxTeX / LaTeX /
Markdown / Jinja sources into PDF (primarily; TeX/MD too).

This module is **statements v2** (design: `docs/plans/2026-06-09-statements-v2-design.md`,
issue #556). v2 simplified the YAML surface and reworked path resolution around a
**temp-dir overlay** that every asset resolves into by a plain relative path, joined
with `\subimport`. There is **no migration** from v1.

## Core decisions (design §2)

- **The contest owns the *rbx* problem-statement templates**, but a contest is no
  longer required (S15 / #571): outside a contest — or in one with no matching
  standalone statement — the build falls back to rbx's **bundled default template**
  (the default preset chrome), rebound to the problem's `(language, variant)`, with
  a warning. An *unselected dispatcher* still errors (pass `-C <id>`); `>1` matching
  standalone statements still errors. Static types (`tex`/`md`/`pdf`) always build
  standalone.
- **Namespaces don't merge:** `params` (statement's own), `vars` (problem/package
  or contest), `contest.*` are separate template namespaces (§4).
- **Path resolution = full overlay, everything relative.** No user TeX is parsed
  or rewritten; the only injected construct is `\subimport`. pdflatex runs from
  the overlay **root**, so the generated TeX is portable (§6).

## Schema (`schema.py`)

- **`StatementType`** (AutoEnum): `rbxTeX` (default), `rbxMarkdown`, `TeX`,
  `Markdown`, `JinjaTeX`, `JinjaMarkdown`, `PDF`. `is_rbx()` → the joinable types.
- **`BaseStatement`** — shared fields: `language`, `variant`, `title`, `file`,
  `type`, `params` (own namespace), `samples`, `assets`. `expanded_params`
  expands `params`. `assets` (#595) is a list of package-root globs naming extra
  statement resources (images/PDFs) to upload; inherited via `extends` (child
  replaces parent), consumed by `export.py`'s `resolve_assets` (STATEMENT scope
  when under the statement dir, EXTERNAL otherwise) — whose only consumer so far
  is the Polygon upload path.
- **`Statement`** (problem) — no `name`; identified by `(language, variant)`
  (unique within a problem). `extends` by language string or `{language, variant}`.
- **`ContestStatement`** (contest) — adds `name` (unique),
  `standaloneProblemTemplate`, `contestProblemTemplate` (rbx-only). `(language,
  variant)` need not be unique. `extends` by `name`.
- **`Document`** (contest) — like a contest statement but never joins; restricted
  to `DOCUMENT_TYPES` (jinja/static).

`expander.py` resolves `extends` via an **allowlist merge** (only the build recipe
— `type`/`file`/`assets`/`params` + contest templates — never identity); topo sort
with cycle/dangling errors. Problem: `Package.expanded_statements`/`expanded_tutorials`;
contest: `Contest.expanded_statements`/`expanded_tutorials`/`expanded_documents`.

`wildcards.py` runs **before** the extends expander inside those same properties
(design `docs/plans/2026-09-20-multi-language-presets-design.md`). An entry with
`language: "*"` expands to one concrete entry per language of the package's
`effective_languages` — own `languages:`, else the enclosing contest's (injected by
`package.find_problem_package` via `contest_package.find_contest_languages`, a light
model load that must not go through `find_contest_package` or it recurses), else the
languages of the concrete entries. `{lang}` is substituted in `name`/`file`/templates/
`assets`/`params`; a concrete entry with the same key beats the expansion. A wildcard
with no languages in effect is a `WildcardExpansionError`. `language_packs.py` reads
the same wildcard entries to know which files belong to each language (creation
pruning, `rbx lang`); the bundled default preset ships `languages: ["en"]` with wildcard entries.

## v2 engine modules

The build is a pipeline of small, unit-tested pieces:

- **`resolver.py`** (S7) — contest-aware resolution. `resolve_standalone` (picks the
  single matching contest statement, or falls back to the bundled default chrome when
  none matches / there is no contest — S15 / #571; an *unselected dispatcher* still
  errors); `select_standalone_contest_statement` (the single contest statement whose
  `(language, variant)` carries a `standaloneProblemTemplate` — 0/>1 are errors);
  `select_problem_statement` (join match by `(language, variant)` + matching rbx type).
- **`overlay.py`** (S4) — the stager. `mirror_tree`/`merge_tree`;
  `stage_standalone_overlay` (merged root, collision-detected);
  `stage_join_problem` (isolated `.problems/<SHORT>/`); `stage_chrome` (contest
  chrome at root). The *directory containing a statement `file`* is its asset scope.
- **`context.py`** (S5) — namespaced Jinja kwargs. `ProblemRenderContext` /
  `ContestRenderContext` / `SampleHandle`; `problem_jinja_kwargs` /
  `contest_jinja_kwargs` build the `params`/`vars`/`contest`/`problem`/`problems`
  namespaces + `problem.import_dir`/`import_file` join handles.
- **`sample_staging.py`** (S6) — per-sample `.samples/<idx>/` folders: `in`/`out`
  mirrored (root-relative for `\VerbatimInput`), explanation rendered to
  `explanation.tex` with its source dir overlaid for figures (base-relative for
  `\subimport`), interactive chunks. Input is the light `SampleSource`.
- **`render.py`** (S8) — the low-level render primitives, driven by the v2
  context. Owns the rbxTeX block-extraction helpers (`StatementBlocks`,
  `render_jinja`, `render_jinja_blocks`) and the TikZ externalize/substitute
  helpers (`externalize_blocks` / `substitute_externalized_blocks`) — these moved
  here from the deleted `builders.py` (#580). Higher-level entry points:
  `extract_blocks`, `render_problem_document` (full doc OR fragment),
  `render_contest_document` (join), `render_jinja_document`, `compile_pdf`,
  `md_to_pdf`.
- **`engine.py`** — `render_problem_tex` ties extraction → sample staging →
  template render for one problem; shared by standalone and join so the same
  problem rendering is valid in both contexts.

## Build entry points

- **`build_statements.py`** (S9) — standalone `rbx st b`:
  `execute_build` → `execute_build_on_statements` → `build_statement`. For an rbx
  statement it resolves the contest, stages the merged overlay (contest chrome +
  problem dir), renders the `standaloneProblemTemplate` (a *full* document),
  compiles, and writes `build/statement-<lang>[-<variant>].pdf`. Static types are
  emitted directly.
- **`contest/build_contest_statements.py`** (S10) — `rbx contest st b`:
  `build_statement` stages chrome, renders each problem's `contestProblemTemplate`
  into `.problems/<SHORT>/statement.tex` (a *fragment*), then renders the contest
  `file` which `\subimport`s each via the import handles; compiles from the root.
  `build_document` emits documents without joining their statements/samples, but
  passes a **metadata-only** `problems` list (via `_collect_problem_metadata`:
  title/short_name/limits/profiles/groups, no blocks/samples/import handles) so a
  Jinja document can render e.g. an info sheet's per-problem limits table.
- **Failure isolation (#705).** Both outer loops — over contest statements in
  `contest/statements.py` and over problem statements in
  `execute_build_on_statements` — build each statement in its own `try`, so one
  failure never stops the rest; failures are collected, reported through
  `issue_stack` (`StatementFailedIssue`) plus an explicit end-of-run summary,
  and the command exits 1. `execute_build_on_statements` gates this on
  `keep_going`, **defaulting to False** so the packagers keep failing fast — a
  silently incomplete Polygon/MOJ upload is worse than an aborted one; only the
  CLI passes True. Inside one contest statement the inner problem loop has no
  exception-type tiering (the old `except (typer.Exit, RbxException): raise`
  misrouted `typer.Abort` and `AssertionError` into silent per-problem skips at
  exit 0): any problem-level failure raises `StatementBuildError` and fails that
  statement, unless `--partial` is passed, which drops the problem instead. The
  samples-phase drop is gated on the same flag, so no short document is ever
  written without it.
- **Tutorials (editorials)** are the parallel `tutorials` section (design §3),
  built by the same code via a `StatementKind` arg threaded through
  `build_statement` / `execute_build` (problem) and `build_statement` (contest):
  it selects `expanded_tutorials` over `expanded_statements` on both sides and the
  `tutorial-<lang>` output prefix. The CLI exposes them as a parallel `tutorials,
  tut` app — `rbx tut b` / `rbx contest tut b` (`tutorials_app` in
  `build_statements.py` / `contest/statements.py`); `documents` build only under
  the statements command.

## Path resolution (design §6) — the contract proved by the spike (#557)

- `\subimport`, `\includegraphics`, `\input` are **import-base-relative**;
  `import.sty` rebases them at every nesting depth (no `\graphicspath`).
- `\VerbatimInput` (sample I/O) does **not** honor the import base → sample
  `input`/`output` handles are **root-relative**; the explanation goes through
  `\subimport` (base-relative). Both are relative → the overlay is portable.

## TeX processing (`processing/`)

The low-level TeX helpers the export path is built on live in the
`rbx.box.statements.processing` subpackage. They operate on TeX text (or the
PDFs it produces) and don't depend on the statement build:

- `processing/tex_scan.py` — leaf TeX scanner: control words, comments, balanced
  groups, definition extents, verbatim spans.
- `processing/texsoup_utils.py` — TexSoup parsing, TikZ labeling/substitution,
  figure placement, preamble injection.
- `processing/demacro_utils.py` — static macro collection (`MacroDefinitions`)
  and expansion, picture-macro selection.
- `processing/macro_meaning.py` — the `\meaning` dump hook and its parser
  (run-time macro definitions, #1007).
- `processing/pdf_geometry.py` — page size of a figure PDF (`/MediaBox`).
- `processing/text_symbols.py` — the table of text-symbol/spacing commands
  pandoc drops (`\textbar`, `\space`, `\quad`, `\hspace{<len>}`, layout-only
  `\vspace`/`\medskip`), and the text-mode scanner that translates them
  before pandoc runs (#1011). Adding a symbol is one `TEXT_SYMBOLS` row plus a
  test row. `PANDOC_NATIVE` lists what pandoc converts itself, tested against
  the installed pandoc.

Tests mirror the layout under `tests/rbx/box/statements/processing/`.

## LaTeX integration (unchanged)

- `latex.py` — `Latex.build_pdf(temp_dir)` writes `statement.tex` and runs
  `pdflatex` with `cwd=temp_dir` (= the overlay root); rerun loop for cross-refs.
- `latex_jinja.py` — the LaTeX-flavored Jinja2 env (`\VAR{}`, `%-`, `\BLOCK{}`),
  `JinjaDictWrapper`/`JinjaGroupsGetter`, strict undefined.

## v1 removed (#580)

The legacy v1 build machinery has been **deleted** now that v2 (incl. the Polygon
export path, #568) owns every live build:

- `builders.py` — the `StatementBuilder` classes + `StatementBuilderProblem/Contest`
  and the v1 builder-chain. The handful of still-live low-level helpers
  (`StatementBlocks`, `render_jinja`, `render_jinja_blocks`, `externalize_blocks`,
  `substitute_externalized_blocks`) moved into `render.py`.
- `joiners.py` — the v1 contest-join builders (v2 joins via `\subimport`).
- `statement_utils.py` — `get_relative_assets` (the v2 overlay mirrors whole asset
  dirs; no relative-asset enumeration needed).
- `build_statements.py` lost its dead v1 builder-chain resolver (`get_builders`
  et al.).
- `schema.py` lost the dead conversion/joiner models (`JinjaTeX`, `rbxMarkdownToTeX`,
  `JoinerType`, `JoinTexToPDF`, `Joiner`). The export-time vocabulary that survives
  is `ConversionType` / `ConversionStep` / `rbxToTeX` / `TexToPDF` (the packager's
  externalize/demacro toggles — design §2 decision 6).

## Statement export (S12, #568) — `build_statements` + `export.py`

The Polygon API upload (`rbx package polygon --upload` / `--validate-statement`)
consumes the v2 overlay directly. The standalone overlay root
(`build/statements/st/<lang>-<variant>/`) **is** the export "statement dir":

- The packager forces `externalize`+`demacro` via
  `PolygonPackager.statement_export_params()`; `run_packager` builds every
  statement with them before reading the artifacts.
- `engine.render_problem_tex(externalize=...)` always writes `blocks.yml` (the
  raw blocks — source of truth) and, when externalizing, labels per-block TikZ
  before the compile (so `\tikzexternalize` emits one PDF per figure) and writes
  `blocks.ext.yml` (labeled) / `blocks.sub.yml` (TikZ → `\includegraphics`).
- `build_statements.get_statement_dir(statement)` returns that overlay root;
  `get_produced_tikz_pdfs` globs its `artifacts/tikz_figures/*.pdf`.
- `export.get_processed_statement_blocks(statement, normalize=True)` reads
  `blocks.sub.yml` + `macros.json` from that single dir, expands/filters macros
  and (when `normalize`) converts to Polygon TeX (`polygon_utils.py`). No
  per-builder subdirs, no absolute/temp paths. Its debug dump of the normalized
  blocks moved from `<overlay>/polygon/` to **`<overlay>/export/`**.

**Externalized figures (#1006).** Labeling reads each block's text, so on the
externalize path the engine first makes every picture visible there:

- `engine._expandable_picture_macros` reads, statically and in document order,
  the template's preamble (and the local `.sty`/`\input` files it loads), then
  each block and explanation; `render.expand_picture_macros` expands, in every
  block and explanation (separate-file ones included) but `defs`, the uses of
  the macros whose body draws a picture (`demacro_utils.select_picture_macros`,
  transitive). Arguments are substituted first, so each use is a picture of its
  own and gets its own `<block>_<i>` label. No content-hash dedup: the same
  expanded text can render differently in context (font size, `\textwidth`),
  so one PDF per use is the only safe answer.
- Only macros whose static read is what TeX uses at the use site are expanded
  (`demacro_utils.expandable_picture_macros`): not one defined more than once
  (in different scopes, or twice where the blocks are), nested in a macro body
  or option code (#1007's table-by-option shape), whose body names an `@`
  macro (a block cannot spell it), or that draws through one of those. Those
  are left alone -- the pre-#1006 behavior -- and named in a warning when a
  block uses them; the export's raw-TikZ warning then names the block. Note the
  externalize build's PDF *is* user-visible on the Polygon path (the packager
  ships it), so expansion must keep its meaning.
- `render.externalize_blocks` rewrites `\tikz[...]{...}` / `\tikz ...;` as the
  `tikzpicture` it is (`texsoup_utils.normalize_tikz_commands`), then labels.
  Pictures inside a definition's body are never labeled: they are templates.
- **Only labeled pictures are externalized (#1050).** `EXTERNALIZATION_PREAMBLE`
  turns externalization off at `\begin{document}`, and `label_tikz_pictures`
  wraps every labeled picture (the setter's own labels too) in
  `\tikzexternalenable ... \tikzexternaldisable{}`; substitution strips the
  markers first. TikZ externalizes by reading ahead for a literal
  `\end{tikzpicture}`, so anything that opens and closes a picture in different
  macros -- every tcolorbox since 6.3 (TL2025+; TL2024's 6.2 only for `enhanced`),
  a `\newenvironment` wrapping `tikzpicture` -- failed the whole compile.
- Labeling and substitution are **splices at TexSoup positions**
  (`label_tikz_pictures`, `substitute_labeled_tikz_pictures`), never a soup
  printed back: TexSoup prints `\def\foo#1{x}` as `\def\foo{#1}{x}`. Extents are
  read with `processing/tex_scan.py`, a leaf TeX scanner (control words, comments, balanced
  groups, definitions, `@` as a letter, sourcemap tags as blanks). The compile's
  externalization preamble goes in the same way (`inject_in_preamble_text`).
- Substitution decides per figure (`texsoup_utils.figure_placement`): **inline**
  (other content in its TeX paragraph, or a command's argument / an `\item`'s
  text, where a `center` could not go) becomes a bare `\includegraphics`;
  **display** (alone) is wrapped in a `center`; already placed (`center`,
  `figure`, `table`, `minipage`, `subfigure`, or after `\centering`) it is left
  bare. Paragraph edges are blank lines, `\par`, `\item`, `\caption`,
  sectioning and display environments, seen through `{...}` groups; the text
  between TexSoup items is read off the source because TexSoup drops
  whitespace (a lost newline is a lost paragraph break). Never use TexSoup's
  `.string` on a group here: it asserts unless the group is plain text.
- `export.get_substituted_statement_blocks` gives each inline figure its natural
  height (`size_inline_figures`, read off the PDF's `/MediaBox` by
  `processing/pdf_geometry.py`, in big points written as `pt`: CSS's `pt` is TeX's `bp`,
  and pandoc drops `bp`), which pandoc carries as `{height="..pt"}` so MOJ shows
  a button in a sentence at text size rather than at the 300-DPI raster's. The
  `.dpth` depth is not carried, so a baseline-aligned figure rides slightly high.
- `export.get_processed_statement_blocks` warns, naming the block, when a block
  still draws TikZ after all this (no target can show it). TikZ the template
  draws itself is not reported: it is not part of the statement text.

**Macro definitions from the compile (#1007).** `macros.json` no longer trusts a
static read: `render.compile_pdf(demacro=True)` collects the names statically,
injects `macro_meaning.inject_dump_hook` after `\documentclass` (an
`\AtEndDocument` `\immediate\write` of each name's `\meaning`, one per line, to
`macros.meaning`, main job only so TikZ's per-figure jobs leave it alone, and
allocating its `\write` stream only then and only when one is free), and
`macro_meaning.resolve` lets what TeX reported override the static body --
except for names the document *body* defines at its top level
(`macro_meaning.body_definitions`): the template runs the blocks in a group, so
by the end of the document a block's `\renewcommand{\vec}` is gone and TeX
would report the kernel's. A name TeX cannot answer for keeps its static
definition; that is silent when unambiguous and a warning, for names the
document uses, when the name had definitions in several scopes
(`MacroDefinitions.conflicts`) or the one picked is nested in another macro's
body or a `\DeclareOption` (`nested_in`). Static collection itself is a text
scan in document order (inputs merged where they are loaded), keeps `@` in
names and un-doubles nested `##` (never touching `\#`). Expansion skips
`\verb`/verbatim contents and the names `\let` binds.

**Two consumers, two layouts (#640, #642).** The Polygon upload uses
`FlatLayout`; the **MOJ packager** uses `SubtreeLayout` wrapped in a
`RasterizingLayout` (`packaging/moj/statement.py`), and is what proves the seam
is not Polygon-shaped. Two things it taught the layout:

- A **document dir may be constant** across samples. `{index}` stays *required*
  in `asset_roots[AssetScope.SAMPLE]` -- many files land in that directory, so a
  constant root really would collide entries from different samples -- but a
  document dir is not a destination, only the base a remap is computed against.
  MOJ needs a constant `docs` for both slots because `gen-problem-json.sh`
  renders every sample note with `--resource-path=<pkg>/docs` regardless of which
  sample it belongs to, even though the note *file* lives in `docs/notes/`.
- **Extension mangling is a layout concern**, not a post-processing one:
  `derive_remap` reads `place_asset`, so a `.pdf` -> `.png` rewrite has to happen
  in the layout or every reference keeps citing a file that is no longer there.

`markdown_export.py` converts a block from the Polygon TeX subset to
**pandoc-flavored Markdown** (via the pandoc JSON AST, clearing `Image` alt text
so MOJ's `implicit_figures` does not caption every figure "image"). MOJ renders
statements by running pandoc over them, so that dialect is the target rather than
a lossy fallback.

It also fixes up the TeX **before** pandoc runs, via `monospace_math.py`:
`rewrap_monospace_math` turns a monospace group holding math
(`\texttt{A $a_i$ $t_i$}`, `{\tt ...}`, `{\ttfamily ...}`) into a single math
span, `$\texttt{A}~a_i~t_i$`. pandoc reads
`\texttt` into a `Code` inline, which holds a *string* and so cannot contain a
`Math` node; given one it splits the group into siblings instead, dropping the
monospace and collapsing the separators to `<code></code>`, so MOJ shows the
reader `Aa_it_i`. It has to happen on the TeX, not on the AST: there the `Code`
a `\texttt` left is indistinguishable from the one a `\verb` left (same empty
attr), and the group boundary is already gone. Every other command in the subset
(`\textbf`, `\emph`, `\underline`, `\sout`, `\textsc`, `\text{sub,super}script`,
the size switches, `\href`) reads into a container node that nests `Math` fine
and is left alone; verbatim regions are skipped wholesale, and a group with
nested markup, display math or an unbalanced delimiter bails untouched. The
conversion is **not** scoped into `convert_to_polygon_tex`: Polygon renders real
LaTeX and handles the original correctly, so this is a pandoc fix on the pandoc
path, and the PDF build is unaffected.

`text_symbols.translate_text_symbols` runs right after it
(`markdown_export.prepare_tex_for_pandoc`), text mode only: math, verbatim,
comments and `\url`/`\href`/`\includegraphics` targets are copied untouched.

**What pandoc still drops is reported (#1013).** `convert_tex_to_markdown`
runs the TeX reader with `--verbose`, captures pypandoc's re-logged stderr for
that call only (detaching pypandoc's own stderr `StreamHandler`, which it
installs after its first uncaptured conversion and which would print every
`[INFO] Skipped` raw), and returns each `Skipped '<snippet>'` (deduped: the
reader backtracks and reports some twice) and every pandoc warning as a
`PandocDiagnostic`. `markdown_tex_config()` is the validator config for this
path: the Polygon subset plus `text_symbols.supported_names()`. Consumed by
`packaging/moj/statement_diagnostics.py`.

`monospace_math.py` is a **leaf module** — pure text in, text out, no rbx
imports — so it is exhaustively unit-tested without pandoc or a package on disk
(`tests/.../test_monospace_math.py`: rewrite and bail-out tables, a
wrapper × body-shape cross product, and four invariants asserted over every
case — idempotence, `$`/brace balance *preservation*, and that surrounding prose
is untouched). Those invariants are load-bearing rather than decorative: the
balance one caught the rewind bug where an unclosed group duplicated the text
before it.

**The block pipeline and asset resolution live in `export.py`, not in the Polygon
package.** They used to sit in `packaging/polygon/{statement_block_utils,upload}.py`,
where no other packager could reach them; `export.py` is the whole pipeline —
blocks → `resolve_assets` → `AssetLayout` → `derive_remap` →
`build_statement_bundle` — with every target-specific decision confined to a
layout. Stages 2–5 know only paths, so they are genuinely target-independent;
stage 1's final Polygon-TeX conversion is the one Polygon-flavored step, and it
is a parameter (`normalize=False` yields raw macro-expanded TeX). See
[`packaging/CLAUDE.md`](../packaging/CLAUDE.md#statement-export-bundle-rbxboxstatementsexportpy)
for the consumer-facing contract and
`docs/plans/2026-08-13-statement-export-bundle-design.md` for the design.
`polygon/statement_block_utils.py` now holds only `process_statements` /
`validate_statements` (the language-iteration + `validate_polygon_tex` driver),
importing `get_processed_statement_blocks` from `export` for its own use.

**Template contract (#590):** TikZ externalization depends on the statement
template. A block's or explanation's TikZ (or static image) is uploaded to
Polygon only if the template renders/`\subimport`s it. Body blocks
(legend/input/output/interaction/notes) render directly into the body, so their
figures always externalize; sample explanations externalize only when the
template `\subimport`s them. The bundled default/fallback preset
(`_problem-body.rbx.tex`) renders all blocks and subimports every explanation, so
default and contest-less-fallback uploads are referentially complete. Custom
standalone templates that omit an explanation subimport ship a dangling reference
by design — there is no runtime guard. Both separate-file
(`samples/<idx>.rbx.tex`) and inline (`explanation_<i>`) explanations are staged
carrying their `i_0` externalization label, so either source produces the figure
the upload references.

The **offline** Polygon packager (embedding PDFs in `problem.zip` /
`contest.zip`) is a separate follow-up (#583).

## Template context namespaces (design §4)

| Name | Contents | Where |
|---|---|---|
| `params` | the statement's own params | all renders |
| `vars` | problem/package vars (problem) or contest vars (contest) | all renders |
| `contest` | `title`, `blocks`, `contest.vars` | always |
| `problem` | `title`, `short_name`, `limits`, `profiles`, `groups`, `samples`, `blocks`, `import_dir`, `import_file` | problem renders |
| `problems` | list of the above (full) for a contest join; **metadata only** (title/short_name/limits/profiles/groups) for a document | contest join; documents |
| `lang`, `languages`, `keyed_languages` | env languages | all renders |

`problem.groups` yields `context.GroupView`s: attribute access proxies to the
`TestcaseGroup` model, but `g.vars` is the **group-resolved** var set
(`package.get_expanded_vars_for_group(g.name)`), not the raw `vars` override
declared on the group. A subtasks table must render inherited values for groups
that override nothing; exposing the raw block would render blanks instead. The
raw override is not part of the template surface, but it is not *blocked*: the
Jinja env is not sandboxed, so `g._group.vars` still reaches the model.

**Var shorthand (#630).** Every `vars` block's keys are *also* bound into the
namespace holding it, by `context._lift`: `\VAR{N.max}` == `\VAR{vars.N.max}` at
the root, `problem.N.max`, `contest.N`, and `g.N.max` on a `GroupView` (model
fields win there). Real namespace keys are merged last, so they win. Collisions
are rejected at load time by `fields.RESERVED_STATEMENT_VAR_NAMES` /
`check_reserved_statement_var_names` — one union checked on `Package.vars`,
`TestcaseGroup.vars` and `Contest.vars`, since package vars reach all three
scopes. The list is hand-written; **the drift test in
`tests/rbx/box/statements/test_context.py` fails if you add a namespace key
without reserving its name**. `ContestStatement.date`/`location` were dropped in
the same change — nothing read them, and reserving those names would have broken
the bundled preset, which (like every template) carries a contest's date in vars.

Per-sample handles: `sample.input`/`output` (root-relative), `sample.dir` +
`sample.explanation_file` (base-relative `\subimport`), `sample.interaction.chunks`.

## Polygon integration (`polygon_utils.py`)

Helpers extracting/validating statement sections for Polygon upload
(`convert_to_polygon_tex`, `validate_polygon_tex`, `PolygonTeXConfig`) — consumed
by the S12 export path (see "Statement export" above), which applies them as
`export.py`'s optional `normalize` step.
