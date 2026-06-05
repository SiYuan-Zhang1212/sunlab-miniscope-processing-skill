#!/usr/bin/env python3
"""Auto-crop miniscope AVI/TIFF movies around the main circular FOV.

This is reference code for Sun lab's miniscope processing skill. It is meant to
be called by an AI such as OpenCode + DeepSeek. The model does not need
vision: this script reads pixels, estimates the field-of-view crop, writes a
preview PNG, and optionally writes a cropped TIFF stack.
"""

from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np

try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    cv2 = None

try:
    import tifffile  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    tifffile = None

try:
    from PIL import Image, ImageDraw  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    Image = None
    ImageDraw = None


TIFF_SUFFIXES = {".tif", ".tiff"}
AVI_SUFFIXES = {".avi"}


def sample_indices(n_frames: int, n_samples: int) -> list[int]:
    if n_frames <= 0:
        return []
    n = min(max(1, n_samples), n_frames)
    return sorted(set(np.linspace(0, n_frames - 1, n, dtype=int).tolist()))


def to_gray(frame: np.ndarray) -> np.ndarray:
    arr = np.asarray(frame)
    if arr.ndim == 2:
        return arr
    if arr.ndim == 3 and arr.shape[-1] >= 3:
        rgb = arr[..., :3].astype(np.float32)
        gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        return gray.astype(arr.dtype, copy=False)
    return np.squeeze(arr)


def read_avi_samples(path: Path, n_samples: int) -> tuple[np.ndarray, dict[str, Any]]:
    if cv2 is None:
        raise RuntimeError("OpenCV (cv2) is required to read AVI files.")

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open AVI: {path}")

    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    indices = sample_indices(frame_count, n_samples) if frame_count > 0 else list(range(n_samples))

    frames: list[np.ndarray] = []
    for idx in indices:
        if frame_count > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            continue
        frames.append(to_gray(frame))

    cap.release()
    if not frames:
        raise RuntimeError(f"No sample frames could be read from AVI: {path}")

    stack = np.stack(frames, axis=0)
    meta = {
        "source_type": "avi",
        "reported_frame_count": frame_count,
        "reported_fps": fps,
        "sampled_frame_indices": indices[: len(frames)],
        "sampled_frame_count": len(frames),
        "frame_shape": list(stack.shape[1:]),
    }
    return stack, meta


def read_tiff_samples(path: Path, n_samples: int) -> tuple[np.ndarray, dict[str, Any]]:
    if tifffile is None:
        raise RuntimeError("tifffile is required to read TIFF files.")

    frames: list[np.ndarray] = []
    meta: dict[str, Any] = {"source_type": "tiff"}
    with tifffile.TiffFile(str(path)) as tif:
        if len(tif.pages) > 1:
            n_pages = len(tif.pages)
            indices = sample_indices(n_pages, n_samples)
            for idx in indices:
                frames.append(to_gray(tif.pages[idx].asarray()))
            meta["reported_frame_count"] = n_pages
            meta["sampled_frame_indices"] = indices
        else:
            arr = tif.asarray()
            if arr.ndim == 2 or (arr.ndim == 3 and arr.shape[-1] in (3, 4)):
                frames.append(to_gray(arr))
                meta["reported_frame_count"] = 1
                meta["sampled_frame_indices"] = [0]
            elif arr.ndim >= 3:
                n_frames = int(arr.shape[0])
                indices = sample_indices(n_frames, n_samples)
                for idx in indices:
                    frames.append(to_gray(arr[idx]))
                meta["reported_frame_count"] = n_frames
                meta["sampled_frame_indices"] = indices
            else:
                raise RuntimeError(f"Unsupported TIFF array shape: {arr.shape}")

    if not frames:
        raise RuntimeError(f"No sample frames could be read from TIFF: {path}")
    stack = np.stack(frames, axis=0)
    meta["sampled_frame_count"] = len(frames)
    meta["frame_shape"] = list(stack.shape[1:])
    return stack, meta


