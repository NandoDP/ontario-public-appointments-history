-- Stages compressed raw captures as typed bilingual appointment records.
with source as (
	select *
	from read_csv(
		'../data/raw/*/*.csv.gz',
		filename = true,
		union_by_name = true,
		all_varchar = true
	)
)

select
	s.Ministry as ministry_en,
	s.Ministère as ministry_fr,
	s.Position as position_en,
	s.Poste as position_fr,
	s.Agency as agency_en,
	s.Organisme as agency_fr,
	s."Location / Emplacement" as location,
	s."Member / Membre" as appointee,
	cast(s."Term Start / Début du mandat" as date) as term_start_date,
	cast(s."Term End / Fin du mandat" as date) as term_end_date,
	cast(regexp_extract(s.filename, '([0-9]{4}-[0-9]{2}-[0-9]{2})', 1) as date) as capture_date,
	s."Member / Membre" is null
		or trim(s."Member / Membre") = '' as is_vacant
from source as s