from __future__ import annotations

import csv
import hashlib
import json
import time
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "reference"
URL = (
    "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
    "NTAD_Aviation_Facilities/FeatureServer/0/query"
)
PAGE_SIZE = 2000


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = OUT_DIR / "faa_ntad_aviation_facilities.geojson"
    csv_path = OUT_DIR / "faa_ntad_aviation_facilities.csv"
    features = []
    session = requests.Session()
    offset = 0
    while True:
        params = {
            "where": "1=1",
            "outFields": "*",
            "returnGeometry": "true",
            "outSR": "4326",
            "resultOffset": offset,
            "resultRecordCount": PAGE_SIZE,
            "f": "geojson",
        }
        response = session.get(URL, params=params, timeout=180)
        response.raise_for_status()
        page = response.json()
        batch = page.get("features", [])
        features.extend(batch)
        print(f"offset={offset} downloaded={len(batch)} total={len(features)}", flush=True)
        if len(batch) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

    collection = {"type": "FeatureCollection", "features": features}
    raw_path.write_text(json.dumps(collection), encoding="utf-8")

    property_names = sorted(
        {key for feature in features for key in feature.get("properties", {}).keys()}
    )
    fieldnames = property_names + ["GEOMETRY_LONGITUDE", "GEOMETRY_LATITUDE"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for feature in features:
            row = dict(feature.get("properties", {}))
            coordinates = (feature.get("geometry") or {}).get("coordinates", [None, None])
            row["GEOMETRY_LONGITUDE"] = coordinates[0]
            row["GEOMETRY_LATITUDE"] = coordinates[1]
            writer.writerow(row)

    manifest = {
        "source": "FAA / USDOT BTS National Transportation Atlas Database",
        "dataset": "Aviation Facilities",
        "endpoint": URL,
        "generated_at_epoch": time.time(),
        "feature_count": len(features),
        "files": [
            {"file": raw_path.name, "bytes": raw_path.stat().st_size, "sha256": sha256(raw_path)},
            {"file": csv_path.name, "bytes": csv_path.stat().st_size, "sha256": sha256(csv_path)},
        ],
    }
    (OUT_DIR / "faa_airports_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Saved {len(features)} FAA aviation facilities.")


if __name__ == "__main__":
    main()
