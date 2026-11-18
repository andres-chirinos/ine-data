#!/usr/bin/env python3
"""Scraper and cataloger for INE Bolivia WordPress pages, posts, and spreadsheets.

Crawls WordPress REST API (`pages` and `posts`) on https://www.ine.gob.bo, extracts
links to Nextcloud shares, WP File Download endpoints, and direct wp-content uploads,
writes a complete link catalog (`catalogo_wp.csv`), downloads diverse tabular
spreadsheets (`.xlsx`, `.xls`, `.ods`, `.csv`) via round-robin across `page_slug`,
and emits `manifiesto.csv` and `resumen_wp.json`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import logging
import os
import re
import time
from collections import Counter, defaultdict, deque
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_WP_API = "https://www.ine.gob.bo/wp-json/wp/v2"
BASE_SITE_URL = "https://www.ine.gob.bo"
DEFAULT_OUTDIR = Path(__file__).resolve().parents[3] / "data" / "documentos"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 ine-data-scraper/1.0"
)

TABULAR_EXTENSIONS = frozenset({".xlsx", ".xls", ".ods", ".csv"})
UPLOAD_CATALOG_EXTENSIONS = TABULAR_EXTENSIONS | {".zip"}

CONTENT_TYPE_TO_EXT: dict[str, str] = {
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.oasis.opendocument.spreadsheet": ".ods",
    "text/csv": ".csv",
    "application/csv": ".csv",
    "text/comma-separated-values": ".csv",
}

NON_TABULAR_CONTENT_TYPES = frozenset(
    {
        "application/pdf",
        "text/html",
        "application/xhtml+xml",
        "application/zip",
        "application/x-zip-compressed",
        "application/x-rar-compressed",
        "application/x-7z-compressed",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/json",
    }
)

NON_TABULAR_PREFIXES = ("image/", "video/", "audio/")

GENERIC_LINK_TEXTS = frozenset(
    {"descargar", "download", "descarga", "ver", "abrir", ""}
)

NEXTCLOUD_RE = re.compile(
    r"^https?://nube\.ine\.gob\.bo/(?:index\.php/)?s/([A-Za-z0-9_-]+)"
    r"(?:/download)?/?(?:\?.*)?$",
    re.IGNORECASE,
)
WPFD_RE = re.compile(
    r"^(?:https?://(?:www\.)?ine\.gob\.bo)?/(?:index\.php/)?descarga/"
    r"(\d+)/([^/]+)/(\d+)/([^/?#]+)(?:\?.*)?$",
    re.IGNORECASE,
)
WP_UPLOAD_RE = re.compile(
    r"^(?:https?://(?:www\.)?ine\.gob\.bo)?/.*wp-content/uploads/.*\."
    r"(xlsx|xls|ods|csv|zip)(?:\?.*)?$",
    re.IGNORECASE,
)

CATALOG_FIELDS = [
    "url",
    "origen_tipo",
    "page_id",
    "page_slug",
    "page_title",
    "page_url",
    "link_text",
    "categoria_slug",
    "filename_hint",
    "extension_hint",
]

MANIFEST_FIELDS = [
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

LOGGER = logging.getLogger("ine_wp_scraper")


@dataclass(frozen=True)
class WPItem:
    """Normalized metadata and rendered HTML content from a WordPress page or post."""

    item_type: str
    id: int
    slug: str
    title: str
    link: str
    parent: int
    modified_gmt: str
    content_html: str


@dataclass
class CatalogEntry:
    """Single discovered link row for `catalogo_wp.csv`."""

    url: str
    origen_tipo: str
    page_id: int
    page_slug: str
    page_title: str
    page_url: str
    link_text: str
    categoria_slug: str
    filename_hint: str
    extension_hint: str
    item_type: str = "page"


@dataclass
class ManifestEntry:
    """Single downloaded tabular file row for `manifiesto.csv`."""

    url: str
    final_url: str
    filename: str
    relpath: str
    size_bytes: int
    sha256: str
    content_type: str
    source_page: str
    source_title: str
    link_text: str
    page_slug: str
    downloaded_at: str
    status: str


def clean_html_text(raw_html: str) -> str:
    """Strip HTML tags, unescape entities, and normalize whitespace."""
    if not raw_html:
        return ""
    text = BeautifulSoup(raw_html, "html.parser").get_text(" ", strip=True)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def sanitize_slug(slug: str, fallback: str = "sin-slug") -> str:
    """Return a filesystem-safe directory name for a WordPress page slug."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", (slug or "").strip()).strip("-.")
    return cleaned[:100] if cleaned else fallback


