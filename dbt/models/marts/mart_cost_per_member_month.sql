-- Paid amount per member per month (PMPM), a standard measure of health plan cost.
with paid as (
    select
        member_id,
        cast(date_trunc('month', service_date) as date) as coverage_month,
        sum(paid_amount) as paid_amount
    from {{ ref('fct_claims') }}
    group by 1, 2
)

select
    member_months.coverage_month,
    member_months.plan_type,
    count(*) as member_months,
    coalesce(sum(paid.paid_amount), 0) as paid_amount,
    round(coalesce(sum(paid.paid_amount), 0) / count(*), 2) as paid_pmpm
from {{ ref('int_member_months') }} as member_months
left join paid
    on member_months.member_id = paid.member_id
    and member_months.coverage_month = paid.coverage_month
group by 1, 2
