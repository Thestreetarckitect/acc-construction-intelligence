"""
ACC Construction Intelligence — Full Sync Orchestrator
Runs all extractors in sequence and prints a timing summary.

Usage:
  python scripts/sync_all.py                      # ACC only (uses .env)
  python scripts/sync_all.py b.your_project_id    # override ACC project
  python scripts/sync_all.py --xer path/file.xer  # include P6 XER 4D sync
  python scripts/sync_all.py --p6api              # include P6 EPPM REST 4D sync
  python scripts/sync_all.py --xer file.xer --model  # P6 XER + model linking
"""

import sys, time, argparse
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import os

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("project", nargs="?", default=None)
parser.add_argument("--xer",   default=None)
parser.add_argument("--p6api", action="store_true")
parser.add_argument("--model", action="store_true")
args, _ = parser.parse_known_args()

PROJECT = args.project or os.getenv("ACC_PROJECT_ID", "")
if not PROJECT:
    print("ERROR: ACC_PROJECT_ID not set in .env and not passed as argument")
    sys.exit(1)

from clash.clash_extractor     import run as run_clash
from assets.asset_tracker      import run as run_assets
from issues.issue_tracker      import run as run_issues
from timeline.timeline_builder import run as run_timeline

ACC_MODULES = [
    ("Clash Detection",  lambda: run_clash(PROJECT)),
    ("Asset Tracking",   lambda: run_assets(PROJECT)),
    ("Issues",           lambda: run_issues(PROJECT)),
    ("ACC 4D/5D",        lambda: run_timeline(PROJECT)),
]

P6_MODULES = []
if args.xer:
    from p6.timeline_4d import run as run_4d
    P6_MODULES.append((
        "P6 4D (XER)",
        lambda: run_4d(xer_path=args.xer, run_model_linker=args.model),
    ))
elif args.p6api:
    from p6.timeline_4d import run as run_4d
    P6_MODULES.append((
        "P6 4D (REST API)",
        lambda: run_4d(use_api=True, run_model_linker=args.model),
    ))
elif args.model:
    from model.model_linker import run as link_model
    P6_MODULES.append(("Model Linker", link_model))


def main():
    all_modules = ACC_MODULES + P6_MODULES
    print(f"\n{'='*55}")
    print(f"  ACC Construction Intelligence — Full Sync")
    print(f"  Project: {PROJECT}")
    if args.xer:   print(f"  P6 XER:  {args.xer}")
    if args.p6api: print(f"  P6 API:  {os.getenv('P6_BASE_URL','(not set)')}")
    print(f"{'='*55}\n")

    results = {}
    total_start = time.time()

    for name, fn in all_modules:
        print(f"\n── {name} {'─'*(40-len(name))}")
        t0 = time.time()
        try:
            fn()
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
