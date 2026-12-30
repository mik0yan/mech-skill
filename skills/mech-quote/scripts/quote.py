"""Quantity-dependent cost build. No default material, time, markup or tax rate."""
import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


def number(v, name):
    if type(v) not in (int, float) or not Decimal(str(v)).is_finite() or v < 0:
        raise ValueError(f"{name} 需要非负数，缺失值不能按 0 计")
    return Decimal(str(v))


def price(ledger, lot=None):
    """Currency per quoted unit rounded first, then extended by exact quantity."""
    lot = ledger["lot"] if lot is None else lot
    if type(lot) is not int or lot < 1:
        raise ValueError("lot 须为正整数")
    p = ledger["pricing"]
    if p["currency"] != "CNY":
        raise ValueError("仅接受同币种人民币输入")
    if not isinstance(p.get("basis"), str) or not p["basis"].strip():
        raise ValueError("缺少费用依据 pricing.basis")
    mass = number(ledger["mass_kg"], "mass_kg")
    if not mass:
        raise ValueError("毛坯质量必须大于 0")
    material = mass * number(p["material_per_kg"], "material_per_kg")
    extra = number(p["extra_per_piece"], "extra_per_piece")
    markup = number(p["markup"], "markup")
    tax = number(p["tax"], "tax")
    if tax > 1:
        raise ValueError("税率用小数填写，如 0.13")
    rows = []
    seen = set()
    setup = run = Decimal(0)
    if not isinstance(ledger["operations"], list) or not ledger["operations"]:
        raise ValueError("缺少工序明细")
    for op in ledger["operations"]:
        key = op["id"]
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError(f"无效或重复工序号 {key}")
        seen.add(key)
        rate = number(op["rate"], key + ".rate")
        s = number(op["setup_min"], key + ".setup_min") * rate / 60
        r = number(op["run_min"], key + ".run_min") * rate / 60
        setup += s
        run += r
        rows.append({"id": key, "setup_batch": float(s), "run_unit": float(r),
                     "cost_unit": float(s / lot + r)})
    total = material + extra + run + setup / lot
    cent = Decimal("0.01")
    net = (total * (1 + markup)).quantize(cent, ROUND_HALF_UP)
    gross = (net * (1 + tax)).quantize(cent, ROUND_HALF_UP)
    return {"currency": p["currency"], "lot": lot, "material_unit": float(material),
            "extra_unit": float(extra), "setup_batch": float(setup), "run_unit": float(run),
            "setup_unit": float(setup / lot), "cost_unit": float(total),
            "net_unit": float(net), "gross_unit": float(gross),
            "gross_batch": float(gross * lot), "breakdown": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按核价台账计算不同批量的参考价")
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--lots", nargs="+", type=int, help="多个整批数量，各按一次准备计")
    args = parser.parse_args()
    try:
        source = json.loads(args.ledger.read_text(encoding="utf-8-sig"))
        print(json.dumps([price(source, q) for q in args.lots or [None]],
                         ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, ArithmeticError, OSError) as exc:
        parser.error(f"请检查台账字段及数值 {exc}")
