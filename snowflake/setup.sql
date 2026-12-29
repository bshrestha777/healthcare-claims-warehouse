-- Snowflake objects for running this project on a real account.
-- Replace YOUR_BUCKET and the role ARN before running. Load with copy_raw.sql.

create role if not exists claims_transformer;
create warehouse if not exists claims_wh
    warehouse_size = 'XSMALL' auto_suspend = 60 auto_resume = true initially_suspended = true;
create database if not exists claims;
create schema if not exists claims.raw;

create storage integration if not exists claims_s3
    type = external_stage
    storage_provider = 'S3'
    enabled = true
    storage_aws_role_arn = 'arn:aws:iam::YOUR_ACCOUNT_ID:role/YOUR_ROLE'
    storage_allowed_locations = ('s3://YOUR_BUCKET/landing/');

create file format if not exists claims.raw.csv_extract
    type = csv skip_header = 1 field_optionally_enclosed_by = '"' empty_field_as_null = false;

create stage if not exists claims.raw.landing
    url = 's3://YOUR_BUCKET/landing/'
    storage_integration = claims_s3
    file_format = claims.raw.csv_extract;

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
grant select on all tables in schema claims.raw to role claims_transformer;
