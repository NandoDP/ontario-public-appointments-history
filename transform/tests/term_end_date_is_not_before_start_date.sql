-- Finds appointments whose end date precedes their start date.
select *
from {{ ref('stg_appointments') }}
where term_start_date is not null
  and term_end_date is not null
  and term_end_date < term_start_date
