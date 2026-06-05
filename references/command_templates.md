# Command Templates

Use these as interface templates, not as literal paths. Replace placeholders before running.

Before running any command, explain it in plain language for a biology/basic-medicine user. The explanation must cover:

- what the step does in experimental terms.
- why it matters for reliable cell-level calcium results.
- which files will be read.
- which files will be created or changed.
- what QC plot/table will decide whether to continue.
- expected runtime and whether it may consume API credits, disk space, or heavy compute.

Avoid unexplained algorithm words. If a term such as motion correction, CNMF-E, dF/F, z-score, or auROC is needed, add a short practical explanation.

## Folder convention

Recommended internal structure:

```text
<project_root>/
  acquisition/        # original hardware export folders
  docs/
  raw_tiff/           # generated analysis TIFFs, or accepted existing TIFF inputs
  upstream/
  results/
  code/
```

Keep raw data outside the skill repository. The skill repository should contain workflow instructions only.

Expected standard AVI layout under `acquisition/`:

```text
<project_root>/acquisition/<date>/<condition>/<mouse_id>/<recording_folder>/My_V4_Miniscope/0.avi
```

The standard starting point is `0.avi`, but an existing TIFF stack is also acceptable when frame rate/timing and event/behavior alignment are documented.

## 1. Build a session manifest

Goal: discover every `*/My_V4_Miniscope/0.avi` recording and any user-provided TIFF stack, then create one manifest row per movie before conversion/cropping or CNMF-E.

Before creating the manifest, verify that every discovered AVI has:

- `My_V4_Miniscope/timeStamps.csv`
- `My_V4_Miniscope/metaData.json`

If these files are missing, search for usable TIFF inputs before stopping. Stop only when there is neither a complete standard AVI export nor a TIFF movie with enough timing information to continue.

For TIFF inputs, verify or ask for:

- TIFF path.
- frame rate or timestamp file.
- recording duration.
- animal/condition/session labels if not clear from folder names.
- how event/behavior times align to the TIFF frames.

Required fields:

- `run_name`
- `date`
- `condition`
- `mouse`
- `segment`
- `source_movie`
- `source_type`
- `timestamp_csv`
- `metadata_json`
- `timing_notes`
- `frame_count`
- `duration_sec`
- `fs_hz`
- `event_windows_sec` or `stimulus_windows_sec` when using stimulation-specific scripts
- `analysis_tiff`

Template:

```bash
python <project_root>/code/prepare_sessions.py \
  --source-root <project_root>/acquisition \
  --project-root <project_root>
```

If the data are not from the same acquisition layout as Sun lab's standard export, continue only if a TIFF movie input and enough timing information are available. Do not assume folder names encode condition, mouse, or segment correctly.

## 2. Check or install CaImAn

Goal: verify that the machine can import CaImAn before running CaImAn-dependent processing.

Template:

```bash
conda env list
conda activate caiman
python -c "import caiman as cm; print(cm.__version__)"
python -c "import tifffile, PIL, cv2; print('auto-crop dependencies OK')"
caimanmanager --help
```

If this fails, install/setup CaImAn before continuing. See `caiman_environment_setup.md`.

## 3. Auto-crop AVI/TIFF to analysis TIFF

Goal: produce cropped multi-page analysis TIFF stacks plus conversion logs, crop metadata, and preview images from either standard `My_V4_Miniscope/0.avi` files or existing TIFF stacks.

Crop method rule: use the bundled `scripts/auto_crop_miniscope_fov.py` reference script by default, or an equivalent local script. This means the script samples frames, makes a summary image, finds the largest bright field-of-view region, and keeps a square region with a small margin. Do not ask the user to choose this method. Explain it as: "我会让本地脚本自动去掉明显的黑边，尽量保留真正能看到细胞的圆形视野。DeepSeek 不需要看图，它会运行这个脚本。"

Template:

```bash
python <skill_dir>/scripts/auto_crop_miniscope_fov.py \
  --input <source_avi_or_tiff> \
  --output-tiff <project_root>/raw_tiff/<run_name>.tif \
  --preview-png <project_root>/raw_tiff/<run_name>.preview.png \
  --metadata-json <project_root>/raw_tiff/<run_name>.conversion_summary.json \
  --sample-frames 120 \
  --crop-margin 10
```

Expected outputs per run:

- `<run_name>.tif`
- `<run_name>.conversion_summary.json`
- `<run_name>.preview.png`

QC before continuing: preview image should show the intended FOV, not a cropped-out field, black border artifact, or unrelated bright object.

If using a text-only model such as the default DeepSeek setup, do not claim to have seen the preview. Give the user the preview path and ask them to open it:

