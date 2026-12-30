# mech-skill · 机械加工技能集

从一张零件图开始，整理图纸要求、选择工位、编制工艺卡、估算批量成本，再把每项检验要求对应到图上的气泡和首件记录。**8 个中文 Agent Skills** 可在 Codex 中组合使用。已有结构化工单时，Python 3.10+ 即可在本地复算。

[下载全部技能](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-skills.zip) · [单项下载](packages/README.md) · [安装与使用](docs/guide.md) · [应用示例](examples/README.md) · [工单字段](mech-workflow/references/job-v1.md) · [参考项目](docs/sources.md) · [验证与贡献](CONTRIBUTING.md)

## 从代码仓库导入

在 CC Switch 的「技能 → 仓库管理」中填写以下两项。其他支持按目录读取 `SKILL.md` 的客户端也可以使用同一仓库。

| 设置 | 填写内容 |
| --- | --- |
| 仓库 URL | `https://github.com/mik0yan/mech-skill` |
| 分支 | `skills-only`（精简导入）或 `main`（含源码、文档、案例） |

两个分支都在第一层提供 **8 个独立技能目录**，例如 `mech-drawing/SKILL.md`。使用全流程请安装全部八项。若仍显示 0，先刷新仓库，再查看[导入排查](docs/guide.md#导入后显示-0-个技能)或直接[下载整套技能 ZIP](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-skills.zip)。

## 先看一件定位隔套

图上第 **2** 个气泡是 Ø24 通孔。公差为 +0.04/0 mm，对应 **24.000 到 24.040 mm**。工艺员可沿着 `C02` 找到精镗工序 `OP20` 和终检工序 `OP50`。模拟读数为 24.052 mm 时，程序保留原值，标出超界并暂停报价。

[![定位隔套 MS-101 A 版的端视图、剖视图和五个检验气泡](examples/sleeve/balloon.png)](examples/sleeve/balloon.pdf)

[原图 PDF](examples/sleeve/drawing.pdf) · [气泡图 PDF](examples/sleeve/balloon.pdf) · [Word 工艺卡](examples/sleeve/card.docx) · [Excel 核价与首检表](examples/sleeve/worksheet.xlsx) · [核价明细](examples/sleeve/result/quote.md) · [超界记录](examples/sleeve/inspection-review.md)

## 快速上手

下载[源码 ZIP](https://github.com/mik0yan/mech-skill/archive/refs/heads/main.zip) 并解压，在含有 `mech.py` 的目录运行以下命令。也可以先用 Git 克隆。

```sh
git clone https://github.com/mik0yan/mech-skill.git
cd mech-skill
```

### 直接运行示例

```sh
python mech.py examples/sleeve/job.json --drawing examples/sleeve/drawing.pdf --out build/demo
```

预期打印 `DRAFT`、5 道工序、6 条检验记录。20 件的含税参考单价为 **45.18 元**，整批 **903.60 元**。打开 `build/demo/process.md`、`quote.md` 和 `inspection.md` 即可查看。`report.json` 记录输入摘要和追溯关系，`ledger.json` 可用于比较批量。

```sh
python mech-quote/scripts/quote.py build/demo/ledger.json --lots 1 20 100
```

所有价格、机时、材料和测量数据均为教学假设。重复运行请更换输出目录。删除命令里的 `--out build/demo` 可只看摘要。

### 在 Codex 中使用

只需技能时，下载[技能包](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-skills.zip)，将解压后的八个 `mech-*` 目录放入 `~/.agents/skills/`，保持同级。已有完整源码时也可以使用安装器。

```sh
python install.py --dry-run
python install.py
```

默认安装到当前用户的 `~/.agents/skills/`。打开新会话，在仓库目录输入以下提示。

> $mech-workflow 请核对 examples/sleeve/drawing.pdf 和同目录的 job.json，列出每项特性在哪道工序形成、在哪里检查。按 1、20、100 件比较含税单价。将工艺卡、核价和空白首件记录写到新目录，说明哪些条件还需现场核实。

只需算价和查算用料时，可单独安装 `python install.py mech-quote mech-handbook`。指定 `mech-workflow` 会同时安装七个专项技能。同名目录已存在时安装器停止写入。

## 选哪个 Skill

| 技能 | 适用任务 | 可复核的结果 |
| --- | --- | --- |
| [mech-workflow](mech-workflow/SKILL.md) | 组合交付，检查工程工单 | 汇总工序、特性、工时、核价与暂停项 |
| [mech-drawing](mech-drawing/SKILL.md) | 读零件图、提取公差、比较版次 | 页图、来源摘要、特性台账与换版差异 |
| [mech-process](mech-process/SKILL.md) | 拟定路线，按车间清单选工位 | 工序依赖、可用设备、形成与检验对应表 |
| [mech-fixture](mech-fixture/SKILL.md) | 核对定位、换装和夹紧风险 | 装夹复核单、三点支承的竖向静力估算 |
| [mech-handbook](mech-handbook/SKILL.md) | 查证参数，复算毛坯和切削时间 | 公制算式、单位、适用条件与缺失参数 |
| [mech-cards](mech-cards/SKILL.md) | 生成工艺过程卡与首检计划 | Markdown、可编辑 Word、企业表格字段对照 |
| [mech-quote](mech-quote/SKILL.md) | 拆分材料、准备和作业费用 | 按批量列出成本、未税及含税参考价 |
| [mech-fai](mech-fai/SKILL.md) | PDF 气泡、首件检验、实测复核 | 气泡图、分位置记录、读数初筛与漏测项 |

## 如何理解结果

| 总流程结果 | 文件与处置 |
| --- | --- |
| `DRAFT`，退出码 0 | 可生成核价草稿。未提供的实测值仍为待测，工艺和检验均需复核 |
| `HOLD`，退出码 2 | 保留能复核的工艺卡、首检记录和报告，列出原因，暂停生成核价及台账 |
| 输入或路径错误，退出码 1 | 核对版次、编号、单位、工序依赖和路径。原文件保持不变 |

- **需要看图时**，由能读取图像的助手或工程师核实标注和位置。脚本负责拆页、校核和计算，不自带 OCR、CAD 解析器或训练模型。
- **需要出文件时**，Markdown 和 JSON 只用 Python 标准库。Word、PDF 气泡和 PDF 拆页的可选依赖见[安装说明](docs/guide.md)。Excel 是随附的隔套算例，可直接修改黄色输入格。
- **使用工厂资料时**，请把图纸、费率、客户信息和实测数据留在授权环境。Python 脚本可离线运行。助手处理资料的范围取决于所用客户端和模型。
- **准备下发前**，工艺员和质量人员仍需核对设备能力、刀具与工装干涉、检具校准、测量不确定度和客户验收规则。程序不控制机床、不发送报价、不签发合格结论。

本项目以 [MIT 许可证](LICENSE) 发布。参考来源、分工和能力范围见[项目说明](docs/sources.md)。
