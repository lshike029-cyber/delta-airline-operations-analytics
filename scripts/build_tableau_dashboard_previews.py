from __future__ import annotations

import csv
import gc
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from textwrap import shorten, wrap

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont


PROJECT_DIR = Path(__file__).resolve().parents[1]
TABLEAU_DIR = PROJECT_DIR / "tableau"
DATA_DIR = next(path for path in TABLEAU_DIR.iterdir() if path.is_dir() and list(path.glob("01_*.csv")))
OUTPUT_DIR = TABLEAU_DIR / "成品仪表盘"

NAVY = "#071D49"
BLUE = "#003B70"
SKY = "#4F8CC9"
RED = "#C8102E"
AMBER = "#F2A900"
TEAL = "#2A9D8F"
INK = "#17253A"
MUTED = "#66758A"
LIGHT = "#E7EDF4"
BG = "#F5F7FA"
WHITE = "#FFFFFF"
PALE_BLUE = "#EEF4FA"

FONT_PATH = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD_PATH = Path(r"C:\Windows\Fonts\msyhbd.ttc")
FONT = FontProperties(fname=str(FONT_PATH))
FONT_BOLD = FontProperties(fname=str(FONT_BOLD_PATH))

plt.rcParams["font.family"] = FONT.get_name()
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = BG
plt.rcParams["axes.facecolor"] = WHITE
plt.rcParams["savefig.facecolor"] = BG

RISK_CMAP = LinearSegmentedColormap.from_list("delta_risk", [TEAL, AMBER, RED])
CAUSE_COLORS = {
    "航司原因": BLUE,
    "天气原因": SKY,
    "空管系统原因": AMBER,
    "安保原因": TEAL,
    "前序航班原因": RED,
}
AIRLINE_COLORS = {
    "Delta Air Lines Inc.": NAVY,
    "American Airlines Inc.": "#8A9EB4",
    "United Air Lines Inc.": "#4F8CC9",
    "Southwest Airlines Co.": "#D5A84D",
}


def find_csv(prefix: str) -> Path:
    matches = sorted(DATA_DIR.glob(f"{prefix}_*.csv"))
    if not matches:
        raise FileNotFoundError(f"Missing CSV export with prefix {prefix} under {DATA_DIR}")
    return matches[0]


