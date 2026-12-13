"""Remove generated files from the default locations in this checkout."""

import argparse
import hashlib
import shutil
import stat
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = (
    "Table_1_OLS_FE.xlsx",
    "Figure_1_Importance_WBL_overall.pdf",
    "Figure_2_Importance_WBL_subcomponents.pdf",
    "statistics.json",
    "verification.json",
)


def regular_file(root, relative):
    """Return a regular file beneath root without traversing any symlinks."""
    if relative.is_absolute() or ".." in relative.parts:
        return None
    path = root / relative
    try:
        if all(
            stat.S_ISDIR((root / parent).lstat().st_mode)
            for parent in reversed(relative.parents)
        ) and stat.S_ISREG(path.lstat().st_mode):
            return path
    except (FileNotFoundError, NotADirectoryError):
        pass
    return None


def clean_results(root):
    paths = [
        *(Path("results") / name for name in RESULTS),
        *(Path("results/authors") / name for name in RESULTS),
        Path("results/authors/input-provenance.json"),
        Path("results/comparison/comparison.json"),
    ]
    for relative in paths:
        path = regular_file(root, relative)
        if path is not None:
            path.unlink(missing_ok=True)


def clean_source_cache(root):
    if (root / "sources").is_symlink():
        return
    for manifest in (root / "sources").glob("*.toml"):
        if regular_file(root, manifest.relative_to(root)) is None:
            continue
        try:
            with manifest.open("rb") as source:
                fields = tomllib.load(source)
        except tomllib.TOMLDecodeError:
            continue
        kind = fields.get("kind")
        version = fields.get("version")
        filename = fields.get("filename")
        if kind not in ("raw", "substitute", "reference") or "blocked" in fields:
            continue
        if not all(
            isinstance(name, str)
            and name not in ("", ".", "..")
            and Path(name).name == name
            for name in (version, filename)
        ):
            continue
        relative = Path("data", kind, manifest.stem, version, filename)
        payload = regular_file(root, relative)
        if payload is None:
            continue
        with payload.open("rb") as cached:
            digest = hashlib.file_digest(cached, "sha256").hexdigest()
        if digest == fields.get("sha256"):
            payload.unlink(missing_ok=True)


def clean_environment(root):
    config = regular_file(root, Path(".venv/pyvenv.cfg"))
    if config is None:
        return
    settings = {}
    for line in config.read_text().splitlines():
        key, separator, value = line.partition("=")
        if separator:
            settings[key.strip()] = value.strip()
    if settings.get("uv") and settings.get("prompt") == "pension-coverage-fertility":
        shutil.rmtree(config.parent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("clean", "distclean"))
    args = parser.parse_args()
    clean_results(ROOT)
    if args.target == "distclean":
        clean_source_cache(ROOT)
        clean_environment(ROOT)


if __name__ == "__main__":
    main()
