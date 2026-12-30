"""Three coplanar point supports under one vertical downward resultant."""
import argparse
import json
import math


def reactions(points, load_xy, force_n):
    """Coordinates in mm. A negative reaction means unilateral contact would be lost."""
    pairs = [*points, load_xy]
    if len(pairs) != 4 or any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in pairs):
        raise ValueError("需要三个支承坐标和一个载荷坐标，每点两个分量")
    if not all(type(v) in (float, int) and math.isfinite(v)
               for v in [force_n] + [v for p in pairs for v in p]) or force_n <= 0:
        raise ValueError("坐标必须有限，向下载荷必须大于 0 N")
    (ax, ay), (bx, by), (cx, cy), (x, y) = pairs
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    span = max(math.dist(a, b) for a in points for b in points)
    if not math.isfinite(det) or abs(det) <= 1e-10 * span**2:
        raise ValueError("三支承共线或接近共线，无法稳定求解")
    a = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det
    b = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det
    weights = [a, b, 1 - a - b]
    if not all(math.isfinite(force_n * w) for w in weights):
        raise ValueError("反力超出有限数值范围")
    zone = "OUTSIDE" if min(weights) < -1e-10 else "EDGE" if min(weights) <= 1e-10 else "INSIDE"
    return {"projection": zone, "reactions_n": [round(force_n * w, 8) for w in weights]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="三支点静力筛查，不能验证全部夹紧与切削工况")
    parser.add_argument("--points", type=float, nargs=6, required=True, metavar="MM")
    parser.add_argument("--load", type=float, nargs=2, required=True, metavar="MM")
    parser.add_argument("--force", type=float, required=True, metavar="N")
    args = parser.parse_args()
    try:
        print(json.dumps(reactions([args.points[i:i+2] for i in (0, 2, 4)], args.load, args.force),
                         indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
