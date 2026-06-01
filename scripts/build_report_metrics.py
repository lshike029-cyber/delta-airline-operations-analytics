from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
TABLEAU_DIR = PROJECT_DIR / "tableau"
DATA_DIR = next(path for path in TABLEAU_DIR.iterdir() if path.is_dir() and list(path.glob("01_*.csv")))
REPORT_DIR = PROJECT_DIR / "report"


def find_csv(prefix: str) -> Path:
    return next(DATA_DIR.glob(f"{prefix}_*.csv"))


def rows(prefix: str) -> list[dict[str, str]]:
    with find_csv(prefix).open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def latest(records: list[dict[str, str]]) -> str:
    return max(row["月份"] for row in records)


def round_rows(records: list[dict[str, object]], digits: int = 2) -> list[dict[str, object]]:
    output = []
    for row in records:
        output.append({key: round(value, digits) if isinstance(value, float) else value for key, value in row.items()})
    return output


def main() -> None:
    executive = rows("01")
    airports = rows("02")
    causes = rows("04")
    heatmap = rows("05")
    service = rows("06")
    actions = rows("07")

    month = latest(executive)
    current_exec = [row for row in executive if row["月份"] == month and row.get("是否重点分析航司") == "是"]
    dl = next(row for row in current_exec if row["航司代码"] == "DL")
    comparison = [
        {
            "航司": row["航司名称"],
            "代码": row["航司代码"],
            "航班总数": int(num(row["航班总数"])),
            "准点率": num(row["准点率百分比"]),
            "取消率": num(row["取消率百分比"]),
            "平均到达延误分钟": num(row["平均到达延误分钟数"]),
        }
        for row in sorted(current_exec, key=lambda value: num(value["准点率百分比"]), reverse=True)
    ]

    current_airports = [row for row in airports if row["月份"] == month and row["航司代码"] == "DL"]
    top_airports = [
        {
            "机场": row["出发机场代码"],
            "城市": row["出发城市"],
            "航班总数": int(num(row["航班总数"])),
            "准点率": num(row["准点率百分比"]),
            "取消率": num(row["取消率百分比"]),
            "平均到达延误分钟": num(row["平均到达延误分钟数"]),
            "风险评分": num(row["运营风险评分"]),
            "雷暴天数": int(num(row["雷暴天数"])),
            "大风天数": int(num(row["大风天数"])),
            "降雪天数": int(num(row["降雪天数"])),
        }
        for row in sorted(current_airports, key=lambda value: num(value["运营风险评分"]), reverse=True)[:10]
    ]
    scaled_airports = [
        {
            "机场": row["出发机场代码"],
            "城市": row["出发城市"],
            "航班总数": int(num(row["航班总数"])),
            "准点率": num(row["准点率百分比"]),
            "取消率": num(row["取消率百分比"]),
            "平均到达延误分钟": num(row["平均到达延误分钟数"]),
            "风险评分": num(row["运营风险评分"]),
        }
        for row in sorted(
            [row for row in current_airports if num(row["航班总数"]) >= 300],
            key=lambda value: num(value["运营风险评分"]),
            reverse=True,
        )[:10]
    ]

    current_actions = [row for row in actions if row["月份"] == month]
    top_routes = [
        {
            "排名": int(num(row["月度风险排名"])),
            "航线": row["航线"],
            "航班总数": int(num(row["航班总数"])),
            "旅客数": int(num(row["旅客数"])),
            "客座率": num(row["客座率百分比"]),
            "延误率": num(row["延误率百分比"]),
            "取消率": num(row["取消率百分比"]),
            "平均到达延误分钟": num(row["平均到达延误分钟数"]),
            "风险评分": num(row["航线风险评分"]),
            "首要改善方向": row["首要改善方向"],
        }
        for row in sorted(current_actions, key=lambda value: int(num(value["月度风险排名"])))[:10]
    ]

    dl_causes = [row for row in causes if row["航司代码"] == "DL"]
    cause_totals: dict[str, float] = defaultdict(float)
    for row in dl_causes:
        cause_totals[row["延误原因"]] += num(row["延误分钟数"])
    cause_total = sum(cause_totals.values())
    cause_breakdown = [
        {"延误原因": key, "延误分钟数": value, "占比": 100.0 * value / cause_total if cause_total else 0.0}
        for key, value in sorted(cause_totals.items(), key=lambda item: item[1], reverse=True)
    ]

    dl_heatmap = [row for row in heatmap if row["航司代码"] == "DL"]
    time_agg: dict[str, dict[str, float]] = defaultdict(lambda: {"航班总数": 0.0, "延误航班数": 0.0, "延误分钟加权和": 0.0, "有效航班总数": 0.0})
    weekday_time_agg: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: {"航班总数": 0.0, "延误航班数": 0.0})
    for row in dl_heatmap:
        block = row["计划出发时间段"]
        weekday = row["星期名称"]
        flights = num(row["航班总数"])
        delayed = num(row["到达延误十五分钟以上航班数"])
        avg_delay = num(row["平均到达延误分钟数"])
        time_agg[block]["航班总数"] += flights
        time_agg[block]["延误航班数"] += delayed
        time_agg[block]["延误分钟加权和"] += avg_delay * flights
        time_agg[block]["有效航班总数"] += flights
        weekday_time_agg[(weekday, block)]["航班总数"] += flights
        weekday_time_agg[(weekday, block)]["延误航班数"] += delayed
    time_risk = [
        {
            "计划出发时间段": block,
            "航班总数": int(values["航班总数"]),
            "延误率": 100.0 * values["延误航班数"] / values["航班总数"] if values["航班总数"] else 0.0,
            "平均到达延误分钟": values["延误分钟加权和"] / values["有效航班总数"] if values["有效航班总数"] else 0.0,
        }
        for block, values in time_agg.items()
    ]
    time_risk.sort(key=lambda item: item["延误率"], reverse=True)
    weekday_time_risk = [
        {
            "星期": weekday,
            "计划出发时间段": block,
            "航班总数": int(values["航班总数"]),
            "延误率": 100.0 * values["延误航班数"] / values["航班总数"] if values["航班总数"] else 0.0,
        }
        for (weekday, block), values in weekday_time_agg.items()
    ]
    weekday_time_risk.sort(key=lambda item: item["延误率"], reverse=True)

    service_month = latest(service)
    current_service = [row for row in service if row["月份"] == service_month and row["航司代码"] in {"DL", "AA", "UA", "WN"}]
    service_grouped: dict[str, dict[str, float | str]] = defaultdict(
        lambda: {
            "航司": "",
            "代码": "",
            "托运行李件数": 0.0,
            "异常行李件数": 0.0,
            "托运轮椅件数": 0.0,
            "异常轮椅件数": 0.0,
        }
    )
    for row in current_service:
        code = row["航司代码"]
        item = service_grouped[code]
        item["航司"] = row["航司名称"]
        item["代码"] = code
        item["托运行李件数"] += num(row["托运行李件数"])
        item["异常行李件数"] += num(row["异常行李件数"])
        item["托运轮椅件数"] += num(row["托运轮椅及代步设备件数"])
        item["异常轮椅件数"] += num(row["异常轮椅及代步设备件数"])
    service_comparison = [
        {
            "航司": item["航司"],
            "代码": item["代码"],
            "异常行李率_每千件": 1000.0 * item["异常行李件数"] / item["托运行李件数"] if item["托运行李件数"] else 0.0,
            "轮椅及代步设备异常率": 100.0 * item["异常轮椅件数"] / item["托运轮椅件数"] if item["托运轮椅件数"] else 0.0,
        }
        for item in sorted(
            service_grouped.values(),
            key=lambda value: 1000.0 * value["异常行李件数"] / value["托运行李件数"] if value["托运行李件数"] else 0.0,
        )
    ]

    dl_monthly = {row["月份"]: row for row in executive if row["航司代码"] == "DL"}
    trend_comparison = []
    for label, compare_month in (("最新月份", month), ("上月", "2025-11-01"), ("去年同期", "2024-12-01")):
        row = dl_monthly.get(compare_month)
        if row:
            trend_comparison.append(
                {
                    "期间": label,
                    "月份": compare_month,
                    "航班总数": int(num(row["航班总数"])),
                    "准点率": num(row["准点率百分比"]),
                    "取消率": num(row["取消率百分比"]),
                    "平均到达延误分钟": num(row["平均到达延误分钟数"]),
                }
            )

    action_direction: dict[str, int] = defaultdict(int)
    for row in current_actions:
        action_direction[row["首要改善方向"]] += 1

    output = {
        "最新月份": month,
        "DL最新KPI": {
            "航班总数": int(num(dl["航班总数"])),
            "实际执飞航班数": int(num(dl["实际执飞航班数"])),
            "取消航班数": int(num(dl["取消航班数"])),
            "准点率": num(dl["准点率百分比"]),
            "取消率": num(dl["取消率百分比"]),
            "平均到达延误分钟": num(dl["平均到达延误分钟数"]),
        },
        "重点航司对比": comparison,
        "DL趋势对比": trend_comparison,
        "高风险机场TOP10": top_airports,
        "高规模高风险机场TOP10": scaled_airports,
        "高风险航线TOP10": top_routes,
        "行动方向分布": dict(sorted(action_direction.items(), key=lambda item: item[1], reverse=True)),
        "延误原因占比": cause_breakdown,
        "高风险时间段TOP8": time_risk[:8],
        "星期时段组合TOP10": weekday_time_risk[:10],
        "服务质量月份": service_month,
        "服务质量对比": service_comparison,
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    target = REPORT_DIR / "analysis_metrics.json"
    target.write_text(json.dumps(round_rows([]), ensure_ascii=False), encoding="utf-8")
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(target)
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
