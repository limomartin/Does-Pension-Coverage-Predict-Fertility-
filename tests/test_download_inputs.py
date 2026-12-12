import hashlib
import io
from email.message import Message
from urllib.error import HTTPError
from urllib.response import addinfourl

import pytest

import download_inputs

URL = "https://example.test/archive.csv"
PAYLOAD = b"economy,year\nAAA,2019\n"


def write_manifest(
    manifests, *, kind="raw", url=URL, digest=None, identifier="example"
):
    digest = digest or hashlib.sha256(PAYLOAD).hexdigest()
    manifests.mkdir(exist_ok=True)
    (manifests / f"{identifier}.toml").write_text(
        f'kind = "{kind}"\nversion = "2019-01"\nurl = "{url}"\n'
        f'sha256 = "{digest}"\nfilename = "archive.csv"\n',
        encoding="utf-8",
    )


def response(payload=PAYLOAD, content_type="text/csv"):
    headers = Message()
    headers["Content-Type"] = content_type
    return addinfourl(io.BytesIO(payload), headers, URL)


@pytest.fixture
def download(tmp_path):
    manifests = tmp_path / "sources"
    write_manifest(manifests)
    data = tmp_path / "data"

    def run(*args):
        return download_inputs.main(
            ["--manifest-dir", str(manifests), "--data-dir", str(data), *args]
        )

    return run, manifests, data / "raw/example/2019-01/archive.csv"


def test_cache_hit_and_offline_reuse(download, monkeypatch):
    run, _, cached = download
    monkeypatch.setattr(download_inputs, "urlopen", lambda *a, **k: response())
    assert run() == 0
    assert cached.read_bytes() == PAYLOAD
    timestamp = cached.stat().st_mtime_ns

    def no_connection(*args, **kwargs):
        pytest.fail("valid cache should be used without opening source")

    monkeypatch.setattr(download_inputs, "urlopen", no_connection)
    assert run() == 0
    assert run("--offline") == 0
    assert cached.stat().st_mtime_ns == timestamp

    cached.write_bytes(b"corrupt")
    assert run("--offline") == 1
    assert cached.read_bytes() == b"corrupt"


def test_interruption_preserves_old_file_and_cleans_up(download, monkeypatch, capsys):
    run, _, cached = download
    cached.parent.mkdir(parents=True)
    cached.write_bytes(b"old, invalid cache")

    class InterruptedStream(io.BytesIO):
        def read(self, size):
            if self.tell():
                raise ConnectionResetError("interrupted")
            return super().read(size)

    monkeypatch.setattr(
        download_inputs,
        "urlopen",
        lambda *a, **k: addinfourl(InterruptedStream(PAYLOAD), Message(), URL),
    )
    assert run() == 1
    assert "interrupted" in capsys.readouterr().err
    assert list(cached.parent.iterdir()) == [cached]
    assert cached.read_bytes() == b"old, invalid cache"


@pytest.mark.parametrize(
    ("payload", "content_type", "diagnostic"),
    [
        (PAYLOAD, "text/html; charset=utf-8", "HTML"),
        (b"\n<!DOCTYPE html><html>Error</html>", "text/csv", "HTML"),
        (b"different,data\n", "text/csv", "SHA-256 mismatch"),
    ],
)
def test_rejects_bad_payload(
    download, monkeypatch, capsys, payload, content_type, diagnostic
):
    run, _, cached = download
    monkeypatch.setattr(
        download_inputs, "urlopen", lambda *a, **k: response(payload, content_type)
    )
    assert run() == 1
    assert diagnostic in capsys.readouterr().err
    assert not list(cached.parent.glob("*"))


def test_unavailable_vintage_has_no_fallback(download, monkeypatch, capsys):
    run, _, cached = download
    calls = []

    def unavailable(request, **kwargs):
        calls.append(request.full_url)
        assert "https://github.com/limomartin/" in request.get_header("User-agent")
        raise HTTPError(request.full_url, 404, "Missing", Message(), None)

    monkeypatch.setattr(download_inputs, "urlopen", unavailable)
    assert run() == 1
    assert calls == [URL]
    assert "2019-01 is unavailable (HTTP 404)" in capsys.readouterr().err
    assert not cached.exists()


def test_blocked_source_has_actionable_diagnostic(download, monkeypatch, capsys):
    run, manifests, cached = download
    (manifests / "example.toml").write_text(
        'kind = "raw"\nblocked = "The archive has no confirmed public URL"\n',
        encoding="utf-8",
    )

    def no_connection(*args, **kwargs):
        pytest.fail("blocked sources must not use a network fallback")

    monkeypatch.setattr(download_inputs, "urlopen", no_connection)
    assert run() == 1
    assert "The archive has no confirmed public URL" in capsys.readouterr().err
    assert not cached.exists()


