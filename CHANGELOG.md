## 2.9.0 (2026-11-29)

### Feat

- **tempdirs**: keep rbx temp files in the problem and global caches (#1056)

### Fix

- **sandbox**: remove sandbox boxes and probe dirs when a run fails (#1054)

## 2.8.4 (2026-11-29)

### Fix

- **tooling**: make polygon package conversion work end to end (#1053)

## 2.8.3 (2026-11-28)

### Fix

- **cms**: skip the Polygon statement block export under --cms (#1049)

## 2.8.2 (2026-11-21)

### Feat

- **cms**: package fanout communication problems for CMS (#1047)

## 2.8.1 (2026-11-21)

### Feat

- **presets**: accept any language from language-agnostic templates

## 2.8.0 (2026-11-17)

### Feat

- fanout communication problems (N processes, one interactor) (#1046)

## 2.7.0 (2026-11-16)

### Feat

- **presets**: share one icpc.sty across bundled presets, add spanish (#1038)
- **graders**: stop shipping rbx.h to CMS and lint its include order (#1037)

### Fix

- **cms**: ship a stub check.cpp so the importer's compile cannot fail (#1041)
- **moj**: download submissions awaiting manual review (#1034)

### Perf

- **grading**: tee interactive pipes in chunks instead of bytes (#1036)

## 2.6.4 (2026-11-07)

### Feat

- **moj**: move runs and pick up to extensions.moj.calibration (#1032)
- **moj**: add extensions.moj.package.serial to judge a package serially (#1031)

### Refactor

- **moj**: make extensions.moj.calibration.serial a plain boolean (#1033)

## 2.6.3 (2026-11-07)

### Feat

- **time**: add --run-pass to run only the passing rest after the estimate (#1030)

## 2.6.2 (2026-11-07)

### Feat

- **time**: show a per-solution times table before the limits table (#1028)
- **moj**: add extensions.moj.calibration.serial for serial testrun timing (#1026)
- **time**: add --force-calibration to recalibrate an unchanged package (#1024)

### Fix

- **time**: colour the solution times table by expected outcome (#1029)
- **moj**: run a solution's serial rounds back to back and label them (#1027)
- **time**: show the last run beside a profile only when both used the same runner (#1023)

### Perf

- **moj**: pin the calibration probe's cap without TLMOD sums (#1025)

## 2.6.1 (2026-11-06)

### Feat

- **time**: keep --run-all verdicts in the limits profile and show them in the editors (#1022)

### Refactor

- **time**: concise limits table captions and Source cell (#1021)

## 2.6.0 (2026-11-06)

### Feat

- **vscode**: time profile view and editor (#1020)

## 2.5.3 (2026-11-06)

### Feat

- **moj**: let the Interaction section stand in for empty Input/Output (#1019)
- **contest**: imply the contest variant when only one applies (#1018)

### Fix

- **moj**: report a calibration compile error as CE, not incomplete (#1017)

## 2.5.2 (2026-11-05)

### Feat

- **moj**: translate dropped TeX symbols, report what pandoc loses, strict mode (#1015)
- **moj**: show the judge time per solution on rbx run (#1014)
- **moj**: judge by CPU time and add extensions.moj.unifiedTimeLimit (#1010)

### Fix

- **moj**: ship the interaction and scoring blocks in the MOJ statement (#1016)
- **statements**: export macro-drawn TikZ and run-time macro definitions (#1008)

## 2.5.1 (2026-11-02)

### Feat

- **timing**: add fastestToTimeLimit multiplier (#1002)

### Refactor

- **timing**: drop the Kattis remark from the fastestToTimeLimit line

## 2.5.0 (2026-11-02)

### Fix

- **moj**: pool split-judge calibration evidence per category (#997)
- **sandbox**: stop docker agent work once the host is gone (#999)
- **sandbox**: wake docker slot waiters instead of polling (#998)

## 2.4.0 (2026-11-02)

### Feat

- **sandbox**: serve docker execution slots by per-problem priority (#996)
- **sandbox**: run programs in an opt-in docker container (#990)
- **time**: record per-solution timings and show them in rbx time --edit (#989)
- **time**: add rbx time --edit to tune an estimated profile by hand (#988)
- **contest**: add --parallel to rbx each and rbx on (#986)
- **runners**: default to the moj runner for the moj profile (#985)
- **moj**: calibrate --calibrate packages by MOJ's Kattis method (#984)
- **moj**: parallel rbx run, and rbx time through MOJ's Kattis calibration (#983)
- **moj**: run interactive problems on the MOJ remote runner (#982)

### Fix

- **sandbox**: run one program at a time in the docker container (#992)
- **moj**: judge slow solutions under the cap, estimate any strategy from one calibration (#987)

## 2.3.4 (2026-10-31)

### Feat

- **issues**: scope ignore rules to one solution, file, group or test (#981)
- **issues**: report duplicate tests and unhit validator bounds as issues (#979)
- **issues**: report every compile warning and linter message once (#978)
- **issues**: add issue codes, ignore lists and tunable thresholds (#977)
- **testset**: let tests be marked as intentionally duplicate (#976)
- **presets**: declare symlinks a preset creates in new packages (#966)
- **presets**: add a bundled olympiad preset with random grader secrets (#964)
- **packaging**: set CMS checker and manager compile flags per language (#962)
- **graders**: C++ graders for function-call problems (Polygon + CMS) (#959)
- **scoring**: partial points with quitp, min and sum groups (rbx, Polygon, CMS) (#954)
- **packaging**: build a problem-less CMS contest in Italian YAML format (#957)
- **packaging**: configure CMS contest and task settings in env and contest (#951)
- **scoring**: configure group dependencies under points scoring (#947)
- **packaging**: --cms flag to import polygon packages into CMS, interactive included (#945)
- **packaging**: solutions, sample flags and points in the polygon zip (#942)

### Fix

- **cms**: close five gaps between rbx and CMS judging (#975)
- **packaging**: carry points scoring to every judge or refuse it (#974)
- **graders**: frame hand-written answers and link ad-hoc solutions (#973)
- **scoring**: fix negative sum shares and score rounding drift (#972)
- **graders**: keep grader framing intact under sync_with_stdio(false) (#967)
- **grading**: never change a stored file's mode, and build public once (#963)
- **packaging**: refuse a statement-less contest before building for polygon (#950)

## 2.3.3 (2026-10-23)

### Fix

- **deps**: require typer>=0.20.0 (#940)

## 2.3.2 (2026-10-17)

### Feat

- **vscode**: collapse/expand all and a testcases-as-tiles layout in the run view (#937)

## 2.3.1 (2026-10-17)

### Fix

- **vscode**: confine eager rbx calls to the focused contest or problem (#936)

## 2.3.0 (2026-10-16)

### Feat

- run past invalid testcases from the VS Code extension (--on-invalid=warn) (#935)
- **vscode**: Assets view (across problems / by problem) backed by rbx assets listing (#934)

### Fix

- **vscode**: show the statement preview button for every statement, as rbx resolves them (#933)

### Perf

- **statements**: incremental pdflatex and faster startup for rbx st b (#932)

## 2.2.0 (2026-10-15)

### Feat

- **vscode**: build statements for the preview without validating samples

### Fix

- **build**: keep vscode build outputs out of the sdist

## 2.1.2 (2026-10-15)

### Fix

- **vscode**: install npm deps from the lockfile before building the vsix

## 2.1.1 (2026-10-15)

### Fix

- slight syntax fix

## 2.1.0 (2026-10-15)

### Feat

- promote any test into any testplan or glob group, from the CLI and VS Code (#931)
- **cli**: capture interactive pipes by default (#927)
- **vscode**: ad-hoc runs (rbx irun) in the Run view and from the editor (#926)
- **vscode**: testplan lenses — generate, validate, run and promote one test (#925)
- **vscode**: stress testing UI with persisted findings (#924)
- **vscode**: statement PDF preview with rebuild-on-save and LaTeX diagnostics (#919)
- **vscode**: start rbx build/run from the editor in a visible terminal (#918)
- **vscode**: show time and memory against each solution's own limits (#917)
- **vscode**: interaction transcript channel, interactor and checker stderr (#915)
- **moj**: judge interactive problems with rbx's own driver (BOCA's pipe.c), and fix pipe.c SIGPIPE (#900)

### Fix

- **statements**: use hand-written sample .interaction files in the statement (#930)
- **presets**: store symlinked problem libraries in the contest's .local.rbx (#929)
- **vscode**: version hint, MLE_OR_RTE, buildDir repointing, refresh races, half-written report (#914)
- **moj**: report a crashed interactive contestant as runtime error (#899)
- **interactive**: never blame the solution for the interactor's own limits (#898)
- **sandbox**: drain the interactor's output once the solution exits (#897)
- repair the test suite after the 2.0.0 bump, and two session-wide test leaks (#890)
- **moj**: make --language and statement slot placement explicit (#896)

### Perf

- **vscode**: make artifact refreshes incremental (#916)

## 2.0.0 (2026-10-10)

### Feat

- **statements**: multi-language presets, --languages and rbx lang (#872)
- **schema**: add a TLE_OR_MLE expected outcome (#883)

### Fix

- **lang**: edit languages that come from a <<: !include_deep fragment (#888)
- **checkers**: blame the interactor when the solution dies of SIGPIPE (#885)
- **moj**: catch up with mojtools' sample gate, tags and JVM locale (#880)

## 1.6.2 (2026-10-03)

### Feat

- **packaging**: align MOJ interactor lines in their own column (#879)

## 1.6.1 (2026-10-02)

### Feat

- **packaging**: package interactive problems for MOJ (#876)

## 1.5.0 (2026-10-02)

### BREAKING CHANGE

- `.envrc` and `.envrc.local` are no longer read by rbx;
move those variables to `.env`/`.env.local` (or keep using direnv, which
exports them into the shell environment anyway).

### Feat

- **summary**: show saved limits profiles in the contest summary (#871)
- **vscode**: ship the demo contest used for manual testing in vscode/demo (#869)
- **packaging**: ship MOJ statements in every language it supports (#868)
- **boca**: move compilation flags onto each language's boca extension (#867)
- **tooling**: configure a DOMjudge server from env.rbx.yml (#863)
- **issues**: add a sanitizer-finding detector (#864)
- **issues**: migrate the too-much-stderr check to a detector (#862)
- **runners**: cache DOMjudge judgements and uploads across runs (#859)
- **runners**: add a DOMjudge remote runner (#857)
- **packaging**: package communication problems for DOMjudge (#856)
- **packaging**: add DOMjudge problem packager (#598)
- **scripts**: add a one-command local DOMjudge test server (#853)
- **issues**: add config-level checks as a second detector family (#846)
- **crash**: write a report file when rbx crashes (#849)
- **contest**: share config between contests with !include fragments (#831)
- **issues**: add `rbx issues` and `rbx contest issues` (#834)
- **contest**: run `rbx on`/`rbx each` inline with --inline (#842)
- **timing**: checksum what a time limit was estimated from (#832)
- **vscode**: badge statement vars of a named test group (#833)
- **vscode**: show expanded var values inline in statements (#803)
- **moj**: refuse packages whose secret tests mojtools would leak (#821)
- **grading**: cap the address space of programs on Linux (#818)

### Fix

- **polygon**: stop the TeX converter from duplicating environment args (#875)
- **packaging**: do not judge solutions on a samples-only build (#866)
- **packaging**: stop leaking absolute setter paths into packages (#858)
- **docs**: stop committing the generated CLI reference (#852)
- **ui**: stop mouse text selection from crashing the explorer screens (#851)
- **crash**: report crashes that happen inside the textual apps (#850)
- **stress**: report a missing solution in a finder cleanly (#848)
- **schema**: tolerate unknown fields in a limits profile (#841)
- **moj**: read reran testcases and tolerate CE/NT verdicts (#827)
- **polygon**: retry and rate-limit requests when the API throttles (#830)
- **polygon**: rename sources to names Polygon keeps verbatim (#829)
- **polygon**: upload empty tests with a placeholder input (#828)

### Refactor

- **utils**: consolidate .envrc loading into .env (#861)

## 1.4.2 (2026-08-29)

### Fix

- qfix for MOJ: set STOPWHEN_TLE=n for non-probe pacakge

## 1.4.1 (2026-08-29)

### Feat

- **time**: judge the remaining solutions at 2*TL, like rbx run (#815)
- **grading**: warn when a configured stack limit cannot be honored (#816)
- **time**: carry -b and --keep-checker-stderr into rbx time and rbx preship (#814)

### Fix

- **statements**: allow building contest documents by name (#820)

## 1.4.0 (2026-08-29)

### Feat

- **time**: run the remaining solutions with --run-all, and add rbx preship (#813)
- **grading**: honor the configured stack limit on linux (#799)
- **moj**: calibrate uploaded packages on every judge (#811)
- **ui**: persist each/on command panes and let runs be resumed (#806)
- **run**: add --benchmark to rbx run and rbx irun (#802)

### Fix

- **statements**: rewrap monospace math before pandoc for MOJ (#809)
- **moj**: map MOJ's full per-test verdict vocabulary (#812)
- **moj**: package problems with no samples instead of refusing them (#805)

### Refactor

- **packaging**: prefix the contest variant in the package basename (#798)

## 1.3.2 (2026-08-28)

### Feat

- **cli**: accept extra compiler flags in rbx compile (#791)

### Fix

- **contest**: propagate the contest selection to spawned commands (#794)

## 1.3.1 (2026-08-26)

### Fix

- **validators**: do not report hit bounds for partial builds (#790)
- **moj**: diagnose a bash too old to run the CLI (#787)
- **deps**: silence compiler warnings from the python scanner (#786)

## 1.3.0 (2026-08-25)

### Fix

- **moj**: quote the contestant's file name in the jail scripts (#780)

### Perf

- **cli**: register Typer commands lazily (#785)
- **cli**: keep prompt_toolkit off the import path of every command (#784)
- **cli**: defer the iso639 import out of module scope (#782)
- **cli**: defer the BOCA scraper stack out of the CLI import path (#781)
- **cli**: keep the symlink check off the startup path (#783)
- **cli**: defer textual imports out of module scope (#779)

## 1.2.7 (2026-08-25)

### Feat

- **vscode**: run visualizers on demand from the extension (#776)

### Fix

- **deps**: raise requests floor to 2.34 to silence chardet warning (#777)

### Perf

- **moj**: cache the submission listing between downloads (#778)

## 1.2.6 (2026-08-24)

### Feat

- **moj**: switch to inline statement images as base64 (#774)
- **moj**: download a contestant's submission with `@moj/<contest>/<id>` (#772)
- **moj**: fill the package author from vars.author (#770)

### Fix

- **moj**: always calibrate after `rbx package moj --upload` (#773)
- **moj**: rename java sources to their public class in the jail (#771)

## 1.2.5 (2026-08-24)

### Feat

- **moj**: add `--reference-only` to `rbx package moj` (#769)

## 1.2.4 (2026-08-24)

### Feat

- **moj**: add `rbx tooling moj summary` (#765) (#768)

## 1.2.3 (2026-08-24)

### Feat

- **moj**: derive the submission whitelist from env.rbx.yml (#761) (#764)
- **vscode**: head each contest variant's block with its id (#763)
- **vscode**: render HTML visualizations in a panel instead of as source (#756)
- **moj**: add `--upload` to `rbx package moj` (#757)

### Fix

- **moj**: stop warning about math in sample explanations (#762) (#766)
- **contest**: scope contest build output per variant (#758)
- add moj-id to gitgnore in presetse

## 1.2.2 (2026-08-24)

### Fix

- **vscode**: honor the preset's buildDir instead of assuming build/ (#743)

## 1.2.1 (2026-08-24)

### Feat

- **vscode**: give the extension an rbx-logo icon (#742)
- **timing**: add --dry to rbx time to rehearse without writing (#740)

## 1.2.0 (2026-08-24)

### BREAKING CHANGE

- `rbx on A-C` no longer selects a range; write `A..C`.
- `rbx package moj` now emits the mojtools format and no
longer accepts `--for-boca`; interactive (COMMUNICATION) problems can no
longer be packaged for MOJ, since MOJ's arbiter protocol is unlike a testlib
interactor and needs its own design.

### Feat

- **vscode**: surface sanitizer warnings in the run view (#734)
- **checkers**: add --keep-checker-stderr to persist full checker output (#737)
- **testset**: validate statement-only testcase files on demand (#733)
- **vscode**: add a Tests view for the built testset (#727)
- **vscode**: run the extension under development from any terminal (#729)
- **ui**: copy all output and select it with the keyboard in the command pane (#723)
- **contest**: select problems by name and folder in `rbx on` (#721)
- **vscode**: ship the editor extension and add rbx vscode install (#712)
- **contest**: queue several commands per problem in `each` and `on` (#708)
- **cli**: let `rbx run`/`irun` pick a limits profile too (#710)
- **runners**: let `rbx run` pick a custom runner too (#702) (#704)
- **timing**: warn when a derived limit denies a group's own solutions (#701)
- **runners**: let a backend say what it is doing on the solution header (#698)
- **run**: draw a solution as one live block with a wall clock (#697)
- **runners**: measure time limits on the MOJ judge park (#692)
- **timing**: split rbx time into estimation and validation phases (#696)
- **timing**: pull inferenceTimeout up to the timing level (#694) (#695)
- **vscode**: open a testcase into two panes with a detail card (#691)
- **vscode**: show one problem at a time in the run view (#690)
- **vscode**: surface compilation findings in the run view and Problems panel (#688)
- **vscode**: open a solution's source from the run view (#684)
- **packaging**: pin MOJ time limits with TLOVERRIDE (#685)
- **vscode**: say what a solution is declared to do while you edit it (#683)
- **vscode**: warn about double TL in the run view (#678)
- **vscode**: badge declared solutions and roles in the explorer (#682)
- **packaging**: pin MOJ time limits from the moj limits profile (#665)
- **vscode**: colour the score the way the console colours it (#675)
- **vscode**: let a setting choose how much of a solution path a row shows (#674)
- **vscode**: replace the run tree with a webview (#672)
- **vscode**: give each verdict its own icon in the run view (#664)
- **vscode**: summarize run tree nodes, and move the verdict logic into rbx (#25) (#651)
- **run**: add a --fail-fast/--ff flag to rbx run (#648)
- **vscode**: add the extension skeleton and run tree (#25) (#650)
- **timing**: abort a solution once it hits the inference timeout (#647)
- **packaging**: build markdown statements for the MOJ packager (#642)
- **timing**: infer time limits from Kattis-like ratios (#643)
- **packaging**: add a moj-next packager (#637)

### Fix

- **visualizers**: write visualizations as real files, not symlinks (#738)
- **libraries**: keep testlib when a preset declares no libraries (#735)
- **grading**: stop charging sandboxed programs the parent's memory (#726)
- **ui**: keep copied pane output byte-for-byte (UTF-8 clipboard + cell-correct cursor) (#728)
- clear six root causes behind the CI test failures (#719)
- **statements**: isolate statement build failures (#705) (#711)
- **ui**: reserve the command pane's scrollbar gutter (#707)
- **ui**: size hidden command panes so their output is not mangled (#706)
- **cache**: make cache directories safe to share between processes (#703)
- **validators**: report hit bounds for samples-only packages (#686)
- **vscode**: tell the two declaration layers apart in the run view (#673)
- **cache**: validate every hashed output in is_artifact_ok (#662)
- **solutions**: use a valid rich color for the OLE verdict (#638)

### Refactor

- **moj**: stop announcing testrun cache hits (#709)
- **statements**: extract a reusable statement export bundle (#640)
- **packaging**: replace the moj packager with the moj-next one (#641)

### Perf

- **run**: memoize the saved limits profile on file contents (#663)
- **run**: cut warm run-phase overhead by ~27% (#655)
- **cache**: stop re-deriving what a cache hit already knows (#654)
- **tests**: cut the tests/rbx suite from 196s to 60s (#649)

## 1.1.0 (2026-08-12)

### BREAKING CHANGE

- a top-level var named after a statement template name
(title, name, score, limits, ...) is now rejected; rename it or nest it
under a non-reserved key.
- `date` and `location` are no longer contest statement
fields; declare them as contest vars and read them as \VAR{contest.date}.

### Feat

- **release**: confirm bumps and allow forcing the increment (#636)
- **statements**: support shorter syntax for vars in statements (#632)
- **schema**: restrict outcomePerGroup to points-scored problems (#631)
- **presets**: problem template variants (#264) (#614)
- per-group vars for validators (#619)
- **schemas**: versioned JSON schemas with min_version-pinned URLs (#617)
- **header**: accept variable path segments in getVar (#616)
- **docs**: generate asciinema recordings from committed specs (#610)
- **schema**: expected outcomes per testgroup for solutions (#608)

### Fix

- **header**: serve getVar for every built-in integer spelling (#635)
- **cli**: exit non-zero when build, run or verification fails (#628)
- **solutions**: surface the dropped soft-TLE double TL warning (#627)
- **stressing**: support general paths in finder expressions (#622)
- **presets**: bump default min_version to 1.0.0 (#613)
- **schema**: compare solution outcome against ExpectedOutcome (#611)

### Refactor

- **solutions**: drop the unreachable FullRunReporter (#607) (#629)

## 1.0.0 (2026-07-19)

### BREAKING CHANGE

- env.rbx.yml files using `bocaLanguage`, env-level
`extensions.boca.languages`, `maximumTimeError`, or relying on the implicit
BOCA `template` fallback now fail to load. See the "Migrating to rbx v1"
guide.

### Feat

- **testset**: subgroup-level @testgroup filtering in generator scripts (#600) (#604)
- **testset**: problem-level generatorScript default (#599) (#602)
- **statements**: explicit assets field for Polygon statement resources (#595) (#596)
- **statements**: contest-less default-template fallback (S15, #571) (#593)
- **contest**: configurable problem label in rbx on/each command app (#585)
- **completion**: dynamic completers for run/irun/stress/on + shared flags (#575) (#576)
- **ui**: test-list filtering + fancy search box (#548) (#553)
- **ui**: show main solution badge in run-explorer (#551)
- **ui**: dock run-mode testcase metadata as a toggleable footer (#404) (#539)
- **linters**: block generators from depending on rbx.h (#545)
- **ui**: show visualizer errors in a dismissible modal (#541)
- **presets**: registry of presets with picker (#535) (#536)
- **presets**: preset-declared, versioned downloaded libraries (#392) (#534)
- **boca**: remove legacy BOCA env fields for v1 + migration guide (#471) (#533)
- sandbox dir mirroring Phase 2 — executionFiles + auto-expansion (#524) (#528)
- **stress**: promote tests and stress findings to manual tests (#442) (#521)

### Fix

- **release**: scope pyproject version_files to the version line
- **statements**: depend-on-template polygon TikZ externalization (#590) (#603)
- **packaging**: thread testcase entries through polygon upload (#591) (#594)
- **statements**: polygon upload audit fixes (#589 findings #1, #3, #4) (#592)
- honor java + kotlin group in preset infosheet
- rename problem sheets in preset
- **completion**: dedupe command/option aliases to one candidate (#578)
- **ui**: show empty-state when run explorer finds no skeleton (#555)
- **ui**: handle invalid YAML gracefully in rbx ui instead of crashing (#543)
- **polygon**: escape upload error comments and warn on truncation (#540)
- derive package/preset name from path basename in create commands (#537)

### Refactor

- **statements**: delete unused v1 build code (#580) (#587)
- **timing**: collapse get_solution_limits family (#351) (#552)
- **contest**: consolidate build folders with problems (#353) (#544)
- **cache**: rename .box cache directory to .rbx (#542)
- **grading**: replace is_*_command aliases with command_kinds (#532)

### Perf

- **completion**: fast static-spec shell completion (#333) (#573)

## 0.38.0 (2026-06-04)

### Feat

- **irun**: --merge-stderr/-e flag for true line-order stderr interleave (#517) (#519)
- **presets**: make the default preset lean (#413) (#515)
- **timing**: share run/time reports to clipboard (#388) (#518)
- **irun**: show solution stderr in irun (#266) (#516)
- **timing**: force relative time limits in the rbx time picker (#512) (#514)
- **timing**: add increment to group relative timings (#511) (#513)
- **timing**: highlight time figures in the limits table (#508) (#509)
- **timing**: always show base time limit as leading table row (#507)
- **timing**: render current limits as a table in rbx time (#505)
- **timing**: explain DEFAULTED below limits table (#502) (#503)
- **timing**: live timing-table preview during group selection (#500) (#501)
- **timing**: language groups for time-limit estimation (#497) (#499)
- configurable per-language wall time limits (#490) (#498)

### Fix

- reformat groupings in default preset
- reduce default wall time increment in preset
- remove success message for time limit
- **boca**: emit exact fractional time limits, deprecate rounding (#494) (#496)
- **boca**: map cc/cpp alias to rbx language for limit lookup (#493) (#495)

## 0.37.1 (2026-05-29)

### Fix

- hack around wall time for maratona mineira
- fix unmatch slow verdict check
- ensure too slow/too fast message do not appear when solution TLs but is INCORRECT os similar

## 0.37.0 (2026-05-27)

### Feat

- **grading**: guide macOS users when C/C++ compiler is not found (#408) (#487)
- **ui**: replace footer keybinding bar with '?' help panel (#482) (#484)
- **linters**: add per-file linter suppression directive (#481)
- **linters**: group repeated linter warnings by message (#480)
- **linters**: built-in linter framework + side_effect C++ linter (#477)

### Fix

- remove timeout from latex command
- add testlib to default preset (linting)

## 0.36.0 (2026-05-23)

### Feat

- support root repo and path args in activate-venv
- **ui**: Vim-style hjkl navigation in rbx ui (#475)
- **statements**: multi-language sample explanations via .rbx.tex blocks (#473)
- **boca**: multi-language mapping for cc/cpp aliasing (#453) (#472)
- **contest**: add 'rbx contest add_variant <id>' scaffolding command (#449)
- -p/--profile for statement builds (#456) (#470)

### Fix

- add to interactive boca scripts too
- add chown -R to every boca script
- **box**: avoid crash when a solution's run command is missing (#474)

## 0.35.1 (2026-05-18)

### Fix

- parenthesize multi-exception handlers for py3.10 compat (#469)

## 0.35.0 (2026-05-18)

### Feat

- **contest**: show problem name in `rbx on` and `rbx each` (#467)

### Fix

- **build**: loosen requires-python to >=3.10 (#468)
- add pypy option to default env
- add c++20 as default for cpp

## 0.34.1 (2026-05-18)

### Fix

- **ui**: keep entry list aligned with OptionList after dividers (#465)

## 0.34.0 (2026-05-18)

### Feat

- **statements**: render interaction chunks in default preset (#461)

### Fix

- **package**: make get_digest_as_string cache loop-agnostic (#463)
- **statements**: tighten vspace below interaction chunk content
- **statements**: remove extra gap below interaction chunk boxes
- **statements**: stop merge_interaction_entries from mutating input (#459) (#460)

## 0.33.0 (2026-05-16)

### Feat

- **sanitizers**: show per-file warning summary in stack report (#446) (#457)
- show skip reason in compilation LiveTasks (#448) (#452)
- clearer 'executable not found' errors (#374) (#451)
- show WARNINGS in compilation LiveTasks (#397) (#447)
- add tgen as a default include (#445)
- **contest**: multi-contest dispatcher mode (#433)
- **tests**: YAML-driven e2e test framework (#421)
- **generators**: detect non-deterministic generators by re-running (#417)
- **packaging**: add --upload-tests-raw flag to polygon upload
- **packaging**: dispatch raw testcase upload from upload_problem
- **packaging**: add raw testcase upload path
- **packaging**: add raw test pre-flight validator
- **packaging**: add raw-test path resolver and size limit
- **yaml**: wrap pydantic validation errors with caret diagnostics
- **yaml**: wrap YAML syntax errors with caret diagnostic
- **yaml**: render caret diagnostic blocks for validation errors
- **yaml**: dedupe and fold union noise in pydantic errors
- **yaml**: format loc tuples as readable dotted paths
- **yaml**: widen caret span to scalar values in locate
- **yaml**: anchor locate caret on first map key when walk fails
- **yaml**: locate top-level scalar fields in source
- **yaml**: bootstrap yaml_validation module skeleton
- **schema**: require unique testcase subgroup names per parent
- **schema**: require unique testcase group names
- **statements**: expose groups accessor in problem jinja kwargs
- **statements**: add JinjaGroupsGetter for name-keyed group access
- **contest**: wire problem folder validation into find_contest_package
- **contest**: validate problem folders contain problem.rbx.yml
- **contest**: validate that problem folders exist on contest load
- **presets**: wire variable expansion into preset installation
- **presets**: add _collect_expansions for user-prompted replacements
- **presets**: add _expand_content for needle replacement in preset files
- **presets**: add _should_expand_file for expansion safety checks
- **presets**: add validation for VariableExpansion prompt requirement
- bump python to 3.14

### Fix

- **statements**: strip \titleformat/\titlespacing before TexSoup parse (#458)
- **irun**: honor testcase entry validators in irun -t (#405) (#450)
- add a gitignore to claude worktrees
- **ui**: resolve .eval paths via the actual on-disk stem (#418) (#429)
- **grading**: make AsyncFileLock acquire/release atomic on the event loop (#428)
- **grading**: migrate FileLock to AsyncFileLock for asyncio safety (#394) (#420)
- **grading**: pin alarm-thread monitoring to (pid, create_time) (#427)
- **yaml**: use except Exception in defensive locate fallbacks
- fix typo
- **presets**: guard against None from questionary in _collect_expansions
- update classifier version
- stick to py3.14

### Refactor

- **presets**: use load_yaml_model for preset configs
- **limits**: use load_yaml_model for limits profiles
- **env**: use load_yaml_model for env.rbx.yml
- **contest**: use load_yaml_model for contest.rbx.yml
- **package**: use load_yaml_model for problem.rbx.yml

## 0.32.0 (2026-03-18)

### Fix

- propagate problems of interesting based on which problems passed building/validation before statement building
- improve menu phrasing
- fix several issues in limits_editor.py
- remove group-specific scoring from run selection in ui
- add score to entries in rbx ui
- add styling to sxs solution selector
- add headers to testcase entries in ui
- improve highlighted colors of listviews and optionlists
- migrate from ListView to OptionList in a few UI components
- fix run_ui issue with solution markup
- print scoring in detailed view
- **ci**: remove .x suffix from python version matrix

## 0.32.0rc1 (2026-03-16)

### Fix

- improve console phrase
- use console style markup instead of custom markup
- improve score markups
- add scoring to reporters
- change outcome report signature
- fix color of ANY solutions
- add bits to force preset installation from resources
- run generation before skeleton construction in irun
- use generation metadata repr in rbx ui list views
- use expand_markup in rbx ui
- improve reprs of testcase entries
- make reporters use entries instead of indices (at least in most places)
- fix non determinism in validators.py
- fix duplicate order determinism in generators.py
- add python classifiers to toml
- fix flag conflict in irun
- support remote expressions inside finder expressions
- ensure @ can be part of solution token in finder parser
- print reference solution in stress
- add option to set reference solution in stress tests
- add locks around preprocessed paths
- remove unnecessary updates
- add signal hooks to AsyncStreamer
- add AsyncStreamer to simplify executor code
- bind type of LiveTask
- fix spinner jittering
- create scheduled future for AsyncGenerator
- add slow spinner to LiveTasks
- add ability to hide rendered tasks in LiveTasks
- add status messages to LiveTasks
- remove references to dumping in LiveTasks
- put other Lives on hold on LiveTasks kicks in
- show cropped version of the compilation error for solutions
- improve compilation live view with panels
- make live tasks vertical overflow visible
- validate testcases in parallel
- make testcase generation and output generation run in parallel

### Refactor

- refactor skeleton to include GenerationTestcaseEntries
- move live_tasks to parallel folder

## 0.32.0rc0 (2026-03-13)

### Feat

- make generator and solution compilation run in parallel with threads

### Fix

- improve async executor to run done callback immediately
- add live tasks
- ensure run_communication yields in steps.py
- add async executor
- ensure compile_item is now async
- ensure sandboxes are created when needed
- add filelock to DependencyCache
- add lock to FilesystemStorage
- add filelock to FileCacher
- add validation for "input" name in BOCA package
- ensure pipes are only captured for samples and when -cp is specified
- modify color of OLE in markup verdict
- add pipesize param to programs
- update upgrade command
- use better EOF delimiters in boca bash scripts
- stop copying solutions into boca package

## 0.31.10 (2026-03-07)

### Fix

- implement the judging time bit, but do not show it for now

## 0.31.9 (2026-03-06)

### Fix

- fix checker in stress tests
- improve error handling in polygon upload
- add \mbox as unwrap command in polygon

## 0.31.8 (2026-03-05)

### Fix

- add boca submitter
- add serial to kotlin
- add GC serial to java
- remove binary limit for java
- increase boca compilation binary limit for c
- increase size of c++ compiled binaries

## 0.31.7 (2026-03-04)

### Fix

- capture pipes depending on flag on interactor codeitem
- capture pipes selectively during output generation

## 0.31.6 (2026-03-04)

### Fix

- enclose problem full name during packaging around quotes
- stop printing dir tree when building statement

## 0.31.5 (2026-03-03)

### Fix

- fix issue with rbx.h caching

## 0.31.4 (2026-03-03)

### Fix

- fix verbatim on interaction changes

## 0.31.3 (2026-03-03)

### Fix

- fix gcc math linkage in rbx

## 0.31.2 (2026-03-03)

### Fix

- fix relative paths on run

## 0.31.1 (2026-03-03)

### Fix

- fix issue stack

## 0.31.0 (2026-03-01)

### Feat

- **contest**: allow `rbx each` with no arguments

### Fix

- **ui**: consolidate shell input notifications into single toast

## 0.30.0 (2026-02-28)

### Feat

- **ui**: add limits profile editor screen
- pass profiles to statements
- **ui**: enable vertical scrollbar on command terminal pane
- **ui**: add ctrl+y copy shortcut for terminal text selection
- **ui**: add TaskQueue class for command scheduling
- **ui**: improve command app keyboard navigation and focus management
- **ui**: wire context menu into command input submission
- **ui**: add TabSelectorModal screen for selecting tabs
- **ui**: add Menu floating overlay widget

### Fix

- ensure boca profile is required in boca packager
- **ui**: prevent terminal state corruption when command pane is hidden
- ensure task queue in command app can handle different tasks with different exclusiveity modes efficiently
- **ui**: use 'c' instead of enter for tab selector confirmation
- **ui**: rename Menu.Selected to OptionSelected to avoid shadowing ListView.Selected
- **ui**: add bounds/dismissed guards to menu and update test __main__
- ensure terminal colors are nice

### Refactor

- **summary**: extract testable pure functions and fix bugs
- **ui**: simplify command_app.py
- **ui**: integrate TaskQueue into rbxCommandApp
- **ui**: replace buttons with keyboard shortcuts in TabSelectorModal

## 0.29.2 (2026-02-25)

### Fix

- add a few fixes to rbx on

## 0.29.1 (2026-02-25)

### Fix

- add placeholder as prefix in input box

## 0.29.0 (2026-02-25)

### Feat

- **ui**: add tabbed command queuing and input box to command app
- create command app

### Fix

- make rbx on run in non-ui mode when only a single problem of interest
- **ui**: enforce sequential execution for user-initiated commands in command app
- **ui**: add border to CommandPane in command app

### Refactor

- **ui**: replace LogDisplay with vendored Toad CommandPane

## 0.28.2 (2026-02-24)

### Fix

- ensure hash duplication warnings point to metadata
- add flag to compile all assets
- ensure warnings are parsed correctly after ansi code stripping

## 0.28.1 (2026-02-23)

### Fix

- handle BraceGroup and escaped dollar in polygon TeX validation

## 0.28.0 (2026-02-23)

### Feat

- ensure polygon blocks come directly from statement building and preprocess+validate them
- add JSON serialization for MacroDefinitions
- add expand_macros with iterative hybrid TexSoup + text replacement
- add collect_macro_definitions with recursive file traversal
- add extract_definitions for parsing macro definitions from TeX
- add MacroDef and MacroDefinitions data model for demacro

### Fix

- ensure only samples and statements are built when uploading
- make sure vars can be used in .tex for tests
- bump version and push
- ignore macros in tex->polygon transformation
- add support for macros block in default preset
- sync pre-commit ruff version with project and fix lint errors
- remove xdg-open command from wsl system (#385)

## 0.25.4 (2026-02-18)

### Fix

- update uv lock

## 0.25.3 (2026-02-18)

### Fix

- fix issue with ui visualizers

## 0.25.2 (2026-02-18)

### Fix

- limit to Python3.13 fort now
- fix event loop issue on Python3.14

## 0.25.1 (2026-02-18)

### Fix

- fix issue with visualizers and rbx ui
- prime template before rendering blocks
- use version range instead of exact major pin in upgrade command
- add dotenv loading
- fix a few extra tests and code
- migrate commitizen config

## 0.25.0 (2026-02-07)

### Feat

- migrate from poetry to uv

### Fix

- fix version provider for commitizen
- delete dangling svg
- Rename CLAUDE.md -> AGENTS.md
- remove poetry badge
- disable FMA on ARM
- show warning when not using rbx time
- dedup issue stack messages
- add issue severity markers
- handle typer.Exit() in rbx ui apps
- make rbx ui visible

## 0.24.0 (2026-02-01)

### Feat

- add visualizers

### Fix

- interactive mode docs
- add special code to visualizers
- add interactive to visualizers
- fall back to visualizer hwen no solution visualizer
- fully refactor visualizers
- add output_from to visualizers
- add ui visualizers
- fix novalidate typo
- add package size to packager

## 0.23.8 (2026-01-27)

### Fix

- fix packager statemment building
- improve build samples with sense of progress
- fixed output validation
- fix missing async

## 0.23.7 (2026-01-26)

### Fix

- fix inheritance bug
- fix stress test command
- show generator call along error
- add validate flags
- add --no-validate to irun

## 0.23.6 (2026-01-23)

### Fix

- fix fuzz tests
- small fix in error msg
- ensure output validators are also run for .out files

## 0.23.5 (2026-01-22)

### Fix

- warn about symlink issue with git-on-windows
- add bit to avoid building samples in statements
- show nice error messages about rbx version when parsing fails
- fix stats
- ensure clean can clean contests
- print better errors

## 0.23.4 (2026-01-19)

### Fix

- add check for .out output files
- build statement samples from generation entries, and handle .out and .ans separately
- add manual ans verification
- modify original sci function

## 0.23.3 (2026-01-17)

### Fix

- fix relative assets during contest statement building

## 0.23.2 (2026-01-17)

### Fix

- add --novalidate flag to commands
- add note that users can skip validation when building
- show error when summarization fails for problem within a contest

## 0.23.1 (2026-01-16)

### Fix

- improve rbx sum and add a detailed mode
- add rbx summary

## 0.23.0 (2026-01-10)

### Feat

- add fuzz tests to stresses

### Fix

- add group name to validator calls
- fix expected score validation
- add group deps to points problems
- add basic scoring implementation with a few todos
- slight refactor to accomodate for new scoring features
- skip invalid test cases in fuzz tests
- add .interaction file to docs
- add --slowest flag to stress tests
- add duplicate test check
- add polygon validation utils but dont use just yet
- fix contest statement expansion during inheritance
- add tikzpictures that are expanded into pdfs
- add externalization params when building statements for polygon
- add tikz externalization to build process
- add a bunch of texsoup utils
- fix a few issues

## 0.22.2 (2025-12-27)

### Fix

- add -p variant for --profile
- have a global profile flag to control which profile is used
- add custom time controls for stress tests
- consolidate limits profile function
- fix a few type findings
- check preset version first thing in rbx
- add a few predownloaded assets to rbx to improve usability in a no-connection scenario
- add solution tags
- tell current profile TL in rbx time
- show a issue when solution is producing too much stderr
- fix method import
- teach user how to bypass version constraint in preset error
- warn on duplicate generator calls in testplan
- add duplicate call error to stress tests
- show errors when certain commands do not exist
- add vars to high-level problem context

### Refactor

- fix casing of variables

## 0.22.1 (2025-12-21)

### Fix

- fix remaining tests
- fix a couple weird tests
- fix a failing test in generator scripts
- fix a few generator script tests

## 0.22.0 (2025-12-21)

### Feat

- add inheritance to problem statements

### Fix

- add titles to contests
- inheriting contest vars when using inheritFromContest
- fix expander tests
- fix rbxtex statements
- reorder polygon upload docs

## 0.21.4 (2025-12-19)

### Fix

- add validator to polygon upload

## 0.21.3 (2025-12-19)

### Fix

- ensure other manual tests are uploaded to polygon

## 0.21.2 (2025-12-17)

### Fix

- correctly upload polygon statement assets
- handle exceptions properly in thread pools during polygon upload
- always kill processes in pipe.c

## 0.21.1 (2025-12-01)

### Fix

- ensure interactive process are ordered and we track order of visit

## 0.21.0 (2025-11-27)

### Feat

- add output validators when building and validating
- **\**: create unit test parser
- add parser for testplan and testgroups

### Fix

- fix BOCA interactive run when code is not chrooted
- read explanation files from tex accompanying samples
- add parsing for testplan:line tests
- print what solution is being used to generate outputs
- add unit tests new parsing
- fix parsing issues with input blocks
- be more lenient with whitespaces in unit parser
- fix whitespace normalization within input blocks in parsers
- add expectation support in unit test parser
- add support for bracket delimited input/output
- support @input in statement
- structure generation input coming from testplans
- smart delete solution in polygon
- save generator scripts in polygon uplaod
- use correct language in validator
- upload polygon solutions with correct lang
- upload statement resources in parallel
- parallelize solution uplaod to polygon
- fix image names in statement resources when uploading to polygon

## 0.20.1rc6 (2025-11-08)

### Fix

- add upload filtering for polygon

## 0.20.1rc5 (2025-11-08)

### Fix

- fix polygon schema
- add keybind based filters
- add small fetch optimization
- add sentinel for failures
- show loading box while loading code
- add fixes to boca view

## 0.20.1rc4 (2025-11-07)

### Fix

- ensure view refreshes do not deselected things
- pause refresh with zero
- ui friendly magenta

### Refactor

- \remove unused code

## 0.20.1rc3 (2025-11-07)

### Fix

- fix compilation error in scraping

## 0.20.1rc2 (2025-11-07)

### Fix

- improve width size

## 0.20.1rc1 (2025-11-07)

### Fix

- add substring team filter
- select code and show on row highligh

## 0.20.1rc0 (2025-11-07)

### Fix

- deal with small diffs
- add two types of diffs
- prefetch solutions in boca scraper view
- vibe code a boca view
- add code review for remote boca run

## 0.20.0 (2025-11-07)

### Fix

- fix boca scraper for remote download runs
- fix no caching of remote solutions
- add empty statement in BOCA when one is not present
- ensure builtin checker is read when path does not exist
- change > to >= when checking for TL when printing operator along with the time
- ensure AC testcases with warnings are render by live run reporter
- make compiled file relative to package

## 0.20.0rc11 (2025-11-06)

### Fix

- fix relpath walk up

## 0.20.0rc10 (2025-11-04)

### Fix

- fix a few typing errors
- fix function in rbx_ui
- schedule hard kill if program does not finish fast enough after interrupt
- fix hanging 0 testcase

## 0.20.0rc9 (2025-11-04)

### Fix

- handle ctrl+C in stress tests
- handle ctrl+C through a try-catch block
- make paths relative in irun
- ensure ctrl+C does not show stacktrace

## 0.20.0rc8 (2025-11-04)

### Fix

- optimize detailed table

## 0.20.0rc7 (2025-11-04)

### Fix

- fix issues with typing
- fix timing per language
- fix solution href in compilation error

## 0.20.0rc6 (2025-11-03)

### Fix

- reintroduce OK to rbx run
- add TL in timing summary and color appropriately things that should be info

## 0.20.0rc5 (2025-11-03)

### Fix

- add hilite
- split good and pass in timing summary

## 0.20.0rc4 (2025-11-03)

### Fix

- put rbx irun back in a state similar to rbx run
- ensure issues stack rule is printed as red
- ensure "slow" is printed as a TLE verdict
- print number of testcases in each group

## 0.20.0rc3 (2025-11-03)

### Fix

- use red background for failed
- use relative runs folder in solution header
- fix prerelease script

## 0.20.0rc2 (2025-11-03)

### Fix

- update packaging module

## 0.20.0rc1 (2025-11-03)

### Fix

- fix semver

## 0.20.0rc0 (2025-11-03)

### Feat

- colorize solutions with href
- add live run reporter

### Fix

- disable typer autocompletion
- show test metadata when testcase fails the validation
- fix checker compilation error
- fix duplicate parameter -o in irun
- handle kbi in ask commands in rbx time

## 0.19.11 (2025-10-21)

### Fix

- fix compilation issue with stress tests

## 0.19.10 (2025-10-17)

### Fix

- passes through all validators in one off commands

## 0.19.9 (2025-10-17)

### Fix

- run all validators

## 0.19.8 (2025-10-14)

### Fix

- fix GenerationMetadata for @copy entries

## 0.19.7 (2025-10-14)

### Fix

- add overrides for pypy compilation

## 0.19.6 (2025-10-14)

### Fix

- few cosmetic fixes

## 0.19.5 (2025-10-14)

### Fix

- show a nice error when editor is not found

## 0.19.4 (2025-10-11)

### Fix

- add mode to checker to support custom BOCA checkers

## 0.19.3 (2025-10-09)

### Fix

- ensure boca language utils honor env language finding per extension
- add support for additional extensions in languages
- ensure .limits folder is not created when reading limits file

## 0.19.2 (2025-10-09)

### Fix

- add configuration for fallback checker to match box behavior

### Refactor

- use get_checker_or_nil functions to check for main checker

## 0.19.1 (2025-10-08)

### Fix

- add extraValidators globally
- add glob support for extraValidators
- refactor get_globbed_code_items
- fix f-string quoting
- support adding stress findings to box testplans
- make sure stress tests add generatorScript.path to the yml
- only use generators with a matching extension/language
- add custom build dirs to presets

## 0.19.0 (2025-10-08)

### Feat

- add box testplan format
- add @copy to generator scripts
- add beta wizard backkend

### Fix

- use builtin checkers automagically
- use generator script root only for generators
- fix lookup by extension
- fix sanitization in irun
- cache transiently when sanitization is enabled
- use line flush when building samples
- add warning that wizard was vibe coded
- fix model routing
- fix default value for strategy

## 0.18.12 (2025-09-12)

### Fix

- support round in safeeval

## 0.18.11 (2025-09-12)

### Fix

- add --auto flag for rbx time

## 0.18.10 (2025-09-12)

### Fix

- show tls for BOCA packaging

## 0.18.9 (2025-09-12)

### Fix

- fix issue with limit modifiers
- use safeeval for timing formulae
- use safeeval for commands
- add safeeval for file mapping

## 0.18.8 (2025-09-12)

### Fix

- rollback Java class detection logic in BOCA
- add ability to specify language when building boca package

## 0.18.7 (2025-09-11)

### Fix

- add pypy3 support to boca

## 0.18.6 (2025-09-09)

### Fix

- skip invalid tests when generation fails in stress

## 0.18.5 (2025-09-09)

### Fix

- small fix on print error header

## 0.18.4 (2025-09-08)

### Fix

- dump statement build artifacts of contest into a dir
- ensure compilation errors are skipped in rbx run
- add option to skip invalid tests in stress
- invert order of teeing to make interactive merged output less flaky
- fix more tests

### Refactor

- small cosmetics changes

## 0.18.3 (2025-09-04)

### Fix

- fix several rbx/boca language integration issues

## 0.18.2 (2025-09-03)

### Fix

- fix default BOCA flags in env
- update preset to match all files

## 0.18.1 (2025-09-02)

### Fix

- fix statement matching

## 0.18.0 (2025-09-02)

### Feat

- support kotlin in boca
- add support for kotlin
- add support for envrc

## 0.17.9 (2025-09-01)

### Fix

- add colors for c++ compilation
- add href to a few missing places

## 0.17.8 (2025-09-01)

### Fix

- fix manual scraper
- fix downlaod of remote solution

## 0.17.7 (2025-09-01)

### Fix

- update docs with pointers to uv
- add judge failed expected outcome for checker tests
- fix tee unbound variables

## 0.17.6 (2025-08-24)

### Fix

- fix leaked fds in Program

## 0.17.5 (2025-08-22)

### Fix

- ensure autojudge_new_sel is only checked for in newer versions of BOCA

## 0.17.4 (2025-08-22)

### Fix

- add option to print number of fds in tests to debug
- sort in a few globs to ensure deterministic ordering
- fix generator parser RECNAME expression

## 0.17.3 (2025-08-19)

### Fix

- make XML parser less strict with polygon packages

## 0.17.2 (2025-08-19)

### Fix

- add optional description to the stress test

## 0.17.1 (2025-08-18)

### Fix

- fix issue stack

## 0.17.0 (2025-08-16)

### Feat

- add names section in package

### Fix

- ensure title is not tied to statement in Polygon packager
- ensure title is not tied to statement in boca packager

## 0.16.4 (2025-08-15)

### Fix

- fix tests to unblock CI

## 0.16.3 (2025-08-15)

### Fix

- fix tool fetch
- get current version from __version__py

## 0.16.2 (2025-08-14)

### Fix

- add a few sensible defaults for Polygon xml
- ensure built-in presets are fetch from remote from a specific tag

## 0.16.1 (2025-08-12)

### Fix

- manually bump default preset version
- fix version files signature and update preset min version accordingly

## 0.16.0 (2025-08-12)

### Feat

- add min version field to presets

### Fix

- check for preset compatibility when installing/updating a preset
- fetch built-in presets from resources and check their version
- honor min_version checks when using a preset

## 0.15.0 (2025-08-11)

### Feat

- add commitizen version files
- **presets/info**: fix spacing in table
- **presets/icpc**: fix spacing in markright
- **presets/info**: fix eol
- **presets/info**: remove packages imported by icpc
- **presets/info**: declare \lang before importing icpc
- **presets/info**: declare geometry on documentclass

## 0.14.0 (2025-08-10)

### Feat

- add sol failures to issue stack
- add issue stack with contest-level error aggregation
- add model solution field to testsets
- build statements partially when one breaks
- add nested variables
- add option to integrate limits profile into package
- add limits to statements
- add new timing feature

### Fix

- add typing_extensions for compatibility with python<3.12 and TypeAliasType
- unqoute paths in sandbox glob
- add testlib to default preset
- improve solutions structure on preset
- fix a few tests
- use packager-specific limits profile when packaging
- fix caching issue with precompilation
- check for stack limit only on darwin
- use time profiles everywhere
- fix boca expander after refactor
- add problems to contest in lex order
- **cache**: symlink to cacher when copying compressed executable to sandbox
- fix a few unit tests
- fix time reporting on program.py
- add ridiculously buggy version flag
- ensure preset MIN_N variables is used in validator
- several improvements to preset statements

### Refactor

- delete other rbc stuff

## 0.13.8 (2025-07-19)

### Fix

- fix interactive sample line breaks
- fix Polygon statement build with vars

## 0.13.7 (2025-07-18)

### Fix

- fix scientific notation in statements
- optionally call killpg in sandbox

### Refactor

- remove two weird limit tests

## 0.13.6 (2025-07-14)

### Fix

- fix header.h serialization issues and write tests
- add tests for steps.run and fix memory usage
- kill solution when interactor finishes first with wa

### Refactor

- remove a few debugging assets
- delete processing_context.py (unused)
- delete old test.py stupidsandbox tester
- erase timeit

## 0.13.5 (2025-07-13)

### Fix

- fix copytree gitignore
- capture interaction in new sandbox
- allow for 64-bit rbx.h vars
- fix digest integrity checks
- rewrite to use a new stupid sandbox
- ensure checker messages are properly truncated everywhere
- ensure we don't check caching integrity on write
- ensure pipes are not captured when specified manually in generators
- add proper escaping in rbx ui
- add tests for default preset
- remove console log for nocheck

### Refactor

- delete unused fifo code
- remove deprecated isolate code
- move problem testdata
- clean up check functions in steps.py

## 0.13.4 (2025-07-10)

### Fix

- use relpath compatible with python < 3.12
- use sqlitedict instead of shelve
- add new tests for checker communication
- fix vars formatting for rbx.h
- **statement**: ensure flags are propagated to statements correctly

### Refactor

- delete old rbc assets

## 0.13.3 (2025-07-04)

### Fix

- ensure certain deps are not imported

## 0.13.2 (2025-07-04)

### Fix

- regenerate lock

## 0.13.1 (2025-07-04)

### Fix

- **stress**: fix stress name
- add contest-level packager for boca
- **preset**: remove generation section in default preset yaml
- ensure interactor and main are only compiled when output generation is necessary

## 0.13.0 (2025-07-04)

### Feat

- **packaging**: add language parameter to polygon packagers
- **tool**: add importer and converter from polygon to boca (problem)
- **contest**: makes rbx each available as an alias to rbx contest each

## 0.12.0 (2025-07-03)

### Feat

- **package**: add suppot for specifying generators by path
- **package**: support globs on solutions

### Fix

- **preset**: update default preset to use getVar() instead of opt()
- **cache**: ensure dir of symlinks are created before the symlink itself
- make sure --vars does not override -v in statement commands
- ensure CRLF are automatically fixed
- add check for crlf when building tests
- show proper error when invalid generator is referenced by script
- use enum in preset instead of alias
- improve texliveonfly call
- fix preset interactive example spacing
- improve default preset .gitignore

## 0.11.2 (2025-07-02)

### Fix

- install tex in builder

## 0.11.1 (2025-07-02)

### Fix

- ensure joined type does not superseed install-tex

## 0.11.0 (2025-07-02)

### Feat

- add option to install tex missing packages automatically with tinytex

### Fix

- **preset**: uncomment modern font in default preset
- fix editorial in presets

## 0.10.3 (2025-07-01)

### Fix

- make sure copytree respects symlnks in presets
- add editorial block to template

## 0.10.2 (2025-07-01)

### Fix

- temporarily disable rbx fix on pkg creation
- fix order
- fix problem_template.rbx.tex

## 0.10.1 (2025-07-01)

### Fix

- do not get presets from resources

## 0.10.0 (2025-07-01)

### Fix

- fix version

## 0.10.0rc0 (2025-07-01)

### Feat

- **statement**: add support for pandoc markdown wirh rbxmd

## 0.9.2 (2025-07-01)

### Fix

- fix cache level on pydantic

## 0.9.1 (2025-06-30)

### Fix

- add caching to default config templates
- fix shelve open call type
- check integrity of symlinks

## 0.9.0 (2025-06-30)

### Feat

- **preset**: add support for symlinks in presets
- **presets**: add rbx presets create

### Fix

- **preset**: ensure symlinks are always copied
- replace .resolve() calls with utils.abspath()
- update preset tracking
- add prompts to all package creation commands
- **cache**: do not cache in irun, except for when passing -t/-tc
- fix none issue with run.log.time

## 0.8.0 (2025-06-28)

### Feat

- **remote**: add @main shortcut to refer to main solution
- **stress**: make stress support simple finder expression with just the solution name
- **stress**: support remote solutions in stress
- **cache**: use global cache for precompilation
- **debug**: add debug context
- **cache**: refactor metadata and introduce executable compression
- **cache**: add grading context for controlling cache behavior

### Fix

- **cache**: ensure compilation is not cached for remote solutions too
- **cache**: disable caching for remote solutions
- **stress**: cache only compilation in stress tests
- add progress notices to stress tests
- **stress**: support interactive problems
- **stress**: migrate stress tests to use run_solution_on_testcase
- migrate a few occurrences of @functoos.lru_cache
- fix bug when teeing interactive problem communication
- use orderedset to store tracked solutions to guarantee run order
- **cache**: add global cache to stats
- **cache**: convert src inputs to digests when file symlinks to digest
- add profiling utilities
- ignore property error
- **cache**: symlink to storage where possible
- **cache**: add symlink to backend when available from get_file
- use description to signal sanitization
- **cache**: add Filecacher in a few more places
- **run**: show error when running with non-existing solutions
- **preset**: fix default preset
- fix default preset olymp.sty

## 0.27.0 (2026-02-22)

### Feat

- ensure polygon blocks come directly from statement building and preprocess+validate them
- add JSON serialization for MacroDefinitions
- add expand_macros with iterative hybrid TexSoup + text replacement
- add collect_macro_definitions with recursive file traversal
- add extract_definitions for parsing macro definitions from TeX
- add MacroDef and MacroDefinitions data model for demacro

### Fix

- make sure vars can be used in .tex for tests
- bump version and push
- ignore macros in tex->polygon transformation
- add support for macros block in default preset
- sync pre-commit ruff version with project and fix lint errors
- remove xdg-open command from wsl system (#385)

## 0.25.4 (2026-02-18)

### Fix

- update uv lock

## 0.25.3 (2026-02-18)

### Fix

- fix issue with ui visualizers

## 0.25.2 (2026-02-18)

### Fix

- limit to Python3.13 fort now
- fix event loop issue on Python3.14

## 0.25.1 (2026-02-18)

### Fix

- fix issue with visualizers and rbx ui
- prime template before rendering blocks
- use version range instead of exact major pin in upgrade command
- add dotenv loading
- fix a few extra tests and code
- migrate commitizen config

## 0.25.0 (2026-02-07)

### Feat

- migrate from poetry to uv

### Fix

- fix version provider for commitizen
- delete dangling svg
- Rename CLAUDE.md -> AGENTS.md
- remove poetry badge
- disable FMA on ARM
- show warning when not using rbx time
- dedup issue stack messages
- add issue severity markers
- handle typer.Exit() in rbx ui apps
- make rbx ui visible

## 0.24.0 (2026-02-01)

### Feat

- add visualizers

### Fix

- interactive mode docs
- add special code to visualizers
- add interactive to visualizers
- fall back to visualizer hwen no solution visualizer
- fully refactor visualizers
- add output_from to visualizers
- add ui visualizers
- fix novalidate typo
- add package size to packager

## 0.23.8 (2026-01-27)

### Fix

- fix packager statemment building
- improve build samples with sense of progress
- fixed output validation
- fix missing async

## 0.23.7 (2026-01-26)

### Fix

- fix inheritance bug
- fix stress test command
- show generator call along error
- add validate flags
- add --no-validate to irun

## 0.23.6 (2026-01-23)

### Fix

- fix fuzz tests
- small fix in error msg
- ensure output validators are also run for .out files

## 0.23.5 (2026-01-22)

### Fix

- warn about symlink issue with git-on-windows
- add bit to avoid building samples in statements
- show nice error messages about rbx version when parsing fails
- fix stats
- ensure clean can clean contests
- print better errors

## 0.23.4 (2026-01-19)

### Fix

- add check for .out output files
- build statement samples from generation entries, and handle .out and .ans separately
- add manual ans verification
- modify original sci function

## 0.23.3 (2026-01-17)

### Fix

- fix relative assets during contest statement building

## 0.23.2 (2026-01-17)

### Fix

- add --novalidate flag to commands
- add note that users can skip validation when building
- show error when summarization fails for problem within a contest

## 0.23.1 (2026-01-16)

### Fix

- improve rbx sum and add a detailed mode
- add rbx summary

## 0.23.0 (2026-01-10)

### Feat

- add fuzz tests to stresses

### Fix

- add group name to validator calls
- fix expected score validation
- add group deps to points problems
- add basic scoring implementation with a few todos
- slight refactor to accomodate for new scoring features
- skip invalid test cases in fuzz tests
- add .interaction file to docs
- add --slowest flag to stress tests
- add duplicate test check
- add polygon validation utils but dont use just yet
- fix contest statement expansion during inheritance
- add tikzpictures that are expanded into pdfs
- add externalization params when building statements for polygon
- add tikz externalization to build process
- add a bunch of texsoup utils
- fix a few issues

## 0.22.2 (2025-12-27)

### Fix

- add -p variant for --profile
- have a global profile flag to control which profile is used
- add custom time controls for stress tests
- consolidate limits profile function
- fix a few type findings
- check preset version first thing in rbx
- add a few predownloaded assets to rbx to improve usability in a no-connection scenario
- add solution tags
- tell current profile TL in rbx time
- show a issue when solution is producing too much stderr
- fix method import
- teach user how to bypass version constraint in preset error
- warn on duplicate generator calls in testplan
- add duplicate call error to stress tests
- show errors when certain commands do not exist
- add vars to high-level problem context

### Refactor

- fix casing of variables

## 0.22.1 (2025-12-21)

### Fix

- fix remaining tests
- fix a couple weird tests
- fix a failing test in generator scripts
- fix a few generator script tests

## 0.22.0 (2025-12-21)

### Feat

- add inheritance to problem statements

### Fix

- add titles to contests
- inheriting contest vars when using inheritFromContest
- fix expander tests
- fix rbxtex statements
- reorder polygon upload docs

## 0.21.4 (2025-12-19)

### Fix

- add validator to polygon upload

## 0.21.3 (2025-12-19)

### Fix

- ensure other manual tests are uploaded to polygon

## 0.21.2 (2025-12-17)

### Fix

- correctly upload polygon statement assets
- handle exceptions properly in thread pools during polygon upload
- always kill processes in pipe.c

## 0.21.1 (2025-12-01)

### Fix

- ensure interactive process are ordered and we track order of visit

## 0.21.0 (2025-11-27)

### Feat

- add output validators when building and validating
- **\**: create unit test parser
- add parser for testplan and testgroups

### Fix

- fix BOCA interactive run when code is not chrooted
- read explanation files from tex accompanying samples
- add parsing for testplan:line tests
- print what solution is being used to generate outputs
- add unit tests new parsing
- fix parsing issues with input blocks
- be more lenient with whitespaces in unit parser
- fix whitespace normalization within input blocks in parsers
- add expectation support in unit test parser
- add support for bracket delimited input/output
- support @input in statement
- structure generation input coming from testplans
- smart delete solution in polygon
- save generator scripts in polygon uplaod
- use correct language in validator
- upload polygon solutions with correct lang
- upload statement resources in parallel
- parallelize solution uplaod to polygon
- fix image names in statement resources when uploading to polygon

## 0.20.1rc6 (2025-11-08)

### Fix

- add upload filtering for polygon

## 0.20.1rc5 (2025-11-08)

### Fix

- fix polygon schema
- add keybind based filters
- add small fetch optimization
- add sentinel for failures
- show loading box while loading code
- add fixes to boca view

## 0.20.1rc4 (2025-11-07)

### Fix

- ensure view refreshes do not deselected things
- pause refresh with zero
- ui friendly magenta

### Refactor

- \remove unused code

## 0.20.1rc3 (2025-11-07)

### Fix

- fix compilation error in scraping

## 0.20.1rc2 (2025-11-07)

### Fix

- improve width size

## 0.20.1rc1 (2025-11-07)

### Fix

- add substring team filter
- select code and show on row highligh

## 0.20.1rc0 (2025-11-07)

### Fix

- deal with small diffs
- add two types of diffs
- prefetch solutions in boca scraper view
- vibe code a boca view
- add code review for remote boca run

## 0.20.0 (2025-11-07)

### Fix

- fix boca scraper for remote download runs
- fix no caching of remote solutions
- add empty statement in BOCA when one is not present
- ensure builtin checker is read when path does not exist
- change > to >= when checking for TL when printing operator along with the time
- ensure AC testcases with warnings are render by live run reporter
- make compiled file relative to package

## 0.20.0rc11 (2025-11-06)

### Fix

- fix relpath walk up

## 0.20.0rc10 (2025-11-04)

### Fix

- fix a few typing errors
- fix function in rbx_ui
- schedule hard kill if program does not finish fast enough after interrupt
- fix hanging 0 testcase

## 0.20.0rc9 (2025-11-04)

### Fix

- handle ctrl+C in stress tests
- handle ctrl+C through a try-catch block
- make paths relative in irun
- ensure ctrl+C does not show stacktrace

## 0.20.0rc8 (2025-11-04)

### Fix

- optimize detailed table

## 0.20.0rc7 (2025-11-04)

### Fix

- fix issues with typing
- fix timing per language
- fix solution href in compilation error

## 0.20.0rc6 (2025-11-03)

### Fix

- reintroduce OK to rbx run
- add TL in timing summary and color appropriately things that should be info

## 0.20.0rc5 (2025-11-03)

### Fix

- add hilite
- split good and pass in timing summary

## 0.20.0rc4 (2025-11-03)

### Fix

- put rbx irun back in a state similar to rbx run
- ensure issues stack rule is printed as red
- ensure "slow" is printed as a TLE verdict
- print number of testcases in each group

## 0.20.0rc3 (2025-11-03)

### Fix

- use red background for failed
- use relative runs folder in solution header
- fix prerelease script

## 0.20.0rc2 (2025-11-03)

### Fix

- update packaging module

## 0.20.0rc1 (2025-11-03)

### Fix

- fix semver

## 0.20.0rc0 (2025-11-03)

### Feat

- colorize solutions with href
- add live run reporter

### Fix

- disable typer autocompletion
- show test metadata when testcase fails the validation
- fix checker compilation error
- fix duplicate parameter -o in irun
- handle kbi in ask commands in rbx time

## 0.19.11 (2025-10-21)

### Fix

- fix compilation issue with stress tests

## 0.19.10 (2025-10-17)

### Fix

- passes through all validators in one off commands

## 0.19.9 (2025-10-17)

### Fix

- run all validators

## 0.19.8 (2025-10-14)

### Fix

- fix GenerationMetadata for @copy entries

## 0.19.7 (2025-10-14)

### Fix

- add overrides for pypy compilation

## 0.19.6 (2025-10-14)

### Fix

- few cosmetic fixes

## 0.19.5 (2025-10-14)

### Fix

- show a nice error when editor is not found

## 0.19.4 (2025-10-11)

### Fix

- add mode to checker to support custom BOCA checkers

## 0.19.3 (2025-10-09)

### Fix

- ensure boca language utils honor env language finding per extension
- add support for additional extensions in languages
- ensure .limits folder is not created when reading limits file

## 0.19.2 (2025-10-09)

### Fix

- add configuration for fallback checker to match box behavior

### Refactor

- use get_checker_or_nil functions to check for main checker

## 0.19.1 (2025-10-08)

### Fix

- add extraValidators globally
- add glob support for extraValidators
- refactor get_globbed_code_items
- fix f-string quoting
- support adding stress findings to box testplans
- make sure stress tests add generatorScript.path to the yml
- only use generators with a matching extension/language
- add custom build dirs to presets

## 0.19.0 (2025-10-08)

### Feat

- add box testplan format
- add @copy to generator scripts
- add beta wizard backkend

### Fix

- use builtin checkers automagically
- use generator script root only for generators
- fix lookup by extension
- fix sanitization in irun
- cache transiently when sanitization is enabled
- use line flush when building samples
- add warning that wizard was vibe coded
- fix model routing
- fix default value for strategy

## 0.18.12 (2025-09-12)

### Fix

- support round in safeeval

## 0.18.11 (2025-09-12)

### Fix

- add --auto flag for rbx time

## 0.18.10 (2025-09-12)

### Fix

- show tls for BOCA packaging

## 0.18.9 (2025-09-12)

### Fix

- fix issue with limit modifiers
- use safeeval for timing formulae
- use safeeval for commands
- add safeeval for file mapping

## 0.18.8 (2025-09-12)

### Fix

- rollback Java class detection logic in BOCA
- add ability to specify language when building boca package

## 0.18.7 (2025-09-11)

### Fix

- add pypy3 support to boca

## 0.18.6 (2025-09-09)

### Fix

- skip invalid tests when generation fails in stress

## 0.18.5 (2025-09-09)

### Fix

- small fix on print error header

## 0.18.4 (2025-09-08)

### Fix

- dump statement build artifacts of contest into a dir
- ensure compilation errors are skipped in rbx run
- add option to skip invalid tests in stress
- invert order of teeing to make interactive merged output less flaky
- fix more tests

### Refactor

- small cosmetics changes

## 0.18.3 (2025-09-04)

### Fix

- fix several rbx/boca language integration issues

## 0.18.2 (2025-09-03)

### Fix

- fix default BOCA flags in env
- update preset to match all files

## 0.18.1 (2025-09-02)

### Fix

- fix statement matching

## 0.18.0 (2025-09-02)

### Feat

- support kotlin in boca
- add support for kotlin
- add support for envrc

## 0.17.9 (2025-09-01)

### Fix

- add colors for c++ compilation
- add href to a few missing places

## 0.17.8 (2025-09-01)

### Fix

- fix manual scraper
- fix downlaod of remote solution

## 0.17.7 (2025-09-01)

### Fix

- update docs with pointers to uv
- add judge failed expected outcome for checker tests
- fix tee unbound variables

## 0.17.6 (2025-08-24)

### Fix

- fix leaked fds in Program

## 0.17.5 (2025-08-22)

### Fix

- ensure autojudge_new_sel is only checked for in newer versions of BOCA

## 0.17.4 (2025-08-22)

### Fix

- add option to print number of fds in tests to debug
- sort in a few globs to ensure deterministic ordering
- fix generator parser RECNAME expression

## 0.17.3 (2025-08-19)

### Fix

- make XML parser less strict with polygon packages

## 0.17.2 (2025-08-19)

### Fix

- add optional description to the stress test

## 0.17.1 (2025-08-18)

### Fix

- fix issue stack

## 0.17.0 (2025-08-16)

### Feat

- add names section in package

### Fix

- ensure title is not tied to statement in Polygon packager
- ensure title is not tied to statement in boca packager

## 0.16.4 (2025-08-15)

### Fix

- fix tests to unblock CI

## 0.16.3 (2025-08-15)

### Fix

- fix tool fetch
- get current version from __version__py

## 0.16.2 (2025-08-14)

### Fix

- add a few sensible defaults for Polygon xml
- ensure built-in presets are fetch from remote from a specific tag

## 0.16.1 (2025-08-12)

### Fix

- manually bump default preset version
- fix version files signature and update preset min version accordingly

## 0.16.0 (2025-08-12)

### Feat

- add min version field to presets

### Fix

- check for preset compatibility when installing/updating a preset
- fetch built-in presets from resources and check their version
- honor min_version checks when using a preset

## 0.15.0 (2025-08-11)

### Feat

- add commitizen version files
- **presets/info**: fix spacing in table
- **presets/icpc**: fix spacing in markright
- **presets/info**: fix eol
- **presets/info**: remove packages imported by icpc
- **presets/info**: declare \lang before importing icpc
- **presets/info**: declare geometry on documentclass

## 0.14.0 (2025-08-10)

### Feat

- add sol failures to issue stack
- add issue stack with contest-level error aggregation
- add model solution field to testsets
- build statements partially when one breaks
- add nested variables
- add option to integrate limits profile into package
- add limits to statements
- add new timing feature

### Fix

- add typing_extensions for compatibility with python<3.12 and TypeAliasType
- unqoute paths in sandbox glob
- add testlib to default preset
- improve solutions structure on preset
- fix a few tests
- use packager-specific limits profile when packaging
- fix caching issue with precompilation
- check for stack limit only on darwin
- use time profiles everywhere
- fix boca expander after refactor
- add problems to contest in lex order
- **cache**: symlink to cacher when copying compressed executable to sandbox
- fix a few unit tests
- fix time reporting on program.py
- add ridiculously buggy version flag
- ensure preset MIN_N variables is used in validator
- several improvements to preset statements

### Refactor

- delete other rbc stuff

## 0.13.8 (2025-07-19)

### Fix

- fix interactive sample line breaks
- fix Polygon statement build with vars

## 0.13.7 (2025-07-18)

### Fix

- fix scientific notation in statements
- optionally call killpg in sandbox

### Refactor

- remove two weird limit tests

## 0.13.6 (2025-07-14)

### Fix

- fix header.h serialization issues and write tests
- add tests for steps.run and fix memory usage
- kill solution when interactor finishes first with wa

### Refactor

- remove a few debugging assets
- delete processing_context.py (unused)
- delete old test.py stupidsandbox tester
- erase timeit

## 0.13.5 (2025-07-13)

### Fix

- fix copytree gitignore
- capture interaction in new sandbox
- allow for 64-bit rbx.h vars
- fix digest integrity checks
- rewrite to use a new stupid sandbox
- ensure checker messages are properly truncated everywhere
- ensure we don't check caching integrity on write
- ensure pipes are not captured when specified manually in generators
- add proper escaping in rbx ui
- add tests for default preset
- remove console log for nocheck

### Refactor

- delete unused fifo code
- remove deprecated isolate code
- move problem testdata
- clean up check functions in steps.py

## 0.13.4 (2025-07-10)

### Fix

- use relpath compatible with python < 3.12
- use sqlitedict instead of shelve
- add new tests for checker communication
- fix vars formatting for rbx.h
- **statement**: ensure flags are propagated to statements correctly

### Refactor

- delete old rbc assets

## 0.13.3 (2025-07-04)

### Fix

- ensure certain deps are not imported

## 0.13.2 (2025-07-04)

### Fix

- regenerate lock

## 0.13.1 (2025-07-04)

### Fix

- **stress**: fix stress name
- add contest-level packager for boca
- **preset**: remove generation section in default preset yaml
- ensure interactor and main are only compiled when output generation is necessary

## 0.13.0 (2025-07-04)

### Feat

- **packaging**: add language parameter to polygon packagers
- **tool**: add importer and converter from polygon to boca (problem)
- **contest**: makes rbx each available as an alias to rbx contest each

## 0.12.0 (2025-07-03)

### Feat

- **package**: add suppot for specifying generators by path
- **package**: support globs on solutions

### Fix

- **preset**: update default preset to use getVar() instead of opt()
- **cache**: ensure dir of symlinks are created before the symlink itself
- make sure --vars does not override -v in statement commands
- ensure CRLF are automatically fixed
- add check for crlf when building tests
- show proper error when invalid generator is referenced by script
- use enum in preset instead of alias
- improve texliveonfly call
- fix preset interactive example spacing
- improve default preset .gitignore

## 0.11.2 (2025-07-02)

### Fix

- install tex in builder

## 0.11.1 (2025-07-02)

### Fix

- ensure joined type does not superseed install-tex

## 0.11.0 (2025-07-02)

### Feat

- add option to install tex missing packages automatically with tinytex

### Fix

- **preset**: uncomment modern font in default preset
- fix editorial in presets

## 0.10.3 (2025-07-01)

### Fix

- make sure copytree respects symlnks in presets
- add editorial block to template

## 0.10.2 (2025-07-01)

### Fix

- temporarily disable rbx fix on pkg creation
- fix order
- fix problem_template.rbx.tex

## 0.10.1 (2025-07-01)

### Fix

- do not get presets from resources

## 0.10.0 (2025-07-01)

### Fix

- fix version

## 0.10.0rc0 (2025-07-01)

### Feat

- **statement**: add support for pandoc markdown wirh rbxmd

## 0.9.2 (2025-07-01)

### Fix

- fix cache level on pydantic

## 0.9.1 (2025-06-30)

### Fix

- add caching to default config templates
- fix shelve open call type
- check integrity of symlinks

## 0.9.0 (2025-06-30)

### Feat

- **preset**: add support for symlinks in presets
- **presets**: add rbx presets create

### Fix

- **preset**: ensure symlinks are always copied
- replace .resolve() calls with utils.abspath()
- update preset tracking
- add prompts to all package creation commands
- **cache**: do not cache in irun, except for when passing -t/-tc
- fix none issue with run.log.time

## 0.8.0 (2025-06-28)

### Feat

- **remote**: add @main shortcut to refer to main solution
- **stress**: make stress support simple finder expression with just the solution name
- **stress**: support remote solutions in stress
- **cache**: use global cache for precompilation
- **debug**: add debug context
- **cache**: refactor metadata and introduce executable compression
- **cache**: add grading context for controlling cache behavior

### Fix

- **cache**: ensure compilation is not cached for remote solutions too
- **cache**: disable caching for remote solutions
- **stress**: cache only compilation in stress tests
- add progress notices to stress tests
- **stress**: support interactive problems
- **stress**: migrate stress tests to use run_solution_on_testcase
- migrate a few occurrences of @functoos.lru_cache
- fix bug when teeing interactive problem communication
- use orderedset to store tracked solutions to guarantee run order
- **cache**: add global cache to stats
- **cache**: convert src inputs to digests when file symlinks to digest
- add profiling utilities
- ignore property error
- **cache**: symlink to storage where possible
- **cache**: add symlink to backend when available from get_file
- use description to signal sanitization
- **cache**: add Filecacher in a few more places
- **run**: show error when running with non-existing solutions
- **preset**: fix default preset
- fix default preset olymp.sty

## 0.7.0 (2025-06-23)

### Feat

- **preset**: add `rbx contest init` command
- **lint**: add YAML linting config to go hand-to-hand with VSCode
- **lint**: add linting for presets

### Fix

- **lint**: fix Problem -> Package schema name

## 0.6.1 (2025-06-23)

### Fix

- fix publishing

## 0.26.0 (2026-02-22)

### Feat

- ensure polygon blocks come directly from statement building and preprocess+validate them
- add JSON serialization for MacroDefinitions
- add expand_macros with iterative hybrid TexSoup + text replacement
- add collect_macro_definitions with recursive file traversal
- add extract_definitions for parsing macro definitions from TeX
- add MacroDef and MacroDefinitions data model for demacro

### Fix

- ignore macros in tex->polygon transformation
- add support for macros block in default preset
- sync pre-commit ruff version with project and fix lint errors
- remove xdg-open command from wsl system (#385)

## 0.25.4 (2026-02-18)

### Fix

- update uv lock

## 0.25.3 (2026-02-18)

### Fix

- fix issue with ui visualizers

## 0.25.2 (2026-02-18)

### Fix

- limit to Python3.13 fort now
- fix event loop issue on Python3.14

## 0.25.1 (2026-02-18)

### Fix

- fix issue with visualizers and rbx ui
- prime template before rendering blocks
- use version range instead of exact major pin in upgrade command
- add dotenv loading
- fix a few extra tests and code
- migrate commitizen config

## 0.25.0 (2026-02-07)

### Feat

- migrate from poetry to uv

### Fix

- fix version provider for commitizen
- delete dangling svg
- Rename CLAUDE.md -> AGENTS.md
- remove poetry badge
- disable FMA on ARM
- show warning when not using rbx time
- dedup issue stack messages
- add issue severity markers
- handle typer.Exit() in rbx ui apps
- make rbx ui visible

## 0.24.0 (2026-02-01)

### Feat

- add visualizers

### Fix

- interactive mode docs
- add special code to visualizers
- add interactive to visualizers
- fall back to visualizer hwen no solution visualizer
- fully refactor visualizers
- add output_from to visualizers
- add ui visualizers
- fix novalidate typo
- add package size to packager

## 0.23.8 (2026-01-27)

### Fix

- fix packager statemment building
- improve build samples with sense of progress
- fixed output validation
- fix missing async

## 0.23.7 (2026-01-26)

### Fix

- fix inheritance bug
- fix stress test command
- show generator call along error
- add validate flags
- add --no-validate to irun

## 0.23.6 (2026-01-23)

### Fix

- fix fuzz tests
- small fix in error msg
- ensure output validators are also run for .out files

## 0.23.5 (2026-01-22)

### Fix

- warn about symlink issue with git-on-windows
- add bit to avoid building samples in statements
- show nice error messages about rbx version when parsing fails
- fix stats
- ensure clean can clean contests
- print better errors

## 0.23.4 (2026-01-19)

### Fix

- add check for .out output files
- build statement samples from generation entries, and handle .out and .ans separately
- add manual ans verification
- modify original sci function

## 0.23.3 (2026-01-17)

### Fix

- fix relative assets during contest statement building

## 0.23.2 (2026-01-17)

### Fix

- add --novalidate flag to commands
- add note that users can skip validation when building
- show error when summarization fails for problem within a contest

## 0.23.1 (2026-01-16)

### Fix

- improve rbx sum and add a detailed mode
- add rbx summary

## 0.23.0 (2026-01-10)

### Feat

- add fuzz tests to stresses

### Fix

- add group name to validator calls
- fix expected score validation
- add group deps to points problems
- add basic scoring implementation with a few todos
- slight refactor to accomodate for new scoring features
- skip invalid test cases in fuzz tests
- add .interaction file to docs
- add --slowest flag to stress tests
- add duplicate test check
- add polygon validation utils but dont use just yet
- fix contest statement expansion during inheritance
- add tikzpictures that are expanded into pdfs
- add externalization params when building statements for polygon
- add tikz externalization to build process
- add a bunch of texsoup utils
- fix a few issues

## 0.22.2 (2025-12-27)

### Fix

- add -p variant for --profile
- have a global profile flag to control which profile is used
- add custom time controls for stress tests
- consolidate limits profile function
- fix a few type findings
- check preset version first thing in rbx
- add a few predownloaded assets to rbx to improve usability in a no-connection scenario
- add solution tags
- tell current profile TL in rbx time
- show a issue when solution is producing too much stderr
- fix method import
- teach user how to bypass version constraint in preset error
- warn on duplicate generator calls in testplan
- add duplicate call error to stress tests
- show errors when certain commands do not exist
- add vars to high-level problem context

### Refactor

- fix casing of variables

## 0.22.1 (2025-12-21)

### Fix

- fix remaining tests
- fix a couple weird tests
- fix a failing test in generator scripts
- fix a few generator script tests

## 0.22.0 (2025-12-21)

### Feat

- add inheritance to problem statements

### Fix

- add titles to contests
- inheriting contest vars when using inheritFromContest
- fix expander tests
- fix rbxtex statements
- reorder polygon upload docs

## 0.21.4 (2025-12-19)

### Fix

- add validator to polygon upload

## 0.21.3 (2025-12-19)

### Fix

- ensure other manual tests are uploaded to polygon

## 0.21.2 (2025-12-17)

### Fix

- correctly upload polygon statement assets
- handle exceptions properly in thread pools during polygon upload
- always kill processes in pipe.c

## 0.21.1 (2025-12-01)

### Fix

- ensure interactive process are ordered and we track order of visit

## 0.21.0 (2025-11-27)

### Feat

- add output validators when building and validating
- **\**: create unit test parser
- add parser for testplan and testgroups

### Fix

- fix BOCA interactive run when code is not chrooted
- read explanation files from tex accompanying samples
- add parsing for testplan:line tests
- print what solution is being used to generate outputs
- add unit tests new parsing
- fix parsing issues with input blocks
- be more lenient with whitespaces in unit parser
- fix whitespace normalization within input blocks in parsers
- add expectation support in unit test parser
- add support for bracket delimited input/output
- support @input in statement
- structure generation input coming from testplans
- smart delete solution in polygon
- save generator scripts in polygon uplaod
- use correct language in validator
- upload polygon solutions with correct lang
- upload statement resources in parallel
- parallelize solution uplaod to polygon
- fix image names in statement resources when uploading to polygon

## 0.20.1rc6 (2025-11-08)

### Fix

- add upload filtering for polygon

## 0.20.1rc5 (2025-11-08)

### Fix

- fix polygon schema
- add keybind based filters
- add small fetch optimization
- add sentinel for failures
- show loading box while loading code
- add fixes to boca view

## 0.20.1rc4 (2025-11-07)

### Fix

- ensure view refreshes do not deselected things
- pause refresh with zero
- ui friendly magenta

### Refactor

- \remove unused code

## 0.20.1rc3 (2025-11-07)

### Fix

- fix compilation error in scraping

## 0.20.1rc2 (2025-11-07)

### Fix

- improve width size

## 0.20.1rc1 (2025-11-07)

### Fix

- add substring team filter
- select code and show on row highligh

## 0.20.1rc0 (2025-11-07)

### Fix

- deal with small diffs
- add two types of diffs
- prefetch solutions in boca scraper view
- vibe code a boca view
- add code review for remote boca run

## 0.20.0 (2025-11-07)

### Fix

- fix boca scraper for remote download runs
- fix no caching of remote solutions
- add empty statement in BOCA when one is not present
- ensure builtin checker is read when path does not exist
- change > to >= when checking for TL when printing operator along with the time
- ensure AC testcases with warnings are render by live run reporter
- make compiled file relative to package

## 0.20.0rc11 (2025-11-06)

### Fix

- fix relpath walk up

## 0.20.0rc10 (2025-11-04)

### Fix

- fix a few typing errors
- fix function in rbx_ui
- schedule hard kill if program does not finish fast enough after interrupt
- fix hanging 0 testcase

## 0.20.0rc9 (2025-11-04)

### Fix

- handle ctrl+C in stress tests
- handle ctrl+C through a try-catch block
- make paths relative in irun
- ensure ctrl+C does not show stacktrace

## 0.20.0rc8 (2025-11-04)

### Fix

- optimize detailed table

## 0.20.0rc7 (2025-11-04)

### Fix

- fix issues with typing
- fix timing per language
- fix solution href in compilation error

## 0.20.0rc6 (2025-11-03)

### Fix

- reintroduce OK to rbx run
- add TL in timing summary and color appropriately things that should be info

## 0.20.0rc5 (2025-11-03)

### Fix

- add hilite
- split good and pass in timing summary

## 0.20.0rc4 (2025-11-03)

### Fix

- put rbx irun back in a state similar to rbx run
- ensure issues stack rule is printed as red
- ensure "slow" is printed as a TLE verdict
- print number of testcases in each group

## 0.20.0rc3 (2025-11-03)

### Fix

- use red background for failed
- use relative runs folder in solution header
- fix prerelease script

## 0.20.0rc2 (2025-11-03)

### Fix

- update packaging module

## 0.20.0rc1 (2025-11-03)

### Fix

- fix semver

## 0.20.0rc0 (2025-11-03)

### Feat

- colorize solutions with href
- add live run reporter

### Fix

- disable typer autocompletion
- show test metadata when testcase fails the validation
- fix checker compilation error
- fix duplicate parameter -o in irun
- handle kbi in ask commands in rbx time

## 0.19.11 (2025-10-21)

### Fix

- fix compilation issue with stress tests

## 0.19.10 (2025-10-17)

### Fix

- passes through all validators in one off commands

## 0.19.9 (2025-10-17)

### Fix

- run all validators

## 0.19.8 (2025-10-14)

### Fix

- fix GenerationMetadata for @copy entries

## 0.19.7 (2025-10-14)

### Fix

- add overrides for pypy compilation

## 0.19.6 (2025-10-14)

### Fix

- few cosmetic fixes

## 0.19.5 (2025-10-14)

### Fix

- show a nice error when editor is not found

## 0.19.4 (2025-10-11)

### Fix

- add mode to checker to support custom BOCA checkers

## 0.19.3 (2025-10-09)

### Fix

- ensure boca language utils honor env language finding per extension
- add support for additional extensions in languages
- ensure .limits folder is not created when reading limits file

## 0.19.2 (2025-10-09)

### Fix

- add configuration for fallback checker to match box behavior

### Refactor

- use get_checker_or_nil functions to check for main checker

## 0.19.1 (2025-10-08)

### Fix

- add extraValidators globally
- add glob support for extraValidators
- refactor get_globbed_code_items
- fix f-string quoting
- support adding stress findings to box testplans
- make sure stress tests add generatorScript.path to the yml
- only use generators with a matching extension/language
- add custom build dirs to presets

## 0.19.0 (2025-10-08)

### Feat

- add box testplan format
- add @copy to generator scripts
- add beta wizard backkend

### Fix

- use builtin checkers automagically
- use generator script root only for generators
- fix lookup by extension
- fix sanitization in irun
- cache transiently when sanitization is enabled
- use line flush when building samples
- add warning that wizard was vibe coded
- fix model routing
- fix default value for strategy

## 0.18.12 (2025-09-12)

### Fix

- support round in safeeval

## 0.18.11 (2025-09-12)

### Fix

- add --auto flag for rbx time

## 0.18.10 (2025-09-12)

### Fix

- show tls for BOCA packaging

## 0.18.9 (2025-09-12)

### Fix

- fix issue with limit modifiers
- use safeeval for timing formulae
- use safeeval for commands
- add safeeval for file mapping

## 0.18.8 (2025-09-12)

### Fix

- rollback Java class detection logic in BOCA
- add ability to specify language when building boca package

## 0.18.7 (2025-09-11)

### Fix

- add pypy3 support to boca

## 0.18.6 (2025-09-09)

### Fix

- skip invalid tests when generation fails in stress

## 0.18.5 (2025-09-09)

### Fix

- small fix on print error header

## 0.18.4 (2025-09-08)

### Fix

- dump statement build artifacts of contest into a dir
- ensure compilation errors are skipped in rbx run
- add option to skip invalid tests in stress
- invert order of teeing to make interactive merged output less flaky
- fix more tests

### Refactor

- small cosmetics changes

## 0.18.3 (2025-09-04)

### Fix

- fix several rbx/boca language integration issues

## 0.18.2 (2025-09-03)

### Fix

- fix default BOCA flags in env
- update preset to match all files

## 0.18.1 (2025-09-02)

### Fix

- fix statement matching

## 0.18.0 (2025-09-02)

### Feat

- support kotlin in boca
- add support for kotlin
- add support for envrc

## 0.17.9 (2025-09-01)

### Fix

- add colors for c++ compilation
- add href to a few missing places

## 0.17.8 (2025-09-01)

### Fix

- fix manual scraper
- fix downlaod of remote solution

## 0.17.7 (2025-09-01)

### Fix

- update docs with pointers to uv
- add judge failed expected outcome for checker tests
- fix tee unbound variables

## 0.17.6 (2025-08-24)

### Fix

- fix leaked fds in Program

## 0.17.5 (2025-08-22)

### Fix

- ensure autojudge_new_sel is only checked for in newer versions of BOCA

## 0.17.4 (2025-08-22)

### Fix

- add option to print number of fds in tests to debug
- sort in a few globs to ensure deterministic ordering
- fix generator parser RECNAME expression

## 0.17.3 (2025-08-19)

### Fix

- make XML parser less strict with polygon packages

## 0.17.2 (2025-08-19)

### Fix

- add optional description to the stress test

## 0.17.1 (2025-08-18)

### Fix

- fix issue stack

## 0.17.0 (2025-08-16)

### Feat

- add names section in package

### Fix

- ensure title is not tied to statement in Polygon packager
- ensure title is not tied to statement in boca packager

## 0.16.4 (2025-08-15)

### Fix

- fix tests to unblock CI

## 0.16.3 (2025-08-15)

### Fix

- fix tool fetch
- get current version from __version__py

## 0.16.2 (2025-08-14)

### Fix

- add a few sensible defaults for Polygon xml
- ensure built-in presets are fetch from remote from a specific tag

## 0.16.1 (2025-08-12)

### Fix

- manually bump default preset version
- fix version files signature and update preset min version accordingly

## 0.16.0 (2025-08-12)

### Feat

- add min version field to presets

### Fix

- check for preset compatibility when installing/updating a preset
- fetch built-in presets from resources and check their version
- honor min_version checks when using a preset

## 0.15.0 (2025-08-11)

### Feat

- add commitizen version files
- **presets/info**: fix spacing in table
- **presets/icpc**: fix spacing in markright
- **presets/info**: fix eol
- **presets/info**: remove packages imported by icpc
- **presets/info**: declare \lang before importing icpc
- **presets/info**: declare geometry on documentclass

## 0.14.0 (2025-08-10)

### Feat

- add sol failures to issue stack
- add issue stack with contest-level error aggregation
- add model solution field to testsets
- build statements partially when one breaks
- add nested variables
- add option to integrate limits profile into package
- add limits to statements
- add new timing feature

### Fix

- add typing_extensions for compatibility with python<3.12 and TypeAliasType
- unqoute paths in sandbox glob
- add testlib to default preset
- improve solutions structure on preset
- fix a few tests
- use packager-specific limits profile when packaging
- fix caching issue with precompilation
- check for stack limit only on darwin
- use time profiles everywhere
- fix boca expander after refactor
- add problems to contest in lex order
- **cache**: symlink to cacher when copying compressed executable to sandbox
- fix a few unit tests
- fix time reporting on program.py
- add ridiculously buggy version flag
- ensure preset MIN_N variables is used in validator
- several improvements to preset statements

### Refactor

- delete other rbc stuff

## 0.13.8 (2025-07-19)

### Fix

- fix interactive sample line breaks
- fix Polygon statement build with vars

## 0.13.7 (2025-07-18)

### Fix

- fix scientific notation in statements
- optionally call killpg in sandbox

### Refactor

- remove two weird limit tests

## 0.13.6 (2025-07-14)

### Fix

- fix header.h serialization issues and write tests
- add tests for steps.run and fix memory usage
- kill solution when interactor finishes first with wa

### Refactor

- remove a few debugging assets
- delete processing_context.py (unused)
- delete old test.py stupidsandbox tester
- erase timeit

## 0.13.5 (2025-07-13)

### Fix

- fix copytree gitignore
- capture interaction in new sandbox
- allow for 64-bit rbx.h vars
- fix digest integrity checks
- rewrite to use a new stupid sandbox
- ensure checker messages are properly truncated everywhere
- ensure we don't check caching integrity on write
- ensure pipes are not captured when specified manually in generators
- add proper escaping in rbx ui
- add tests for default preset
- remove console log for nocheck

### Refactor

- delete unused fifo code
- remove deprecated isolate code
- move problem testdata
- clean up check functions in steps.py

## 0.13.4 (2025-07-10)

### Fix

- use relpath compatible with python < 3.12
- use sqlitedict instead of shelve
- add new tests for checker communication
- fix vars formatting for rbx.h
- **statement**: ensure flags are propagated to statements correctly

### Refactor

- delete old rbc assets

## 0.13.3 (2025-07-04)

### Fix

- ensure certain deps are not imported

## 0.13.2 (2025-07-04)

### Fix

- regenerate lock

## 0.13.1 (2025-07-04)

### Fix

- **stress**: fix stress name
- add contest-level packager for boca
- **preset**: remove generation section in default preset yaml
- ensure interactor and main are only compiled when output generation is necessary

## 0.13.0 (2025-07-04)

### Feat

- **packaging**: add language parameter to polygon packagers
- **tool**: add importer and converter from polygon to boca (problem)
- **contest**: makes rbx each available as an alias to rbx contest each

## 0.12.0 (2025-07-03)

### Feat

- **package**: add suppot for specifying generators by path
- **package**: support globs on solutions

### Fix

- **preset**: update default preset to use getVar() instead of opt()
- **cache**: ensure dir of symlinks are created before the symlink itself
- make sure --vars does not override -v in statement commands
- ensure CRLF are automatically fixed
- add check for crlf when building tests
- show proper error when invalid generator is referenced by script
- use enum in preset instead of alias
- improve texliveonfly call
- fix preset interactive example spacing
- improve default preset .gitignore

## 0.11.2 (2025-07-02)

### Fix

- install tex in builder

## 0.11.1 (2025-07-02)

### Fix

- ensure joined type does not superseed install-tex

## 0.11.0 (2025-07-02)

### Feat

- add option to install tex missing packages automatically with tinytex

### Fix

- **preset**: uncomment modern font in default preset
- fix editorial in presets

## 0.10.3 (2025-07-01)

### Fix

- make sure copytree respects symlnks in presets
- add editorial block to template

## 0.10.2 (2025-07-01)

### Fix

- temporarily disable rbx fix on pkg creation
- fix order
- fix problem_template.rbx.tex

## 0.10.1 (2025-07-01)

### Fix

- do not get presets from resources

## 0.10.0 (2025-07-01)

### Fix

- fix version

## 0.10.0rc0 (2025-07-01)

### Feat

- **statement**: add support for pandoc markdown wirh rbxmd

## 0.9.2 (2025-07-01)

### Fix

- fix cache level on pydantic

## 0.9.1 (2025-06-30)

### Fix

- add caching to default config templates
- fix shelve open call type
- check integrity of symlinks

## 0.9.0 (2025-06-30)

### Feat

- **preset**: add support for symlinks in presets
- **presets**: add rbx presets create

### Fix

- **preset**: ensure symlinks are always copied
- replace .resolve() calls with utils.abspath()
- update preset tracking
- add prompts to all package creation commands
- **cache**: do not cache in irun, except for when passing -t/-tc
- fix none issue with run.log.time

## 0.8.0 (2025-06-28)

### Feat

- **remote**: add @main shortcut to refer to main solution
- **stress**: make stress support simple finder expression with just the solution name
- **stress**: support remote solutions in stress
- **cache**: use global cache for precompilation
- **debug**: add debug context
- **cache**: refactor metadata and introduce executable compression
- **cache**: add grading context for controlling cache behavior

### Fix

- **cache**: ensure compilation is not cached for remote solutions too
- **cache**: disable caching for remote solutions
- **stress**: cache only compilation in stress tests
- add progress notices to stress tests
- **stress**: support interactive problems
- **stress**: migrate stress tests to use run_solution_on_testcase
- migrate a few occurrences of @functoos.lru_cache
- fix bug when teeing interactive problem communication
- use orderedset to store tracked solutions to guarantee run order
- **cache**: add global cache to stats
- **cache**: convert src inputs to digests when file symlinks to digest
- add profiling utilities
- ignore property error
- **cache**: symlink to storage where possible
- **cache**: add symlink to backend when available from get_file
- use description to signal sanitization
- **cache**: add Filecacher in a few more places
- **run**: show error when running with non-existing solutions
- **preset**: fix default preset
- fix default preset olymp.sty

## 0.7.0 (2025-06-23)

### Feat

- **preset**: add `rbx contest init` command
- **lint**: add YAML linting config to go hand-to-hand with VSCode
- **lint**: add linting for presets

### Fix

- **lint**: fix Problem -> Package schema name

## 0.6.1 (2025-06-23)

### Fix

- fix publishing

## 0.6.0 (2025-06-23)
