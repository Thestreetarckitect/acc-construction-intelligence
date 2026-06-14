"""
4D Timeline Builder — P6 + ACC Model Integration
Merges P6 activities (from XER or REST API) with BIM element IDs
from the APS Model Derivative linker.

Outputs:
  data/output/p6_activities.csv       — flat P6 schedule
  data/output/4d_timeline.json        — activities + linked model element IDs
  data/output/4d_timeline_flat.csv    — one row per activity (element IDs as pipe list)
  data/output/4d_element_map.json     — activity_id → [dbid] for viewer use

Usage:
  python p6/timeline_4d.py --xer path/to/schedule.xer
  python p6/timeline_4d.py --api [p6_project_id]
  python p6/timeline_4d.py --xer schedule.xer --model   (also runs model linker)
"""

import os, sys, json, csv, argparse
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

OUT_DIR = Path(__file__).parent.parent / "data" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def write_csv(rows: list[dict], path: Path):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def merge_with_model(activities: list[dict], model_links: list[dict]) -> list[dict]:
    """
    Join activities to model elements on activity_id OR wbs_code.
    Returns enriched activity list with 'model_elements' list added.
    """
    # Build lookup: activity_id → [links], wbs_code → [links]
    by_activity: dict[str, list[dict]] = {}
    by_wbs:      dict[str, list[dict]] = {}
    for link in model_links:
        if link.get("activity_id"):
            by_activity.setdefault(link["activity_id"], []).append(link)
        if link.get("wbs_code"):
            by_wbs.setdefault(link["wbs_code"], []).append(link)

    enriched = []
    for act in activities:
        aid  = act.get("activity_id", "")
        wbs  = act.get("wbs_code", "")
        links = by_activity.get(aid, []) or by_wbs.get(wbs, [])
        enriched.append({
            **act,
            "model_element_count": len(links),
            "model_dbids":         "|".join(str(l["dbid"]) for l in links),
            "model_names":         "|".join(l["name"] for l in links)[:500],
        })
    return enriched


def run(
    xer_path: str | None = None,
    use_api:  bool = False,
    p6_project_id: str | None = None,
    run_model_linker: bool = False,
):
    activities: list[dict] = []
    resource_assignments: list[dict] = []

    # ── Source: XER file ──────────────────────────────────────────────────────
    if xer_path:
        from p6.xer_parser import run as parse_xer
        activities, resource_assignments = parse_xer(xer_path)

    # ── Source: P6 EPPM REST API ───────────────────────────────────────────────
    elif use_api:
        from p6.p6_api import run as p6_run
        pid = p6_project_id or os.getenv("P6_PROJECT_ID", "")
        activities, resource_assignments = p6_run(pid)

    else:
        raise ValueError("Specify --xer <file> or --api")

    # ── Write flat P6 CSV ──────────────────────────────────────────────────────
    csv_path = OUT_DIR / "p6_activities.csv"
    write_csv(activities, csv_path)
    print(f"Wrote {len(activities)} activities → {csv_path}")

    # ── Critical path summary ──────────────────────────────────────────────────
    critical = [a for a in activities if a.get("is_critical")]
    milestones = [a for a in activities if a.get("is_milestone")]
    not_started = [a for a in activities if "notstart" in str(a.get("status", "")).lower()]
    print(f"Critical: {len(critical)}  Milestones: {len(milestones)}  Not started: {len(not_started)}")

    # ── Model integration ──────────────────────────────────────────────────────
    model_links: list[dict] = []
    if run_model_linker:
        from model.model_linker import run as link_model, build_activity_element_map
        model_links = link_model()
    else:
        # Try loading previously cached links
        cache = OUT_DIR / "model_links.json"
        if cache.exists():
            model_links = json.loads(cache.read_text())
            print(f"Loaded {len(model_links)} model links from cache")

    enriched = merge_with_model(activities, model_links)

    # ── 4D JSON (full, for viewer / API use) ──────────────────────────────────
    json_out = OUT_DIR / "4d_timeline.json"
    json_out.write_text(json.dumps(enriched, indent=2))
    print(f"Wrote 4D timeline → {json_out}")

    # ── 4D flat CSV (for Power BI Gantt) ──────────────────────────────────────
    csv_4d = OUT_DIR / "4d_timeline_flat.csv"
    write_csv(enriched, csv_4d)
    print(f"Wrote 4D flat CSV → {csv_4d}")

    # ── Element map JSON (activity_id → [dbid, …]) for viewer coloring ────────
    element_map: dict[str, list] = {}
    for act in enriched:
        dbids_raw = act.get("model_dbids", "")
        if dbids_raw:
            dbids = [int(x) for x in dbids_raw.split("|") if x.strip()]
            element_map[act["activity_id"]] = dbids

    map_out = OUT_DIR / "4d_element_map.json"
    map_out.write_text(json.dumps(element_map, indent=2))
    print(f"Wrote element map → {map_out}  ({len(element_map)} linked activities)")

    return enriched, element_map


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="4D Timeline: P6 + ACC Model")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--xer",  help="Path to .xer file")
    group.add_argument("--api",  action="store_true", help="Use P6 EPPM REST API")
    parser.add_argument("--project", help="P6 project ObjectId (REST API only)")
    parser.add_argument("--model", action="store_true",
                        help="Run APS model linker to refresh element mapping")
    args = parser.parse_args()

    run(
        xer_path=args.xer,
        use_api=args.api,
        p6_project_id=args.project,
        run_model_linker=args.model,
    )
