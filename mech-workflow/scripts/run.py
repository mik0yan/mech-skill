"""Orchestrate the installed, trusted mech-* suite offline. Python 3.10+."""
import argparse
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path

SIBLINGS = Path(__file__).resolve().parents[2]
for domain, module in [("process", "route"), ("handbook", "calc"), ("fixture", "support"),
                       ("quote", "quote"), ("fai", "inspection"), ("cards", "render_cards")]:
    scripts = SIBLINGS / f"mech-{domain}" / "scripts"
    if not (scripts / (module + ".py")).is_file():
        raise SystemExit(f"缺少同版本 mech-{domain}，请用仓库中的 install.py 安装完整套件")
    sys.path.insert(0, str(scripts))

from calc import mass_kg
from inspection import inspect
from quote import price
from render_cards import markdown_files
from route import plan, require, string
from support import reactions


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"JSON 含重复字段 {k}")
        result[k] = v
    return result


def read_input(path):
    raw = path.read_bytes()

    def invalid(value):
        raise ValueError(f"禁止非有限值 {value}")

    def finite(value):
        result = float(value)
        return result if math.isfinite(result) else invalid(value)

    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                     parse_constant=invalid, parse_float=finite)
    require(isinstance(obj, dict), f"{path.name} 顶层需要 JSON 对象")
    return obj, hashlib.sha256(raw).hexdigest()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def serialize(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def compile_job(job, sample=None, catalog=None):
    require(isinstance(job, dict) and type(job.get("version")) is int and job["version"] == 1,
            "仅支持 version = 1")
    part = job["part"]
    require(part.get("units") == "mm", "请先核实并转换到 mm，不能直接更换单位标签")
    for k in ("number", "name", "revision"):
        require(string(part.get(k)), f"part.{k} 不能为空")
    lot = part.get("lot")
    if lot is not None:
        require(type(lot) is int and lot >= 1, "批量应为正整数")
    questions = job["open_questions"]
    require(isinstance(questions, list) and all(string(x) for x in questions),
            "open_questions 必须是字符串数组")
    holds = list(questions)
    for k in ("material", "source"):
        if not string(part.get(k)):
            holds.append(f"零件缺少 {k}")
    if lot is None:
        holds.append("批量待定")
    if not string(job.get("time_basis")):
        holds.append("缺少工时依据 time_basis")
    route = plan(job, catalog)
    quality = inspect(job, sample)
    holds.extend(route["holds"])
    holds.extend(quality["holds"])
    fixture_checks = {}
    for setup in job["setups"]:
        if setup.get("support") is not None:
            spec = setup["support"]
            res = reactions(spec["points"], spec["load_xy"], spec["force_n"])
            fixture_checks[setup["id"]] = res
            if res["projection"] != "INSIDE":
                holds.append(f"{setup['id']} 载荷投影在边界或外部，请重新检查支承")
    stock = job.get("stock")
    mass = None
    if stock is None:
        holds.append("毛坯待定")
    else:
        mass = mass_kg(stock)
        if not string(stock.get("basis")):
            holds.append("缺少毛坯与密度依据")
    pricing = job.get("pricing")
    if pricing is not None:
        for k in ("currency", "material_per_kg", "extra_per_piece", "markup", "tax", "basis"):
            if pricing.get(k) is None or (k == "basis" and not string(pricing[k])):
                holds.append(f"费用缺少 pricing.{k}")
    else:
        holds.append("未给出核价参数")
    ledger, quote = None, None
    if not holds:
        ledger = {"number": part["number"], "revision": part["revision"], "lot": lot,
                  "mass_kg": mass, "pricing": pricing, "time_basis": job["time_basis"],
                  "operations": [{k: s[k] for k in ("id", "machine", "setup_min", "run_min", "rate")}
                                 for s in route["steps"]]}
        if route["workshop_ref"]:
            ledger["workshop_ref"] = route["workshop_ref"]
        quote = price(ledger)
    return {"version": 1, "status": "HOLD" if holds else "DRAFT",
            "part": part, "stock": stock, "mass_kg": mass, "features": job["features"],
            "time_basis": job.get("time_basis"), "setups": job["setups"],
            "support_checks": fixture_checks, "steps": route["steps"], "trace": route["trace"],
            "workshop_ref": route["workshop_ref"],
            "inspection": quality, "holds": list(dict.fromkeys(holds)),
            "ledger": ledger, "quote": quote}


def write_report(report, target):
    target = target.absolute()
    if target.exists() or target.is_symlink():
        raise ValueError("输出目录已存在，请换新目录，避免冲掉旧版或人工修订")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        files = markdown_files(report)
        files["report.json"] = serialize(report)
        if report["ledger"] is not None:
            files["ledger.json"] = serialize(report["ledger"])
        for name, data in files.items():
            (stage / name).write_text(data, encoding="utf-8", newline="\n")
        stage.rename(target)


def main():
    parser = argparse.ArgumentParser(description="离线复核工单，生成待审工艺卡、核价明细与首检记录")
    parser.add_argument("job", type=Path)
    parser.add_argument("--out", type=Path, help="写入新目录，省略时只校验并打印摘要")
    parser.add_argument("--measurements", type=Path, help="同图号与版次的一件样件实测 JSON")
    parser.add_argument("--workshop", type=Path, help="按工单独立引用的车间设备清单")
    parser.add_argument("--drawing", type=Path, help="按工单记录的 SHA-256 核实原图")
    args = parser.parse_args()
    try:
        job, job_hash = read_input(args.job)
        drawing_hash = digest(args.drawing) if args.drawing else None
        if args.drawing:
            require(job["part"].get("drawing_sha256") == drawing_hash,
                    "原图与工单摘要不一致或缺少摘要，需重新核对版次和坐标")
        sample, sample_hash = read_input(args.measurements) if args.measurements else (None, None)
        catalog, shop_hash = read_input(args.workshop) if args.workshop else (None, None)
        report = compile_job(job, sample, catalog)
        report["sources"] = {"job": job_hash, "drawing": drawing_hash,
                             "measurements": sample_hash, "workshop": shop_hash}
        if args.out:
            write_report(report, args.out)
        print(f"{report['part']['number']} / {report['part']['revision']}  {report['status']}  "
              f"{len(report['steps'])} 道工序  {len(report['inspection']['rows'])} 条检验记录")
        if report["quote"]:
            q = report["quote"]
            print(f"参考含税单价 {q['gross_unit']:.2f} 元，整批 {q['gross_batch']:.2f} 元")
        for issue in report["holds"]:
            print("待确认  " + issue)
        if args.out:
            print(f"已写入 {args.out}")
        return 2 if report["holds"] else 0
    except (OSError, KeyError, ValueError, TypeError, AttributeError, ArithmeticError) as exc:
        print(f"无效工单或输出路径  {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
