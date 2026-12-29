select
    provider_id,
    specialty,
    state
from {{ ref('stg_providers') }}
