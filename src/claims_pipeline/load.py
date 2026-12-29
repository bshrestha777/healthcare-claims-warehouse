"""Load extract files into raw tables so that rerunning a load never duplicates rows."""

import hashlib
from datetime import date, datetime
from pathlib import Path

import duckdb

from claims_pipeline.generate import CLAIM_COLUMNS, MEMBER_COLUMNS, PROVIDER_COLUMNS

TABLES = {"members": MEMBER_COLUMNS, "providers": PROVIDER_COLUMNS, "claims": CLAIM_COLUMNS}


class SchemaError(ValueError):
    """A file's columns differ from the agreed layout."""


def _prepare(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("create schema if not exists raw")
    for table, columns in TABLES.items():
        fields = ", ".join(f"{column} varchar" for column in columns)
        con.execute(
            f"create table if not exists raw.{table} "
            f"({fields}, _source_file varchar, _batch_date date, _loaded_at timestamp)"
        )
    con.execute(
        "create table if not exists raw._load_log "
        "(source_file varchar primary key, sha256 varchar, row_count bigint, loaded_at timestamp)"
    )


def load(source: Path, database: Path, through: date | None = None) -> dict[str, int]:
    """Load new or changed files and return the number of rows loaded from each one.

    Every value lands as text. Typing and validation happen in dbt, so a bad value ends up in
    the quarantine table instead of stopping the load.
    """
    database.parent.mkdir(parents=True, exist_ok=True)
    loaded: dict[str, int] = {}
    with duckdb.connect(str(database)) as con:
        _prepare(con)
        for path in sorted(source.glob("batch_date=*/*.csv")):
            batch_date = date.fromisoformat(path.parent.name.removeprefix("batch_date="))
            if path.stem not in TABLES or (through and batch_date > through):
                continue
            name = path.relative_to(source).as_posix()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            previous = con.execute(
                "select sha256 from raw._load_log where source_file = ?", [name]
            ).fetchone()
            if previous == (digest,):
                continue

            columns = TABLES[path.stem]
            with path.open(encoding="utf-8") as handle:
                header = handle.readline().strip().split(",")
            if header != columns:
                raise SchemaError(f"{name}: expected columns {columns}, found {header}")

            now = datetime.now()
            con.begin()
            try:
                con.execute(f"delete from raw.{path.stem} where _source_file = ?", [name])
                con.execute(
                    f"insert into raw.{path.stem} "
                    "select *, ?, ?, ? from read_csv("
                    "?, header = true, all_varchar = true, hive_partitioning = false)",
                    [name, batch_date, now, str(path)],
                )
                rows = con.execute(
                    f"select count(*) from raw.{path.stem} where _source_file = ?", [name]
                ).fetchone()[0]
                con.execute(
                    "insert or replace into raw._load_log values (?, ?, ?, ?)",
                    [name, digest, rows, now],
                )
                con.commit()
            except Exception:
                con.rollback()
                raise
            loaded[name] = rows
    return loaded
