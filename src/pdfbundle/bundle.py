"""The `.manuel.zip` format: one manual split into several PDFs, kept as one zip file.

Layout: `manifest.json` first (stored), then the PDFs, flat, in reading order. Each PDF is compressed with deflate when
that saves something (vector manuals), stored as is otherwise (scans). The manifest records, for each section, its file
name in the archive, its label, the name and SHA-1 of the original file (to recognise it later) and its size.
"""

import hashlib
import json
import os
import re
import zipfile
import zlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import IO, Any, Self

FORMAT = "pdfbundle"
VERSION = 1
SUFFIX = ".manuel.zip"
MANIFEST = "manifest.json"
SAMPLE = 1 << 20  # bytes read to decide whether a PDF is worth compressing
MIN_GAIN = 0.05  # below 5 % saved, the PDF is stored as is
CHUNK = 4 << 20
MEMBER = re.compile(r"^(?P<bundle>.*?\.manuel\.zip)/(?P<part>[^/]+)$", re.IGNORECASE)


class BundleError(Exception):
    """An archive that cannot be written or read; the message is meant for the user (French)."""


@dataclass(frozen=True)
class Part:
    file: str  # name inside the archive
    label: str  # section name shown to the reader
    sha1: str  # fingerprint of the original PDF
    size: int
    origin: str = ""  # original file name

    def to_dict(self) -> dict[str, Any]:
        return {"file": self.file, "label": self.label, "sha1": self.sha1, "size": self.size, "origin": self.origin}


@dataclass(frozen=True)
class Manifest:
    title: str
    parts: tuple[Part, ...]
    make: str | None = None
    model: str | None = None
    codes: list[str] = field(default_factory=list)
    language: str | None = None
    source: str | None = None
    created: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": FORMAT,
            "version": VERSION,
            "title": self.title,
            "make": self.make,
            "model": self.model,
            "codes": self.codes,
            "language": self.language,
            "source": self.source,
            "created": self.created,
            "parts": [p.to_dict() for p in self.parts],
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Self:
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise BundleError("manifest.json n'est pas celui d'un manuel pdfbundle")
        if data.get("version") != VERSION:
            raise BundleError(f"version {data.get('version')} du format non prise en charge (attendue : {VERSION})")
        try:
            parts = tuple(
                Part(
                    file=str(p["file"]),
                    label=str(p.get("label") or Path(str(p["file"])).stem),
                    sha1=str(p["sha1"]),
                    size=int(p["size"]),
                    origin=str(p.get("origin") or ""),
                )
                for p in data["parts"]
            )
            return cls(
                title=str(data["title"]),
                parts=parts,
                make=data.get("make"),
                model=data.get("model"),
                codes=list(data.get("codes") or []),
                language=data.get("language"),
                source=data.get("source"),
                created=data.get("created"),
                extra=dict(data.get("extra") or {}),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise BundleError(f"manifest.json incomplet ({exc})") from exc


def valid_part_name(name: str) -> bool:
    return (
        bool(name)
        and "/" not in name
        and "\\" not in name
        and not name.startswith(".")
        and name != MANIFEST
        and name.lower().endswith(".pdf")
    )


def split_member_path(rel: str) -> tuple[str, str] | None:
    """`02_Engine/X.manuel.zip/EC.pdf` -> (`02_Engine/X.manuel.zip`, `EC.pdf`); None for any other path."""
    match = MEMBER.match(rel)
    return (match["bundle"], match["part"]) if match else None


def is_bundle_name(name: str) -> bool:
    return name.lower().endswith(SUFFIX)


def fingerprint(path: Path) -> str:
    digest = hashlib.sha1()  # noqa: S324 - content fingerprint, not security
    with path.open("rb") as fh:
        while chunk := fh.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def worth_compressing(path: Path) -> bool:
    with path.open("rb") as fh:
        sample = fh.read(SAMPLE)
    return bool(sample) and len(zlib.compress(sample, 6)) < (1 - MIN_GAIN) * len(sample)


def pack(
    sources: Sequence[Path | tuple[Path, str]],
    target: Path,
    *,
    title: str,
    make: str | None = None,
    model: str | None = None,
    codes: Iterable[str] = (),
    language: str | None = None,
    source: str | None = None,
    extra: dict[str, Any] | None = None,
    overwrite: bool = False,
) -> Manifest:
    """Write `target` from the PDFs in reading order (a path, or a path and its label). The originals are untouched."""
    if not is_bundle_name(target.name):
        raise BundleError(f"{target.name} : le nom doit finir par {SUFFIX}")
    if target.exists() and not overwrite:
        raise BundleError(f"{target} existe déjà")
    if not sources:
        raise BundleError("aucun PDF à mettre dans le manuel")
    entries: list[tuple[Path, Part]] = []
    used: set[str] = set()
    for index, item in enumerate(sources, start=1):
        path, label = item if isinstance(item, tuple) else (item, item.stem)
        if not path.is_file() or not valid_part_name(path.name):
            raise BundleError(f"{path} n'est pas un PDF")
        name = path.name if path.name.lower() not in used else f"{index:03d}_{path.name}"
        used.add(name.lower())
        entries.append((path, Part(name, label, fingerprint(path), path.stat().st_size, path.name)))
    manifest = Manifest(
        title=title,
        parts=tuple(part for _, part in entries),
        make=make,
        model=model,
        codes=list(codes),
        language=language,
        source=source,
        created=datetime.now(UTC).isoformat(timespec="seconds"),
        extra=extra or {},
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".partial")
    try:
        with zipfile.ZipFile(tmp, "w", allowZip64=True) as zf:
            zf.writestr(MANIFEST, json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2))
            for path, part in entries:
                method = zipfile.ZIP_DEFLATED if worth_compressing(path) else zipfile.ZIP_STORED
                zf.write(path, part.file, compress_type=method)
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)
    return manifest