def test_reference_source_is_opt_in(download, tmp_path, capsys):
    run, manifests, _ = download
    source = tmp_path / "local reference.csv"
    source.write_bytes(PAYLOAD)
    write_manifest(manifests, kind="reference", url=source.as_uri())
    cached = tmp_path / "data/reference/example/2019-01/archive.csv"
    assert run() == 0
    assert "No raw sources" in capsys.readouterr().out
    assert not cached.exists()
    assert run("example") == 0
    assert cached.read_bytes() == PAYLOAD


def test_substitute_requires_explicit_selection(
    download, tmp_path, monkeypatch, capsys
):
    run, manifests, raw_cache = download
    source = tmp_path / "substitute.csv"
    source.write_bytes(PAYLOAD)
    write_manifest(manifests, kind="substitute", url=source.as_uri())
    (manifests / "example.toml").rename(manifests / "later-release.toml")
    (manifests / "example.toml").write_text(
        'kind = "raw"\nblocked = "Historical release is unavailable"\n',
        encoding="utf-8",
    )
    cached = tmp_path / "data/substitute/later-release/2019-01/archive.csv"

    def no_connection(*args, **kwargs):
        pytest.fail("default selection must not open the substitute source")

    with monkeypatch.context() as patch:
        patch.setattr(download_inputs, "urlopen", no_connection)
        assert run() == 1
        assert capsys.readouterr().err == (
            "example: blocked: Historical release is unavailable\n"
        )
        assert not cached.exists()

    assert run("later-release") == 0
    assert f"later-release (substitute): verified {cached}" in capsys.readouterr().out
    assert cached.read_bytes() == PAYLOAD
    assert not raw_cache.exists()
    assert run("--offline", "later-release") == 0

    assert run("example") == 1
    assert "Historical release is unavailable" in capsys.readouterr().err


def test_explicit_substitute_rejects_digest_mismatch(download, tmp_path, capsys):
    run, manifests, _ = download
    source = tmp_path / "substitute.csv"
    source.write_bytes(b"unexpected,data\n")
    write_manifest(manifests, kind="substitute", url=source.as_uri())

    assert run("example") == 1
    assert "example (substitute): SHA-256 mismatch" in capsys.readouterr().err
    assert not (tmp_path / "data/substitute/example/2019-01/archive.csv").exists()


@pytest.mark.parametrize(
    ("field", "invalid"),
    [("filename", "../escape.csv"), ("version", ".."), ("sha256", "unpinned")],
)
def test_invalid_manifest_is_rejected(download, monkeypatch, capsys, field, invalid):
    run, manifests, cached = download
    manifest = manifests / "example.toml"
    lines = manifest.read_text(encoding="utf-8").splitlines()
    manifest.write_text(
        "\n".join(
            f'{field} = "{invalid}"' if s.startswith(field) else s for s in lines
        ),
        encoding="utf-8",
    )

    def no_connection(*args, **kwargs):
        pytest.fail("invalid manifest should fail before opening the source")

    monkeypatch.setattr(download_inputs, "urlopen", no_connection)
    assert run() == 1
    assert field in capsys.readouterr().err
    assert not cached.exists()


@pytest.mark.parametrize("valid", [True, False])
def test_registered_adapter_validates_download_and_cache(
    download, tmp_path, monkeypatch, capsys, valid
):
    run, manifests, _ = download
    identifier = "ilo-2026-12-12"
    source = tmp_path / "synthetic.csv"
    payload = (
        b"ref_area,source,indicator,sex,classif1,time,obs_value,obs_status,note_classif\n"
        b"AAA,example,SDG_0131_SEX_SOC_RT,SEX_T,SOC_CONTIG_PENSION,2020,42,,\n"
        if valid
        else PAYLOAD
    )
    source.write_bytes(payload)
    write_manifest(
        manifests,
        kind="substitute",
        url=source.as_uri(),
        digest=hashlib.sha256(payload).hexdigest(),
        identifier=identifier,
    )
    status = 0 if valid else 1
    assert run(identifier) == status
    first = capsys.readouterr()

    def no_connection(*args, **kwargs):
        pytest.fail("offline mode must use a pinned cached file")

    monkeypatch.setattr(download_inputs, "urlopen", no_connection)
    assert run("--offline", identifier) == status
    assert capsys.readouterr() == first
    if valid:
        assert f"{identifier} (substitute): verified" in first.out
        assert "schema validated, 1 rows" in first.out
        assert not first.err
    else:
        assert f"{identifier} (substitute): schema validation failed" in first.err
        assert "Unexpected ILOSTAT columns" in first.err
        assert not first.out


@pytest.mark.parametrize("identifier", ["barro-lee-v2.2", "wgi-2024"])
def test_empty_pinned_stata_file_fails_visibly(download, tmp_path, capsys, identifier):
    run, manifests, _ = download
    source = tmp_path / "empty.dta"
    source.touch()
    write_manifest(
        manifests,
        url=source.as_uri(),
        digest=hashlib.sha256(b"").hexdigest(),
        identifier=identifier,
    )
    assert run(identifier) == 1
    captured = capsys.readouterr()
    assert f"{identifier}: schema validation failed" in captured.err
    assert not captured.out
