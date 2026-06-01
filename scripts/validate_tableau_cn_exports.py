from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "tableau" / "中文可视化数据"
MANIFEST = OUT_DIR / "manifest.json"


def count_rows(path: Path) -> int:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return sum(1 for _ in csv.reader(stream)) - 1


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    print(f"folder={OUT_DIR}")
    print(f"files={len(manifest['files'])}")
    for item in manifest["files"]:
        path = OUT_DIR / item["file"]
        prefix = path.read_bytes()[:3]
        rows = count_rows(path)
        print(
            f"{item['file']}: rows={rows:,} bytes={path.stat().st_size:,} "
            f"utf8_bom={prefix == bytes([0xEF, 0xBB, 0xBF])}"
        )
        if rows != item["rows"]:
            raise RuntimeError(f"{path.name}: manifest rows {item['rows']} != actual rows {rows}")

    heatmap = OUT_DIR / "05_延误传播热力图.csv"
    with heatmap.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        weekday_values = {row["星期名称"] for _, row in zip(range(3000), reader)}
    print("heatmap_weekday_values=", sorted(weekday_values))
    if not weekday_values.issubset({"星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"}):
        raise RuntimeError("Heatmap weekday values are not fully localized to Chinese")

    airport_map = OUT_DIR / "02_机场可靠性地图.csv"
    missing_coordinates = 0
    total_rows = 0
    with airport_map.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            total_rows += 1
            if not row["纬度"] or not row["经度"]:
                missing_coordinates += 1
    print(f"airport_map_missing_coordinates={missing_coordinates:,}/{total_rows:,}")

    route_map = OUT_DIR / "03_航线网络与风险.csv"
    missing_route_coordinates = 0
    total_routes = 0
    with route_map.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            total_routes += 1
            if (
                not row["出发纬度"]
                or not row["出发经度"]
                or not row["到达纬度"]
                or not row["到达经度"]
            ):
                missing_route_coordinates += 1
    print(f"route_map_missing_coordinates={missing_route_coordinates:,}/{total_routes:,}")


if __name__ == "__main__":
    main()
