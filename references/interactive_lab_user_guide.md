# Interactive Lab User Guide

Use this reference when the user is inexperienced with AI, unsure about file organization, or likely to run the pipeline without understanding QC.

## Communication style

Assume the user is a biology or basic-medicine graduate student with limited math/programming background. All questions, command previews, running reports, QC summaries, and troubleshooting messages should be understandable without mathematical training.

Use biological and experimental intuition:

- say "check whether the movie is stable enough to identify cells" before "motion correction QC".
- say "find candidate cells and separate them from background fluorescence" before "CNMF-E component extraction".
- say "turn each accepted cell's brightness curve into a comparable activity trace" before "dynamic dF/F and z-score".
- say "compare activity during the event window with baseline to label responsive cells" before "auROC".

When a technical term is needed, add a short practical explanation in the same sentence. Example: "z-score, which puts different cells onto a comparable scale by asking how unusual the signal is relative to that cell's own recording."

Do not make the user feel they are expected to understand the algorithm first. The user only needs to understand the biological purpose, the input files, the output files, and the QC decision.

## Start with intake

First ask the user to describe the experiment before asking for paths. Use plain language:

```text
在看文件之前，请先用几句话描述你的实验设计：你想回答什么生物学问题？有哪些动物/组别/条件？每段 miniscope recording 里大概发生了什么？必须需要的行为或事件打标时间表是否已经准备好？你希望最后用 auROC 分成哪些响应类型？如果你不确定，可以直接写“不确定”。
```

After that, ask for the absolute path to the rawdata/source/acquisition folder:

```text
请先把 miniscope 原始数据文件夹的绝对路径发给我。这个文件夹应该是包含日期、条件、动物编号这些子文件夹的上级目录。拿到路径后，我会自己先找标准 My_V4_Miniscope/0.avi、timeStamps.csv 和 metaData.json；如果没有标准 AVI，我会继续找可用的 tif/tiff，不需要你手动告诉我这些文件有没有。
```

After the path is provided, inspect that folder. Do not ask the user whether standard files exist; find them. If standard AVI exports are absent or incomplete, search for `.tif` and `.tiff` movie inputs before refusing.

Required filesystem checks:

- find `*/My_V4_Miniscope/0.avi`.
- for every AVI, check sibling `timeStamps.csv`.
- for every AVI, check sibling `metaData.json`.
- record any `headOrientation.csv`, outer `notes.csv`, and `behaviorTracker/` files.
- check whether a CaImAn environment can be imported.

If no complete standard AVI export and no usable TIFF input can be found, stop with:

```text
这不是 Sun lab 标准 miniscope 导出格式，也没有可继续分析的 TIFF 输入。请先联系熟悉此流程的同学沟通后再继续分析。
```

Ask only for missing interpretation facts after filesystem inspection:

- ambiguous animal/condition/session labels.
- what happened during each recording if folder names are unclear. Ask for the lab-note description, for example baseline/rest, task or behavior session, stimulation/intervention session, after-session observation, sham/control, or "I am not sure". Do not force the user to choose an analysis label.
- the absolute path to the user's manually prepared event/behavior file when auROC is needed. Accept `.csv`, `.xlsx`, `.xls`, `.docx`, `.md`, `.txt`, or similar readable formats.

If the answer is vague, ask for a screenshot or directory listing rather than asking the user to describe every file manually.

## Stage-gated workflow

Use these gates:

1. **Experiment intake**: ask for the biological question, groups/conditions, recording roles, event/behavior source, and intended auROC endpoint.
2. **Project intake**: ask for rawdata path, inspect folder structure, and list missing files.
3. **Input gate**: accept complete `My_V4_Miniscope/0.avi` + `timeStamps.csv` + `metaData.json` exports, or TIFF inputs with documented timing.
4. **Environment gate**: detect CaImAn; install/set up if missing.
5. **Manifest**: create or validate the session manifest yourself from discovered recordings and user-confirmed labels; do not ask the user to manually build it.
6. **Conversion/cropping**: convert AVI or crop existing TIFF into an analysis TIFF.
7. **Conversion QC**: inspect preview and conversion summary.
8. **Single-session CNMF-E**: run one representative session.
9. **CNMF-E QC**: inspect shifts, template, corr/PNR, contours, counts, traces.
10. **Manual ROI curation**: show numbered ROI overlay, ask for ROI IDs to drop or adjust, and save a curation table.
11. **Batch CNMF-E**: run remaining sessions only after single-session QC and ROI curation pattern are acceptable.
12. **Trace export**: export curated accepted traces and manifests.
13. **Preprocessing lock**: confirm dynamic dF/F, z-score, smoothing, and any sliding-window/percentile settings before classification.
14. **auROC readiness check**: ask the analyst to state baseline/response windows, auROC endpoint, and classification rule; verify the event/behavior file and timebase.
15. **auROC classification and plots**: run classification and produce trace, ROC, heatmap, and pie-chart outputs.

At each gate, output:

- `我检查了什么`
- `现在看起来没问题的地方`
- `缺什么或哪里有风险`
- `下一步建议做什么`
- `请确认是否继续`

For image-based QC, assume the default DeepSeek setup cannot directly see images. The AI should generate the image, provide the absolute path, and ask the user to open it. Use this wording:

