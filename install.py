"""Copy trusted skills locally. No network, elevated privileges or overwrites."""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "skills"
NAMES = tuple("mech-" + x for x in (
    "workflow", "drawing", "process", "fixture", "handbook", "cards", "quote", "fai"
))


def files(name):
    base = SOURCE / name
    if name not in NAMES or base.is_symlink() or not (base / "SKILL.md").is_file():
        raise ValueError(f"找不到可信技能目录 {name}")
    for f in sorted(base.rglob("*")):
        rel = f.relative_to(base)
        if "__pycache__" in rel.parts or f.name.startswith(".") or f.suffix == ".pyc":
            continue
        if f.is_symlink():
            raise ValueError(f"技能包内含符号链接，请核实 {rel}")
        if f.is_file():
            yield rel, f
    yield Path("LICENSE"), ROOT / "LICENSE"


def install(names, dest, dry_run=False):
    unknown = set(names) - set(NAMES)
    if unknown:
        raise ValueError("未识别的技能 " + ", ".join(sorted(unknown)))
    names = NAMES if not names or "mech-workflow" in names else tuple(dict.fromkeys(names))
    dest = dest.expanduser().resolve()
    if dest == SOURCE or SOURCE in dest.parents:
        raise ValueError("请在源码 skills 目录外安装")
    collision = [n for n in names if (dest / n).exists() or (dest / n).is_symlink()]
    if collision:
        raise ValueError("已有同名目录，未写入任何项目。请使用新的 --dest 或先自行备份并移走 "
                         + ", ".join(collision))
    plan = {n: list(files(n)) for n in names}
    for n in names:
        print(("计划安装 " if dry_run else "安装到 ") + str(dest / n))
    if dry_run:
        return
    dest.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        for name, items in plan.items():
            for rel, f in items:
                out = Path(tmp) / name / rel
                out.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(f, out)
        for name in names:
            (Path(tmp) / name).rename(dest / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="本地安装 mech-skill，省略名称或选 mech-workflow 会安装全部八项")
    parser.add_argument("names", nargs="*")
    parser.add_argument("--list", action="store_true", help="仅列出技能")
    parser.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.list:
        print("\n".join(NAMES))
    else:
        try:
            install(args.names, args.dest, args.dry_run)
        except (ValueError, OSError) as exc:
            sys.exit(f"安装未完成  {exc}")
