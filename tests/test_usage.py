import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from zipfile import ZipFile

import test_workbench as fixtures
import wb
import short

sys.path.insert(0, str(fixtures.BASE))
import install


class Usage(fixtures.Workspace):
    def test_brief_preserves_drift_and_risk(self):
        self.repo()
        version = json.loads(self.save())["saved"]
        self.put(".env.local", "hidden")
        self.put("README.md", "modified")
        self.git("add", "README.md")
        for n in range(6):
            self.put(f"source{n}.py", "")
        self.put("package.json", '{"scripts":{"test":"echo ignored"}}')
        full = self.cli("resume")
        brief = self.cli("resume", "--brief")
        self.assertLess(len(brief), len(full))
        self.assertNotIn(".env", brief)
        self.assertNotIn("scripts", brief)
        report = json.loads(brief)
        for key in ("root", "branch", "head", "changed_entries", "conflicts", "staged"):
            self.assertEqual(report[key], json.loads(full)[key])
        self.assertEqual(len(report["sample"]), 3)
        self.assertEqual(report["staged"], 1)
        cp = report["checkpoint"]
        self.assertEqual(cp["version"], version)
        self.assertEqual(cp["previous_note"]["next"], "Check")
        self.assertEqual(cp["changed_watches"], ["README.md"])
        self.assertFalse(cp["head_changed"])
        self.assertNotIn("watched", cp)

    def test_brief_skips_discovery(self):
        with mock.patch.object(wb, "surface", side_effect=AssertionError):
            _, state = wb.snapshot(self.root, brief=True)
        self.assertEqual(wb.brief_report(state), {"root": str(self.root), "git": False})

    def test_linked_checkout_only_inherits_matching_rules(self):
        self.repo()
        linked = self.home / "secondary"
        self.git("worktree", "add", "-b", "topic", str(linked))
        target = install.install(self.home / "skills")
        mapping = target / "references" / "projects.local.md"
        mapping.write_text(
            "| Demo | `~/sample project` and its worktrees | `demo` | Owner review |\n"
            "| Other | `~/sample` | `secret` | Never shared |\n"
            "| 中文 | `~/elsewhere` or `~/secondary/sub` | `example` | Preserve |\n"
        )
        (linked / "sub").mkdir()
        def pickup():
            return self.run_cmd(sys.executable, target / "scripts/wb.py", "--root",
                                linked / "sub", "resume", "--brief")
        output = pickup()
        state = json.loads(output)
        self.assertEqual(state["scope"], "sub")
        self.assertEqual(state["worktrees"], 2)
        self.assertEqual(state["branch"], "topic")
        self.assertEqual(len(state["project_rows"]), 2)
        self.assertIn("Owner review", output)
        self.assertIn("中文", output)
        self.assertNotIn("Never shared", output)
        mapping.unlink()
        mapping.symlink_to(self.put("private.md", "| X | `~/secondary` | y | Hidden |"))
        self.assertNotIn("project_rows", json.loads(pickup()))

    def test_installs_and_upload_match_without_private_files(self):
        script = fixtures.BASE / "install.py"
        archive = self.home / "duet.zip"
        self.run_cmd(sys.executable, script, "--duet-zip", archive, "--dry-run")
        self.assertFalse(archive.exists())
        self.run_cmd(sys.executable, script, "--duet-zip", archive)
        self.run_cmd(sys.executable, script, "--duet-zip", archive, success=False)
        self.run_cmd(sys.executable, script, "--target", "agents")
        self.run_cmd(sys.executable, script)
        with ZipFile(archive) as bundle:
            self.assertIsNone(bundle.testzip())
            self.assertEqual(set(bundle.namelist()), {"workbench/" + name for name in install.FILES})
            for base in (".claude", ".agents"):
                parent = self.home / base / "skills"
                paths = {p.relative_to(parent).as_posix() for p in parent.rglob("*") if p.is_file()}
                self.assertEqual(paths, set(bundle.namelist()))
                for name in paths:
                    self.assertNotIn(".local.", name)
                    self.assertEqual(bundle.read(name), (parent / name).read_bytes())
        self.assertFalse((self.home / ".gemini").exists())

    def test_package_allowlist_and_redirection(self):
        source = self.home / "source"
        shutil.copytree(fixtures.SKILL, source, ignore=shutil.ignore_patterns("*.local.*", "__pycache__"))
        (source / "references/projects.local.md").write_text("private")
        (source / "scripts/debug.py").write_text("private")
        with mock.patch.object(install, "SOURCE", source):
            archive = install.package(self.home / "safe.zip")
            with ZipFile(archive) as bundle:
                self.assertFalse(any("local" in n or "debug" in n for n in bundle.namelist()))
            path = source / "scripts/wb.py"
            path.unlink()
            path.symlink_to(source / "scripts/debug.py")
            with self.assertRaises(ValueError):
                install.package(self.home / "bad.zip")
            self.assertFalse((self.home / "bad.zip").exists())

    def test_helpers_share_one_checkpoint(self):
        self.repo()
        a = install.install(self.home / "a")
        b = install.install(self.home / "b")
        self.save()
        self.put("next.py", "change")
        def pickup(target):
            return json.loads(self.run_cmd(sys.executable, target / "scripts/wb.py",
                                           "resume", "--brief"))["checkpoint"]
        self.assertEqual(pickup(a), pickup(b))
        self.assertEqual(pickup(b)["changed_watches"], ["next.py"])

    def test_portable_entry_budget(self):
        body = (fixtures.SKILL / "SKILL.md").read_text()
        self.assertLessEqual(len(body.encode()), 2200)
        self.assertNotIn("CLAUDE_SKILL_DIR", body)
        self.assertNotIn("$ARGUMENTS", body)
        self.assertIn("resume --brief", body)

    def test_noisy_command_keeps_error_tail_status_and_literal_args(self):
        code = ("import sys; print('z'*66000,flush=True); "
                "print('Error: line 73',file=sys.stderr,flush=True); "
                "print('z'*70000); print(sys.argv[1]); sys.exit(7)")
        p = subprocess.run([sys.executable, fixtures.SCRIPTS / "short.py", "--",
                            sys.executable, "-c", code, "$(touch never)"],
                           cwd=self.root, capture_output=True, text=True, timeout=15)
        self.assertEqual(p.returncode, 7)
        self.assertIn("Error: line 73", p.stdout)
        self.assertIn("$(touch never)", p.stdout)
        self.assertFalse((self.root / "never").exists())
        self.assertIn("[exit 7]", p.stdout)
        self.assertLess(len(p.stdout), 2000)

    def test_short_output_and_boundaries(self):
        for data in (b"", b"hello\n", b"failure\n" + b"x" * 1020):
            self.assertEqual(short.sample(io.BytesIO(data)), data)
        for n in (1024, 32764, 32767, 65535, 90000):
            data = b"*" * n + b"\nFATAL: syntax\n" + b"." * 4000 + b"done"
            output = short.sample(io.BytesIO(data))
            self.assertEqual(output.count(b"FATAL: syntax"), 1)
            self.assertTrue(output.endswith(b"done"))
            self.assertLess(len(output), 2000)
        result = self.run_cmd(sys.executable, fixtures.SCRIPTS / "short.py", "--",
                              sys.executable, "-c", "print('ok')")
        self.assertEqual(result, "ok\n[exit 0]")
