select
    provider_id,
    specialty,
    state
from {{ source('raw', 'providers') }}
qualify row_number() over (partition by provider_id order by _batch_date desc) = 1
