"""Overlay verified balloon coordinates on a separate PDF. Never alter source pages in place."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

from inspection import inspect, point


def placements(features, sizes):
    """Use the full MediaBox. Coordinates are normalized top-left XY pairs."""
    result = [[] for _ in sizes]
    for no, f in enumerate(features, 1):
        i = f["page"] - 1
        if not 0 <= i < len(sizes) or not point(f.get("at")) or not point(f.get("target")):
            raise ValueError(f"{f['id']} 请先核实页码、气泡中心 at 和箭头终点 target")
        width, height = sizes[i]
        x, y = f["at"][0] * width, (1 - f["at"][1]) * height
        u, v = f["target"][0] * width, (1 - f["target"][1]) * height
        radius = max(10, 4 + 3.2 * len(str(no)))
        if min(x, y, width - x, height - y) <= radius + 1 or math.hypot(x-u, y-v) <= radius + 2:
            raise ValueError(f"{f['id']} 气泡出界或引线过短")
        for _, a, b, _, _, r in result[i]:
            if math.hypot(x-a, y-b) < radius + r + 2:
                raise ValueError(f"{f['id']} 气泡与其他气泡重叠")
        result[i].append((no, x, y, u, v, radius))
    return result


def annotate(job, source, output):
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.colors import HexColor

    if output.suffix.lower() != ".pdf" or output.exists() or output.is_symlink():
        raise ValueError("请提供未使用的 .pdf 输出文件名")
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != job["part"].get("drawing_sha256"):
        raise ValueError("图样摘要缺失或不同，禁止沿用气泡坐标")
    issues = inspect(job)["holds"]
    if issues:
        raise ValueError("、".join(issues))
    reader = PdfReader(io.BytesIO(raw))
    if reader.is_encrypted:
        raise ValueError("请提供已获授权、未加密的图纸副本")
    sizes = []
    for page in reader.pages:
        if (page.rotation or list(page.cropbox) != list(page.mediabox)
                or tuple(page.mediabox.lower_left) != (0, 0) or page.user_unit != 1):
            raise ValueError("请先把旋转、裁剪、原点偏移或非标准单位的页面规范化，再重新定位")
        sizes.append((float(page.mediabox.width), float(page.mediabox.height)))
    notes = placements(job["features"], sizes)
    writer = PdfWriter()
    for original, size, marks in zip(reader.pages, sizes, notes):
        page = writer.add_page(original)
        if marks:
            buf = io.BytesIO()
            c = Canvas(buf, pagesize=size, invariant=True)
            c.setLineWidth(1.4)
            for no, x, y, u, v, radius in marks:
                c.setStrokeColor(HexColor("#B33B15"))
                c.setFillColor(HexColor("#B33B15"))
                c.line(x, y, u, v)
                c.circle(u, v, 1.9, fill=1, stroke=0)
                c.circle(x, y, radius, fill=1)
                c.setFillColor(HexColor("#FFFFFF"))
                c.setFont("Helvetica-Bold", 11)
                c.drawCentredString(x, y - 3.7, str(no))
            c.showPage()
            c.save()
            page.merge_page(PdfReader(buf).pages[0])
    writer.add_metadata({"/Title": "FAI review " + job["part"]["number"] + " " + job["part"]["revision"]})
    final = io.BytesIO()
    writer.write(final)
    if len(PdfReader(final).pages) != len(sizes):
        raise ValueError("输出页数不一致")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as fp:
        fp.write(final.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按已核实的坐标在 PDF 副本中标记检验特性")
    parser.add_argument("job", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        annotate(json.loads(args.job.read_text(encoding="utf-8-sig")), args.source, args.out)
        print(args.out)
    except ImportError as exc:
        parser.exit(1, f"需安装 pypdf 和 reportlab。{exc}\n")
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        parser.exit(1, f"无法标注 {exc}\n")
