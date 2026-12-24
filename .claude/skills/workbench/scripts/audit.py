#!/usr/bin/env python3
"""Local inventory and opt-in usage counters. No network, subprocess or report files."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def catalog(base, projects):
    """Inventory on-disk definitions. The runtime may suppress or namespace them."""
    rows = []
    visited = set()
    warnings = []

    def record(f, source, provider):
        if f in visited or not f.is_file():
            return
        visited.add(f)
        try:
            data = f.read_bytes()
        except OSError:
            warnings.append("unreadable definition in " + provider)
            return
        text = data.decode("utf-8-sig", "replace").replace("\r\n", "\n")
        header = re.match(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
        meta = header.group(1) if header else ""
        match = re.search(r"""(?m)^name:\s*['"]?([\w:-]+)""", meta)
        name = match.group(1) if match else f.parent.name
        rows.append(dict(source=source, provider=provider, name=name, size=len(data),
                         header=bool(header), description=bool(re.search(r"(?m)^description:\s*\S", meta)),
                         manual=bool(re.search(r"(?im)^disable-model-invocation:\s*true\b", meta)),
                         digest=hashlib.sha256(data).hexdigest()))

    for f in sorted((base/"skills").glob("*/SKILL.md")):
        record(f, "personal", "personal")
    for f in sorted((base/"skills"/"synced").glob("*/*/SKILL.md")):
        record(f, "synced skill", "synced")
    for root in projects:
        for f in sorted((root/".claude"/"skills").glob("*/SKILL.md")):
            record(f, "project", root.name)
    flags = {}
    for file in ("settings.json", "settings.local.json"):
        flags.update(read_json(base/file).get("enabledPlugins", {}))
    registry = read_json(base/"plugins"/"installed_plugins.json").get("plugins", {})
    sources = []
    for key, installs in registry.items():
        for entry in installs:
            if not entry.get("installPath"):
                warnings.append("missing install path for " + key)
                continue
            root = Path(entry["installPath"])
            if not root.is_dir():
                warnings.append("unavailable plugin " + key)
                continue
            label = "enabled plugin" if flags.get(key) else "other installed plugin"
            sources.append((root, label, key.split("@")[0]))
    for root in sorted((base/"plugins"/"synced").glob("*/*")):
        if root.is_dir():
            manifest = read_json(root/".claude-plugin"/"plugin.json")
            sources.append((root, "synced plugin", manifest.get("name", "unlabelled")))
    for root, label, provider in sources:
        manifest = read_json(root/".claude-plugin"/"plugin.json")
        paths = manifest.get("skills", [])
        if isinstance(paths, str):
            paths = [paths]
        search = [root/"skills"]
        for item in paths if isinstance(paths, list) else []:
            if not isinstance(item, str):
                continue
            directory = (root/item).resolve()
            if not directory.is_relative_to(root.resolve()):
                continue
            search.append(directory)
        for f in sorted(root.rglob("SKILL.md")):
            if any(f.parent == d or f.parent.parent == d for d in search):
                record(f, label, provider)
            else:
                record(f, "extra plugin file", provider)
    same_name = defaultdict(list)
    same_body = defaultdict(list)
    for row in rows:
        same_name[row["name"]].append(row["provider"])
        same_body[row["digest"]].append(row["provider"])
    return dict(counts=dict(Counter(x["source"] for x in rows)),
                providers=dict(Counter(x[1] for x in sources)),
                repeated_names={k:v for k,v in same_name.items() if len(v)>1},
                identical_groups=sum(len(v)>1 for v in same_body.values()),
                warnings=warnings, definitions=rows)


def usage(base, since):
    """Count top-level session events. Never return prompts, file paths, inputs or tool outputs."""
    by_project = {}
    skills = Counter()
    seen_events = set()
    broken = 0
    for path in sorted((base/"projects").glob("*/*.jsonl")):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        reads, calls = set(), set()
        counts = Counter()
        tools = Counter()
        try:
            stream = path.open("rb")
        except OSError:
            broken += 1
            continue
        with stream:
            for raw in stream:
                if not any(x in raw for x in (b'"assistant"', b'"tool_result"', b'compact_boundary')):
                    continue
                try:
                    obj = json.loads(raw)
                except (ValueError, UnicodeError):
                    broken += 1
                    continue
                if not isinstance(obj, dict) or (obj.get("timestamp") or "")[:10] < since:
                    continue
                uid = obj.get("uuid")
                if uid:
                    if uid in seen_events:
                        continue
                    seen_events.add(uid)
                if obj.get("type") == "system" and obj.get("subtype") == "compact_boundary":
                    counts["compactions"] += 1
                content = (obj.get("message") or {}).get("content")
                if not isinstance(content, list):
                    continue
                for part in content:
                    if not isinstance(part, dict):
                        continue
                    if obj.get("type") == "user" and part.get("type")=="tool_result" and part.get("is_error"):
                        counts["error_results"] += 1
                    if part.get("type")!="tool_use" or obj.get("type")!="assistant":
                        continue
                    identity = part.get("id")
                    if identity and identity in calls:
                        continue
                    calls.add(identity)
                    name = part.get("name", "?")
                    tools[name if name in ("Bash","Read","Edit","Write","Skill","Grep","Glob","Agent") else "other"] += 1
                    counts["calls"] += 1
                    args = part.get("input") or {}
                    if not isinstance(args, dict):
                        continue
                    if name == "Read" and args.get("file_path"):
                        sig = tuple(str(args.get(k)) for k in ("file_path","offset","limit"))
                        counts["reads"] += 1
                        if sig in reads:
                            counts["repeated_ranges"] += 1
                        reads.add(sig)
                    if name == "Skill" and re.fullmatch(r"[\w:.-]{1,100}", str(args.get("skill") or "")):
                        skills[args["skill"]] += 1
        if counts:
            key = path.parent.name
            if key not in by_project:
                by_project[key] = (Counter(), Counter())
            counts["logs"] += 1
            by_project[key][0].update(counts)
            by_project[key][1].update(tools)
    total = Counter()
    for c, _ in by_project.values():
        total.update(c)
    return dict(since_utc=since, totals=dict(total), skills=dict(skills.most_common()),
                skipped=broken, projects=[dict(id=i, **stats, tools=dict(tools))
                      for i,(stats,tools) in enumerate(by_project.values(), 1)])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", default=Path.home()/".claude", type=Path)
    p.add_argument("--project", action="append", type=Path, default=[])
    p.add_argument("--usage-since", type=date.fromisoformat, help="Opt in to session analysis from YYYY-MM-DD UTC")
    p.add_argument("--details", action="store_true", help="Include provider and definition names and per-project totals")
    args = p.parse_args()
    report = catalog(args.base, [root.resolve() for root in args.project])
    if not args.details:
        report.pop("definitions")
        report["repeated_names"] = len(report["repeated_names"])
    if args.usage_since:
        stats = usage(args.base, args.usage_since.isoformat())
        if not args.details:
            stats.pop("projects")
            stats["skills"] = dict(list(stats["skills"].items())[:10])
        report["usage"] = stats
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
