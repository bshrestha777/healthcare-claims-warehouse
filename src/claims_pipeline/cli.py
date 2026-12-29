"""Command line entry point: `claims generate`, `claims load` and `claims run`."""

import argparse
import os
import subprocess
from datetime import date
from pathlib import Path

from claims_pipeline.generate import generate
from claims_pipeline.load import load

DBT_DIR = Path(__file__).resolve().parents[2] / "dbt"


def build(database: Path, full_refresh: bool = False) -> None:
    """Run every dbt model and test against the local database."""
    command = ["dbt", "build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    if full_refresh:
        command.append("--full-refresh")
    env = os.environ | {"CLAIMS_DB_PATH": str(database.resolve())}
    subprocess.run(command, check=True, env=env)


def main() -> None:
    parser = argparse.ArgumentParser(prog="claims", description=__doc__)
    parser.add_argument("command", choices=["generate", "load", "run"])
    parser.add_argument("--source", type=Path, default=Path("data/landing"))
    parser.add_argument("--database", type=Path, default=Path("data/claims.duckdb"))
    parser.add_argument("--through", type=date.fromisoformat, help="ignore later batches")
    parser.add_argument("--full-refresh", action="store_true")
    args = parser.parse_args()

    if args.command == "generate":
        generate(args.source)
        print(f"Wrote extracts to {args.source}")
        return
    loaded = load(args.source, args.database, args.through)
    print(f"Loaded {sum(loaded.values())} rows from {len(loaded)} files")
    if args.command == "run":
        build(args.database, args.full_refresh)


if __name__ == "__main__":
    main()
