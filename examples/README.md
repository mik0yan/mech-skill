# 从图纸到首件记录

从[仓库根目录](../README.md)运行命令。每个 `--out` 后面都是新路径。下表中的文件已生成，可以先看结果再运行。全部图纸、工单、测量和成本数据均为本项目的教学样例。

| 想验证的环节 | 输入 | 输出 | 预期 |
| --- | --- | --- | --- |
| 车削件从毛坯到核价 | [定位隔套](sleeve/job.json) | [工艺卡](sleeve/result/process.md) · [核价](sleeve/result/quote.md) | 20 件，45.18 元/件 |
| 一项要求有两个测点 | [隔套图纸](sleeve/drawing.pdf) | [气泡图](sleeve/balloon.pdf) · [首检计划](sleeve/result/inspection.md) | 5 个气泡，6 行记录 |
| 超界、缺测和属性复核 | [模拟读数](sleeve/readings.json) | [首件记录](sleeve/inspection-review.md) | HOLD，通孔超上限 0.012 mm |
| 双孔坐标、换装与支承 | [垫板规格](plate/requirements.md) · [B 版工单](plate/job.json) | [工艺卡](plate/result/process.md) · [首检](plate/result/inspection.md) | 两孔分位置记录，10 行 |
| 换版后暂停核价 | [C 版工单](review/job.json) | [变更对比](review/changes.json) · [需澄清的事项](review/result/process.md) | HOLD，7 个待确认项 |
| 多份工单复用本厂费率 | [锯切工单](shop/job.json) · [设备表](shop/workshop.json) | [工艺卡](shop/result/process.md) · [核价](shop/result/quote.md) | 选用 SAW2，50 件共 133.00 元 |

## 1　定位隔套 MS-101

### 先复核识图结果

[原图](sleeve/drawing.pdf)给出外径、通孔、总长、两端面粗糙度和去毛刺要求。对照[工单](sleeve/job.json)与下图，检查小数点、公差方向和作用面。先确认图样内容，再确认坐标。`--drawing` 只检查文件摘要。

[![定位隔套五项特性和气泡位置](sleeve/balloon.png)](sleeve/balloon.pdf)

```sh
python mech.py examples/sleeve/job.json --drawing examples/sleeve/drawing.pdf --out build/sleeve
```

用 `report.json` 中的 `trace.C02` 回查通孔。`OP20` 精镗并检查孔径，`OP30` 再用该孔及首端面定位，`OP50` 卸夹复测。复核时重点看胀套对孔径的影响、刀具避让和重新装夹跳动。

### 复算批量影响

```sh
python skills/mech-handbook/scripts/calc.py stock examples/sleeve/job.json
python skills/mech-quote/scripts/quote.py examples/sleeve/result/ledger.json --lots 1 20 100
```

按 Ø55 × 30 mm 实心圆棒、密度 7850 kg/m³ 计，单件毛坯约 0.559508 kg。材料按 8 元/kg 计，作业费 22.40 元/件，准备费 104.80 元/批，其他费用 1.20 元/件。

| 件数 | 每件准备费 | 未税单价 | 含税单价 | 整批含税 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 104.800 | 159.45 | 180.18 | 180.18 |
| 20 | 5.240 | 39.98 | 45.18 | 903.60 |
| 100 | 1.048 | 34.95 | 39.49 | 3949.00 |

金额单位为人民币元。20 件时，单件成本约为 `4.476063 + 22.40 + 104.80 ÷ 20 + 1.20 = 33.316063`。按成本加成 20% 后未税单价舍入至 39.98 元，再按示例税率 13% 计算含税单价。整批按含税单价乘件数。若 100 件分两次调机，应按实际分批重算。

### 用 Excel 和 Word 复核

- [下载 Excel 样表](sleeve/worksheet.xlsx)。在“隔套核价”的 B6 改批量，比较 H6 单价和 C12 总价。C17 是两道车削共用的费率。清空它后，报价显示“待核”。
- 在“首件记录”的 C5、E5 填样件号与来源，在 J9 和 K9 填仪器编号与模拟读数 24.052。L9 应显示“超界”。属性项填写现象并交人工复核。使用副本保留原表。
- [下载 Word 工艺卡](sleeve/card.docx)。第一页为工序、工时及装夹风险，第二页将特性、形成工序、检具和测量记录对应起来。签名与实测栏留空。

