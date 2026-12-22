"""househunt: find owner / outgoing-tenant 1-2 BHK rentals near the office.

  uv run househunt login                 # once: log in to Facebook and X in the scraper's Chrome
  uv run househunt run --minutes 60      # collect, rank, write out/leads.html
  uv run househunt run --only nobroker   # one source
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(prog="househunt", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login", help="open the scraper's Chrome to log in to Facebook and X")
    r = sub.add_parser("run", help="collect and rank leads")
    r.add_argument("--minutes", type=float, default=60, help="total time budget (default 60)")
    r.add_argument("--only", help="comma-separated sources: nobroker,magicbricks,flatdhundo,flatx,findmyroom,housingbangalore,ghosla,flatsdaily,zrent,flashmates,ghar4rent,werentt,makemystay,easyhousehunt,facebook,x,reddit")
    r.add_argument("--headless", action="store_true", help="hide the browser window (Facebook is more likely to block this)")
    r.add_argument("--config", default=str(ROOT / ("config.local.toml" if (ROOT / "config.local.toml").exists() else "config.toml")),
                   help="settings file (default: config.local.toml if present, else config.toml)")
    r.add_argument("--out", default=str(ROOT / "out"))
    a = ap.parse_args()

    if a.cmd == "login":
        from .browser import login
        sys.exit(0 if login() else 3)

    cfg = tomllib.loads(Path(a.config).read_text())
    from . import pipeline, report

    only = set(a.only.split(",")) if a.only else None
    out = Path(a.out)
    buckets, failures, raw = pipeline.run(cfg, a.minutes, only, a.headless, store=out / "raw_store.json")
    info = report.write(buckets, failures, raw, cfg, out)

    print(f"\n{len(buckets['leads'])} leads, {len(buckets['unclear_broker'])} unclear-broker, "
          f"{len(buckets['excluded'])} excluded, {info['new']} new since last run.")
    print(f"Report: {out / 'leads.html'}")
    if failures:
        print(f"\n!!! {len(failures)} FAILURE(S) / SKIPS — results are incomplete:", file=sys.stderr)
        for f in failures:
            print("  - " + f, file=sys.stderr)
        sys.exit(2 if not (buckets["leads"] or buckets["unclear_broker"]) else 1)
