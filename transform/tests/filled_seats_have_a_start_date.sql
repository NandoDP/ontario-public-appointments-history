select *
from {{ ref('stg_appointments') }}
where not is_vacant
  and term_start_date is null
