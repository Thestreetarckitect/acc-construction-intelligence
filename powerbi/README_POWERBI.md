# Power BI Setup

## Quick Start

1. Run `python scripts/sync_all.py` to pull fresh data into `data/output/`
2. Open Power BI Desktop → **Get Data** → **Text/CSV**
3. Load each CSV:
   | File | Report use |
   |------|-----------|
   | `clash_summary.csv` | Clash heatmap, status breakdown |
   | `assets.csv` | Asset register, status pie |
   | `issues.csv` | Issues by type/priority/assignee |
   | `schedule.csv` | 4D Gantt (planned vs actual) |
   | `cost_breakdown.csv` | Budget vs actual waterfall |
   | `timeline_merged.csv` | 4D/5D combined — schedule rows with cost columns |

## Recommended Visuals

### Clash Dashboard
- **Clustered bar**: `test_name` × `total_clashes` / `status_new` / `status_active` / `status_resolved`
- **KPI card**: Sum of open clashes

### Asset Tracker
- **Donut**: count by `status`
- **Table**: `barcode`, `name`, `category_name`, `location_name`, `assigned_to`

### Issues Board
- **Stacked column**: `type_name` × count, colored by `priority`
- **Line chart**: `created_at` (month) × running count — shows issue trend over time

### 4D Gantt (Schedule)
- Use the **Gantt Chart** custom visual from AppSource
- Start: `planned_start`, End: `planned_finish`
- Actual Start: `actual_start`, Actual End: `actual_finish`
- % Complete: `percent_complete`
- Milestone filter: `is_milestone = TRUE`
- Critical path filter: `is_critical = TRUE`

### 5D Cost
- **Waterfall**: budget → committed → forecast → actual (variance in red/green)
- **Matrix**: `code` / `name` rows, budget/forecast/actual/variance columns

### 4D/5D Combined (timeline_merged)
- Filter `wbs_code IS NOT BLANK` to get activities with cost data
- Scatter: X=`planned_finish`, Y=`cost_variance` — shows which late activities are over budget

## Refresh
- Set **Data source settings** to the absolute path of `data/output/`
- Schedule refresh by running `sync_all.py` via Windows Task Scheduler before Power BI scheduled refresh
