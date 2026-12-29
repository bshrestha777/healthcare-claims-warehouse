-- Type 2 history: one row for each period in which a member's details stayed the same.
with compared as (
    select
        *,
        lag(batch_date) over (partition by member_id order by batch_date) as previous_batch,
        lag(plan_type) over (partition by member_id order by batch_date) as previous_plan,
        lag(state) over (partition by member_id order by batch_date) as previous_state,
        lag(termination_date) over (
            partition by member_id order by batch_date
        ) as previous_termination
    from {{ ref('stg_members') }}
),

changes as (
    select
        *,
        case when previous_batch is null then enrollment_date else batch_date end as valid_from
    from compared
    where previous_batch is null
        or plan_type is distinct from previous_plan
        or state is distinct from previous_state
        or termination_date is distinct from previous_termination
)

select
    md5(member_id || '|' || cast(valid_from as varchar)) as member_key,
    member_id,
    plan_type,
    state,
    enrollment_date,
    termination_date,
    valid_from,
    lead(valid_from) over (partition by member_id order by valid_from) as valid_to,
    lead(valid_from) over (partition by member_id order by valid_from) is null as is_current
from changes
