import contextlib
import dataclasses
import enum
import functools
import json
import os
import os.path
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Type,
    TypeVar,
    Union,
)

import dotenv
import rich
import rich.markup
import rich.prompt
import rich.status
import ruyaml
import typer
import yaml
from packaging.version import InvalidVersion
from packaging.version import Version as PyPIVersion
from pydantic import BaseModel, model_validator
from rich import text
from rich.highlighter import JSONHighlighter

from rbx import __version__
from rbx.console import console

T = TypeVar('T', bound=BaseModel)
_R = TypeVar('_R')


@dataclasses.dataclass(frozen=True)
class Removed:
    """Annotation flag marking a model field that has been removed.

    Pair it with Pydantic's native ``Field(deprecated=...)`` on a model that inherits
    :class:`RejectsRemovedFields`::

        legacy: Annotated[Optional[str], Removed()] = Field(
            default=None, deprecated='Use `new_field` instead (removed in v1).'
        )

    The ``deprecated`` text is the single source of truth: it renders the field as
    deprecated in the schema/docs AND becomes the error message if a config still sets
    the field. Unlike a bare ``deprecated`` field -- which only warns on attribute
    access and stays usable -- a ``Removed`` field is a hard load-time error.
    """


class RejectsRemovedFields(BaseModel):
    """Base model that rejects any field flagged with :class:`Removed`.

    A config that still sets a removed field fails to load with that field's
    ``deprecated`` message. Pair with ``model_config = ConfigDict(extra='forbid')`` so
    unknown fields are rejected too.
    """

    @model_validator(mode='before')
    @classmethod
    def _reject_removed_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        for name, field in cls.model_fields.items():
            if not any(isinstance(m, Removed) for m in field.metadata):
                continue
            keys = {name}
            if field.alias is not None:
                keys.add(field.alias)
            if keys & data.keys():
                message = (
                    field.deprecated
                    if isinstance(field.deprecated, str)
                    else f'`{name}` was removed.'
                )
                raise ValueError(message)
        return data


def loop_agnostic_async_cache(
    fn: Callable[..., Awaitable[_R]],
) -> Callable[..., Awaitable[_R]]:
    """Memoize a coroutine function with a plain, loop-agnostic dict.

    Unlike ``async_lru.alru_cache``, this does not bind the cache (nor any
    in-flight ``asyncio.Task``) to the event loop that first awaited it. That
    makes it safe to reach the same cached coroutine from multiple event loops
    -- e.g. the main loop during ``rbx build`` and the detached
    ``AsyncExecutor`` loop during ``rbx run``'s checker phase (see #462).

    Only completed results are cached, so concurrent callers may recompute the
    value; this is fine for idempotent, content-addressed lookups.

    Exposes ``cache_clear()`` so it stays compatible with the test-isolation
    sweep in ``rbx.testing_utils.clear_all_functools_cache``.
    """
    cache: Dict[Any, _R] = {}

    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> _R:
        key = (args, tuple(sorted(kwargs.items())))
        try:
            return cache[key]
        except KeyError:
            pass
        result = await fn(*args, **kwargs)
        cache[key] = result
        return result

    wrapper.cache_clear = cache.clear  # type: ignore[attr-defined]
    return wrapper


APP_NAME = 'rbx'
PIP_NAME = 'rbx.cp'
DOTENV_FILES = ['.env', '.env.local']
PathOrStr = Union[pathlib.Path, str]


def _find_dotenv_at(path: pathlib.Path, name: str) -> Optional[pathlib.Path]:
    while True:
        candidate = path / name
        if candidate.is_file():
            return candidate
        if path.parent == path:
            return None
        path = path.parent


@functools.cache
def _read_dotenv_at(path: pathlib.Path) -> Dict[str, str]:
    """Parse the dotenv files nearest to `path`, walking up the directory tree.

    Later entries of `DOTENV_FILES` override earlier ones, and each of them is
    looked up independently -- a `.env.local` further up still overrides a
    `.env` sitting right next to `path`.
    """
    res: Dict[str, str] = {}
    for name in DOTENV_FILES:
        file = _find_dotenv_at(path, name)
        if file is None:
            continue
        res.update(
            {
                key: value
                for key, value in dotenv.dotenv_values(file).items()
                if value is not None
            }
        )
    return res


