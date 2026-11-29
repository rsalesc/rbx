import dataclasses
import io
import logging
import os
import pathlib
import tempfile
import typing
from abc import ABC, abstractmethod
from typing import IO, AnyStr, Dict, List, Optional, Type, TypeVar

import lz4.frame
from filelock import BaseAsyncFileLock
from pydantic import BaseModel

from rbx import utils
from rbx.grading import grading_context
from rbx.grading.judge.lock import make_async_file_lock

logger = logging.getLogger(__name__)

# Mode of every file the store creates, whatever it holds. Stored files are
# content-addressed and shared, so their mode is fixed when they are created
# and never changed by whoever uses them: a sandbox runs an executable through
# a symlink to the stored file, so the file must already be executable, and a
# later identical copy must not differ from it in anything, mode included.
STORED_FILE_MODE = 0o755

TOMBSTONE = 'x'

BaseModelT = TypeVar('BaseModelT', bound=BaseModel)


def copyfileobj(
    source_fobj: IO[AnyStr],
    destination_fobj: IO[AnyStr],
    buffer_size=io.DEFAULT_BUFFER_SIZE,
    maxlen: Optional[int] = None,
):
    """Read all content from one file object and write it to another.
    Repeatedly read from the given source file object, until no content
    is left, and at the same time write the content to the destination
    file object. Never read or write more than the given buffer size.
    Be cooperative with other greenlets by yielding often.
    source_fobj (fileobj): a file object open for reading, in either
        binary or str mode (doesn't need to be buffered).
    destination_fobj (fileobj): a file object open for writing, in the
        same mode as the source (doesn't need to be buffered).
    buffer_size (int): the size of the read/write buffer.
    maxlen (int): the maximum number of bytes to copy. If None, copy all.
    """
    if maxlen is None:
        maxlen = -1
    while maxlen:
        buffer = source_fobj.read(buffer_size)
        if len(buffer) == 0:
            break
        if maxlen > 0 and maxlen < len(buffer):
            buffer = buffer[:maxlen]
        while len(buffer) > 0:
            written = destination_fobj.write(buffer)
            buffer = buffer[written:]
            maxlen -= written


COMPRESSION_LEVEL = 5


class CompressionMetadata(BaseModel):
    compression_level: int


@dataclasses.dataclass
class PendingFile:
    fd: IO[bytes]
    filename: str
    metadata: Dict[str, Optional[BaseModel]] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class FileWithMetadata:
    filename: str
    metadata: List[str]


