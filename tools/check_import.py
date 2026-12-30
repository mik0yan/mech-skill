"""Check this suite's flat SKILL.md layout in a checkout or ZIP without extracting it."""
import argparse
import json
import stat
import sys
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install import NAMES, ROOT

MAX_DOC = 256 * 1024


def zip_docs(path):
    with ZipFile(path) as package:
        paths = [p for p in package.infolist() if not p.is_dir()]
        first = {p.filename.split("/", 1)[0] for p in paths}
        # A GitHub source archive adds one top-level directory. The direct skill bundle does not.
        prefix = ""
        if len(first) == 1:
            base = first.pop()
            if base == "mech-skill" or base.startswith(("mech-skill-", "mik0yan-mech-skill-")):
                prefix = base + "/"
        for p in paths:
            if PurePosixPath(p.filename).name != "SKILL.md":
                continue
            if stat.S_ISLNK(p.external_attr >> 16) or p.file_size > MAX_DOC:
                raise ValueError(f"无效的技能文档 {p.filename}")
            yield p.filename.removeprefix(prefix), package.read(p)


def local_docs(root):
    if not root.is_dir():
        raise ValueError("请提供仓库目录或 ZIP")
    if (root / "SKILL.md").exists():
        raise ValueError("根目录 SKILL.md 会遮挡子技能")
    for path in sorted(root.glob("*/SKILL.md")):
        if path.is_symlink() or path.parent.is_symlink() or path.stat().st_size > MAX_DOC:
            raise ValueError(f"无效的技能文档 {path}")
        yield path.relative_to(root).as_posix(), path.read_bytes()


def check(source):
    found = {}
    for path, raw in (zip_docs(source) if source.is_file() else local_docs(source)):
        parts = PurePosixPath(path).parts
        if len(parts) != 2 or parts[0] not in NAMES or parts[0] in found:
            raise ValueError(f"期望每个技能只出现在第一层目录一次，发现 {path}")
        name = parts[0]
        lines = raw.decode("utf-8").splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            raise ValueError(f"{path} 缺少 YAML 头部")
        header = lines[1:lines.index("---", 1)]
        # This repository uses plain names and JSON-quoted YAML descriptions.
        names = [v.removeprefix("name:").strip() for v in header if v.startswith("name:")]
        desc = [v.removeprefix("description:").strip() for v in header if v.startswith("description:")]
        description = json.loads(desc[0]) if len(desc) == 1 else None
        if names != [name] or not isinstance(description, str) or not description.strip():
            raise ValueError(f"{path} 的名称或描述无效")
        found[name] = path
    missing = set(NAMES) - set(found)
    if missing:
        raise ValueError("第一层未发现 " + ", ".join(sorted(missing)))
    return sorted(found.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="检查 mech-skill 仓库或整套 ZIP 的一级技能目录与元数据")
    parser.add_argument("source", nargs="?", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        entries = check(args.source)
        print(*entries, sep="\n")
        print(f"第一层共识别到 {len(entries)} 个技能")
    except (BadZipFile, OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"结构检查未通过  {exc}\n")
