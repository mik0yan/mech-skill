"""Compare extracted requirements by stable feature ID. Never import prior readings."""
import argparse
import json
from pathlib import Path


def feature_map(job):
    items = {}
    if not isinstance(job["features"], list) or not job["features"]:
        raise ValueError("需要非空 features 数组")
    for number, item in enumerate(job["features"], 1):
        key = item["id"]
        if not isinstance(key, str) or not key.strip() or key in items:
            raise ValueError(f"特性编号无效或重复 {key}")
        items[key] = (number, item)
    return items


def change_set(old, new):
    changes = {}
    for k in sorted(set(old) | set(new)):
        left, right = old.get(k), new.get(k)
        if left != right or isinstance(left, bool) != isinstance(right, bool):
            changes[k] = {"before": left, "after": right}
    return changes


def compare(before, after):
    p, q = before["part"], after["part"]
    for part in (p, q):
        for field in ("number", "revision", "units"):
            if not isinstance(part.get(field), str) or not part[field].strip():
                raise ValueError(f"缺少 part.{field}")
    if p["number"] != q["number"] or p["units"] != q["units"]:
        raise ValueError("图号或单位不一致，需人工确认后再对照")
    a, b = feature_map(before), feature_map(after)
    changes = []
    for key in dict.fromkeys([*a, *b]):
        prev_no, prev = a.get(key, (None, {}))
        next_no, curr = b.get(key, (None, {}))
        state = "ADDED" if not prev else "REMOVED" if not curr else "CHANGED"
        delta = change_set(prev, curr)
        if not delta and prev_no == next_no:
            continue
        if not delta:
            state = "RENUMBERED"
        changes.append({"id": key, "change": state, "balloon_before": prev_no,
                        "balloon_after": next_no, "fields": delta})
    return {"number": p["number"], "revision_before": p["revision"], "revision_after": q["revision"],
            "part_changes": change_set(p, q), "features": changes,
            "unverified_after": [key for key, (_, f) in b.items() if f.get("verified") is not True]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按稳定 ID 比较两份工单的零件信息及特性，单列气泡换号")
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        jobs = [json.loads(f.read_text(encoding="utf-8-sig")) for f in (args.before, args.after)]
        print(json.dumps(compare(*jobs), ensure_ascii=False, indent=2, allow_nan=False))
    except (KeyError, ValueError, AttributeError, TypeError, OSError) as exc:
        parser.exit(1, f"版本比较失败 {exc}\n")
