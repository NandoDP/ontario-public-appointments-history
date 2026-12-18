-- Finds appointed seats without an appointment start date.
select *
from {{ ref('stg_appointments') }}
where not is_vacant
  and term_start_date is null
