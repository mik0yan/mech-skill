# 安装与使用

[返回首页](../README.md) · [应用示例](../examples/README.md) · [字段与单位](../mech-workflow/references/job-v1.md)

## 选择入口

- 工艺员只想看结果，可以直接打开[示例工艺卡](../examples/sleeve/card.docx)、[核价样表](../examples/sleeve/worksheet.xlsx)和[气泡图](../examples/sleeve/balloon.pdf)。
- 有 JSON 工单，想在本机校验和复算，可直接用 `python mech.py`。无需安装到助手中。
- 需要助手读图、拟定工艺或按模板编制文件，请安装一个或多个 Skill。客户端需要能读写对应工作目录。处理图样还需要能看图的模型或人工提供的特性记录。

## 导入 GitHub 仓库

1. 在 CC Switch 的「技能」页打开「仓库管理」，选择「添加仓库」。不同版本的入口可能在右上角的更多菜单中。
2. 将 `mik0yan/mech-skill` 填入「仓库 URL」。也可以使用完整地址 `https://github.com/mik0yan/mech-skill`。分支名填到独立的「分支」栏。
3. 只想安装技能，选 [skills-only](https://github.com/mik0yan/mech-skill/tree/skills-only)。需要工单示例和工具，选 [main](https://github.com/mik0yan/mech-skill/tree/main)。两个分支均将八个技能放在根目录之下。选择其中一个来源即可。
4. 添加后打开「仓库」，刷新并搜索 `mech-`。确认能看到 8 个名称。只做专项可按需安装，总流程需要八项目录同级放置。

### 导入后显示 0 个技能

- 如果之前导入过旧版，请点击「刷新仓库」重新扫描，核对分支为 `main` 或 `skills-only`。仓库地址中不要追加 `/tree/main`、`/skills` 或单个文件路径。
- 若主分支仍显示 0，改用 `skills-only`。它仅含八个技能目录和各自的许可证，可减小下载量并使用独立的分支缓存。
- 在同一网络中打开[轻量分支 ZIP](https://github.com/mik0yan/mech-skill/archive/refs/heads/skills-only.zip)检查能否下载。CC Switch 的旧版可能把下载失败或分支计数问题显示成 0，见[官方问题记录 #9273](https://github.com/farion1231/cc-switch/issues/9273)及[4.0.27 更新说明](https://github.com/farion1231/cc-switch/blob/main/docs/release-notes/v4.0.27-zh.md)。如使用受影响的旧版，建议更新后再刷新。
- 无法在线读取时，下载[完整技能包](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-skills.zip)，在「添加 Skill → 从 ZIP 安装」中选择原 ZIP。该包直接包含八个同级目录。已有同名技能时先保留自己的修改，避免重复安装。

### 检查目录结构

在 `main` 源码目录可用 `python tools/check_import.py` 检查第一层的名称和文档，或用 `python tools/check_import.py packages/mech-skills.zip` 检查整套 ZIP。两者均应列出 8 项。此检查不读取客户端缓存或判断网络连通性。

从 v0.1.0 更新的用户，请将专项脚本路径开头的 `skills/` 去掉。例如 `python mech-quote/scripts/quote.py examples/sleeve/result/ledger.json --lots 1 20 100`。`python mech.py` 和 `python install.py` 用法保持不变。

## 获取与安装

用 Git 克隆 [mik0yan/mech-skill](https://github.com/mik0yan/mech-skill)，或下载[主分支 ZIP](https://github.com/mik0yan/mech-skill/archive/refs/heads/main.zip) 并解压。若旧版 Git 报告不支持 SHA-256 仓库，可更新 Git 或使用 ZIP。所有命令默认在解压后的项目根目录运行。

Python 需要 3.10 或更高版本。在 Windows 可将 `python` 换成 `py -3`，在 macOS 或 Linux 可换成 `python3`。先检查所用解释器。

```sh
python --version
python install.py --list
python install.py --dry-run
```

以下安装方式选一种。默认目录是当前用户的 `~/.agents/skills/`。

| 目的 | 命令 |
| --- | --- |
| 安装全部八项 | `python install.py` |
| 安装总流程和它依赖的专项 | `python install.py mech-workflow` |
| 只安装识图与检验 | `python install.py mech-drawing mech-fai` |
| 在当前项目中使用 | `python install.py --dest .agents/skills` |
| 为支持 SKILL.md 的客户端另存 | `python install.py --dest build/skills` |

安装器只复制文件，技能目录内附带许可证。它不会安装 Python 依赖，也不会向外部服务发送工单。任何目标技能目录已存在时，整次安装停止。更新前备份本地修改，把旧版本移出扫描路径，再一起安装需要的新版本。卸载时只移走对应的 `mech-*` 目录，保留同级其他技能。

若从[技能专用压缩包](../packages/README.md)安装，`mech-skills.zip` 解压后顶层应有八个同级目录。将目录原样放到目标技能目录，检查 `mech-workflow/SKILL.md` 能直接打开。总流程脚本通过相对路径查找同版本专项脚本，禁止混用不同来源的同名目录。

打开新的 Codex 会话，在仓库根目录用 `$mech-workflow` 发起任务。也可从技能列表选择专项。若未出现，检查客户端的技能扫描路径、目录嵌套和重名项。`agents/openai.yaml` 提供中文名称和默认提示语。

## 可选依赖

标准库支持工单校验、版次对比、设备匹配、静力与毛坯复算、核价、首件初筛以及 Markdown 和 JSON 输出。可编辑 Word 和 PDF 标注需安装[可选依赖](../requirements-optional.txt)。建议使用隔离环境。

### macOS / Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-optional.txt
```

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
```

未激活虚拟环境时，下文的 `python` 可换成环境内的解释器路径。

| 文件任务 | 依赖 | 输入与限制 |
| --- | --- | --- |
| Word 工艺卡 | python-docx | 从 `report.json` 生成通用可编辑工艺卡和首检计划 |
| PDF 标注 | pypdf、reportlab | 需要原件摘要、完整画幅和人工核实的归一化坐标 |
| 拆分 PDF | Poppler 的 `pdftoppm`，选用 `pdftotext` | 拆为 PNG，存在文本层时可取出文字。扫描件可能没有可用文字 |
| Excel 示例 | 可打开 XLSX 的表格软件 | [隔套工作簿](../examples/sleeve/worksheet.xlsx)含公式，适用于随附案例。通用命令行不生成 XLSX |

Poppler 属于系统工具。Debian / Ubuntu 可安装 `poppler-utils`，macOS 可用 `brew install poppler`，Windows 可使用组织认可的发行包并将工具目录加入 PATH。执行 `pdftoppm -v` 可检查是否就绪。仅做气泡叠加不需要拆页工具。

## 从自己的图纸开始

### 1　建立私有工作目录

图纸、合同价格与检验记录请放在受控目录。仓库根目录的 `private/`、`local/` 与 `build/` 已加入忽略列表。Git 忽略规则不会给数据加密，也不能阻止误分享。公开问题只附脱敏的最小复现。

### 2　整理图样与特性

```sh
python mech-drawing/scripts/prepare.py examples/sleeve/drawing.pdf --first 1 --last 1 --dpi 200 --out build/pages
```

检查 `build/pages/manifest.json` 中的原件 SHA-256 和页码。在实际任务中，先确认整套视图、标题栏和技术条件。可从[最小工单](../mech-workflow/assets/minimal.json)或[完整隔套工单](../examples/sleeve/job.json)另存副本，清除示例数据，依照[字段约定](../mech-workflow/references/job-v1.md)填入当前工程依据。

- `spec` 保留原标注。将偏差换算为绝对上下限。无标准版本或模糊时填 `verified=false`，缺口写入 `open_questions`。
- 同一图纸要求重复出现用 `count` 和 `positions`，位置名按检测顺序排列。公差、基准或表面要求不同应分成不同 ID。
- `at` 和 `target` 均以整页左上角为原点。横坐标除以页宽，纵坐标除以页高。旋转、裁剪或换版后必须重核坐标。
- 单位不明确时先查证。线性几何与毛坯使用 mm，粗糙度可按 µm 记录，实测单位需与特性一致。

### 3　适配车间

优先填写实际设备、刀具和装夹。内嵌设备可参考[垫板工单](../examples/plate/job.json)。多份工单共用设备时参考[独立清单](../examples/shop/workshop.json)，显式传 `--workshop`。同一工序若有多个匹配工位，请确认后填写 `machine`，并保留能力标签。

工序用 `after` 连接直接前序。用 `makes` 表示最终形成的特性，`checks` 表示本工序检查的特性。确认每个关键表面在作为定位基准前已形成。每件作业分钟数与每批准备分钟数分开填写。没有现场依据时，先列清所需证据。

### 4　校验和复核

```sh
python mech.py examples/sleeve/job.json --drawing examples/sleeve/drawing.pdf
python mech.py examples/shop/job.json --workshop examples/shop/workshop.json --out build/factory
```

无 `--out` 时仅打印摘要。传入新路径才写文件。`report.json` 中的 `sources` 记录实际传入文件的摘要，未提供的来源为 null。与原件摘要相符只说明文件相同，不能证明识图正确。

| 文件 | 复核要点 |
| --- | --- |
| `process.md` | 工序依赖、设备、装夹和每项特性最终形成的位置 |
| `inspection.md` | 检验项目、位置、界限、建议检具、实际仪器和读数来源 |
| `report.json` | 状态、追溯关系、支反力、未决事项及来源摘要 |
| `ledger.json` | 仅在 DRAFT 时生成。毛坯质量、费率和工时，供阶梯核价复算 |
| `quote.md` | 仅在 DRAFT 时生成。每批准备费用、每件成本及税费口径 |

`HOLD` 时可审查已有结果，先解决暂停项再另建输出目录。实测初筛仅按已给定的规则处理。待测与属性复核不代表合格。客户要求计入测量不确定度或保护带时，需另外应用其验收规则。

### 5　输出与归档

只把批准范围内的内容交给对应人员。完整 `report.json`、`ledger.json` 和 `quote.md` 含工时、成本或费率。对外发送前另做脱敏和签审。使用原图、图样摘要、工单、车间版次和样件号共同定位一次复核。

## 可直接给助手的任务

| 技能 | 示例提示 |
| --- | --- |
| `$mech-workflow` | 核对隔套工单与原图，为 20 件生成待审工艺卡、核价明细和首检计划，列出需要到车间验证的问题。 |
| `$mech-drawing` | 逐项读取标题栏、尺寸、孔、粗糙度及注释，建立带页码和图面出处的特性台账。把单边公差换算成绝对界限。 |
| `$mech-process` | 基于两台立加的实际能力比较先铣外形和先加工孔的方案，说明基准、复测和换装风险。 |
| `$mech-fixture` | 核对垫板 A3 的三个支承和钻尖空间，列出静力模型未覆盖的载荷与变形问题。 |
| `$mech-handbook` | 按给定的棒料尺寸与密度复算质量，再按转速上限复算纯切削时间。标明各输入单位与出处。 |
| `$mech-cards` | 用工单报告制作可编辑 Word 卡片，保留版次、工位、风险、检验关联和空白签审栏。 |
| `$mech-quote` | 按核价台账分别算 1、20、100 件，拆开每批准备费、每件作业费与税费，说明分批时怎样变化。 |
| `$mech-fai` | 按当前版次生成气泡副本和检验清单，导入一件模拟样品，分开列出超界、漏测和属性复核项。 |

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 只给了 PDF，脚本要求 JSON | 先让具备视觉能力的助手或工艺员按图核实并整理 `job.json`。拆页不会推断尺寸 |
| 同时有两台设备可用 | 根据行程、精度、装夹及排产确定设备。将对应编号填入 `steps[].machine` |
| 记录被拒绝合并 | 核对图号、版次、特性编号、位置序号、单位、样件编号及仪器来源 |
| PDF 摘要不同 | 回到原件核对修订，不要直接改摘要来沿用旧气泡 |
| 参数合法但没有报价文件 | 先看报告 `holds`。未决问题、未核尺寸、缺费率或实测超界会暂停核价 |
| 只需要某项检查 | 使用相应技能目录下 `scripts` 的专项脚本，附加 `--help` 查看参数 |