def read_csv(prefix: str) -> list[dict[str, str]]:
    with find_csv(prefix).open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(value: str | None, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError:
        return default


def date_value(value: str) -> datetime:
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y/%m/%d", "%Y/%m"):
        try:
            return datetime.strptime(value[:10], fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported date value: {value}")


def month_label(value: str) -> str:
    parsed = date_value(value)
    return f"{parsed.year}-{parsed.month:02d}"


def month_sort(value: str) -> datetime:
    return date_value(value)


def latest_month(rows: list[dict[str, str]]) -> str:
    values = {row["月份"] for row in rows if row.get("月份")}
    return max(values, key=month_sort)


def add_panel(fig: plt.Figure, bounds: tuple[float, float, float, float], title: str | None = None):
    x, y, w, h = bounds
    fig.patches.append(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.006,rounding_size=0.013",
            transform=fig.transFigure,
            linewidth=0.7,
            edgecolor=LIGHT,
            facecolor=WHITE,
            zorder=0,
        )
    )
    ax = fig.add_axes((x + 0.016, y + 0.028, w - 0.032, h - (0.07 if title else 0.042)), zorder=2)
    if title:
        fig.text(x + 0.018, y + h - 0.036, title, color=INK, fontsize=12, fontproperties=FONT_BOLD)
    return ax


def style_axes(ax: plt.Axes, grid_axis: str = "y") -> None:
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(axis="both", colors=MUTED, labelsize=8, length=0)
    if grid_axis:
        ax.grid(axis=grid_axis, color=LIGHT, linewidth=0.75, alpha=0.8)
        ax.set_axisbelow(True)


def fig_header(fig: plt.Figure, eyebrow: str, title: str, subtitle: str, period: str) -> None:
    fig.text(0.035, 0.965, eyebrow.upper(), color=RED, fontsize=9, fontproperties=FONT_BOLD)
    fig.text(0.035, 0.922, title, color=NAVY, fontsize=25, fontproperties=FONT_BOLD)
    fig.text(0.035, 0.891, subtitle, color=MUTED, fontsize=10, fontproperties=FONT)
    fig.text(0.965, 0.952, f"DATA PERIOD  {period}", ha="right", color=NAVY, fontsize=8, fontproperties=FONT_BOLD)
    fig.text(0.965, 0.927, "DELTA AIR LINES  |  OPERATIONS ANALYTICS", ha="right", color=MUTED, fontsize=7)


def fig_footer(fig: plt.Figure, source: str) -> None:
    fig.text(0.035, 0.017, source, color=MUTED, fontsize=7, fontproperties=FONT)
    fig.text(0.965, 0.017, "DeltaAirlineOps · Tableau Portfolio Export", ha="right", color=NAVY, fontsize=7)


def format_int(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,.0f}"


def format_pct(value: float) -> str:
    return f"{value:.1f}%"


def kpi_card(fig: plt.Figure, x: float, title: str, value: str, note: str, accent: str) -> None:
    fig.patches.append(
        FancyBboxPatch(
            (x, 0.755),
            0.217,
            0.105,
            boxstyle="round,pad=0.006,rounding_size=0.012",
            transform=fig.transFigure,
            linewidth=0.8,
            edgecolor=LIGHT,
            facecolor=WHITE,
        )
    )
    fig.patches.append(
        FancyBboxPatch(
            (x + 0.013, 0.781),
            0.006,
            0.053,
            boxstyle="round,pad=0.001,rounding_size=0.004",
            transform=fig.transFigure,
            linewidth=0,
            facecolor=accent,
        )
    )
    fig.text(x + 0.032, 0.824, title, color=MUTED, fontsize=8.5, fontproperties=FONT_BOLD)
    fig.text(x + 0.032, 0.785, value, color=NAVY, fontsize=20, fontproperties=FONT_BOLD)
    fig.text(x + 0.032, 0.766, note, color=MUTED, fontsize=7.4, fontproperties=FONT)


def build_management(rows: list[dict[str, str]]) -> plt.Figure:
    latest = latest_month(rows)
    current = [row for row in rows if row["月份"] == latest and row["航司代码"] == "DL"]
    if not current:
        raise RuntimeError("Management export has no DL row for latest month")
    dl = current[0]
    focused = [row for row in rows if row.get("是否重点分析航司") == "是"]
    current_focused = [row for row in focused if row["月份"] == latest]

    fig = plt.figure(figsize=(16, 10))
    fig_header(
        fig,
        "01 · Executive Overview",
        "Delta Air Lines 运营韧性管理驾驶舱",
        "整体绩效、竞争定位与月度趋势 | 默认聚焦 DL，兼顾重点竞争航司",
        month_label(latest),
    )
    kpi_card(fig, 0.035, "航班总数", format_int(num(dl["航班总数"])), "当月计划航班规模", NAVY)
    kpi_card(fig, 0.273, "准点率", format_pct(num(dl["准点率百分比"])), "到达延误低于 15 分钟", TEAL)
    kpi_card(fig, 0.511, "取消率", format_pct(num(dl["取消率百分比"])), "已取消航班 / 航班总数", RED)
    kpi_card(fig, 0.749, "平均到达延误", f"{num(dl['平均到达延误分钟数']):.1f} min", "含提前到达，单位：分钟", AMBER)

    ax_bar = add_panel(fig, (0.035, 0.085, 0.42, 0.61), "重点航司准点率对比")
    sorted_bar = sorted(current_focused, key=lambda row: num(row["准点率百分比"]))
    labels = [row["航司代码"] for row in sorted_bar]
    values = [num(row["准点率百分比"]) for row in sorted_bar]
    colors = [NAVY if code == "DL" else "#BAC7D6" for code in labels]
    bars = ax_bar.barh(labels, values, color=colors, height=0.55)
    ax_bar.set_xlim(max(0, min(values) - 4), min(100, max(values) + 3))
    for bar, value in zip(bars, values):
        ax_bar.text(value + 0.15, bar.get_y() + bar.get_height() / 2, format_pct(value), va="center", color=INK, fontsize=9)
    style_axes(ax_bar, "x")
    ax_bar.set_xlabel("准点率（%）", color=MUTED, fontsize=8)
    ax_bar.text(0.0, 1.045, "最新月份重点航司横向比较", transform=ax_bar.transAxes, color=MUTED, fontsize=8)

    ax_line = add_panel(fig, (0.48, 0.085, 0.485, 0.61), "准点率月度趋势")
    by_airline: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in focused:
        by_airline[row["航司代码"]].append(row)
    code_colors = {"DL": NAVY, "AA": "#AAB7C7", "UA": SKY, "WN": "#D5A84D"}
    for code, airline_rows in sorted(by_airline.items()):
        airline_rows.sort(key=lambda row: month_sort(row["月份"]))
        xs = [date_value(row["月份"]) for row in airline_rows]
        ys = [num(row["准点率百分比"]) for row in airline_rows]
        ax_line.plot(
            xs,
            ys,
            label=code,
            color=code_colors.get(code, "#99A8B8"),
            linewidth=2.8 if code == "DL" else 1.35,
            alpha=1.0 if code == "DL" else 0.76,
        )
    ax_line.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax_line.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax_line.tick_params(axis="x", rotation=30)
    ax_line.set_ylabel("准点率（%）", color=MUTED, fontsize=8)
    style_axes(ax_line, "y")
    ax_line.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.11), fontsize=8)

    fig_footer(fig, "来源：U.S. BTS On-Time Performance 数据；指标已按中文 Tableau 可视化表聚合。")
    return fig


