# Sun lab miniscope 处理 protocol

miniscope 数据处理本质上是在做一件事：从原始视频里找到可信的神经元，提取每个细胞的活动曲线，再把这些曲线和行为/事件打标时间对齐，判断哪些细胞在特定行为或事件前后有反应。

你作为分析者<strong><u>只需要</u></strong>准备好三件事：

1. miniscope 原始文件  
   最推荐是硬件导出的原始文件夹，里面通常有 `My_V4_Miniscope/0.avi`、`timeStamps.csv`、`metaData.json`。如果你已经手动导出成 TIFF，也可以继续处理。

2. 行为/事件打标时间表  
   推荐整理成 csv 或 xlsx；如果已经有现成文件，也可以是 xls、Word、md 或 txt。最简单是一列时间、一列打标数字，例如 `0 = 没有目标行为`，`1 = 目标行为发生`。如果有 `2`、`3`，也要写清楚分别代表什么。使用 skill 时，直接把这个文件的绝对路径发给 AI。

3. 实验设计的自然语言描述  
   在跑任何代码前，你作为分析者应当用自然语言告诉 AI：这个实验想回答什么问题，有哪些动物/组别/条件，每段 recording 大概发生了什么，必须需要的行为或事件打标时间表是否已经准备好，auROC 最后想分成哪些响应类型。

## 如果你已经配置好 AI

打开 OpenCode、Codex 或 Claude Code，进入你的 miniscope rawdata 文件夹或上一级文件夹，然后直接对 AI 说：

```text
Use $sunlab-miniscope-processing-skill。请带我处理 miniscope 数据。先问我实验设计，再问 rawdata 文件夹绝对路径和行为/事件打标时间表绝对路径。后续每一步请用生物学实验语言解释你要做什么、为什么做、我要检查什么；遇到 preview、ROI 图、trace、ROC、heatmap 或 pie chart 时请停下来让我确认。auROC 的 baseline/response window、分类方式和阈值必须先问我，不要替我默认决定。如果还有你没有覆盖到的实验设计、分组、行为事件或我想看的结果，请提醒我继续给出指示。
```

## 如果你还没有配置 AI

最短配置顺序：

1. 下载 OpenCode app：`https://opencode.ai/download`。如果访问困难，用实验室提供的已校验镜像，不要用来路不明的软件站。
2. 注册 DeepSeek 开放平台：`https://platform.deepseek.com`。
3. 小额充值并创建 API Key。
4. 在 OpenCode app 的模型/供应商/API Key 设置里添加 DeepSeek：base URL 填 `https://api.deepseek.com`，模型 ID 优先填 `deepseek-v4-pro[1M]`。
5. 如果你完全不想在 miniscope 数据处理上花费购买 AI 的价钱，即使总共可能不到 10 元，也可以填 `deepseek-v4-flash[1M]`；它仍然有成本，但几乎可以忽略不计。
6. 在 OpenCode app 左侧进入项目，项目选择你的 miniscope rawdata 文件夹或 rawdata 的上一级文件夹。
7. 安装 skill。如果你懂命令行，在项目根目录运行：

```bash
mkdir -p .opencode/skill
git clone <skill_github_url> .opencode/skill/sunlab-miniscope-processing-skill
```

如果不懂命令行，直接在 OpenCode 里对 AI 说：

```text
请帮我把这个 GitHub URL 安装为当前项目的 OpenCode skill：<skill_github_url>
安装路径是 .opencode/skill/sunlab-miniscope-processing-skill/
安装完成后，请检查 .opencode/skill/sunlab-miniscope-processing-skill/SKILL.md 是否存在。
```

配置好以后，回到上一节，把那段 `Use $sunlab-miniscope-processing-skill...` 提示发给 AI。

## AI 会带你走哪些步骤

你不需要自己跑下面这些步骤，只需要知道每一步什么时候需要你确认。

1. 检查 rawdata  
   AI 会自己找 `0.avi`、`timeStamps.csv`、`metaData.json` 或可用 TIFF。<strong><u>你只需要</u></strong>提供 rawdata 文件夹路径，并在动物编号、组别、recording 含义不清楚时帮它确认。

2. 整理 recording 登记表  
   AI 会自动生成每段 recording 的登记表，内部常叫 `session_manifest.csv`。这不是让你手动建表，只是为了避免把不同动物、组别或 recording 搞混。

3. AVI/TIFF 转成 analysis TIFF，并自动裁掉黑边  
   miniscope 视频常有黑边和圆形视野。AI 会调用脚本自动保留真正的显微镜视野，并生成 preview 图。<strong><u>你需要</u></strong>打开 preview，看视野有没有被裁掉、有没有把黑边或奇怪亮点当成主体。

4. 检查或安装 CaImAn  
   CaImAn 是后面校正视频抖动和运行 CNMF-E 的软件环境。大多数新电脑默认没有，AI 会先检查，没有就带你安装。

