-- One row per member for each month with coverage. The plan is the one held at month end.
with months as (
    select distinct
        cast(date_trunc('month', service_date) as date) as coverage_month,
        last_day(service_date) as month_end
    from {{ ref('fct_claims') }}
)

select
    months.coverage_month,
    members.member_id,
    members.plan_type
from months
inner join {{ ref('dim_member') }} as members
    on months.month_end >= members.valid_from
    and (members.valid_to is null or months.month_end < members.valid_to)
where members.enrollment_date <= months.month_end
    and (members.termination_date is null or members.termination_date >= months.coverage_month)
