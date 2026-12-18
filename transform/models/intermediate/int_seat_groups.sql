-- Groups identical appointment seats per capture and fingerprints their business fields.
with grouped_seats as (
    select
        capture_date,
        ministry_en,
        ministry_fr,
        position_en,
        position_fr,
        agency_en,
        agency_fr,
        location,
        appointee,
        term_start_date,
        term_end_date,
        count(*) as seat_count
    from {{ ref('stg_appointments') }}
    group by all
)

select
    capture_date,
    md5(
        concat_ws(
            '|',
            coalesce(ministry_en, ''),
            coalesce(ministry_fr, ''),
            coalesce(position_en, ''),
            coalesce(position_fr, ''),
            coalesce(agency_en, ''),
            coalesce(agency_fr, ''),
            coalesce(location, ''),
            coalesce(appointee, ''),
            coalesce(cast(term_start_date as varchar), ''),
            coalesce(cast(term_end_date as varchar), '')
        )
    ) as seat_group_key,
    ministry_en,
    ministry_fr,
    position_en,
    position_fr,
    agency_en,
    agency_fr,
    location,
    appointee,
    term_start_date,
    term_end_date,
    seat_count
from grouped_seats
