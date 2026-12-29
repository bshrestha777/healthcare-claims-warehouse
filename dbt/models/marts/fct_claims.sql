{{
    config(
        materialized='incremental',
        unique_key='claim_id',
        incremental_strategy='delete+insert'
    )
}}

select
    claim_id,
    claim_version,
    member_id,
    provider_id,
    procedure_code,
    service_date,
    claim_status,
    billed_amount,
    allowed_amount,
    paid_amount,
    batch_date,
    loaded_at
from {{ ref('int_claims_checked') }}
where row_outcome = 'current'
{% if is_incremental() %}
    -- Filter on load time, not service date, so late corrections are picked up.
    and loaded_at >= (select coalesce(max(loaded_at), cast('1900-01-01' as timestamp)) from {{ this }})
{% endif %}
