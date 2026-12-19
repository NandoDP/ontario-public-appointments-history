# Repeated Names Across Appointment Seats

*Capture date: 2026-12-19*

## The question

A name in the appointments file is not a unique identifier: different people can
share a name, and one person's name can appear in different formats. Repeated
normalized names are therefore leads for review, not proof that one person holds
multiple seats.

## What the capture shows

The figures below were recalculated from the archived [2026-12-19
capture](../data/raw/2026/2026-12-19.csv.gz). A seat is one filled row in that
file; names are normalized before grouping.

| Measure | Result |
|---|---:|
| Filled seats | 3,260 |
| Distinct normalized names | 2,770 |
| Names appearing on multiple seats | 359 |
| Seats in those multi-seat groups | 849 (26.0% of filled seats) |
| Names appearing on exactly 2 seats | 288 |
| Names appearing on 3–6 seats | 69 |
| Names appearing on 12 seats | 1 |
| Names appearing on 25 seats | 1 |

Normalization merges one case-only spelling variant in this capture, so the
counts differ slightly from grouping the source's display strings as-is.

## Method and location signal

The [summary query](../transform/analyses/multi_seat_name_summary.sql) considers
filled seats from this capture only. It lowercases names, trims and collapses
whitespace, removes honorific prefixes, and drops comma-delimited post-nominal
credentials (plus recognized credentials immediately before a comma). The
comma-formatted values in this file are credentials, not surname-first names.
For example, the invented string `Dr. Jane Doe, CPA` normalizes to `jane doe`.
Rows are grouped by this normalized name; a group is multi-seat when it
contains more than one row.

For multi-seat groups, location is a weak triage signal:

| Location class | Name groups | Seats |
|---|---:|---:|
| Same recorded location on every seat — same person is more plausible | 354 | 839 |
| Different recorded locations — review | 5 | 10 |

All five different-location groups consist of exactly two seats each. Four of
the five span more than one ministry.

Four filled seats have no location. Each belongs to a normalized name that
appears only once, so those seats remain in the overall seat and name totals but
do not support or change any multi-seat classification. Among the 359 repeated
name groups, 45 are within one agency, 153 span multiple agencies within one
ministry, and 161 span multiple ministries.

## The largest groups

The [extreme-group query](../transform/analyses/multi_seat_name_extremes.sql)
shows that the 12-seat group spans 12 agencies whose source names identify them
as Tribunals Ontario bodies. Each row is an Executive Chair (Full-Time)
appointment under the Ministry of the Attorney General, and all list the same
location.

The 25-seat group is also concentrated in that tribunal cluster: 24 seats are
spread two each across the same 12 bodies, mostly in Alternate Executive Chair
and Vice-Chair roles. The remaining seat is at the Liquor Control Board of
Ontario, under the Ministry of Finance. All 25 rows list the same location.
These patterns are consistent with cross-appointments across related bodies,
but the source alone cannot confirm that either group represents one person.

## Limits

A shared city is not proof of identity, especially in a large urban area, and a
different city can reflect a move rather than a different person. The file has
no stable person identifier or authoritative link between appointments. A
reliable conclusion would need an official person identifier or corroborating
appointment records or biographies that explicitly establish the same person
and overlapping roles. More aggressive normalization can also merge different
people and create false multi-seat groups. No individual names are listed here
because this classification is a hypothesis, not a verified identity match.