def sanitize_filename(name: str, fallback_stem: str = "archivo") -> str:
    """Sanitize a remote filename while preserving UTF-8 characters and extension."""
    raw_name = Path(unquote(name or "").replace("\\", "/")).name
    raw_name = re.sub(r"[\x00-\x1f\x7f/:*?\"<>|]+", "_", raw_name)
    raw_name = re.sub(r"\s+", " ", raw_name).strip(" .")
    if not raw_name:
        return fallback_stem

    path = Path(raw_name)
    ext = path.suffix
    stem = path.stem.strip(" .") or fallback_stem
    max_stem_len = max(20, 180 - len(ext))
    if len(stem) > max_stem_len:
        stem = stem[:max_stem_len].rstrip(" .")
    return f"{stem}{ext}"


def classify_and_normalize_url(
    raw_href: str,
) -> tuple[str, str, str, str, str] | None:
    """Classify and normalize a candidate document URL from WordPress HTML.

    Returns `(normalized_url, origen_tipo, categoria_slug, filename_hint, extension_hint)`
    or `None` if the href does not match any supported document pattern.
    """
    href = html.unescape((raw_href or "").strip())
    if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
        return None

    # 1. Nextcloud share links -> normalize to https://.../s/<token>/download
    nc_match = NEXTCLOUD_RE.match(href)
    if nc_match:
        token = nc_match.group(1)
        parsed = urlparse(href)
        query = f"?{parsed.query}" if parsed.query else ""
        norm_url = f"https://nube.ine.gob.bo/index.php/s/{token}/download{query}"
        return norm_url, "nextcloud", "", "", ""

    # 2. WP File Download individual file links
    wpfd_match = WPFD_RE.match(href)
    if wpfd_match:
        cat_id, cat_slug, file_id, filename = wpfd_match.groups()
        norm_url = (
            f"{BASE_SITE_URL}/index.php/descarga/"
            f"{cat_id}/{cat_slug}/{file_id}/{filename}"
        )
        filename_hint = unquote(filename)
        ext_hint = Path(filename_hint).suffix.lower()
        return norm_url, "wp_file_download", unquote(cat_slug), filename_hint, ext_hint

    # 3. Direct wp-content/uploads links with supported archive/tabular extensions
    if WP_UPLOAD_RE.match(href):
        norm_url = urljoin(f"{BASE_SITE_URL}/", href)
        filename_hint = unquote(Path(urlparse(norm_url).path).name)
        ext_hint = Path(filename_hint).suffix.lower()
        if ext_hint in UPLOAD_CATALOG_EXTENSIONS:
            return norm_url, "wp_upload", "", filename_hint, ext_hint

    return None


def extract_links_from_item(item: WPItem) -> list[CatalogEntry]:
    """Extract and deduplicate document/data links within a single WP page or post."""
    if not item.content_html:
        return []

    soup = BeautifulSoup(item.content_html, "html.parser")
    by_url: dict[str, CatalogEntry] = {}

    for anchor in soup.find_all("a", href=True):
        classified = classify_and_normalize_url(anchor["href"])
        if classified is None:
            continue

        norm_url, origen_tipo, cat_slug, filename_hint, ext_hint = classified
        anchor_text = clean_html_text(anchor.get_text(" ", strip=True))
        if not anchor_text:
            anchor_text = clean_html_text(str(anchor.get("title", "")))

        existing = by_url.get(norm_url)
        if existing is None:
            by_url[norm_url] = CatalogEntry(
                url=norm_url,
                origen_tipo=origen_tipo,
                page_id=item.id,
                page_slug=item.slug,
                page_title=item.title,
                page_url=item.link,
                link_text=anchor_text,
                categoria_slug=cat_slug,
                filename_hint=filename_hint,
                extension_hint=ext_hint,
                item_type=item.item_type,
            )
        elif (
            existing.link_text.lower() in GENERIC_LINK_TEXTS
            and anchor_text.lower() not in GENERIC_LINK_TEXTS
        ):
            # WP File Download repeats each URL twice: title link + "Descargar" button.
            existing.link_text = anchor_text

    return list(by_url.values())