5. motion correction 和 CNMF-E  
   AI 会让 CNMF-E 从视频里找候选细胞，并输出细胞轮廓、校正后视野和活动曲线。<strong><u>你需要</u></strong>看 QC 图：视野是否稳定，细胞轮廓是否像真实细胞，accepted cell 数量是否离谱。

6. 手动核实 ROI  
   AI 会生成带编号的 ROI 图。<strong><u>你只需要</u></strong>告诉 AI 哪些编号明显不像细胞，比如边缘、血管、灰尘、重复块或奇怪背景。不要自己重新画 ROI；当前流程主要是 keep/drop。

7. 导出 accepted cell traces  
   AI 会只使用 CNMF-E 找到并经过人工核实保留的细胞活动曲线。不要为了省事回到原始视频像素上手动画 ROI 取亮度，那样很容易把运动、背景亮度、灰尘或边缘信号当成细胞活动。

8. dF/F、z-score 和预处理  
   AI 会按实验室内部记录的方式把活动曲线变成后续可比较的信号。如果你想探索不同预处理方式，请先说清楚为什么要探索、比较哪些设置、用什么标准判断结果更合适。

9. auROC 分类  
   没有行为/事件打标时间表时，可以先处理到 accepted traces，但不要跑 auROC。跑 auROC 前，AI 必须问你 baseline/response window、分类方式和阈值。最后应该输出 trace、ROC、heatmap、pie chart。

## AI 最后会产出什么

你最后通常会拿到这些结果：

1. recording 登记表  
   记录每段视频对应哪只动物、哪个组别、哪个 recording、原始文件在哪里。它的意义是防止后面把动物、条件或视频段落弄混。

2. analysis TIFF 和 preview 图  
   analysis TIFF 是后面给 CNMF-E 用的视频文件；preview 图是给你检查裁剪是否正确。<strong><u>你需要</u></strong>确认显微镜视野没有被裁掉，也没有保留太多黑边。

3. CNMF-E / motion correction QC 图  
   这些图用来判断视频抖动有没有被校正、CNMF-E 找到的候选细胞是否合理。<strong><u>你需要</u></strong>看 accepted cells 数量和轮廓是否像真实细胞。

4. 带编号的 ROI 图和 ROI 核实表  
   带编号的 ROI 图让你能直接说“删除 3、8、12”。<strong><u>你只需要</u></strong>指出明显不像细胞的编号和原因。

5. accepted cell traces  
   这是人工核实后保留下来的细胞活动曲线，是后面 dF/F、z-score 和 auROC 的主要输入。

6. auROC 分类结果和四类图  
   AI 应输出每个细胞的响应标签，以及 trace、ROC、heatmap、pie chart。trace 看细胞活动曲线，ROC 看分类依据，heatmap 看总体模式，pie chart 看不同响应类型比例。

7. 最终报告  
   报告应写清楚用了哪些 recording、保留了多少细胞、删除了哪些 ROI、auROC 怎么设定、每类响应细胞有多少，以及哪些地方有风险或限制。

有些结果可能<strong><u>需要你</u></strong>手动调整或补充：

- 行为/事件打标时间表不完整时，<strong><u>需要你</u></strong>补充标签含义或时间换算方式。
- preview 裁剪不对时，<strong><u>需要你</u></strong>告诉 AI 哪里不对，让 AI 调整裁剪。
- ROI 图里有明显假细胞时，<strong><u>需要你</u></strong>给出 ROI 编号。
- auROC 前，<strong><u>需要你</u></strong>确认 baseline/response window、分类方式和阈值。
- 如果你还想看额外分组、额外行为、额外图或其它下游分析，<strong><u>需要你</u></strong>直接告诉 AI。

## 你什么时候必须停下来检查

遇到下面情况，不要让 AI 一路自动继续：

- 找不到标准 `My_V4_Miniscope/0.avi`，也没有可用 TIFF。
- 行为/事件打标时间表缺失，或者时间无法和 miniscope recording 对齐。
- preview 图裁掉了真正视野，或保留了太多黑边。
- motion correction 后视野明显漂移。
- CNMF-E 找到的 accepted cells 明显太少、太多，或很多不像细胞。
- ROI 编号图里有明显边缘、血管、灰尘、重复 ROI 或背景块。
- auROC 的 baseline/response window、分类方式、阈值还没有由你确认。

如果 AI 说得太像数学或编程说明，直接让它改口：

```text
请用生物学实验语言重新解释，不要堆数学和代码术语。
```

如果你还有这个 protocol 没覆盖到的实验设计、分组、行为事件或想看的结果，也可以直接告诉 AI。你可以说得很口语，AI 会帮你整理成下一步分析。

## AI 常问什么，你可以怎么答

AI 会在处理过程中不断提问，这是正常的。它不是在考你，而是在确认实验信息，避免把动物、组别、时间或细胞搞错。

**问题 1：请描述你的实验设计。**  
可以这样答：

```text
我的实验想看某个行为/刺激前后，某脑区神经元活动是否改变。共有 2 组动物：control 和 treatment。每只动物有 baseline 和 task 两段 miniscope recording。行为打标表已经准备好，1 代表 freezing，0 代表没有 freezing。最后我想用 auROC 分 excited/noresponse。
```

