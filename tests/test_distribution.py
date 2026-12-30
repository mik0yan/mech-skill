"""Offline package, install and documentation smoke tests."""
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

from common import EXAMPLES, ROOT, SKILLS, Sandbox
from install import NAMES
from tools.check_import import check


class Distribution(Sandbox):
    def test_shallow_import_and_bundle_agree(self):
        expected = sorted(f"{name}/SKILL.md" for name in NAMES)
        self.assertEqual(check(ROOT), expected)
        self.assertEqual(check(ROOT / "packages/mech-skills.zip"), expected)
        self.assertFalse((ROOT / "SKILL.md").exists())
        self.assertFalse((ROOT / "skills").exists() and list((ROOT / "skills").glob("*/SKILL.md")))

    def test_github_wrapper_and_branch_import(self):
        for branch in ("main", "skills-only"):
            archive = self.tmp / f"{branch}.zip"
            with ZipFile(archive, "w") as z:
                z.writestr(f"mech-skill-{branch}/README.md", "mech-skill")
                for name in NAMES:
                    z.write(ROOT / name / "SKILL.md", f"mech-skill-{branch}/{name}/SKILL.md")
            self.assertEqual(check(archive), check(ROOT))

    def test_nested_and_shadowed_skills_rejected(self):
        for path in ["SKILL.md", "skills/mech-fai/SKILL.md", "mech-fai/scripts/SKILL.md"]:
            archive = self.tmp / "bad.zip"
            with ZipFile(archive, "w") as z:
                z.write(ROOT / "mech-fai/SKILL.md", "mech-skill-main/" + path)
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "第一层目录"):
                check(archive)
        (self.tmp / "SKILL.md").write_text("root", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "遮挡"):
            check(self.tmp)

    def test_skill_names_metadata_and_references(self):
        self.assertEqual(len(set(NAMES)), 8)
        self.assertEqual({p.name for p in SKILLS.glob("mech-*") if p.is_dir()}, set(NAMES))
        for name in NAMES:
            base = SKILLS / name
            with self.subTest(name=name):
                doc = (base / "SKILL.md").read_text(encoding="utf-8")
                start, heading, body = doc.split("---\n", 2)
                self.assertEqual(start, "")
                lines = heading.strip().splitlines()
                self.assertEqual(lines[0], f"name: {name}")
                self.assertTrue(json.loads(lines[1].removeprefix("description: ")))
                self.assertIn("references/", body)
                metadata = (base / "agents/openai.yaml").read_text(encoding="utf-8")
                self.assertIn("display_name:", metadata)
                self.assertIn("short_description:", metadata)
                self.assertIn("$" + name, metadata)

    def test_local_links_and_documented_json(self):
        paths = list(ROOT.glob("*.md"))
        for directory in (ROOT / "docs", ROOT / "packages", EXAMPLES, *(ROOT / n for n in NAMES)):
            paths.extend(directory.rglob("*.md"))
        for file in paths:
            content = file.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)\s]+)\)", content):
                if link.startswith(("https://", "#")):
                    continue
                target = (file.parent / link.split("#")[0]).resolve()
                with self.subTest(file=file.name, link=link):
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertTrue(target.exists())
            for block in re.findall(r"```json\n(.*?)\n```", content, flags=re.S):
                with self.subTest(file=file.name):
                    self.assertIsInstance(json.loads(block), (dict, list))

    def test_plan_and_reject_unknown_name(self):
        dest = self.tmp / "new"
        result = self.cli("install.py", "--list")
        self.assertEqual(tuple(result.stdout.splitlines()), NAMES)
        self.cli("install.py", "--dry-run", "--dest", dest)
        self.assertFalse(dest.exists())
        self.cli("install.py", "--dest", dest, "mech-unknown", expected=1)
        self.assertFalse(dest.exists())
        self.cli("install.py", "--dest", SKILLS, expected=1)
        self.cli("install.py", "--dest", ROOT / "mech-cards/scripts", "--dry-run", expected=1)
        self.cli("install.py", "--dest", ROOT / ".agents/skills", "--dry-run")

    def test_selective_install_and_collision_before_any_copy(self):
        dest = self.tmp / "skills"
        self.cli("install.py", "mech-quote", "--dest", dest)
        self.assertEqual([p.name for p in dest.iterdir()], ["mech-quote"])
        original = dest / "mech-quote/SKILL.md"
        original.write_text("custom rules", encoding="utf-8")
        self.cli("install.py", "mech-drawing", "mech-quote", "--dest", dest, expected=1)
        self.assertFalse((dest / "mech-drawing").exists())
        self.assertEqual(original.read_text(encoding="utf-8"), "custom rules")
        out = self.cli(dest / "mech-quote/scripts/quote.py", EXAMPLES / "sleeve/result/ledger.json",
                       cwd=self.tmp)
        self.assertEqual(json.loads(out.stdout)[0]["gross_batch"], 903.6)

    def test_installed_suite_runs_away_from_checkout(self):
        dest = self.tmp / "包 01"
        self.cli("install.py", "mech-workflow", "--dest", dest)
        self.assertEqual({p.name for p in dest.iterdir()}, set(NAMES))
        for name in NAMES:
            self.assertEqual((dest / name / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        result = self.cli(dest / "mech-workflow/scripts/run.py", dest / "mech-workflow/assets/minimal.json",
                          "--out", "new", cwd=self.tmp)
        self.assertIn("EX-1", result.stdout)
        self.assertTrue((self.tmp / "new/quote.md").is_file())

    def test_published_archives_match_skill_files(self):
        base = ROOT / "packages"
        sums = (base / "SHA256SUMS").read_text(encoding="ascii").splitlines()
        published = {name: sha for sha, name in (row.split("  ") for row in sums)}
        self.assertEqual(set(published), {f"{k}.zip" for k in NAMES if k != "mech-workflow"}
                         | {"mech-skills.zip"})
        fresh = self.tmp / "rebuilt"
        self.cli("tools/package.py", "--out", fresh)
        for name, checksum in published.items():
            with self.subTest(zip=name):
                self.assertEqual(hashlib.sha256((base / name).read_bytes()).hexdigest(), checksum)
                with ZipFile(base / name) as saved, ZipFile(fresh / name) as local:
                    self.assertEqual(saved.namelist(), local.namelist())
                    for member in saved.namelist():
                        self.assertEqual(saved.read(member), local.read(member), member)

    def test_archives_reproduce_and_extract_directly(self):
        a, b = self.tmp / "a", self.tmp / "b"
        for folder in (a, b):
            self.cli("tools/package.py", "--out", folder)
        self.assertEqual(len(list(a.glob("*.zip"))), 8)
        sums = (a / "SHA256SUMS").read_text(encoding="ascii").splitlines()
        self.assertEqual(len(sums), 8)
        for row in sums:
            checksum, filename = row.split("  ")
            with self.subTest(archive=filename):
                raw = (a / filename).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), checksum)
                self.assertEqual(raw, (b / filename).read_bytes())
                folders = set(NAMES) if filename == "mech-skills.zip" else {Path(filename).stem}
                with ZipFile(a / filename) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(len(z.namelist()), len(set(z.namelist())))
                    self.assertEqual({f.split("/")[0] for f in z.namelist()}, folders)
                    for sub in folders:
                        self.assertIn(sub + "/SKILL.md", z.namelist())
                        self.assertIn(sub + "/LICENSE", z.namelist())
                    for name in z.namelist():
                        self.assertFalse(Path(name).is_absolute())
                        self.assertNotIn("..", Path(name).parts)
                        self.assertNotIn("__pycache__", name)
                        self.assertNotIn(".pyc", name)
                    if filename == "mech-skills.zip":
                        z.extractall(self.tmp / "extracted")
        entry = self.tmp / "extracted/mech-workflow/scripts/run.py"
        self.cli(entry, EXAMPLES / "sleeve/job.json", "--drawing", EXAMPLES / "sleeve/drawing.pdf",
                 cwd=self.tmp)
