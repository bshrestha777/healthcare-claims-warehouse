from datetime import date

import duckdb
import pytest

from claims_pipeline.cli import build
from claims_pipeline.generate import MONTHS, generate, month_end
from claims_pipeline.load import SchemaError, load

FACT = "select * exclude (loaded_at) from marts.fct_claims order by claim_id"


def query(database, sql):
    with duckdb.connect(str(database), read_only=True) as con:
        return con.execute(sql).fetchall()


@pytest.fixture
def landing(tmp_path):
    folder = tmp_path / "landing"
    generate(folder, members=100, claims_per_month=300)
    return folder


def test_generator_is_repeatable(tmp_path):
    for name in ("a", "b"):
        generate(tmp_path / name, members=50, claims_per_month=50)
    for path in (tmp_path / "a").rglob("*.csv"):
        other = tmp_path / "b" / path.relative_to(tmp_path / "a")
        assert path.read_bytes() == other.read_bytes()


def test_loading_twice_adds_nothing(landing, tmp_path):
    database = tmp_path / "claims.duckdb"
    assert len(load(landing, database)) == 3 * len(MONTHS)
    before = query(database, "select count(*) from raw.claims")
    assert load(landing, database) == {}
    assert query(database, "select count(*) from raw.claims") == before


def test_changed_file_replaces_its_own_rows(landing, tmp_path):
    database = tmp_path / "claims.duckdb"
    load(landing, database)
    before = query(database, "select count(*) from raw.claims")[0][0]
    path = landing / "batch_date=2026-01-31" / "claims.csv"
    lines = path.read_text().splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n")
    assert list(load(landing, database)) == ["batch_date=2026-01-31/claims.csv"]
    assert query(database, "select count(*) from raw.claims")[0][0] == before - 1


def test_unexpected_columns_stop_the_load(landing, tmp_path):
    path = landing / "batch_date=2026-01-31" / "claims.csv"
    path.write_text(path.read_text().replace("claim_version", "version", 1))
    with pytest.raises(SchemaError):
        load(landing, tmp_path / "claims.duckdb")


def test_monthly_runs_match_a_full_rebuild(landing, tmp_path):
    """Incremental runs, late corrections included, must equal a rebuild from scratch."""
    database = tmp_path / "claims.duckdb"
    for month in MONTHS:
        load(landing, database, through=month_end(month))
        build(database)
    incremental = query(database, FACT)
    assert any(row[1] == 2 for row in incremental), "expected corrected claims in the data"

    build(database, full_refresh=True)
    assert query(database, FACT) == incremental
    assert max(row[5] for row in incremental) <= date(2026, 6, 30)
