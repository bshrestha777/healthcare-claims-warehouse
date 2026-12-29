"""Command line entry point: `claims generate`, `load`, `run` and `snowflake`."""

import argparse
import os
import subprocess
from datetime import date
from pathlib import Path

from claims_pipeline.generate import generate
from claims_pipeline.load import load

DBT_DIR = Path(__file__).resolve().parents[2] / "dbt"


def build(database: Path, full_refresh: bool = False, target: str = "dev") -> None:
    """Run every dbt model and test. The database path applies to the local target only."""
    command = ["dbt", "build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    command += ["--target", target]
    if full_refresh:
        command.append("--full-refresh")
    env = os.environ | {"CLAIMS_DB_PATH": str(database.resolve())}
    subprocess.run(command, check=True, env=env)


def main() -> None:
    parser = argparse.ArgumentParser(prog="claims", description=__doc__)
    parser.add_argument("command", choices=["generate", "load", "run", "snowflake"])
    parser.add_argument("--source", type=Path, default=Path("data/landing"))
    parser.add_argument("--database", type=Path, default=Path("data/claims.duckdb"))
    parser.add_argument("--through", type=date.fromisoformat, help="ignore later batches")
    parser.add_argument("--full-refresh", action="store_true")
    args = parser.parse_args()

    if args.command == "generate":
        generate(args.source)
        print(f"Wrote extracts to {args.source}")
        return
    if args.command == "snowflake":
        # Imported here because the Snowflake packages are optional.
        from claims_pipeline.snowflake_load import load_snowflake

        print(f"Uploaded {load_snowflake(args.source)} files and copied new rows")
        build(args.database, args.full_refresh, target="snowflake")
        return
    loaded = load(args.source, args.database, args.through)
    print(f"Loaded {sum(loaded.values())} rows from {len(loaded)} files")
    if args.command == "run":
        build(args.database, args.full_refresh)


if __name__ == "__main__":
    main()
