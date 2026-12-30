"""Independent arithmetic and coverage checks. No network or machine access."""
import math
import unittest
from copy import deepcopy

from common import EXAMPLES, SKILLS, data, job
from calc import cutting, mass_kg
from quote import price
from route import plan
from run import compile_job
from support import reactions


class ReferenceMath(unittest.TestCase):
    def test_four_stock_sections(self):
        cases = [
            (dict(shape="round", diameter_mm=10), 25 * math.pi),
            (dict(shape="tube", diameter_mm=10, bore_mm=6), 16 * math.pi),
            (dict(shape="box", width_mm=10, height_mm=9), 90),
            (dict(shape="hex", across_flats_mm=10), 50 * math.sqrt(3)),
        ]
        for stock, area in cases:
            with self.subTest(stock=stock):
                result = mass_kg(dict(stock, length_mm=1000, density_kg_m3=1000))
                self.assertAlmostEqual(result, area / 1000)

    def test_mass_rejects_invalid_dimensions(self):
        for d in [0, -2, True, None, float("nan"), float("inf"), "55"]:
            with self.subTest(d=d), self.assertRaises(ValueError):
                mass_kg(dict(job()["stock"], diameter_mm=d))
        for d in (55, 56):
            with self.assertRaises(ValueError):
                mass_kg(dict(job()["stock"], shape="tube", bore_mm=d))

    def test_feed_and_rpm_cap(self):
        result = cutting(20, 80, .12, 30, rpm_cap=1000)
        self.assertEqual(result["rpm"], 1000)
        self.assertAlmostEqual(result["actual_speed_m_min"], math.pi * 20)
        self.assertEqual(result["feed_mm_min"], 120)
        self.assertEqual(result["cut_min"], .25)
        self.assertEqual(cutting(20, 80, .03, 30, teeth=4, rpm_cap=1000), result)
        self.assertAlmostEqual(cutting(20, 80, .12, 30)["rpm"], 4000 / math.pi)

    def test_bad_cutting_inputs(self):
        for kwargs in [dict(teeth=0), dict(teeth=2.5), dict(teeth=True), dict(rpm_cap=0)]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                cutting(20, 80, .12, 30, **kwargs)

    def test_support_balance_and_permutation(self):
        pts = [[10, 10], [90, 10], [50, 52]]
        self.assertEqual(reactions(pts, [50, 24], 900),
                         {"projection": "INSIDE", "reactions_n": [300] * 3})
        for order in (pts, pts[::-1]):
            values = reactions(order, [40, 30], 720)["reactions_n"]
            self.assertAlmostEqual(sum(values), 720)
            for axis, center in enumerate([40, 30]):
                moment = sum(p[axis] * v for p, v in zip(order, values))
                self.assertAlmostEqual(moment, center * 720, places=5)

    def test_support_contact_loss(self):
        pts = [[0, 0], [10, 0], [0, 10]]
        self.assertEqual(reactions(pts, [5, 5], 100)["projection"], "EDGE")
        outside = reactions(pts, [8, 8], 100)
        self.assertEqual(outside["projection"], "OUTSIDE")
        self.assertLess(min(outside["reactions_n"]), 0)
        with self.assertRaises(ValueError):
            reactions([[0, 0], [2, 0], [10, 0]], [5, 0], 10)
        with self.assertRaises(ValueError):
            reactions(pts, [1, 2], -1)


