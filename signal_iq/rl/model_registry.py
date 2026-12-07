"""
signal_iq/rl/model_registry.py
--------------------------------
Keeps the last ``CHECKPOINTS_KEPT`` trained models and lets an operator roll
back to an earlier one (RLB-04).

The deployed model is always ``models/rl_model.zip``; checkpoints live in
``models/checkpoints/`` with a ``registry.json`` describing each one (when it
was saved, its validation score, a note).  ``train.py`` snapshots every model it
produces.  The edge reports the deployed model's fingerprint to the dashboard,
so an operator can see which version is running.

Usage::

    python -m signal_iq.rl.model_registry list
    python -m signal_iq.rl.model_registry snapshot --note "before retraining"
    python -m signal_iq.rl.model_registry rollback rl_model_20261006_040431.zip
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
from pathlib import Path
from typing import Optional

from signal_iq.config import CHECKPOINT_DIR, CHECKPOINTS_KEPT, RL_MODEL_PATH


def fingerprint(path: str) -> Optional[dict]:
    """Short SHA-256 and modification time of a model file (None if it does not exist)."""
    p = Path(path)
    if not p.is_file():
        return None
    digest = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    saved = dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
    return {"file": p.name, "sha": digest, "saved": saved}


class ModelRegistry:
    def __init__(self, checkpoint_dir: str = CHECKPOINT_DIR, active_path: str = RL_MODEL_PATH,
                 keep: int = CHECKPOINTS_KEPT) -> None:
        self.dir = Path(checkpoint_dir)
        self.active = Path(active_path)
        self.keep = keep
        self.index = self.dir / "registry.json"

    def entries(self) -> list[dict]:
        if not self.index.is_file():
            return []
        return json.loads(self.index.read_text())

    def _write(self, entries: list[dict]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index.write_text(json.dumps(entries, indent=2))

    def snapshot(self, source: Optional[str] = None, score: Optional[float] = None, note: str = "") -> dict:
        """Copy *source* (default: the deployed model) into the checkpoints; drop the oldest beyond ``keep``."""
        src = Path(source) if source else self.active
        if not src.is_file():
            raise FileNotFoundError(f"No model at {src}")
        self.dir.mkdir(parents=True, exist_ok=True)
        entries = self.entries()
        sha = fingerprint(str(src))["sha"]
        for e in entries:
            if e["sha"] == sha:          # already stored
                return e
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        name = f"rl_model_{stamp}.zip"
        n = 1
        while (self.dir / name).exists():
            name = f"rl_model_{stamp}_{n}.zip"
            n += 1
        shutil.copy2(src, self.dir / name)
        entry = {"file": name, "sha": sha, "created": dt.datetime.now().isoformat(timespec="seconds"),
                 "score": score, "note": note}
        entries.append(entry)
        while len(entries) > self.keep:
            old = entries.pop(0)
            (self.dir / old["file"]).unlink(missing_ok=True)
        self._write(entries)
        return entry

    def rollback(self, name: str) -> dict:
        """Make checkpoint *name* the deployed model.  The current model is snapshotted first."""
        entry = next((e for e in self.entries() if e["file"] == name), None)
        if entry is None:
            raise KeyError(f"No checkpoint named {name}")
        if self.active.is_file():
            self.snapshot(note="automatic snapshot before rollback")
        shutil.copy2(self.dir / name, self.active)
        return entry

    def active_entry(self) -> Optional[dict]:
        fp = fingerprint(str(self.active))
        if fp is None:
            return None
        match = next((e for e in self.entries() if e["sha"] == fp["sha"]), None)
        return {**fp, "checkpoint": match["file"] if match else None}


def main() -> None:
    ap = argparse.ArgumentParser(description="Manage RL model checkpoints.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    snap = sub.add_parser("snapshot")
    snap.add_argument("--note", default="")
    snap.add_argument("--score", type=float, default=None)
    rb = sub.add_parser("rollback")
    rb.add_argument("name")
    args = ap.parse_args()

    reg = ModelRegistry()
    if args.cmd == "snapshot":
        print("Saved", reg.snapshot(score=args.score, note=args.note)["file"])
    elif args.cmd == "rollback":
        reg.rollback(args.name)
        print(f"Deployed {args.name}. Restart the edge controller to load it.")
    active = reg.active_entry()
    print(f"Deployed: {active['file']} sha={active['sha']} (checkpoint {active['checkpoint']})" if active
          else "Deployed: none")
    for e in reg.entries():
        score = "" if e.get("score") is None else f" score={e['score']:.3f}"
        print(f"  {e['file']}  {e['created']}{score}  {e.get('note', '')}")


if __name__ == "__main__":
    main()