def build_airport_map(rows: list[dict[str, str]]) -> plt.Figure:
    latest = latest_month(rows)
    airport_rows = [
        row
        for row in rows
        if row["月份"] == latest
        and row["航司代码"] == "DL"
        and row.get("纬度")
        and row.get("经度")
        and -130 <= num(row["经度"]) <= -64
        and 23 <= num(row["纬度"]) <= 51
    ]
    top = sorted(airport_rows, key=lambda row: num(row["运营风险评分"]), reverse=True)[:15]

    fig = plt.figure(figsize=(16, 10))
    fig_header(
        fig,
        "02 · Airport Reliability",
        "机场可靠性地图",
        "识别同时具有较高业务量与较高运营风险的机场 | 气泡大小代表航班规模",
        month_label(latest),
    )

    ax_map = add_panel(fig, (0.035, 0.085, 0.585, 0.775), "DL 机场风险分布")
    ax_map.set_facecolor("#EFF5FA")
    lons = [num(row["经度"]) for row in airport_rows]
    lats = [num(row["纬度"]) for row in airport_rows]
    risks = [num(row["运营风险评分"]) for row in airport_rows]
    volumes = [max(16, math.sqrt(max(0, num(row["航班总数"]))) * 5.8) for row in airport_rows]
    scatter = ax_map.scatter(lons, lats, s=volumes, c=risks, cmap=RISK_CMAP, alpha=0.78, linewidths=0.45, edgecolors=NAVY)
    ax_map.set_xlim(-128, -66)
    ax_map.set_ylim(23, 51)
    ax_map.set_xticks([-125, -115, -105, -95, -85, -75])
    ax_map.set_yticks([25, 30, 35, 40, 45, 50])
    ax_map.set_xlabel("经度", color=MUTED, fontsize=8)
    ax_map.set_ylabel("纬度", color=MUTED, fontsize=8)
    style_axes(ax_map, "both")
    colorbar = fig.colorbar(scatter, ax=ax_map, fraction=0.028, pad=0.025)
    colorbar.outline.set_visible(False)
    colorbar.ax.tick_params(labelsize=7, colors=MUTED, length=0)
    colorbar.set_label("运营风险评分", color=MUTED, fontsize=8)
    for row in top[:9]:
        ax_map.annotate(
            row["出发机场代码"],
            (num(row["经度"]), num(row["纬度"])),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=7.5,
            color=NAVY,
            fontproperties=FONT_BOLD,
        )

    ax_rank = add_panel(fig, (0.645, 0.47, 0.32, 0.39), "高风险机场排名")
    top_rank = list(reversed(top[:10]))
    rank_labels = [row["出发机场代码"] for row in top_rank]
    rank_values = [num(row["运营风险评分"]) for row in top_rank]
    bars = ax_rank.barh(rank_labels, rank_values, color=[RISK_CMAP(min(1, value / max(rank_values))) for value in rank_values], height=0.58)
    for bar, value in zip(bars, rank_values):
        ax_rank.text(value + 0.2, bar.get_y() + bar.get_height() / 2, f"{value:.1f}", va="center", color=INK, fontsize=7.5)
    ax_rank.set_xlim(0, max(rank_values) * 1.18 if rank_values else 1)
    style_axes(ax_rank, "x")
    ax_rank.set_xlabel("运营风险评分", color=MUTED, fontsize=8)

    ax_weather = add_panel(fig, (0.645, 0.085, 0.32, 0.335), "天气冲击对比")
    weather_top = top[:8]
    weather_labels = [row["出发机场代码"] for row in weather_top]
    snow = [num(row["降雪天数"]) for row in weather_top]
    wind = [num(row["大风天数"]) for row in weather_top]
    thunder = [num(row["雷暴天数"]) for row in weather_top]
    y_pos = list(range(len(weather_top)))
    ax_weather.barh(y_pos, thunder, color=RED, label="雷暴")
    ax_weather.barh(y_pos, wind, left=thunder, color=AMBER, label="大风")
    ax_weather.barh(y_pos, snow, left=[a + b for a, b in zip(thunder, wind)], color=SKY, label="降雪")
    ax_weather.set_yticks(y_pos, weather_labels)
    ax_weather.invert_yaxis()
    style_axes(ax_weather, "x")
    ax_weather.legend(frameon=False, fontsize=7, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.28))
    ax_weather.set_xlabel("天气冲击天数", color=MUTED, fontsize=8)

    fig_footer(fig, "来源：BTS 航班运行数据 + NOAA 天气数据 + FAA 机场坐标；地图展示美国本土机场。")
    return fig


