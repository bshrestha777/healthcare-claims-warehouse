select
    member_id,
    plan_type,
    state,
    try_cast(enrollment_date as date) as enrollment_date,
    try_cast(nullif(termination_date, '') as date) as termination_date,
    _batch_date as batch_date
from {{ source('raw', 'members') }}
