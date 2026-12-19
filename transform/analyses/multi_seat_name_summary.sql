-- Dated analysis: capture date and 12/25-seat bands are fixed to this capture.
with captured as (
    select
        {{ normalize_appointee_name('appointee') }} as normalized_name,
        nullif(
            lower(
                regexp_replace(
                    trim(coalesce(location, '')),
                    '[[:space:]]+',
                    ' ',
                    'g'
                )
            ),
            ''
        ) as normalized_location,
        nullif(
            lower(
                regexp_replace(
                    trim(coalesce(agency_en, '')),
                    '[[:space:]]+',
                    ' ',
                    'g'
                )
            ),
            ''
        ) as normalized_agency,
        nullif(
            lower(
                regexp_replace(
                    trim(coalesce(ministry_en, '')),
                    '[[:space:]]+',
                    ' ',
                    'g'
                )
            ),
            ''
        ) as normalized_ministry
    from {{ ref('stg_appointments') }}
    where capture_date = date '2026-12-19'
        and not is_vacant
),
name_groups as (
    select
        normalized_name,
        count(*) as seat_count,
        count(distinct normalized_location) as location_count,
        count(*) filter (where normalized_location is null) as missing_location_seats,
        count(distinct normalized_agency) as agency_count,
        count(distinct normalized_ministry) as ministry_count
    from captured
    where normalized_name is not null
    group by normalized_name
),
classified_names as (
    select
        *,
        case
            when missing_location_seats > 0 then 'missing location'
            when location_count = 1 then 'same location'
            else 'different locations'
        end as location_class,
        case
            when agency_count = 1 then 'one agency'
            when ministry_count = 1 then 'multiple agencies, same ministry'
            else 'multiple ministries'
        end as organization_class
    from name_groups
)
select
    date '2026-12-19' as capture_date,
    (select count(*) from captured) as filled_seats,
    count(*) as distinct_normalized_names,
    count(*) filter (where seat_count > 1) as multi_seat_names,
    sum(seat_count) filter (where seat_count > 1) as seats_in_multi_seat_names,
    round(
        100.0 * sum(seat_count) filter (where seat_count > 1)
            / (select count(*) from captured),
        1
    ) as share_of_filled_seats_in_multi_seat_names_pct,
    count(*) filter (where seat_count = 2) as names_on_two_seats,
    count(*) filter (where seat_count between 3 and 6) as names_on_three_to_six_seats,
    count(*) filter (where seat_count = 12) as names_on_twelve_seats,
    count(*) filter (where seat_count = 25) as names_on_twenty_five_seats,
    count(*) filter (
        where seat_count > 1 and location_class = 'same location'
    ) as multi_seat_names_same_location,
    sum(seat_count) filter (
        where seat_count > 1 and location_class = 'same location'
    ) as seats_same_location,
    count(*) filter (
        where seat_count > 1 and location_class = 'different locations'
    ) as multi_seat_names_different_locations,
    count(*) filter (
        where seat_count = 2 and location_class = 'different locations'
    ) as different_location_names_on_two_seats,
    count(*) filter (
        where seat_count > 1
            and location_class = 'different locations'
            and ministry_count > 1
    ) as different_location_names_multiple_ministries,
    sum(seat_count) filter (
        where seat_count > 1 and location_class = 'different locations'
    ) as seats_different_locations,
    (select count(*) from captured where normalized_location is null)
        as filled_seats_without_location,
    count(*) filter (
        where seat_count = 1 and missing_location_seats > 0
    ) as singleton_names_without_location,
    count(*) filter (
        where seat_count > 1 and missing_location_seats > 0
    ) as multi_seat_names_with_missing_location,
    count(*) filter (
        where seat_count > 1 and organization_class = 'one agency'
    ) as multi_seat_names_one_agency,
    count(*) filter (
        where seat_count > 1
            and organization_class = 'multiple agencies, same ministry'
    ) as multi_seat_names_multiple_agencies_same_ministry,
    count(*) filter (
        where seat_count > 1 and organization_class = 'multiple ministries'
    ) as multi_seat_names_multiple_ministries
from classified_names
