"""Print an editable process card and inspection plan from a versioned report."""
import argparse
import json
from io import BytesIO
from pathlib import Path

from render_cards import LABELS, stock_label


def build(r):
    from docx import Document
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = Inches(0.65)
    section.left_margin = section.right_margin = Inches(0.65)
    part = r["part"]
    doc.core_properties.title = str(part["name"]) + "工艺过程卡"
    doc.core_properties.author = "mech-skill"
    doc.core_properties.last_modified_by = "mech-skill"
    doc.core_properties.comments = ""

    def el(tag, **attrs):
        node = OxmlElement("w:" + tag)
        for name, val in attrs.items():
            node.set(qn("w:" + name), str(val))
        return node

    for name, pt in [("Normal", 10.5), ("Title", 20), ("Heading 1", 13)]:
        style = doc.styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(pt)
        style.font.bold = name != "Normal"
        style.font.color.rgb = RGBColor.from_string("000000")
        font = style._element.get_or_add_rPr().rFonts
        for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme"):
            font.attrib.pop(qn("w:" + attr), None)
        font.set(qn("w:eastAsia"), "Microsoft YaHei")
        fmt = style.paragraph_format
        fmt.space_after = Pt(6)
        fmt.space_before = Pt(8 if name == "Heading 1" else 0)
        fmt.line_spacing = 1.12
        props = style._element.get_or_add_pPr()
        for rule in props.findall(qn("w:pBdr")):
            props.remove(rule)

    def grid(headings, rows, widths, center=()):
        table = doc.add_table(rows=0, cols=len(widths))
        table.autofit = False
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for col, width in zip(table.columns, widths):
            col.width = Inches(width)
        edges = el("tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            edges.append(el(side, val="single", color="D9D9D9", sz=5))
        table._tbl.tblPr.append(edges)
        margin = el("tblCellMar")
        for side in ("top", "bottom", "left", "right"):
            margin.append(el(side, w=85 if side in ("left", "right") else 113, type="dxa"))
        table._tbl.tblPr.append(margin)
        for i, vals in enumerate([headings] + rows):
            row = table.add_row()
            props = row._tr.get_or_add_trPr()
            props.append(el("cantSplit"))
            if i == 0:
                props.append(el("tblHeader"))
            for j, (cell, value) in enumerate(zip(row.cells, vals)):
                cell.width = Inches(widths[j])
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                fill = "183750" if not i else ("F1F6F9" if i % 2 == 0 else "FFFFFF")
                cell._tc.get_or_add_tcPr().append(el("shd", fill=fill))
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.line_spacing = 1.18
                if i == 0 or j in center:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run("待确认" if value is None or value == "" else str(value))
                run.bold = not i
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor.from_string("FFFFFF" if not i else "142D42")

    def title(name):
        doc.add_paragraph(str(part["name"]) + name, style="Title")
        status = "待工艺复核" if r["status"] == "DRAFT" else "暂停，须澄清"
        qty = f"{part['lot']} 件" if part.get("lot") else "批量待确认"
        doc.add_paragraph(f"{part['number']}     版次 {part['revision']}     "
                          f"{part.get('material') or '材料待确认'}     {qty}     {status}")

    title("工艺过程卡")
    doc.add_paragraph(f"毛坯  {stock_label(r['stock'])}      图样  {part.get('source') or '待确认'}")
    if r["holds"]:
        doc.add_heading("需澄清的事项", 1)
        for issue in r["holds"]:
            doc.add_paragraph(issue)
    doc.add_heading("工序与工时", 1)
    grid(["工序", "加工内容", "工位与装夹", "刀具或用具", "准备¹", "作业²"],
         [[s["id"], s["action"], (s.get("machine_name") or "待选") + "\n" + (s.get("machine") or "待定") + " / " + (s.get("setup") or "待定"),
           s.get("tool"), s.get("setup_min"), s.get("run_min")] for s in r["steps"]],
         [0.66, 2.36, 1.25, 1.56, 0.68, 0.69], (0, 2, 4, 5))
    doc.add_paragraph("¹ 每批准备分钟数。² 每件作业分钟数。" + (r.get("time_basis") or "工时待核实。")).paragraph_format.space_before = Pt(5)
    doc.add_heading("装夹与换装复核", 1)
    grid(["编号", "定位依据", "夹持或支承", "主要风险", "现场核查"],
         [[s.get(k) for k in ("id", "datum", "hold", "risk", "check")] for s in r["setups"]],
         [0.61, 1.48, 1.53, 1.57, 2.01], (0,))
    doc.add_page_break()
    title("首件检验计划")
    doc.add_paragraph("按特性编号核对图样和形成工序。重复特性按位置分行记录。")
    doc.add_heading("工序追溯", 1)
    grid(["气泡", "编号", "特性", "图纸要求", "形成", "检查", "建议检具"],
         [[i, f["id"], f["label"], f["spec"], r["trace"].get(f["id"], {}).get("made"),
           "、".join(r["trace"].get(f["id"], {}).get("inspected", [])), f.get("gauge")]
          for i, f in enumerate(r["features"], 1)], [0.54, 0.60, 1.1, 1.41, 0.75, 1.1, 1.7],
         (0, 1, 4, 5))
    doc.add_heading("测量记录", 1)
    features = {f["id"]: f for f in r["features"]}
    rows = []
    for entry in r["inspection"]["rows"]:
        f = features[entry["id"]]
        obs = entry["reading"] or {}
        position = f"{entry['index']} {entry['position']}" if entry.get("position") else entry["index"]
        rows.append([f["id"], position, f["unit"], obs.get("instrument", " "),
                     obs.get("value", " "), LABELS[entry["status"]], obs.get("source", " ")])
    grid(["编号", "位置", "单位", "实测仪器", "读数或现象", "初筛", "记录来源"], rows,
         [0.61, 1.02, 0.58, 1.08, 1.21, 1.23, 1.47], (0, 1, 2, 4, 5))
    signature = doc.add_paragraph("样件  " + (r["inspection"]["sample"] or "____________") +
                      "      检验员  ____________      日期  ____________")
    signature.paragraph_format.space_before = Pt(7)
    doc.add_paragraph("读数按明示界限初筛。请核对测量条件、校准和判定规则。工艺与检验均需人工批准。")
    stream = BytesIO()
    doc.save(stream)
    stream.seek(0)
    if len(Document(stream).tables) != 4:
        raise ValueError("回读表格数量异常")
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成通用 Word 工艺卡与首检计划")
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".docx":
            raise ValueError("输出文件扩展名须为 .docx")
        data = build(json.loads(args.report.read_text(encoding="utf-8-sig")))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("xb") as stream:
            stream.write(data)
        print(args.out)
    except (OSError, KeyError, ValueError, TypeError, ImportError) as exc:
        parser.exit(1, f"无法生成 Word 文件 {exc}\n")
