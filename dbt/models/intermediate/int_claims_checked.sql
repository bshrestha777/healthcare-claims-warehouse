-- Give every raw claim row one outcome, so that no row disappears without a reason.
with checked as (
    select
        *,
        case
            when claim_id is null or claim_version is null then 'missing_claim_key'
            when member_id is null then 'missing_member'
            when provider_id is null then 'missing_provider'
            when service_date is null then 'invalid_service_date'
            when service_date > batch_date then 'future_service_date'
            when billed_amount is null or allowed_amount is null or paid_amount is null
                then 'invalid_amount'
            when billed_amount < 0 or allowed_amount < 0 or paid_amount < 0 then 'negative_amount'
            when paid_amount > allowed_amount then 'paid_over_allowed'
        end as rejection_reason
    from {{ ref('stg_claims') }}
),

ranked as (
    -- Rejected rows are ranked separately, so a broken correction never replaces a good claim.
    select
        *,
        row_number() over (
            partition by claim_id, case when rejection_reason is null then 1 else 0 end
            order by claim_version desc, batch_date desc, loaded_at desc
        ) as version_rank
    from checked
)

select
    *,
    case
        when rejection_reason is not null then 'rejected'
        when version_rank = 1 then 'current'
        else 'superseded'
    end as row_outcome
from ranked
