"""Metric stock and machining estimates. All inputs are explicit. Python 3.10+."""
import argparse
import json
import math
from pathlib import Path


def positive(x, name):
    if type(x) not in (float, int) or not math.isfinite(x) or x <= 0:
        raise ValueError(f"{name} 必须是正的有限数值")
    return x


def mass_kg(stock):
    """Return gross stock mass per piece in kg. Dimensions are in mm."""
    def v(key):
        return positive(stock.get(key), f"stock.{key}")

    shape = stock.get("shape")
    if shape == "box":
        area = v("width_mm") * v("height_mm")
    elif shape == "round":
        area = math.pi / 4 * v("diameter_mm") ** 2
    elif shape == "tube":
        outer, inner = v("diameter_mm"), v("bore_mm")
        if inner >= outer:
            raise ValueError("管料内径须小于外径")
        area = math.pi / 4 * (outer**2 - inner**2)
    elif shape == "hex":
        area = math.sqrt(3) / 2 * v("across_flats_mm") ** 2
    else:
        raise ValueError("stock.shape 仅支持 round、box、tube 或 hex")
    return positive(area * v("length_mm") * v("density_kg_m3") / 1e9, "质量")


def cutting(diameter_mm, speed_m_min, feed, distance_mm, teeth=None, rpm_cap=None):
    """Constant diameter, constant rpm, one cutting stroke. Feed in mm/rev or mm/tooth."""
    d = positive(diameter_mm, "diameter_mm")
    speed = positive(speed_m_min, "speed_m_min")
    rpm = positive(speed * 1000 / (math.pi * d), "rpm")
    if rpm_cap is not None:
        rpm = min(rpm, positive(rpm_cap, "rpm_cap"))
    if teeth is not None and (type(teeth) is not int or teeth < 1):
        raise ValueError("teeth 必须为正整数")
    per_rev = positive(feed, "feed") * (teeth or 1)
    vf = positive(per_rev * rpm, "feed_mm_min")
    cut_min = positive(distance_mm, "distance_mm") / vf
    return {"rpm": rpm, "actual_speed_m_min": positive(rpm * math.pi * d / 1000, "actual_speed"),
            "feed_mm_min": vf, "cut_min": positive(cut_min, "cut_min")}


def main():
    parser = argparse.ArgumentParser(description="公制毛坯质量及定径单行程纯切削时间")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("stock").add_argument("json_file", type=Path, help="毛坯或完整工单 JSON")
    cut = sub.add_parser("cut")
    for name in ["diameter-mm", "speed-m-min", "feed", "distance-mm"]:
        cut.add_argument("--" + name, type=float, required=True)
    cut.add_argument("--teeth", type=int, help="铣削时指定齿数，进给单位改为 mm/齿")
    cut.add_argument("--rpm-cap", type=float)
    args = vars(parser.parse_args())
    try:
        if args.pop("command") == "stock":
            data = json.loads(args["json_file"].read_text(encoding="utf-8-sig"))
            result = {"mass_kg": mass_kg(data.get("stock", data))}
        else:
            result = cutting(**args)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, AttributeError, OverflowError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
