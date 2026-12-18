-- Finds vacant seats with a populated appointment term date.
select *
from {{ ref('stg_appointments') }}
where is_vacant
  and (term_start_date is not null or term_end_date is not null)
