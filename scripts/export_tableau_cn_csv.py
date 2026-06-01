from __future__ import annotations

import csv
import json
import time
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pyodbc


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "tableau" / "中文可视化数据"
SERVER = "localhost,1433"
DATABASE = "DeltaAirlineOps"

EXPORTS = [
    ("管理层总览", "01_管理层总览.csv", "航司月度 KPI、准点率、取消率和延误原因总量"),
    ("机场可靠性地图", "02_机场可靠性地图.csv", "机场月度可靠性、经纬度、天气天数和风险评分"),
    ("航线网络与风险", "03_航线网络与风险.csv", "航线级航班量、客座率、延误率、经纬度和风险评分"),
    ("延误原因分析", "04_延误原因分析.csv", "适合堆积柱状图的长表结构"),
    ("延误传播热力图", "05_延误传播热力图.csv", "日期、星期、出发时段和延误率"),
    ("服务质量分析", "06_服务质量分析.csv", "行李与轮椅代步设备异常率"),
    ("达美航空行动清单", "07_达美航空行动清单.csv", "达美航空月度高风险航线与首要改善方向"),
    ("机场维度", "08_机场维度.csv", "机场代码、城市、州和经纬度"),
]


def connect() -> pyodbc.Connection:
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={SERVER};DATABASE={DATABASE};"
        "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;",
        timeout=30,
    )


def normalize(value):
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    return value


def export_view(connection: pyodbc.Connection, view_name: str, file_name: str) -> dict:
    target = OUT_DIR / file_name
    cursor = connection.cursor()
    cursor.arraysize = 10000
    cursor.execute(f"SELECT * FROM viz.[{view_name}];")
    columns = [column[0] for column in cursor.description]
    rows = 0
    with target.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        while True:
            batch = cursor.fetchmany(10000)
            if not batch:
                break
            writer.writerows([[normalize(value) for value in row] for row in batch])
            rows += len(batch)
            print(f"{file_name}: {rows:,} rows", flush=True)
    return {
        "view": f"viz.{view_name}",
        "file": file_name,
        "rows": rows,
        "columns": columns,
        "bytes": target.stat().st_size,
    }


def write_readme(manifest: dict) -> None:
    lines = [
        "# Tableau 中文可视化数据",
        "",
        "这些 CSV 已从 SQL Server 数据库 `DeltaAirlineOps` 的 `viz` 中文视图导出。",
        "文件采用 UTF-8 BOM 编码，可直接在 Tableau 中打开。",
        "",
        "## 推荐仪表盘",
        "",
        "1. 管理层总览：使用 `01_管理层总览.csv`。",
        "2. 机场可靠性地图：使用 `02_机场可靠性地图.csv`。",
        "3. 航线网络与风险：使用 `03_航线网络与风险.csv`。",
        "4. 延误原因与传播：组合使用 `04_延误原因分析.csv` 和 `05_延误传播热力图.csv`。",
        "5. 服务质量与行动清单：组合使用 `06_服务质量分析.csv` 和 `07_达美航空行动清单.csv`。",
        "",
        "## 文件清单",
        "",
        "| 文件 | 行数 | 用途 |",
        "|---|---:|---|",
    ]
    descriptions = {file_name: description for _, file_name, description in EXPORTS}
    for item in manifest["files"]:
        lines.append(f"| `{item['file']}` | {item['rows']:,} | {descriptions[item['file']]} |")
    lines.extend(
        [
            "",
            "## 使用提示",
            "",
            "- 如果 Tableau 直接连接 SQL Server，可以选择 `viz` 模式中的同名中文视图，无需使用 CSV。",
            "- 如果制作 Tableau Public 作品，优先使用 CSV 或 Tableau Extract，避免公开本机数据库连接。",
            "- 航线地图使用出发经纬度和到达经纬度；机场地图使用纬度和经度。",
            "- 默认先聚焦 `DL` 达美航空，再使用重点航司筛选器与 `AA`、`UA`、`WN` 对标。",
        ]
    )
    (OUT_DIR / "README_使用说明.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.time()
    with connect() as connection:
        files = [export_view(connection, view_name, file_name) for view_name, file_name, _ in EXPORTS]
    manifest = {
        "database": DATABASE,
        "server": SERVER,
        "encoding": "UTF-8 with BOM",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "elapsed_seconds": round(time.time() - started, 2),
        "files": files,
    }
    (OUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_readme(manifest)
    print(f"Exported {len(files)} Tableau CSV files to {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
