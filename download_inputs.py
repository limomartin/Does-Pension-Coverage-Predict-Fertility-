"""Acquire versioned inputs, verify pinned bytes, and validate registered schemas."""

import argparse
import hashlib
import os
import re
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from struct import error as StructError
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl.utils.exceptions import InvalidFileException

from adapters import education_un, ilostat, worldbank

ROOT = Path(__file__).resolve().parent
KINDS = {"raw", "reference", "substitute"}
COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]*")
FILENAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_.+ -]*[A-Za-z0-9_+-])?")
DIGEST = re.compile(r"[0-9a-f]{64}")
HTML_PREFIX = re.compile(
    rb"(?:<!doctype\s+html\b|<html\b|<head\b|<body\b)", re.IGNORECASE
)
CHUNK_SIZE = 1024 * 1024
USER_AGENT = (
    "PensionCoverageFertilityReplication "
    "(https://github.com/limomartin/Does-Pension-Coverage-Predict-Fertility-)"
)
READERS = {**education_un.READERS, **ilostat.READERS, **worldbank.READERS}


class AcquisitionError(Exception):
    """The manifest or pinned payload is unusable."""


@dataclass(frozen=True)
class PinnedFile:
    version: str
    url: str
    sha256: str
    filename: str


@dataclass(frozen=True)
class Source:
    identifier: str
    kind: str
    payload: PinnedFile | None
    blocked: str | None = None


def load_source(path: Path) -> Source:
    with path.open("rb") as manifest:
        fields = tomllib.load(manifest)
    identifier = path.stem
    if not COMPONENT.fullmatch(identifier):
        raise AcquisitionError("source ID must be a plain path component")
    unknown = fields.keys() - {
        "kind",
        "version",
        "blocked",
        "url",
        "sha256",
        "filename",
    }
    if unknown:
        raise AcquisitionError(f"unknown manifest fields: {', '.join(sorted(unknown))}")
    kind = fields.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise AcquisitionError("kind must be raw, reference or substitute")
    version = fields.get("version")
    if "version" in fields and (
        not isinstance(version, str) or not COMPONENT.fullmatch(version)
    ):
        raise AcquisitionError("version must be a plain path component")
    if "blocked" in fields:
        reason = fields["blocked"]
        if not isinstance(reason, str) or not reason.strip():
            raise AcquisitionError("blocked must explain why the source is unavailable")
        if fields.keys() & {"url", "sha256", "filename"}:
            raise AcquisitionError("blocked source must omit url, sha256 and filename")
        return Source(identifier, kind, payload=None, blocked=reason)
    if version is None:
        raise AcquisitionError("version is required for a downloadable source")
    expected = fields.get("sha256")
    if not isinstance(expected, str) or not DIGEST.fullmatch(expected):
        raise AcquisitionError("sha256 must be 64 lowercase hexadecimal digits")
    filename = fields.get("filename")
    if not isinstance(filename, str) or not FILENAME.fullmatch(filename):
        raise AcquisitionError("filename must be a plain basename")
    url = fields.get("url")
    if not isinstance(url, str):
        raise AcquisitionError("url is required for a downloadable source")
    parts = urlsplit(url)
    remote = parts.scheme == "https" and parts.hostname and parts.username is None
    local = (
        parts.scheme == "file"
        and not parts.netloc
        and parts.path.startswith("/")
        and not parts.query
    )
    if not (remote or local) or parts.fragment:
        raise AcquisitionError("url must be HTTPS or an absolute local file URI")
    return Source(identifier, kind, PinnedFile(version, url, expected, filename))


def download(payload: PinnedFile, destination: Path) -> None:
    temporary = None
    try:
        request = Request(payload.url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=60) as response:
            if (
                payload.url.startswith("https:")
                and urlsplit(response.geturl()).scheme != "https"
            ):
                raise AcquisitionError(
                    "HTTPS source redirected to a different protocol"
                )
            content_type = response.headers.get_content_type()
            prefix = response.read(4096)
            if content_type in {
                "text/html",
                "application/xhtml+xml",
            } or HTML_PREFIX.match(prefix.removeprefix(b"\xef\xbb\xbf").lstrip()):
                raise AcquisitionError(
                    "received an HTML page in place of the pinned file"
                )
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                dir=destination.parent, delete=False
            ) as staged:
                temporary = Path(staged.name)
                digest = hashlib.sha256(prefix)
                staged.write(prefix)
                while chunk := response.read(CHUNK_SIZE):
                    digest.update(chunk)
                    staged.write(chunk)
        actual = digest.hexdigest()
        if actual != payload.sha256:
            raise AcquisitionError(
                f"SHA-256 mismatch (expected {payload.sha256}, got {actual})"
            )
        os.replace(temporary, destination)
    except HTTPError as error:
        with error:
            if error.code in {404, 410}:
                raise AcquisitionError(
                    f"pinned version {payload.version} is unavailable (HTTP {error.code})"
                ) from error
            raise AcquisitionError(f"HTTP {error.code}: {error.reason}") from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def acquire(source: Source, data_dir: Path, *, offline: bool) -> Path:
    payload = source.payload
    if payload is None:
        raise AcquisitionError(f"blocked: {source.blocked}")
    destination = (
        data_dir / source.kind / source.identifier / payload.version / payload.filename
    )
    try:
        with destination.open("rb") as cached:
            if hashlib.file_digest(cached, "sha256").hexdigest() == payload.sha256:
                return destination
        cache_problem = "cached SHA-256 mismatch"
    except FileNotFoundError:
        cache_problem = "cached file is missing"
    if offline:
        raise AcquisitionError(f"{cache_problem} in offline mode: {destination}")
    download(payload, destination)
    return destination


def validation_summary(identifier: str, path: Path) -> str:
    reader = READERS.get(identifier)
    if reader is None:
        return " (SHA-256 only)"
    try:
        rows = len(reader(path))
    except (
        BadZipFile,
        EOFError,
        InvalidFileException,
        KeyError,
        OSError,
        ParseError,
        StructError,
        ValueError,
    ) as error:
        raise AcquisitionError(f"schema validation failed: {error}") from error
    return f" (schema validated, {rows:,} rows)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "sources", nargs="*", help="source IDs (default: all raw sources)"
    )
    parser.add_argument(
        "--offline", action="store_true", help="verify cached inputs only"
    )
    parser.add_argument("--manifest-dir", type=Path, default=ROOT / "sources")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    args = parser.parse_args(argv)

    if not args.manifest_dir.is_dir():
        print(f"Manifest directory is missing: {args.manifest_dir}", file=sys.stderr)
        return 1
    manifests = {path.stem: path for path in sorted(args.manifest_dir.glob("*.toml"))}
    selected = dict.fromkeys(args.sources) if args.sources else manifests
    failed = False
    attempted = False
    for identifier in selected:
        label = identifier
        try:
            if identifier not in manifests:
                raise AcquisitionError("unknown source ID")
            source = load_source(manifests[identifier])
            if not args.sources and source.kind != "raw":
                continue
            if source.kind == "substitute":
                label = f"{identifier} (substitute)"
            attempted = True
            destination = acquire(source, args.data_dir, offline=args.offline)
            summary = validation_summary(identifier, destination)
            print(f"{label}: verified {destination}{summary}", flush=True)
        except (AcquisitionError, HTTPException, OSError, ValueError) as error:
            print(f"{label}: {error}", file=sys.stderr)
            failed = True
        except KeyboardInterrupt:
            print(f"{label}: interrupted", file=sys.stderr)
            return 130
    if not attempted and not failed:
        print("No raw sources defined in the manifest directory.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