class Costing(unittest.TestCase):
    def setUp(self):
        self.ledger = data(EXAMPLES / "sleeve/result/ledger.json")

    def test_batch_setup_and_repricing(self):
        for n, unit, batch in [(1, 180.18, 180.18), (20, 45.18, 903.6), (100, 39.49, 3949)]:
            with self.subTest(lot=n):
                result = price(self.ledger, n)
                self.assertEqual(result["setup_batch"], 104.8)
                self.assertEqual(result["run_unit"], 22.4)
                self.assertAlmostEqual(result["material_unit"], math.pi * 55**2 / 4 * 30 * 7850 * 8 / 1e9)
                self.assertAlmostEqual(result["setup_unit"], 104.8 / n)
                self.assertEqual((result["gross_unit"], result["gross_batch"]), (unit, batch))

    def test_cent_rounding_half_up_before_tax(self):
        ledger = {"lot": 3, "mass_kg": 1,
                  "pricing": {"currency": "CNY", "material_per_kg": 1.005, "extra_per_piece": 0,
                              "markup": 0, "tax": .5, "basis": "rounding test"},
                  "operations": [{"id": "A", "rate": 0, "setup_min": 0, "run_min": 1}]}
        q = price(ledger)
        self.assertEqual((q["net_unit"], q["gross_unit"], q["gross_batch"]), (1.01, 1.52, 4.56))

    def test_missing_rates_and_wrong_units(self):
        for field, v in [("tax", 13), ("material_per_kg", None), ("markup", -1),
                         ("extra_per_piece", True), ("currency", "USD"), ("basis", "")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                price(dict(self.ledger, pricing={**self.ledger["pricing"], field: v}))
        for lot in [True, 0, -1, 1.2]:
            with self.subTest(lot=lot), self.assertRaises(ValueError):
                price(self.ledger, lot)
        self.ledger["operations"][0]["rate"] = None
        with self.assertRaises(ValueError):
            price(self.ledger)

    def test_duplicate_operation_would_double_charge(self):
        self.ledger["operations"].append(self.ledger["operations"][0])
        with self.assertRaisesRegex(ValueError, "重复"):
            price(self.ledger)


class WorkshopAndProcess(unittest.TestCase):
    def test_reversed_input_produces_ordered_steps(self):
        j = job()
        j["steps"].reverse()
        original = deepcopy(j)
        out = plan(j)
        self.assertEqual(j, original)
        self.assertEqual([s["id"] for s in out["steps"]], ["OP10", "OP20", "OP30", "OP40", "OP50"])
        self.assertEqual(out["trace"]["C02"], {"made": "OP20", "inspected": ["OP20", "OP50"]})
        self.assertEqual(out["steps"][1]["machine"], "LAT1")

    def test_cycle_and_unknown_ref(self):
        for ref, error in [("OP50", "循环"), ("OP404", "未定义引用")]:
            j = job()
            j["steps"][0]["after"] = [ref]
            with self.assertRaisesRegex(ValueError, error):
                plan(j)

    def test_duplicate_ids_and_makes(self):
        for name in ("features", "steps", "workshop", "setups"):
            j = job()
            j[name].append(j[name][0])
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "重复编号"):
                plan(j)
        j = job()
        j["steps"][-1]["makes"].append("C02")
        with self.assertRaisesRegex(ValueError, "重复定义"):
            plan(j)

    def test_no_inspection_without_precedence(self):
        j = job()
        j["steps"][-1]["after"] = []
        with self.assertRaisesRegex(ValueError, "须明确依赖"):
            plan(j)
        j = job()
        j["steps"][-1]["checks"].remove("C04")
        r = compile_job(j)
        self.assertIn("C04 未安排检验", r["holds"])
        self.assertIsNone(r["ledger"])

    def test_never_guess_between_machines_or_substitute_inactive_one(self):
        j = job()
        j["workshop"][2]["active"] = True
        self.assertIsNone(plan(j)["steps"][1]["machine"])
        for step in j["steps"][1:3]:
            step["machine"] = "LAT2"
        self.assertEqual(compile_job(j)["status"], "DRAFT")
        j["workshop"][2]["active"] = False
        r = compile_job(j)
        self.assertEqual(r["status"], "HOLD")
        self.assertIsNone(r["steps"][1]["machine"])
        self.assertIsNone(r["quote"])

    def test_explicit_external_catalog_only(self):
        j = job("shop")
        catalog = data(EXAMPLES / "shop/workshop.json")
        report = compile_job(j, catalog=catalog)
        self.assertEqual(report["steps"][0]["machine"], "SAW2")
        self.assertEqual(report["ledger"]["workshop_ref"]["revision"], "R2")
        self.assertEqual(report["quote"]["gross_batch"], 133)
        with self.assertRaisesRegex(ValueError, "覆盖"):
            compile_job(job(), catalog=catalog)
        for bad in [None, dict(catalog, revision="R1"), dict(catalog, currency="USD"),
                    dict(catalog, id="Other"), dict(catalog, basis="")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                plan(j, bad)

    def test_uncertain_conditions_stop_total(self):
        for path in [("part", "lot"), ("part", "material"), ("workshop", 1, "rate"),
                     ("steps", 0, "run_min"), ("setups", 1, "risk"), ("stock", "basis"),
                     ("pricing", "extra_per_piece"), ("time_basis",), ("stock",), ("pricing",)]:
            j = job()
            node = j
            for item in path[:-1]:
                node = node[item]
            node[path[-1]] = None
            with self.subTest(path=path):
                out = compile_job(j)
                self.assertTrue(out["holds"])
                self.assertEqual((out["status"], out["quote"], out["ledger"]), ("HOLD", None, None))

    def test_units_version_and_quantity(self):
        for field, v in [("units", "in"), ("lot", 0), ("lot", True), ("revision", "")]:
            j = job()
            j["part"][field] = v
            with self.subTest(field=field), self.assertRaises(ValueError):
                compile_job(j)
        with self.assertRaises(ValueError):
            compile_job(dict(job(), version=True))

    def test_edge_load_holds_entire_quote(self):
        j = job("plate")
        j["setups"][2]["support"]["load_xy"] = [50, 10]
        r = compile_job(j)
        self.assertEqual(r["support_checks"]["A3"]["projection"], "EDGE")
        self.assertEqual(r["status"], "HOLD")

    def test_minimal_template(self):
        out = compile_job(data(SKILLS / "mech-workflow/assets/minimal.json"))
        self.assertEqual(out["status"], "DRAFT")
        self.assertEqual(out["quote"]["gross_unit"], 2.89)
