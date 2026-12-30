"""Markdown views of the same versioned report. All identifiers come from that report."""
import argparse
import html
import json
import re
from pathlib import Path

LABELS = {"PENDING": "待测", "IN_RANGE": "读数在界内", "OUT": "读数超界", "REVIEW": "人工复核"}


def esc(value):
    if value is None or value == "":
        return "待确认"
    text = html.escape(str(value), quote=False)
    text = re.sub(r"([\\\x60*_\[\]|])", r"\\\1", text)
    return " ".join(text.splitlines())


def table(headers, rows):
    def line(values):
        return "| " + " | ".join(esc(v) for v in values) + " |\n"
    return line(headers) + line(["---"] * len(headers)) + "".join(line(r) for r in rows) + "\n"


def banner(report, title):
    part = report["part"]
    lot = f"{part['lot']} 件" if part.get("lot") else "批量待确认"
    header = (f"# {esc(part['name'])} {title}\n\n"
              f"{esc(part['number'])}　版次 {esc(part['revision'])}　{report['status']}　"
              f"{esc(part.get('material'))}　{lot}\n\n")
    if report["holds"]:
        header += "## 暂停项\n\n" + "".join(f"- {esc(s)}\n" for s in report["holds"]) + "\n"
    return header


def stock_label(s):
    if not s:
        return "待确认"
    if s["shape"] == "box":
        return f"方料 {s['length_mm']} × {s['width_mm']} × {s['height_mm']} mm"
    if s["shape"] == "hex":
        return f"六方棒 对边 {s['across_flats_mm']} × 长 {s['length_mm']} mm"
    bore = f" / 内径 {s['bore_mm']}" if s["shape"] == "tube" else ""
    return f"{'管料' if bore else '圆料'} Ø{s['diameter_mm']}{bore} × 长 {s['length_mm']} mm"


def markdown_files(r):
    features = {f["id"]: f for f in r["features"]}
    mass = f"{r['mass_kg']:.4f} kg/件" if r.get("mass_kg") else "质量待确认"
    card = banner(r, "工艺过程卡")
    card += f"图样依据　{esc(r['part'].get('source'))}\n\n"
    if r.get("workshop_ref"):
        ref = r["workshop_ref"]
        card += f"车间清单　{esc(ref['id'])}　版次 {esc(ref['revision'])}　{esc(ref['basis'])}\n\n"
    card += f"毛坯　{esc(stock_label(r['stock']))}，{mass}\n\n"
    card += f"工时依据　{esc(r.get('time_basis'))}\n\n"
    card += table(["工序", "作业", "工位", "装夹", "刀具或用具", "形成", "检查", "准备 min/批", "单件 min"],
                  [[s["id"], s["action"], (s["machine_name"] + " " + s["machine"]) if s.get("machine") else None, s.get("setup"), s.get("tool"),
                    "、".join(s["makes"]) or "—", "、".join(s["checks"]) or "—",
                    s.get("setup_min"), s.get("run_min")] for s in r["steps"]])
    card += "## 装夹与风险\n\n"
    card += table(["装夹号", "定位依据", "夹持或放置", "主要风险", "核查方法"],
                  [[s.get(k) for k in ("id", "datum", "hold", "risk", "check")] for s in r["setups"]])
    for key, res in r["support_checks"].items():
        card += f"{esc(key)} 竖向静载投影 {res['projection']}，支反力 {res['reactions_n']} N。需另核侧向受力和变形。\n\n"
    card += "## 形成与检验\n\n"
    card += table(["气泡", "编号", "特性", "要求", "形成工序", "检验工序", "建议检具"],
                  [[i, k, f["label"], f["spec"], r["trace"].get(k, {}).get("made"),
                    "、".join(r["trace"].get(k, {}).get("inspected", [])), f.get("gauge")]
                   for i, (k, f) in enumerate(features.items(), 1)])
    card += "本卡供工艺复核。机床能力、装夹、刀具和量具需经现场确认，未经批准不得下发。\n"
    ins = banner(r, "首件检验记录")
    ins += f"样件　{esc(r['inspection']['sample'] or '未提供，保留待测栏')}\n\n"
    data = []
    for row in r["inspection"]["rows"]:
        f = features[row["id"]]
        read = row["reading"] or {}
        limits = " / ".join("—" if f.get(k) is None else str(f[k]) for k in ("lower", "upper"))
        where = f"{row['index']} {row['position']}" if row.get("position") else row["index"]
        data.append([row["balloon"], row["id"], where, f["label"], f["spec"], limits, f["unit"],
                     f.get("source"), f.get("gauge"), read.get("instrument", "—"), read.get("value", "—"),
                     read.get("source", "—"), LABELS[row["status"]]])
    ins += table(["气泡", "编号", "位置", "特性", "要求", "下限 / 上限", "单位", "图面位置",
                  "建议检具", "实测仪器", "读数", "记录来源", "初筛"], data)
    ins += "读数仅按明示上下限作含边界比较。属性、测量不确定度、量具校准与最终放行需人工复核。\n"
    out = {"process.md": card, "inspection.md": ins}
    if r["quote"] is not None:
        q, ledger = r["quote"], r["ledger"]
        p = ledger["pricing"]
        text = banner(r, "核价明细")
        text += (f"含税单价 **{q['gross_unit']:.2f} 元**，整批 **{q['gross_batch']:.2f} 元**。"
                 f"费用依据　{esc(p['basis'])}\n\n")
        if ledger.get("workshop_ref"):
            ref = ledger["workshop_ref"]
            text += f"费率来源　{esc(ref['id'])}　版次 {esc(ref['revision'])}　{esc(ref['basis'])}\n\n"
        text += table(["工序", "工位", "元/小时", "准备 min/批", "作业 min/件", "准备费/批", "单件作业费", "单件含分摊"],
                      [[s["id"], s["machine"], s["rate"], s["setup_min"], s["run_min"],
                        f"{v['setup_batch']:.4f}", f"{v['run_unit']:.4f}", f"{v['cost_unit']:.4f}"]
                       for s, v in zip(ledger["operations"], q["breakdown"])])
        text += table(["项目", "元/件", "依据"], [
            ["毛坯", f"{q['material_unit']:.4f}", f"{mass} × {p['material_per_kg']} 元/kg"],
            ["作业", f"{q['run_unit']:.4f}", "逐工序的单件分钟 × 小时费率 ÷ 60"],
            ["准备", f"{q['setup_unit']:.4f}", f"{q['setup_batch']:.4f} 元 ÷ {q['lot']} 件"],
            ["其他", f"{q['extra_unit']:.4f}", "另列费用，不重复计入机时费"],
            ["成本", f"{q['cost_unit']:.4f}", "以上四项按未舍入值合计"],
            ["未税单价", f"{q['net_unit']:.2f}", f"成本加成 {p['markup']:.2%}"],
            ["含税单价", f"{q['gross_unit']:.2f}", f"按未税单价计税 {p['tax']:.2%}"]])
        out["quote.md"] = text + "费用均按人民币计算。未税和含税单价依次四舍五入至分，整批按含税单价乘数量。\n"
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="由报告重排工艺卡、首检表及核价明细")
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    files = markdown_files(json.loads(args.report.read_text(encoding="utf-8-sig")))
    args.out.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (args.out / name).write_text(content, encoding="utf-8", newline="\n")
