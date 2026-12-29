import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SKILL = BASE/".claude"/"skills"/"workbench"
SCRIPTS = SKILL/"scripts"
sys.path.insert(0,str(SCRIPTS))
import audit
import check
import wb


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home/"sample project"
        self.root.mkdir()

    def put(self,name,text):
        p = self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(text,encoding="utf8")
        return p

    def run_cmd(self,*cmd,success=True):
        p = subprocess.run(cmd,cwd=self.root,capture_output=True,text=True,timeout=15,
                           env={**os.environ,"HOME":str(self.home),"GIT_CONFIG_NOSYSTEM":"1"})
        self.assertEqual(p.returncode==0,success,p.stderr)
        return p.stdout.strip()

    def cli(self,*args,success=True):
        return self.run_cmd(sys.executable,SCRIPTS/"wb.py",*args,success=success)

    def git(self,*args):
        return self.run_cmd("git","-c","user.name=Fixture","-c","user.email=fixture@example.invalid",*args)

    def repo(self):
        self.git("init","-b","main")
        self.put("README.md","start")
        self.git("add","README.md")
        self.git("commit","-m","init")

    def save(self,version="new",success=True):
        return self.cli("save","--expect",version,"--watch","README.md","--watch","next.py",
                        "--goal","Tiny fix","--done","Patched","--proof","Not tested","--next","Check",
                        success=success)


