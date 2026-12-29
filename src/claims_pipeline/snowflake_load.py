"""Upload extract files to a Snowflake stage and copy them into the raw tables."""

import os
from pathlib import Path

from claims_pipeline.load import TABLES

COPY_SCRIPT = Path(__file__).resolve().parents[2] / "snowflake" / "copy_raw.sql"
SETTINGS = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PRIVATE_KEY_PATH"]


def copy_statements() -> list[str]:
    lines = COPY_SCRIPT.read_text(encoding="utf-8").splitlines()
    script = "\n".join(line for line in lines if not line.startswith("--"))
    return [statement.strip() for statement in script.split(";") if statement.strip()]


def connect():
    import snowflake.connector

    missing = [name for name in SETTINGS if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"Set these environment variables first: {', '.join(missing)}")
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        role="CLAIMS_TRANSFORMER",
        warehouse="CLAIMS_WH",
        database="CLAIMS",
        schema="RAW",
    )


def load_snowflake(source: Path, connection=None) -> int:
    """Upload every extract, then load the ones COPY INTO has not seen before."""
    files = [p for p in sorted(source.glob("batch_date=*/*.csv")) if p.stem in TABLES]
    if not files:
        raise SystemExit(f"No extract files in {source}. Run `claims generate` first.")
    connection = connection or connect()
    try:
        cursor = connection.cursor()
        for path in files:
            cursor.execute(
                f"put 'file://{path.resolve().as_posix()}' "
                f"@claims.raw.landing/{path.parent.name}/ auto_compress = false overwrite = false"
            )
        for statement in copy_statements():
            cursor.execute(statement)
    finally:
        connection.close()
    return len(files)
