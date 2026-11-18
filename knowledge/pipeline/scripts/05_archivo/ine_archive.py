#!/usr/bin/env python3
"""Archiva y verifica punteros permanentes para los documentos crudos del INE.

Lee ``manifiesto.csv`` (etapa 02) y registra un enlace permanente verificable en
``archivo.csv`` (``archive.org/download/...`` o ``web.archive.org/web/...``).
Por defecto sube los archivos crudos verificados por SHA-256 al ítem público de
Internet Archive mediante la API S3 (modo ``s3``), o consulta/captura en la
Wayback Machine (modos ``wayback`` e ``hibrido``).

Tras confirmar 100% de filas con ``status=archivado``, ``--limpiar-crudos``
elimina ``knowledge/data/documentos/crudos/`` y ``knowledge/data/familias/.cache/``.

    python3 ine_archive.py --dry-run
    python3 ine_archive.py --verify --limpiar-crudos
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

KNOWLEDGE = Path(__file__).resolve().parents[3]
DATA = KNOWLEDGE / "data"
REPO_ROOT = KNOWLEDGE.parent

DEFAULT_ITEM = "ine-documentos-respaldo-20261118"
DEFAULT_TITLE = "Documentos crudos INE Bolivia (respaldo ine-data)"
S3_BASE = "https://s3.us.archive.org"
IA_DOWNLOAD_BASE = "https://archive.org/download"
IA_METADATA_BASE = "https://archive.org/metadata"
WAYBACK_SAVE = "https://web.archive.org/save/"
WAYBACK_AVAILABLE = "https://archive.org/wayback/available"
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})

FIELDS = ["url", "relpath", "sha256", "archive_url", "snapshot", "status", "archived_at"]


def load_env(start: Path) -> None:
    """Carga el primer ``.env`` hallado hacia arriba sin sobrescribir variables."""
    candidates = [start, *start.parents, REPO_ROOT, *REPO_ROOT.parents]
    seen: set[Path] = set()
    for folder in candidates:
        if folder in seen:
            continue
        seen.add(folder)
        env_file = folder / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                key, _, value = stripped.partition("=")
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
            return


def read_manifest(docs_dir: Path) -> list[dict[str, str]]:
    """Lee ``manifiesto.csv`` y devuelve filas descargadas deduplicadas por URL."""
    seen: set[str] = set()
    rows: list[dict[str, str]] = []
    with (docs_dir / "manifiesto.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("status") != "descargado":
                continue
            url = row["url"]
            if url not in seen:
                seen.add(url)
                rows.append(row)
    return rows


def read_existing_archive(path: Path) -> dict[str, dict[str, str]]:
    """Carga registros previos válidos de ``archivo.csv`` indexados por URL."""
    if not path.exists():
        return {}
    records: dict[str, dict[str, str]] = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            url = row.get("url", "")
            if url and row.get("status") == "archivado" and is_valid_archive_url(row.get("archive_url", "")):
                records[url] = row
    return records


def is_valid_archive_url(url: str) -> bool:
    """Valida que la URL permanente pertenezca a archive.org o web.archive.org."""
    return url.startswith(("https://web.archive.org/web/", "https://archive.org/download/"))


def compute_hashes(path: Path) -> tuple[str, str, bytes]:
    """Calcula SHA-256 hex, MD5 hex y MD5 binario en una sola lectura."""
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            sha.update(chunk)
            md5.update(chunk)
    return sha.hexdigest(), md5.hexdigest(), md5.digest()


def request_with_retry(
    session: requests.Session,
    method: str,
    url: str,
    *,
    retries: int = 5,
    backoff_base: float = 2.0,
    retry_on_404: bool = False,
    **kwargs: Any,
) -> requests.Response:
    """Ejecuta una petición HTTP con reintentos ante rate-limit o fallos transitorios."""
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            resp = session.request(method, url, **kwargs)
            should_retry = resp.status_code in RETRY_STATUS or (
                retry_on_404 and resp.status_code == 404
            )
            if not should_retry or attempt == retries - 1:
                return resp
            retry_after = resp.headers.get("Retry-After")
            wait = float(retry_after) if retry_after and retry_after.isdigit() else backoff_base * (2**attempt)
        except requests.RequestException as exc:
            last_exc = exc
            if attempt == retries - 1:
                raise
            wait = backoff_base * (2**attempt)
        time.sleep(min(wait, 30.0))
    assert last_exc is not None
    raise last_exc


def fetch_item_files(session: requests.Session, item: str, timeout: float) -> dict[str, dict[str, Any]]:
    """Consulta la metadata de un ítem en archive.org para reutilizar archivos ya subidos."""
    try:
        resp = session.get(f"{IA_METADATA_BASE}/{item}/files", timeout=timeout)
        if not resp.ok:
            return {}
        payload = resp.json()
        result = payload.get("result") if isinstance(payload, dict) else None
        if not isinstance(result, list):
            return {}
        return {entry["name"]: entry for entry in result if isinstance(entry, dict) and entry.get("name")}
    except (requests.RequestException, ValueError):
        return {}


def wayback_available(session: requests.Session, url: str, timeout: float) -> str | None:
    """Consulta si existe captura previa en Wayback Machine."""
    try:
        resp = session.get(WAYBACK_AVAILABLE, params={"url": url}, timeout=timeout)
        snap = resp.json().get("archived_snapshots", {}).get("closest")
        if snap and snap.get("available"):
            return str(snap["url"]).replace("http://", "https://")
    except (requests.RequestException, ValueError):
        return None
    return None


def wayback_save(session: requests.Session, url: str, timeout: float, retries: int) -> str | None:
    """Solicita una captura en Save Page Now de Wayback Machine."""
    resp = request_with_retry(
        session,
        "GET",
        WAYBACK_SAVE + url,
        retries=retries,
        timeout=timeout,
        allow_redirects=True,
    )
    location = resp.headers.get("Content-Location", "")
    if location.startswith("/web/"):
        return "https://web.archive.org" + location
    if resp.ok and "/web/" in resp.url and "/save/" not in resp.url:
        return resp.url
    return None


def extract_snapshot(archive_url: str) -> str:
    """Extrae el timestamp de una URL de Wayback Machine, o vacío para IA download."""
    if "/web/" not in archive_url:
        return ""
    return archive_url.split("/web/", 1)[1].split("/", 1)[0]


def verify_remote_sha256(
    session: requests.Session,
    archive_url: str,
    expected_sha256: str,
    timeout: float,
    retries: int = 5,
) -> bool:
    """Verifica el archivo remoto comparando su SHA-256 con el esperado."""
    target = archive_url
    if "/web/" in archive_url:
        stamp, _, original = archive_url.partition("/web/")[2].partition("/")
        target = f"https://web.archive.org/web/{stamp}id_/{original}"

    for attempt in range(retries):
        digest = hashlib.sha256()
        try:
            with session.get(
                target, timeout=timeout, stream=True, allow_redirects=True
            ) as resp:
                if resp.status_code in RETRY_STATUS or resp.status_code in (403, 404):
                    if attempt < retries - 1:
                        time.sleep(min(3.0 * (2**attempt), 30.0))
                        continue
                    return False
                if not resp.ok:
                    return False
                for chunk in resp.iter_content(65536):
                    digest.update(chunk)
            return digest.hexdigest() == expected_sha256
        except requests.RequestException:
            if attempt == retries - 1:
                return False
            time.sleep(min(3.0 * (2**attempt), 30.0))
    return False


def verify_remote_head(
    session: requests.Session,
    archive_url: str,
    expected_size: int,
    timeout: float,
    retries: int = 5,
) -> bool:
    """Verifica accesibilidad HTTP y tamaño mediante HEAD/GET parcial."""
    resp = request_with_retry(
        session,
        "HEAD",
        archive_url,
        retries=retries,
        retry_on_404=True,
        timeout=timeout,
        allow_redirects=True,
    )
    if not resp.ok:
        return False
    content_length = resp.headers.get("Content-Length")
    if content_length and content_length.isdigit() and expected_size > 0:
        return int(content_length) == expected_size
    return True


def upload_to_ia_s3(
    session: requests.Session,
    local_path: Path,
    item: str,
    key: str,
    content_type: str,
    md5_hex: str,
    md5_bytes: bytes,
    access_key: str,
    secret_key: str,
    timeout: float,
    retries: int,
    first_bucket_call: bool,
) -> str:
    """Sube un archivo crudo al ítem de Internet Archive vía API S3 y valida ETag."""
    put_url = f"{S3_BASE}/{item}/{key}"
    headers = {
        "Authorization": f"LOW {access_key}:{secret_key}",
        "Content-Type": content_type or "application/octet-stream",
        "Content-MD5": base64.b64encode(md5_bytes).decode("ascii"),
        "x-archive-size-hint": str(local_path.stat().st_size),
        "x-archive-auto-make-bucket": "1",
        "x-archive-meta-mediatype": "data",
        "x-archive-meta-collection": "opensource",
        "x-archive-meta-title": DEFAULT_TITLE,
        "x-archive-queue-derive": "0",
    }
    last_error = ""
    for attempt in range(retries):
        with local_path.open("rb") as fh:
            try:
                resp = session.put(put_url, data=fh, headers=headers, timeout=timeout)
            except requests.RequestException as exc:
                last_error = type(exc).__name__
                if attempt < retries - 1:
                    time.sleep(min(2.0 * (2**attempt), 30.0))
                    continue
                raise RuntimeError(f"S3 PUT error: {last_error}") from exc

        if resp.status_code in (200, 201, 204):
            etag = resp.headers.get("ETag", "").strip('"').lower()
            if etag and len(etag) == 32 and etag != md5_hex:
                raise RuntimeError(f"ETag MD5 distinto: {etag} != {md5_hex}")
            if first_bucket_call:
                time.sleep(2.0)
            return f"{IA_DOWNLOAD_BASE}/{item}/{key}"

        last_error = f"HTTP {resp.status_code}"
        retryable_400 = resp.status_code == 400 and "BucketAlreadyExists" in resp.text
        if (resp.status_code in RETRY_STATUS or retryable_400) and attempt < retries - 1:
            time.sleep(min(2.0 * (2**attempt), 30.0))
            continue
        raise RuntimeError(f"S3 PUT falló ({resp.status_code}): {resp.text[:200]}")
    raise RuntimeError(f"S3 PUT agotó reintentos: {last_error}")


def archive_row(
    session: requests.Session,
    row: dict[str, str],
    docs_dir: Path,
    *,
    item: str,
    modo: str,
    item_files: dict[str, dict[str, Any]],
    access_key: str,
    secret_key: str,
    timeout: float,
    retries: int,
    verify: bool,
    defer_verify: bool,
    force: bool,
    first_bucket_call: bool,
) -> tuple[dict[str, str], bool]:
    """Archiva un documento del manifiesto y devuelve la fila resultante para ``archivo.csv``."""
    url = row["url"]
    relpath = row["relpath"]
    expected_sha = row["sha256"]
    local_path = docs_dir / relpath
    ext = Path(relpath).suffix.lower()
    key = f"{expected_sha}{ext}"
    ia_url = f"{IA_DOWNLOAD_BASE}/{item}/{key}"
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    snap_url: str | None = None
    status = "archivado"
    created_bucket = first_bucket_call

    try:
        if modo in ("wayback", "hibrido"):
            snap_url = None if force else wayback_available(session, url, timeout=30.0)
            if not snap_url and modo == "wayback":
                snap_url = wayback_save(session, url, timeout=timeout, retries=retries)
            if snap_url and verify and not verify_remote_sha256(session, snap_url, expected_sha, timeout, retries):
                if modo == "wayback":
                    fresh = wayback_save(session, url, timeout=timeout, retries=retries)
                    snap_url = fresh or snap_url
                    if not (fresh and verify_remote_sha256(session, fresh, expected_sha, timeout, retries)):
                        status = "hash_distinto"
                else:
                    snap_url = None

        if not snap_url and modo in ("s3", "hibrido"):
            if not local_path.is_file():
                raise FileNotFoundError(f"Archivo local ausente: {local_path}")
            local_sha, md5_hex, md5_bytes = compute_hashes(local_path)
            if local_sha != expected_sha:
                raise ValueError(f"SHA-256 local distinto al manifiesto en {relpath}")

            meta_entry = item_files.get(key)
            if not force and meta_entry and str(meta_entry.get("md5", "")).lower() == md5_hex:
                snap_url = ia_url
            else:
                if not access_key or not secret_key:
                    raise RuntimeError("Faltan IA_ACCESS_KEY / IA_SECRET_KEY para subir a S3")
                snap_url = upload_to_ia_s3(
                    session=session,
                    local_path=local_path,
                    item=item,
                    key=key,
                    content_type=row.get("content_type", ""),
                    md5_hex=md5_hex,
                    md5_bytes=md5_bytes,
                    access_key=access_key,
                    secret_key=secret_key,
                    timeout=timeout,
                    retries=retries,
                    first_bucket_call=first_bucket_call,
                )
                created_bucket = False
                item_files[key] = {"name": key, "md5": md5_hex}

            if verify and not defer_verify:
                ok = verify_remote_sha256(session, snap_url, expected_sha, timeout, retries=retries)
                if not ok:
                    status = "hash_distinto"
            elif not verify and not verify_remote_head(session, snap_url, int(row.get("size_bytes") or 0), timeout, retries=retries):
                status = "no_accesible"

        if not snap_url:
            status = "fallo"
    except (requests.RequestException, OSError, RuntimeError, ValueError) as exc:
        snap_url = None
        status = f"error: {type(exc).__name__}: {exc}"

    return (
        {
            "url": url,
            "relpath": relpath,
            "sha256": expected_sha,
            "archive_url": snap_url or "",
            "snapshot": extract_snapshot(snap_url) if snap_url else "",
            "status": status,
            "archived_at": now,
        },
        created_bucket,
    )


def write_archive_csv(
    out_path: Path,
    manifest_rows: list[dict[str, str]],
    records_by_url: dict[str, dict[str, str]],
) -> None:
    """Escribe ``archivo.csv`` deduplicado y alineado 1:1 con ``manifiesto.csv``."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f".{out_path.name}.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for m_row in manifest_rows:
            rec = records_by_url.get(m_row["url"])
            if rec:
                writer.writerow({field: rec.get(field, "") for field in FIELDS})
    os.replace(tmp_path, out_path)


