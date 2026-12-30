"""Prepare page images locally, without guessing dimensions or calling a remote API."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def prepare(source, target, dpi=200, first=1, last=None):
    source, target = source.resolve(strict=True), target.absolute()
    if not source.is_file() or target.exists() or target.is_symlink():
        raise ValueError("输入须为文件，输出须为新目录")
    if not 72 <= dpi <= 600 or first < 1 or (last is not None and last < first):
        raise ValueError("请检查 DPI (72–600) 和起止页码")
    ext = source.suffix.lower()
    manifest = {"source": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "pages": []}
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "prepared"
        stage.mkdir()
        if ext == ".pdf":
            if not shutil.which("pdftoppm"):
                raise ValueError("需安装 Poppler 的 pdftoppm，或直接向视觉助手提供原图")
            cmd = ["pdftoppm", "-png", "-r", str(dpi), "-f", str(first)]
            if last is not None:
                cmd += ["-l", str(last)]
            subprocess.run(cmd + [str(source), str(stage / "p")], check=True, timeout=240)
            for path in sorted(stage.glob("p-*.png"), key=lambda v: int(v.stem[2:])):
                page = int(path.stem[2:])
                row = {"page": page, "image": path.name, "dpi": dpi}
                if shutil.which("pdftotext"):
                    txt = path.with_suffix(".txt")
                    subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(page),
                                    "-l", str(page), str(source), str(txt)], check=True, timeout=60)
                    row["text_layer"] = txt.name
                manifest["pages"].append(row)
            if not manifest["pages"] or (last and manifest["pages"][-1]["page"] != last):
                raise ValueError("PDF 页码超出实际范围")
        elif ext in {".jpg", ".jpeg", ".png"}:
            if first != 1 or last not in (None, 1):
                raise ValueError("图片只有一页")
            dest = stage / ("p-1" + ext)
            shutil.copyfile(source, dest)
            manifest["pages"].append({"page": 1, "image": dest.name})
        else:
            raise ValueError("仅支持 PDF、PNG 或 JPEG，原生 CAD 请先导出完整视图")
        (stage / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)
                                               + "\n", encoding="utf-8")
        stage.rename(target)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="本地拆页，保留页码和图样摘要")
    parser.add_argument("drawing", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.drawing, args.out, args.dpi, args.first, args.last),
                         ensure_ascii=False, indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"图样准备失败 {exc}\n")
