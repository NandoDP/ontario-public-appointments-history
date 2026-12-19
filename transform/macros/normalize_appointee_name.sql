{% macro normalize_appointee_name(name_expression) %}
    nullif(
        trim(
            regexp_replace(
                regexp_replace(
                    lower(
                        regexp_replace(
                            regexp_replace(
                                trim(
                                    split_part(
                                        coalesce({{ name_expression }}, ''),
                                        ',',
                                        1
                                    )
                                ),
                                '[[:space:]]+(CPA|CA|KC|MBA|ICD[.]D|FCPA|FCA|C[.][[:space:]]*dir[.]|GCB[.]D)$',
                                '',
                                'i'
                            ),
                            '[[:space:]]+',
                            ' ',
                            'g'
                        )
                    ),
                    '^(the[[:space:]]+)?honou?rable[.]?[[:space:]]+|^(hon|mrs|mr|ms|miss|dr|justice|judge|professor|prof|reverend|rev)[.]?[[:space:]]+',
                    '',
                    'g'
                ),
                '[[:space:]]+',
                ' ',
                'g'
            )
        ),
        ''
    )
{% endmacro %}
