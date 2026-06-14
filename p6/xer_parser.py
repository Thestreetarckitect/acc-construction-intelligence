"""
Primavera P6 XER File Parser
Parses .xer exports from P6 Professional or EPPM.
XER is tab-delimited; sections start with %T TABLENAME.

Key tables extracted:
  PROJECT  — project metadata
  WBS      — work breakdown structure
  TASK     — activities (dates, %, status)
  RSRC     — resources
  TASKRSRC — resource assignments
"""

from pathlib import Path
from collections import defaultdict
import csv, io


def parse_xer(path: str | Path) -> dict[str, list[dict]]:
    """Parse .xer file → dict of table_name → list of row dicts."""
    tables = {}
    current_table = None
    current_fields = []

    with open(path, encoding="cp1252", errors="replace") as f:
        for raw in f:
            line = raw.rstrip("\n\r")
            if line.startswith("%T"):
                current_table = line[3:].strip()
                tables[current_table] = []
                current_fields = []
            elif line.startswith("%F"):
                current_fields = line[3:].strip().split("\t")
            elif line.startswith("%R") and current_table and current_fields:
                values = line[3:].strip().split("\t")
                row = dict(zip(current_fields, values + [""] * (len(current_fields) - len(values))))
                tables[current_table].append(row)
            # %E = end of file, skip

    return tables


def build_wbs_map(tables: dict) -> dict[str, dict]:
    """wbs_id → {wbs_short_name, wbs_name, parent_wbs_id}"""
    return {w["wbs_id"]: w for w in tables.get("WBS", [])}


def get_activities(tables: dict) -> list[dict]:
    """
    Returns list of flattened activity dicts, WBS code resolved.
    Status codes: TK_NotStart, TK_Active, TK_Complete, TK_Suspend
    """
    wbs_map = build_wbs_map(tables)
    proj_map = {p["proj_id"]: p for p in tables.get("PROJECT", [])}

    rows = []
    for task in tables.get("TASK", []):
        wbs = wbs_map.get(task.get("wbs_id", ""), {})
        proj = proj_map.get(task.get("proj_id", ""), {})
        rows.append({
            "activity_id":       task.get("task_code", ""),
            "activity_name":     task.get("task_name", ""),
            "project_id":        task.get("proj_id", ""),
            "project_name":      proj.get("proj_short_name", ""),
            "wbs_id":            task.get("wbs_id", ""),
            "wbs_code":          wbs.get("wbs_short_name", ""),
            "wbs_name":          wbs.get("wbs_name", ""),
            "status":            task.get("status_code", ""),
            "pct_complete":      _float(task.get("phys_complete_pct", "0")),
            "planned_start":     _clean_date(task.get("target_start_date", "")),
            "planned_finish":    _clean_date(task.get("target_end_date", "")),
            "actual_start":      _clean_date(task.get("act_start_date", "")),
            "actual_finish":     _clean_date(task.get("act_end_date", "")),
            "early_start":       _clean_date(task.get("early_start_date", "")),
            "early_finish":      _clean_date(task.get("early_end_date", "")),
            "late_start":        _clean_date(task.get("late_start_date", "")),
            "late_finish":       _clean_date(task.get("late_end_date", "")),
            "duration_type":     task.get("duration_type", ""),
            "task_type":         task.get("task_type", ""),
            "total_float":       _float(task.get("total_float_hr_cnt", "0")),
            "free_float":        _float(task.get("free_float_hr_cnt", "0")),
            "is_critical":       _float(task.get("total_float_hr_cnt", "99")) <= 0,
            "is_milestone":      task.get("task_type", "") == "TT_Mile",
        })
    return rows


def get_resource_assignments(tables: dict) -> list[dict]:
    rsrc_map = {r["rsrc_id"]: r for r in tables.get("RSRC", [])}
    rows = []
    for tr in tables.get("TASKRSRC", []):
        rsrc = rsrc_map.get(tr.get("rsrc_id", ""), {})
        rows.append({
            "task_id":        tr.get("task_id", ""),
            "rsrc_id":        tr.get("rsrc_id", ""),
            "rsrc_name":      rsrc.get("rsrc_name", ""),
            "rsrc_type":      rsrc.get("rsrc_type", ""),
            "target_qty":     _float(tr.get("target_qty", "0")),
            "act_reg_qty":    _float(tr.get("act_reg_qty", "0")),
            "remain_qty":     _float(tr.get("remain_qty", "0")),
            "cost_per_qty":   _float(tr.get("cost_per_qty", "0")),
            "target_cost":    _float(tr.get("target_cost", "0")),
            "act_reg_cost":   _float(tr.get("act_reg_cost", "0")),
            "remain_cost":    _float(tr.get("remain_cost", "0")),
        })
    return rows


def _clean_date(val: str) -> str:
    """Strip time portion — P6 dates are 'YYYY-MM-DD HH:MM'"""
    return val.split(" ")[0] if val else ""


def _float(val: str) -> float:
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


def run(xer_path: str | Path) -> tuple[list[dict], list[dict]]:
    """Parse XER → (activities, resource_assignments)"""
    path = Path(xer_path)
    if not path.exists():
        raise FileNotFoundError(f"XER file not found: {path}")

    tables = parse_xer(path)
    print(f"Parsed tables: {list(tables.keys())}")

    activities = get_activities(tables)
    assignments = get_resource_assignments(tables)
    print(f"Activities: {len(activities)}")
    print(f"Resource assignments: {len(assignments)}")
    return activities, assignments


if __name__ == "__main__":
    import sys, json
    if len(sys.argv) < 2:
        print("Usage: python xer_parser.py <path/to/file.xer>")
        sys.exit(1)
    acts, _ = run(sys.argv[1])
    print(json.dumps(acts[:3], indent=2))
