"""
Clash Extractor — ACC Model Coordination API
Pulls all clash groups, statuses, and element pairs for a project.
Output: data/output/clashes.json + clash_summary.csv
"""

import os, json, csv, sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import requests
from auth.aps_auth import headers

BASE = "https://developer.api.autodesk.com"
HUB    = os.getenv("ACC_HUB_ID", "")
PROJECT = os.getenv("ACC_PROJECT_ID", "")

OUT_DIR = Path(__file__).parent.parent / "data" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_clash_tests(container_id: str) -> list:
    url = f"{BASE}/construction/clash/v1/containers/{container_id}/clash-jobs"
    r = requests.get(url, headers=headers(), timeout=30)
    r.raise_for_status()
    return r.json().get("results", [])


def get_clash_groups(container_id: str, clash_job_id: str) -> list:
    url = f"{BASE}/construction/clash/v1/containers/{container_id}/clash-jobs/{clash_job_id}/clash-groups"
    results, offset = [], 0
    while True:
        r = requests.get(url, headers=headers(), params={"limit": 100, "offset": offset}, timeout=30)
        r.raise_for_status()
        page = r.json()
        batch = page.get("results", [])
        results.extend(batch)
        if len(results) >= page.get("pagination", {}).get("totalResults", 0):
            break
        offset += len(batch)
    return results


def get_clashes(container_id: str, clash_job_id: str) -> list:
    url = f"{BASE}/construction/clash/v1/containers/{container_id}/clash-jobs/{clash_job_id}/clashes"
    results, offset = [], 0
    while True:
        r = requests.get(url, headers=headers(), params={"limit": 200, "offset": offset}, timeout=30)
        r.raise_for_status()
        page = r.json()
        batch = page.get("results", [])
        results.extend(batch)
        if len(results) >= page.get("pagination", {}).get("totalResults", 0):
            break
        offset += len(batch)
    return results


def get_model_coordination_container(project_id: str) -> str:
    """Resolve the clash container ID from the ACC project."""
    url = f"{BASE}/construction/modelcoordination/v2/projects/{project_id.lstrip('b.')}/coordinationspaces"
    r = requests.get(url, headers=headers(), timeout=15)
    r.raise_for_status()
    spaces = r.json().get("results", [])
    if not spaces:
        raise ValueError("No coordination spaces found for project")
    return spaces[0]["containerId"]


def run(project_id: str = PROJECT):
    print(f"Project: {project_id}")
    container_id = get_model_coordination_container(project_id)
    print(f"Container: {container_id}")

    tests = get_clash_tests(container_id)
    print(f"Clash tests found: {len(tests)}")

    all_clashes, summary_rows = [], []

    for test in tests:
        job_id = test["id"]
        groups = get_clash_groups(container_id, job_id)
        clashes = get_clashes(container_id, job_id)

        status_counts = {}
        for c in clashes:
            s = c.get("status", "unknown")
            status_counts[s] = status_counts.get(s, 0) + 1

        summary_rows.append({
            "test_id": job_id,
            "test_name": test.get("name", ""),
            "status": test.get("status", ""),
            "total_clashes": len(clashes),
            "groups": len(groups),
            **{f"status_{k}": v for k, v in status_counts.items()},
        })
        all_clashes.extend([{**c, "test_id": job_id, "test_name": test.get("name", "")} for c in clashes])

    # Write JSON
    json_path = OUT_DIR / "clashes.json"
    json_path.write_text(json.dumps(all_clashes, indent=2))
    print(f"Wrote {len(all_clashes)} clashes → {json_path}")

    # Write summary CSV
    csv_path = OUT_DIR / "clash_summary.csv"
    if summary_rows:
        fieldnames = list(summary_rows[0].keys())
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            w.writeheader()
            w.writerows(summary_rows)
    print(f"Wrote clash summary → {csv_path}")
    return all_clashes


if __name__ == "__main__":
    pid = sys.argv[1] if len(sys.argv) > 1 else PROJECT
    run(pid)
