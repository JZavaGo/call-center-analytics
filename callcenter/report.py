import pandas as pd
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

LABELS = {
    "first_day": "First Day", "last_day": "Last Day",
    "offered": "Offered", "answered": "Answered", "abandoned": "Abandoned",
    "abandon_rate": "Abandon Rate", "service_level": "Service Level",
    "asa_sec": "ASA (sec)", "aht_sec": "AHT (sec)", "fcr_rate": "FCR Rate",
    "csat_avg": "CSAT Avg", "csat_top2": "CSAT Top-2 Box", "surveys": "Surveys",
    "day": "Date", "weekday": "Weekday", "offered_7d_avg": "Offered (7-day avg)",
    "queue": "Queue", "rank": "Rank", "agent_id": "Agent ID", "agent_name": "Agent",
    "team": "Team", "calls": "Calls", "aht_vs_team": "AHT vs Team (sec)",
    "avg_hold_sec": "Avg Hold (sec)", "hour": "Hour", "avg_offered": "Avg Offered",
}
QUALITY_LABELS = {
    "raw_rows": "Raw rows", "duplicates": "Duplicate rows removed",
    "invalid_timestamp": "Rejected: invalid timestamp", "unknown_queue": "Rejected: unknown queue",
    "invalid_status": "Rejected: invalid status", "unknown_agent": "Rejected: unknown agent",
    "bad_duration": "Rejected: bad duration", "csat_out_of_range": "CSAT out of range (set to blank)",
    "clean_rows": "Clean rows loaded",
}
PERCENT_COLS = {"abandon_rate", "service_level", "fcr_rate", "csat_top2"}
COUNT_COLS = {"offered", "answered", "abandoned", "surveys", "calls"}
DECIMAL_COLS = {"asa_sec", "aht_sec", "aht_vs_team", "avg_hold_sec", "offered_7d_avg", "avg_offered"}

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF")
ALERT_FILL = PatternFill("solid", fgColor="F8CBAD")


def number_format(column):
    if column in PERCENT_COLS:
        return "0.0%"
    if column in DECIMAL_COLS:
        return "0.0"
    if column == "csat_avg":
        return "0.00"
    if column in COUNT_COLS:
        return "#,##0"
    return None


def style_header(ws, row, ncols):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def autofit(ws, min_width=8, max_width=40):
    for col_cells in ws.columns:
        longest = max(len(str(c.value)) if c.value is not None else 0 for c in col_cells)
        width = min(max(longest + 2, min_width), max_width)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = width


def write_table(writer, df, sheet):
    df.rename(columns=LABELS).to_excel(writer, sheet_name=sheet, index=False)
    ws = writer.sheets[sheet]
    style_header(ws, 1, len(df.columns))
    for idx, column in enumerate(df.columns, start=1):
        fmt = number_format(column)
        if fmt:
            for row in range(2, len(df) + 2):
                ws.cell(row=row, column=idx).number_format = fmt
    ws.freeze_panes = "A2"
    autofit(ws)
    return ws


def column_letter(df, name):
    return get_column_letter(df.columns.get_loc(name) + 1)


def highlight(ws, df, column, operator, value):
    col = column_letter(df, column)
    cell_range = f"{col}2:{col}{len(df) + 1}"
    ws.conditional_formatting.add(
        cell_range, CellIsRule(operator=operator, formula=[str(value)], fill=ALERT_FILL)
    )


def write_summary(writer, summary, quality, targets):
    row = summary.iloc[0]
    kpis = pd.DataFrame({
        "Metric": [LABELS.get(col, col) for col in summary.columns],
        "Value": [row[col] for col in summary.columns],
    })
    checks = pd.DataFrame({
        "Data Quality": [QUALITY_LABELS.get(k, k) for k in quality],
        "Rows": list(quality.values()),
    })

    kpis.to_excel(writer, sheet_name="Summary", index=False)
    start = len(kpis) + 3
    checks.to_excel(writer, sheet_name="Summary", index=False, startrow=start - 1)

    ws = writer.sheets["Summary"]
    style_header(ws, 1, 2)
    style_header(ws, start, 2)
    for i, col in enumerate(summary.columns, start=2):
        fmt = number_format(col)
        if fmt:
            ws.cell(row=i, column=2).number_format = fmt

    ws.cell(row=1, column=4, value="Targets").font = Font(bold=True)
    ws.cell(row=2, column=4, value="Service level")
    ws.cell(row=2, column=5, value=targets["service_level"]).number_format = "0%"
    ws.cell(row=3, column=4, value="Abandon rate")
    ws.cell(row=3, column=5, value=targets["abandon_rate"]).number_format = "0%"
    ws.cell(row=4, column=4, value="SL threshold (sec)")
    ws.cell(row=4, column=5, value=targets["threshold"])
    autofit(ws)


def add_daily_chart(ws, df):
    chart = LineChart()
    chart.title = "Calls offered per day"
    chart.y_axis.title = "Calls"
    chart.height, chart.width = 8, 18
    first = df.columns.get_loc("offered") + 1
    data = Reference(ws, min_col=first, max_col=first + 1, min_row=1, max_row=len(df) + 1)
    dates = Reference(ws, min_col=1, min_row=2, max_row=len(df) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(dates)
    ws.add_chart(chart, f"{get_column_letter(len(df.columns) + 2)}2")


def add_hourly_chart(ws, df):
    chart = BarChart()
    chart.title = "Average calls offered by hour"
    chart.y_axis.title = "Calls"
    chart.x_axis.title = "Hour of day"
    chart.legend = None
    chart.height, chart.width = 8, 16
    col = df.columns.get_loc("avg_offered") + 1
    data = Reference(ws, min_col=col, min_row=1, max_row=len(df) + 1)
    hours = Reference(ws, min_col=1, min_row=2, max_row=len(df) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(hours)
    ws.add_chart(chart, f"{get_column_letter(len(df.columns) + 2)}2")


def write_excel(kpis, quality, path, threshold=20, sl_target=0.80, abandon_target=0.05):
    path.parent.mkdir(parents=True, exist_ok=True)
    targets = {"service_level": sl_target, "abandon_rate": abandon_target, "threshold": threshold}

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        write_summary(writer, kpis["summary"], quality, targets)

        daily = kpis["daily"]
        ws = write_table(writer, daily, "Daily")
        highlight(ws, daily, "service_level", "lessThan", sl_target)
        highlight(ws, daily, "abandon_rate", "greaterThan", abandon_target)
        add_daily_chart(ws, daily)

        queues = kpis["queues"]
        ws = write_table(writer, queues, "Queues")
        highlight(ws, queues, "service_level", "lessThan", sl_target)

        write_table(writer, kpis["agents"], "Agents")

        hourly = kpis["hourly"]
        ws = write_table(writer, hourly, "Hourly")
        highlight(ws, hourly, "service_level", "lessThan", sl_target)
        add_hourly_chart(ws, hourly)

    return path
