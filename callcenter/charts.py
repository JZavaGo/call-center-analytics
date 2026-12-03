from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

BLUE = "#257de0"
INK = "#191919"
MUTED = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

plt.rcParams.update({
    "font.size": 10,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": MUTED,
    "axes.titlecolor": INK,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "figure.dpi": 120,
})


def daily_volume(daily, path):
    fig, ax = plt.subplots(figsize=(10, 4))
    days = daily["day"].str[5:]
    ax.bar(days, daily["offered"], color=BLUE, width=0.6)
    ax.set_title("Calls offered per day")
    ax.set_ylabel("Calls")
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", rotation=90)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def hourly_profile(hourly, path, sl_target=0.80):
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    hours = hourly["hour"]

    top.bar(hours, hourly["avg_offered"], color=BLUE, width=0.6)
    top.set_title("Average calls offered by hour")
    top.set_ylabel("Calls")
    top.grid(axis="x", visible=False)

    bottom.plot(hours, hourly["service_level"], color=BLUE, linewidth=2, marker="o", markersize=6)
    bottom.axhline(sl_target, color=MUTED, linewidth=1, linestyle="--")
    bottom.text(hours.max() + 0.4, sl_target - 0.08, f"Target {sl_target:.0%}", color=MUTED, ha="right")
    bottom.set_title("Service level by hour")
    bottom.set_ylabel("Answered in threshold")
    bottom.set_xlabel("Hour of day")
    bottom.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    bottom.set_ylim(0, 1)
    bottom.set_xticks(hours)
    bottom.grid(axis="x", visible=False)

    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def agent_scatter(agents, path):
    agents = agents.dropna(subset=["aht_sec", "csat_avg"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(agents["aht_sec"], agents["csat_avg"], s=60, color=BLUE,
               edgecolors="white", linewidths=1.5)

    best = agents.loc[agents["csat_avg"].idxmax()]
    worst = agents.loc[agents["csat_avg"].idxmin()]
    for row, side in [(best, 1), (worst, -1)]:
        ax.annotate(f"{row['agent_name']} ({row['csat_avg']:.2f})", (row["aht_sec"], row["csat_avg"]),
                    xytext=(8 * side, 0), textcoords="offset points", va="center",
                    ha="left" if side > 0 else "right", color=MUTED, fontsize=9)

    ax.set_title("Agents: handle time vs. customer satisfaction")
    ax.set_xlabel("Average handle time (sec)")
    ax.set_ylabel("Average CSAT (1-5)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def save_all(kpis, out_dir, sl_target=0.80):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    daily_volume(kpis["daily"], out_dir / "daily_volume.png")
    hourly_profile(kpis["hourly"], out_dir / "hourly_profile.png", sl_target)
    agent_scatter(kpis["agents"], out_dir / "agent_scatter.png")
    return out_dir
