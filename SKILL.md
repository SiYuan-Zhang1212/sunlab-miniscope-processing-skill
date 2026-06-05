---
name: sunlab-miniscope-processing-skill
description: Use when Sun lab or an internal lab member needs to process miniscope movies through experimental-design intake, automatic FOV cropping, CaImAn CNMF-E, numbered ROI review/manual curation, curated accepted traces, locked preprocessing, and event/behavior-aligned auROC response classification after the user provides a readable event/behavior file path and timebase. This skill covers Sun lab's internal workflow for locating standard My_V4_Miniscope/0.avi recordings or user-provided TIFF stacks, validating timing metadata when available, installing or detecting a CaImAn environment, session manifests, AVI/TIFF conversion and QC, motion correction, CNMF-E accepted components, C + YrA traces, dynamic dF/F, z-scoring, required trace/ROC/heatmap/pie plots, and auROC labels. It is not a vendor-agnostic miniscope standard and should not be assumed compatible with unvalidated hardware or acquisition formats.
metadata:
  short-description: Internal miniscope CNMF-E to auROC workflow
---

# Sun Lab Miniscope Processing Pipeline

## Core rule

Run the reusable pipeline only through auROC response classification:

`experimental-design intake -> standard My_V4_Miniscope/0.avi or existing TIFF stack -> session manifest -> CaImAn environment check/setup -> automatic FOV crop / analysis TIFF QC -> motion correction/CNMF-E -> numbered ROI review/manual curation -> accepted components -> C + YrA traces -> locked preprocessing -> event/behavior-aligned auROC classification -> required plots`

This is an internal-lab workflow built from Sun lab's miniscope/CNMF-E experience. It does not promise compatibility with other miniscope vendors, microscope versions, camera encodings, or stimulation hardware.

## Interactive operating mode

Most lab users of this skill may be new to AI and may have limited math/programming background. Guide them step by step instead of giving a long command dump.

Use plain, biology-facing language for every interaction, including questions, command previews, progress updates, QC reports, error messages, and final summaries. Prefer explanations based on cells, fluorescence traces, field of view, recording time, behavior/event windows, and whether the output is biologically usable. Avoid unexplained mathematical or computer-science jargon. If a technical term is necessary, define it briefly in practical lab terms.

Assume the default OpenCode + DeepSeek workflow is text-only unless a vision-capable tool/model is explicitly available. The AI can generate preview images, QC contact sheets, file paths, and numeric summaries, but must not claim to have visually inspected images if it cannot actually see them. For visual QC, ask the user to open the generated preview/contour/trace image and answer a short plain-language checklist.

Default behavior:

1. First ask the user to describe the experimental design in plain lab language before asking for paths or running commands. Ask for the biological question, animals/groups/conditions, what happens during each recording, what event/behavior file exists, and what endpoint they want from auROC. Then ask for the absolute path to the rawdata/source/acquisition folder.
2. Prefer standard exports containing `My_V4_Miniscope/0.avi`, `My_V4_Miniscope/timeStamps.csv`, and `My_V4_Miniscope/metaData.json`. If the user only has TIFF stacks, continue with TIFF as the movie input as long as frame rate/timing and event-behavior alignment can be documented. If neither standard AVI nor usable TIFF input exists, stop with: "这不是 Sun lab 标准 miniscope 导出格式，也没有可继续分析的 TIFF 输入。请先联系熟悉此流程的同学沟通后再继续分析。"
3. Detect whether a usable CaImAn environment already exists. If not, treat environment setup as the next required stage before conversion/CNMF-E.
4. Ask only for decisions that cannot be discovered from files. Ambiguous animal/condition/session labels may need confirmation. For auROC, ask the user to provide the absolute path to their manually prepared event/behavior file; accept `.csv`, `.xlsx`, `.xls`, `.docx`, `.md`, `.txt`, or similar readable formats, then inspect it and explain what timing information is still missing.
5. Separate reading/checking from mutating/running. Do not run heavy processing until the user understands the next step.
6. Before each command, explain in plain language what the command is doing, why this step matters biologically, what files it reads, what files it will create/change, expected runtime/cost risk, and what QC artifact will be inspected.
7. After each stage, stop and present a plain-language QC checklist. For image-based QC, provide the image path and ask the user to inspect it manually if the current model cannot see images. Continue only after the user confirms or asks to proceed.
8. If event/behavior alignment is missing, process only through accepted traces and block auROC until the user supplies an absolute path to a readable event/behavior file and enough timebase information.
9. Prefer one-session trial runs before batch processing.
10. Before finalizing an analysis plan, remind the user: "如果还有我没有覆盖到的实验设计、分组、行为事件或你想看的结果，请直接告诉我；我会把它加入流程或解释为什么不能加。"
11. Keep API/key/data-security reminders short but explicit when helping with OpenCode, DeepSeek, GitHub, or public repositories.

For detailed novice interaction patterns, read `references/interactive_lab_user_guide.md`.

## First pass

