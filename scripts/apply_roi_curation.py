#!/usr/bin/env python3
"""Apply a manual ROI curation CSV to an accepted component list."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np


DROP_WORDS = {"drop", "remove", "reject", "delete", "删除", "删掉", "去掉", "不要", "不保留"}
FLAG_WORDS = {"flag", "review", "adjust", "check", "标记", "调整", "待确认", "需要确认"}


def load_idx(path: Path) -> np.ndarray:
    if path.suffix.lower() == ".npy":
        return np.asarray(np.load(path), dtype=np.int32).ravel()
    values: list[int] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for line in handle:
            text = line.strip().split(",")[0]
            if text:
                values.append(int(float(text)))
    return np.asarray(values, dtype=np.int32)


def normalize_decision(text: str) -> str:
    decision = text.strip().lower()
    if not decision:
        return "keep"
    if any(word in decision for word in DROP_WORDS):
        return "drop"
    if any(word in decision for word in FLAG_WORDS):
        return "flag"
    if "keep" in decision or "保留" in decision:
        return "keep"
    return decision


def read_curation(path: Path) -> dict[int, dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "roi_id" not in reader.fieldnames:
            raise RuntimeError("ROI curation CSV must contain a roi_id column.")
        out: dict[int, dict[str, str]] = {}
        for row in reader:
            raw_id = str(row.get("roi_id", "")).strip()
            if not raw_id:
                continue
            roi_id = int(float(raw_id))
            decision = normalize_decision(str(row.get("decision", "keep")))
            out[roi_id] = {
                "decision": decision,
                "reason": str(row.get("reason", "")).strip(),
                "notes": str(row.get("notes", "")).strip(),
            }
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply manual ROI curation decisions.")
    parser.add_argument("--accepted-idx", required=True, type=Path, help="Original accepted component IDs, usually .npy.")
    parser.add_argument("--curation-csv", required=True, type=Path, help="ROI curation CSV with roi_id and decision.")
    parser.add_argument("--out-accepted-idx", required=True, type=Path, help="Output curated accepted component IDs .npy.")
    parser.add_argument("--out-rejected-csv", required=True, type=Path, help="Output dropped/flagged ROI decision table.")
    parser.add_argument("--drop-flagged", action="store_true", help="Also remove flagged ROIs. Default keeps flagged ROIs.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    accepted_idx = load_idx(args.accepted_idx.expanduser().resolve())
    curation = read_curation(args.curation_csv.expanduser().resolve())
    accepted_set = {int(v) for v in accepted_idx}

    unknown = sorted(set(curation) - accepted_set)
    if unknown:
        raise ValueError(f"Curation CSV contains ROI IDs not present in accepted_idx: {unknown}")

    drop_ids: set[int] = set()
    report_rows: list[dict[str, str | int]] = []
    for roi_id in sorted(curation):
        decision = curation[roi_id]["decision"]
        should_drop = decision == "drop" or (args.drop_flagged and decision == "flag")
        if should_drop:
            drop_ids.add(roi_id)
        if decision in {"drop", "flag"}:
            report_rows.append(
                {
                    "roi_id": roi_id,
                    "decision": decision,
                    "removed_from_main_analysis": int(should_drop),
                    "reason": curation[roi_id]["reason"],
                    "notes": curation[roi_id]["notes"],
                }
            )

    curated = np.asarray([int(v) for v in accepted_idx if int(v) not in drop_ids], dtype=np.int32)
    out_idx = args.out_accepted_idx.expanduser().resolve()
    out_rejected = args.out_rejected_csv.expanduser().resolve()
    out_idx.parent.mkdir(parents=True, exist_ok=True)
    out_rejected.parent.mkdir(parents=True, exist_ok=True)
    np.save(out_idx, curated)
    with out_rejected.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["roi_id", "decision", "removed_from_main_analysis", "reason", "notes"],
        )
        writer.writeheader()
        writer.writerows(report_rows)

    print(
        f"Curated accepted ROI count: {curated.size} "
        f"(started with {accepted_idx.size}, removed {len(drop_ids)}): {out_idx}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
