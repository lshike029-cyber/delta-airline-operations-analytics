from __future__ import annotations

import hashlib
import json
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "bts_ontime"
MANIFEST_PATH = OUT_DIR / "manifest.json"
BASE_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)
YEARS = range(2023, 2026)
MONTHS = range(1, 13)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_one(year: int, month: int) -> dict:
    url = BASE_URL.format(year=year, month=month)
    target = OUT_DIR / f"bts_ontime_{year}_{month:02d}.zip"
    tmp = target.with_suffix(".zip.part")

    if target.exists():
        try:
            with zipfile.ZipFile(target) as archive:
                members = archive.namelist()
            return {
                "year": year,
                "month": month,
                "url": url,
                "file": target.name,
                "bytes": target.stat().st_size,
                "sha256": sha256(target),
                "zip_members": members,
                "status": "existing",
            }
        except zipfile.BadZipFile:
            target.unlink()

    response = requests.get(url, timeout=180, stream=True)
    response.raise_for_status()
    with tmp.open("wb") as stream:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                stream.write(chunk)
    tmp.replace(target)

    with zipfile.ZipFile(target) as archive:
        members = archive.namelist()
        bad_member = archive.testzip()
    if bad_member:
        raise RuntimeError(f"Corrupt ZIP member in {target.name}: {bad_member}")

    return {
        "year": year,
        "month": month,
        "url": url,
        "file": target.name,
        "bytes": target.stat().st_size,
        "sha256": sha256(target),
        "zip_members": members,
        "status": "downloaded",
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.time()
    jobs = [(year, month) for year in YEARS for month in MONTHS]
    results = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(download_one, *job): job for job in jobs}
        for completed, future in enumerate(as_completed(futures), start=1):
            year, month = futures[future]
            result = future.result()
            results.append(result)
            size_mb = result["bytes"] / (1024 * 1024)
            print(
                f"[{completed:02d}/{len(jobs)}] "
                f"{year}-{month:02d} {result['status']} {size_mb:.1f} MB",
                flush=True,
            )

    results.sort(key=lambda item: (item["year"], item["month"]))
    manifest = {
        "source": "U.S. DOT Bureau of Transportation Statistics TranStats",
        "dataset": "On-Time Reporting Carrier On-Time Performance (1987-present)",
        "downloaded_at_epoch": time.time(),
        "year_range": [min(YEARS), max(YEARS)],
        "file_count": len(results),
        "total_bytes": sum(item["bytes"] for item in results),
        "elapsed_seconds": round(time.time() - started, 2),
        "files": results,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"Saved {len(results)} files, "
        f"{manifest['total_bytes'] / (1024 ** 3):.2f} GB compressed."
    )


if __name__ == "__main__":
    main()