def load_dotenv():
    """Inject the variables of the nearest dotenv files into the environment.

    This is called once from the `rbx` root callback, so every command already
    sees the dotenv variables in plain `os.environ`.
    """
    os.environ.update(_read_dotenv_at(pathlib.Path.cwd()))


class SemVerCompatibility(enum.Enum):
    COMPATIBLE = 'compatible'
    OUTDATED = 'outdated'
    BREAKING_CHANGE = 'breaking_change'


def get_version() -> str:
    return __version__.__version__


def get_semver(pypi_version: Optional[str] = None) -> PyPIVersion:
    return PyPIVersion(pypi_version or get_version())


def is_valid_semver(version: str) -> bool:
    try:
        PyPIVersion(version)
        return True
    except InvalidVersion:
        return False


def get_upgrade_command(
    version: Optional[Union[str, PyPIVersion]] = None,
) -> str:
    parsed_version = (
        get_semver(version) if isinstance(version, str) else version
    ) or get_semver()
    return f'uv tool install --reinstall "{PIP_NAME}>={parsed_version.major}.0,<{parsed_version.major + 1}.0"'


def check_version_compatibility_between(
    installed: str,
    required: str,
) -> SemVerCompatibility:
    installed_version = get_semver(installed)
    required_version = get_semver(required)
    if installed_version < required_version:
        return SemVerCompatibility.OUTDATED
    if installed_version.major > required_version.major:
        return SemVerCompatibility.BREAKING_CHANGE
    return SemVerCompatibility.COMPATIBLE


def check_version_compatibility(required: str) -> SemVerCompatibility:
    installed = get_version()
    return check_version_compatibility_between(installed, required)


def print_open_fd_count(id: Optional[str] = None) -> None:
    import psutil

    try:
        open_fds = get_open_fds()
        print(f'Number of opened file descriptors for {id or "..."}: {open_fds}')
    except psutil.AccessDenied:
        print('Access denied. Run with appropriate permissions (e.g., sudo) if needed.')
    except Exception as e:
        print(f'An error occurred: {e}')


class FdLeakDetector:
    def __init__(self, id: Optional[str] = None, diff: bool = False):
        self.open_fds = 0
        self.id = id
        self.diff = diff

    def __enter__(self):
        self.open_fds = get_open_fds()
        return self

    def __exit__(self, *args, **kwargs):
        open_fds = get_open_fds()
        if open_fds > self.open_fds:
            print(
                f'File descriptor leak detected for {self.id or "..."}: {open_fds - self.open_fds} new file descriptors opened'
            )
        elif self.diff and open_fds < self.open_fds:
            print(
                f'File descriptor diff detected for {self.id or "..."}: {self.open_fds - open_fds} file descriptors closed'
            )
        self.open_fds = open_fds


