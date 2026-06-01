from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "sec_financials"
COMPANIES = {
    "DAL": {"cik": "0000027904", "company": "Delta Air Lines, Inc."},
    "AAL": {"cik": "0000006201", "company": "American Airlines Group Inc."},
    "UAL": {"cik": "0000100517", "company": "United Airlines Holdings, Inc."},
    "LUV": {"cik": "0000092380", "company": "Southwest Airlines Co."},
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    # SEC asks automated clients to identify themselves.
    session.headers["User-Agent"] = "DeltaAirlineOpsPortfolio project-contact@example.com"
    results = []
    for ticker, company in COMPANIES.items():
        cik = company["cik"]
        target = OUT_DIR / f"sec_companyfacts_{ticker}_{cik}.json"
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        if not target.exists():
            response = session.get(url, timeout=180)
            response.raise_for_status()
            target.write_bytes(response.content)
            time.sleep(0.15)
        parsed = json.loads(target.read_text(encoding="utf-8"))
        results.append(
            {
                "ticker": ticker,
                **company,
                "file": target.name,
                "url": url,
                "entity_name": parsed.get("entityName"),
                "facts_taxonomies": sorted(parsed.get("facts", {}).keys()),
                "bytes": target.stat().st_size,
                "sha256": sha256(target),
            }
        )
        print(f"{ticker}: {parsed.get('entityName')} {target.stat().st_size / 1024:.1f} KB")

    manifest = {
        "source": "U.S. Securities and Exchange Commission EDGAR Company Facts API",
        "generated_at_epoch": time.time(),
        "companies": results,
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
