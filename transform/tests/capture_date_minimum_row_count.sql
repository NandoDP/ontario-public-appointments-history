-- Finds capture dates containing fewer than 1,000 appointment rows.
select
    capture_date
from {{ ref('stg_appointments') }}
group by capture_date
having count(*) < 1000
