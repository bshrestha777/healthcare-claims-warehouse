select
    claim_id,
    try_cast(claim_version as integer) as claim_version,
    nullif(member_id, '') as member_id,
    nullif(provider_id, '') as provider_id,
    procedure_code,
    try_cast(service_date as date) as service_date,
    upper(claim_status) as claim_status,
    try_cast(billed_amount as decimal(12, 2)) as billed_amount,
    try_cast(allowed_amount as decimal(12, 2)) as allowed_amount,
    try_cast(paid_amount as decimal(12, 2)) as paid_amount,
    _source_file as source_file,
    _batch_date as batch_date,
    _loaded_at as loaded_at
from {{ source('raw', 'claims') }}
