select first_row.member_id
from {{ ref('dim_member') }} as first_row
inner join {{ ref('dim_member') }} as second_row
    on first_row.member_id = second_row.member_id
    and first_row.valid_from < second_row.valid_from
    and (first_row.valid_to is null or first_row.valid_to > second_row.valid_from)
