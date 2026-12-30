"""Build a deterministic archive that extracts directly into an empty skills folder."""
import argparse
import hashlib
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install import NAMES, files


def pack(names):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name in names:
            for rel, f in files(name):
                entry = zipfile.ZipInfo((Path(name) / rel).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, f.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="打包全部技能及七个可独立使用的专项技能")
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    hashes = []
    for name, group in [("mech-skills", NAMES)] + [(k, [k]) for k in NAMES if k != "mech-workflow"]:
        path = args.out / (name + ".zip")
        data = pack(group)
        path.write_bytes(data)
        hashes.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
    (args.out / "SHA256SUMS").write_text("".join(hashes), encoding="ascii", newline="\n")
    print("".join(hashes), end="")
