-- The cost mart must contain every dollar in the fact table.
with totals as (
    select
        (select sum(paid_amount) from {{ ref('fct_claims') }}) as claims_paid,
        (select sum(paid_amount) from {{ ref('mart_cost_per_member_month') }}) as mart_paid
)

select * from totals
where claims_paid is distinct from mart_paid