class Storage(ABC):
    """Abstract base class for all concrete storages."""

    @abstractmethod
    async def get_file(self, filename: str) -> IO[bytes]:
        """Retrieve a file from the storage.
        filename (unicode): the path of the file to retrieve.
        return (fileobj): a readable binary file-like object from which
            to read the contents of the file.
        raise (KeyError): if the file cannot be found.
        """
        pass

    @abstractmethod
    async def create_file(
        self, filename: str, overwrite: bool = False
    ) -> Optional[PendingFile]:
        """Create an empty file that will live in the storage.
        Once the caller has written the contents to the file, the commit_file()
        method must be called to commit it into the store.
        filename (unicode): the filename of the file to store.
        overwrite (bool): hand out a pending file even if one is already
            stored under this name, to replace it (commit with overwrite too).
        return (fileobj): a writable binary file-like object on which
            to write the contents of the file, or None if the file is
            already stored (and overwrite is False).
        """
        pass

    @abstractmethod
    async def commit_file(
        self,
        file: PendingFile,
        metadata: Optional[Dict[str, BaseModel]] = None,
        overwrite: bool = False,
    ) -> bool:
        """Commit a file created by create_file() to be stored.
        Given a file object returned by create_file(), this function populates
        the database to record that this file now legitimately exists and can
        be used.
        file (PendingFile): the file to commit.
        metadata (Dict[str, BaseModel]): the metadata of the file.
        overwrite (bool): atomically replace a file already stored under this
            name, rather than keeping it.
        return (bool): True if the file was committed successfully, False if
            there was already a file with the same filename in the database. This
            shouldn't make any difference to the caller, except for testing
            purposes!
        """
        pass

    @abstractmethod
    async def set_metadata(self, filename: str, key: str, value: Optional[BaseModel]):
        """Set the metadata of a file given its filename.
        filename (unicode): the filename of the file to set the metadata.
        key (unicode): the key of the metadata to set.
        value (BaseModel): the value of the metadata to set.
        """
        pass

    @abstractmethod
    async def get_metadata(
        self, filename: str, key: str, model_cls: Type[BaseModel]
    ) -> Optional[BaseModel]:
        """Get the metadata of a file given its filename and key.
        filename (unicode): the filename of the file to get the metadata.
        key (unicode): the key of the metadata to get.
        model_cls (Type[BaseModel]): the model class of the metadata.
        return (BaseModel): the value of the metadata.
        raise (KeyError): if the file cannot be found.
        """
        pass

    @abstractmethod
    async def list_metadata(self, filename: str) -> List[str]:
        """List the metadata of a file given its filename.
        filename (unicode): the filename of the file to list the metadata.
        return (List[str]): the list of metadata keys.
        """
        pass

    @abstractmethod
    async def exists(self, filename: str) -> bool:
        """Check if a file exists in the storage."""
        pass

    @abstractmethod
    async def get_size(self, filename: str) -> int:
        """Return the size of a file given its filename.
        filename (unicode): the filename of the file to calculate the size
            of.
        return (int): the size of the file, in bytes.
        raise (KeyError): if the file cannot be found.
        """
        pass

    @abstractmethod
    async def delete(self, filename: str):
        """Delete a file from the storage.
        filename (unicode): the filename of the file to delete.
        """
        pass

    @abstractmethod
    async def list(self) -> List[FileWithMetadata]:
        """List the files available in the storage.
        return ([(unicode, unicode)]): a list of pairs, each
            representing a file in the form (filename, description).
        """
        pass

    @abstractmethod
    async def path_for_symlink(self, filename: str) -> Optional[pathlib.Path]:
        pass

    @abstractmethod
    async def filename_from_symlink(self, link: pathlib.Path) -> Optional[str]:
        pass


class NullStorage(Storage):
    """This backend is always empty, it just drops each file that
    receives. It looks mostly like /dev/null. It is useful when you
    want to just rely on the caching capabilities of FileCacher for
    very short-lived and local storages.

    """

    async def get_file(self, digest: str) -> IO[bytes]:
        raise KeyError('File not found.')

    async def create_file(
        self, digest: str, overwrite: bool = False
    ) -> Optional[PendingFile]:
        return None

    async def commit_file(
        self,
        file: PendingFile,
        metadata: Optional[Dict[str, BaseModel]] = None,
        overwrite: bool = False,
    ) -> bool:
        return False

    async def set_metadata(self, filename: str, key: str, value: Optional[BaseModel]):
        pass

    async def get_metadata(
        self, filename: str, key: str, model_cls: Type[BaseModel]
    ) -> Optional[BaseModel]:
        raise KeyError('File not found.')

    async def list_metadata(self, filename: str) -> List[str]:
        return []

    async def exists(self, filename: str) -> bool:
        return False

    async def get_size(self, digest: str) -> int:
        raise KeyError('File not found.')

    async def delete(self, digest: str):
        pass

    async def list(self) -> List[FileWithMetadata]:
        return list()

    async def path_for_symlink(self, digest: str) -> Optional[pathlib.Path]:
        return None

    async def filename_from_symlink(self, link: pathlib.Path) -> Optional[str]:
        return None