class Bundle:
    """An open `.manuel.zip`, read only: its manifest and its sections."""

    def __init__(self, path: Path):
        self.path = Path(path)
        try:
            self._zip = zipfile.ZipFile(self.path)
        except FileNotFoundError as exc:
            raise BundleError(f"{self.path} introuvable") from exc
        except (zipfile.BadZipFile, OSError) as exc:
            raise BundleError(f"{self.path.name} n'est pas une archive zip lisible") from exc
        try:
            self.manifest = self._read_manifest()
        except BaseException:
            self._zip.close()
            raise
        self._parts = {p.file: p for p in self.manifest.parts}

    def _read_manifest(self) -> Manifest:
        try:
            raw = self._zip.read(MANIFEST)
        except KeyError as exc:
            raise BundleError(f"{self.path.name} : pas de manifest.json") from exc
        try:
            data = json.loads(raw)
        except ValueError as exc:
            raise BundleError(f"{self.path.name} : manifest.json illisible") from exc
        manifest = Manifest.from_dict(data)
        names = set(self._zip.namelist())
        for part in manifest.parts:
            if not valid_part_name(part.file):
                raise BundleError(f"{self.path.name} : nom de section refusé ({part.file})")
            if part.file not in names:
                raise BundleError(f"{self.path.name} : section manquante ({part.file})")
        return manifest

    @property
    def parts(self) -> tuple[Part, ...]:
        return self.manifest.parts

    def part(self, name: str) -> Part:
        try:
            return self._parts[name]
        except KeyError as exc:
            raise BundleError(f"{name} n'est pas dans le manuel {self.path.name}") from exc

    def open(self, name: str) -> IO[bytes]:
        return self._zip.open(self.part(name).file)

    def read(self, name: str) -> bytes:
        return self._zip.read(self.part(name).file)

    def verify(self) -> list[str]:
        """The problems found (empty when every section is intact)."""
        problems = []
        for part in self.parts:
            digest, size = hashlib.sha1(), 0  # noqa: S324 - content fingerprint
            try:
                with self._zip.open(part.file) as fh:
                    while chunk := fh.read(CHUNK):
                        digest.update(chunk)
                        size += len(chunk)
            except (zipfile.BadZipFile, OSError, zlib.error) as exc:
                problems.append(f"{part.file} : illisible ({exc})")
                continue
            if digest.hexdigest() != part.sha1 or size != part.size:
                problems.append(f"{part.file} : empreinte différente (fichier modifié ou abîmé)")
        return problems

    def close(self) -> None:
        self._zip.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def unpack(path: Path, dest: Path) -> list[Path]:
    """Write every section back as a plain PDF in `dest`; the paths written."""
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    with Bundle(path) as bundle:
        for part in bundle.parts:
            out = dest / part.file
            with bundle.open(part.file) as src, out.open("wb") as fh:
                while chunk := src.read(CHUNK):
                    fh.write(chunk)
            written.append(out)
    return written