def parse_content_disposition_filename(header_value: str | None) -> str:
    """Extract and decode `filename*` or `filename` from Content-Disposition."""
    if not header_value:
        return ""

    # Prefer RFC 5987 extended value: filename*=UTF-8''...
    ext_match = re.search(
        r"filename\*\s*=\s*(?:UTF-8|utf-8)?''([^;]+)",
        header_value,
    )
    if ext_match:
        return unquote(ext_match.group(1).strip().strip('"'))

    quoted_match = re.search(r'filename\s*=\s*"([^"]+)"', header_value, re.IGNORECASE)
    if quoted_match:
        return unquote(quoted_match.group(1).strip())

    plain_match = re.search(r"filename\s*=\s*([^;\s]+)", header_value, re.IGNORECASE)
    if plain_match:
        return unquote(plain_match.group(1).strip().strip('"'))

    return ""


def is_tabular_candidate(entry: CatalogEntry) -> bool:
    """Return True if a catalog entry could resolve to a tabular spreadsheet."""
    if entry.origen_tipo == "nextcloud":
        return True
    return entry.extension_hint.lower() in TABULAR_EXTENSIONS


def resolve_tabular_metadata(
    url: str,
    filename_hint: str,
    headers: Mapping[str, str],
    final_url: str,
) -> tuple[bool, str, str]:
    """Validate whether HTTP headers describe a tabular spreadsheet and resolve filename.

    Returns `(is_tabular, resolved_filename, normalized_content_type)`.
    """
    raw_ct = headers.get("Content-Type", "")
    content_type = raw_ct.split(";")[0].strip().lower()

    if content_type in NON_TABULAR_CONTENT_TYPES or content_type.startswith(
        NON_TABULAR_PREFIXES
    ):
        return False, "", content_type

    cd_name = parse_content_disposition_filename(headers.get("Content-Disposition"))
    url_name = unquote(Path(urlparse(final_url or url).path).name)
    if url_name.lower() == "download":
        url_name = ""

    candidate_name = cd_name or url_name or filename_hint
    ext = Path(candidate_name).suffix.lower()

    if not ext and content_type in CONTENT_TYPE_TO_EXT:
        ext = CONTENT_TYPE_TO_EXT[content_type]
        if candidate_name:
            candidate_name = f"{candidate_name}{ext}"

    if ext not in TABULAR_EXTENSIONS:
        return False, "", content_type

    if not candidate_name:
        token = Path(urlparse(url).path).parent.name or "spreadsheet"
        candidate_name = f"{token}{ext}"

    return True, sanitize_filename(candidate_name), content_type


def build_round_robin_buckets(
    entries: list[CatalogEntry],
) -> tuple[list[str], dict[str, deque[CatalogEntry]]]:
    """Deduplicate tabular candidates by URL and group into deterministic page_slug queues."""
    best_by_url: dict[str, CatalogEntry] = {}
    for entry in entries:
        if not is_tabular_candidate(entry):
            continue
        prev = best_by_url.get(entry.url)
        if (
            prev is None
            or (prev.item_type != "page" and entry.item_type == "page")
            or (
                prev.link_text.lower() in GENERIC_LINK_TEXTS
                and entry.link_text.lower() not in GENERIC_LINK_TEXTS
            )
        ):
            best_by_url[entry.url] = entry

    buckets: dict[str, deque[CatalogEntry]] = defaultdict(deque)
    for entry in best_by_url.values():
        slug_key = sanitize_slug(entry.page_slug)
        buckets[slug_key].append(entry)

    ordered_slugs = sorted(buckets.keys())
    return ordered_slugs, buckets


