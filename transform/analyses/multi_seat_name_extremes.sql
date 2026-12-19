-- Dated analysis: capture date and 12/25-seat thresholds are specific to this capture.
with captured as (
    select
        {{ normalize_appointee_name('appointee') }} as normalized_name,
        agency_en,
        ministry_en,
        position_en,
        location
    from {{ ref('stg_appointments') }}
    where capture_date = date '2026-12-19'
        and not is_vacant
),
extreme_names as (
    select
        normalized_name,
        count(*) as seat_count
    from captured
    where normalized_name is not null
    group by normalized_name
    having count(*) in (12, 25)
)
select
    extreme_names.seat_count,
    captured.agency_en,
    captured.ministry_en,
    count(*) as seats_at_agency,
    string_agg(distinct captured.position_en, '; ' order by captured.position_en)
        as positions,
    string_agg(distinct captured.location, '; ' order by captured.location)
        as recorded_locations
from captured
inner join extreme_names
    on captured.normalized_name = extreme_names.normalized_name
group by
    extreme_names.seat_count,
    captured.normalized_name,
    captured.agency_en,
    captured.ministry_en
order by
    extreme_names.seat_count desc,
    captured.agency_en