```text
我已经生成 preview，但当前模型默认不能替你直接看图。请打开这个文件：<preview_png_path>
请只帮我确认三件事：
1. 能不能看到细胞所在的主要成像视野？
2. 有没有明显把有效视野裁掉？
3. 有没有只保留黑边、边缘亮线或反光点？
如果 1 是“能”，2 和 3 是“没有”，我再继续下一步。
```

Use conversion-summary values such as frame count, crop box size, and output dimensions as supporting checks, but do not treat numeric checks as a replacement for human preview confirmation.

If the automatic crop fails, stop before CNMF-E. Do not ask the user to name a different crop algorithm. Instead, describe the failure using the preview and either rerun with an adjusted crop option supported by the local script or ask someone familiar with the workflow to set the crop box.

## 4. Run CNMF-E

Goal: run motion correction and CNMF-E independently for each session.

Template:

```bash
python <project_root>/code/run_cnmfe_1p.py \
  --input <project_root>/raw_tiff/<run_name>.tif \
  --output-dir <project_root>/upstream/<output_prefix>_<run_name> \
  --run-name <run_name> \
  --fr <fs_hz> \
  --backend single \
  --n-processes 1 \
  --gSig 3 3 \
  --gSiz 13 13 \
  --min-corr 0.75 \
  --min-pnr 10.0 \
  --min-snr 2.5 \
  --rval-thr 0.85 \
  --merge-thr 0.7
```

Expected outputs per run:

- `<run_name>_cnmfe.log`
- `<run_name>_params.json` with motion, initialization, quality-filter, merge, and background-model parameters.
- `<run_name>_summary.json`
- `<run_name>_rigid_shifts.png`
- `<run_name>_rigid_template.npy`
- `<run_name>_rigid_template.png`
- `<run_name>_cn_filter.png`
- `<run_name>_pnr.png`
- `<run_name>_accepted_contours.png`
- `<run_name>_accepted_idx.npy`
- `<run_name>_rejected_idx.npy`
- `<run_name>_cnmfe.hdf5`

The component table or summary should preserve per-component QC metrics when available: accepted/rejected status, SNR, spatial correlation/r-value, CNN score if used, component area, centroid, and merge/overlap flags if the local script computes them.

Do not claim a fixed "maximum cell overlap percent" unless the script explicitly computes and applies that threshold. For ordinary lab-facing QC, use accepted-contour overlays to check whether components look like separate cells, merged blobs, fragments, or non-cellular artifacts.

## 5. Manual ROI curation

Goal: let the analyst remove or flag unwanted CNMF-E components after viewing a numbered ROI overlay. This is not raw-pixel ROI extraction; it is manual review of CNMF-E components.

The CNMF-E/export code should create a numbered ROI overlay where every candidate or accepted ROI has a visible ID. If the local CNMF-E script does not create one, use the bundled helper:

```bash
python <skill_dir>/scripts/make_numbered_roi_overlay.py \
  --model <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_cnmfe.hdf5 \
  --accepted-idx-path <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_accepted_idx.npy \
  --background <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_rigid_template.npy \
  --out-png <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_roi_numbered_overlay.png \
  --out-csv <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_roi_centroids.csv
```

If the overlay does not show ROI IDs clearly, regenerate it before asking the user to curate.

Template for creating a curation CSV:

```bash
python <skill_dir>/scripts/make_roi_curation_template.py \
  --component-table <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_component_table.csv \
  --out-csv <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_roi_curation.csv
```

Ask the user:

```text
请打开这个带编号的 ROI 图：<roi_numbered_overlay_path>
如果有不想保留的 ROI，请把编号发给我，例如：删除 3, 8, 12，原因是边缘/血管/灰尘/不像细胞。
如果有需要人工调整但不能直接删除的 ROI，也请写编号和原因。当前流程默认只做 keep/drop；真正重画 ROI 需要熟悉流程的人确认。
```

Expected curation outputs:

- `<run_name>_roi_numbered_overlay.png`
- `<run_name>_roi_curation.csv`
- `<run_name>_accepted_idx_curated.npy`
- `<run_name>_rejected_by_manual_roi_qc.csv`

After the user provides ROI IDs to drop or flag, update the curation CSV and apply it:

```bash
python <skill_dir>/scripts/apply_roi_curation.py \
  --accepted-idx <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_accepted_idx.npy \
  --curation-csv <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_roi_curation.csv \
  --out-accepted-idx <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_accepted_idx_curated.npy \
  --out-rejected-csv <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_rejected_by_manual_roi_qc.csv
```

