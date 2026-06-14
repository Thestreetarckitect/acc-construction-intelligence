# ACC Construction Intelligence

Python data pipeline for Autodesk Construction Cloud (ACC) — pulls clash detection, asset tracking, issues, and 4D/5D schedule+cost data via the APS APIs and outputs CSVs ready for Power BI.

## Modules

| Module | API | Output |
|--------|-----|--------|
| `clash/` | ACC Model Coordination v2 + Clash v1 | `clash_summary.csv`, `clashes.json` |
| `assets/` | ACC Assets v1 | `assets.csv`, `assets.json` |
| `issues/` | ACC Issues v2 | `issues.csv`, `issues.json` |
| `timeline/` | ACC Schedule v1 + Cost v1 | `schedule.csv`, `cost_breakdown.csv`, `timeline_merged.csv` |
| `powerbi/` | Power Query M connector | Load CSVs into Power BI |

## Setup

```bash
# 1. Clone and install deps
pip install -r requirements.txt

# 2. Configure credentials
cp .env.example .env
# Edit .env — add your APS_CLIENT_ID, APS_CLIENT_SECRET, ACC_PROJECT_ID

# 3. Run full sync
python scripts/sync_all.py
```

## APS Credentials

1. Create an app at [Autodesk Platform Services](https://aps.autodesk.com)
2. Enable scopes: `data:read data:write data:create account:read`
3. Add `APS_CLIENT_ID` and `APS_CLIENT_SECRET` to `.env`
4. Get your ACC Hub/Project IDs from the ACC Admin portal URL or via the Data Management API

## Individual Modules

```bash
# Run each extractor standalone
python clash/clash_extractor.py   [project_id]
python assets/asset_tracker.py    [project_id]
python issues/issue_tracker.py    [project_id] [status_filter]
python timeline/timeline_builder.py [project_id]
```

## Power BI

See [`powerbi/README_POWERBI.md`](powerbi/README_POWERBI.md) for dashboard setup, recommended visuals (Gantt, waterfall, clash heatmap), and refresh scheduling.

## Repo Structure

```
acc-construction-intelligence/
├── auth/           APS 2-legged OAuth (shared token cache)
├── clash/          Model coordination + clash extraction
├── assets/         Asset register sync
├── issues/         Issues tracking (v2 API)
├── timeline/       4D schedule + 5D cost merge
├── powerbi/        Power Query M connector + setup guide
├── scripts/        sync_all.py orchestrator
├── data/output/    Generated CSVs (git-ignored)
├── .env.example    Credentials template
└── requirements.txt
```
