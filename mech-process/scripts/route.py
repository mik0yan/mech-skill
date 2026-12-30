"""Resolve an explicit precedence graph against a supplied machine list."""
import argparse
import json
import math
import re
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def string(value):
    return isinstance(value, str) and bool(value.strip())


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def rows_by_id(rows, key, allow_empty=False):
    require(isinstance(rows, list) and (allow_empty or rows), f"{key} 列表为空或类型错误")
    result = {}
    for row in rows:
        require(isinstance(row, dict), f"{key} 每行应为对象")
        code = row.get("id")
        require(string(code) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", code),
                f"{key} 编号无效 {code}")
        require(code not in result, f"{key} 重复编号 {code}")
        result[code] = row
    return result


def references(row, field, known=None):
    keys = row.get(field)
    label = f"{row['id']}.{field}"
    require(isinstance(keys, list) and all(string(v) for v in keys), f"{label} 应是字符串数组")
    require(len(keys) == len(set(keys)), f"{label} 引用重复")
    if known is not None:
        missing = set(keys) - set(known)
        require(not missing, f"{label} 未定义引用 {sorted(missing)}")
    return keys


def ordered(steps):
    """Stable topological sort, preserving earliest eligible position in the input."""
    for step in steps.values():
        references(step, "after", steps)
    todo = dict(steps)
    result = []
    while todo:
        for code, step in todo.items():
            if not set(step["after"]).intersection(todo):
                break
        else:
            raise ValueError("工序依赖存在循环，受影响工序 " + "、".join(todo))
        result.append(todo.pop(code))
    return result


def resolve_workshop(job, catalog):
    """One source of hourly rates, chosen by an explicit reference and revision."""
    ref = job["workshop"]
    if isinstance(ref, list):
        require(catalog is None, "工单已内嵌设备清单，不能用外部清单静默覆盖")
        return ref, None
    require(isinstance(ref, dict) and set(ref) == {"id", "revision"},
            "workshop 应为设备数组，或仅含 id 与 revision 的引用")
    require(isinstance(catalog, dict), "工单引用外部设备清单，请提供 --workshop")
    for field in ("id", "revision"):
        require(string(ref[field]) and ref[field] == catalog.get(field),
                f"外部设备清单的 {field} 与工单不符")
    require(catalog.get("currency") == "CNY", "设备小时费率必须为 CNY")
    require(string(catalog.get("basis")), "设备清单需填写费率依据 basis")
    return catalog["machines"], {**ref, "basis": catalog["basis"]}


def plan(job, catalog=None):
    """Keep unresolved fields visible. Never substitute an unavailable machine."""
    listing, ref = resolve_workshop(job, catalog)
    machines = rows_by_id(listing, "workshop", allow_empty=True)
    setups = rows_by_id(job["setups"], "setups", allow_empty=True)
    steps = rows_by_id(job["steps"], "steps")
    features = rows_by_id(job["features"], "features")
    holds = []
    for code, machine in machines.items():
        require(string(machine.get("name")), f"{code} 缺少设备名")
        require(type(machine.get("active")) is bool, f"{code}.active 需要布尔值")
        references(machine, "capabilities")
        if machine.get("rate") is not None:
            require(numeric(machine["rate"]) and machine["rate"] >= 0, f"{code}.rate 费率无效")
    ordered_rows = ordered(steps)
    completed = {}
    checked = {}
    resolved = []
    used_setups = set()
    for step in ordered_rows:
        key = step["id"]
        capability = step.get("capability")
        require(string(capability) and string(step.get("action")), f"{key} 缺少加工说明或能力标签")
        after = set(step["after"])
        for dep in step["after"]:
            after.update(completed[dep])
        completed[key] = after
        setup = step.get("setup")
        if not setup:
            holds.append(f"{key} 未定义装夹或工位条件")
        else:
            require(string(setup) and setup in setups, f"{key} 未定义工装 {setup}")
            if setup not in used_setups:
                for k in ("datum", "hold", "risk", "check"):
                    if not string(setups[setup].get(k)):
                        holds.append(f"{setup} 缺少 {k}")
                used_setups.add(setup)
        if not string(step.get("tool")):
            holds.append(f"{key} 未填写刀具或用具")
        for field in ("setup_min", "run_min"):
            v = step.get(field)
            if v is None:
                holds.append(f"{key} 缺少 {field} 工时")
            else:
                require(numeric(v) and v >= 0, f"{key}.{field} 需要非负分钟数")
        candidates = [m for m in machines.values() if m["active"] and capability in m["capabilities"]]
        requested = step.get("machine")
        require(requested is None or string(requested), f"{key}.machine 无效")
        if requested is not None:
            candidates = [m for m in candidates if m["id"] == requested]
        machine = candidates[0] if len(candidates) == 1 else None
        if not candidates:
            holds.append(f"{key} 无可用设备匹配 {capability} {requested or ''}".strip())
        elif len(candidates) > 1:
            holds.append(f"{key} 有多台候选，请指定 machine " + "、".join(m["id"] for m in candidates))
        elif machine.get("rate") is None:
            holds.append(f"{key} 缺少 {machine['id']} 机时费率")
        for f in references(step, "makes", features):
            if f in checked:
                raise ValueError(f"{f} 重复定义最终形成工序，只在最后形成时填 makes")
            checked[f] = {"made": key, "inspected": []}
        for f in references(step, "checks", features):
            if f not in checked or checked[f]["made"] not in after | {key}:
                raise ValueError(f"{key} 检查 {f} 前须明确依赖其形成工序")
            checked[f]["inspected"].append(key)
        resolved.append({**step, "machine": machine["id"] if machine else None,
                         "machine_name": machine["name"] if machine else None,
                         "rate": machine.get("rate") if machine else None})
    for f in features:
        if f not in checked:
            holds.append(f"{f} 未指明最终形成工序")
        elif not checked[f]["inspected"]:
            holds.append(f"{f} 未安排检验")
    return {"steps": resolved, "trace": checked, "holds": holds, "workshop_ref": ref}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="检查工序依赖与车间资源")
    parser.add_argument("job", type=Path)
    parser.add_argument("--workshop", type=Path, help="与工单编号、版次匹配的外部设备清单")
    args = parser.parse_args()
    try:
        catalog = json.loads(args.workshop.read_text(encoding="utf-8-sig")) if args.workshop else None
        result = plan(json.loads(args.job.read_text(encoding="utf-8-sig")), catalog)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        raise SystemExit(2 if result["holds"] else 0)
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as exc:
        parser.exit(1, f"工艺输入错误 {exc}\n")
