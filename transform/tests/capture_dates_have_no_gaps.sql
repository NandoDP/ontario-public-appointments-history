-- Finds capture dates that skip the previous distinct capture date.
with capture_dates as (
    select distinct capture_date
    from {{ ref('stg_appointments') }}
),
dates_with_previous_capture as (
    select
        capture_date,
        lag(capture_date) over (order by capture_date) as previous_capture_date
    from capture_dates
)
select
    capture_date,
    previous_capture_date
from dates_with_previous_capture
where previous_capture_date is not null
  and capture_date > previous_capture_date + interval '1 day'
