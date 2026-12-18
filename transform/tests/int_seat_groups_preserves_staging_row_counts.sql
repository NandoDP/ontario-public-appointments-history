-- Finds dates where grouped seat counts fail to preserve staging row counts.
with staging_counts as (
    select
        capture_date,
        count(*) as staging_rows
    from {{ ref('stg_appointments') }}
    group by capture_date
),
seat_counts as (
    select
        capture_date,
        sum(seat_count) as grouped_rows
    from {{ ref('int_seat_groups') }}
    group by capture_date
)
select
    coalesce(staging_counts.capture_date, seat_counts.capture_date) as capture_date,
    coalesce(staging_counts.staging_rows, 0) as staging_rows,
    coalesce(seat_counts.grouped_rows, 0) as grouped_rows
from staging_counts
full outer join seat_counts
    on staging_counts.capture_date is not distinct from seat_counts.capture_date
where coalesce(staging_counts.staging_rows, 0)
    <> coalesce(seat_counts.grouped_rows, 0)
