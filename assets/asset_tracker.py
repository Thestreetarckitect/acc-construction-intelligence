"""
Asset Tracker — ACC Assets API
Syncs all assets, their status, location, and category.
Output: data/output/assets.json + assets.csv
"""

import os, json, csv, sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import requests
from auth.aps_auth import headers

BASE    = "https://developer.api.autodesk.com"
PROJECT = os.getenv("ACC_PROJECT_ID", "")

OUT_DIR = Path(__file__).parent.parent / "data" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

ASSET_STATUSES = ["draft", "submitted", "approved", "rejected", "archived"]


def get_assets(project_id: str) -> list:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/assets/v1/projects/{project_clean}/assets"
    results, cursor = [], None
    while True:
        params = {"limit": 200}
        if cursor:
            params["cursor"] = cursor
        r = requests.get(url, headers=headers(), params=params, timeout=30)
        r.raise_for_status()
        page = r.json()
        results.extend(page.get("results", []))
        cursor = page.get("pagination", {}).get("cursor")
        if not cursor:
            break
    return results


def get_asset_categories(project_id: str) -> dict:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/assets/v1/projects/{project_clean}/asset-categories"
    r = requests.get(url, headers=headers(), timeout=15)
    r.raise_for_status()
    return {c["id"]: c["name"] for c in r.json().get("results", [])}


def flatten_asset(asset: dict, categories: dict) -> dict:
    """Flatten nested asset fields for CSV/Power BI."""
    location = asset.get("location") or {}
    return {
        "id": asset.get("id"),
        "barcode": asset.get("barcode", ""),
        "name": asset.get("name", ""),
        "status": asset.get("status", ""),
        "category_id": asset.get("categoryId", ""),
        "category_name": categories.get(asset.get("categoryId", ""), ""),
        "location_id": location.get("id", ""),
        "location_name": location.get("name", ""),
        "created_at": asset.get("createdAt", ""),
        "updated_at": asset.get("updatedAt", ""),
        "created_by": asset.get("createdBy", ""),
        "assigned_to": asset.get("assignedTo", ""),
        "description": asset.get("description", ""),
    }


def run(project_id: str = PROJECT):
    print(f"Project: {project_id}")
    categories = get_asset_categories(project_id)
    print(f"Categories: {len(categories)}")

    assets = get_assets(project_id)
    print(f"Assets: {len(assets)}")

    json_path = OUT_DIR / "assets.json"
    json_path.write_text(json.dumps(assets, indent=2))
    print(f"Wrote → {json_path}")

    rows = [flatten_asset(a, categories) for a in assets]
    csv_path = OUT_DIR / "assets.csv"
    if rows:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(f"Wrote → {csv_path}")

    # Status breakdown
    status_counts = {}
    for r in rows:
        s = r["status"]
        status_counts[s] = status_counts.get(s, 0) + 1
    print("Status breakdown:", status_counts)
    return assets


if __name__ == "__main__":
    pid = sys.argv[1] if len(sys.argv) > 1 else PROJECT
    run(pid)
