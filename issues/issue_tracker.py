"""
Issue Tracker — ACC Issues API v2
Pulls all issues, comments, attachments metadata, and assignees.
Output: data/output/issues.json + issues.csv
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


def get_issues(project_id: str, filters: dict = None) -> list:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/issues/v2/projects/{project_clean}/issues"
    results, offset = [], 0
    base_params = {"limit": 100, **(filters or {})}
    while True:
        r = requests.get(url, headers=headers(), params={**base_params, "offset": offset}, timeout=30)
        r.raise_for_status()
        page = r.json()
        batch = page.get("results", [])
        results.extend(batch)
        pagination = page.get("pagination", {})
        if offset + len(batch) >= pagination.get("totalResults", 0):
            break
        offset += len(batch)
    return results


def get_issue_types(project_id: str) -> dict:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/issues/v2/projects/{project_clean}/issue-types"
    r = requests.get(url, headers=headers(), timeout=15)
    r.raise_for_status()
    return {t["id"]: t["title"] for t in r.json().get("results", [])}


def flatten_issue(issue: dict, type_map: dict) -> dict:
    assignees = issue.get("assignedTo", []) or []
    if isinstance(assignees, str):
        assignees = [assignees]
    return {
        "id": issue.get("id"),
        "display_id": issue.get("displayId", ""),
        "title": issue.get("title", ""),
        "status": issue.get("status", ""),
        "type_id": issue.get("issueTypeId", ""),
        "type_name": type_map.get(issue.get("issueTypeId", ""), ""),
        "priority": issue.get("priority", ""),
        "due_date": issue.get("dueDate", ""),
        "created_at": issue.get("createdAt", ""),
        "updated_at": issue.get("updatedAt", ""),
        "created_by": issue.get("createdBy", ""),
        "assigned_to": "|".join(assignees) if assignees else "",
        "root_cause": issue.get("rootCause", ""),
        "description": (issue.get("description") or "")[:300],
        "comment_count": issue.get("commentCount", 0),
        "attachment_count": issue.get("attachmentCount", 0),
        "location_description": issue.get("locationDescription", ""),
        "linked_document_count": len(issue.get("linkedDocuments", []) or []),
    }


def run(project_id: str = PROJECT, status_filter: str = None):
    print(f"Project: {project_id}")
    type_map = get_issue_types(project_id)
    print(f"Issue types: {len(type_map)}")

    filters = {}
    if status_filter:
        filters["filter[status]"] = status_filter

    issues = get_issues(project_id, filters)
    print(f"Issues: {len(issues)}")

    json_path = OUT_DIR / "issues.json"
    json_path.write_text(json.dumps(issues, indent=2))

    rows = [flatten_issue(i, type_map) for i in issues]
    csv_path = OUT_DIR / "issues.csv"
    if rows:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(f"Wrote {len(rows)} issues → {csv_path}")

    status_counts = {}
    for row in rows:
        s = row["status"]
        status_counts[s] = status_counts.get(s, 0) + 1
    print("Status breakdown:", status_counts)
    return issues


if __name__ == "__main__":
    pid = sys.argv[1] if len(sys.argv) > 1 else PROJECT
    status = sys.argv[2] if len(sys.argv) > 2 else None
    run(pid, status)
