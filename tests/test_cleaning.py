import pandas as pd
import pytest

from callcenter.cleaning import clean_agents, clean_calls

AGENTS = {"AG001", "AG002"}


def make_raw(rows):
    columns = ["call_id", "call_start", "queue", "status", "agent_id",
               "wait_sec", "talk_sec", "hold_sec", "wrap_sec", "fcr", "csat"]
    return pd.DataFrame(rows, columns=columns, dtype=str)


@pytest.fixture
def raw_calls():
    return make_raw([
        ["C1", "2026-10-01 08:00:00", "Billing", "answered", "AG001", "10", "300", "0", "30", "Y", "5"],
        ["C1", "2026-10-01 08:00:00", "Billing", "answered", "AG001", "10", "300", "0", "30", "Y", "5"],
        ["C2", "2026-10-01 08:05:00", " tech support ", " ANSWERED", "ag002", "25", "400", "20", "40", "no", "6"],
        ["C3", "2026-10-01 08:10:00", "Sales", "abandoned", None, "95", "0", "0", "0", None, None],
        ["C4", "not recorded", "Sales", "answered", "AG001", "5", "200", "0", "30", "Y", None],
        ["C5", "2026-10-01 08:20:00", "Returns", "answered", "AG001", "5", "200", "0", "30", "Y", None],
        ["C6", "2026-10-01 08:25:00", "Billing", "transferred", "AG001", "5", "200", "0", "30", "Y", None],
        ["C7", "2026-10-01 08:30:00", "Billing", "answered", "AG099", "5", "200", "0", "30", "Y", None],
        ["C8", "2026-10-01 08:35:00", "Billing", "answered", "AG002", "5", "-200", "0", "30", "Y", None],
        ["C9", "2026-10-01 08:40:00", "Billing", "answered", "AG002", "5", "99999", "0", "30", "Y", None],
    ])


def test_rejection_counts(raw_calls):
    _, report = clean_calls(raw_calls, AGENTS)
    assert report["raw_rows"] == 10
    assert report["duplicates"] == 1
    assert report["invalid_timestamp"] == 1
    assert report["unknown_queue"] == 1
    assert report["invalid_status"] == 1
    assert report["unknown_agent"] == 1
    assert report["bad_duration"] == 2
    assert report["clean_rows"] == 3


def test_values_are_normalized(raw_calls):
    calls, report = clean_calls(raw_calls, AGENTS)
    c2 = calls.set_index("call_id").loc["C2"]
    assert c2["queue"] == "Tech Support"
    assert c2["status"] == "answered"
    assert c2["agent_id"] == "AG002"
    assert c2["fcr"] == 0
    assert pd.isna(c2["csat"])
    assert report["csat_out_of_range"] == 1


def test_abandoned_calls_have_no_handle_time(raw_calls):
    calls, _ = clean_calls(raw_calls, AGENTS)
    c3 = calls.set_index("call_id").loc["C3"]
    assert c3["talk_sec"] == 0 and c3["hold_sec"] == 0 and c3["wrap_sec"] == 0
    assert pd.isna(c3["agent_id"])
    assert pd.isna(c3["fcr"])


def test_clean_agents_drops_duplicate_ids():
    raw = pd.DataFrame({
        "agent_id": [" ag001", "AG001", "AG002"],
        "agent_name": ["Ana López ", "Ana López", "Luis Cruz"],
        "team": ["Team A", "Team A", "Team B"],
        "hire_date": ["2024-01-15", "2024-01-15", "bad date"],
    })
    agents = clean_agents(raw)
    assert list(agents["agent_id"]) == ["AG001", "AG002"]
    assert agents.loc[0, "agent_name"] == "Ana López"
    assert pd.isna(agents.loc[1, "hire_date"])
