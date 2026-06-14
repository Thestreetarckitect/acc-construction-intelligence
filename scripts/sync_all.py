"""
ACC Construction Intelligence — Full Sync Orchestrator
Runs all 4 extractors in sequence and prints a timing summary.

Usage:
  python scripts/sync_all.py                      # uses .env
  python scripts/sync_all.py b.your_project_id    # override project
"""

import sys, time
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import os
PROJECT = sys.argv[1] if len(sys.argv) > 1 else os.getenv("ACC_PROJECT_ID", "")

if not PROJECT:
    print("ERROR: ACC_PROJECT_ID not set in .env and not passed as argument")
    sys.exit(1)

from clash.clash_extractor   import run as run_clash
from assets.asset_tracker    import run as run_assets
from issues.issue_tracker    import run as run_issues
from timeline.timeline_builder import run as run_timeline

MODULES = [
    ("Clash Detection",  run_clash),
    ("Asset Tracking",   run_assets),
    ("Issues",           run_issues),
    ("4D/5D Timeline",   run_timeline),
]

def main():
    print(f"\n{'='*55}")
    print(f"  ACC Construction Intelligence — Full Sync")
    print(f"  Project: {PROJECT}")
    print(f"{'='*55}\n")

    results = {}
    total_start = time.time()

    for name, fn in MODULES:
        print(f"\n── {name} {'─'*(40-len(name))}")
        t0 = time.time()
        try:
            fn(PROJECT)
            elapsed = time.time() - t0
            results[name] = ("OK", elapsed)
        except Exception as e:
            elapsed = time.time() - t0
            results[name] = ("FAIL", elapsed)
            print(f"  ERROR: {e}")

    total = time.time() - total_start
    print(f"\n{'='*55}")
    print(f"  Summary ({total:.1f}s total)")
    print(f"{'='*55}")
    for name, (status, elapsed) in results.items():
        icon = "✓" if status == "OK" else "✗"
        print(f"  {icon}  {name:<25}  {elapsed:.1f}s")
    print(f"\nOutputs → data/output/\n")


if __name__ == "__main__":
    main()
