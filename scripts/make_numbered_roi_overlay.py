#!/usr/bin/env python3
"""Create a numbered ROI overlay from a CaImAn CNMF-E model.

This helper is intentionally small and data-free. It reads CNMF-E spatial
components from a saved model, draws component contours, labels each component
with its ROI/component ID, and writes a PNG that a lab user can inspect.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from scipy import sparse


def load_sparse_group(node: h5py.Group | h5py.Dataset) -> sparse.csc_matrix:
    if isinstance(node, h5py.Dataset):
        return sparse.csc_matrix(np.asarray(node[()]))
    if all(key in node for key in ("data", "indices", "indptr", "shape")):
        return sparse.csc_matrix(
            (node["data"][()], node["indices"][()], node["indptr"][()]),
            shape=tuple(node["shape"][()]),
        )
    raise RuntimeError("Unsupported CNMF-E A matrix format in HDF5 model.")


def load_component_ids(path: Path | None, model_path: Path, n_components: int) -> np.ndarray:
    if path is not None:
        if path.suffix.lower() == ".npy":
            return np.asarray(np.load(path), dtype=np.int32).ravel()
        values: list[int] = []
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames:
                id_col = next(
                    (col for col in ("roi_id", "component_id", "idx", "accepted_idx") if col in reader.fieldnames),
                    reader.fieldnames[0],
                )
                for row in reader:
                    text = str(row.get(id_col, "")).strip()
                    if text:
                        values.append(int(float(text)))
            else:
                handle.seek(0)
                for line in handle:
                    text = line.strip().split(",")[0]
                    if text:
                        values.append(int(float(text)))
        return np.asarray(values, dtype=np.int32)

    with h5py.File(model_path, "r") as handle:
        if "estimates/idx_components" in handle:
            return np.asarray(handle["estimates/idx_components"][()], dtype=np.int32).ravel()
    return np.arange(n_components, dtype=np.int32)


def load_background(path: Path | None, fallback: np.ndarray) -> np.ndarray:
    if path is None:
        return fallback
    if path.suffix.lower() == ".npy":
        return np.asarray(np.load(path), dtype=np.float32)
    image = plt.imread(path)
    if image.ndim == 3:
        image = image[..., :3].mean(axis=2)
    return np.asarray(image, dtype=np.float32)


def normalized_display(image: np.ndarray) -> tuple[float, float]:
    finite = image[np.isfinite(image)]
    if finite.size == 0:
        return 0.0, 1.0
    vmin, vmax = np.nanpercentile(finite, [1, 99])
    if not np.isfinite(vmin) or not np.isfinite(vmax) or vmax <= vmin:
        return float(np.nanmin(finite)), float(np.nanmax(finite) + 1.0)
    return float(vmin), float(vmax)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a numbered CNMF-E ROI overlay PNG.")
    parser.add_argument("--model", required=True, type=Path, help="Path to *_cnmfe.hdf5.")
    parser.add_argument("--accepted-idx-path", type=Path, help="Optional .npy/.csv component ID list to label.")
    parser.add_argument("--background", type=Path, help="Optional .npy/.png background image.")
    parser.add_argument("--out-png", required=True, type=Path, help="Output numbered overlay PNG.")
    parser.add_argument("--out-csv", type=Path, help="Optional ROI centroid table.")
    parser.add_argument("--contour-level", type=float, default=0.25, help="Fraction of each footprint maximum.")
    parser.add_argument("--dpi", type=int, default=220)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    model_path = args.model.expanduser().resolve()
    out_png = args.out_png.expanduser().resolve()
    if not model_path.exists():
        raise FileNotFoundError(model_path)

    with h5py.File(model_path, "r") as handle:
        dims = tuple(int(v) for v in handle["estimates/dims"][()])
        a_mat = load_sparse_group(handle["estimates/A"])

    component_ids = load_component_ids(args.accepted_idx_path, model_path, a_mat.shape[1])
    invalid = component_ids[(component_ids < 0) | (component_ids >= a_mat.shape[1])]
    if invalid.size:
        raise ValueError(f"Component IDs are outside the model range: {invalid.tolist()}")

    if component_ids.size == 0:
        raise RuntimeError("No component IDs to draw.")

    footprints = a_mat[:, component_ids].toarray().T.reshape((component_ids.size, dims[0], dims[1]), order="F")
    footprints = np.nan_to_num(footprints.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    fallback_bg = np.nanmax(footprints, axis=0)
    background = load_background(args.background.expanduser().resolve() if args.background else None, fallback_bg)
    vmin, vmax = normalized_display(background)

    y_grid, x_grid = np.indices(dims)
    rows: list[dict[str, float | int]] = []

    fig, ax = plt.subplots(figsize=(9, 9), constrained_layout=True)
    ax.imshow(background, cmap="gray", vmin=vmin, vmax=vmax)
    for roi_id, footprint in zip(component_ids, footprints):
        peak = float(np.nanmax(footprint))
        if peak <= 0:
            continue
        level = peak * args.contour_level
        ax.contour(footprint, levels=[level], colors=["#00e5ff"], linewidths=0.8, alpha=0.9)
        total = float(footprint.sum())
        if total > 0:
            y = float((footprint * y_grid).sum() / total)
            x = float((footprint * x_grid).sum() / total)
        else:
            y, x = np.nan, np.nan
        label = ax.text(x, y, str(int(roi_id)), color="white", fontsize=7, ha="center", va="center")
        label.set_path_effects([patheffects.withStroke(linewidth=1.6, foreground="black")])
        rows.append({"roi_id": int(roi_id), "centroid_y": y, "centroid_x": x})

    ax.set_title(f"Numbered CNMF-E ROI overlay (n={len(rows)})")
    ax.axis("off")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=args.dpi)
    plt.close(fig)

    if args.out_csv is not None:
        out_csv = args.out_csv.expanduser().resolve()
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["roi_id", "centroid_y", "centroid_x"])
            writer.writeheader()
            writer.writerows(rows)

    print(f"Wrote numbered ROI overlay for {len(rows)} ROI(s): {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