def read_samples(path: Path, n_samples: int) -> tuple[np.ndarray, dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix in AVI_SUFFIXES:
        return read_avi_samples(path, n_samples)
    if suffix in TIFF_SUFFIXES:
        return read_tiff_samples(path, n_samples)
    raise RuntimeError(f"Unsupported input suffix: {suffix}. Use AVI, TIF, or TIFF.")


def otsu_threshold(image: np.ndarray) -> float:
    values = np.asarray(image, dtype=np.float32)
    values = values[np.isfinite(values)]
    if values.size == 0:
        return 0.0
    lo, hi = np.percentile(values, [0.5, 99.5])
    if hi <= lo:
        return float(np.mean(values))
    hist, edges = np.histogram(values, bins=256, range=(float(lo), float(hi)))
    centers = (edges[:-1] + edges[1:]) / 2.0
    weight_a = np.cumsum(hist).astype(np.float64)
    weight_b = np.cumsum(hist[::-1]).astype(np.float64)[::-1]
    valid = (weight_a > 0) & (weight_b > 0)
    mean_a = np.zeros_like(centers, dtype=np.float64)
    mean_b = np.zeros_like(centers, dtype=np.float64)
    mean_a[valid] = np.cumsum(hist * centers)[valid] / weight_a[valid]
    rev_cumsum = np.cumsum((hist * centers)[::-1])[::-1]
    mean_b[valid] = rev_cumsum[valid] / weight_b[valid]
    between = weight_a * weight_b * (mean_a - mean_b) ** 2
    between[~valid] = -1
    return float(centers[int(np.argmax(between))])


def clean_mask(mask: np.ndarray) -> np.ndarray:
    mask_u8 = mask.astype(np.uint8)
    if cv2 is not None:
        kernel = np.ones((7, 7), np.uint8)
        cleaned = cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
        return cleaned.astype(bool)

    try:
        from scipy import ndimage as ndi  # type: ignore

        cleaned = ndi.binary_closing(mask, iterations=2)
        cleaned = ndi.binary_opening(cleaned, iterations=1)
        cleaned = ndi.binary_fill_holes(cleaned)
        return cleaned.astype(bool)
    except Exception:
        return mask.astype(bool)


def largest_component_bbox(mask: np.ndarray) -> tuple[int, int, int, int, int]:
    if cv2 is not None:
        n_labels, _labels, stats, _centroids = cv2.connectedComponentsWithStats(
            mask.astype(np.uint8), connectivity=8
        )
        if n_labels <= 1:
            raise RuntimeError("No foreground FOV component was detected.")
        idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        x = int(stats[idx, cv2.CC_STAT_LEFT])
        y = int(stats[idx, cv2.CC_STAT_TOP])
        w = int(stats[idx, cv2.CC_STAT_WIDTH])
        h = int(stats[idx, cv2.CC_STAT_HEIGHT])
        area = int(stats[idx, cv2.CC_STAT_AREA])
        return y, x, y + h, x + w, area

    try:
        from scipy import ndimage as ndi  # type: ignore

        labels, n_labels = ndi.label(mask)
        if n_labels < 1:
            raise RuntimeError("No foreground FOV component was detected.")
        counts = np.bincount(labels.ravel())
        counts[0] = 0
        idx = int(np.argmax(counts))
        ys, xs = np.where(labels == idx)
        return int(ys.min()), int(xs.min()), int(ys.max() + 1), int(xs.max() + 1), int(counts[idx])
    except Exception:
        return largest_component_bbox_fallback(mask)


def largest_component_bbox_fallback(mask: np.ndarray) -> tuple[int, int, int, int, int]:
    h, w = mask.shape
    seen = np.zeros(mask.shape, dtype=bool)
    best: tuple[int, int, int, int, int] | None = None
    neighbors = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]

    ys, xs = np.where(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        q: deque[tuple[int, int]] = deque([(sy, sx)])
        seen[sy, sx] = True
        area = 0
        y0 = y1 = sy
        x0 = x1 = sx
        while q:
            y, x = q.popleft()
            area += 1
            y0 = min(y0, y)
            y1 = max(y1, y)
            x0 = min(x0, x)
            x1 = max(x1, x)
            for dy, dx in neighbors:
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if best is None or area > best[4]:
            best = (y0, x0, y1 + 1, x1 + 1, area)

    if best is None:
        raise RuntimeError("No foreground FOV component was detected.")
    return best


def square_crop_from_bbox(
    bbox: tuple[int, int, int, int, int], image_shape: tuple[int, int], margin: int
) -> tuple[int, int, int, int]:
    y0, x0, y1, x1, _area = bbox
    height, width = image_shape
    box_h = y1 - y0
    box_w = x1 - x0
    side = int(np.ceil(max(box_h, box_w) + 2 * margin))
    side = max(1, min(side, height, width))
    cy = (y0 + y1) / 2.0
    cx = (x0 + x1) / 2.0
    crop_y0 = int(round(cy - side / 2.0))
    crop_x0 = int(round(cx - side / 2.0))
    crop_y0 = max(0, min(crop_y0, height - side))
    crop_x0 = max(0, min(crop_x0, width - side))
    return crop_y0, crop_x0, crop_y0 + side, crop_x0 + side


def detect_crop(samples: np.ndarray, margin: int) -> tuple[np.ndarray, dict[str, Any]]:
    projection = np.mean(samples.astype(np.float32), axis=0)
    threshold = otsu_threshold(projection)
    mask = clean_mask(projection > threshold)
    bbox = largest_component_bbox(mask)
    crop = square_crop_from_bbox(bbox, projection.shape, margin)

    h, w = projection.shape
    y0, x0, y1, x1, area = bbox
    cy0, cx0, cy1, cx1 = crop
    warnings: list[str] = []
    area_fraction = float(area / (h * w))
    crop_fraction = float(((cy1 - cy0) * (cx1 - cx0)) / (h * w))
    if area_fraction < 0.02:
        warnings.append("Detected FOV area is very small; preview confirmation is required.")
    if area_fraction > 0.90:
        warnings.append("Detected FOV area covers almost the full frame; crop may be unnecessary or threshold may be too low.")
    if cy0 == 0 or cx0 == 0 or cy1 == h or cx1 == w:
        warnings.append("Crop touches image edge; confirm that the circular FOV is fully included.")
    if crop_fraction < 0.05:
        warnings.append("Square crop is very small relative to the source frame.")

    info = {
        "crop_method": "otsu_largest_component_square",
        "threshold": threshold,
        "component_bbox_yx_yx": [y0, x0, y1, x1],
        "square_crop_yx_yx": [cy0, cx0, cy1, cx1],
        "component_area_fraction": area_fraction,
        "crop_area_fraction": crop_fraction,
        "projection_shape": [h, w],
        "warnings": warnings,
    }
    return projection, info


def normalize_u8(image: np.ndarray) -> np.ndarray:
    arr = np.asarray(image, dtype=np.float32)
    lo, hi = np.percentile(arr[np.isfinite(arr)], [1, 99]) if np.isfinite(arr).any() else (0, 1)
    if hi <= lo:
        hi = lo + 1
    arr = np.clip((arr - lo) / (hi - lo), 0, 1)
    return (arr * 255).astype(np.uint8)


def write_preview(projection: np.ndarray, crop_info: dict[str, Any], path: Path) -> None:
    if Image is None or ImageDraw is None:
        raise RuntimeError("Pillow is required to write preview PNG files.")
    gray = normalize_u8(projection)
    rgb = np.stack([gray, gray, gray], axis=-1)
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image)

    by0, bx0, by1, bx1 = crop_info["component_bbox_yx_yx"]
    cy0, cx0, cy1, cx1 = crop_info["square_crop_yx_yx"]
    draw.rectangle([bx0, by0, bx1 - 1, by1 - 1], outline=(255, 210, 0), width=2)
    draw.rectangle([cx0, cy0, cx1 - 1, cy1 - 1], outline=(255, 0, 0), width=3)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def crop_frame(frame: np.ndarray, crop: list[int]) -> np.ndarray:
    y0, x0, y1, x1 = crop
    return frame[y0:y1, x0:x1]


