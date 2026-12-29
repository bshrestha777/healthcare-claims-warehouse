select
    providers.specialty,
    count(*) as claims,
    sum(case when claims.claim_status = 'DENIED' then 1 else 0 end) as denied_claims,
    round(
        100.0 * sum(case when claims.claim_status = 'DENIED' then 1 else 0 end) / count(*), 1
    ) as denial_rate_pct
from {{ ref('fct_claims') }} as claims
inner join {{ ref('dim_provider') }} as providers
    on claims.provider_id = providers.provider_id
group by 1
