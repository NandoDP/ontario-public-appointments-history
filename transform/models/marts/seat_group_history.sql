-- Tracks contiguous periods where each seat group's count remains unchanged.
with capture_dates as (
    select
        capture_date,
        lag(capture_date) over (order by capture_date) as previous_capture_date
    from (
        select distinct capture_date
        from {{ ref('int_seat_groups') }}
    ) as dates
),
seat_groups_with_previous as (
    select
        seat_groups.*,
        lag(seat_groups.seat_count) over (
            partition by seat_groups.seat_group_key
            order by seat_groups.capture_date
        ) as previous_seat_count,
        lag(seat_groups.capture_date) over (
            partition by seat_groups.seat_group_key
            order by seat_groups.capture_date
        ) as previous_group_capture_date,
        capture_dates.previous_capture_date
    from {{ ref('int_seat_groups') }} as seat_groups
    inner join capture_dates
        on seat_groups.capture_date = capture_dates.capture_date
),
period_starts as (
    select
        *,
        case
            when previous_group_capture_date is null then 1
            when previous_group_capture_date is distinct from previous_capture_date then 1
            when previous_seat_count is distinct from seat_count then 1
            else 0
        end as starts_new_period
    from seat_groups_with_previous
),
numbered_periods as (
    select
        *,
        sum(starts_new_period) over (
            partition by seat_group_key
            order by capture_date
            rows between unbounded preceding and current row
        ) as period_id
    from period_starts
),
latest_capture as (
    select max(capture_date) as latest_capture_date
    from {{ ref('int_seat_groups') }}
)
select
    numbered_periods.seat_group_key,
    numbered_periods.ministry_en,
    numbered_periods.ministry_fr,
    numbered_periods.position_en,
    numbered_periods.position_fr,
    numbered_periods.agency_en,
    numbered_periods.agency_fr,
    numbered_periods.location,
    numbered_periods.appointee,
    numbered_periods.term_start_date,
    numbered_periods.term_end_date,
    numbered_periods.seat_count,
    min(numbered_periods.capture_date) as valid_from,
    max(numbered_periods.capture_date) as valid_to,
    max(numbered_periods.capture_date) = latest_capture.latest_capture_date as is_current
from numbered_periods
cross join latest_capture
group by
    numbered_periods.seat_group_key,
    numbered_periods.ministry_en,
    numbered_periods.ministry_fr,
    numbered_periods.position_en,
    numbered_periods.position_fr,
    numbered_periods.agency_en,
    numbered_periods.agency_fr,
    numbered_periods.location,
    numbered_periods.appointee,
    numbered_periods.term_start_date,
    numbered_periods.term_end_date,
    numbered_periods.seat_count,
    numbered_periods.period_id,
    latest_capture.latest_capture_date
