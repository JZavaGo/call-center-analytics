import pandas as pd
import pytest

from callcenter import database


@pytest.fixture
def conn():
    agents = pd.DataFrame({
        "agent_id": ["AG001", "AG002"],
        "agent_name": ["Ana López", "Luis Cruz"],
        "team": ["Team A", "Team A"],
        "hire_date": ["2024-01-15", "2024-03-01"],
    })
    calls = pd.DataFrame({
        "call_id": ["C1", "C2", "C3", "C4", "C5"],
        "call_start": pd.to_datetime([
            "2026-10-01 08:00:00", "2026-10-01 08:30:00", "2026-10-01 09:15:00",
            "2026-10-02 08:10:00", "2026-10-02 09:40:00",
        ]),
        "queue": ["Billing", "Billing", "Sales", "Sales", "Billing"],
        "status": ["answered", "answered", "answered", "abandoned", "answered"],
        "agent_id": ["AG001", "AG001", "AG002", None, "AG002"],
        "wait_sec": [10, 30, 15, 60, 20],
        "talk_sec": [300, 200, 400, 0, 100],
        "hold_sec": [0, 60, 0, 0, 0],
        "wrap_sec": [20, 20, 40, 0, 20],
        "fcr": pd.array([1, 0, 1, None, 1], dtype="Int64"),
        "csat": pd.array([5, 3, 4, None, None], dtype="Int64"),
    })
    connection = database.connect()
    database.create_schema(connection)
    database.load(connection, agents, calls)
    yield connection
    connection.close()


def test_summary(conn):
    s = database.run_query(conn, "summary", threshold=20).iloc[0]
    assert s["offered"] == 5
    assert s["answered"] == 4
    assert s["abandon_rate"] == pytest.approx(0.2)
    assert s["service_level"] == pytest.approx(0.6)
    assert s["asa_sec"] == pytest.approx(18.8)
    assert s["aht_sec"] == pytest.approx(290.0)
    assert s["fcr_rate"] == pytest.approx(0.75)
    assert s["csat_avg"] == pytest.approx(4.0)
    assert s["csat_top2"] == pytest.approx(2 / 3, abs=1e-4)


def test_threshold_changes_service_level(conn):
    strict = database.run_query(conn, "summary", threshold=10).iloc[0]
    loose = database.run_query(conn, "summary", threshold=60).iloc[0]
    assert strict["service_level"] == pytest.approx(0.2)
    assert loose["service_level"] == pytest.approx(0.8)


def test_daily_rows(conn):
    daily = database.run_query(conn, "daily")
    assert list(daily["day"]) == ["2026-10-01", "2026-10-02"]
    assert list(daily["weekday"]) == ["Thu", "Fri"]
    assert list(daily["offered"]) == [3, 2]
    assert daily.loc[1, "offered_7d_avg"] == pytest.approx(2.5)


def test_agent_ranking(conn):
    agents = database.run_query(conn, "agents").set_index("agent_id")
    assert agents.loc["AG001", "calls"] == 2
    assert agents.loc["AG002", "calls"] == 2
    assert agents.loc["AG001", "aht_sec"] == pytest.approx(300.0)
    assert agents.loc["AG002", "aht_sec"] == pytest.approx(280.0)
    assert agents.loc["AG001", "aht_vs_team"] == pytest.approx(10.0)


def test_rejects_invalid_status(conn):
    with pytest.raises(Exception):
        conn.execute(
            "INSERT INTO calls (call_id, call_start, queue, status, wait_sec) "
            "VALUES ('X1', '2026-10-01 10:00:00', 'Billing', 'transferred', 5)"
        )
