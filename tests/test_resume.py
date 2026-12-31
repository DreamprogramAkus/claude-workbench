import io
import json
import os
import subprocess
import sys
from unittest import mock
from zipfile import ZipFile

import test_workbench as fixtures
import short
import wb


class Resume(fixtures.Workspace):
    def test_known_note_returns_after_drift_or_new_writer(self):
        self.repo()
        version = json.loads(self.save())["saved"]

        def pickup():
            return json.loads(self.cli("resume", "--brief", "--known", version))["checkpoint"]

        self.assertEqual(pickup(), {"version": version, "changed_watches": [], "head_changed": False})
        self.put("next.py", "new")
        changed = pickup()
        self.assertIn("previous_note", changed)
        self.assertEqual(changed["changed_watches"], ["next.py"])
        (self.root / "next.py").unlink()
        self.git("commit", "--allow-empty", "-m", "unrelated change")
        self.assertTrue(pickup()["head_changed"])
        self.save(version)
        self.assertIn("previous_note", pickup())
        self.cli("resume", "--known", version, success=False)

    def test_brief_git_process_budget_and_detached_head(self):
        self.repo()
        self.git("checkout", "--detach")
        self.save()
        with mock.patch.object(wb, "git", wraps=wb.git) as git:
            root, state = wb.snapshot(self.root, brief=True)
            note = wb.resume(root, state)
        self.assertLessEqual(git.call_count, 4)
        self.assertEqual(state["branch"], "(detached)")
        self.assertEqual(note["previous_note"]["goal"], "Tiny fix")
        self.assertFalse(note["head_changed"])
        self.git("switch", "main")
        self.assertEqual(json.loads(self.cli("resume"))["checkpoint"]["version"], "new")

    def test_save_skips_guide_worktree_and_package_discovery(self):
        self.repo()
        with mock.patch.object(wb, "git", wraps=wb.git) as git, \
                mock.patch.object(wb, "guides", side_effect=AssertionError), \
                mock.patch.object(wb, "surface", side_effect=AssertionError):
            root, state = wb.snapshot(self.root, save_only=True)
            note = dict(goal="Export", done="Headers", proof="Passing", next="Review")
            version = wb.write_note(root, state, note, ["README.md"], "new")
        self.assertLessEqual(git.call_count, 3)
        self.assertEqual(wb.resume(root, state)["version"], version)

    def test_tracked_untracked_and_upstream(self):
        self.repo()
        self.git("branch", "base")
        self.git("branch", "--set-upstream-to=base", "main")
        name = "name with spaces\nand newline.md"
        self.put(name, "A")
        self.git("add", name)
        self.put(name, "B")
        self.put("other file", "")
        self.put(".env.production", "hidden")
        self.git("add", ".env.production")
        s = wb.checkout_status(self.root)
        self.assertEqual(s["upstream"], "base")
        self.assertEqual(s["staged"], 2)
        self.assertEqual(s["changed_entries"], 3)
        self.assertCountEqual(s["changes"], ["AM " + name, "?? other file"])

    def test_conflict_is_distinct_from_staged(self):
        self.repo()
        self.git("switch", "-c", "proposal")
        self.put("README.md", "left")
        self.git("commit", "-am", "left")
        self.git("switch", "main")
        self.put("README.md", "right")
        self.git("commit", "-am", "right")
        self.run_cmd("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                     "merge", "proposal", success=False)
        s = json.loads(self.cli("resume", "--brief"))
        self.assertEqual(s["conflicts"], 1)
        self.assertEqual(s["staged"], 0)
        self.assertEqual(s["sample"], ["UU README.md"])

    def test_failed_replace_preserves_note_and_cleans_tempfile(self):
        self.repo()
        version = json.loads(self.save())["saved"]
        root, state = wb.snapshot(self.root, brief=True)
        target = wb.checkpoint(root, state)
        existing = wb.resume(root, state)
        with mock.patch.object(wb.os, "replace", side_effect=OSError("test failure")):
            with self.assertRaises(OSError):
                wb.write_note(root, state, existing["previous_note"], ["next.py"], version)
        self.assertEqual(list(target.parent.iterdir()), [target])
        self.assertEqual(wb.resume(root, state), existing)

    def test_invalid_saved_data_never_echoed(self):
        self.repo()
        self.save()
        root, state = wb.snapshot(self.root, brief=True)
        target = wb.checkpoint(root, state)
        record = json.loads(target.read_bytes())
        record["note"]["proof"] = "password=example"
        target.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, "credentials"):
            wb.resume(root, state)
        for invalid in ([], "oops", {}):
            record["watch"] = invalid
            target.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "format"):
                wb.resume(root, state)


class Output(fixtures.Workspace):
    def run_short(self, *args):
        return subprocess.run([sys.executable, fixtures.SCRIPTS / "short.py", *args],
                              cwd=self.root, capture_output=True, timeout=15)

    def test_real_diagnostic_after_zero_counts(self):
        line = b"0 failed, errors: 0, no failures, 0 ERRORS, failed=0\n"
        data = line * 2000 + b"Fatal: actual problem\n" + b"." * 4000
        out = short.sample(io.BytesIO(data))
        self.assertIn(b"Fatal: actual problem", out)
        self.assertLess(len(out), 2000)
        for text in (b"10 failed", b"failure: 1", b"fatal", b"ERROR: missing file"):
            self.assertTrue(short.first_failure(text))

    def test_short_success_and_zero_exit_diagnostic(self):
        cmd = "print('passing test\\n'*500);print('420 passed, 0 failed')"
        result = self.run_short("--", sys.executable, "-c", cmd)
        self.assertEqual(result.returncode, 0)
        self.assertLess(len(result.stdout), 320)
        self.assertIn(b"420 passed, 0 failed", result.stdout)
        result = self.run_short("--", sys.executable, "-c", "print('ERROR: broken');" + cmd)
        self.assertIn(b"ERROR: broken", result.stdout)
        self.assertIn(b"[exit 0]", result.stdout)

    def test_full_log_from_one_run_and_collision_protection(self):
        log = self.home / "check output.log"
        cmd = ("from pathlib import Path; import os; Path('ran').touch(exist_ok=False);"
               "os.write(1, b'begin\\xff' + b'.'*100000); os.write(2, b'end'); raise SystemExit(9)")
        result = self.run_short("--log", log, "--", sys.executable, "-c", cmd)
        self.assertEqual(result.returncode, 9)
        self.assertLess(len(result.stdout), 1200)
        self.assertEqual(log.read_bytes(), b"begin\xff" + b"." * 100000 + b"end")
        if os.name == "posix":
            self.assertEqual(log.stat().st_mode & 0o077, 0)
        link = self.home / "redirect"
        link.symlink_to(log)
        for dest in (log, link):
            duplicate = self.run_short("--log", dest, "--", sys.executable, "-c",
                                       "from pathlib import Path; Path('again').touch()")
            self.assertEqual(duplicate.returncode, 2)
            self.assertFalse((self.root / "again").exists())
            self.assertEqual(log.stat().st_size, 100009)

    def test_duet_archive_has_stable_bytes(self):
        first, second = self.home / "a.zip", self.home / "b.zip"
        for archive in (first, second):
            self.run_cmd(sys.executable, fixtures.BASE / "install.py", "--duet-zip", archive)
        with ZipFile(first) as z:
            self.assertTrue(all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist()))
        self.assertEqual(first.read_bytes(), second.read_bytes())
