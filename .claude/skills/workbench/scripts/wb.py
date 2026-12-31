#!/usr/bin/env python3
"""Inspect one workspace, save a short local checkpoint, or compare it with current files."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PRIVATE = re.compile(r"(?i)(^|/)(\.env[^/]*|\.git|\.ssh|\.aws|\.npmrc|credentials[^/]*|secrets?[^/]*|[^/]+\.(key|pem|p12|pfx|jks|mobileprovision))(/|$)")
DOCS = ("CLAUDE.md","AGENTS.md","HANDOFF.md","ROADMAP.md","DESIGN.md","README.md","LOCK.md")
PLANS = re.compile(r"(^|[^a-z])(handoff|roadmap|design|plan|lock)([^a-z]|$)",re.I)
SKIP = {".git",".claude",".venv","node_modules","build","dist","target","vendor","Pods","Library","DerivedData","__pycache__"}
SIGNALS = {"project.godot":"game","pyproject.toml":"python","uv.lock":"uv","Package.swift":"ios",
           "wrangler.toml":"cloudflare","wrangler.jsonc":"cloudflare","wrangler.json":"cloudflare",
           "vercel.json":"vercel","supabase":"supabase","firebase.json":"firebase",
           "capacitor.config.ts":"hybrid","capacitor.config.json":"hybrid","package.json":"web","index.html":"web",
           "remotion.config.ts":"media","CMakeLists.txt":"native","Gemfile":"ruby","Cargo.toml":"rust"}


def git(root, *args, required=False):
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run(["git","--no-optional-locks","-c","core.fsmonitor=false","-C",str(root),*args],
                           stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=12,env=env)
    except FileNotFoundError:
        if not required:
            return ""
        raise
    if p.returncode and required:
        raise ValueError("git " + args[0] + " failed. Verify the checkout and permissions.")
    return p.stdout.decode("utf-8","replace").rstrip("\n") if not p.returncode else ""


def guides(root):
    """Root guides first, then the newest plans and handoffs directly under docs/."""
    found = [n for n in DOCS if (root/n).is_file() and not (root/n).is_symlink()]
    docs = root/"docs"
    if docs.is_dir() and not docs.is_symlink():
        plans = [f for f in docs.glob("*.md") if PLANS.search(f.stem) and f.is_file() and not f.is_symlink()]
        plans.sort(key=lambda f:(-f.stat().st_mtime,f.name))
        found += ["docs/"+f.name for f in plans[:5]]
    return found


def surface(path):
    names = {f.name for f in path.iterdir() if not f.is_symlink()}
    tags = {v for k,v in SIGNALS.items() if k in names}
    if any(k.endswith((".xcodeproj",".xcworkspace")) for k in names):
        tags.add("ios")
    if any(k.lower().endswith((".fcstd",".scad",".step",".stl",".3mf")) for k in names):
        tags.add("cad")
    if any(k.lower().endswith((".blend",".glb",".gltf")) for k in names):
        tags.add("3d")
    summary = {}
    if "package.json" in names:
        path_pkg = path/"package.json"
        if path_pkg.is_file() and path_pkg.stat().st_size < 1024*1024:
            try:
                pkg = json.loads(path_pkg.read_text(encoding="utf-8"))
                deps = set(pkg.get("dependencies",{})) | set(pkg.get("devDependencies",{}))
                if "three" in deps or "@react-three/fiber" in deps:
                    tags.add("3d")
                if "@capacitor/core" in deps:
                    tags.add("hybrid")
                if "remotion" in deps:
                    tags.add("media")
                summary["scripts"] = sorted(k[:48] for k in pkg.get("scripts",{})
                                 if re.search("build|lint|check|test|preview|dev|prepare|type", k))[:12]
            except (ValueError,AttributeError,TypeError):
                summary["warning"] = "package.json could not be parsed"
    if tags:
        summary["signals"] = sorted(tags)
    return summary


def checkout_status(root):
    """Read branch and path metadata together. Preserve spaces and newlines in names."""
    status = git(root, "status", "--porcelain=v2", "--branch", "--no-ahead-behind",
                 "-z", "--no-renames", "--untracked-files=normal", required=True)
    headers = {}
    changes = []
    count = staged = conflicts = 0
    for record in status.split("\0"):
        if not record:
            continue
        if record.startswith("# "):
            name, _, value = record[2:].partition(" ")
            headers[name] = value
            continue
        count += 1
        if record.startswith("? "):
            xy, path = "??", record[2:]
        elif record.startswith(("1 ", "u ")):
            unmerged = record.startswith("u ")
            fields = record.split(" ", 10 if unmerged else 8)
            xy, path = fields[1].replace(".", " "), fields[-1]
            conflicts += unmerged
            staged += not unmerged and xy[0] != " "
        else:
            raise ValueError("Unrecognized Git status record")
        if len(changes) < 8 and not PRIVATE.search(path):
            changes.append(f"{xy} {path}"[:135])
    head = headers["branch.oid"]
    return dict(branch=headers["branch.head"], head="(unborn)" if head == "(initial)" else head,
                upstream=headers.get("branch.upstream"), staged=staged, conflicts=conflicts,
                changed_entries=count, changes=changes)


def snapshot(start, brief=False, *, save_only=False):
    if not start.is_dir():
        raise ValueError("Select a workspace directory")
    top = git(start,"rev-parse","--show-toplevel")
    root = Path(top).resolve() if top else start
    locations = [start]
    out = dict(root=str(root), scope=str(start.relative_to(root)), git=bool(top))
    if top:
        out.update(checkout_status(root))
    if save_only:
        return root, out
    if top:
        wt = git(root,"worktree","list","--porcelain","-z",required=True)
        # The first worktree is the primary checkout. Include its project rules
        # even when the linked checkout lives outside that directory.
        if brief and wt.startswith("worktree "):
            locations.append(Path(wt.split("\0", 1)[0][9:]))
        refs = [s[18:][:90] for s in wt.split("\0") if s.startswith("branch refs/heads/")]
        out.update(worktrees=sum(x.startswith("worktree ") for x in wt.split("\0")), branches=refs[:8])
    out["guides"] = guides(root)
    if brief:
        rules = project_rows(Path(__file__).resolve().parents[1]/"references"/"projects.local.md", locations)
        if rules:
            out["project_rows"] = rules
        return root, out
    out["index_present"] = (root/".codegraph").is_dir()
    out["surfaces"] = {}
    children = sorted((x for x in root.iterdir() if not x.name.startswith(".") and x.name not in SKIP
                       and x.suffix not in (".xcodeproj",".xcworkspace") and not x.is_symlink() and x.is_dir()),key=lambda x:x.name)
    candidates = [start,root,*children[:48]]
    for d in dict.fromkeys(candidates):
        if d!=root and (d/".git").exists():
            continue
        tags = surface(d)
        if d!=root and tags=={"signals":["web"]} and "web" in out["surfaces"].get(".",{}).get("signals",[]):
            continue
        if tags:
            out["surfaces"][str(d.relative_to(root))[:120]] = tags
        if len(out["surfaces"]) >= 8:
            break
    if len(children)>48 or len(out["surfaces"])>=8:
        out["partial_scan"] = True
    return root, out


def project_rows(path, locations):
    """Select local map rows by backtick-quoted folder, without opening those folders."""
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
        return []
    if path.stat().st_size > 128 * 1024:
        raise ValueError("Project map too large. Check relevant rules manually.")
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = line.strip().strip("|").split("|")
        if len(cells) != 4:
            continue
        for name in re.findall(r"`((?:~/|/)[^`]+)`", cells[1]):
            folder = Path(name).expanduser()
            if any(location.is_relative_to(folder) for location in locations):
                rows.append(line.strip())
                break
    return rows


def brief_report(state, known=None):
    """Keep identity, risk counts and the complete checkpoint delta, omit discovery detail."""
    report = {"root": state["root"], "git": state["git"]}
    if state["scope"] != ".":
        report["scope"] = state["scope"]
    if state["git"]:
        for key in ("branch", "head", "changed_entries", "staged", "conflicts"):
            report[key] = state[key]
        if state["worktrees"] > 1:
            report["worktrees"] = state["worktrees"]
        if state["changes"]:
            report["sample"] = state["changes"][:3]
        cp = state["checkpoint"]
        report["checkpoint"] = {k:v for k,v in cp.items() if k != "watched"}
        if (known == cp["version"] and "previous_note" in cp
                and not cp["head_changed"] and not cp["changed_watches"]):
            report["checkpoint"] = {"version": known, "head_changed": False, "changed_watches": []}
    for key in ("guides", "project_rows"):
        if state.get(key):
            report[key] = state[key]
    return report


def checkpoint(root, state):
    if not state["git"]:
        raise ValueError("Local checkpoints require Git. Use the project's existing handoff format here.")
    key = state["branch"] if state["branch"]!="(detached)" else state["head"]
    directory = Path(git(root,"rev-parse","--absolute-git-dir",required=True))/"workbench"
    if directory.is_symlink():
        raise ValueError("Refusing redirected checkpoint directory")
    target = directory/(hashlib.sha256(key.encode()).hexdigest()[:24]+".json")
    if target.is_symlink():
        raise ValueError("Refusing redirected checkpoint")
    return target


def fingerprint(root, name):
    item = Path(name)
    if item.is_absolute() or ".." in item.parts or PRIVATE.search(item.as_posix()):
        raise ValueError("Only use non-sensitive project-relative file paths")
    path = root/item
    if not path.resolve().is_relative_to(root) or any(p.is_symlink() for p in [path,*path.parents] if p.is_relative_to(root)):
        raise ValueError("Watch regular files inside this checkout only")
    if not path.exists():
        return "absent"
    if not path.is_file() or path.stat().st_size>16*1024**2:
        raise ValueError("Choose regular source files of at most 16 MiB")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_note(note):
    if not isinstance(note, dict) or set(note) != {"goal", "done", "proof", "next"}:
        raise ValueError("Expected goal, done, proof and next fields")
    if any(not isinstance(v,str) or not v.strip() or len(v)>360 or v.splitlines() != [v] for v in note.values()):
        raise ValueError("Use single-line fields of 1–360 characters")
    if any(re.search(r"(?i)\b(?:password|api[_-]?key|secret|token)\s*[:=]|gh[pousr]_|sk-[a-z0-9]{18}|BEGIN .*PRIVATE KEY",v) for v in note.values()):
        raise ValueError("Remove credentials from the note")


def write_note(root, state, note, watch, expected):
    path = checkpoint(root, state)
    if len(watch)>12 or not watch:
        raise ValueError("Watch 1–12 relevant files")
    validate_note(note)
    record = dict(when=datetime.now(timezone.utc).isoformat(timespec="seconds"),head=state["head"],
                  branch=state["branch"], note=note, watch={n:fingerprint(root,n) for n in watch})
    data = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
    if len(data) > 48000:
        raise ValueError("Checkpoint too large")
    path.parent.mkdir(mode=0o700,exist_ok=True)
    lock = path.with_suffix(".lock")
    with lock.open("x"):
        try:
            current = version(path.read_bytes()) if path.exists() else "new"
            if expected!=current:
                raise ValueError("Checkpoint changed. Resume first and reconcile the other session's note.")
            stream = tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False)
            try:
                with stream:
                    stream.write(data)
                os.replace(stream.name, path)
            finally:
                Path(stream.name).unlink(missing_ok=True)
        finally:
            lock.unlink()
    return version(data)


def version(data):
    return hashlib.sha256(data).hexdigest()[:16]


def resume(root, state):
    if not state["git"]:
        return {"available":False}
    path = checkpoint(root,state)
    if not path.exists():
        return {"version":"new"}
    if not path.is_file() or path.stat().st_size>48000:
        raise ValueError("Unexpected checkpoint size")
    data = path.read_bytes()
    item = json.loads(data)
    if (not isinstance(item, dict) or item.get("branch") != state["branch"]
            or not isinstance(item.get("watch"), dict) or not 1 <= len(item["watch"]) <= 12):
        raise ValueError("Unexpected checkpoint format")
    validate_note(item.get("note"))
    changed = [k for k,v in item["watch"].items() if fingerprint(root,k)!=v]
    return dict(version=version(data), when=item["when"], head_changed=state["head"]!=item["head"],
                changed_watches=changed, watched=list(item["watch"]), previous_note=item["note"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path, default=Path.cwd())
    sub = p.add_subparsers(required=True,dest="action")
    sub.add_parser("inspect")
    pickup = sub.add_parser("resume")
    pickup.add_argument("--brief", action="store_true",
                        help="Skip package discovery. Include matching private map rows and checkpoint drift.")
    pickup.add_argument("--known", help="With --brief, omit a known note while HEAD and watches still match")
    s = sub.add_parser("save")
    for field in ("goal","done","proof","next"):
        s.add_argument("--"+field, required=True)
    s.add_argument("--watch",action="append",required=True)
    s.add_argument("--expect",required=True,help="Version returned by resume, or new")
    args = p.parse_args()
    brief = args.action == "resume" and args.brief
    if getattr(args, "known", None) and not brief:
        p.error("--known requires --brief")
    root,state = snapshot(args.root.resolve(), brief=brief, save_only=args.action=="save")
    if args.action=="save":
        note = {k:vars(args)[k] for k in ("goal","done","proof","next")}
        state = {"saved":write_note(root,state,note,args.watch,args.expect)}
    elif args.action=="resume":
        state["checkpoint"] = resume(root,state)
    if brief:
        print(json.dumps(brief_report(state,args.known),ensure_ascii=False,separators=(",", ":")))
    else:
        print(json.dumps(state,ensure_ascii=False,indent=2))


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as e:
        sys.exit("Workbench: "+str(e))