def build_route_risk(rows: list[dict[str, str]]) -> plt.Figure:
    latest = latest_month(rows)
    candidates = [
        row
        for row in rows
        if row["月份"] == latest
        and row["航司代码"] == "DL"
        and num(row["航班总数"]) >= 30
        and row.get("出发纬度")
        and row.get("出发经度")
        and row.get("到达纬度")
        and row.get("到达经度")
    ]
    top = sorted(candidates, key=lambda row: num(row["航线风险评分"]), reverse=True)

    fig = plt.figure(figsize=(16, 10))
    fig_header(
        fig,
        "03 · Route Network & Risk",
        "航线网络与风险",
        "优先识别高客座率、高延误率且具有规模效应的航线 | 地图展示风险最高的 50 条 DL 航线",
        month_label(latest),
    )

    ax_map = add_panel(fig, (0.035, 0.48, 0.93, 0.38), "高风险航线空间网络")
    ax_map.set_facecolor("#EFF5FA")
    ax_map.set_xlim(-128, -66)
    ax_map.set_ylim(23, 51)
    max_risk = max((num(row["航线风险评分"]) for row in top[:50]), default=1)
    for row in top[:50]:
        x1, y1 = num(row["出发经度"]), num(row["出发纬度"])
        x2, y2 = num(row["到达经度"]), num(row["到达纬度"])
        if not (-130 <= x1 <= -64 and -130 <= x2 <= -64 and 23 <= y1 <= 51 and 23 <= y2 <= 51):
            continue
        ratio = min(1, num(row["航线风险评分"]) / max_risk)
        ax_map.plot([x1, x2], [y1, y2], color=RISK_CMAP(ratio), linewidth=0.6 + ratio * 2.0, alpha=0.34 + ratio * 0.42)
    hub_counts: dict[tuple[str, float, float], float] = defaultdict(float)
    for row in top[:100]:
        hub_counts[(row["出发机场代码"], num(row["出发经度"]), num(row["出发纬度"]))] += num(row["航班总数"])
    hubs = sorted(hub_counts.items(), key=lambda item: item[1], reverse=True)[:13]
    for (code, lon, lat), volume in hubs:
        if -130 <= lon <= -64 and 23 <= lat <= 51:
            ax_map.scatter([lon], [lat], s=max(16, math.sqrt(volume) * 4), color=NAVY, edgecolor=WHITE, linewidth=0.7, zorder=5)
            ax_map.annotate(code, (lon, lat), xytext=(4, 4), textcoords="offset points", fontsize=7.2, color=NAVY, fontproperties=FONT_BOLD)
    style_axes(ax_map, "both")
    ax_map.set_xlabel("经度", color=MUTED, fontsize=8)
    ax_map.set_ylabel("纬度", color=MUTED, fontsize=8)

    ax_scatter = add_panel(fig, (0.035, 0.085, 0.52, 0.34), "航线风险矩阵")
    matrix_rows = top[:350]
    xs = [num(row["客座率百分比"]) for row in matrix_rows]
    ys = [num(row["延误率百分比"]) for row in matrix_rows]
    sizes = [max(14, math.sqrt(max(0, num(row["旅客数"]))) * 0.65) for row in matrix_rows]
    colors = [num(row["航线风险评分"]) for row in matrix_rows]
    ax_scatter.scatter(xs, ys, s=sizes, c=colors, cmap=RISK_CMAP, alpha=0.56, linewidth=0.2, edgecolors=NAVY)
    if xs and ys:
        xq = sorted(xs)[int(len(xs) * 0.7)]
        yq = sorted(ys)[int(len(ys) * 0.7)]
        ax_scatter.axvline(xq, color=LIGHT, linestyle="--", linewidth=0.9)
        ax_scatter.axhline(yq, color=LIGHT, linestyle="--", linewidth=0.9)
        ax_scatter.text(xq + 0.7, max(ys) * 0.94, "优先改善区", color=RED, fontsize=8, fontproperties=FONT_BOLD)
    style_axes(ax_scatter, "both")
    ax_scatter.set_xlabel("客座率（%）", color=MUTED, fontsize=8)
    ax_scatter.set_ylabel("延误率（%）", color=MUTED, fontsize=8)

    ax_rank = add_panel(fig, (0.58, 0.085, 0.385, 0.34), "高风险航线排名")
    ranking = list(reversed(top[:10]))
    rank_labels = [shorten(row["航线"], width=18, placeholder="…") for row in ranking]
    rank_values = [num(row["航线风险评分"]) for row in ranking]
    bars = ax_rank.barh(rank_labels, rank_values, color=[RISK_CMAP(min(1, value / max(rank_values))) for value in rank_values], height=0.58)
    for bar, value in zip(bars, rank_values):
        ax_rank.text(value + 0.15, bar.get_y() + bar.get_height() / 2, f"{value:.1f}", va="center", color=INK, fontsize=7.2)
    ax_rank.set_xlim(0, max(rank_values) * 1.18 if rank_values else 1)
    style_axes(ax_rank, "x")
    ax_rank.set_xlabel("航线风险评分", color=MUTED, fontsize=8)

    fig_footer(fig, "来源：BTS 航班运行数据 + BTS 航线客运容量数据；矩阵气泡大小代表旅客规模。")
    return fig


