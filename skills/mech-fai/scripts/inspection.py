"""Join balloon numbers to inspection rows. No sample reading is invented."""
import argparse
import json
import math
from pathlib import Path


def text(v):
    return isinstance(v, str) and bool(v.strip())


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def point(xy):
    return isinstance(xy, list) and len(xy) == 2 and all(finite(v) and 0 <= v <= 1 for v in xy)


def inspect(job, sample=None):
    part = job["part"]
    lookup = {}
    rows, holds = [], []
    if sample is not None:
        if sample["number"] != part["number"] or sample["revision"] != part["revision"]:
            raise ValueError("实测记录的图号或版次不同，禁止合并")
        if not text(sample["sample"]) or not isinstance(sample["records"], list):
            raise ValueError("缺少样件编号或实测记录数组")
        for reading in sample["records"]:
            tag = (reading["id"], reading["index"])
            if not text(tag[0]) or type(tag[1]) is not int or tag[1] < 1 or tag in lookup:
                raise ValueError(f"无效或重复实测记录 {tag}")
            if not text(reading["instrument"]) or not text(reading["source"]):
                raise ValueError(f"{tag} 缺少实测来源或仪器编号")
            lookup[tag] = reading
    ids = set()
    if not isinstance(job["features"], list) or not job["features"]:
        raise ValueError("请至少提供一项检验特性")
    for balloon, f in enumerate(job["features"], 1):
        key, count = f["id"], f["count"]
        if not text(key) or key in ids or type(count) is not int or not 1 <= count <= 1000:
            raise ValueError(f"特性编号重复或数量无效 {key}")
        ids.add(key)
        positions = f.get("positions")
        if positions is not None:
            if (not isinstance(positions, list) or len(positions) != count
                    or not all(text(v) for v in positions) or len(set(positions)) != count):
                raise ValueError(f"{key} 位置名称需与数量一致，且不能重复")
        elif count > 1:
            holds.append(f"{key} 需标明各位置的顺序 positions")
        if type(f.get("nonnegative", False)) is not bool:
            raise ValueError(f"{key}.nonnegative 需要布尔值")
        for k in ("label", "spec", "unit"):
            if not text(f.get(k)):
                raise ValueError(f"{key} 缺少 {k}")
        for k in ("gauge", "source"):
            if not text(f.get(k)):
                holds.append(f"{key} 需补 {k}")
        if f.get("verified") is not True:
            holds.append(f"{key} 图面要求待核实")
        low, high = f.get("lower"), f.get("upper")
        limits = []
        if f["kind"] == "limit":
            limits = [v for v in (low, high) if v is not None]
            if not limits:
                holds.append(f"{key} 未给出判定界限")
            elif not all(finite(v) for v in limits) or len(limits) == 2 and low > high:
                raise ValueError(f"{key} 判定界限无效")
            elif f.get("nonnegative") and any(v < 0 for v in limits):
                raise ValueError(f"{key} 非负物理量不能设置负界限")
        elif f["kind"] != "attribute" or low is not None or high is not None:
            raise ValueError(f"{key} kind 或属性界限无效")
        if type(f.get("page")) is not int or f["page"] < 1:
            raise ValueError(f"{key} 图纸页码无效")
        for field in ("at", "target"):
            if f.get(field) is not None and not point(f[field]):
                raise ValueError(f"{key}.{field} 应为 0 到 1 的两个坐标")
        for index in range(1, count + 1):
            record = lookup.pop((key, index), None)
            state = "PENDING"
            if record is not None:
                if record["unit"] != f["unit"]:
                    raise ValueError(f"{key} 单位不一致")
                value = record["value"]
                if f["kind"] == "attribute":
                    if not text(value):
                        raise ValueError(f"{key} 属性记录需填写现象")
                    state = "REVIEW"
                elif not finite(value):
                    raise ValueError(f"{key} 实测值无效")
                elif f.get("nonnegative") and value < 0:
                    state = "REVIEW"
                    holds.append(f"{key} 第 {index} 处非负物理量出现负读数，需核查记录")
                elif (not limits or f.get("verified") is not True or (count > 1 and not positions)
                      or not text(f.get("source")) or not text(f.get("gauge"))):
                    state = "REVIEW"
                else:
                    outside = (low is not None and value < low) or (high is not None and value > high)
                    state = "OUT" if outside else "IN_RANGE"
                    if outside:
                        holds.append(f"{key} 第 {index} 处实测超界")
            rows.append({"balloon": balloon, "id": key, "index": index,
                         "position": positions[index - 1] if positions else None,
                         "status": state, "reading": record})
    if lookup:
        raise ValueError(f"实测记录无法对应特性或位置 {list(lookup)}")
    return {"sample": sample["sample"] if sample is not None else None,
            "rows": rows, "holds": holds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按图号、版次、特性和位置核对实测记录")
    parser.add_argument("job", type=Path)
    parser.add_argument("--measurements", type=Path)
    args = parser.parse_args()
    try:
        source = json.loads(args.job.read_text(encoding="utf-8-sig"))
        readings = json.loads(args.measurements.read_text(encoding="utf-8-sig")) if args.measurements else None
        result = inspect(source, readings)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        raise SystemExit(2 if result["holds"] else 0)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError) as exc:
        parser.exit(1, f"检验输入错误 {exc}\n")
