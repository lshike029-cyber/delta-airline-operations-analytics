from __future__ import annotations

import hashlib
import json
import re
import time
import zipfile
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

DATASETS = {
    "bts_capacity": {
        "url": (
            "https://www.transtats.bts.gov/DL_SelectFields.aspx"
            "?QO_fu146_anzr=Nv4+Pn44vr45&gnoyr_VQ=FIM"
        ),
        "years": [2023, 2024, 2025],
        "fields": [
            "DEPARTURES_SCHEDULED",
            "DEPARTURES_PERFORMED",
            "SEATS",
            "PASSENGERS",
            "DISTANCE",
            "UNIQUE_CARRIER",
            "UNIQUE_CARRIER_NAME",
            "ORIGIN_AIRPORT_ID",
            "ORIGIN",
            "ORIGIN_CITY_NAME",
            "ORIGIN_STATE_ABR",
            "DEST_AIRPORT_ID",
            "DEST",
            "DEST_CITY_NAME",
            "DEST_STATE_ABR",
            "AIRCRAFT_TYPE",
            "YEAR",
            "QUARTER",
            "MONTH",
            "CLASS",
        ],
    },
    "bts_service_quality": {
        "url": (
            "https://www.transtats.bts.gov/DL_SelectFields.aspx"
            "?QO_fu146_anzr=Zv5un0qyrq+Onttntr&gnoyr_VQ=GGD"
        ),
        "years": [2023, 2024, 2025],
        "fields": [
            "YEAR",
            "MONTH",
            "QUARTER",
            "AIRLINE_ID",
            "CARRIER",
            "CARRIER_NAME",
            "UNIQUE_CARRIER",
            "UNIQUE_CARRIER_NAME",
            "PASSENGERS",
            "MISHANDLED_BAGGAGE",
            "ENPLANED_BAGGAGE",
            "MISHANDLED_WCHR_SCTR",
            "ENPLANED_WCHR_SCTR",
            "FORM_TYPE",
        ],
    },
}


def hidden_field(html: str, name: str) -> str:
    pattern = rf'<input[^>]+name="{re.escape(name)}"[^>]+value="([^"]*)"'
    match = re.search(pattern, html, re.IGNORECASE)
    if not match:
        raise RuntimeError(f"Missing hidden field: {name}")
    return match.group(1)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_zip(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"{path.name}: corrupt ZIP member {bad}")
        members = archive.namelist()
    return members


def download_export(dataset: str, config: dict, year: int) -> dict:
    out_dir = RAW / dataset
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{dataset}_{year}.zip"
    if target.exists():
        return {
            "year": year,
            "file": target.name,
            "bytes": target.stat().st_size,
            "sha256": sha256(target),
            "zip_members": validate_zip(target),
            "status": "existing",
        }

    session = requests.Session()
    page = session.get(config["url"], timeout=120)
    page.raise_for_status()
    payload = {
        "__VIEWSTATE": hidden_field(page.text, "__VIEWSTATE"),
        "__VIEWSTATEGENERATOR": hidden_field(page.text, "__VIEWSTATEGENERATOR"),
        "__EVENTVALIDATION": hidden_field(page.text, "__EVENTVALIDATION"),
        "cboGeography": "All",
        "cboYear": str(year),
        "cboPeriod": "All",
        "chkDownloadZip": "on",
        "btnDownload": "Download",
    }
    for field in config["fields"]:
        payload[field] = "on"

    response = session.post(config["url"], data=payload, timeout=600)
    response.raise_for_status()
    if not response.content.startswith(b"PK"):
        preview = response.text[:500].replace("\n", " ")
        raise RuntimeError(f"{dataset} {year}: expected ZIP response, got {preview!r}")
    target.write_bytes(response.content)
    return {
        "year": year,
        "file": target.name,
        "bytes": target.stat().st_size,
        "sha256": sha256(target),
        "zip_members": validate_zip(target),
        "status": "downloaded",
    }


def main() -> None:
    for dataset, config in DATASETS.items():
        started = time.time()
        results = []
        print(f"Downloading {dataset}", flush=True)
        for year in config["years"]:
            result = download_export(dataset, config, year)
            results.append(result)
            print(
                f"  {year}: {result['status']} "
                f"{result['bytes'] / (1024 * 1024):.2f} MB",
                flush=True,
            )
        manifest = {
            "source": "U.S. DOT Bureau of Transportation Statistics TranStats",
            "dataset": dataset,
            "years": config["years"],
            "fields": config["fields"],
            "elapsed_seconds": round(time.time() - started, 2),
            "files": results,
        }
        manifest_path = RAW / dataset / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"Saved manifest: {manifest_path}", flush=True)


if __name__ == "__main__":
    main()
