"""Build the original MS-101 demonstration drawing. No customer files or external fonts."""
import argparse
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen.canvas import Canvas

W, H = 1000, 670
NAVY = "#132F49"
MID = "#345C75"
LIGHT = "#AAC2CF"
TEAL = "#006D69"


def drawing(output):
    c = Canvas(str(output), pagesize=(W, H), invariant=True, pageCompression=1)
    c.setTitle("MS-101 A | Spacer sleeve | Inspection exercise")
    c.setAuthor("mech-skill")
    c.setLineCap(1)

    def line(x, y, u, v, w=0.9, color=MID, dash=None):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(w)
        c.setDash(dash or [])
        c.line(x, H-y, u, H-v)
        c.setDash([])

    def label(x, y, text, size=12, bold=False, color=NAVY, center=False):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.setFillColor(HexColor(color))
        draw = c.drawCentredString if center else c.drawString
        draw(x, H-y, text)

    def rect(x, y, w, h, stroke=MID, fill=None, thick=1):
        c.setLineWidth(thick)
        c.setStrokeColor(HexColor(stroke))
        c.setFillColor(HexColor(fill) if fill else white)
        c.rect(x, H-y-h, w, h, stroke=1, fill=bool(fill))

    def arrow(x, y, dx, dy):
        path = c.beginPath()
        path.moveTo(x, H-y)
        for s in (1, -1):
            path.lineTo(x + 9*dx + s*2*dy, H - (y + 9*dy - s*2*dx))
        path.close()
        c.setFillColor(HexColor(MID))
        c.drawPath(path, stroke=0, fill=1)

    rect(18, 18, 964, 634, stroke=NAVY, thick=1.4)
    label(42, 51, "MECH SKILL", 16, True, TEAL)
    label(185, 51, "SPACER SLEEVE", 20, True)
    label(672, 50, "TRAINING DRAWING    /    NOT FOR PRODUCTION", 11, True, MID)
    line(18, 72, 982, 72, 1.2)
    label(265, 105, "END VIEW", 11, True, TEAL, True)
    label(693, 105, "SECTION A-A", 11, True, TEAL, True)
    # Horizontal section plane through the common axis.
    c.setLineWidth(2.1)
    c.setStrokeColor(HexColor(NAVY))
    for r in (160, 76.8):
        c.circle(265, H-320, r, stroke=1, fill=0)
    for a, b in [(142, 283), (312, 331), (361, 498)]:
        line(265, a, 265, b, 0.75, LIGHT, [13, 4, 2, 4])
    line(69, 320, 467, 320, 0.8, MID, [16, 5, 3, 5])
    for x in (79, 451):
        label(x, 282, "A", 14, True, NAVY, True)
        line(x, 292, x, 320, 1.4)
        arrow(x, 320, 0, -1)
    line(188.2, 320, 341.8, 320)
    arrow(188.2, 320, 1, 0)
    arrow(341.8, 320, -1, 0)
    label(265, 304, "Ø24 +0.04/0", 15, True, NAVY, True)
    label(265, 350, "THRU", 10, True, MID, True)
    # Axial slice, 6.4 pt per mm in both views.
    x1, x2 = 615, 768.6
    for top, bottom in [(160, 243.2), (396.8, 480)]:
        height = bottom - top
        rect(x1, top, x2-x1, height, fill="#F1F6F8")
        for k in range(-80, 152, 10):
            start = max(x1, x1+k)
            end = min(x2, x1+k+height)
            line(start, bottom-(start-x1-k), end, bottom-(end-x1-k), 0.65, "#80A2B4")
        rect(x1, top, x2-x1, height, stroke=NAVY, thick=2)
    line(577, 320, 804, 320, 0.8, MID, [16, 5, 3, 5])
    for x in (x1, x2):
        line(x, 243.2, x, 396.8, 2, NAVY)
        line(x, 484, x, 524)
    line(x1, 509, x2, 509)
    arrow(x1, 509, 1, 0)
    arrow(x2, 509, -1, 0)
    label(692, 503, "24 ±0.05", 15, True, NAVY, True)
    for y in (160, 480):
        line(773, y, 882, y)
    line(865, 160, 865, 480)
    arrow(865, 160, 0, 1)
    arrow(865, 480, 0, -1)
    c.saveState()
    c.translate(855, H-320)
    c.rotate(90)
    c.setFillColor(HexColor(NAVY))
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(0, 0, "Ø50 ±0.03")
    c.restoreState()
    line(18, 540, 982, 540, 1.2)
    label(105, 571, "Both end faces: Ra 3.2 µm max.", 14, True)
    label(105, 605, "Remove all burrs. Check the bore and both ends.", 13)
    label(105, 633, "Dimensions in mm. Do not scale the drawing.", 11, False, MID)
    for x in (574, 829):
        line(x, 540, x, 652)
    line(574, 596, 982, 596)
    for x, y, k, v in [(594, 558, "PART NUMBER", "MS-101"), (849, 558, "REVISION", "A"),
                       (594, 614, "MATERIAL", "45 steel"), (849, 614, "SHEET", "1 / 1")]:
        label(x, y, k, 10, True, MID)
        label(x, y+24, v, 17, True)
    c.showPage()
    c.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重新绘制教学件 MS-101，输出到新文件")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("请指定新输出文件，以免误用旧版坐标")
    drawing(args.output)
