-- Raw rows must equal current claims + quarantined rows + superseded rows.
with counts as (
    select
        (select count(*) from {{ source('raw', 'claims') }}) as raw_rows,
        (select count(*) from {{ ref('fct_claims') }}) as current_rows,
        (select count(*) from {{ ref('quarantine_claims') }}) as rejected_rows,
        (
            select count(*) from {{ ref('int_claims_checked') }} where row_outcome = 'superseded'
        ) as superseded_rows
)

select * from counts
where raw_rows <> current_rows + rejected_rows + superseded_rows