def create_and_write(path: pathlib.Path, *args, **kwargs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(*args, **kwargs)


def is_interactive_tty() -> bool:
    """Whether both stdin and stdout are attached to a terminal.

    Named ``_tty`` to avoid ambiguity with interactive (communication)
    problems elsewhere in the codebase.
    """
    return sys.stdin.isatty() and sys.stdout.isatty()


def highlight_str(s: str) -> text.Text:
    txt = text.Text(s)
    JSONHighlighter().highlight(txt)
    return txt


def escape_markup(s: str) -> str:
    return rich.markup.escape(s, _escape=re.compile(r'(\\*)(\[)').sub)


ANSI_RE = re.compile(r'\x1b\[[0-9;]*[a-zA-Z]')


def strip_ansi_codes(text: str) -> str:
    """
    Removes ANSI escape codes (including color codes) from a string.
    """
    return ANSI_RE.sub('', text)


def abspath(path: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(os.path.abspath(path))


def relpath(path: pathlib.Path, base: pathlib.Path) -> pathlib.Path:
    if sys.version_info >= (3, 12):
        return path.relative_to(base, walk_up=True)
    else:
        return pathlib.Path(os.path.relpath(path, base))


def relcwd(path: pathlib.Path) -> pathlib.Path:
    cwd = abspath(pathlib.Path())
    path = abspath(path)

    if not path.is_relative_to(cwd):
        raise ValueError(f'relcwd: {path} is not relative to {cwd}')

    return path.relative_to(cwd)


def is_path_ancestor_of(ancestor: pathlib.Path, path: pathlib.Path) -> bool:
    return path.resolve().is_relative_to(ancestor.resolve())


def highlight_json_obj(obj: Any) -> text.Text:
    js = json.dumps(obj)
    return highlight_str(js)


def normalize_with_underscores(s: str) -> str:
    res = s.replace(' ', '_').replace('.', '_').strip('_')
    final = []

    last = ''
    for c in res:
        if c == '_' and last == c:
            continue
        last = c
        final.append(c)
    return ''.join(final)


def get_app_path() -> pathlib.Path:
    app_dir = typer.get_app_dir(APP_NAME)
    return pathlib.Path(app_dir)


def _relax_schema(node):
    """Drop `additionalProperties: false` so a pinned schema tolerates keys
    added by newer rbx versions. rbx itself still rejects unknown keys at load
    time (models are `extra='forbid'`), so typos are caught by the tool."""
    if isinstance(node, dict):
        return {
            k: _relax_schema(v)
            for k, v in node.items()
            if not (k == 'additionalProperties' and v is False)
        }
    if isinstance(node, list):
        return [_relax_schema(item) for item in node]
    return node


def dump_schema_str(model: Type[BaseModel]) -> str:
    return json.dumps(_relax_schema(model.model_json_schema()), indent=4)


def dump_schema(model: Type[BaseModel], path: pathlib.Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    schema = dump_schema_str(model)
    path.write_text(schema)


def ensure_schema(model: Type[BaseModel]) -> pathlib.Path:
    path = get_app_path() / 'schemas' / f'{model.__name__}.json'
    dump_schema(model, path)
    return abspath(path)


def model_json(model: BaseModel) -> str:
    return model.model_dump_json(indent=4, exclude_unset=True, exclude_none=True)


def uploaded_schema_path(model: Type[BaseModel]) -> str:
    return f'https://rsalesc.github.io/rbx/schemas/{model.__name__}.json'


# libyaml-backed emitter when available: same output, several times faster.
_SAFE_DUMPER = getattr(yaml, 'CSafeDumper', yaml.SafeDumper)


def write_text_atomic(path: pathlib.Path, text: str) -> None:
    """Replace `path` with `text` in one step, so no reader sees a partial file.

    For files rbx rewrites while something else may be reading them -- the run
    artifacts the VS Code extension watches. A plain `write_text` truncates
    first, and a reader landing mid-write sees half a YAML document that still
    parses. The temp file sits beside the target so the rename never crosses a
    filesystem, which is what makes it atomic.
    """
    write_bytes_atomic(path, text.encode('utf-8'))


def write_bytes_atomic(path: pathlib.Path, data: bytes) -> None:
    """`write_text_atomic` for binary content: a statement PDF an editor
    reloads the moment it changes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        'wb',
        dir=str(path.parent),
        prefix=f'.{path.name}.',
        delete=False,
    ) as handle:
        temp = pathlib.Path(handle.name)
        handle.write(data)
    try:
        # The temp file is created 0600; the file it replaces should not be.
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def model_to_yaml(
    model: BaseModel, root: Optional[pathlib.Path] = None, **kwargs
) -> str:
    """Convert model to YAML string with proper boolean handling.

    This function works around Pydantic's issue where Union[str, int, float, bool]
    fields convert booleans to floats when using mode='json'.
    """
    # Use regular dump to preserve boolean types
    data = model.model_dump(exclude_unset=True, exclude_none=True)

    # Ensure the result is JSON-serializable by converting any non-JSON types
    json_safe_data = _ensure_json_serializable(data)

    # Add schema path comment and convert to YAML.
    # Function-local import: rbx.box.presets imports this module.
    from rbx.box.schema_urls import is_published, schema_url

    schema_comment = ''
    # Only a published schema: a URL naming no file is an editor error.
    if is_published(model.__class__):
        path = schema_url(model.__class__, root or pathlib.Path())
        schema_comment = f'# yaml-language-server: $schema={path}\n\n'

    yaml_content = yaml.dump(
        json_safe_data,
        Dumper=_SAFE_DUMPER,
        sort_keys=False,
        allow_unicode=True,
        **kwargs,
    )

    return schema_comment + yaml_content


def _ensure_json_serializable(obj):
    """Recursively ensure an object is JSON-serializable while preserving booleans."""
    from datetime import date, datetime
    from enum import Enum
    from pathlib import Path
    from uuid import UUID

    from rbx.autoenum import AutoEnum

    if isinstance(obj, dict):
        return {k: _ensure_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_ensure_json_serializable(item) for item in obj]
    elif isinstance(obj, tuple):
        return [_ensure_json_serializable(item) for item in obj]
    elif isinstance(obj, set):
        return [_ensure_json_serializable(item) for item in obj]
    elif isinstance(obj, AutoEnum):
        return str(obj)
    elif isinstance(obj, Enum):
        return obj.value
    elif isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    elif isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif isinstance(obj, UUID):
        return str(obj)
    elif isinstance(obj, Path):
        return str(obj)
    else:
        # For any other type, try to convert to string
        return str(obj)


def model_from_yaml(model: Type[T], s: str) -> T:
    try:
        data = yaml.safe_load(s)
    except yaml.constructor.ConstructorError as exc:
        if "tag '!include'" in str(exc):
            raise ValueError(
                '`!include` is not supported here: this loader reads YAML from a '
                'string and so has no directory to resolve fragment paths against. '
                'Only user-authored config files loaded through '
                'rbx.box.yaml_validation.load_yaml_model support `!include`.'
            ) from exc
        raise
    return model(**data)


def validate_field(model: Type[T], field: str, value: Any):
    model.__pydantic_validator__.validate_assignment(
        model.model_construct(), field, value
    )


def save_ruyaml(path: pathlib.Path, yml: ruyaml.YAML, data: ruyaml.Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w') as f:
        yml.dump(data, f)


@functools.cache
def get_empty_sentinel_path() -> pathlib.Path:
    path = get_app_path() / '.empty'
    path.write_text('')
    return path


@contextlib.contextmanager
def no_progress(status: Optional[rich.status.Status]):
    if status:
        status.stop()
    yield
    if status:
        status.start()


def confirm_on_status(status: Optional[rich.status.Status], *args, **kwargs) -> bool:
    with no_progress(status):
        res = rich.prompt.Confirm.ask(*args, **kwargs, console=console)
    return res


def get_available_cpu_count() -> int:
    if sys.platform == 'linux':
        return len(os.sched_getaffinity(0)) or 1
    return os.cpu_count() or 1


def get_open_fds() -> int:
    import psutil

    try:
        current_process = psutil.Process()
        open_fds = current_process.num_fds()
        return open_fds
    except psutil.AccessDenied:
        return 0
    except Exception as e:
        print(f'An error occurred: {e}')
        return 0

    # fds = []
    # soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    # for fd in range(0, soft):
    #     try:
    #         fcntl.fcntl(fd, fcntl.F_GETFD)
    #     except IOError:
    #         continue
    #     fds.append(fd)
    # return fds


def is_arm() -> bool:
    arch = platform.machine().lower()
    return arch.startswith('arm') or arch.startswith('aarch')


def command_exists(command, flags: Optional[List[str]] = None):
    try:
        subprocess.run(
            [command] + (flags or []),
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return True
    except FileNotFoundError:
        return False
    except subprocess.CalledProcessError:
        return True


@contextlib.contextmanager
def new_cd(x: pathlib.Path):
    d = os.getcwd()

    # This could raise an exception, but it's probably
    # best to let it propagate and let the caller
    # deal with it, since they requested x
    os.chdir(x)

    try:
        yield

    finally:
        # This could also raise an exception, but you *really*
        # aren't equipped to figure out what went wrong if the
        # old working directory can't be restored.
        os.chdir(d)


def _safe_match(matcher, path):
    try:
        return matcher(path)
    except ValueError:
        return False


def copytree_honoring_gitignore(
    src: pathlib.Path, dst: pathlib.Path, extra_gitignore: Optional[str] = None
):
    from gitignore_parser import parse_gitignore, parse_gitignore_str

    ignore_matchers = []

    if extra_gitignore is not None:
        ignore_matchers.append(parse_gitignore_str(extra_gitignore, base_dir=src))

    for file in src.rglob('.gitignore'):
        if file.is_file():
            ignore_matchers.append(parse_gitignore(file))

    # TODO: use recursive walk
    for file in src.rglob('*'):
        matching_file = file
        ignored = False
        while matching_file.is_relative_to(src):
            if any(
                _safe_match(ignore_matcher, matching_file)
                for ignore_matcher in ignore_matchers
            ):
                ignored = True
                break
            matching_file = matching_file.parent
        if ignored:
            continue
        rel = relpath(file, src)
        if file.is_file():
            write_to = dst / rel
            write_to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, write_to)


class Elapsed:
    """Wall time since it was created, on the monotonic clock.

    Monotonic rather than `time.time`, because every use of this is a *duration*
    reported to the setter and a clock adjustment mid-run would otherwise show a
    negative one.
    """

    def __init__(self) -> None:
        self._started = time.monotonic()

    @property
    def seconds(self) -> float:
        return time.monotonic() - self._started

    def __str__(self) -> str:
        """One decimal below ten seconds, whole seconds above.

        Whole seconds alone would leave a ticker reading `0s` on every frame of
        anything sub-second -- which looks exactly as frozen as no ticker at all,
        and is the one thing this exists to prevent. Above ten seconds the
        decimal is noise on a number nobody reads that precisely.
        """
        seconds = self.seconds
        if seconds < 10:
            return f'{seconds:.1f}s'
        return f'{int(seconds)}s'


class StatusProgress(rich.status.Status):
    _message: str
    processed: int
    keep: bool
    total: int

    def __init__(
        self,
        message: str,
        formatted_message: Optional[str] = None,
        keep: bool = False,
        total: int = 0,
    ):
        self._message = formatted_message or message
        self.keep = keep
        self.processed = 0
        self.total = total
        super().__init__(message.format(processed=0, total=total), console=console)
        self.start()

    def __enter__(self):
        super().__enter__()
        return self

    def __exit__(self, *args, **kwargs):
        super().__exit__(*args, **kwargs)
        if self.keep:
            console.print(
                self._message.format(processed=self.processed, total=self.total)
            )

    def update_with_progress(self, processed: int, total: Optional[int] = None):
        self.processed = processed
        if total is not None:
            self.total = total
        self.update(self._message.format(processed=processed, total=self.total))

    def step(self, delta: int = 1):
        self.processed += delta
        self.update_with_progress(self.processed)

    def omit(self):
        self.keep = False


def environ() -> Dict[str, str]:
    """The environment as seen by rbx, dotenv files included.

    `load_dotenv()` already puts these variables in `os.environ` for every CLI
    invocation, so plain `os.environ` is enough almost everywhere. This is for
    the few callers that may also run outside the root callback, or from a
    directory nested below the one it ran in; it does not touch the process
    environment.
    """
    res = os.environ.copy()
    res.update(_read_dotenv_at(pathlib.Path.cwd()))
    return res


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f'{size_bytes} B'
    elif size_bytes < 1024**2:
        return f'{size_bytes / 1024:.2f} KiB'
    elif size_bytes < 1024**3:
        return f'{size_bytes / 1024**2:.2f} MiB'
    return f'{size_bytes / 1024**3:.2f} GiB'


def _is_macos() -> bool:
    return sys.platform == 'darwin'


def _is_windows() -> bool:
    return sys.platform == 'win32'


def _is_wsl() -> bool:
    if sys.platform != 'linux':
        return False
    try:
        return 'microsoft' in platform.uname().release.lower()
    except Exception:
        return False


def _external_env():
    """The environment for a program that may outlive rbx: TMPDIR as it was
    before rbx redirected it, not a temp session removed when rbx exits."""
    from rbx.box import tempdirs

    return tempdirs.external_env()


def start_file(path: pathlib.Path):
    env = _external_env()
    if _is_macos():
        subprocess.call(('open', str(path)), env=env)
    elif _is_windows():
        os.startfile(str(path))
    elif _is_wsl():
        wsl_path = (
            subprocess.check_output(['wslpath', '-w', str(path)])
            .decode('utf-8')
            .strip()
        )
        subprocess.call(
            ['powershell.exe', '-NoProfile', '-Command', 'Start-Process', wsl_path],
            env=env,
        )
    else:  # linux variants
        subprocess.call(('xdg-open', str(path)), env=env)


def start_symlinkable_file(path: pathlib.Path):
    from rbx.box import tempdirs

    # Not removed when rbx exits: `open` and `xdg-open` return at once and the
    # viewer reads the file later. The viewer folder prunes day-old entries.
    # A unique subdirectory per file, to keep its name without conflicts.
    temp_dir = pathlib.Path(tempfile.mkdtemp(dir=tempdirs.viewer_tmp()))

    # We want to preserve the name of the file
    temp_path = temp_dir / path.name
    temp_path.write_bytes(path.read_bytes())
    start_file(temp_path)
