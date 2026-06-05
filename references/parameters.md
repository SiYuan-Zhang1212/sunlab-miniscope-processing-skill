# Parameters

These defaults come from Sun lab internal miniscope/CNMF-E workflow. Treat them as starting values, not universal constants.

## Acquisition

- Typical frame rate: `30 Hz`.
- Use metadata and timestamps to verify frame rate, frame count, and duration.
- Preferred raw movie input: `<source_root>/<date>/<condition>/<mouse_id>/<recording_folder>/My_V4_Miniscope/0.avi`.
- Existing TIFF stacks are acceptable movie inputs when frame rate/timing and event/behavior alignment are documented.
- Required nearby files for standard AVI exports: `My_V4_Miniscope/timeStamps.csv` and `My_V4_Miniscope/metaData.json`.
- Event/behavior timing is experiment-specific. For behavior-coupled miniscope, use a behavior event file, TTL log, or manually curated annotation with a defined timebase.
- The Figure 4-style stimulation example uses 15 cycles of `10 s on / 10 s off` after a `300 s` baseline. This is only a stimulation-specific example.

## Analysis TIFF generation / FOV crop

- Default crop estimation: use `scripts/auto_crop_miniscope_fov.py` or an equivalent local script on AVI or TIFF input. The AI chooses this automatically; do not ask novice users to choose the crop method.
- Sample frames: `120`.
- Crop margin: `10 px`.
- Save mean/max preview and conversion summary for every run.
- The preview, not the method name, decides whether the crop is acceptable.

## Motion correction and CNMF-E

Starting values:

| Parameter | Value |
|---|---:|
| `gSig` | `3 3` |
| `gSiz` | `13 13` |
| `min_corr` | `0.75` |
| `min_pnr` | `10.0` |
| `min_SNR` | `2.5` |
| `rval_thr` | `0.85` |
| `SNR_lowest` | `0.5` |
| `rval_lowest` | `-1.0` |
| `rf` | `40` |
| `stride` | `20` |
| `merge_thr` | `0.7` |
| rigid `max_shifts` | `6 6 px` |

Use rigid motion correction by default unless there is clear evidence that piecewise-rigid correction is needed and improves QC.

## CNMF-E acceptance and merge records

CNMF-E has internal component-evaluation and merge rules. Do not invent a lab rule such as "cells may not overlap by X%" unless the local script actually computes that metric and applies that threshold.

Always record these parameter groups when available in the script output:

| Parameter group | Parameters to record | Plain meaning |
|---|---|---|
| initialization / seeding | `method_init`, `gSig`, `gSiz`, `min_corr`, `min_pnr`, `rf`, `stride` | how candidate cells are first found |
| 1p background model | `center_psf`, `ring_size_factor`, `only_init_patch`, `low_rank_background`, `update_background_components` | how local background fluorescence is handled |
| quality filtering | `min_SNR`, `SNR_lowest`, `rval_thr`, `rval_lowest`, `use_cnn`, `min_cnn_thr`, `cnn_lowest` when used | how candidate cells are accepted/rejected |
| merging / duplicates | `merge_thr` or `merge_thresh`, `max_merge_area`, `thresh_overlap` when used | how components that look like the same cell or too-similar signals are merged/handled |
| motion correction | rigid/nonrigid mode, `max_shifts`, template, shift summary | whether the movie was stable enough to find cells |

Practical rule for overlap: CNMF-E spatial footprints can be close or partially overlapping. A fixed overlap percentage is not the main default biological QC rule. The lab-facing QC should ask whether contours look like separate cell-like footprints, obvious duplicate fragments, or a merged blob. If a script reports an overlap/IoU metric, report the exact metric name and threshold; otherwise do not state an overlap percentage.

The component table should preserve per-component QC metrics when available: accepted/rejected label, SNR, spatial correlation/r-value, CNN score if used, area, centroid, and any merge/overlap flags emitted by the script.

## Trace source

