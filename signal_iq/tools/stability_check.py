"""
signal_iq/tools/stability_check.py
------------------------------------
Long-run stability check of a running Signal-IQ system (server + edge controllers).

Polls the server every few seconds for the given time and records:
  * whether each edge stayed online, and how many decisions it made,
  * server response time for /health and /intersections,
  * memory (RSS) of the server and edge processes, to spot leaks,
  * failed requests, and ERROR/Traceback lines in any log files given.

Writes ``results/stability_<stamp>.md`` and ``.json``.

    python -m signal_iq.tools.stability_check --minutes 60 --logs server.log edge1.log edge2.log
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import httpx
import psutil

from signal_iq.config import RESULTS_DIR

ROLES = {"server": "uvicorn", "edge": "edge_runner"}


def _processes() -> dict[str, list[psutil.Process]]:
    found: dict[str, list[psutil.Process]] = {k: [] for k in ROLES}
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            cmd = " ".join(p.info["cmdline"] or [])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if "python" not in (p.info["name"] or "").lower() and "uvicorn" not in (p.info["name"] or "").lower():
            continue
        for role, needle in ROLES.items():
            if needle in cmd and "stability_check" not in cmd:
                found[role].append(p)
    return found


def _rss_mb(procs: list[psutil.Process]) -> list[float]:
    out = []
    for p in procs:
        try:
            out.append(p.memory_info().rss / 2**20)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out


def _count_errors(paths: list[str]) -> dict[str, int]:
    counts = {}
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            counts[path] = -1
            continue
        counts[path] = sum(1 for line in text.splitlines() if " ERROR " in line or "Traceback" in line)
    return counts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--minutes", type=float, default=60.0)
    ap.add_argument("--every", type=float, default=10.0, help="seconds between polls")
    ap.add_argument("--server", default="http://127.0.0.1:8000")
    ap.add_argument("--logs", nargs="*", default=[], help="log files to scan for ERROR / Traceback lines")
    args = ap.parse_args()

    # A fresh connection per poll: reusing one races the server closing idle connections after 5 s
    # (a monitor artefact, not a server failure).
    client = httpx.Client(base_url=args.server, timeout=10.0, limits=httpx.Limits(max_keepalive_connections=0))
    procs = _processes()
    print(f"Watching {len(procs['server'])} server and {len(procs['edge'])} edge process(es) for {args.minutes:g} min",
          flush=True)
    start = time.time()
    polls, failures = [], 0
    first_decisions: dict[str, int] = {}
    while time.time() - start < args.minutes * 60:
        row: dict = {"t": round(time.time() - start, 1)}
        try:
            t0 = time.perf_counter()
            client.get("/health").raise_for_status()
            row["health_ms"] = (time.perf_counter() - t0) * 1000
            t0 = time.perf_counter()
            status = client.get("/intersections").json()
            row["intersections_ms"] = (time.perf_counter() - t0) * 1000
            row["edges"] = {iid: {"online": s.get("online", False), "decisions": s.get("decisions")}
                            for iid, s in status.items()}
            for iid, s in row["edges"].items():
                if s["decisions"] is not None:
                    first_decisions.setdefault(iid, s["decisions"])
        except Exception as exc:          # the server being down is exactly what we want to record
            failures += 1
            row["error"] = str(exc)[:200]
        row["server_mb"] = sum(_rss_mb(procs["server"]))
        row["edge_mb"] = _rss_mb(procs["edge"])
        polls.append(row)
        if len(polls) % 30 == 1:
            print(json.dumps(row), flush=True)
        time.sleep(args.every)

    ok = [p for p in polls if "error" not in p]
    edges = sorted({iid for p in ok for iid in p.get("edges", {})})
    summary = {
        "minutes": round((time.time() - start) / 60, 1),
        "polls": len(polls),
        "failed_polls": failures,
        "health_ms_p50": round(statistics.median([p["health_ms"] for p in ok]), 1) if ok else None,
        "health_ms_max": round(max(p["health_ms"] for p in ok), 1) if ok else None,
        "intersections_ms_p50": round(statistics.median([p["intersections_ms"] for p in ok]), 1) if ok else None,
        "edges": {},
        "server_mb_start": round(polls[0]["server_mb"], 1) if polls else None,
        "server_mb_end": round(polls[-1]["server_mb"], 1) if polls else None,
        "server_mb_max": round(max(p["server_mb"] for p in polls), 1) if polls else None,
        "edge_mb_start": [round(v, 1) for v in polls[0]["edge_mb"]] if polls else [],
        "edge_mb_end": [round(v, 1) for v in polls[-1]["edge_mb"]] if polls else [],
        "log_errors": _count_errors(args.logs),
    }
    for iid in edges:
        seen = [p["edges"][iid] for p in ok if iid in p.get("edges", {})]
        last = next((s["decisions"] for s in reversed(seen) if s["decisions"] is not None), None)
        summary["edges"][iid] = {
            "online_share": round(sum(s["online"] for s in seen) / max(len(ok), 1), 4),   # of answered polls
            "decisions_made": (last - first_decisions[iid]) if last is not None and iid in first_decisions else None,
        }

    lines = [
        f"# Stability run ({time.strftime('%Y-%m-%d %H:%M')})",
        "",
        f"Duration {summary['minutes']} min, {summary['polls']} polls every {args.every:g} s, "
        f"{summary['failed_polls']} failed.",
        "",
        "| Edge | Online (share of answered polls) | Decisions during the run |",
        "|---|---|---|",
        *[f"| {iid} | {100 * e['online_share']:.1f}% | {e['decisions_made']} |" for iid, e in summary["edges"].items()],
        "",
        f"Server response: /health median {summary['health_ms_p50']} ms (max {summary['health_ms_max']} ms), "
        f"/intersections median {summary['intersections_ms_p50']} ms.",
        f"Server memory: {summary['server_mb_start']} MB at start, {summary['server_mb_end']} MB at end "
        f"(max {summary['server_mb_max']} MB).",
        f"Edge memory (MB): start {summary['edge_mb_start']}, end {summary['edge_mb_end']}.",
        f"ERROR/Traceback lines in logs: {summary['log_errors'] or 'no logs given'}.",
    ]
    out = Path(RESULTS_DIR)
    out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    (out / f"stability_{stamp}.md").write_text("\n".join(lines) + "\n")
    (out / f"stability_{stamp}.json").write_text(json.dumps({"summary": summary, "polls": polls}, indent=1))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
