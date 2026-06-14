# ACC Construction Intelligence

Python data pipeline for Autodesk Construction Cloud (ACC) with Primavera P6 4D model integration. Pulls clash detection, asset tracking, issues, 4D/5D schedule+cost, and links P6 activities to BIM elements via APS Model Derivative.

## Modules

| Module | Source | Output |
|--------|--------|--------|
| `clash/` | ACC Model Coordination v2 + Clash v1 | `clash_summary.csv`, `clashes.json` |
| `assets/` | ACC Assets v1 | `assets.csv`, `assets.json` |
| `issues/` | ACC Issues v2 | `issues.csv`, `issues.json` |
| `timeline/` | ACC Schedule v1 + Cost v1 | `schedule.csv`, `cost_breakdown.csv`, `timeline_merged.csv` |
| `p6/xer_parser.py` | Primavera P6 .xer file | parsed activities + resource assignments |
| `p6/p6_api.py` | P6 EPPM REST API | same as XER, live from server |
| `p6/timeline_4d.py` | P6 + model link merge | `p6_activities.csv`, `4d_timeline.json`, `4d_element_map.json` |
| `model/model_linker.py` | APS Model Derivative API | `model_links.json` (dbid ↔ ActivityId/WBSCode) |
| `powerbi/` | Power Query M connector | Load all CSVs into Power BI |

## Setup

```bash
# 1. Clone and install deps
pip install -r requirements.txt

# 2. Configure credentials
cp .env.example .env
# Fill: APS_CLIENT_ID, APS_CLIENT_SECRET, ACC_PROJECT_ID, ACC_MODEL_URN
# Optional P6: P6_BASE_URL, P6_USERNAME, P6_PASSWORD, P6_PROJECT_ID

# 3. Run ACC sync only
python scripts/sync_all.py

# 4. Run with P6 XER 4D (exported from P6 Pro or EPPM)
python scripts/sync_all.py --xer path/to/schedule.xer

# 5. Run with P6 REST API
python scripts/sync_all.py --p6api

# 6. Include BIM model element linking (needs ACC_MODEL_URN in .env)
python scripts/sync_all.py --xer schedule.xer --model
```

## P6 Model Integration — How It Works

```
P6 Activity (A1000, WBS: 1.2.3)
        │
        │  match on ActivityId param
        │  or WBSCode param
        ▼
BIM Element (Revit dbid 12345, "Concrete Column L3")
        │
        ▼
4d_element_map.json  →  { "A1000": [12345, 12346, 12347] }
```

**Revit setup:** Add shared parameters `ActivityId` and `WBSCode` to your model families. Populate them per element (or by schedule/filter) to match your P6 activity IDs or WBS codes.

**Viewer:** Feed `4d_element_map.json` to any APS Viewer extension (e.g., `Autodesk.AEC.LevelsExtension` or a custom 4D extension) to color/isolate elements by construction phase.

## APS Credentials

1. Create app at [Autodesk Platform Services](https://aps.autodesk.com)
2. Scopes: `data:read data:write data:create account:read`
3. `ACC_MODEL_URN`: base64-encoded URN — find in ACC Docs URL or via Data Management API `/data/v1/projects/{proj}/items`

## Individual Modules

```bash
# ACC extractors
python clash/clash_extractor.py    [acc_project_id]
python assets/asset_tracker.py     [acc_project_id]
python issues/issue_tracker.py     [acc_project_id] [status_filter]
python timeline/timeline_builder.py [acc_project_id]

# P6 standalone
python p6/xer_parser.py            path/to/file.xer
python p6/p6_api.py                [p6_project_id]
python p6/timeline_4d.py           --xer file.xer [--model]
python p6/timeline_4d.py           --api [--model]

# Model linker
python model/model_linker.py       # needs ACC_MODEL_URN in .env
```

## Power BI

See [`powerbi/README_POWERBI.md`](powerbi/README_POWERBI.md) for Gantt, waterfall, clash heatmap, and 4D/5D setup.

**4D-specific visuals:**
- Load `4d_timeline_flat.csv` → Gantt (planned vs actual, critical path filter)
- `model_element_count` column shows which activities have BIM elements linked
- Join `4d_element_map.json` data with your model viewer for click-through from Gantt → 3D

## Repo Structure

```
acc-construction-intelligence/
├── auth/              APS 2-legged OAuth (shared token cache)
├── clash/             Model coordination + clash extraction
├── assets/            Asset register sync
├── issues/            Issues tracking (v2 API)
├── timeline/          ACC schedule + cost (4D/5D)
├── p6/
│   ├── xer_parser.py  Parse .xer exports from P6 Pro/EPPM
│   ├── p6_api.py      P6 EPPM REST API connector
│   └── timeline_4d.py Merge P6 + BIM → 4D outputs
├── model/
│   └── model_linker.py  APS Model Derivative → element property extractor
├── powerbi/           Power Query M connector + setup guide
├── scripts/           sync_all.py orchestrator
├── data/output/       Generated CSVs + JSON (git-ignored)
├── .env.example       Credentials template
└── requirements.txt
```
