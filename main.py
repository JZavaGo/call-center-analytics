import argparse
from pathlib import Path

from callcenter import charts, database
from callcenter.cleaning import clean_agents, clean_calls, load_raw
from callcenter.report import write_excel


def parse_args():
    parser = argparse.ArgumentParser(description="Clean call center data and build a KPI report.")
    parser.add_argument("--data", default="data/raw", help="folder with agents.csv and calls.csv")
    parser.add_argument("--out", default="output", help="folder for the database, report and charts")
    parser.add_argument("--threshold", type=int, default=20, help="service level threshold in seconds")
    parser.add_argument("--sl-target", type=float, default=0.80)
    parser.add_argument("--no-charts", action="store_true")
    return parser.parse_args()


def print_summary(summary, quality):
    s = summary.iloc[0]
    print(f"\nPeriod: {s['first_day']} to {s['last_day']}")
    print(f"Calls offered:   {s['offered']:>8,}")
    print(f"Answered:        {s['answered']:>8,}")
    print(f"Abandon rate:    {s['abandon_rate']:>8.1%}")
    print(f"Service level:   {s['service_level']:>8.1%}")
    print(f"ASA:             {s['asa_sec']:>7.1f}s")
    print(f"AHT:             {s['aht_sec']:>7.1f}s")
    print(f"FCR:             {s['fcr_rate']:>8.1%}")
    print(f"CSAT avg:        {s['csat_avg']:>8.2f}")
    rejected = quality["raw_rows"] - quality["duplicates"] - quality["clean_rows"]
    print(f"\n{quality['duplicates']} duplicates removed, {rejected} rows rejected, "
          f"{quality['clean_rows']:,} rows loaded")


def main():
    args = parse_args()
    out = Path(args.out)

    agents_raw, calls_raw = load_raw(args.data)
    agents = clean_agents(agents_raw)
    calls, quality = clean_calls(calls_raw, set(agents["agent_id"]))

    conn = database.connect(out / "callcenter.db")
    try:
        database.create_schema(conn)
        database.load(conn, agents, calls)
        kpis = database.build_kpis(conn, args.threshold)
    finally:
        conn.close()

    report = write_excel(kpis, quality, out / "call_center_report.xlsx",
                         threshold=args.threshold, sl_target=args.sl_target)
    print_summary(kpis["summary"], quality)
    print(f"Report saved to {report}")

    if not args.no_charts:
        folder = charts.save_all(kpis, out / "charts", args.sl_target)
        print(f"Charts saved to {folder}")


if __name__ == "__main__":
    main()
