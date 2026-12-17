# Ontario public appointments — a daily history

[![Daily capture](https://github.com/NandoDP/ontario-public-appointments-history/actions/workflows/capture.yml/badge.svg)](https://github.com/NandoDP/ontario-public-appointments-history/actions/workflows/capture.yml)
[![CI](https://github.com/NandoDP/ontario-public-appointments-history/actions/workflows/ci.yml/badge.svg)](https://github.com/NandoDP/ontario-public-appointments-history/actions/workflows/ci.yml)

The Government of Ontario publishes the list of people appointed to its agencies,
boards and commissions as a single CSV file. That file is a **snapshot of today**:
it is regenerated on every download and carries no history. When a seat is filled,
vacated or renewed, the previous state is gone.

This repository keeps one unmodified copy of the file per day, so that the history
exists somewhere.

## Why it matters

Two downloads of the same file, nine days apart, before this archive existed:

| | 2026-10-15 | 2026-10-24 |
|---|---|---|
| Rows | 5,008 | 4,992 |
| Filled / vacant seats | 3,245 / 1,763 | 3,256 / 1,736 |

And the first capture stored here, on 2026-12-17: 4,916 rows, 3,261 filled, 1,655 vacant.

Which seats, which people, on which day: none of it can be recovered for the days
that were not captured. **The archive starts on 2026-12-17.**

## What is in the repository

```
capture.py                    download, validate, store, record
data/raw/YYYY/YYYY-MM-DD.csv.gz   the file exactly as received, gzip-compressed
data/manifest.csv             one line per capture
tests/                        pytest suite for the capture logic
.github/workflows/capture.yml scheduled job, every day at 10:17 UTC
```

`data/manifest.csv` columns: `capture_date`, `captured_at_utc`, `source_filename`
(the name announced by the server, which embeds its own timestamp), `sha256`,
`bytes`, `rows`, `vacant_rows`, `changed_since_previous`.

## How the capture is made safe

A scheduled job that "succeeds" while storing garbage is worse than one that fails.
The capture therefore refuses to write anything unless the download passes four checks:

1. it decodes as UTF-8;
2. its header is exactly the ten expected columns (a schema contract: a renamed
   column fails the job instead of silently breaking what reads the file later);
3. every row has ten fields;
4. it holds at least 1,000 rows (an error page or a truncated download does not).

A rejected download fails the workflow, and GitHub notifies the repository owner.

Other choices:

- **Bytes are stored untouched**, including the UTF-8 byte order mark. Open the files
  with `encoding="utf-8-sig"`, otherwise the first column is named `﻿Ministry`.
- **Re-running a day is idempotent**: the day's file and manifest line are replaced,
  not duplicated. The gzip archive is written without a timestamp, so identical
  content gives an identical file.
- **One file per day even when nothing changed**: about 100 KB a day, and it keeps
  "no change" distinguishable from "no capture".
- **Standard library only**: the scheduled job installs nothing.

## Run it

```bash
python capture.py                       # download and store today's file
python capture.py --from-file copy.csv  # same, from a local copy
pip install pytest && pytest            # tests
```

## Read a capture

```python
import pandas as pd

df = pd.read_csv("data/raw/2026/2026-12-17.csv.gz", encoding="utf-8-sig")
vacant = df["Member / Membre"].isna().sum()
```

## Roadmap

Only the capture exists today. Planned next:

- dbt staging models and a dbt snapshot over the daily captures (who arrived, who
  left, which terms were renewed);
- orchestration with Dagster;
- a study of names holding several seats: same person or namesake?

## Source and licence

- Source: Public Appointments Secretariat, Government of Ontario —
  <https://www.pas.gov.on.ca/Data/Appointments>, listed at
  <https://data.ontario.ca/dataset/ontario-public-appointments>.
- The files under `data/raw/` are © King's Printer for Ontario. They are reproduced
  here unmodified, for non-commercial purposes, under the terms described at
  <https://www.ontario.ca/page/copyright-information>. This project is not affiliated
  with or endorsed by the Government of Ontario.
- The code is released under the MIT licence (see `LICENSE`).
