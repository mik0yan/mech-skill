# 功能来源与集成范围

[返回首页](../README.md) · [技能使用指南](guide.md) · [可运行示例](../examples/README.md)

[LevelField](https://www.level-ai.cn/levelfield) 展示了从机械零件图到工艺规划的应用方向。本项目将这类工作划分为总流程和七个专项，使工艺员能从图面要求回查工序、工位、核价依据及检验位置。项目独立开发，与参考产品及下列作者没有隶属或认证关系。

## 一　综合工艺与工装

| 参考项目 | 借鉴的任务 | mech-skill 的实现 |
| --- | --- | --- |
| [YLY-hub-tech / machining-process-engineering](https://github.com/YLY-hub-tech/practical-agent-skills/blob/main/skills/machining-process-engineering/SKILL.md) | 读图、基准、毛坯、工艺、装夹及检验之间的复核 | [总流程](../skills/mech-workflow/SKILL.md)组织共同工单，[工艺](../skills/mech-process/SKILL.md)检查依赖与覆盖，[工装](../skills/mech-fixture/SKILL.md)列出现场验证项 |

## 二　专项能力

| 参考项目 | 主要任务 | mech-skill 的实现 |
| --- | --- | --- |
| [ZWZFB / machining-process-fixture-design](https://github.com/ZWZFB/machining-process-fixture-design/blob/main/SKILL.md) | 工艺规程、夹具设计与审核 | [装夹与定位](../skills/mech-fixture/SKILL.md)记录工序前状态、约束与风险，附三点静力复算 |
| [ZWZFB / machining-handbook-concise](https://github.com/ZWZFB/machining-handbook-concise/blob/main/SKILL.md) | 余量、机床、刀具和工艺参数查证 | [机加工查算](../skills/mech-handbook/SKILL.md)提供通用算式，要求按实际资料注明表号、版本和适用条件 |
| [youk1230 / machining-process-cards](https://github.com/youk1230/mechanical-engineering-skills/blob/main/skills/machining-process-cards/SKILL.md) | 工艺卡、工序卡、工步及原模板校核 | [工艺卡](../skills/mech-cards/SKILL.md)从报告生成 Markdown 和通用 Word，提供企业模板字段映射 |
| [fig55 / mechanical-drawing-analysis](https://github.com/fig55/mechanical-machining-agent-skills/blob/main/skills/mechanical-drawing-analysis/SKILL.md) | 图样转为结构化特性 | [识图](../skills/mech-drawing/SKILL.md)准备本地页图、标注证据、比较换版差异，图面内容由用户授权的助手或工程师识读 |
| [lileaf56-dot / AI-Part-Cost-Estimator-](https://github.com/lileaf56-dot/AI-Part-Cost-Estimator-/blob/main/SKILL.md) | 分类估价、工序费用及报价表 | [核价](../skills/mech-quote/SKILL.md)按机加工工单核算材料、准备费、作业费与税费，附原创 Excel 隔套样表 |
| [Slowpulp / auto-balloon-fai-v2](https://github.com/Slowpulp/auto-balloon-fai-v2/blob/main/SKILL.md) | 工程图气泡与检验表对应 | [首件检验](../skills/mech-fai/SKILL.md)用同一特性清单生成 PDF 气泡和分位置检验记录，检查摘要与样件版次 |

## 共用数据如何连接七个专项

1. **零件身份**由图号、版次、单位和来源确定。提供原图时再核对文件摘要。换版前后比较特性 ID 和气泡编号。
2. **特性**用固定 ID 表示。工序记录形成与检查的 ID，工艺卡、气泡、检验计划和实测记录据此关联。多处要求再按位置编号区分。
3. **工厂条件**包括设备启用状态、能力标签、费率依据、定位、夹持和风险。脚本只检查明示条件，真实加工能力由现场确认。
4. **核价数据**来自毛坯和已确定的工序。缺费率、选机不明、特性未核实或实测超界时暂停总价。样表中采用的材料单价、税率和工时均为示例。

可从[定位隔套](../examples/sleeve/result/report.json)查看完整数据，也可从[换版暂停案例](../examples/review/result/report.json)检查哪些内容会被保留。

## 授权与边界

- 整合以任务和数据关系为基础。本仓库重新编写技能、脚本、说明、工单、图纸与表格。安装和运行无需克隆或执行上述第三方项目。
- 仓库不分发第三方手册全文、标准表格、客户模板、模型权重或商用产品代码。需要专门数据时，请查阅已获授权的标准、供应商资料与企业文件，按合同使用适用版次。
- [本仓库的 MIT 许可证](../LICENSE)适用于这里发布的内容。外部链接与可选依赖遵循各自的授权条款。