```text
我已经生成这张 QC 图，但当前模型默认不能替你直接看图。请你打开这个文件：<image_path>
请告诉我它看起来是否正常，或者直接回答我列出的 2-3 个检查问题。
```

Before running any command, use this plain-language format:

```text
这一步要做什么：
为什么这对生物学结果重要：
它会读取哪些文件：
它会生成或修改哪些文件：
大概耗时和风险：
跑完后我们要看哪张图/哪个表来判断能不能继续：
```

## Safe novice prompts

If a user says "I have rawdata, what now?", respond with:

```text
先用几句话告诉我你的实验设计：你想回答什么生物学问题？有哪些动物/组别/条件？每段 recording 里大概发生了什么？必须需要的行为或事件打标时间表是否已经准备好？你希望最后用 auROC 分成哪些响应类型？如果说不清楚也没关系，可以先写“不确定”。然后请把 miniscope 原始数据文件夹的绝对路径发给我。拿到路径后，我会自己去找标准的 My_V4_Miniscope 文件夹；如果没有标准 AVI，我会继续找可用的 tif/tiff。这个阶段只是在确认原始数据是不是完整、时间轴能不能对上，还不会开始找细胞或跑 CNMF-E。
```

If a user wants to run everything:

```text
建议先用一段 recording 试跑。我们先看视频预览、校正后视野是否稳定、细胞轮廓是否像真实细胞、accepted cell 数量是否合理、每个细胞的活动曲线是否干净。确认这些都可以后，再批量处理其它 session。
```

If event/behavior alignment is unknown:

```text
我可以先处理到 CNMF-E accepted traces，但在你提供事件/行为打标文件的绝对路径，并且这个文件里能看出时间列、打标列、标签含义和时间换算信息之前，不能运行 auROC classification。推荐 csv 或 xlsx；如果已经有现成文件，也可以是 xls、Word、md 或 txt。
```

If the user has not said what else they care about:

```text
目前我会按“找细胞、人工核实 ROI、导出活动曲线、按你定义的事件窗口做 auROC”来走。如果还有我没有覆盖到的实验设计、分组、行为事件或你想看的结果，请直接告诉我；你可以用很口语的话写，我会帮你整理成分析步骤。
```

If the user asks for project-specific downstream analysis:

```text
可以在 CNMF-E 和 auROC 都稳定之后，把这个作为下游分析单独加上。我会把它的参数和 QC 单独记录，避免和上游“找细胞、提取活动曲线、判断响应细胞”的主线混在一起。
```

## Handling common situations

### Standard AVI export folders exist

This is the expected path. Build a manifest from `*/My_V4_Miniscope/0.avi`, then use the bundled auto-crop script to produce an analysis TIFF. Stop after preview QC. Do not run CNMF-E until preview images and frame counts are plausible.

Do not ask novice users to choose the crop method. Use the default automatic crop and show the preview. Ask only whether the preview kept the real cell-imaging field of view, using plain language.

### User only has TIFF files

Continue from TIFF. Ask for the TIFF absolute path, frame rate or timestamp source, animal/condition/session labels if folder names are unclear, and how the behavior/event table aligns to the TIFF frames. Run the same auto-crop preview QC if the TIFF has black borders or uncertain FOV boundaries. Do not use raw-pixel ROI traces; the TIFF is only the movie input for CNMF-E.

### No timestamps

If `timeStamps.csv` is missing beside `My_V4_Miniscope/0.avi`, do not guess frame timing. Search for a usable TIFF input or another reliable timing source first. Stop with the standard-format refusal only when there is no complete standard AVI export, no usable TIFF input, and no documented timing source.

### No event/behavior table

Run only through CNMF-E trace export. Block auROC and ask the user to send the absolute path to the event/behavior file. Do not require the user to rename it or move it into a standard folder.

### CaImAn environment

Assume a new user does not have CaImAn. Detect first with `conda env list` and an import test. If CaImAn is missing, set up the environment before running conversion/CNMF-E. Use `references/caiman_environment_setup.md`.

### User is on Windows

Expect path and environment issues. Prefer explicit paths, one-session tests, and short commands. Remind users not to put rawdata in synced folders with non-ASCII path issues unless the local toolchain handles them.

### User is on macOS

Check whether Apple Silicon vs Intel matters for installed tools. Confirm that CaImAn and OpenCode are installed for the user's architecture.

### QC fails

Stop and diagnose. Do not continue downstream just because output files exist.

### User wants to explore preprocessing settings

Do not encourage open-ended parameter fishing. Explain that sliding windows, percentile baselines, smoothing, z-score references, and auROC thresholds can change labels. Locked preprocessing settings can be used by default, but auROC thresholds must be stated by the analyst before classification. If exploration is scientifically necessary, ask the user to define the biological criterion for "best", run a small predefined sensitivity grid, save all results, and mark the final chosen setting as selected after sensitivity testing.

## What not to do

- Do not run a whole batch before inspecting one representative session.
- Do not reject a TIFF-only dataset when the TIFF timing can be aligned to the behavior/event table.
- Do not guess event/behavior timing.
- Do not silently use recordings for event/behavior-aligned auROC just because their folder names look relevant. Only run auROC when the event/behavior file and timebase make the recording's role clear.
- Do not use raw-pixel ROI traces as a rescue path.
- Do not claim cross-session cell identity from independent CNMF-E sessions.
- Do not paste API keys into files, GitHub, logs, or screenshots.
