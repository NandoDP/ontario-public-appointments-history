-- Finds capture dates whose history periods do not reconstruct staging row counts.
with staging_counts as (
    select
        capture_date,
        count(*) as staging_rows
    from {{ ref('stg_appointments') }}
    group by capture_date
),
reconstructed_counts as (
    select
        staging_counts.capture_date,
        staging_counts.staging_rows,
        coalesce(sum(seat_group_history.seat_count), 0) as reconstructed_rows
    from staging_counts
    left join {{ ref('seat_group_history') }} as seat_group_history
        on staging_counts.capture_date
            between seat_group_history.valid_from and seat_group_history.valid_to
    group by staging_counts.capture_date, staging_counts.staging_rows
)
select *
from reconstructed_counts
where staging_rows <> reconstructed_rows
