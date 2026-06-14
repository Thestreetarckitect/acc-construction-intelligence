"""
Primavera P6 EPPM REST API Connector
Requires P6 EPPM 18.8+ with REST services enabled.

Set in .env:
  P6_BASE_URL   = https://your-p6-server/p6ws/restapi
  P6_USERNAME   = admin
  P6_PASSWORD   = password
  P6_PROJECT_ID = 12345  (internal P6 project ObjectId)
"""

import os, sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import requests
from dotenv import load_dotenv
load_dotenv()

BASE_URL   = os.getenv("P6_BASE_URL", "").rstrip("/")
USERNAME   = os.getenv("P6_USERNAME", "")
PASSWORD   = os.getenv("P6_PASSWORD", "")
PROJECT_ID = os.getenv("P6_PROJECT_ID", "")

# P6 REST fields to fetch for activities
ACTIVITY_FIELDS = ",".join([
    "ObjectId", "Id", "Name", "WBSObjectId", "WBSPath", "ProjectObjectId",
    "Status", "PercentComplete", "PhysicalPercentComplete",
    "PlannedStartDate", "PlannedFinishDate",
    "ActualStartDate", "ActualFinishDate",
    "EarlyStartDate", "EarlyFinishDate",
    "LateStartDate", "LateFinishDate",
    "TotalFloat", "FreeFloat", "IsCritical", "Type",
    "PlannedDuration", "ActualDuration", "RemainingDuration",
    "PrimaryResourceId", "CalendarObjectId",
])

WBS_FIELDS = ",".join([
    "ObjectId", "Code", "Name", "ParentObjectId", "ProjectObjectId",
    "SequenceNumber", "Status",
])

RESOURCE_FIELDS = ",".join([
    "ActivityObjectId", "ResourceId", "ResourceName", "ResourceType",
    "PlannedUnits", "ActualRegularUnits", "RemainingUnits",
    "PlannedCost", "ActualRegularCost", "RemainingCost",
    "PlannedLaborCost", "ActualLaborCost",
])


class P6Client:
    def __init__(self, base_url=BASE_URL, username=USERNAME, password=PASSWORD):
        self.base = base_url
        self.session = requests.Session()
        self.session.auth = (username, password)
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

    def _get(self, endpoint: str, params: dict = None) -> list | dict:
        url = f"{self.base}/{endpoint.lstrip('/')}"
        r = self.session.get(url, params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def get_projects(self) -> list[dict]:
        return self._get("project", {"Fields": "ObjectId,Id,Name,Status,PlannedStartDate,DataDate"})

    def get_wbs(self, project_id: str = PROJECT_ID) -> list[dict]:
        return self._get("wbs", {
            "Fields": WBS_FIELDS,
            "Filter": f"ProjectObjectId = {project_id}",
        })

    def get_activities(self, project_id: str = PROJECT_ID) -> list[dict]:
        """Paginated fetch — P6 REST default page size is 100."""
        results, offset = [], 0
        while True:
            batch = self._get("activity", {
                "Fields": ACTIVITY_FIELDS,
                "Filter": f"ProjectObjectId = {project_id}",
                "Offset": offset,
                "Limit": 500,
            })
            if not batch:
                break
            results.extend(batch if isinstance(batch, list) else [batch])
            if len(batch) < 500:
                break
            offset += len(batch)
        return results

    def get_resource_assignments(self, project_id: str = PROJECT_ID) -> list[dict]:
        results, offset = [], 0
        while True:
            batch = self._get("resourceassignment", {
                "Fields": RESOURCE_FIELDS,
                "Filter": f"ProjectObjectId = {project_id}",
                "Offset": offset,
                "Limit": 500,
            })
            if not batch:
                break
            results.extend(batch if isinstance(batch, list) else [batch])
            if len(batch) < 500:
                break
            offset += len(batch)
        return results


def flatten_activity(act: dict, wbs_map: dict) -> dict:
    wbs = wbs_map.get(act.get("WBSObjectId"), {})
    return {
        "activity_id":    act.get("Id", ""),
        "activity_name":  act.get("Name", ""),
        "object_id":      act.get("ObjectId"),
        "wbs_code":       wbs.get("Code", act.get("WBSPath", "")),
        "wbs_name":       wbs.get("Name", ""),
        "status":         act.get("Status", ""),
        "pct_complete":   act.get("PhysicalPercentComplete") or act.get("PercentComplete", 0),
        "planned_start":  _d(act.get("PlannedStartDate")),
        "planned_finish": _d(act.get("PlannedFinishDate")),
        "actual_start":   _d(act.get("ActualStartDate")),
        "actual_finish":  _d(act.get("ActualFinishDate")),
        "early_start":    _d(act.get("EarlyStartDate")),
        "early_finish":   _d(act.get("EarlyFinishDate")),
        "late_start":     _d(act.get("LateStartDate")),
        "late_finish":    _d(act.get("LateFinishDate")),
        "total_float":    act.get("TotalFloat", 0),
        "free_float":     act.get("FreeFloat", 0),
        "is_critical":    act.get("IsCritical", False),
        "is_milestone":   act.get("Type", "") == "MilestoneFinish",
        "planned_duration_days": act.get("PlannedDuration", 0),
        "actual_duration_days":  act.get("ActualDuration", 0),
        "remaining_duration_days": act.get("RemainingDuration", 0),
    }


def _d(val) -> str:
    """Normalize P6 date string — strips trailing time if present."""
    if not val:
        return ""
    return str(val).split("T")[0]


def run(project_id: str = PROJECT_ID) -> tuple[list[dict], list[dict]]:
    if not BASE_URL:
        raise EnvironmentError("P6_BASE_URL not set in .env")

    client = P6Client()
    print(f"P6 project: {project_id}")

    wbs_list = client.get_wbs(project_id)
    wbs_map = {w["ObjectId"]: w for w in wbs_list}
    print(f"WBS nodes: {len(wbs_list)}")

    raw_acts = client.get_activities(project_id)
    activities = [flatten_activity(a, wbs_map) for a in raw_acts]
    print(f"Activities: {len(activities)}")

    assignments = client.get_resource_assignments(project_id)
    print(f"Resource assignments: {len(assignments)}")
    return activities, assignments


if __name__ == "__main__":
    import sys
    pid = sys.argv[1] if len(sys.argv) > 1 else PROJECT_ID
    acts, _ = run(pid)
    import json
    print(json.dumps(acts[:2], indent=2))
