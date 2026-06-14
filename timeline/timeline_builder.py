"""
4D/5D Timeline Builder — ACC Schedule + Cost APIs
Merges schedule activities with cost breakdown structure (CBS).
Output:
  data/output/schedule.csv       — 4D: activities with planned/actual dates
  data/output/cost_breakdown.csv — 5D: cost items with budget/forecast/actual
  data/output/timeline_merged.csv — joined on WBS code for Power BI Gantt
"""

import os, json, csv, sys
from pathlib import Path
from datetime import datetime
sys.path.append(str(Path(__file__).parent.parent))

import requests
from auth.aps_auth import headers

BASE    = "https://developer.api.autodesk.com"
PROJECT = os.getenv("ACC_PROJECT_ID", "")

OUT_DIR = Path(__file__).parent.parent / "data" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ── Schedule ──────────────────────────────────────────────────────────────────

def get_schedules(project_id: str) -> list:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/schedule/v1/projects/{project_clean}/schedules"
    r = requests.get(url, headers=headers(), timeout=15)
    r.raise_for_status()
    return r.json().get("results", [])


def get_schedule_activities(project_id: str, schedule_id: str) -> list:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/schedule/v1/projects/{project_clean}/schedules/{schedule_id}/activities"
    results, offset = [], 0
    while True:
        r = requests.get(url, headers=headers(), params={"limit": 200, "offset": offset}, timeout=30)
        r.raise_for_status()
        page = r.json()
        batch = page.get("results", [])
        results.extend(batch)
        if offset + len(batch) >= page.get("pagination", {}).get("totalResults", 0):
            break
        offset += len(batch)
    return results


def flatten_activity(act: dict) -> dict:
    planned = act.get("plannedDates", {}) or {}
    actual  = act.get("actualDates", {})  or {}
    return {
        "activity_id":    act.get("id"),
        "name":           act.get("name", ""),
        "wbs_code":       act.get("wbsCode", ""),
        "status":         act.get("status", ""),
        "percent_complete": act.get("percentComplete", 0),
        "planned_start":  planned.get("start", ""),
        "planned_finish": planned.get("finish", ""),
        "actual_start":   actual.get("start", ""),
        "actual_finish":  actual.get("finish", ""),
        "duration_days":  act.get("duration", {}).get("planned", "") if isinstance(act.get("duration"), dict) else "",
        "is_critical":    act.get("isCritical", False),
        "is_milestone":   act.get("isMilestone", False),
    }


# ── Cost ──────────────────────────────────────────────────────────────────────

def get_cost_contracts(project_id: str) -> list:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/cost/v1/projects/{project_clean}/contracts"
    r = requests.get(url, headers=headers(), timeout=15)
    r.raise_for_status()
    return r.json().get("results", [])


def get_budget_items(project_id: str) -> list:
    project_clean = project_id.lstrip("b.")
    url = f"{BASE}/construction/cost/v1/projects/{project_clean}/budgets"
    results, offset = [], 0
    while True:
        r = requests.get(url, headers=headers(), params={"limit": 200, "offset": offset}, timeout=30)
        r.raise_for_status()
        page = r.json()
        batch = page.get("results", [])
        results.extend(batch)
        if offset + len(batch) >= page.get("pagination", {}).get("totalResults", 0):
            break
        offset += len(batch)
    return results


def flatten_budget(item: dict) -> dict:
    return {
        "budget_id":      item.get("id"),
        "code":           item.get("code", ""),
        "name":           item.get("name", ""),
        "wbs_code":       item.get("wbsCode", ""),
        "budget_amount":  item.get("budgetAmount", 0),
        "forecast_amount": item.get("forecastAmount", 0),
        "actual_amount":  item.get("actualAmount", 0),
        "committed_amount": item.get("committedAmount", 0),
        "variance":       (item.get("budgetAmount") or 0) - (item.get("forecastAmount") or 0),
        "currency":       item.get("currency", "USD"),
    }


# ── Merge & write ─────────────────────────────────────────────────────────────

def run(project_id: str = PROJECT):
    print(f"Project: {project_id}")

    # Schedule
    schedules = get_schedules(project_id)
    print(f"Schedules: {len(schedules)}")
    all_activities = []
    for sched in schedules:
        acts = get_schedule_activities(project_id, sched["id"])
        all_activities.extend([{**flatten_activity(a), "schedule_name": sched.get("name", "")} for a in acts])
    print(f"Activities: {len(all_activities)}")

    sched_csv = OUT_DIR / "schedule.csv"
    if all_activities:
        with open(sched_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(all_activities[0].keys()))
            w.writeheader()
            w.writerows(all_activities)
    print(f"Wrote → {sched_csv}")

    # Cost
    budgets = get_budget_items(project_id)
    print(f"Budget items: {len(budgets)}")
    budget_rows = [flatten_budget(b) for b in budgets]
    cost_csv = OUT_DIR / "cost_breakdown.csv"
    if budget_rows:
        with open(cost_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(budget_rows[0].keys()))
            w.writeheader()
            w.writerows(budget_rows)
    print(f"Wrote → {cost_csv}")

    # Merge on wbs_code for 4D/5D
    budget_by_wbs = {r["wbs_code"]: r for r in budget_rows if r["wbs_code"]}
    merged = []
    for act in all_activities:
        cost = budget_by_wbs.get(act.get("wbs_code", ""), {})
        merged.append({**act, **{f"cost_{k}": v for k, v in cost.items()}})

    merged_csv = OUT_DIR / "timeline_merged.csv"
    if merged:
        with open(merged_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(merged[0].keys()), extrasaction="ignore")
            w.writeheader()
            w.writerows(merged)
    print(f"Wrote merged 4D/5D → {merged_csv}")
    return merged


if __name__ == "__main__":
    pid = sys.argv[1] if len(sys.argv) > 1 else PROJECT
    run(pid)
