-- Load new files from the stage. COPY INTO skips files it has already loaded.

copy into claims.raw.members
from (
    select
        $1, $2, $3, $4, $5,
        metadata$filename,
        to_date(regexp_substr(metadata$filename, 'batch_date=([0-9-]+)', 1, 1, 'e', 1)),
        metadata$start_scan_time::timestamp_ntz
    from @claims.raw.landing
)
pattern = '.*members[.]csv';

copy into claims.raw.providers
from (
    select
        $1, $2, $3,
        metadata$filename,
        to_date(regexp_substr(metadata$filename, 'batch_date=([0-9-]+)', 1, 1, 'e', 1)),
        metadata$start_scan_time::timestamp_ntz
    from @claims.raw.landing
)
pattern = '.*providers[.]csv';

copy into claims.raw.claims
from (
    select
        $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
        metadata$filename,
        to_date(regexp_substr(metadata$filename, 'batch_date=([0-9-]+)', 1, 1, 'e', 1)),
        metadata$start_scan_time::timestamp_ntz
    from @claims.raw.landing
)
pattern = '.*claims[.]csv';
