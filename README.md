# Healthcare Claims Warehouse

A data pipeline that turns messy monthly claim files into tested, analysis-ready tables, built with Python, SQL and dbt. It handles late corrections, bad rows and changing member details, and proves that no claim is lost along the way.

[![CI](https://github.com/bshrestha777/healthcare-claims-warehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/bshrestha777/healthcare-claims-warehouse/actions/workflows/ci.yml)

It runs on Snowflake, or on a laptop with DuckDB so you can try it without a cloud account. All data is synthetic.

```mermaid
flowchart LR
    A[Monthly CSV files] -->|Python loader| B[(Raw tables)]
    B --> C[Staging: set types]
    C --> D{Validate}
    D -->|valid| E[fct_claims]
    D -->|invalid| F[quarantine_claims]
    C --> G[dim_member, dim_provider]
    E --> H[Cost and denial marts]
    G --> H
```

## Run it

You need Python 3.11 or later and `make`.

```bash
git clone https://github.com/bshrestha777/healthcare-claims-warehouse
cd healthcare-claims-warehouse
python -m venv .venv && source .venv/bin/activate
make install
make demo    # create the data, load it, build and test every model
make test    # Python tests, including the incremental check
```

## What the demo produces

Six monthly batches contain 6,247 raw claim rows. Each one gets exactly one outcome:

| Outcome | Rows | Meaning |
| --- | ---: | --- |
| Current | 5,886 | Latest valid version of a claim |
| Superseded | 247 | Exact duplicate, or replaced by a later correction |
| Rejected | 114 | Failed a check and kept in `quarantine_claims` with the reason |

The final tables answer two business questions:

- **`mart_cost_per_member_month`**: how much does each plan cost per member per month (PMPM)?
- **`mart_denials_by_specialty`**: which provider specialties have the most denied claims?

![Line chart of paid amount per member per month for the HMO, PPO and HDHP plans, January to June 2026](docs/cost_per_member.png)

The data is random, so the movements carry no real-world meaning. The chart shows what the mart delivers.

## Data model

```mermaid
erDiagram
    dim_member ||--o{ fct_claims : "member_id, valid period"
    dim_provider ||--o{ fct_claims : "provider_id"
    dim_member {
        string member_key PK
        string member_id
        string plan_type
        date valid_from
        date valid_to
    }
    fct_claims {
        string claim_id PK
        int claim_version
        string member_id FK
        string provider_id FK
        date service_date
        string claim_status
        decimal paid_amount
    }
    dim_provider {
        string provider_id PK
        string specialty
        string state
    }
    quarantine_claims {
        string claim_id
        string rejection_reason
        string source_file
    }
```

`dim_member` has one row for each period in which a member's details stayed the same. `quarantine_claims` stands alone because its rows failed a check.

## Problems it solves

| Problem in the source files | How it is handled |
| --- | --- |
| The same file is delivered or loaded twice | The loader stores a hash of each file and skips unchanged ones |
| A claim is corrected months later | Incremental loads filter on load time, not service date, and replace the old version |
| A correction is itself broken | Validation runs before versions are ranked, so the last valid version stays |
| Bad dates, missing members, negative amounts | Rows go to a quarantine table with a reason instead of stopping the run |
| A member changes plan or state | `dim_member` keeps full history (SCD type 2), and costs use the plan held at month end |
| A supplier changes the file layout | The load stops with an error that names the file and columns |

## How it is tested

- **Nothing is lost:** raw rows must equal current, superseded and rejected rows added together.
- **Totals agree:** the cost mart must contain every paid dollar in the fact table.
- **Incremental equals full rebuild:** a test loads the batches month by month, rebuilds from scratch, and compares the results.
- **Rules are unit tested:** dbt unit tests cover valid and broken corrections.
- **Every push is checked:** GitHub Actions runs linting, all tests and the full pipeline.

## Project layout

| Path | Contents |
| --- | --- |
| `src/claims_pipeline/` | Data generator, loader and command line tool |
| `dbt/models/` | Staging, intermediate and mart models |
| `dbt/tests/` | Reconciliation and history tests |
| `tests/` | Python and end-to-end tests |
| `docs/` | Results chart and the script that draws it |
| `snowflake/` | Setup guide, objects and load script for Snowflake |

## Running on Snowflake

The same models can target Snowflake. `claims snowflake` uploads the files to a Snowflake stage, loads them with `COPY INTO`, and runs dbt there. See the [setup guide](snowflake/README.md).

A live run on an X-Small warehouse passed all 31 dbt steps, tests included, in 12 seconds. It produced the same 5,886 current, 247 superseded and 114 rejected rows as DuckDB. GitHub Actions tests the DuckDB path; the Snowflake path is run by hand.

## Limits and next steps

- If a file is sent again with claims removed, run `claims run --full-refresh` so the fact table drops them too.
- [ ] Schedule the monthly run with Airflow
- [ ] Load from S3 through a storage integration, created with Terraform

## Author

Badal Shrestha, Data Engineer | [LinkedIn](https://www.linkedin.com/in/badal-shrestha-bb6a72221)
