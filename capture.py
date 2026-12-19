"""Daily capture of the Ontario public appointments CSV.

The source file is a snapshot regenerated on every download: it has no history.
This script stores one unmodified copy per day and keeps a manifest of what was
captured, so that changes between days can be reconstructed later.

Standard library only, so the scheduled job has nothing to install.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

SOURCE_URL = "https://www.pas.gov.on.ca/Data/Appointments"
USER_AGENT = "ontario-public-appointments-history/1.0 (daily archive)"

# Schema contract: if the source renames, adds or removes a column, the capture
# must fail loudly instead of storing a file the downstream models cannot read.
EXPECTED_HEADER = [
    "Ministry",
    "Ministère",
    "Agency",
    "Organisme",
    "Position",
    "Poste",
    "Member / Membre",
    "Term Start / Début du mandat",
    "Term End / Fin du mandat",
    "Location / Emplacement",
]
MEMBER_COLUMN = EXPECTED_HEADER.index("Member / Membre")

# The file held about 5,000 rows in late 2026. A much smaller file is an error
# page or a truncated download, not a real state of the registry.
MIN_ROWS = 1000
DOWNLOAD_RETRY_DELAYS = (30, 120, 300)

MANIFEST_FIELDS = [
    "capture_date",
    "captured_at_utc",
    "source_filename",
    "sha256",
    "bytes",
    "rows",
    "vacant_rows",
    "changed_since_previous",
]


class CaptureError(Exception):
    """The downloaded content is not a usable appointments file."""


def _wait_before_retry(
    error: OSError,
    attempt: int,
    wait: Callable[[float], None],
) -> None:
    delay = DOWNLOAD_RETRY_DELAYS[attempt]
    print(
        f"Download attempt {attempt + 1} failed: {error}. "
        f"Retrying in {delay} seconds.",
        file=sys.stderr,
    )
    wait(delay)


def download(
    url: str = SOURCE_URL,
    timeout: int = 120,
    wait: Callable[[float], None] = time.sleep,
) -> tuple[bytes, str]:
    """Return the raw bytes and filename, retrying transient download errors."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(len(DOWNLOAD_RETRY_DELAYS) + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
                disposition = response.headers.get("Content-Disposition", "")
            break
        except urllib.error.HTTPError as error:
            retryable = error.code in (401, 403, 429) or 500 <= error.code < 600
            if not retryable or attempt == len(DOWNLOAD_RETRY_DELAYS):
                raise
            _wait_before_retry(error, attempt, wait)
        except OSError as error:
            if attempt == len(DOWNLOAD_RETRY_DELAYS):
                raise
            _wait_before_retry(error, attempt, wait)
    match = re.search(r'filename="?([^";]+)"?', disposition)
    return raw, match.group(1) if match else ""


def inspect(raw: bytes, min_rows: int = MIN_ROWS) -> dict[str, int]:
    """Validate the file and count its rows. Raises CaptureError if unusable."""
    try:
        # utf-8-sig: the file starts with a BOM, which would otherwise stick to
        # the first column name.
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CaptureError(f"not valid UTF-8: {error}") from error

    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader, None)
    if header != EXPECTED_HEADER:
        raise CaptureError(f"unexpected header: {header!r}")

    rows = 0
    vacant = 0
    for line_number, row in enumerate(reader, start=2):
        if len(row) != len(EXPECTED_HEADER):
            raise CaptureError(
                f"line {line_number}: {len(row)} fields, expected {len(EXPECTED_HEADER)}"
            )
        rows += 1
        if not row[MEMBER_COLUMN].strip():
            vacant += 1

    if rows < min_rows:
        raise CaptureError(f"only {rows} rows, expected at least {min_rows}")
    return {"rows": rows, "vacant_rows": vacant}


def write_snapshot(raw: bytes, data_dir: Path, day: date) -> Path:
    """Store the bytes exactly as received, gzip-compressed, one file per day."""
    path = data_dir / "raw" / f"{day:%Y}" / f"{day.isoformat()}.csv.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as handle:
        # mtime=0 and no embedded filename: the same content always produces
        # the same archive, so re-running a capture creates no spurious diff.
        with gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as archive:
            archive.write(raw)
    return path


def update_manifest(manifest_path: Path, entry: dict[str, str]) -> list[dict[str, str]]:
    """Insert or replace the entry for its date. Re-running a day is idempotent."""
    entries: list[dict[str, str]] = []
    if manifest_path.exists():
        with open(manifest_path, newline="", encoding="utf-8") as handle:
            entries = list(csv.DictReader(handle))

    entries = [e for e in entries if e["capture_date"] != entry["capture_date"]]
    entries.append(entry)
    entries.sort(key=lambda e: e["capture_date"])

    previous_hash = None
    for item in entries:
        if previous_hash is None:
            item["changed_since_previous"] = ""
        else:
            item["changed_since_previous"] = str(item["sha256"] != previous_hash).lower()
        previous_hash = item["sha256"]

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)
    return entries


def capture(
    raw: bytes,
    source_filename: str,
    data_dir: Path,
    now: datetime,
    min_rows: int = MIN_ROWS,
) -> dict[str, str]:
    """Validate, store and record one download. Nothing is written if invalid."""
    counts = inspect(raw, min_rows=min_rows)
    day = now.date()
    write_snapshot(raw, data_dir, day)
    entry = {
        "capture_date": day.isoformat(),
        "captured_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_filename": source_filename,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": str(len(raw)),
        "rows": str(counts["rows"]),
        "vacant_rows": str(counts["vacant_rows"]),
        "changed_since_previous": "",
    }
    entries = update_manifest(data_dir / "manifest.csv", entry)
    return next(e for e in entries if e["capture_date"] == entry["capture_date"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--from-file",
        type=Path,
        help="use a local copy instead of downloading (for testing)",
    )
    args = parser.parse_args(argv)

    if args.from_file:
        raw, source_filename = args.from_file.read_bytes(), args.from_file.name
    else:
        raw, source_filename = download()

    try:
        entry = capture(raw, source_filename, args.data_dir, datetime.now(timezone.utc))
    except CaptureError as error:
        print(f"capture rejected: {error}", file=sys.stderr)
        return 1

    print(
        f"{entry['capture_date']}: {entry['rows']} rows, "
        f"{entry['vacant_rows']} vacant, sha256 {entry['sha256'][:12]}, "
        f"changed since previous: {entry['changed_since_previous'] or 'n/a (first capture)'}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