样表和 JSON 工单各自独立。修改工作簿不会回写工单。要用命令行复核读数，请按 [readings.json](sleeve/readings.json) 的格式另存测量记录。

### 生成可编辑文件与带气泡的图样

按[安装指南](../docs/guide.md)安装可选依赖后运行。

```sh
python skills/mech-cards/scripts/word.py examples/sleeve/result/report.json --out build/MS-101.docx
python skills/mech-fai/scripts/balloon.py examples/sleeve/job.json examples/sleeve/drawing.pdf --out build/MS-101-marked.pdf
```

两个 PDF 版本应保持同一页幅，五个气泡均须避开尺寸与注释。气泡 4 对应两个端面，位置 1 为首车端面，位置 2 为翻面端面。检查两行粗糙度的上限和单位。

### 引入实测读数

```sh
python mech.py examples/sleeve/job.json --drawing examples/sleeve/drawing.pdf --measurements examples/sleeve/readings.json --out build/measured
```

此命令预期返回 **2**。打开 `build/measured/inspection.md`，或直接看[记录样例](sleeve/inspection-review.md)。

| 特性与位置 | 模拟读数 | 结果及原因 |
| --- | --- | --- |
| C01 外径 | 50.030 mm | 恰好等于上限，计入界内 |
| C02 通孔 | 24.052 mm | 超过 24.040 mm 上限，保留原始读数并暂停 |
| C03 总长 | 23.950 mm | 恰好等于下限，计入界内 |
| C04 首车端面 | 2.7 µm | 低于 3.2 µm 上限 |
| C04 翻面端面 | 未提供 | 维持待测，不能复制首个端面的值 |
| C05 去毛刺 | 未见毛刺 | 属性观察，交由检验人员复核 |

实际遇到超界时应标识并隔离待复核件，核对图号、仪器和测量条件，按受控程序复测和处置。不要修改原始记录来消除暂停。

## 2　双孔垫板 MP-204 B 版

按[文字规格](plate/requirements.md)复核[车间条件与路线](plate/job.json)。`M1` 与 `M2` 均支持铣削，工单明确指定 `OP30` 使用 `M2`。工位标签不包含实际行程或设备精度保证。

```sh
python mech.py examples/plate/job.json --out build/plate
python skills/mech-fixture/scripts/support.py --points 10 10 90 10 50 52 --load 50 24 --force 900
```

[工艺卡](plate/result/process.md)列出换装风险。[首检记录](plate/result/inspection.md)把孔径和 Y 坐标分别按左、右孔展开。竖向合力作用在三角形质心时，三个支点各承担 300 N。实际装夹还需复核侧向切削力、钻尖避让和变形。[核价](plate/result/quote.md)为 8 件共 622.40 元。

## 3　双孔垫板变更到 C 版

```sh
python skills/mech-drawing/scripts/compare.py examples/plate/job.json examples/review/job.json
python mech.py examples/review/job.json --out build/review
```

第一条命令比较特性和零件信息。[差异文件](review/changes.json)显示 `C04` 孔径上下限变为待确认。第二条命令预期返回 **2**。[暂停清单](review/result/process.md)还包括批量缺失、候选工位不唯一、合力投影在支承区外、材料单价未知等。

`build/review` 只应出现 `process.md`、`inspection.md` 和 `report.json`。确认新图样、新版工艺及成本依据后，再用新目录复算。不得直接套用 B 版的读数或参考价。

## 4　共用车间清单

```sh
python mech.py examples/shop/job.json --workshop examples/shop/workshop.json --out build/shop
```

[工单](shop/job.json)按编号 `SHOP-A` 和版次 `R2` 引用[独立清单](shop/workshop.json)。`SAW1` 停用，`SAW2` 为唯一可选工位，费率为 72 元/小时。[台账](shop/result/ledger.json)保留了清单版次及费率依据。将清单副本改成 `R1` 再运行，程序会拒绝混用版本。

若只想用最少的字段跑一次，可运行 `python mech.py skills/mech-workflow/assets/minimal.json`。该工单自带一台示例设备，无需任何外部清单。
