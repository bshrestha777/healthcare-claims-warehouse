"""Check the statements sent to Snowflake. These tests do not connect to an account."""

from claims_pipeline.generate import MONTHS, generate
from claims_pipeline.load import TABLES
from claims_pipeline.snowflake_load import load_snowflake


class FakeConnection:
    def __init__(self):
        self.statements = []
        self.closed = False

    def cursor(self):
        return self

    def execute(self, statement):
        self.statements.append(statement)

    def close(self):
        self.closed = True


def test_every_file_is_uploaded_before_any_copy(tmp_path):
    generate(tmp_path, members=50, claims_per_month=20)
    connection = FakeConnection()
    count = 3 * len(MONTHS)
    assert load_snowflake(tmp_path, connection) == count

    puts, copies = connection.statements[:count], connection.statements[count:]
    assert all(s.startswith("put 'file://") for s in puts)
    assert "@claims.raw.landing/batch_date=2026-01-31/" in puts[0]
    assert [s.split()[2] for s in copies] == [f"claims.raw.{table}" for table in TABLES]
    assert connection.closed
