"""Run the public commands and check the committed reference files."""
import hashlib
import importlib.util
import json
import shutil
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from common import ROOT, SKILLS, EXAMPLES, Sandbox, data, job
from prepare import prepare
from run import read_input

SLEEVE = EXAMPLES / "sleeve"
DOCX = importlib.util.find_spec("docx")
PDF = importlib.util.find_spec("pypdf") and importlib.util.find_spec("reportlab")


class UserCommands(Sandbox):
    def test_all_bundled_outputs(self):
        for name, code, args in [
            ("sleeve", 0, ["--drawing", SLEEVE / "drawing.pdf"]),
            ("plate", 0, []),
            ("review", 2, []),
            ("shop", 0, ["--workshop", EXAMPLES / "shop/workshop.json"]),
        ]:
            with self.subTest(name=name):
                dest = self.tmp / name
                base = EXAMPLES / name
                self.cli("mech.py", base / "job.json", *args, "--out", dest, expected=code)
                want = {p.name for p in (base / "result").iterdir() if not p.name.startswith(".")}
                self.assertEqual({p.name for p in dest.iterdir()}, want)
                for filename in sorted(want):
                    self.assertEqual((dest / filename).read_bytes(), (base / "result" / filename).read_bytes(),
                                     f"Stale {name}/{filename}")
                r = data(dest / "report.json")
                self.assertEqual(r["status"], "HOLD" if code else "DRAFT")
                self.assertEqual("ledger.json" in want, not code)
                self.assertEqual("quote.md" in want, not code)
                if code:
                    self.assertEqual(len(r["holds"]), 7)
                    self.assertIsNone(r["quote"])

    def test_sample_hold_does_not_generate_ledger(self):
        dest = self.tmp / "实测 01"
        self.cli("mech.py", SLEEVE / "job.json", "--measurements", SLEEVE / "readings.json",
                 "--drawing", SLEEVE / "drawing.pdf", "--out", dest, expected=2)
        self.assertEqual((dest / "inspection.md").read_bytes(), (SLEEVE / "inspection-review.md").read_bytes())
        self.assertEqual({p.name for p in dest.iterdir()}, {"inspection.md", "process.md", "report.json"})
        report = data(dest / "report.json")
        for key, fn in [("job", "job.json"), ("drawing", "drawing.pdf"), ("measurements", "readings.json")]:
            self.assertEqual(report["sources"][key], hashlib.sha256((SLEEVE / fn).read_bytes()).hexdigest())

    def test_refuse_mismatched_drawing_or_catalog(self):
        target = self.tmp / "x"
        result = self.cli("mech.py", SLEEVE / "job.json", "--drawing", SLEEVE / "balloon.pdf",
                          "--out", target, expected=1)
        self.assertIn("原图", result.stderr)
        self.assertFalse(target.exists())
        self.cli("mech.py", EXAMPLES / "shop/job.json", "--out", target, expected=1)
        self.assertFalse(target.exists())

    def test_existing_output_is_preserved(self):
        sentinel = self.tmp / "process.md"
        sentinel.write_text("human changes", encoding="utf-8")
        self.cli("mech.py", SLEEVE / "job.json", "--out", self.tmp, expected=1)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "human changes")
        self.assertEqual(list(self.tmp.iterdir()), [sentinel])

    def test_validate_only_without_writing(self):
        r = self.cli(ROOT / "mech.py", SLEEVE / "job.json", cwd=self.tmp)
        self.assertIn("DRAFT", r.stdout)
        self.assertIn("45.18", r.stdout)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_strict_input_and_bom(self):
        path = self.tmp / "job.json"
        for raw in ['{"part":{"id":"a","id":"b"}}', '{"rate":NaN}', '{"x":1e999}', 'null', '[]']:
            path.write_text(raw, encoding="utf-8")
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                read_input(path)
        path.write_text(json.dumps(job()), encoding="utf-8-sig")
        result, digest = read_input(path)
        self.assertEqual(digest, hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(result, job())

    def test_specialist_scripts(self):
        pdfjob = SLEEVE / "job.json"
        output = self.cli(SKILLS / "mech-quote/scripts/quote.py", SLEEVE / "result/ledger.json",
                          "--lots", "1", "20", "100").stdout
        self.assertEqual([q["gross_unit"] for q in json.loads(output)], [180.18, 45.18, 39.49])
        ins = self.cli(SKILLS / "mech-fai/scripts/inspection.py", pdfjob,
                       "--measurements", SLEEVE / "readings.json", expected=2)
        self.assertEqual(json.loads(ins.stdout)["sample"], "SIM-01")
        r = self.cli(SKILLS / "mech-process/scripts/route.py", EXAMPLES / "shop/job.json",
                     "--workshop", EXAMPLES / "shop/workshop.json")
        self.assertEqual(json.loads(r.stdout)["steps"][0]["machine"], "SAW2")
        self.cli(SKILLS / "mech-cards/scripts/render_cards.py", SLEEVE / "result/report.json",
                 "--out", self.tmp / "view")
        for fn in ["process.md", "inspection.md", "quote.md"]:
            self.assertEqual((self.tmp / "view" / fn).read_bytes(), (SLEEVE / "result" / fn).read_bytes())

    def test_image_preparation(self):
        source = SLEEVE / "balloon.png"
        target = self.tmp / "pages"
        out = prepare(source, target)
        self.assertEqual(out, data(target / "manifest.json"))
        self.assertEqual(source.read_bytes(), (target / out["pages"][0]["image"]).read_bytes())
        with self.assertRaises(ValueError):
            prepare(source, target)
        for args in (dict(dpi=10), dict(first=2), dict(last=2)):
            with self.assertRaises(ValueError):
                prepare(source, self.tmp / "bad", **args)
            self.assertFalse((self.tmp / "bad").exists())

    def test_poppler_page_preparation(self):
        if not shutil.which("pdftoppm"):
            self.skipTest("optional pdftoppm")
        target = self.tmp / "pdf"
        manifest = prepare(SLEEVE / "drawing.pdf", target, dpi=72, first=1, last=1)
        self.assertEqual(manifest["sha256"], job()["part"]["drawing_sha256"])
        self.assertEqual(len(manifest["pages"]), 1)
        png = target / manifest["pages"][0]["image"]
        self.assertTrue(png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


class Deliverables(Sandbox):
    def test_excel_example_retains_formulas_and_empty_measurement_cells(self):
        with ZipFile(SLEEVE / "worksheet.xlsx") as z:
            self.assertIsNone(z.testzip())
            self.assertFalse(any("externalLinks" in f or "vbaProject" in f for f in z.namelist()))
            self.assertEqual([x.get("name") for x in
                              ET.fromstring(z.read("xl/workbook.xml")).findall(".//{*}sheet")],
                             ["隔套核价", "首件记录"])

            def cells(index):
                root = ET.fromstring(z.read(f"xl/worksheets/sheet{index}.xml"))
                result = {x.get("r"): x for x in root.findall(".//{*}c")}
                self.assertFalse(any(x.get("t") == "e" for x in result.values()))
                return result

            quotes, fai = cells(1), cells(2)
            report = data(SLEEVE / "result/report.json")
            for coord, key in [("H6", "gross_unit"), ("C12", "gross_batch"), ("G6", "net_unit"),
                               ("F21", "setup_batch"), ("G21", "run_unit")]:
                self.assertTrue(quotes[coord].findtext("{*}f"))
                self.assertEqual(float(quotes[coord].findtext("{*}v")), report["quote"][key])
            self.assertIn("C17", quotes["C18"].findtext("{*}f"))
            for n in range(8, 14):
                self.assertEqual(fai[f"L{n}"].findtext("{*}v"), "待测")
                self.assertIn(f"K{n}", fai[f"L{n}"].findtext("{*}f"))
                for key in (f"J{n}", f"K{n}", "C5", "E5"):
                    if key in fai:
                        self.assertFalse(fai[key].findtext("{*}v"))
                        self.assertIsNone(fai[key].find("{*}f"))

    def test_word_example(self):
        with ZipFile(SLEEVE / "card.docx") as z:
            root = ET.fromstring(z.read("word/document.xml"))
            self.assertEqual(len(root.findall(".//{*}tbl")), 4)
            text = "".join(root.itertext())
            self.assertEqual(text.count("待测"), 6)
            self.assertIn("翻面端面", text)
            self.assertNotIn("SIM-01", text)

    def test_optional_word_writer(self):
        if not DOCX:
            self.skipTest("optional python-docx")
        from docx import Document
        file = self.tmp / "card.docx"
        args = [SKILLS / "mech-cards/scripts/word.py", SLEEVE / "result/report.json", "--out", file]
        self.cli(*args)
        doc = Document(file)
        self.assertEqual(len(doc.tables), 4)
        self.assertEqual(len(doc.tables[-1].rows), 7)
        before = file.read_bytes()
        self.cli(*args, expected=1)
        self.assertEqual(before, file.read_bytes())

    def test_optional_pdf_overlay_and_hash_guard(self):
        if not PDF:
            self.skipTest("optional pypdf and reportlab")
        from pypdf import PdfReader
        from balloon import annotate
        file = self.tmp / "out.pdf"
        source = SLEEVE / "drawing.pdf"
        with self.assertRaisesRegex(ValueError, "摘要"):
            annotate(job(), SLEEVE / "balloon.pdf", file)
        self.assertFalse(file.exists())
        bad = job()
        bad["features"][1]["verified"] = False
        with self.assertRaisesRegex(ValueError, "核实"):
            annotate(bad, source, file)
        annotate(job(), source, file)
        marked = PdfReader(file)
        original = PdfReader(source)
        self.assertEqual(len(marked.pages), len(original.pages))
        self.assertEqual(marked.pages[0].mediabox, original.pages[0].mediabox)
        self.assertIn("MS-101", marked.pages[0].extract_text())
        for n in range(1, 6):
            self.assertIn(str(n), marked.pages[0].extract_text().splitlines())
        with self.assertRaises(ValueError):
            annotate(job(), source, file)
