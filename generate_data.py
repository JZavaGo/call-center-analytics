import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

FIRST_NAMES = [
    "Carlos", "María", "José", "Ana", "Luis", "Daniela", "Kevin", "Gabriela",
    "Fernando", "Sofía", "Andrea", "Javier", "Valeria", "Ricardo", "Paola",
    "Diego", "Karla", "Óscar", "Melissa", "Erick",
]
LAST_NAMES = [
    "Mejía", "Hernández", "López", "Martínez", "Castro", "Reyes", "Flores",
    "Rodríguez", "Pineda", "Zelaya", "Aguilar", "Cruz", "Paz", "Romero",
]
TEAMS = ["Team A", "Team B", "Team C"]
QUEUES = ["Billing", "Tech Support", "Sales"]
QUEUE_WEIGHTS = [0.35, 0.40, 0.25]
TALK_MEAN = {"Billing": 260, "Tech Support": 430, "Sales": 330}
OPEN_HOUR, CLOSE_HOUR = 7, 19
HOUR_WEIGHTS = np.array([3, 6, 9, 10, 9, 6, 7, 9, 8, 6, 4, 3], dtype=float)


def make_agents(rng, count):
    names = set()
    while len(names) < count:
        names.add(f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}")

    rows = []
    for i, name in enumerate(sorted(names), start=1):
        hired = date(2022, 1, 1) + timedelta(days=int(rng.integers(0, 1000)))
        rows.append({
            "agent_id": f"AG{i:03d}",
            "agent_name": name,
            "team": TEAMS[(i - 1) % len(TEAMS)],
            "hire_date": hired.isoformat(),
        })
    return pd.DataFrame(rows)


def make_calls(rng, agents, start, days):
    skill = dict(zip(agents["agent_id"], rng.normal(1.0, 0.12, len(agents)).clip(0.7, 1.3)))
    hour_p = HOUR_WEIGHTS / HOUR_WEIGHTS.sum()

    frames = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        volume = rng.poisson(380 if day.weekday() < 5 else 160)
        hours = rng.choice(np.arange(OPEN_HOUR, CLOSE_HOUR), size=volume, p=hour_p)
        seconds = rng.integers(0, 3600, size=volume)
        frames.append(pd.DataFrame({
            "call_start": pd.Timestamp(day)
            + pd.to_timedelta(hours, unit="h")
            + pd.to_timedelta(seconds, unit="s"),
            "load": HOUR_WEIGHTS[hours - OPEN_HOUR] / HOUR_WEIGHTS.max(),
            "staffing": rng.uniform(0.7, 1.7),
        }))

    calls = pd.concat(frames, ignore_index=True).sort_values("call_start", ignore_index=True)
    n = len(calls)

    queue = rng.choice(QUEUES, size=n, p=QUEUE_WEIGHTS)
    wait = rng.exponential((5 + 22 * calls["load"].to_numpy() ** 3) * calls["staffing"].to_numpy())
    patience = rng.exponential(300, size=n)
    abandoned = wait > patience
    wait = np.where(abandoned, patience, wait).round().astype(int)

    agent_ids = rng.choice(agents["agent_id"].to_numpy(), size=n)
    factor = np.array([skill[a] for a in agent_ids])
    talk_mean = np.array([TALK_MEAN[q] for q in queue])

    talk = rng.lognormal(np.log(talk_mean * (2 - factor)), 0.45).round().astype(int)
    hold = np.where(rng.random(n) < 0.35, rng.exponential(45, n), 0).round().astype(int)
    wrap = (rng.normal(35, 10, n).clip(8, None) * (2 - factor)).round().astype(int)
    fcr = rng.random(n) < (0.70 * factor).clip(0, 0.95)

    score = rng.normal(3.2 + 1.0 * fcr + 2.0 * (factor - 1) - wait / 150, 0.8)
    csat = pd.array(score.round().clip(1, 5).astype(int), dtype="Int64")
    csat[rng.random(n) > 0.3] = pd.NA

    fcr_text = np.where(fcr, "Y", "N").astype(object)
    variants = rng.random(n) < 0.1
    fcr_text[variants & fcr] = rng.choice(["yes", "1", "Yes"], size=(variants & fcr).sum())
    fcr_text[variants & ~fcr] = rng.choice(["no", "0", "No"], size=(variants & ~fcr).sum())

    out = pd.DataFrame({
        "call_id": [f"C{i:06d}" for i in range(1, n + 1)],
        "call_start": calls["call_start"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "queue": queue,
        "status": np.where(abandoned, "abandoned", "answered"),
        "agent_id": agent_ids.astype(object),
        "wait_sec": wait,
        "talk_sec": talk,
        "hold_sec": hold,
        "wrap_sec": wrap,
        "fcr": fcr_text,
        "csat": csat,
    })
    out.loc[abandoned, ["talk_sec", "hold_sec", "wrap_sec"]] = 0
    out.loc[abandoned, ["agent_id", "fcr"]] = None
    out.loc[abandoned, "csat"] = pd.NA
    return out


def add_noise(rng, calls):
    calls = calls.astype({"queue": object, "status": object, "call_start": object, "agent_id": object})
    n = len(calls)
    answered = calls.index[calls["status"] == "answered"].to_numpy()
    surveyed = calls.index[calls["csat"].notna()].to_numpy()

    idx = rng.choice(n, size=n // 30, replace=False)
    calls.loc[idx, "queue"] = calls.loc[idx, "queue"].str.lower() + " "

    idx = rng.choice(n, size=n // 40, replace=False)
    calls.loc[idx, "status"] = " " + calls.loc[idx, "status"].str.upper()

    idx = rng.choice(answered, size=8, replace=False)
    calls.loc[idx[:4], "talk_sec"] = -calls.loc[idx[:4], "talk_sec"]
    calls.loc[idx[4:], "talk_sec"] = 99999

    idx = rng.choice(surveyed, size=12, replace=False)
    calls.loc[idx, "csat"] = rng.choice([0, 6, 9], size=12)

    calls.loc[rng.choice(answered, size=5, replace=False), "agent_id"] = "AG099"
    calls.loc[rng.choice(n, size=4, replace=False), "queue"] = ""
    calls.loc[rng.choice(n, size=3, replace=False), "call_start"] = "not recorded"
    calls.loc[rng.choice(n, size=2, replace=False), "status"] = "transferred"

    dupes = calls.iloc[rng.choice(n, size=n // 100, replace=False)]
    calls = pd.concat([calls, dupes])
    return calls.iloc[rng.permutation(len(calls))].reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Generate sample call center data.")
    parser.add_argument("--days", type=int, default=31)
    parser.add_argument("--start", default="2026-10-01", help="first day, YYYY-MM-DD")
    parser.add_argument("--agents", type=int, default=18)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", default="data/raw")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    agents = make_agents(rng, args.agents)
    calls = make_calls(rng, agents, date.fromisoformat(args.start), args.days)
    calls = add_noise(rng, calls)

    agents.to_csv(out_dir / "agents.csv", index=False)
    calls.to_csv(out_dir / "calls.csv", index=False)
    print(f"Wrote {len(agents)} agents and {len(calls)} call records to {out_dir}/")


if __name__ == "__main__":
    main()
