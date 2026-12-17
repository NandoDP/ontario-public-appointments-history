select
    capture_date
from {{ ref('stg_appointments') }}
group by capture_date
having count(*) < 1000
