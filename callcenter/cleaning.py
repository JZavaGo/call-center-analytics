from pathlib import Path

import numpy as np
import pandas as pd

QUEUE_NAMES = {"billing": "Billing", "tech support": "Tech Support", "sales": "Sales"}
STATUSES = {"answered", "abandoned"}
FCR_VALUES = {"y": 1, "yes": 1, "1": 1, "true": 1, "n": 0, "no": 0, "0": 0, "false": 0}
DURATION_COLS = ["wait_sec", "talk_sec", "hold_sec", "wrap_sec"]
MAX_HANDLE_SEC = 3 * 60 * 60


def load_raw(data_dir):
    data_dir = Path(data_dir)
    agents = pd.read_csv(data_dir / "agents.csv", dtype=str)
    calls = pd.read_csv(data_dir / "calls.csv", dtype=str)
    return agents, calls


def normalize(series):
    return series.fillna("").astype(str).str.strip().str.lower()


def clean_agents(raw):
    agents = raw.copy()
    agents["agent_id"] = agents["agent_id"].str.strip().str.upper()
    agents["agent_name"] = agents["agent_name"].str.strip()
    agents["team"] = agents["team"].str.strip()
    agents["hire_date"] = pd.to_datetime(agents["hire_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    return agents.drop_duplicates("agent_id").reset_index(drop=True)


def clean_calls(raw, agent_ids):
    calls = raw.copy()
    report = {"raw_rows": len(calls)}

    calls["call_id"] = calls["call_id"].str.strip()
    calls = calls.drop_duplicates("call_id")
    report["duplicates"] = report["raw_rows"] - len(calls)

    calls["call_start"] = pd.to_datetime(calls["call_start"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    calls["queue"] = normalize(calls["queue"]).map(QUEUE_NAMES)
    calls["status"] = normalize(calls["status"])
    calls["agent_id"] = normalize(calls["agent_id"]).str.upper()
    calls["fcr"] = normalize(calls["fcr"]).map(FCR_VALUES)
    for col in DURATION_COLS:
        calls[col] = pd.to_numeric(calls[col], errors="coerce")

    csat = pd.to_numeric(calls["csat"], errors="coerce")
    out_of_range = csat.notna() & ~csat.between(1, 5)
    calls["csat"] = csat.mask(out_of_range)

    answered = calls["status"] == "answered"
    handle = calls["talk_sec"] + calls["hold_sec"] + calls["wrap_sec"]
    checks = {
        "invalid_timestamp": calls["call_start"].isna(),
        "unknown_queue": calls["queue"].isna(),
        "invalid_status": ~calls["status"].isin(STATUSES),
        "unknown_agent": answered & ~calls["agent_id"].isin(agent_ids),
        "bad_duration": calls[DURATION_COLS].isna().any(axis=1)
        | (calls[DURATION_COLS] < 0).any(axis=1)
        | (answered & (handle > MAX_HANDLE_SEC)),
    }

    rejected = pd.Series(False, index=calls.index)
    for reason, mask in checks.items():
        report[reason] = int((mask & ~rejected).sum())
        rejected |= mask
    calls = calls[~rejected].copy()

    abandoned = calls["status"] == "abandoned"
    calls.loc[abandoned, "agent_id"] = None
    calls.loc[abandoned, ["fcr", "csat"]] = np.nan
    calls.loc[abandoned, ["talk_sec", "hold_sec", "wrap_sec"]] = 0

    report["csat_out_of_range"] = int(out_of_range.loc[calls.index].sum())
    report["clean_rows"] = len(calls)

    calls = calls.astype({col: "int64" for col in DURATION_COLS})
    calls = calls.astype({"fcr": "Int64", "csat": "Int64"})
    return calls.sort_values("call_start").reset_index(drop=True), report