def build_delay_propagation(cause_rows: list[dict[str, str]], heat_rows: list[dict[str, str]]) -> plt.Figure:
    dl_causes = [row for row in cause_rows if row["航司代码"] == "DL"]
    months = sorted({row["月份"] for row in dl_causes}, key=month_sort)[-18:]
    causes = ["航司原因", "天气原因", "空管系统原因", "安保原因", "前序航班原因"]
    values: dict[str, list[float]] = {cause: [] for cause in causes}
    for month in months:
        month_rows = {row["延误原因"]: num(row["延误分钟数"]) for row in dl_causes if row["月份"] == month}
        for cause in causes:
            values[cause].append(month_rows.get(cause, 0.0) / 1000)

    dl_heat = [row for row in heat_rows if row["航司代码"] == "DL"]
    weekday_labels = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    blocks = sorted({row["计划出发时间段"] for row in dl_heat})
    heat_sum: dict[tuple[str, str], list[float]] = defaultdict(list)
    delay_sum: dict[str, list[float]] = defaultdict(list)
    for row in dl_heat:
        heat_sum[(row["星期名称"], row["计划出发时间段"])].append(num(row["延误率百分比"]))
        delay_sum[row["计划出发时间段"]].append(num(row["平均到达延误分钟数"]))
    matrix = []
    for weekday in weekday_labels:
        matrix.append(
            [
                sum(heat_sum[(weekday, block)]) / len(heat_sum[(weekday, block)]) if heat_sum[(weekday, block)] else 0.0
                for block in blocks
            ]
        )

    fig = plt.figure(figsize=(16, 10))
    period = f"{month_label(months[0])} — {month_label(months[-1])}" if months else "N/A"
    fig_header(
        fig,
        "04 · Delay Drivers",
        "延误原因与传播热力图",
        "解释延误从哪里产生，以及哪些出发时段最容易出现传播效应",
        period,
    )

    ax_stack = add_panel(fig, (0.035, 0.49, 0.93, 0.37), "DL 延误原因构成趋势")
    x = [date_value(month) for month in months]
    bottoms = [0.0] * len(months)
    for cause in causes:
        vals = values[cause]
        ax_stack.bar(x, vals, bottom=bottoms, width=20, label=cause, color=CAUSE_COLORS[cause], alpha=0.9)
        bottoms = [base + value for base, value in zip(bottoms, vals)]
    ax_stack.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax_stack.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax_stack.tick_params(axis="x", rotation=28)
    ax_stack.set_ylabel("延误分钟数（千）", color=MUTED, fontsize=8)
    ax_stack.legend(frameon=False, ncol=5, fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, 1.14))
    style_axes(ax_stack, "y")

    ax_heat = add_panel(fig, (0.035, 0.085, 0.62, 0.34), "延误传播热力图")
    image = ax_heat.imshow(matrix, cmap=RISK_CMAP, aspect="auto", interpolation="nearest")
    ax_heat.set_yticks(range(len(weekday_labels)), weekday_labels)
    ax_heat.set_xticks(range(len(blocks)), blocks, rotation=28, ha="right")
    ax_heat.tick_params(axis="both", labelsize=7.5, colors=MUTED, length=0)
    for row_i, row_values in enumerate(matrix):
        for col_i, value in enumerate(row_values):
            ax_heat.text(col_i, row_i, f"{value:.0f}%", ha="center", va="center", fontsize=6.3, color=WHITE if value > 23 else INK)
    colorbar = fig.colorbar(image, ax=ax_heat, fraction=0.024, pad=0.02)
    colorbar.outline.set_visible(False)
    colorbar.ax.tick_params(labelsize=7, colors=MUTED, length=0)

    ax_block = add_panel(fig, (0.68, 0.085, 0.285, 0.34), "分时段平均到达延误")
    avg_blocks = [(block, sum(delay_sum[block]) / len(delay_sum[block])) for block in blocks if delay_sum[block]]
    labels = [item[0] for item in avg_blocks]
    values_block = [item[1] for item in avg_blocks]
    ax_block.plot(range(len(labels)), values_block, color=NAVY, linewidth=2.4, marker="o", markersize=4.2, markerfacecolor=RED)
    ax_block.fill_between(range(len(labels)), values_block, color=SKY, alpha=0.15)
    ax_block.set_xticks(range(len(labels)), labels, rotation=30, ha="right")
    ax_block.set_ylabel("平均延误分钟数", color=MUTED, fontsize=8)
    style_axes(ax_block, "y")

    fig_footer(fig, "来源：BTS 航班运行数据；热力图为 DL 各星期与计划出发时间段的平均延误率。")
    return fig


