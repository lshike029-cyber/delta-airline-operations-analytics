from __future__ import annotations

import csv
import hashlib
import json
import time
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "noaa_weather"
MAP_PATH = OUT_DIR / "airport_station_map.csv"
BASE_URL = "https://www.ncei.noaa.gov/access/services/data/v1"
START_DATE = "2023-01-01"
END_DATE = "2025-12-31"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stations = list(csv.DictReader(MAP_PATH.open(encoding="utf-8")))
    session = requests.Session()
    results = []
    for index, station in enumerate(stations, start=1):
        iata = station["airport_iata"]
        station_id = station["station_id"]
        target = OUT_DIR / f"noaa_daily_{iata}_{START_DATE}_{END_DATE}.csv"
        params = {
            "dataset": "daily-summaries",
            "stations": station_id,
            "startDate": START_DATE,
            "endDate": END_DATE,
            "format": "csv",
            "includeAttributes": "false",
            "includeStationName": "true",
            "units": "standard",
        }
        if not target.exists():
            response = session.get(BASE_URL, params=params, timeout=180)
            response.raise_for_status()
            if not response.text.startswith('"STATION"'):
                raise RuntimeError(f"{iata}: unexpected NOAA response {response.text[:200]!r}")
            target.write_bytes(response.content)

        with target.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if not rows:
            raise RuntimeError(f"{iata}: NOAA returned no weather rows")
        results.append(
            {
                **station,
                "file": target.name,
                "rows": len(rows),
                "first_date": rows[0]["DATE"],
                "last_date": rows[-1]["DATE"],
                "noaa_station_name": rows[0]["NAME"],
                "bytes": target.stat().st_size,
                "sha256": sha256(target),
            }
        )
        print(
            f"[{index:02d}/{len(stations)}] {iata} {station_id} "
            f"rows={len(rows)} {rows[0]['DATE']}..{rows[-1]['DATE']}",
            flush=True,
        )

    manifest = {
        "source": "NOAA National Centers for Environmental Information",
        "dataset": "Daily Summaries",
        "endpoint": BASE_URL,
        "date_range": [START_DATE, END_DATE],
        "generated_at_epoch": time.time(),
        "airport_count": len(results),
        "total_rows": sum(item["rows"] for item in results),
        "files": results,
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Saved {manifest['total_rows']} daily airport weather rows.")


if __name__ == "__main__":
    main()