def build_session() -> requests.Session:
    """Create a requests.Session with retries for transient HTTP errors."""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept-Encoding": "gzip, deflate",
        }
    )
    retry = Retry(
        total=3,
        backoff_factor=0.6,
        status_forcelist=[429, 502, 503, 504],
        allowed_methods=["HEAD", "GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=8, pool_maxsize=8)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _parse_wp_item(item_type: str, raw: dict[str, Any]) -> WPItem:
    """Convert raw WP REST JSON dict into a normalized `WPItem`."""
    raw_title = (raw.get("title") or {}).get("rendered", "")
    raw_content = (raw.get("content") or {}).get("rendered", "")
    return WPItem(
        item_type=item_type,
        id=int(raw.get("id", 0)),
        slug=str(raw.get("slug") or f"{item_type}-{raw.get('id', 0)}"),
        title=clean_html_text(raw_title),
        link=str(raw.get("link") or ""),
        parent=int(raw.get("parent") or 0),
        modified_gmt=str(raw.get("modified_gmt") or ""),
        content_html=str(raw_content),
    )


def _fetch_wp_chunk(
    session: requests.Session,
    endpoint: str,
    page_num: int,
    per_page: int,
    fields: str,
    total_items: int | None,
    failed_items: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int | None, int | None]:
    """Fetch a WP REST API page with adaptive sub-chunk fallback on PHP 500 errors."""
    url = (
        f"{BASE_WP_API}/{endpoint}?per_page={per_page}&page={page_num}&_fields={fields}"
    )
    try:
        resp = session.get(url, timeout=(15, 90))
    except requests.RequestException as exc:
        LOGGER.warning(
            "WP %s per_page=%d page=%d error: %s", endpoint, per_page, page_num, exc
        )
        resp = None

    if resp is not None and resp.status_code == 200:
        try:
            payload = resp.json()
            if isinstance(payload, list):
                hdr_total = resp.headers.get("X-WP-Total")
                hdr_pages = resp.headers.get("X-WP-TotalPages")
                return (
                    payload,
                    int(hdr_total)
                    if hdr_total and hdr_total.isdigit()
                    else total_items,
                    int(hdr_pages) if hdr_pages and hdr_pages.isdigit() else None,
                )
        except ValueError:
            LOGGER.warning(
                "WP %s per_page=%d page=%d returned invalid JSON",
                endpoint,
                per_page,
                page_num,
            )

    if resp is not None and resp.status_code == 400:
        return [], total_items, None

    # Subdivide failing chunks (100 -> 20 -> 4 -> 1) to isolate broken WP shortcodes.
    if per_page > 1:
        sub_per = max(1, per_page // 5) if per_page >= 5 else 1
        start_idx = (page_num - 1) * per_page
        end_idx = page_num * per_page
        if total_items is not None:
            end_idx = min(end_idx, total_items)
        if start_idx >= end_idx:
            return [], total_items, None

        start_sub = start_idx // sub_per + 1
        end_sub = (end_idx - 1) // sub_per + 1
        LOGGER.info(
            "Adaptive split for %s page=%d (per_page=%d -> %d, subpages %d..%d)",
            endpoint,
            page_num,
            per_page,
            sub_per,
            start_sub,
            end_sub,
        )
        recovered: list[dict[str, Any]] = []
        for sub_page in range(start_sub, end_sub + 1):
            sub_items, total_items, _ = _fetch_wp_chunk(
                session,
                endpoint,
                sub_page,
                sub_per,
                fields,
                total_items,
                failed_items,
            )
            recovered.extend(sub_items)
        return recovered, total_items, None

    status_code = resp.status_code if resp is not None else None
    LOGGER.warning(
        "Skipping single broken WP %s offset=%d (status=%s)",
        endpoint,
        page_num,
        status_code,
    )
    failed_items.append(
        {"endpoint": endpoint, "offset": page_num, "status": status_code}
    )
    return [], total_items, None


def fetch_wp_collection(
    session: requests.Session,
    endpoint: str,
    item_type: str,
    max_items: int | None = None,
    delay: float = 0.0,
) -> tuple[list[WPItem], list[dict[str, Any]]]:
    """Fetch WordPress pages or posts across paginated WP REST API results."""
    if max_items is not None and max_items <= 0:
        return [], []

    fields = (
        "id,slug,title,link,parent,modified_gmt,content"
        if endpoint == "pages"
        else "id,slug,title,link,modified_gmt,content"
    )
    collected: list[WPItem] = []
    seen_ids: set[int] = set()
    failed_items: list[dict[str, Any]] = []

    page_num = 1
    total_pages = 1
    total_items: int | None = None

    while page_num <= total_pages:
        raw_items, total_items, resp_total_pages = _fetch_wp_chunk(
            session,
            endpoint,
            page_num,
            100,
            fields,
            total_items,
            failed_items,
        )
        if resp_total_pages is not None:
            total_pages = resp_total_pages
        elif total_items is not None and total_pages == 1:
            total_pages = max(1, (total_items + 99) // 100)

        for raw in raw_items:
            item = _parse_wp_item(item_type, raw)
            if item.id not in seen_ids:
                seen_ids.add(item.id)
                collected.append(item)

        LOGGER.info(
            "Fetched WP %s page %d/%d (%d items accumulated)",
            endpoint,
            page_num,
            total_pages,
            len(collected),
        )
        if max_items is not None and len(collected) >= max_items:
            collected = collected[:max_items]
            break

        page_num += 1
        if delay > 0 and page_num <= total_pages:
            time.sleep(delay)

    return collected, failed_items


def _looks_like_non_tabular_magic(first_bytes: bytes) -> bool:
    """Detect HTML error pages or PDFs masquerading under a spreadsheet URL."""
    head = first_bytes.lstrip()[:32].lower()
    return head.startswith(
        (b"%pdf-", b"<!doctype html", b"<html", b"<head", b"<script")
    )


def _choose_destination_path(
    outdir: Path,
    page_slug: str,
    filename: str,
    url: str,
    claimed_paths: set[Path],
) -> tuple[Path, str]:
    """Compute collision-free destination path under `outdir/crudos/<page_slug>/`."""
    safe_slug = sanitize_slug(page_slug)
    target_dir = outdir / "crudos" / safe_slug
    candidate_name = sanitize_filename(filename)
    candidate_path = target_dir / candidate_name

    if candidate_path in claimed_paths or candidate_path.exists():
        url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
        p = Path(candidate_name)
        candidate_name = f"{p.stem}__{url_hash}{p.suffix}"
        candidate_path = target_dir / candidate_name

    claimed_paths.add(candidate_path)
    return candidate_path, candidate_name


def download_tabular_entry(
    session: requests.Session,
    entry: CatalogEntry,
    outdir: Path,
    claimed_paths: set[Path],
    delay: float,
) -> tuple[str, ManifestEntry | None, str]:
    """Probe and download a single candidate entry if it resolves to a tabular file.

    Returns `(outcome, manifest_entry_or_none, detail)` where `outcome` is one of
    `"downloaded"`, `"non_tabular"`, or `"error"`.
    """
    # Probe remote metadata first via HEAD to skip PDFs/ZIPs/HTML without body transfer.
    try:
        head_resp = session.head(entry.url, allow_redirects=True, timeout=(10, 25))
    except requests.RequestException as exc:
        LOGGER.debug("HEAD failed for %s (%s); falling back to GET", entry.url, exc)
        head_resp = None

    if head_resp is not None and head_resp.status_code == 200:
        head_ct = (
            head_resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
        )
        head_cd = parse_content_disposition_filename(
            head_resp.headers.get("Content-Disposition")
        )
        head_ext = Path(head_cd).suffix.lower() if head_cd else ""
        if (
            head_ct in NON_TABULAR_CONTENT_TYPES
            or head_ct.startswith(NON_TABULAR_PREFIXES)
            or (head_ext and head_ext not in TABULAR_EXTENSIONS)
        ):
            return "non_tabular", None, f"HEAD non-tabular ({head_ct or head_ext})"
    elif head_resp is not None and head_resp.status_code in (404, 410):
        return "error", None, f"HTTP {head_resp.status_code} on HEAD"

    if delay > 0:
        time.sleep(delay)

    part_path: Path | None = None
    try:
        with session.get(
            entry.url, stream=True, allow_redirects=True, timeout=(10, 45)
        ) as resp:
            if resp.status_code >= 400:
                return "error", None, f"HTTP {resp.status_code} on GET"

            is_tab, resolved_name, content_type = resolve_tabular_metadata(
                entry.url, entry.filename_hint, resp.headers, resp.url
            )
            if not is_tab:
                return "non_tabular", None, f"GET non-tabular ({content_type})"

            dest_path, final_name = _choose_destination_path(
                outdir, entry.page_slug, resolved_name, entry.url, claimed_paths
            )
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            part_path = dest_path.with_name(f".{dest_path.name}.part")

            hasher = hashlib.sha256()
            size_bytes = 0
            first_chunk = True
            with part_path.open("wb") as fh:
                for chunk in resp.iter_content(chunk_size=65536):
                    if not chunk:
                        continue
                    if first_chunk:
                        first_chunk = False
                        if _looks_like_non_tabular_magic(chunk):
                            part_path.unlink(missing_ok=True)
                            claimed_paths.discard(dest_path)
                            return "non_tabular", None, "Non-tabular magic bytes"
                    fh.write(chunk)
                    hasher.update(chunk)
                    size_bytes += len(chunk)

            if size_bytes == 0:
                part_path.unlink(missing_ok=True)
                claimed_paths.discard(dest_path)
                return "error", None, "Empty response body (0 bytes)"

            os.replace(part_path, dest_path)
            part_path = None
            relpath = dest_path.relative_to(outdir).as_posix()
            downloaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            return (
                "downloaded",
                ManifestEntry(
                    url=entry.url,
                    final_url=resp.url,
                    filename=final_name,
                    relpath=relpath,
                    size_bytes=size_bytes,
                    sha256=hasher.hexdigest(),
                    content_type=content_type,
                    source_page=entry.page_url,
                    source_title=entry.page_title,
                    link_text=entry.link_text,
                    page_slug=sanitize_slug(entry.page_slug),
                    downloaded_at=downloaded_at,
                    status="descargado",
                ),
                "ok",
            )
    except requests.RequestException as exc:
        if part_path is not None:
            part_path.unlink(missing_ok=True)
        return "error", None, str(exc)


def load_existing_manifest(
    manifest_path: Path, outdir: Path
) -> tuple[list[ManifestEntry], dict[str, ManifestEntry]]:
    """Load existing `manifiesto.csv` rows whose files still exist on disk."""
    if not manifest_path.is_file():
        return [], {}

    valid_rows: list[ManifestEntry] = []
    by_url: dict[str, ManifestEntry] = {}

    with manifest_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            if row.get("status") != "descargado":
                continue
            relpath = row.get("relpath", "")
            disk_path = outdir / relpath
            if not relpath or not disk_path.is_file() or disk_path.stat().st_size <= 0:
                continue

            entry = ManifestEntry(
                url=row.get("url", ""),
                final_url=row.get("final_url", ""),
                filename=row.get("filename", ""),
                relpath=relpath,
                size_bytes=int(row.get("size_bytes") or disk_path.stat().st_size),
                sha256=row.get("sha256", ""),
                content_type=row.get("content_type", ""),
                source_page=row.get("source_page", ""),
                source_title=row.get("source_title", ""),
                link_text=row.get("link_text", ""),
                page_slug=row.get("page_slug", ""),
                downloaded_at=row.get("downloaded_at", ""),
                status="descargado",
            )
            if entry.url not in by_url:
                by_url[entry.url] = entry
                valid_rows.append(entry)

    return valid_rows, by_url


def run_round_robin_downloads(
    session: requests.Session,
    catalog_entries: list[CatalogEntry],
    outdir: Path,
    max_files: int,
    resume: bool,
    dry_run: bool,
    delay: float,
) -> tuple[list[ManifestEntry], dict[str, Any]]:
    """Select and download up to `max_files` spreadsheets in page_slug round-robin."""
    ordered_slugs, buckets = build_round_robin_buckets(catalog_entries)
    manifest_path = outdir / "manifiesto.csv"

    manifest_rows: list[ManifestEntry] = []
    resumed_by_url: dict[str, ManifestEntry] = {}
    claimed_paths: set[Path] = set()

    if resume:
        manifest_rows, resumed_by_url = load_existing_manifest(manifest_path, outdir)
        for row in manifest_rows:
            claimed_paths.add(outdir / row.relpath)

    active_urls = set(resumed_by_url.keys())
    selected_count = len(manifest_rows)
    newly_downloaded = 0
    resumed_skipped = 0
    non_tabular_skipped = 0
    errors: list[dict[str, str]] = []

    if max_files <= 0 or dry_run:
        # In dry-run, still compute deterministic candidate preview across rounds.
        preview_count = selected_count
        active_queues = [slug for slug in ordered_slugs if buckets[slug]]
        while active_queues and preview_count < max_files:
            next_round: list[str] = []
            for slug in active_queues:
                if preview_count >= max_files:
                    break
                entry = buckets[slug].popleft()
                if entry.url in active_urls:
                    resumed_skipped += 1
                else:
                    active_urls.add(entry.url)
                    preview_count += 1
                if buckets[slug]:
                    next_round.append(slug)
            active_queues = next_round
        return manifest_rows, {
            "dry_run": dry_run,
            "planned_total": preview_count,
            "newly_downloaded": 0,
            "resumed_skipped": resumed_skipped,
            "non_tabular_skipped": 0,
            "download_errors": 0,
            "errors": [],
        }

    active_queues = [slug for slug in ordered_slugs if buckets[slug]]
    while active_queues and selected_count < max_files:
        next_round: list[str] = []
        for slug in active_queues:
            if selected_count >= max_files:
                break

            turn_satisfied = False
            while buckets[slug] and not turn_satisfied:
                entry = buckets[slug].popleft()
                if entry.url in active_urls:
                    if entry.url in resumed_by_url:
                        resumed_skipped += 1
                        turn_satisfied = True
                    continue

                outcome, m_entry, detail = download_tabular_entry(
                    session, entry, outdir, claimed_paths, delay
                )
                if outcome == "downloaded" and m_entry is not None:
                    manifest_rows.append(m_entry)
                    active_urls.add(entry.url)
                    newly_downloaded += 1
                    selected_count += 1
                    turn_satisfied = True
                    LOGGER.info(
                        "[%d/%d] Downloaded %s -> %s (%d bytes)",
                        selected_count,
                        max_files,
                        entry.page_slug,
                        m_entry.filename,
                        m_entry.size_bytes,
                    )
                elif outcome == "non_tabular":
                    non_tabular_skipped += 1
                    LOGGER.debug("Skipped non-tabular %s (%s)", entry.url, detail)
                else:
                    errors.append(
                        {"url": entry.url, "page_slug": slug, "error": detail}
                    )
                    LOGGER.warning("Download failed %s: %s", entry.url, detail)

                if delay > 0:
                    time.sleep(delay)

            if buckets[slug]:
                next_round.append(slug)

        active_queues = next_round

    stats = {
        "dry_run": False,
        "newly_downloaded": newly_downloaded,
        "resumed_skipped": resumed_skipped,
        "non_tabular_skipped": non_tabular_skipped,
        "download_errors": len(errors),
        "errors": errors,
    }
    return manifest_rows, stats


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    """Write a UTF-8 CSV file atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    os.replace(tmp_path, path)


def build_summary(
    outdir: Path,
    args: argparse.Namespace,
    pages_count: int,
    posts_count: int,
    failed_wp_items: list[dict[str, Any]],
    catalog_entries: list[CatalogEntry],
    manifest_rows: list[ManifestEntry],
    download_stats: dict[str, Any],
) -> dict[str, Any]:
    """Build structured run summary for `resumen_wp.json`."""
    ext_counts = Counter(
        Path(row.filename).suffix.lower() for row in manifest_rows if row.filename
    )
    origin_by_url = {e.url: e.origen_tipo for e in catalog_entries}
    manifest_origin_counts = Counter(
        origin_by_url.get(row.url, "desconocido") for row in manifest_rows
    )
    covered_slugs = sorted({row.page_slug for row in manifest_rows if row.page_slug})

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base_url": BASE_SITE_URL,
        "outdir": str(outdir),
        "config": {
            "max_posts": args.max_posts,
            "max_files": args.max_files,
            "resume": args.resume,
            "dry_run": args.dry_run,
            "delay": args.delay,
        },
        "wp_crawl": {
            "pages_scanned": pages_count,
            "posts_scanned": posts_count,
            "total_items_scanned": pages_count + posts_count,
            "failed_wp_items": failed_wp_items,
        },
        "catalogo": {
            "total_links": len(catalog_entries),
            "unique_urls": len({e.url for e in catalog_entries}),
            "by_origen_tipo": dict(Counter(e.origen_tipo for e in catalog_entries)),
            "by_extension_hint": dict(
                Counter(e.extension_hint or "(sin_ext_url)" for e in catalog_entries)
            ),
            "unique_page_slugs_with_links": len(
                {e.page_slug for e in catalog_entries if e.page_slug}
            ),
        },
        "descargas": {
            "total_in_manifest": len(manifest_rows),
            "newly_downloaded": download_stats["newly_downloaded"],
            "resumed_skipped": download_stats["resumed_skipped"],
            "non_tabular_skipped": download_stats["non_tabular_skipped"],
            "download_errors": download_stats["download_errors"],
            "total_bytes": sum(row.size_bytes for row in manifest_rows),
            "by_extension": dict(sorted(ext_counts.items())),
            "by_origen_tipo": dict(sorted(manifest_origin_counts.items())),
            "covered_page_slugs_count": len(covered_slugs),
            "covered_page_slugs": covered_slugs,
            "errors": download_stats["errors"],
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Scrape INE Bolivia WordPress REST API (pages & posts), catalog document "
            "links, and download diverse tabular spreadsheets."
        )
    )
    parser.add_argument(
        "--max-posts",
        type=int,
        default=200,
        help="Maximum recent WordPress posts to scan (0 skips posts; default: 200).",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=120,
        help="Maximum tabular spreadsheets to download/keep in manifest (default: 120).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip URLs already in manifiesto.csv with status=='descargado' and existing file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Crawl WP API and log catalog/selection counts without writing files.",
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=DEFAULT_OUTDIR,
        help=f"Output base directory (default: {DEFAULT_OUTDIR}).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.15,
        help="Delay in seconds between HTTP requests (default: 0.15).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug-level logging.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    outdir = args.outdir.resolve()
    session = build_session()

    pages, failed_pages = fetch_wp_collection(
        session, "pages", "page", max_items=None, delay=args.delay
    )
    posts, failed_posts = fetch_wp_collection(
        session, "posts", "post", max_items=args.max_posts, delay=args.delay
    )
    failed_wp_items = failed_pages + failed_posts

    catalog_entries: list[CatalogEntry] = []
    for item in pages + posts:
        catalog_entries.extend(extract_links_from_item(item))

    LOGGER.info(
        "Discovered %d links (%d unique URLs) across %d pages and %d posts",
        len(catalog_entries),
        len({e.url for e in catalog_entries}),
        len(pages),
        len(posts),
    )

    if not args.dry_run:
        write_csv(
            outdir / "catalogo_wp.csv",
            CATALOG_FIELDS,
            [asdict(e) for e in catalog_entries],
        )

    manifest_rows, download_stats = run_round_robin_downloads(
        session=session,
        catalog_entries=catalog_entries,
        outdir=outdir,
        max_files=args.max_files,
        resume=args.resume,
        dry_run=args.dry_run,
        delay=args.delay,
    )

    summary = build_summary(
        outdir=outdir,
        args=args,
        pages_count=len(pages),
        posts_count=len(posts),
        failed_wp_items=failed_wp_items,
        catalog_entries=catalog_entries,
        manifest_rows=manifest_rows,
        download_stats=download_stats,
    )

    if args.dry_run:
        LOGGER.info(
            "Dry-run summary:\n%s", json.dumps(summary, indent=2, ensure_ascii=False)
        )
        return 0

    write_csv(
        outdir / "manifiesto.csv",
        MANIFEST_FIELDS,
        [asdict(m) for m in manifest_rows],
    )
    summary_path = outdir / "resumen_wp.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_summary = summary_path.with_name(f".{summary_path.name}.tmp")
    tmp_summary.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp_summary, summary_path)

    LOGGER.info(
        "Completed: %d manifest rows across %d thematic page slugs",
        len(manifest_rows),
        summary["descargas"]["covered_page_slugs_count"],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
