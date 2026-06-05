# Acquisition Folder Layout

This workflow prefers the miniscope hardware export folder, but can also continue from an existing TIFF stack when timing and event/behavior alignment are documented.

## Standard layout

The expected recording layout is:

```text
<source_root>/
  <date>/
    <condition>/
      <mouse_id>/
        <recording_folder>/
          My_V4_Miniscope/
            0.avi
            timeStamps.csv
            metaData.json
            headOrientation.csv
          behaviorTracker/
            metaData.json
            pose.csv
          metaData.json
          notes.csv
```

Example pattern:

```text
<source_root>/2026_04_30/0Hz/6号鼠/09_27_58/My_V4_Miniscope/0.avi
```

The standard raw movie input is `My_V4_Miniscope/0.avi`. If the user only has a TIFF stack, accept the TIFF as the movie input and continue, as long as frame rate/timing and event/behavior alignment can be documented.

Do not ask the user whether the required AVI/CSV/JSON files exist. Search for them directly. If no standard AVI export and no usable TIFF input can be found, stop the analysis and say:

```text
这不是 Sun lab 标准 miniscope 导出格式，也没有可继续分析的 TIFF 输入。请先联系熟悉此流程的同学沟通后再继续分析。
```

## Fields inferred from folders

Typical inference:

- `<date>`: acquisition date, for example `2026_04_30`.
- `<condition>`: stimulation/control condition, for example `20hz`, `20Hz`, `0Hz`, or equivalent lab naming.
- `<mouse_id>`: animal folder, often like `6号鼠`.
- `<recording_folder>`: session segment or recording timestamp, for example `09_27_58`, `post`, or a mouse-specific label.
- `My_V4_Miniscope/0.avi`: raw miniscope movie.
- `My_V4_Miniscope/timeStamps.csv`: frame timing.
- `My_V4_Miniscope/metaData.json`: microscope metadata, including useful acquisition settings.

Folder names are useful but not infallible. Confirm segment identity from experiment notes or video review when labels are ambiguous. Do not assume that every miniscope experiment has a stimulation schedule; many projects may need behavior/event alignment instead.

## Discovery command

Use this pattern to find recordings:

```bash
find <source_root> -path '*/My_V4_Miniscope/0.avi' | sort
find <source_root> \( -iname '*.tif' -o -iname '*.tiff' \) | sort
```

Every discovered `0.avi` or user-provided TIFF stack should become one session-manifest row after timing metadata are checked.

## Run naming

Use stable names that encode date, condition, mouse, and segment:

```text
<yyyymmdd>_<condition>_<mouse>_<segment>
```

Examples:

```text
20260430_0Hz_mouse6_baseline_stim
20260430_0Hz_mouse6_post
```

Do not rely on raw folder labels alone when they are ambiguous. If a folder such as `09_27_58` means baseline-stimulation because of the experiment log, record that decision in the manifest.

## Required manifest paths

For each run, record:

- `source_movie`: absolute or project-relative path to `My_V4_Miniscope/0.avi` or a TIFF stack.
- `source_type`: `avi_standard_export` or `tiff_existing`.
- `timestamp_csv`: path to `My_V4_Miniscope/timeStamps.csv` when available.
- `metadata_json`: path to `My_V4_Miniscope/metaData.json` when available.
- `timing_notes`: required for TIFF input when no timestamp CSV exists.
- `recording_notes`: path to `notes.csv` or lab notebook entry when available.
- `analysis_tiff`: planned output path after automatic FOV crop/QC. This may be generated from AVI or from an existing TIFF.

For standard AVI exports, if `0.avi`, `timeStamps.csv`, or `metaData.json` is missing, stop unless the user provides a separate existing TIFF stack with sufficient timing information. For TIFF input, do not guess frame rate or event alignment; ask for the missing timing source before auROC.
