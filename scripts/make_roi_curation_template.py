#!/usr/bin/env python3
"""Create a simple ROI curation CSV for numbered CNMF-E ROIs.

This helper does not inspect images. It creates a table that a lab user can
edit after opening a numbered ROI overlay. The main CNMF-E/export scripts
should generate the numbered overlay image.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


ID_CANDIDATES = (
    "roi_id",
    "component_id",
    "component_index",
    "idx",
    "accepted_idx",
    "cnmfe_idx",
)


def read_component_ids(path: Path) -> list[str]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise RuntimeError(f"No header found in component table: {path}")
        id_col = next((col for col in ID_CANDIDATES if col in reader.fieldnames), None)
        rows = list(reader)
        if id_col is None:
            return [str(i) for i in range(len(rows))]
        return [str(row[id_col]).strip() for row in rows if str(row[id_col]).strip()]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create ROI curation CSV template from a component table.")
    parser.add_argument("--component-table", required=True, type=Path, help="CSV with accepted or candidate ROI rows.")
    parser.add_argument("--out-csv", required=True, type=Path, help="Output ROI curation CSV.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    component_table = args.component_table.expanduser().resolve()
    out_csv = args.out_csv.expanduser().resolve()
    if not component_table.exists():
        raise FileNotFoundError(component_table)

    roi_ids = read_component_ids(component_table)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["roi_id", "decision", "reason", "notes"])
        writer.writeheader()
        for roi_id in roi_ids:
            writer.writerow({"roi_id": roi_id, "decision": "keep", "reason": "", "notes": ""})

    print(f"Wrote ROI curation template for {len(roi_ids)} ROI(s): {out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