class FilesystemStorage(Storage):
    """This class implements a backend for FileCacher that keeps all
    the files in a file system directory, named after their filename.
    """

    path: pathlib.Path
    compress: bool
    lock: BaseAsyncFileLock

    def __init__(self, path: pathlib.Path, compress: bool = False):
        """Initialize the backend.
        path (string): the base path for the storage.
        """
        self.path = path
        self.compress = compress
        # Create the directory if it doesn't exist
        (path / '.metadata').mkdir(parents=True, exist_ok=True)
        # Place the lock in the parent directory so it doesn't appear in list().
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = make_async_file_lock(path.parent / f'{path.name}.lock')

    async def get_file(self, filename: str) -> IO[bytes]:
        """See FileCacherBackend.get_file()."""
        file_path = self.path / filename

        if not file_path.is_file():
            raise KeyError('File not found.')

        compression_metadata = await self.get_metadata(
            filename, 'compression', CompressionMetadata
        )
        if compression_metadata is not None:
            return typing.cast(
                IO[bytes],
                lz4.frame.open(
                    file_path,
                    mode='rb',
                    compression_level=compression_metadata.compression_level,
                ),
            )
        return file_path.open('rb')

    async def create_file(
        self, filename: str, overwrite: bool = False
    ) -> Optional[PendingFile]:
        """See FileCacherBackend.create_file()."""
        # Check if the file already exists. Return None if so, to inform the
        # caller they don't need to store the file.
        async with self.lock:
            file_path = self.path / filename

            if file_path.is_file() and not overwrite:
                return None

            # Create a temporary file in the same directory
            # Use only the basename for the suffix to avoid issues with subdirectories
            filename_basename = pathlib.Path(filename).name
            temp_file = tempfile.NamedTemporaryFile(
                'wb',
                delete=False,
                prefix='.tmp.',
                suffix=f'.{filename_basename}',
                dir=self.path,
            )
            os.fchmod(temp_file.fileno(), STORED_FILE_MODE)
            metadata: Dict[str, Optional[BaseModel]] = {'compression': None}
            if self.compress or grading_context.should_compress():
                fd_name = temp_file.name
                level = grading_context.get_compression_level()
                temp_file = typing.cast(
                    IO[bytes],
                    lz4.frame.open(
                        temp_file,
                        mode='wb',
                        compression_level=level,
                    ),
                )
                temp_file.name = fd_name  # type: ignore
                metadata['compression'] = CompressionMetadata(compression_level=level)

            return PendingFile(fd=temp_file, filename=filename, metadata=metadata)

    async def commit_file(
        self,
        file: PendingFile,
        metadata: Optional[Dict[str, BaseModel]] = None,
        overwrite: bool = False,
    ) -> bool:
        """See FileCacherBackend.commit_file()."""
        async with self.lock:
            file.fd.close()

            file_path: pathlib.Path = self.path / file.filename
            file_path.parent.mkdir(parents=True, exist_ok=True)

            if metadata is not None:
                for key, value in metadata.items():
                    self._set_metadata(file.filename, key, value)

            # Move it into place in the cache. Skip if it already exists, and
            # delete the temporary file instead -- unless asked to replace it,
            # which the rename does atomically: a reader never finds it missing.
            if overwrite or not file_path.is_file():
                # The pending file's own metadata (its compression) describes
                # *these* bytes, so it is written only when they are the ones
                # moved in. Written unconditionally, a writer that lost the race
                # to one that compressed would mark a compressed file as plain,
                # and every reader would get LZ4 bytes back.
                for key, value in file.metadata.items():
                    self._set_metadata(file.filename, key, value)
                # There is a race condition here if someone else puts the file here
                # between checking and renaming. Put it doesn't matter in practice,
                # because rename will replace the file anyway (which should be
                # identical).
                pathlib.PosixPath(file.fd.name).rename(file_path)
                return True
            else:
                pathlib.PosixPath(file.fd.name).unlink()
                return False

    def _get_metadata_path(self, filename: str, key: str) -> pathlib.Path:
        return self.path / '.metadata' / f'{filename}__{key}.json'

    def _set_metadata(self, filename: str, key: str, value: Optional[BaseModel]):
        if value is None:
            self._get_metadata_path(filename, key).unlink(missing_ok=True)
        else:
            metadata_path = self._get_metadata_path(filename, key)
            metadata_path.parent.mkdir(parents=True, exist_ok=True)
            # Write through a temporary and rename, so a concurrent reader
            # never observes a half-written sidecar. This is what lets the
            # read paths below run without taking the lock.
            with tempfile.NamedTemporaryFile(
                'w',
                delete=False,
                dir=metadata_path.parent,
                prefix=f'.tmp.{metadata_path.name}.',
            ) as f:
                f.write(value.model_dump_json())
                tmp_name = f.name
            os.replace(tmp_name, metadata_path)

    async def set_metadata(self, filename: str, key: str, value: Optional[BaseModel]):
        async with self.lock:
            if not await self.exists(filename):
                raise KeyError('File not found.')

            self._set_metadata(filename, key, value)

    async def get_metadata(
        self, filename: str, key: str, model_cls: Type[BaseModelT]
    ) -> Optional[BaseModelT]:
        path = self._get_metadata_path(filename, key)
        if not path.is_file():
            return None
        return model_cls.model_validate_json(path.read_text())

    async def list_metadata(self, filename: str) -> List[str]:
        return [
            path.stem.split('__')[1]
            for path in sorted((self.path / '.metadata').glob(f'{filename}__*.json'))
        ]

    async def exists(self, filename: str) -> bool:
        """See FileCacherBackend.exists()."""
        file_path: pathlib.Path = self.path / filename

        return file_path.is_file()

    async def get_size(self, filename: str) -> int:
        """See FileCacherBackend.get_size()."""
        file_path: pathlib.Path = self.path / filename

        if not file_path.is_file():
            raise KeyError('File not found.')

        return file_path.stat().st_size

    async def delete(self, filename: str):
        """See FileCacherBackend.delete()."""
        async with self.lock:
            file_path: pathlib.Path = self.path / filename

            file_path.unlink(missing_ok=True)
            for key in await self.list_metadata(filename):
                self._get_metadata_path(filename, key).unlink(missing_ok=True)

    async def list(self) -> List[FileWithMetadata]:
        """See FileCacherBackend.list()."""
        res = []
        for path in self.path.glob('*'):
            if not path.is_file():
                continue
            filename = str(path.relative_to(self.path))
            res.append(
                FileWithMetadata(
                    filename=filename,
                    metadata=await self.list_metadata(filename),
                )
            )
        return res

    async def path_for_symlink(self, filename: str) -> Optional[pathlib.Path]:
        file_path = self.path / filename
        if not file_path.is_file():
            raise KeyError('File not found.')

        compression_metadata = await self.get_metadata(
            filename, 'compression', CompressionMetadata
        )
        if compression_metadata is not None:
            return None
        return file_path

    async def filename_from_symlink(self, link: pathlib.Path) -> Optional[str]:
        if not link.is_symlink():
            return None

        # Track visited symlinks to detect circular references
        visited = set()
        current = link
        max_depth = 100  # Reasonable limit to prevent infinite loops
        depth = 0

        while current.is_symlink() and depth < max_depth:
            # Convert to absolute path for consistent comparison
            abs_current = utils.abspath(current)

            # Check for circular reference
            if abs_current in visited:
                return None

            visited.add(abs_current)

            # Read the target of the symlink
            target = current.readlink()

            # If target is relative, resolve it relative to the symlink's parent directory
            if not target.is_absolute():
                current = utils.abspath(current.parent / target)
            else:
                current = utils.abspath(target)

            depth += 1

        # If we hit the depth limit, assume circular reference
        if depth >= max_depth:
            return None

        if not current.is_file():
            return None
        if not current.is_relative_to(self.path):
            return None
        return str(current.relative_to(self.path))