def write_cropped_avi_to_tiff(input_path: Path, output_path: Path, crop: list[int]) -> int:
    if cv2 is None:
        raise RuntimeError("OpenCV (cv2) is required to read AVI files.")
    if tifffile is None:
        raise RuntimeError("tifffile is required to write TIFF files.")
    cap = cv2.VideoCapture(str(input_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open AVI: {input_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with tifffile.TiffWriter(str(output_path), bigtiff=True) as writer:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            writer.write(crop_frame(to_gray(frame), crop), photometric="minisblack")
            count += 1
    cap.release()
    return count


def write_cropped_tiff_to_tiff(input_path: Path, output_path: Path, crop: list[int]) -> int:
    if tifffile is None:
        raise RuntimeError("tifffile is required to read/write TIFF files.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with tifffile.TiffFile(str(input_path)) as tif, tifffile.TiffWriter(str(output_path), bigtiff=True) as writer:
        if len(tif.pages) > 1:
            for page in tif.pages:
                writer.write(crop_frame(to_gray(page.asarray()), crop), photometric="minisblack")
                count += 1
        else:
            arr = tif.asarray()
            if arr.ndim == 2 or (arr.ndim == 3 and arr.shape[-1] in (3, 4)):
                writer.write(crop_frame(to_gray(arr), crop), photometric="minisblack")
                count = 1
            else:
                for idx in range(int(arr.shape[0])):
                    writer.write(crop_frame(to_gray(arr[idx]), crop), photometric="minisblack")
                    count += 1
    return count


def write_cropped_movie(input_path: Path, output_path: Path, crop: list[int]) -> int:
    suffix = input_path.suffix.lower()
    if suffix in AVI_SUFFIXES:
        return write_cropped_avi_to_tiff(input_path, output_path, crop)
    if suffix in TIFF_SUFFIXES:
        return write_cropped_tiff_to_tiff(input_path, output_path, crop)
    raise RuntimeError(f"Unsupported input suffix: {suffix}")


def default_path(input_path: Path, suffix: str) -> Path:
    return input_path.with_name(f"{input_path.stem}.autocrop{suffix}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Auto-crop miniscope AVI/TIFF around the main circular FOV.")
    parser.add_argument("--input", required=True, type=Path, help="Input .avi, .tif, or .tiff movie.")
    parser.add_argument("--output-tiff", type=Path, help="Optional cropped TIFF stack to write.")
    parser.add_argument("--preview-png", type=Path, help="Preview PNG with detected component and square crop overlay.")
    parser.add_argument("--metadata-json", type=Path, help="JSON summary with crop box and QC warnings.")
    parser.add_argument("--sample-frames", type=int, default=120, help="Number of frames/pages to sample.")
    parser.add_argument("--crop-margin", type=int, default=10, help="Margin in pixels around the detected FOV bbox.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path: Path = args.input.expanduser().resolve()
    if not input_path.exists():
        raise FileNotFoundError(input_path)

    preview_path = args.preview_png or default_path(input_path, "_preview.png")
    metadata_path = args.metadata_json or default_path(input_path, "_summary.json")

    samples, source_meta = read_samples(input_path, args.sample_frames)
    projection, crop_info = detect_crop(samples, args.crop_margin)
    write_preview(projection, crop_info, Path(preview_path))

    written_frames = None
    if args.output_tiff is not None:
        written_frames = write_cropped_movie(input_path, args.output_tiff.expanduser().resolve(), crop_info["square_crop_yx_yx"])

    summary: dict[str, Any] = {
        "input": str(input_path),
        "output_tiff": str(args.output_tiff.expanduser().resolve()) if args.output_tiff else None,
        "preview_png": str(Path(preview_path).expanduser().resolve()),
        "metadata_json": str(Path(metadata_path).expanduser().resolve()),
        "sample_frames_requested": args.sample_frames,
        "crop_margin": args.crop_margin,
        "written_frames": written_frames,
        "source": source_meta,
        "crop": crop_info,
        "human_qc_required": True,
        "human_qc_prompt": (
            "Open the preview PNG. Confirm that the main cell-imaging FOV is visible, "
            "not over-cropped, and not just black border/edge reflection."
        ),
    }

    Path(metadata_path).parent.mkdir(parents=True, exist_ok=True)
    Path(metadata_path).write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
