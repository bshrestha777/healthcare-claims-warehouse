select
    claim_id,
    claim_version,
    rejection_reason,
    source_file,
    batch_date,
    loaded_at
from {{ ref('int_claims_checked') }}
where row_outcome = 'rejected'