1. Confirm the acquisition format and metadata before touching CNMF-E:
   - movie source: standard miniscope export folder containing `My_V4_Miniscope/0.avi`, or an existing TIFF stack with documented timing.
   - frame rate, frame count, timestamps, dropped-frame risk.
   - animal, condition, recording segment, and event/behavior timebase if auROC is requested.
   - each recording's experiment role in plain lab terms: what happened during this video, whether it has event/behavior timestamps for auROC, and whether it should be used only for trace extraction/QC.
2. Build or validate a session manifest before conversion or analysis. The AI should create this bookkeeping file from discovered recordings and user-confirmed labels; do not ask novice users to manually create or fill a manifest.
3. Detect or install a CaImAn environment before running CaImAn-dependent steps.
4. Use the bundled `scripts/auto_crop_miniscope_fov.py` reference script, or an equivalent local script, to automatically crop the circular miniscope FOV from AVI or TIFF input into an analysis TIFF. Do not ask novice users to choose a crop method. Record the crop method and preview projections, then ask the user to inspect whether the real cell-imaging field of view was kept.
5. Run motion correction and CNMF-E per session.
6. Generate numbered ROI overlays and a manual curation table. Ask the user to inspect ROI numbers and provide ROI IDs to drop or adjust before final accepted traces are exported.
7. Export curated accepted CNMF-E components and traces.
8. Convert accepted raw-like traces to dynamic dF/F and z-score only after preprocessing choices are locked. Do not invite broad parameter fishing by default; if preprocessing exploration is requested, treat it as a separate sensitivity analysis with a predefined grid and record why the final setting was chosen.
9. Run auROC only when the user-provided event/behavior file, timebase, baseline/response windows, and classification rule are valid and explicitly stated by the analyst.

For the expected acquisition folder layout, read `references/acquisition_layout.md`. For event/behavior table requirements, read `references/event_behavior_table.md`. For CaImAn setup, read `references/caiman_environment_setup.md`. For command templates and output names, read `references/command_templates.md`.

If the user is asking how to install OpenCode, connect DeepSeek, or install this skill, read `references/opencode_deepseek_setup_cn.md`.

If a user starts from an already converted TIFF, proceed normally. Ask for the TIFF path, frame rate, any timestamp file or timing notes, and how the TIFF timebase aligns with the event/behavior file. Do not extract raw-pixel ROI traces; use the TIFF as the movie input for motion correction/CNMF-E.

## Accepted trace principle

Use CNMF-E-derived traces, mainly raw-like fluorescence `F = C + YrA`, as the trace source. Avoid extracting analysis traces directly from raw TIFF pixels because raw-pixel ROI traces can be contaminated by field-wide brightness shifts, motion residuals, neuropil/background signal, and non-cellular fluorescence.

Use only accepted CNMF-E components for downstream classification. Record total, accepted, and rejected component counts for every session.

## Parameters

Always document:

- acquisition frame rate and whether it was read from metadata or manually verified.
- CNMF-E seed and quality thresholds.
- motion correction mode and shift QC.
- dynamic dF/F baseline settings.
- z-score reference frames.
- auROC baseline and response windows.
- auROC thresholds and whether the endpoint is excited/noresponse or bidirectional excited/inhibited/nonresponsive.
- manual ROI curation source: numbered overlay path, curation CSV path, ROI IDs dropped/adjusted, and reasons.
- preprocessing choices and whether they were fixed a priori or selected after sensitivity testing.
- required figure outputs: trace plot, ROC plot, heatmap, and pie chart for auROC classification.

For the current internal parameter defaults and tuning notes, read `references/parameters.md`.

## QC gates

Before accepting a session, inspect:

- TIFF preview mean/max projections and crop box.
- motion-correction shift traces and template.
- correlation image and PNR image.
- accepted-component contours over the correlation image.
- numbered ROI curation overlay and curation table.
- accepted-cell count and component table.
- accepted trace heatmaps or per-cell traces.
- auROC summary and class counts.

If the accepted components are implausibly sparse, dense, non-cellular, merged, or dominated by edge/background artifacts, tune CNMF-E and rerun. Do not rescue a bad run by falling back to raw-pixel ROI extraction.

For decision boundaries and common failure modes, read `references/qc_and_decisions.md`.

## Do not use for main analysis

Do not use these routes as the main result unless the user explicitly asks for a historical/QC comparison:

- raw-pixel ROI trace extraction.
- union-ROI raw-pixel trace extraction.
- fixed reference ROI extraction from raw TIFFs.
- claiming full cross-session cell identity from independent CNMF-E runs.

Cross-session ROI matching may be used only as conservative QC/reference unless a separate manually validated registration workflow is performed.

## Reporting

When summarizing a run, report:

- number of sessions and accepted components per session.
- trace source: accepted CNMF-E `C + YrA`.
- manual ROI curation: numbered overlay path, ROI IDs removed or flagged, and curated accepted count.
- dF/F and z-score settings.
- preprocessing status: fixed internal defaults or sensitivity-tested choices with the selection rule.
- auROC sample type, baseline window, response window, smoothing, and thresholds.
- response-label counts per session.
- required auROC figures: trace plot, ROC plot, heatmap, and pie chart.
- limitations: session-independent components; no full cross-session identity claim.

For manuscript-ready wording, use the separate methods document if present in the workspace.