def build_service_action(service_rows: list[dict[str, str]], action_rows: list[dict[str, str]]) -> plt.Figure:
    service_rows = [row for row in service_rows if row.get("月份")]
    months = sorted({row["月份"] for row in service_rows}, key=month_sort)
    latest_action = latest_month(action_rows)
    action_top = sorted(
        [row for row in action_rows if row["月份"] == latest_action],
        key=lambda row: num(row["航线风险评分"]),
        reverse=True,
    )[:10]
    focus_codes = ["DL", "AA", "UA", "WN"]
    code_colors = {"DL": NAVY, "AA": "#AAB7C7", "UA": SKY, "WN": "#D5A84D"}

    fig = plt.figure(figsize=(16, 10))
    fig_header(
        fig,
        "05 · Service Quality & Actions",
        "服务质量与行动清单",
        "把运营风险与旅客体验放在同一张管理视图中 | 左侧监测体验指标，右侧给出 DL 改善优先级",
        month_label(latest_action),
    )

    ax_baggage = add_panel(fig, (0.035, 0.49, 0.43, 0.37), "异常行李率趋势")
    for code in focus_codes:
        airline_rows = sorted([row for row in service_rows if row["航司代码"] == code], key=lambda row: month_sort(row["月份"]))
        if not airline_rows:
            continue
        x = [date_value(row["月份"]) for row in airline_rows]
        y = [num(row["每千件托运行李异常数"]) for row in airline_rows]
        ax_baggage.plot(x, y, label=code, color=code_colors[code], linewidth=2.6 if code == "DL" else 1.35, alpha=1 if code == "DL" else 0.76)
    ax_baggage.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax_baggage.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax_baggage.tick_params(axis="x", rotation=28)
    ax_baggage.set_ylabel("每千件托运行李异常数", color=MUTED, fontsize=8)
    style_axes(ax_baggage, "y")
    ax_baggage.legend(frameon=False, ncol=4, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, 1.13))

    ax_wheel = add_panel(fig, (0.035, 0.085, 0.43, 0.34), "轮椅及代步设备异常率趋势")
    for code in focus_codes:
        airline_rows = sorted([row for row in service_rows if row["航司代码"] == code], key=lambda row: month_sort(row["月份"]))
        if not airline_rows:
            continue
        x = [date_value(row["月份"]) for row in airline_rows]
        y = [num(row["轮椅及代步设备异常率百分比"]) for row in airline_rows]
        ax_wheel.plot(x, y, label=code, color=code_colors[code], linewidth=2.6 if code == "DL" else 1.35, alpha=1 if code == "DL" else 0.76)
    ax_wheel.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax_wheel.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax_wheel.tick_params(axis="x", rotation=28)
    ax_wheel.set_ylabel("异常率（%）", color=MUTED, fontsize=8)
    style_axes(ax_wheel, "y")

    ax_table = add_panel(fig, (0.49, 0.085, 0.475, 0.775), "DL 高风险航线行动清单")
    ax_table.axis("off")
    columns = ["排名", "航线", "风险", "延误率", "取消率", "改善方向"]
    table_rows = []
    for row in action_top:
        direction = row["首要改善方向"]
        table_rows.append(
            [
                row["月度风险排名"],
                row["航线"],
                f"{num(row['航线风险评分']):.1f}",
                format_pct(num(row["延误率百分比"])),
                format_pct(num(row["取消率百分比"])),
                "\n".join(wrap(direction, width=11)[:2]),
            ]
        )
    table = ax_table.table(cellText=table_rows, colLabels=columns, cellLoc="left", colLoc="left", bbox=[0, 0.02, 1, 0.92], colWidths=[0.08, 0.18, 0.1, 0.12, 0.12, 0.38])
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    for (row_index, col_index), cell in table.get_celld().items():
        cell.set_edgecolor(LIGHT)
        cell.set_linewidth(0.45)
        if row_index == 0:
            cell.set_facecolor(NAVY)
            cell.get_text().set_color(WHITE)
            cell.get_text().set_fontproperties(FONT_BOLD)
        else:
            cell.set_facecolor(WHITE if row_index % 2 else PALE_BLUE)
            cell.get_text().set_color(INK)
            cell.get_text().set_fontproperties(FONT)
            if col_index == 2:
                cell.get_text().set_color(RED)
                cell.get_text().set_fontproperties(FONT_BOLD)
    ax_table.text(0, 0.97, "按月度航线风险评分排序，便于安排运力、备份机组与机场协同。", color=MUTED, fontsize=8, transform=ax_table.transAxes)

    fig_footer(fig, "来源：U.S. BTS Service Quality 数据 + 航线风险聚合表；行动清单聚焦 DL 最新月份。")
    return fig


