"""Traceability of revision, location, repeated features, balloons and measurements."""
import unittest
from copy import deepcopy

from common import EXAMPLES, data, job, readings
from balloon import placements
from compare import compare
from inspection import inspect
from render_cards import markdown_files
from run import compile_job


class Measurements(unittest.TestCase):
    def test_empty_report_does_not_invent_values(self):
        rows = inspect(job())["rows"]
        self.assertEqual([x["balloon"] for x in rows], [1, 2, 3, 4, 4, 5])
        self.assertEqual([x["position"] for x in rows[3:5]], ["首车端面", "翻面端面"])
        self.assertTrue(all(x["status"] == "PENDING" and x["reading"] is None for x in rows))

    def test_inclusive_limits_outside_and_attribute(self):
        sample = readings()
        original = deepcopy(sample)
        r = compile_job(job(), sample)
        self.assertEqual(sample, original)
        self.assertEqual([s["status"] for s in r["inspection"]["rows"]],
                         ["IN_RANGE", "OUT", "IN_RANGE", "IN_RANGE", "PENDING", "REVIEW"])
        self.assertEqual(r["status"], "HOLD")
        self.assertIsNone(r["quote"])
        self.assertEqual(r["holds"], ["C02 第 1 处实测超界"])
        self.assertNotIn("quote.md", markdown_files(r))

    def test_upper_only_and_physical_domain(self):
        sample = readings()
        target = sample["records"][3]
        for n, expected in [(3.2, "IN_RANGE"), (3.201, "OUT"), (-.1, "REVIEW")]:
            with self.subTest(n=n):
                target["value"] = n
                r = inspect(job(), dict(sample, records=[target]))
                self.assertEqual(r["rows"][3]["status"], expected)
                self.assertEqual(bool(r["holds"]), n != 3.2)
        j = job()
        j["features"][3]["nonnegative"] = False
        self.assertEqual(inspect(j, sample)["rows"][3]["status"], "IN_RANGE")

    def test_record_match_is_strict(self):
        for field, v in [("number", "X"), ("revision", "B"), ("sample", "")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                inspect(job(), dict(readings(), **{field: v}))
        for field, v in [("unit", "inch"), ("instrument", ""), ("source", " "), ("value", True),
                         ("value", float("nan")), ("id", "C99"), ("index", 2), ("index", 0)]:
            sample = readings()
            sample["records"][0][field] = v
            with self.subTest(field=field), self.assertRaises(ValueError):
                inspect(job(), sample)
        sample = readings()
        sample["records"].append(sample["records"][0])
        with self.assertRaisesRegex(ValueError, "重复"):
            inspect(job(), sample)
        sample = readings()
        sample["records"][-1]["value"] = 1
        with self.assertRaisesRegex(ValueError, "现象"):
            inspect(job(), sample)

    def test_unknown_limits_or_unverified_marks_are_review_only(self):
        for patch in ({"verified": False}, {"lower": None, "upper": None},
                      {"source": None}, {"gauge": ""}):
            j = job()
            j["features"][1].update(patch)
            with self.subTest(patch=patch):
                out = inspect(j, readings())
                self.assertTrue(out["holds"])
                self.assertEqual(out["rows"][1]["status"], "REVIEW")

    def test_no_unnamed_repeated_positions(self):
        j = job("plate")
        del j["features"][3]["positions"]
        self.assertEqual(compile_job(j)["status"], "HOLD")
        for names in [["左孔"], ["同孔", "同孔"], [None, "右孔"]]:
            j["features"][3]["positions"] = names
            with self.subTest(names=names), self.assertRaisesRegex(ValueError, "位置名称"):
                inspect(j)

    def test_malformed_limits_and_coordinates(self):
        for patch in [dict(lower=51), dict(lower=True), dict(kind="attribute"),
                      dict(upper=float("inf")), dict(page=0), dict(at=[0, 2]),
                      dict(count=0), dict(count=1001), dict(target=[1, False])]:
            j = job()
            j["features"][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                inspect(j)

    def test_do_not_link_or_run_markup_from_drawing(self):
        j = job()
        j["features"][0]["source"] = '<a href="x">go</a>\n| [title](https://invalid.test/)'
        text = markdown_files(compile_job(j))["inspection.md"]
        self.assertNotIn("<a href", text)
        self.assertIn(r"\| \[title\]", text)


class DrawingRevision(unittest.TestCase):
    def test_sample_change_report(self):
        r = compare(job("plate"), job("review"))
        self.assertEqual(r, data(EXAMPLES / "review/changes.json"))
        self.assertEqual(r["unverified_after"], ["C04"])
        self.assertEqual(r["features"][0]["fields"]["lower"], {"before": 8.4, "after": None})

    def test_renumbered_and_replaced_features(self):
        new = job()
        new["features"].reverse()
        new["features"][2]["id"] = "C99"
        r = compare(job(), new)
        items = {x["id"]: x for x in r["features"]}
        self.assertEqual(items["C01"]["change"], "RENUMBERED")
        self.assertEqual(items["C01"]["balloon_after"], 5)
        self.assertEqual(items["C03"]["change"], "REMOVED")
        self.assertEqual(items["C99"]["change"], "ADDED")
        self.assertNotIn("records", r)

    def test_different_parts_units_or_duplicate_ids(self):
        with self.assertRaises(ValueError):
            compare(job(), job("plate"))
        later = job()
        later["part"]["units"] = "inch"
        with self.assertRaises(ValueError):
            compare(job(), later)
        later = job()
        later["features"][1]["id"] = "C01"
        with self.assertRaises(ValueError):
            compare(job(), later)

    def test_top_left_conversion_and_page_isolation(self):
        f = {"id": "A", "page": 1, "at": [.1, .25], "target": [.3, .4]}
        groups = placements([f, dict(f, id="B", page=2)], [(800, 600)] * 2)
        self.assertEqual(groups[0][0][:5], (1, 80, 450, 240, 360))
        self.assertEqual(groups[1][0][0], 2)

    def test_annotator_rejects_unsafe_layout(self):
        f = {"id": "A", "page": 1, "at": [.1, .25], "target": [.3, .4]}
        for entries in [[f, dict(f, id="B")], [dict(f, at=[0, .25])],
                        [dict(f, target=f["at"])], [dict(f, page=2)], [dict(f, at=None)]]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                placements(entries, [(800, 600)])