**问题 2：请提供 rawdata 文件夹的绝对路径。**  
可以这样答：

```text
/Users/你的名字/Documents/项目名/2026_04_30
```

不要只说“在桌面上”或“在那个 rawdata 文件夹里”。AI 需要完整路径才能自己检查文件。

**问题 3：请提供行为/事件打标时间表的绝对路径。**  
可以这样答：

```text
/Users/你的名字/Documents/项目名/behavior_label.xlsx
这个表里 0 代表没有 freezing，1 代表 freezing。时间单位是秒，从 miniscope recording 开始算。
```

如果时间是从行为视频开始算，而不是从 miniscope recording 开始算，也要直接说清楚。

**问题 4：这个 recording 对应哪只动物、哪个组别？**  
可以这样答：

```text
6号鼠是 treatment 组，09_27_58 是 task recording。0Hz 是 sham/control stimulation condition。
```

如果你不确定，就说“不确定，请先按文件夹名记录，后面我再确认”。

**问题 5：preview 图看起来是否正常？**  
可以这样答：

```text
看起来正常，圆形显微镜视野完整，没有明显裁掉细胞区域，黑边也不多，可以继续。
```

或者：

```text
不正常，右侧视野被裁掉了，请不要继续 CNMF-E，先调整裁剪。
```

**问题 6：哪些 ROI 要删除或标记？**  
可以这样答：

```text
删除 ROI 3、8、12。3 在边缘，8 像血管，12 像灰尘/背景块。其它先保留。
```

如果都可以，就说：

```text
这张 ROI 图我看过了，没有明显要删除的 ROI，可以继续。
```

**问题 7：auROC 怎么分类？**  
可以这样答：

```text
用 freezing onset 对齐。baseline window 是事件前 10 秒到 0 秒，response window 是事件后 0 到 10 秒。先只分 excited/noresponse。excited threshold 设为 auROC >= 0.60。
```

如果要三分类，再加：

```text
同时做 inhibited，inhibited threshold 设为 auROC <= 0.40。
```

这里的 `0.60/0.40` 只是回答格式示例，不是自动默认阈值。真正分析前，阈值要由你根据当前实验自己确认。

**问题 8：还有没有其它你想看的结果？**  
可以这样答：

```text
除了默认结果，我还想按 control/treatment 分组比较 excited cell 比例，并且每只动物单独出一张 summary 图。
```

如果没有，就说：

```text
暂时没有，先按默认流程做到 auROC 分类和四类图。
```

## 常见 Q&A

**Q1：我没有行为/事件打标时间表，可以开始吗？**  
可以开始，但只能先处理到 CNMF-E accepted traces。没有打标时间表时，不要跑 auROC。

**Q2：我的文件已经是 TIFF，不是 AVI，可以用吗？**  
可以。前提是说清楚帧率、时间轴，以及 TIFF 时间怎么和行为/事件打标时间对齐。

**Q3：我完全不懂命令行怎么办？**  
先在 OpenCode app 里选好项目文件夹，然后直接让 AI 帮你安装 skill。后续处理也让 AI 解释每一步，不要自己硬跑命令。

**Q4：DeepSeek 会帮我看 preview 图和 ROI 图吗？**  
默认不能。AI 会生成图片并给出路径，但通常要你自己打开看，再按它的问题回答。

**Q5：AI 一直问问题，是不是出错了？**  
不是。miniscope 分析里动物、组别、时间、行为打标和 ROI 质量都很关键。AI 多问几句，是为了避免后面结果错位。

**Q6：能不能让 AI 一次性把所有 recording 全跑完？**  
不建议一上来就这样做。先跑一段代表性 recording，看 preview、motion correction、CNMF-E 和 ROI 是否正常，再批量跑更稳。

**Q7：accepted cells 很少或很多怎么办？**  
先不要急着解释生物学结果。让 AI 帮你回看 preview、motion correction、CNMF-E contours 和 ROI 图，确认是不是裁剪、运动校正或参数导致的问题。实在不行，可以对 AI 说“请调整 CNMF-E 参数，适当增加/减少 accepted cells”。如果你对这个视野大概应该有多少 accepted cells 有预期，也可以告诉 AI 作为参考。

**Q8：能不能直接用原始视频上手画 ROI 的亮度曲线？**  
主分析不要这样做。主分析使用 CNMF-E 找到并人工核实后的细胞活动曲线，这样更不容易把背景、运动或黑边当成细胞信号。

**Q9：AI 输出了 trace、ROC、heatmap、pie chart，它们分别看什么？**  
trace 看单个或一组细胞活动曲线；ROC 看 auROC 分类依据；heatmap 看整体细胞活动模式；pie chart 看不同响应类型的比例。

**Q10：如果 AI 没有分析到我关心的问题怎么办？**  
直接告诉它你还想看什么。可以很口语，比如“我还想按动物分开画图”“我想比较两组 excited cell 比例”“我想只看某个行为标签”。
