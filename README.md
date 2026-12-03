# Call Center Analytics

A data pipeline that takes raw call logs from a contact center, cleans them, loads them into SQLite and builds the KPI report a supervisor or workforce analyst would look at: service level, abandonment, AHT, FCR and CSAT by day, queue, hour and agent.

The sample data is generated (31 days, ~9,800 calls, 18 agents) and includes the kind of problems real exports have: duplicated rows, inconsistent casing, blank queues, impossible durations, CSAT scores outside 1-5 and calls assigned to agents that don't exist.

![Hourly profile](docs/hourly_profile.png)

## How it works

1. `generate_data.py` creates `data/raw/agents.csv` and `data/raw/calls.csv`.
2. `callcenter/cleaning.py` validates and normalizes the data with pandas, and counts every row it drops and why.
3. `callcenter/database.py` loads the clean data into SQLite (`sql/schema.sql`) and runs the KPI queries in `sql/`.
4. `callcenter/report.py` writes a formatted Excel workbook (Summary, Daily, Queues, Agents, Hourly) with conditional formatting and charts.
5. `callcenter/charts.py` saves PNG charts.
6. `vba/CoachingList.bas` is an Excel macro that builds a coaching list from the Agents sheet.

## KPIs

| KPI | Definition |
|---|---|
| Service level | Calls answered within the threshold (default 20 s) / calls offered |
| Abandon rate | Abandoned calls / calls offered |
| ASA | Average wait time of answered calls |
| AHT | Average talk + hold + wrap time of answered calls |
| FCR | Calls resolved on first contact / answered calls with an FCR value |
| CSAT | Average survey score (1-5) and share of surveys scored 4 or 5 |

The SQL uses CTEs, a view for answered calls, a 7-day moving average (`daily.sql`) and window functions to rank agents and compare each one with their team average (`agents.sql`).

## Running it

Requires Python 3.11+.

```bash
pip install -r requirements.txt
python generate_data.py   # optional, sample data is already in data/raw
python main.py
```

```
Period: 2026-10-01 to 2026-10-31
Calls offered:      9,707
Answered:           9,102
Abandon rate:        6.2%
Service level:      66.3%
ASA:                18.0s
AHT:               442.8s
FCR:                68.3%
CSAT avg:            3.66

97 duplicates removed, 22 rows rejected, 9,707 rows loaded
Report saved to output/call_center_report.xlsx
Charts saved to output/charts
```

Options:

```bash
python main.py --threshold 30 --sl-target 0.85   # 85/30 instead of 80/20
python main.py --data path/to/csvs --out reports --no-charts
python generate_data.py --days 60 --agents 25 --seed 1
```

## Findings from the sample data

- Service level was 66% against an 80% target. The misses are concentrated at 9-11 am and 2-3 pm, the two volume peaks, so it looks like a staffing problem rather than an agent problem.
- Tech Support has the longest handle time (about 537 s vs 348 s in Billing), which matters when scheduling.
- Agents with shorter handle times also have higher CSAT. Long calls here don't mean more careful service.

![Agents](docs/agent_scatter.png)

## VBA macro

1. Open `output/call_center_report.xlsx` in Excel and save it as `.xlsm`.
2. Press Alt+F11, then File > Import File and choose `vba/CoachingList.bas`.
3. Run `BuildCoachingList` (Alt+F8).

It highlights agents below 3.5 CSAT or 65% FCR on the Agents sheet and lists them on a new Coaching sheet with the reason.

## Tests

```bash
python -m pytest
```

## Project structure

```
call-center-analytics/
├── callcenter/
│   ├── cleaning.py
│   ├── database.py
│   ├── report.py
│   └── charts.py
├── sql/
│   ├── schema.sql
│   ├── summary.sql
│   ├── daily.sql
│   ├── queues.sql
│   ├── agents.sql
│   └── hourly.sql
├── vba/CoachingList.bas
├── tests/
├── data/raw/
├── generate_data.py
└── main.py
```

## Built with

Python, pandas, SQLite, openpyxl, matplotlib, pytest, Excel VBA.