- Raw-like fluorescence: `F = C + YrA`.
- Accepted-only trace arrays are the default source for downstream analysis.
- Do not use raw TIFF pixel values as the main trace source.

## Manual ROI curation

- Every CNMF-E run should produce a numbered ROI overlay before final trace export.
- Manual curation is a keep/drop/flag step on CNMF-E components, not raw-pixel ROI extraction.
- Record the numbered overlay path, curation CSV path, ROI IDs removed or flagged, reason for each decision, and curated accepted count.
- If the numbered overlay is missing or ROI IDs are unreadable, regenerate the overlay before asking the analyst to curate.

## Dynamic dF/F and z-score

Current internal default:

| Setting | Value |
|---|---:|
| dynamic baseline tau1 | `30 s` |
| dynamic baseline tau2 | `600 s` |
| rolling percentile | `25` |
| F0 floor percentile | `8` |
| z-score reference | full recording |

Note: if a helper script has a different built-in default, explicitly pass the values above when reproducing the current workflow.

## Preprocessing lock and sensitivity testing

Sliding windows, rolling percentile, F0 floor, smoothing, and z-score reference can change response labels. The default workflow should use the locked internal preprocessing settings above unless the analyst gives a reason to test alternatives. auROC thresholds are not locked internal defaults; they are part of the classification rule that the analyst must state before running auROC.

If preprocessing exploration is requested, treat it as sensitivity analysis, not informal result shopping. Before running it, record:

- the biological or QC reason for testing alternatives.
- the exact parameter grid.
- the criterion used to choose the final setting.
- how many cell labels changed across settings.
- whether the reported final analysis used fixed defaults or sensitivity-selected settings.

If the analyst wants to compare multiple auROC thresholds, treat that as a separate threshold-sensitivity analysis with prespecified candidate thresholds and a reporting rule. Do not silently choose thresholds after seeing which result looks best.

## auROC endpoint

The generic auROC endpoint requires a readable event/behavior file, timebase, baseline/response windows, and a classification rule stated by the analyst. The Figure 4-style stimulation endpoint is one specific example:

| Setting | Value |
|---|---:|
| trace kind | z-scored dynamic dF/F |
| temporal smoothing | moving average, `3 frames` |
| sample type | frame-level |
| event source | stimulation log / inferred stimulation schedule |
| baseline comparison | final `180 s` before first stimulation onset |
| response window | `0 to 10 s` after stimulation onset |
| excited threshold | analyst-defined; must be stated before running |
| inhibited threshold | analyst-defined if a bidirectional endpoint is used |

Do not apply the Figure 4-style stimulation windows to behavior-only or unrelated experiments. For those projects, derive baseline/response windows from the user-provided behavior/event table and the analyst's stated classification rule.

Do not use a built-in default auROC threshold. Before running classification, ask the analyst to state the excited threshold, whether an inhibited class is needed, and the inhibited threshold if applicable. For an excited/noresponse endpoint, classify cells above the analyst-defined excited threshold as excited and all remaining accepted cells as noresponse. For a bidirectional endpoint, explicitly report both analyst-defined thresholds and the three-class rule.

Required figure outputs for auROC reports are trace plot, ROC plot, heatmap, and pie chart. Keep color meaning, labels, sorting, and naming consistent across sessions.

## Parameters to always report

- frame rate.
- number of frames and movie dimensions after conversion/cropping.
- motion-correction mode and maximum shifts.
- CNMF-E seed thresholds and quality thresholds.
- total/accepted/rejected component counts.
- manual ROI curation overlay, curation table, removed/flagged ROI IDs, and curated accepted count.
- trace source and dF/F settings.
- z-score reference.
- preprocessing status: fixed defaults or sensitivity-selected settings.
- auROC event/epoch source, sample type, baseline window, response/epoch window, smoothing, endpoint, thresholds, and classification rule.
- required figure paths: trace, ROC, heatmap, and pie chart.