Record the ROI IDs removed/flagged and reasons in the run summary. Export traces from curated accepted indices when manual curation exists.

Batch wrapper template:

```bash
python <project_root>/code/run_cnmfe_batch.py \
  --manifest <project_root>/docs/session_manifest.csv \
  --output-prefix <output_prefix> \
  --min-corr 0.75 \
  --min-pnr 10.0 \
  --min-snr 2.5 \
  --rval-thr 0.85 \
  --merge-thr 0.7
```

## 6. Export accepted traces

Goal: export CNMF-E-derived traces and curated accepted-only arrays.

Template:

```bash
python <project_root>/code/export_cnmfe_traces.py \
  --model <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_cnmfe.hdf5 \
  --output-dir <project_root>/upstream/<output_prefix>_<run_name> \
  --run-name <run_name> \
  --accepted-idx-path <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_accepted_idx_curated.npy \
  --fr <fs_hz>
```

If a legacy stimulation-specific trace export script requires stimulation arguments, fill them only for stimulation experiments with a documented stimulation schedule. Do not ask behavior-only users for stimulation onset.

Expected trace outputs:

- `<run_name>_F_accepted_cnmfe.npy`
- `<run_name>_C_accepted_cnmfe.npy`
- `<run_name>_S_accepted_cnmfe.npy`
- `<run_name>_F_dff_accepted_cnmfe.npy`
- `<run_name>_F_classic_dff_accepted_cnmfe.npy`
- `<run_name>_component_table.csv`
- `<run_name>_trace_manifest.json`
- accepted trace plots and heatmaps.

Use `F_accepted` from `C + YrA` as the raw-like trace source for dynamic dF/F and auROC classification.

## 7. Lock preprocessing choices

Goal: confirm the preprocessing settings before auROC. Current internal defaults are dynamic dF/F with tau1/tau2, rolling percentile, F0 floor percentile, full-recording z-score, and optional moving-average smoothing.

Do not run broad sliding-window/percentile/smoothing searches as the default workflow. If the analyst wants to explore preprocessing settings, require:

- a short biological reason for exploring.
- a predefined parameter grid.
- a criterion for choosing the final setting.
- a sensitivity summary showing how labels change.
- a note that the final setting was selected after sensitivity testing.

If no exploration is requested, use the locked internal defaults and record them.

## 8. Run auROC classification

Goal: classify accepted components using aligned baseline and response/analysis windows. Run this only after the user provides an absolute path to a readable event/behavior file and enough timebase information.

Before running, ask the analyst to state the classification rule in their own words:

```text
请确认 auROC 分类规则：哪些事件进入分析？baseline window 是什么？response window 是什么？最后分成 excited/noresponse，还是 excited/inhibited/nonresponsive？阈值是多少？
```

Figure 4-style frame-level endpoint template. Thresholds are placeholders; ask the analyst to define them before running:

```bash
python <project_root>/code/classify_cnmfe_ti_auroc.py \
  --trace-manifest <project_root>/upstream/<output_prefix>_<run_name>/<run_name>_trace_manifest.json \
  --trace-kind zscored_dff \
  --zscore-reference full_recording \
  --out-dir <project_root>/results/auroc/<run_name> \
  --classify-mode auroc_only \
  --responsive-trials-mode all \
  --baseline-sec 10.0 \
  --response-start-sec 0.0 \
  --response-stop-sec 10.0 \
  --baseline-comparison-mode full_base_mean \
  --full-base-frame-baseline-sec 180.0 \
  --dynamic-baseline-tau1 30.0 \
  --dynamic-baseline-tau2 600.0 \
  --dynamic-baseline-percentile 25.0 \
  --f0-floor-percentile 8.0 \
  --auroc-sample-type frame \
  --temporal-smoothing moving_average \
  --temporal-smoothing-window-frames 3 \
  --excit-thresh <analyst_defined_excited_threshold> \
  --inhib-thresh <analyst_defined_inhibited_threshold_if_used>
```

Do not fill threshold placeholders from memory. For an excited/noresponse endpoint, report cells above the analyst-defined excited threshold as excited and all others as noresponse. For a bidirectional endpoint, report cells above the analyst-defined excited threshold as excited, cells below the analyst-defined inhibited threshold as inhibited, and the rest as nonresponsive. State which endpoint and thresholds were used.

Expected outputs:

- per-cell auROC/classification table.
- `ti_auroc_summary.json`.
- `README.md` documenting trace source, windows, smoothing, dynamic dF/F, z-score reference, and thresholds.
- required plots: trace plot, ROC plot, heatmap, and pie chart. Keep style, labels, color meaning, and output naming consistent across sessions.