def save_figures(builders: list[tuple[str, object]]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = OUTPUT_DIR / "DeltaAirlineOps_航空运营分析_仪表盘预览.pdf"
    png_paths: list[Path] = []
    with PdfPages(pdf_path) as pdf:
        for filename, builder in builders:
            fig = builder()
            png_path = OUTPUT_DIR / filename
            fig.savefig(png_path, dpi=180, bbox_inches="tight", pad_inches=0.08)
            pdf.savefig(fig, bbox_inches="tight", pad_inches=0.08)
            png_paths.append(png_path)
            plt.close(fig)
            del fig
            gc.collect()
    build_contact_sheet(png_paths)


def build_contact_sheet(png_paths: list[Path]) -> None:
    thumbs = []
    for path in png_paths:
        with Image.open(path) as image:
            # Resize before color conversion to avoid holding five full-resolution
            # dashboard buffers in memory while building the contact sheet.
            image.thumbnail((760, 475))
            thumbs.append((path, image.convert("RGB").copy()))
    width = 1640
    row_height = 570
    height = 115 + row_height * math.ceil(len(thumbs) / 2)
    canvas = Image.new("RGB", (width, height), "#F5F7FA")
    draw = ImageDraw.Draw(canvas)
    title_font = ImageFont.truetype(str(FONT_BOLD_PATH), 34)
    label_font = ImageFont.truetype(str(FONT_BOLD_PATH), 20)
    note_font = ImageFont.truetype(str(FONT_PATH), 17)
    draw.text((48, 32), "Delta Air Lines 航空运营分析 | Tableau 仪表盘预览", font=title_font, fill=NAVY)
    draw.text((50, 78), "5 张仪表盘 · 中文字段 · 可直接用于 Tableau 复刻与作品集展示", font=note_font, fill=MUTED)
    for index, (path, image) in enumerate(thumbs):
        col = index % 2
        row = index // 2
        x = 45 + col * 805
        y = 130 + row * row_height
        draw.rounded_rectangle((x - 9, y - 9, x + 770, y + 520), radius=16, fill=WHITE, outline="#E7EDF4", width=2)
        canvas.paste(image, (x, y))
        draw.text((x, y + 488), path.stem, font=label_font, fill=INK)
    canvas.save(OUTPUT_DIR / "00_五张仪表盘联系表.png", quality=95)


def main() -> None:
    management_rows = read_csv("01")
    airport_rows = read_csv("02")
    route_rows = read_csv("03")
    cause_rows = read_csv("04")
    heat_rows = read_csv("05")
    service_rows = read_csv("06")
    action_rows = read_csv("07")
    builders = [
        ("01_管理层总览.png", lambda: build_management(management_rows)),
        ("02_机场可靠性地图.png", lambda: build_airport_map(airport_rows)),
        ("03_航线网络与风险.png", lambda: build_route_risk(route_rows)),
        ("04_延误原因与传播.png", lambda: build_delay_propagation(cause_rows, heat_rows)),
        ("05_服务质量与行动清单.png", lambda: build_service_action(service_rows, action_rows)),
    ]
    save_figures(builders)
    print(f"Generated {len(builders)} dashboard previews under: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
