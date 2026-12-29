-- Snowflake objects for running this project on a real account.
-- Run once in a worksheet as ACCOUNTADMIN, then follow snowflake/README.md.

create role if not exists claims_transformer;
create warehouse if not exists claims_wh
    warehouse_size = 'XSMALL' auto_suspend = 60 auto_resume = true initially_suspended = true;
create database if not exists claims;
create schema if not exists claims.raw;

create file format if not exists claims.raw.csv_extract
    type = csv skip_header = 1 field_optionally_enclosed_by = '"' empty_field_as_null = false;

-- Files are uploaded straight to this Snowflake-managed stage, so no AWS account is needed.
create stage if not exists claims.raw.landing
    file_format = (format_name = 'claims.raw.csv_extract');

create table if not exists claims.raw.members (
    member_id varchar, plan_type varchar, state varchar, enrollment_date varchar,
    termination_date varchar, _source_file varchar, _batch_date date, _loaded_at timestamp_ntz
);

create table if not exists claims.raw.providers (
    provider_id varchar, specialty varchar, state varchar,
    _source_file varchar, _batch_date date, _loaded_at timestamp_ntz
);

create table if not exists claims.raw.claims (
    claim_id varchar, claim_version varchar, member_id varchar, provider_id varchar,
    procedure_code varchar, service_date varchar, claim_status varchar, billed_amount varchar,
    allowed_amount varchar, paid_amount varchar,
    _source_file varchar, _batch_date date, _loaded_at timestamp_ntz
);

grant usage on warehouse claims_wh to role claims_transformer;
grant usage, create schema on database claims to role claims_transformer;
grant usage on schema claims.raw to role claims_transformer;
grant read, write on stage claims.raw.landing to role claims_transformer;
grant usage on file format claims.raw.csv_extract to role claims_transformer;
grant select, insert on all tables in schema claims.raw to role claims_transformer;

-- The quotes keep usernames with dots or lowercase letters intact.
set my_user = (select '"' || current_user() || '"');
grant role claims_transformer to user identifier($my_user);
