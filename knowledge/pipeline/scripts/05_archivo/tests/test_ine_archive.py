from __future__ import annotations

import csv
import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "ine_archive.py"
SPEC = importlib.util.spec_from_file_location("ine_archive", SCRIPT_PATH)
assert SPEC and SPEC.loader
ine_archive = importlib.util.module_from_spec(SPEC)
sys.modules["ine_archive"] = ine_archive
SPEC.loader.exec_module(ine_archive)


def _write_manifest(docs_dir: Path, rows: list[dict[str, str]]) -> None:
    fields = [
        "url",
        "final_url",
        "filename",
        "relpath",
        "size_bytes",
        "sha256",
        "content_type",
        "source_page",
        "source_title",
        "link_text",
        "page_slug",
        "downloaded_at",
        "status",
    ]
    with (docs_dir / "manifiesto.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            full = {f: "" for f in fields}
            full.update(r)
            writer.writerow(full)


def test_write_archive_csv_deduplicates_and_matches_manifest_order(tmp_path: Path) -> None:
    docs = tmp_path / "documentos"
    docs.mkdir()
    _write_manifest(
        docs,
        [
            {"url": "https://ine.test/a", "relpath": "crudos/a.xlsx", "sha256": "aaa", "status": "descargado"},
            {"url": "https://ine.test/b", "relpath": "crudos/b.xlsx", "sha256": "bbb", "status": "descargado"},
        ],
    )
    records = {
        "https://ine.test/b": {
            "url": "https://ine.test/b",
            "relpath": "crudos/b.xlsx",
            "sha256": "bbb",
            "archive_url": "https://archive.org/download/item/bbb.xlsx",
            "snapshot": "",
            "status": "archivado",
            "archived_at": "2026-11-18T00:00:00+00:00",
        },
        "https://ine.test/a": {
            "url": "https://ine.test/a",
            "relpath": "crudos/a.xlsx",
            "sha256": "aaa",
            "archive_url": "https://web.archive.org/web/20261118000000/https://ine.test/a",
            "snapshot": "20261118000000",
            "status": "archivado",
            "archived_at": "2026-11-18T00:00:00+00:00",
        },
    }
    out = docs / "archivo.csv"
    manifest = ine_archive.read_manifest(docs)
    ine_archive.write_archive_csv(out, manifest, records)

    with out.open(encoding="utf-8", newline="") as fh:
        written = list(csv.DictReader(fh))
    assert [r["url"] for r in written] == ["https://ine.test/a", "https://ine.test/b"]
    ok, errors = ine_archive.verify_all_archived(manifest, records)
    assert ok and errors == []


def test_verify_all_archived_rejects_missing_or_invalid_url() -> None:
    manifest = [{"url": "https://ine.test/a", "relpath": "crudos/a.xlsx", "sha256": "aaa"}]
    bad_records = {
        "https://ine.test/a": {
            "url": "https://ine.test/a",
            "relpath": "crudos/a.xlsx",
            "sha256": "aaa",
            "archive_url": "https://ine.test/a",
            "status": "archivado",
        }
    }
    ok, errors = ine_archive.verify_all_archived(manifest, bad_records)
    assert not ok
    assert len(errors) == 1


def test_clean_raw_directories_removes_only_raw_and_cache(tmp_path: Path) -> None:
    docs = tmp_path / "documentos"
    crudos = docs / "crudos" / "sub"
    crudos.mkdir(parents=True)
    (crudos / "x.xlsx").write_bytes(b"raw")
    (docs / "manifiesto.csv").write_text("url\n", encoding="utf-8")

    familias = tmp_path / "familias"
    cache = familias / ".cache" / "abc"
    cache.mkdir(parents=True)
    (cache / "x.xlsx").write_bytes(b"conv")
    (familias / "catalogo.csv").write_text("familia\n", encoding="utf-8")

    removed = ine_archive.clean_raw_directories(docs, familias)
    assert docs / "crudos" in removed
    assert familias / ".cache" in removed
    assert not (docs / "crudos").exists()
    assert not (familias / ".cache").exists()
    assert (docs / "manifiesto.csv").exists()
    assert (familias / "catalogo.csv").exists()


def test_compute_hashes_matches_hashlib(tmp_path: Path) -> None:
    p = tmp_path / "sample.bin"
    payload = b"ine-bolivia-datos-test"
    p.write_bytes(payload)
    sha, md5_hex, md5_bytes = ine_archive.compute_hashes(p)
    assert sha == hashlib.sha256(payload).hexdigest()
    assert md5_hex == hashlib.md5(payload).hexdigest()
    assert md5_bytes == hashlib.md5(payload).digest()


def test_load_env_reads_keys_without_overwriting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text('IA_ACCESS_KEY = "test_key"\nIA_SECRET_KEY = test_sec\n', encoding="utf-8")
    monkeypatch.delenv("IA_ACCESS_KEY", raising=False)
    monkeypatch.setenv("IA_SECRET_KEY", "already_set")
    ine_archive.load_env(tmp_path)
    assert ine_archive.os.environ["IA_ACCESS_KEY"] == "test_key"
    assert ine_archive.os.environ["IA_SECRET_KEY"] == "already_set"
