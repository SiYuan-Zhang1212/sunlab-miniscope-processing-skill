# QC and Decisions

## Session-level QC

Default DeepSeek/OpenCode use may be text-only. If the current model/tool cannot actually view images, do not claim visual inspection. Give the user the preview/plot path and ask them to inspect it manually with a short checklist. Use numeric summaries only as supporting evidence.

Accept a session only after reviewing:

- conversion summary: frames written match timestamps closely.
- TIFF preview: FOV is visible, centered, and not over-cropped.
- crop decision: the default automatic crop kept the cell-imaging field of view rather than black borders, edge artifacts, or unrelated bright objects.
- motion shifts: shifts are plausible and not dominated by sustained large jumps.
- motion template: recognizable FOV without severe blur.
- correlation image: cellular structure is visible enough to seed CNMF-E.
- PNR image: candidate cells are not only edges, vessels, or dust.
- accepted contours: components look cell-like and spatially plausible.
- numbered ROI overlay: ROI IDs are readable and let the analyst name components to keep/drop/flag.
- manual ROI curation table: removed or flagged ROI IDs have plain reasons and curated accepted count is recorded.
- trace heatmaps: accepted traces are not dominated by global artifacts.

## CNMF-E internal filters vs lab QC

CNMF-E may accept or reject components using internal metrics such as trace SNR, spatial correlation/r-value, CNN score when enabled, and merge thresholds. The lab QC does not replace these rules, but it must document them and visually check whether accepted components are biologically plausible.

Do not ask a novice user to decide a numeric "cell overlap percent." Ask them to inspect accepted-contour overlays for plain biological problems:

- two nearby real-looking cells were merged into one blob.
- one cell was split into several small fragments.
- edge, vessel, dust, or background patches were accepted as cells.
- the same footprint appears duplicated.

If the local script computes an explicit overlap metric such as IoU or `thresh_overlap`, report the metric and threshold in the run summary. If it does not, do not invent a percent-overlap rule.

## CNMF-E tuning symptoms

If there are too few accepted cells:

- inspect correlation/PNR images before changing thresholds.
- consider lowering `min_corr` modestly.
- confirm `gSig/gSiz` matches apparent cell size.
- check whether crop or motion correction failed.

If there are too many accepted cells:

- inspect contours for fragments, background patches, and duplicate components.
- consider increasing `min_corr`, `min_pnr`, `min_SNR`, or `rval_thr`.
- check merge threshold and spatial footprints.

If components are merged:

- reduce expected component size only if cells are visibly smaller.
- inspect overlap and contour plots.
- avoid interpreting merged components as single cells.

If traces show global brightness events:

- check motion correction and stimulation artifacts.
- do not switch to raw-pixel ROI traces as a rescue.
- document the artifact and decide whether the session should be excluded or rerun.

## Main-analysis boundaries

Use session-independent accepted CNMF-E components for the main pipeline. Accepted cells from different sessions should not be described as the same cells unless a separate manually validated registration workflow exists.

The following are not main-analysis trace sources:

- raw-pixel ROI extraction.
- union ROI extraction.
- fixed reference ROI extraction from raw TIFFs.
- raw TIFF intensity traces extracted after CNMF-E only to force cross-session matching.

These may be shown only as historical comparisons or QC when explicitly requested.

## auROC decision boundaries

Before running auROC, lock:

- which sessions are eligible.
- event/epoch source and response windows.
- baseline comparator.
- whether smoothing is applied.
- whether endpoint is excited/noresponse or bidirectional.
- minimum trial/frame validity rules, if any.

After running auROC, report class counts per session and keep per-cell source data. Do not summarize only percentages without accepted-cell counts.

Required auROC figures are trace plot, ROC plot, heatmap, and pie chart. Keep style, labels, color meaning, cell ordering, and output naming consistent across sessions.

Before choosing preprocessing alternatives such as sliding windows, percentile baselines, smoothing, or z-score reference, require a small predefined sensitivity plan. Record the biological/QC reason, parameter grid, final selection criterion, and how many labels changed. If no such plan exists, keep the locked internal preprocessing defaults. auROC thresholds are not internal defaults; ask the analyst to define them before classification. If multiple thresholds are compared, document that as threshold sensitivity analysis.

## Downstream extensions

After auROC classification, additional downstream analyses can be designed when the experimental question requires them. Keep their definitions, parameters, and QC records separate from the upstream CNMF-E / auROC workflow.
