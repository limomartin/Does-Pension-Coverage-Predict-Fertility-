"""Exercise the Make entry points and cleanup in isolated directories."""

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLE = "Table_1_OLS_FE.xlsx"


@pytest.fixture
def checkout(tmp_path):
    directory = tmp_path / "temporary checkout"
    directory.mkdir()
    shutil.copy(ROOT / "Makefile", directory)
    for name in (".python-version", "cleanup.py"):
        if (ROOT / name).exists():
            shutil.copy(ROOT / name, directory)
    return directory


def run_make(directory, *args, **env):
    environment = os.environ.copy()
    for name in ("INPUT", "OUTPUT_DIR", "MAKEFLAGS", "MAKEOVERRIDES"):
        environment.pop(name, None)
    return subprocess.run(
        ["make", "-j4", *args],
        cwd=directory,
        env={**environment, **env},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


@pytest.mark.parametrize(
    ("target", "overrides", "steps", "success"),
    [
        ("", [], ["setup", "historical"], False),
        ("all", [], ["setup", "historical"], False),
        ("all-with-substitutes", [], ["setup", "substitutes", "replicate"], True),
        ("all", ["INPUT=panel $data.dta"], ["setup", "replicate"], True),
        (
            "all",
            ["INPUT=data/processed/replicationdata.dta"],
            ["setup", "replicate"],
            True,
        ),
    ],
)
def test_all_sequences_work_under_parallel_make(
    checkout, target, overrides, steps, success
):
    uv = checkout / "uv"
    uv.write_text(
        """#!/bin/sh
set -eu
if [ "$1" = sync ]; then
    sleep 0.1
    printf 'setup\n' >> steps
    exit 0
fi
test "$(cat steps)" = "$EXPECTED_PREREQUISITES" || {
    if [ "$5" != build_panel.py ] || [ "$(cat steps)" != setup ]; then
        exit 90
    fi
}
case "$5" in
    build_panel.py)
        if [ "${6:-}" = --with-substitutes ]; then
            sleep 0.1
            printf 'substitutes\n' >> steps
        else
            printf 'historical\n' >> steps
            exit 1
        fi
        ;;
    Ewald*)
        test "$6" = "--input=$EXPECTED_INPUT"
        test "$7" = '--output-dir=my $results'
        printf 'replicate\n' >> steps
        ;;
    *) exit 91 ;;
esac
"""
    )
    uv.chmod(0o755)
    result = run_make(
        checkout,
        *([target] if target else []),
        *overrides,
        "OUTPUT_DIR=my $results",
        PATH=f"{checkout}{os.pathsep}{os.environ['PATH']}",
        EXPECTED_INPUT=(overrides or ["INPUT=data/processed/replicationdata.dta"])[0][
            6:
        ],
        EXPECTED_PREREQUISITES=(
            "setup\nsubstitutes" if target == "all-with-substitutes" else "setup"
        ),
    )
    assert (checkout / "steps").read_text().splitlines() == steps, result.stderr
    assert (result.returncode == 0) == success, result.stderr


def write(directory, relative, contents=b"supplied"):
    path = directory / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents)
    return path


def test_clean_removes_only_known_default_results(checkout):
    removed = [
        write(checkout, f"results/{TABLE}"),
        write(checkout, "results/authors/input-provenance.json"),
        write(checkout, "results/comparison/comparison.json"),
    ]
    preserved = [
        write(checkout, "results/other.xlsx"),
        write(checkout, "results/local.dta"),
        write(checkout, f"custom results/{TABLE}"),
        write(checkout, "data/processed/replicationdata.dta"),
        write(checkout, ".venv/user-file"),
    ]
    link = checkout / "results/statistics.json"
    link.symlink_to(preserved[0])
    directory = checkout / "results/verification.json"
    directory.mkdir()
    result = run_make(checkout, "clean", "OUTPUT_DIR=custom results")
    assert result.returncode == 0, result.stderr
    assert not any(path.exists() for path in removed)
    assert all(path.read_bytes() == b"supplied" for path in preserved)
    assert link.is_symlink()
    assert directory.is_dir()


def test_distclean_removes_pinned_cache_and_managed_environment(checkout):
    digest = hashlib.sha256(b"pinned").hexdigest()
    for name, kind in [
        ("cached", "raw"),
        ("different", "substitute"),
        ("linked", "raw"),
    ]:
        write(
            checkout,
            f"sources/{name}.toml",
            f'kind = "{kind}"\nversion = "1"\nfilename = "file.dta"\nsha256 = "{digest}"\n'.encode(),
        )
    cache = write(checkout, "data/raw/cached/1/file.dta", b"pinned")
    preserved = [
        write(checkout, "data/substitute/different/1/file.dta"),
        write(checkout, "data/raw/cached/1/unrecognized.dta"),
        write(checkout, "data/processed/replicationdata.dta"),
        write(checkout, "data/processed/summary.json"),
        write(checkout, "other-env/pyvenv.cfg"),
    ]
    external = write(checkout, "external/1/file.dta", b"pinned")
    ancestor = checkout / "data/raw/linked"
    ancestor.symlink_to(checkout / "external", target_is_directory=True)
    write(
        checkout,
        ".venv/pyvenv.cfg",
        b"uv = 0.13.13\nprompt = pension-coverage-fertility\n",
    )
    table = write(checkout, f"results/{TABLE}")
    for _ in range(2):
        result = run_make(checkout, "distclean", UV_PROJECT_ENVIRONMENT="other-env")
        assert result.returncode == 0, result.stderr
    assert not cache.exists()
    assert not (checkout / ".venv").exists()
    assert not table.exists()
    assert all(path.read_bytes() == b"supplied" for path in preserved)
    assert external.read_bytes() == b"pinned"
    assert ancestor.is_symlink()


def test_distclean_skips_symlink_roots_and_unmanaged_environment(checkout):
    table = write(checkout, f"external/{TABLE}")
    results = checkout / "results"
    results.symlink_to(table.parent, target_is_directory=True)
    environment = write(checkout, ".venv/pyvenv.cfg")
    result = run_make(checkout, "distclean")
    assert result.returncode == 0, result.stderr
    assert results.is_symlink()
    assert table.read_bytes() == b"supplied"
    assert environment.read_bytes() == b"supplied"

    environment.unlink()
    environment.parent.rmdir()
    environment.parent.symlink_to(table.parent, target_is_directory=True)
    result = run_make(checkout, "distclean")
    assert result.returncode == 0, result.stderr
    assert environment.parent.is_symlink()
    assert table.read_bytes() == b"supplied"