def verify_all_archived(
    manifest_rows: list[dict[str, str]],
    records_by_url: dict[str, dict[str, str]],
) -> tuple[bool, list[str]]:
    """Comprueba que el 100% del manifiesto esté archivado con URL permanente válida."""
    errors: list[str] = []
    for m_row in manifest_rows:
        url = m_row["url"]
        rec = records_by_url.get(url)
        if not rec:
            errors.append(f"Falta registro en archivo.csv para {url}")
            continue
        if rec.get("status") != "archivado":
            errors.append(f"Estado != archivado ({rec.get('status')}) para {url}")
        if rec.get("sha256") != m_row.get("sha256"):
            errors.append(f"SHA-256 distinto en archivo.csv para {url}")
        if not is_valid_archive_url(rec.get("archive_url", "")):
            errors.append(f"URL permanente inválida ({rec.get('archive_url')}) para {url}")
    return len(errors) == 0, errors


def clean_raw_directories(docs_dir: Path, families_dir: Path) -> list[Path]:
    """Elimina crudos locales y caché de conversión una vez validado el archivo."""
    removed: list[Path] = []
    for target in (docs_dir / "crudos", families_dir / ".cache"):
        if target.exists():
            shutil.rmtree(target)
            removed.append(target)
    return removed


def build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI."""
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--docs", type=Path, default=DATA / "documentos")
    ap.add_argument("--familias", type=Path, default=DATA / "familias")
    ap.add_argument("--out", type=Path, default=None, help="Por defecto <docs>/archivo.csv")
    ap.add_argument("--item", default=DEFAULT_ITEM, help=f"Ítem S3 de Internet Archive (por defecto {DEFAULT_ITEM})")
    ap.add_argument("--modo", choices=("s3", "wayback", "hibrido"), default="s3")
    ap.add_argument("--delay", type=float, default=0.35, help="Segundos entre peticiones")
    ap.add_argument("--timeout", type=float, default=180.0)
    ap.add_argument("--retries", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0, help="Máximo de archivos por corrida (0 = todos)")
    ap.add_argument("--force", action="store_true", help="Reprocesa incluso URLs ya archivadas")
    ap.add_argument("--verify", action="store_true", help="Descarga y verifica SHA-256 remoto")
    ap.add_argument("--limpiar-crudos", action="store_true", help="Elimina crudos/ y .cache/ tras confirmar 100%% archivado")
    ap.add_argument("--dry-run", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI."""
    args = build_parser().parse_args(argv)
    load_env(Path.cwd())

    out_path = args.out or (args.docs / "archivo.csv")
    manifest_rows = read_manifest(args.docs)
    records_by_url = {} if args.force else read_existing_archive(out_path)
    pending = [r for r in manifest_rows if r["url"] not in records_by_url]
    if args.limit:
        pending = pending[: args.limit]

    print(
        f"manifiesto: {len(manifest_rows)} | archivados: {len(records_by_url)} | pendientes: {len(pending)}"
    )
    if args.dry_run:
        for r in pending[:10]:
            print("  -", r["relpath"], "<-", r["url"])
        return 0

    access_key = os.environ.get("IA_ACCESS_KEY", "")
    secret_key = os.environ.get("IA_SECRET_KEY", "")

    session = requests.Session()
    session.headers["User-Agent"] = "ine-data-archiver/1.0 (+https://github.com/datosbolivia)"
    if args.modo in ("wayback", "hibrido") and access_key and secret_key:
        session.headers["Authorization"] = f"LOW {access_key}:{secret_key}"

    item_files = (
        fetch_item_files(session, args.item, timeout=30.0)
        if args.modo in ("s3", "hibrido")
        else {}
    )
    first_bucket_call = len(item_files) == 0

    defer_verify = args.verify and args.modo in ("s3", "hibrido")
    uploaded_any = False

    for i, m_row in enumerate(pending, 1):
        rec, first_bucket_call = archive_row(
            session,
            m_row,
            args.docs,
            item=args.item,
            modo=args.modo,
            item_files=item_files,
            access_key=access_key,
            secret_key=secret_key,
            timeout=args.timeout,
            retries=args.retries,
            verify=args.verify,
            defer_verify=defer_verify,
            force=args.force,
            first_bucket_call=first_bucket_call,
        )
        if rec["status"] == "archivado":
            uploaded_any = True
        records_by_url[m_row["url"]] = rec
        write_archive_csv(out_path, manifest_rows, records_by_url)
        print(f"[{i}/{len(pending)}] {rec['status']} {m_row['relpath']} -> {rec['archive_url']}")
        if args.delay > 0 and i < len(pending):
            time.sleep(args.delay)

    if args.verify and (not pending or defer_verify):
        if uploaded_any:
            time.sleep(5.0)
        targets = pending if pending else manifest_rows
        for i, m_row in enumerate(targets, 1):
            rec = records_by_url.get(m_row["url"])
            if not rec or rec.get("status") != "archivado":
                continue
            ok = verify_remote_sha256(
                session, rec["archive_url"], m_row["sha256"], args.timeout, retries=args.retries
            )
            if not ok:
                rec["status"] = "hash_distinto"
            print(f"[verify {i}/{len(targets)}] {'ok' if ok else 'hash_distinto'} {m_row['relpath']}")
        write_archive_csv(out_path, manifest_rows, records_by_url)

    if not pending and not args.verify and not out_path.exists():
        write_archive_csv(out_path, manifest_rows, records_by_url)

    all_ok, errors = verify_all_archived(manifest_rows, records_by_url)
    if not all_ok:
        for err in errors[:10]:
            print("ERROR:", err, file=sys.stderr)
        print(f"Total errores de archivo: {len(errors)}", file=sys.stderr)
        return 1

    if args.limpiar_crudos:
        removed = clean_raw_directories(args.docs, args.familias)
        print("Directorios limpiados:", ", ".join(str(p) for p in removed) or "(ninguno)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
