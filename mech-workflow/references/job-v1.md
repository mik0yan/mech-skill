# 工单格式 v1

工作流由工艺人员或具备识图能力的助手整理一份 UTF-8 JSON。可从[最小工单](../assets/minimal.json)另存并逐项替换。数字采用 JSON 数值，空缺用 null 或明确列入待确认问题，不能用 0 冒充未知。

## 基本信息

| 路径 | 含义和单位 |
|---|---|
| version | 整数 1 |
| part | number 图号，name 名称，revision 版次，units 固定 mm，material 材料，lot 整批正整数，source 图样依据 |
| part.drawing_sha256 | 可选。用原图核验或气泡脚本时必须填原件的 SHA-256 小写摘要。只证明文件内容一致 |
| stock | shape、length_mm、density_kg_m3 和 basis。round 填 diameter_mm，tube 再填 bore_mm，box 填 width_mm 与 height_mm，hex 填 across_flats_mm |
| time_basis | 准备和每件作业时间的来源与包含项 |
| open_questions | 字符串数组。任意未决项使整单 HOLD。无问题填 [] |

## 特性和工艺

| 列表 | 每行字段 |
|---|---|
| features | id、label、spec、kind、count、unit、lower、upper、gauge、page、source、verified。需要画气泡时另给 at 和 target |
| workshop | id、name、active 布尔值、capabilities 字符串数组、rate 人民币元/小时 |
| setups | id、datum 定位依据、hold 夹紧或支承、risk 风险、check 核对方法 |
| steps | id、after 前序数组、action 作业、capability、machine 设备 ID 或 null、setup 装夹 ID、tool、setup_min 分钟/批、run_min 分钟/件、makes 与 checks 特性 ID 数组 |

编号以英文字母开头，只含字母、数字、下划线或短横线，最长 40 字符，同一列表内不能重复。machine 为 null 时只允许唯一匹配的启用工位。实际行程、功率、精度、校准、刀具和夹持能力仍需现场核实。某工序只做中间加工时 makes 可为空，最终形成节点必须唯一。检验必须发生在形成节点本身或有依赖关系的后序。

`kind=limit` 使用至少一个绝对上下限，未规定的一侧为 null。`kind=attribute` 的上下限均为空。`verified` 表示已核实原图要求。检验气泡按 features 顺序从 1 编，重复要求展开 count 行。页码 page 从 1 开始。at 为气泡中心，target 为引线端点，均为整页左上角原点、向右向下的 [0,1] 坐标对。

可选 `setups[].support` 是简化静力输入，包含三个点组成的 points、竖直合力作用点 load_xy 和向下载荷 force_n。只适合共面点支承，位置 mm，力 N。

同一特性重复时另填 `positions` 数组，依次给出每一处的唯一名称。`count=2` 时可填 `["左孔","右孔"]`，实测 `index=1` 即左孔。可选的 `nonnegative=true` 表示该物理量不应出现负值。例如 Ra 只规定上限时，负读数将暂停并提示复核。与带方向的坐标或偏差区分。

## 独立车间清单

`workshop` 也可以仅写 `{"id":"SHOP-A","revision":"R2"}`。运行时显式传入 `--workshop workshop.json`，文件需含相同的 id 与 revision、currency 为 CNY、费率说明 basis 和机器数组 machines。每台设备的字段与内嵌设备相同。编号或版次不同、漏传清单、尝试覆盖内嵌设备都会报错。路线检查和总流程均可使用该参数。

## 核价与实测

`pricing` 包含 currency（CNY）、material_per_kg（元/kg）、extra_per_piece（元/件）、markup（成本加成率）、tax（税率）和 basis（依据）。比率用小数。加工成本为逐道作业费与每批准备费分摊之和，另计毛坯与其他费用。先未税再含税逐次舍入到分，整批按含税单价乘数量。一次计算假设整批仅准备一次。

实测文件与工单分离。顶层含 number、revision、sample 和 records。每条记录需有 id、index（特性内第几处，从 1 开始）、value、unit、instrument、source。数值按含边界区间初筛，属性类保留观察文字。未提交的读数必须留待测。禁止跨图号或版次拼接。

## 结果

- `report.json` 保存当前状态、输入摘要、步骤、追溯 trace、支承计算和首检初筛。`sources.drawing` 为空时没有独立核对原文件。
- `process.md` 与 `inspection.md` 从同一份报告生成。`DRAFT` 不代表测量完成或批准下发。
- 仅在没有暂停项时写出 `ledger.json` 和 `quote.md`。HOLD 时未决项写入报告和两份 Markdown。
