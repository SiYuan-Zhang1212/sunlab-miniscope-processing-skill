# OpenCode + DeepSeek Setup for Lab Users

Use this reference when helping a lab member install OpenCode, connect DeepSeek, or install this skill.

Last checked: 2026-06-03.

如果用户已经配置好了 OpenCode、Codex、Claude Code 或其它可用 AI，并且已经知道怎么安装和调用 skill，不要让他们重复安装配置。请让他们打开 `README.md`，从“如果你已经配置好 AI”这一节开始处理数据。

## Official links

- OpenCode download: `https://opencode.ai/download`
- DeepSeek platform: `https://platform.deepseek.com`
- DeepSeek API docs: `https://api-docs.deepseek.com/zh-cn/`
- DeepSeek OpenCode integration: `https://api-docs.deepseek.com/zh-cn/guides/agent_integrations/opencode`

Do not recommend random software mirror sites. If the official OpenCode page is inaccessible, tell the user to use a lab-maintained, checksum-verified mirror such as `<lab_opencode_mirror_url>`.

## Install OpenCode

Windows:

1. Go to the OpenCode download page.
2. Download `Windows (x64)` under OpenCode Desktop.
3. Install and launch OpenCode.

macOS:

1. Go to the OpenCode download page.
2. Download `macOS (Apple Silicon)` for M-series Macs, or `macOS (Intel)` for Intel Macs.
3. Install and launch OpenCode.

If using terminal install, the OpenCode download page lists:

```bash
curl -fsSL https://opencode.ai/install | bash
```

Desktop is easier for beginners.

## Create DeepSeek API Key

1. Log in to `https://platform.deepseek.com`.
2. Recharge a small test amount first.
3. Open the API Keys page.
4. Create a key named for this use, for example `opencode-miniscope-<name>`.
5. Copy it once and store it securely.

Never paste API keys into project files, public chats, GitHub, screenshots, or lab group messages.

## Connect DeepSeek in the OpenCode app

The lab-facing workflow should be app-first.

Recommended app flow:

1. Launch the OpenCode app.
2. Use the left-side project/folder entry to open a project. Tell beginners to choose either their miniscope rawdata folder or the parent folder that contains rawdata.
3. Find the app settings area. The label may vary by version: `Settings`, a gear icon, `Providers`, `Models`, `Account`, or `Connections`.
4. Add a model provider/API key.
5. Select `DeepSeek`. If DeepSeek is not listed, use `OpenAI-compatible` or custom provider if the app supports it.
6. Paste the DeepSeek API Key.
7. If a base URL is required, use `https://api.deepseek.com`.
8. Set the model ID to `deepseek-v4-pro[1M]`. If the user wants the lowest possible AI cost for miniscope processing, they may use `deepseek-v4-flash[1M]` instead. Explain that `deepseek-v4-flash[1M]` still has cost, but the cost is usually negligible.

Recommended test prompt:

```text
请只回复一句话：OpenCode 已经可以调用 DeepSeek。
```

## Install this skill

Project-local install:

```bash
mkdir -p .opencode/skill
git clone <skill_github_url> .opencode/skill/sunlab-miniscope-processing-skill
```

If the user does not understand command-line installation, tell them to ask the AI inside OpenCode after opening the project:

```text
请帮我把这个 GitHub URL 安装为当前项目的 OpenCode skill：<skill_github_url>
安装路径是 .opencode/skill/sunlab-miniscope-processing-skill/
安装完成后，请检查 .opencode/skill/sunlab-miniscope-processing-skill/SKILL.md 是否存在。
```

Expected layout:

```text
<project>/.opencode/skill/sunlab-miniscope-processing-skill/SKILL.md
```

If using a lab zip mirror:

1. Download `<lab_skill_zip_url>`.
2. Extract it.
3. Move the skill folder to `.opencode/skill/sunlab-miniscope-processing-skill/`.
4. Restart OpenCode.

First prompt:

```text
Use $sunlab-miniscope-processing-skill。请先不要运行任何分析。第一步请先问我实验设计：我要回答什么生物学问题、有哪些动物/组别/条件、每段 recording 里大概发生了什么、必须需要的行为或事件打标时间表是否已经准备好、我希望 auROC 最后分成哪些响应类型。如果我说不清楚，请用通俗问题继续问。第二步再问我 miniscope 原始数据文件夹的绝对路径。拿到路径后，请自己检查这个文件夹下面是否有标准 My_V4_Miniscope/0.avi、timeStamps.csv、metaData.json；如果没有标准 AVI，请继续查找可用的 tif/tiff，不要让我手动判断这些文件有没有。只有在既没有标准 AVI，也没有可继续分析的 TIFF 时，才停止分析并回复：“这不是 Sun lab 标准 miniscope 导出格式，也没有可继续分析的 TIFF 输入。请先联系熟悉此流程的同学沟通后再继续分析。”请同时检查是否已有 CaImAn 环境；如果没有，请先带我安装。CNMF-E 后请生成带编号的 ROI 图和 ROI curation 表，引导我用 ROI 编号删除或标记不需要的 ROI，再导出 curated accepted traces。如果后面需要做 auROC，请让我把事件/行为打标文件的绝对路径发给你；推荐 csv 或 xlsx，也接受 xls、Word、md 或 txt，不要要求我改名或放到固定文件夹。auROC 前请让我自己确认 baseline/response window、分类类型和阈值。必须输出 trace、ROC、heatmap、pie chart，并尽量保持所有 session 的图风格一致。每一步只做一件事。每次运行代码前、运行完成后、提问和报告问题时，都要用生物学/基础医学研究生能听懂的话说明目的、输入、输出、风险和 QC；不要直接堆数学或编程术语，必须解释成“这一步对找细胞、看活动曲线、判断响应细胞有什么意义”。DeepSeek 默认不能替我直接看图，所以遇到 preview、contours、trace heatmap 这些图片 QC 时，请给我图片绝对路径和 2-3 个简单检查问题，让我自己打开图片后回答。最后提醒我：如果还有你没有覆盖到的实验设计、分组、行为事件或我想看的结果，我可以继续给出指示。
```

## Troubleshooting

If OpenCode cannot call DeepSeek:

- check account balance.
- check the app's provider/model/API-key settings.
- if the app has no visible settings, ask the lab admin to configure one demonstration machine.
- confirm the key was pasted correctly.
- upgrade OpenCode to a current version.

If OpenCode cannot find the skill:

- confirm the path is `.opencode/skill/sunlab-miniscope-processing-skill/SKILL.md`.
- restart OpenCode.
- ask OpenCode to list detected skills, if supported by the current version.