class Workbench(Workspace):
    def test_no_git_or_execution(self):
        self.put("website/package.json",json.dumps({"scripts":{"build":"touch never"},"dependencies":{"three":"1"}}))
        self.put("demo.xcodeproj/project.pbxproj","")
        state = json.loads(self.cli("resume"))
        self.assertFalse(state["git"])
        self.assertIn("ios",state["surfaces"]["."]["signals"])
        self.assertIn("3d",state["surfaces"]["website"]["signals"])
        self.assertFalse((self.root/"never").exists())
        self.save(success=False)

    def test_unborn(self):
        self.git("init","-b","main")
        self.assertEqual(json.loads(self.cli("inspect"))["head"],"(unborn)")
        self.save()

    def test_checkpoint_and_drift(self):
        self.repo()
        version = json.loads(self.save())["saved"]
        self.assertEqual(self.git("status","--porcelain"),"")
        self.put("README.md","edit")
        self.put("next.py","")
        cp = json.loads(self.cli("resume"))["checkpoint"]
        self.assertFalse(cp["head_changed"])
        self.assertEqual(cp["changed_watches"],["README.md","next.py"])
        self.git("commit","-am","update")
        self.assertTrue(json.loads(self.cli("resume"))["checkpoint"]["head_changed"])
        self.save(success=False)
        self.save(version)
        self.save(version,success=False)

    def test_worktrees(self):
        self.repo()
        self.save()
        linked = self.home/"linked checkout"
        self.git("worktree","add","-b","topic",str(linked))
        s = json.loads(self.cli("--root",linked,"resume"))
        self.assertEqual(s["worktrees"],2)
        self.assertEqual(s["branch"],"topic")
        self.assertEqual(s["checkpoint"]["version"],"new")
        self.git("switch","-c","variant")
        self.assertEqual(json.loads(self.cli("resume"))["checkpoint"]["version"],"new")

    def test_secrets_and_links(self):
        self.repo()
        self.put(".env.local","not-a-real-credential")
        self.assertNotIn(".env.local",self.cli("inspect"))
        (self.root/"link").symlink_to(self.home)
        for f in [".env.local","nested/.env","link/config","../foo","/etc/hosts",".git/HEAD","cert.pem"]:
            with self.subTest(path=f),self.assertRaises(ValueError):
                wb.fingerprint(self.root,f)
        _,state = wb.snapshot(self.root)
        with self.assertRaises(ValueError):
            wb.write_note(self.root,state,{"goal":"password=example"},["README.md"],"new")

    def test_xcode_bundles_are_not_surfaces(self):
        self.put("App.xcodeproj/project.xcworkspace/contents.xcworkspacedata","")
        self.put("App.xcworkspace/contents.xcworkspacedata","")
        state = json.loads(self.cli("inspect"))
        self.assertEqual(list(state["surfaces"]),["."])

    def test_static_site(self):
        self.put("index.html","<!doctype html>")
        self.put("fr/index.html","<!doctype html>")
        state = json.loads(self.cli("inspect"))
        self.assertEqual(state["surfaces"],{".":{"signals":["web"]}})

    def test_guides_under_docs(self):
        self.put("README.md","start")
        self.put("docs/GAME_PLAN.md","plan")
        self.put("docs/FRONTEND_HANDOFF.md","handoff")
        self.put("docs/planet.md","unrelated")
        for i in range(6):
            self.put(f"docs/2026-01-0{i+1}-item-design.md","old")
            os.utime(self.root/f"docs/2026-01-0{i+1}-item-design.md",(1,1))
        guides = json.loads(self.cli("inspect"))["guides"]
        self.assertEqual(guides[0],"README.md")
        self.assertEqual(set(guides[1:3]),{"docs/GAME_PLAN.md","docs/FRONTEND_HANDOFF.md"})
        self.assertNotIn("docs/planet.md",guides)
        self.assertLessEqual(len(guides),6)

    def test_install(self):
        script = BASE/"install.py"
        dest = self.home/".claude"/"skills"/"workbench"
        self.run_cmd(sys.executable,script,"--dry-run")
        self.assertFalse(dest.exists())
        self.run_cmd(sys.executable,script)
        self.assertTrue((dest/"scripts"/"wb.py").is_file())
        self.assertEqual(list(dest.rglob("SKILL.md")),[dest/"SKILL.md"])
        self.run_cmd(sys.executable,script,success=False)
        self.assertEqual((dest/"SKILL.md").read_bytes(),(SKILL/"SKILL.md").read_bytes())

    def test_catalog(self):
        body = "---\nname: sample\ndescription: One item\n---\n"
        self.put("skills/sample/SKILL.md",body)
        self.put("skills/synced/account/sample/SKILL.md",body)
        self.put("settings.json",'{"enabledPlugins":{"demo@test":true}}')
        plugin = self.root/"plugins"/"cache"/"demo"
        self.put("plugins/installed_plugins.json",json.dumps({"plugins":{"demo@test":[{"installPath":str(plugin)}]}}))
        self.put("plugins/cache/demo/skills/sample/SKILL.md",body)
        self.put("plugins/cache/demo/examples/demo/SKILL.md",body)
        self.put("plugins/cache/old/skills/sample/SKILL.md",body)
        r = audit.catalog(self.root,[])
        self.assertEqual(r["counts"],{"personal":1,"synced skill":1,"enabled plugin":1,"extra plugin file":1})
        self.assertEqual(r["identical_groups"],1)
        self.assertEqual(len(r["repeated_names"]["sample"]),4)

    def test_session_privacy_dedup_and_dates(self):
        def event(i,d="2026-03-10"):
            return json.dumps(dict(uuid=i,timestamp=d,type="assistant",message=dict(content=[
                dict(type="tool_use",name="Read",id=i,input=dict(file_path="PRIVATE")),
                dict(type="text",text="PRIVATE")])))
        self.put("projects/confidential/s.jsonl","\n".join([event("1"),event("1"),event("2"),event("3","2024-01-01"),"{"]))
        r = audit.usage(self.root,"2026-03-01")
        self.assertEqual(r["totals"]["reads"],2)
        self.assertEqual(r["totals"]["repeated_ranges"],1)
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertNotIn("confidential",json.dumps(r))

    def test_locales(self):
        en = self.put("en.json",'{"nav":["Hi {user}"]}')
        fr = self.put("fr.json",'{"nav":["Salut {user}"]}')
        self.assertEqual(check.locales([en,fr])["matching_leaves"],1)
        for content in ['{"nav":[""]}','{"nav":["{name}"]}','{"alt":true}','{"nav":1,"nav":2}']:
            with self.subTest(content=content),self.assertRaises(ValueError):
                check.locales([en,self.put("fr.json",content)])

    def test_placeholder_order(self):
        en = self.put("en.json",'{"p":"%s paid %d"}')
        fr = self.put("fr.json",'{"p":"%d payé par %s"}')
        with self.assertRaises(ValueError):
            check.locales([en,fr])
        en.write_text('{"p":"%1$s paid %2$d, {tax}"}')
        fr.write_text('{"p":"{tax}, %2$d payé par %1$s"}')
        self.assertEqual(check.locales([en,fr])["files"],2)

    def test_dates(self):
        header = "train_start,train_end,test_start,test_end\n"
        row = "2021-01-01,2021-12-31,2022-01-03,2022-06-30\n"
        f = self.put("split.csv",header+row)
        self.assertEqual(check.folds(f,2)["folds"],1)
        with self.assertRaises(ValueError):
            check.folds(f,3)
        with self.assertRaises(ValueError):
            check.folds(self.put("split.csv",header+row+row),0)

    def test_engine_log(self):
        log = self.put("test.log","23 passed, 0 failed\nCOMPLETE")
        self.assertTrue(check.godot(log,"COMPLETE")["marker_seen"])
        for text in ["SCRIPT ERROR: bad\nCOMPLETE","1 failed\nCOMPLETE","Incomplete","ERROR: bad\nCOMPLETE"]:
            with self.subTest(text=text),self.assertRaises(ValueError):
                check.godot(self.put("test.log",text),"COMPLETE")

    def test_mesh_extents(self):
        file = self.put("sample.stl","solid test\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 2 3\nendsolid")
        self.assertEqual(check.stl(file,[4]*3,[1,2,3],0)["triangles"],1)
        file.write_bytes(b"x"*80+struct.pack("<I12fH",1,0,0,1,0,0,0,1,0,0,0,2,3,0))
        self.assertEqual(check.stl(file,[4]*3,None,0)["xyz_assuming_mm"],[1,2,3])
        with self.assertRaises(ValueError):
            check.stl(file,[2]*3,None,0)
        with self.assertRaises(ValueError):
            check.stl(file,[4]*3,[1,1,1],0.05)

    def test_single_skill_and_references(self):
        self.assertEqual(list(BASE.rglob("SKILL.md")),[SKILL/"SKILL.md"])
        text = (SKILL/"SKILL.md").read_text()
        self.assertLess(len(text.encode()),4096)
        for f in (SKILL/"references").glob("*.md"):
            self.assertIn("references/"+f.name,text)


if __name__=="__main__":
    unittest.main()
