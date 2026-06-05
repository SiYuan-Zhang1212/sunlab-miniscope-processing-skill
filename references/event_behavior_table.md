# Event / Behavior Table

Use this reference when auROC classification is requested. Miniscope recordings generally need an external event or behavior timeline before auROC can be defined.

## Requirement

Before auROC, the user must provide the absolute path to a manually prepared event/behavior file or an equivalent event log. Do not infer behavior or events from calcium traces.

Acceptable sources:

- behavior annotation table.
- TTL/event log.
- task-control log.
- stimulation-control log.
- manually curated event table from video review.

Accepted file formats:

- `.csv`
- `.xlsx`
- `.xls`
- `.docx`
- `.md`
- `.txt`
- similar readable files that contain event/behavior timing information.

Do not require the user to rename the file, move it into `docs/`, or convert it before the AI has tried to inspect it. If the file is not machine-readable enough for auROC, explain what is missing in plain lab language and ask for the missing timing information.

When a path is provided, first verify that the file exists. Inspect it according to its extension. For Excel files, read sheet names and choose the likely timing sheet or ask which sheet to use. For Word, Markdown, or text files, extract the event timing information into a normalized table and ask the user to confirm before running auROC.

Ask for the path like this:

```text
请把事件/行为打标文件的绝对路径发给我。推荐 csv 或 xlsx；如果已经有现成文件，也可以是 xls、Word、md 或 txt，不需要改名，也不需要搬到项目文件夹里。我会先帮你看里面有没有时间列、打标列、每个数字标签代表什么，以及时间能不能和 miniscope recording 对上。
```

## Common simple label file

Most lab users will not have a full event table. Prefer accepting a simple two-column label file:

```csv
time_sec,label
0.0,0
0.1,0
0.2,1
0.3,1
0.4,0
```

Plain meaning:

| column | meaning |
|---|---|
| `time_sec` | time in seconds within the recording or source video |
| `label` | event/behavior code; usually `0` means no target event and `1` means the target event occurs |

The label meaning can be provided in any of these ways:

- in the user's prompt, for example: `0 = no freezing, 1 = freezing`.
- in a blank Excel cell near the table.
- in a small note in the same Word/Markdown/text file.

For multiple behaviors or events, accept `0, 1, 2, 3...` as long as the user defines every nonzero code:

```csv
time_sec,label
0.0,0
1.2,1
3.4,2
8.7,3
```

Example meaning:

```text
0 = no target behavior
1 = freezing
2 = approach
3 = grooming
```

If one file includes multiple recordings, ask for a `run_name`, `recording`, or `session` column, or ask the user to provide one file per recording. Do not force the user to create the full normalized schema before inspection.

## Normalized internal event table

After reading a simple label file, the AI may convert it internally into a normalized event table for auROC. The user does not need to prepare this format unless they want to:

```csv
run_name,event_id,event_type,onset_sec,offset_sec,timebase,baseline_start_sec,baseline_stop_sec,response_start_sec,response_stop_sec,notes
```

Baseline/response windows do not need to be in the original label file. Ask the analyst to define them before auROC if they are missing.

## Timebase rule

The label file or the user's note must state whether event times are already in miniscope time or need conversion.

- If times are in miniscope time, `time_sec` or normalized `onset_sec` should align directly to the miniscope frame timestamps.
- If `timebase = behavior_video`, provide the behavior-video start offset relative to miniscope time.
- If `timebase = ttl_clock`, provide the TTL-to-miniscope synchronization rule.
- If the conversion rule is unknown, block auROC and process only through accepted traces.

## AI behavior

If no event/behavior table exists, tell the user:

```text
请先手动准备一个事件/行为打标文件，并把这个文件的绝对路径发给我。最简单的格式是一列时间、一列打标数字，例如 0 代表没有目标行为，1 代表目标行为发生。推荐 csv 或 xlsx；如果已经有现成文件，也可以是 xls、Word、md 或 txt。没有事件/行为打标文件、标签含义、baseline/response windows 和时间换算信息时，我可以继续处理到 CNMF-E accepted traces，但不能运行 auROC。
```

Do not guess events or baseline/response windows from calcium traces.
