import csv
import gzip
import io
from datetime import datetime, timezone

import pytest

import capture

BOM = b"\xef\xbb\xbf"


def make_csv(rows, header=None, bom=True):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(header or capture.EXPECTED_HEADER)
    writer.writerows(rows)
    data = buffer.getvalue().encode("utf-8")
    return BOM + data if bom else data


def row(member="Awa Ndiaye", agency="Conseil A"):
    return [
        "Ministry of X", "Ministère de X", agency, agency, "Member", "Membre",
        member, "2026-01-01" if member else "", "2027-01-01" if member else "", "Ottawa",
    ]


def at(day):
    return datetime(2026, 12, day, 10, 17, tzinfo=timezone.utc)


def read_manifest(data_dir):
    with open(data_dir / "manifest.csv", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_download_retries_transient_errors_then_succeeds(monkeypatch, capsys):
    failures = iter(
        [
            capture.urllib.error.URLError("temporary failure"),
            TimeoutError("request timed out"),
        ]
    )
    calls = []
    waits = []

    class Response:
        headers = {"Content-Disposition": 'attachment; filename="appointments.csv"'}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return b"appointments"

    def fake_urlopen(request, timeout):
        calls.append((request, timeout))
        try:
            raise next(failures)
        except StopIteration:
            return Response()

    monkeypatch.setattr(capture.urllib.request, "urlopen", fake_urlopen)

    assert capture.download(wait=waits.append) == (b"appointments", "appointments.csv")
    assert len(calls) == 3
    assert waits == [30, 120]
    log = capsys.readouterr().err
    assert "Download attempt 1 failed:" in log
    assert "temporary failure" in log
    assert "Retrying in 30 seconds." in log
    assert "Download attempt 2 failed: request timed out." in log
    assert "Retrying in 120 seconds." in log


def test_download_retries_connection_reset(monkeypatch):
    calls = []
    waits = []

    class Response:
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return b"appointments"

    def fake_urlopen(request, timeout):
        calls.append(request)
        if len(calls) == 1:
            raise ConnectionResetError("connection reset")
        return Response()

    monkeypatch.setattr(capture.urllib.request, "urlopen", fake_urlopen)

    assert capture.download(wait=waits.append) == (b"appointments", "")
    assert len(calls) == 2
    assert waits == [30]


@pytest.mark.parametrize(
    ("status", "should_retry"),
    [
        (401, True),
        (403, True),
        (429, True),
        (500, True),
        (599, True),
        (400, False),
        (404, False),
    ],
)
def test_download_retries_only_temporary_http_statuses(
    monkeypatch, status, should_retry
):
    calls = []

    class Response:
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return b"appointments"

    def fake_urlopen(request, timeout):
        calls.append(request)
        if len(calls) == 1:
            raise capture.urllib.error.HTTPError(
                request.full_url, status, "HTTP error", hdrs=None, fp=None
            )
        return Response()

    monkeypatch.setattr(capture.urllib.request, "urlopen", fake_urlopen)

    if should_retry:
        assert capture.download(wait=lambda _: None) == (b"appointments", "")
        assert len(calls) == 2
    else:
        with pytest.raises(capture.urllib.error.HTTPError) as error:
            capture.download(wait=lambda _: pytest.fail("HTTP error should not be retried"))

        assert error.value.code == status
        assert len(calls) == 1


def test_download_raises_last_error_after_all_retries(monkeypatch):
    failures = [
        capture.urllib.error.URLError(f"temporary failure {attempt}")
        for attempt in range(4)
    ]
    calls = []
    waits = []

    def fake_urlopen(request, timeout):
        error = failures[len(calls)]
        calls.append(request)
        raise error

    monkeypatch.setattr(capture.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(capture.urllib.error.URLError) as error:
        capture.download(wait=waits.append)

    assert error.value is failures[-1]
    assert len(calls) == 4
    assert waits == [30, 120, 300]


def test_inspect_counts_rows_and_vacant_seats():
    raw = make_csv([row(), row(member=""), row(member="  ")])
    assert capture.inspect(raw, min_rows=1) == {"rows": 3, "vacant_rows": 2}


def test_inspect_reads_the_header_despite_the_bom():
    # Without utf-8-sig the first column would be "﻿Ministry".
    assert capture.inspect(make_csv([row()], bom=True), min_rows=1)["rows"] == 1


def test_inspect_rejects_a_changed_header():
    header = list(capture.EXPECTED_HEADER)
    header[6] = "Member"
    with pytest.raises(capture.CaptureError, match="unexpected header"):
        capture.inspect(make_csv([row()], header=header), min_rows=1)


def test_inspect_rejects_a_truncated_file():
    with pytest.raises(capture.CaptureError, match="only 2 rows"):
        capture.inspect(make_csv([row(), row()]), min_rows=1000)


def test_inspect_rejects_an_html_error_page():
    with pytest.raises(capture.CaptureError):
        capture.inspect(b"<html><body>Service unavailable</body></html>")


def test_inspect_rejects_a_row_with_a_missing_field():
    raw = make_csv([row(), row()[:-1]])
    with pytest.raises(capture.CaptureError, match="line 3"):
        capture.inspect(raw, min_rows=1)


def test_snapshot_keeps_the_bytes_exactly_as_received(tmp_path):
    raw = make_csv([row()])
    capture.capture(raw, "source.csv", tmp_path, at(17), min_rows=1)
    stored = tmp_path / "raw" / "2026" / "2026-12-17.csv.gz"
    assert gzip.decompress(stored.read_bytes()) == raw


def test_same_content_gives_the_same_archive(tmp_path):
    raw = make_csv([row()])
    first = capture.write_snapshot(raw, tmp_path / "a", at(17).date()).read_bytes()
    second = capture.write_snapshot(raw, tmp_path / "b", at(17).date()).read_bytes()
    assert first == second


def test_rerunning_a_day_replaces_its_entry(tmp_path):
    capture.capture(make_csv([row()]), "morning.csv", tmp_path, at(17), min_rows=1)
    capture.capture(make_csv([row(), row()]), "evening.csv", tmp_path, at(17), min_rows=1)
    manifest = read_manifest(tmp_path)
    assert len(manifest) == 1
    assert manifest[0]["rows"] == "2"
    assert manifest[0]["source_filename"] == "evening.csv"


def test_manifest_flags_whether_the_file_changed(tmp_path):
    same = make_csv([row()])
    capture.capture(same, "a.csv", tmp_path, at(17), min_rows=1)
    capture.capture(same, "b.csv", tmp_path, at(18), min_rows=1)
    capture.capture(make_csv([row(member="")]), "c.csv", tmp_path, at(19), min_rows=1)
    flags = [entry["changed_since_previous"] for entry in read_manifest(tmp_path)]
    assert flags == ["", "false", "true"]


def test_a_rejected_download_writes_nothing(tmp_path):
    with pytest.raises(capture.CaptureError):
        capture.capture(b"not a csv", "x.csv", tmp_path, at(17))
    assert not any(tmp_path.iterdir())
