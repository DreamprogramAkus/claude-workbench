#!/usr/bin/env python3
"""Small, offline artifact checks. A failure prints a bounded diagnostic and exits 1."""
import argparse
import csv
import json
import math
import re
import struct
import sys
from collections import Counter
from datetime import date
from pathlib import Path


def distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key[:80])
        result[key] = value
    return result


def flatten(value, path=()):
    if isinstance(value, dict) and value:
        for key, child in value.items():
            yield from flatten(child, path+(key,))
    elif isinstance(value, list) and value:
        for i, child in enumerate(value):
            yield from flatten(child, path+(i,))
    else:
        yield path,value


PLACEHOLDER = re.compile(r"\{\{\s*[\w.-]+\s*\}\}|\{[\w.-]+\}|%(?:\d+\$)?[@difs]")


def locales(files):
    if len(files)<2:
        raise ValueError("Supply the source JSON and at least one translation")
    def load(path):
        obj = json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=distinct)
        if not isinstance(obj,dict) or not obj:
            raise ValueError("Expected a nonempty JSON object")
        return dict(flatten(obj))
    def fields(s):
        tokens = PLACEHOLDER.findall(s.replace("%%", ""))
        ordered = [x for x in tokens if x.startswith("%") and "$" not in x]
        named = Counter(x.replace(" ","") for x in tokens if x not in ordered)
        return ordered, named
    src = load(files[0])
    issues = []
    for file in files:
        values = src if file==files[0] else load(file)
        for k in sorted(src.keys() | values.keys(),key=str):
            fault = None
            if k not in values:
                fault = "missing"
            elif k not in src:
                fault = "extra"
            elif type(values[k]) is not type(src[k]):
                fault = "type mismatch"
            elif isinstance(values[k],str):
                if not values[k].strip():
                    fault = "empty"
                elif fields(src[k])!=fields(values[k]):
                    fault = "placeholder mismatch"
            if fault:
                issues.append(f"{file.name} {fault} {str(k)[:100]}")
    if issues:
        raise ValueError(f"{len(issues)} findings\n"+"\n".join(issues[:10]))
    return {"files":len(files),"matching_leaves":len(src)}


def folds(path, gap):
    if gap<0:
        raise ValueError("Use a nonnegative gap in calendar days")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        required = ["train_start","train_end","test_start","test_end"]
        if not all((rows.fieldnames or []).count(x)==1 for x in required):
            raise ValueError("Required date columns: "+", ".join(required))
        end = None
        n = 0
        for n,row in enumerate(rows,1):
            a,b,c,d = [date.fromisoformat(row[k]) for k in required]
            if not a<=b<c<=d or (c-b).days<=gap:
                raise ValueError(f"Fold {n}: reversed dates, overlap or insufficient gap")
            if end is not None and c<=end:
                raise ValueError(f"Fold {n}: overlapping or unordered test periods")
            end = d
    if not n:
        raise ValueError("No folds")
    return {"folds":n,"required_clear_days":gap,"last_test_end":end.isoformat()}


def godot(path, marker):
    if not marker.strip():
        raise ValueError("Provide the exact suite completion text")
    bad = re.compile(r"(?:^|\s)(?:SCRIPT ERROR:|ERROR:|FATAL:|FAIL(?:ED)?\b|[1-9]\d* (?:failures?|failed)\b|parse error:)",re.I)
    hits = []
    found = False
    with path.open(encoding="utf-8",errors="replace") as f:
        for i,line in enumerate(f,1):
            line = re.sub(r"\x1b\[[0-9;]*m","",line)
            found |= marker in line
            if bad.search(re.sub(r"\b0 (?:failures?|failed)\b","",line,flags=re.I)) and len(hits)<6:
                hits.append(i)
    if hits:
        raise ValueError(f"Possible engine/test errors on lines {hits}. Inspect the original log.")
    if not found:
        raise ValueError("Completion marker missing")
    return {"marker_seen":True,"flagged_lines":0}


def vertices(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        header = f.read(84)
        if len(header)==84:
            n = struct.unpack_from("<I",header,80)[0]
            if size==84+n*50:
                for _ in range(n):
                    points = struct.unpack("<12fH",f.read(50))
                    for start in (3,6,9):
                        yield points[start:start+3]
                return
        if not header.lstrip().lower().startswith(b"solid"):
            raise ValueError("Unrecognized or truncated STL")
        f.seek(0)
        for line in f:
            parts = line.strip().split()
            if parts and parts[0].lower()==b"vertex":
                if len(parts)!=4:
                    raise ValueError("Malformed ASCII vertex")
                yield tuple(map(float,parts[1:]))


def stl(path, limit, expect, tol):
    if not all(math.isfinite(x) and x>0 for x in [*limit,*(expect or [])]) or not math.isfinite(tol) or tol<0:
        raise ValueError("Use positive dimensions and a nonnegative tolerance")
    lo,hi = [math.inf]*3,[-math.inf]*3
    n = 0
    for n,v in enumerate(vertices(path),1):
        for axis,x in enumerate(v):
            if not math.isfinite(x):
                raise ValueError("Non-finite coordinate")
            lo[axis] = min(lo[axis],x)
            hi[axis] = max(hi[axis],x)
    if not n or n%3:
        raise ValueError("Expected complete triangles")
    dims = [b-a for a,b in zip(lo,hi)]
    if any(d<=0 or d>max_d for d,max_d in zip(dims,limit)):
        raise ValueError(f"Zero thickness or exceeds build volume in this orientation: {dims}")
    if expect and any(abs(a-b)>tol+1e-9 for a,b in zip(dims,expect)):
        raise ValueError(f"Outside expected dimensions: {dims}")
    return {"triangles":n//3,"xyz_assuming_mm":[round(x,5) for x in dims]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="kind",required=True)
    sub.add_parser("locales").add_argument("files",type=Path,nargs="+")
    f = sub.add_parser("folds")
    f.add_argument("file",type=Path)
    f.add_argument("--gap",type=int,default=0)
    g = sub.add_parser("godot")
    g.add_argument("file",type=Path)
    g.add_argument("--marker",required=True)
    s = sub.add_parser("stl")
    s.add_argument("file",type=Path)
    s.add_argument("--limit",type=float,nargs=3,required=True)
    s.add_argument("--expect",type=float,nargs=3)
    s.add_argument("--tol",type=float,default=0.1)
    a = p.parse_args()
    actions = {"locales":lambda:locales(a.files),"folds":lambda:folds(a.file,a.gap),
               "stl":lambda:stl(a.file,a.limit,a.expect,a.tol),"godot":lambda:godot(a.file,a.marker)}
    print(json.dumps(actions[a.kind]()))


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,csv.Error,struct.error) as exc:
        sys.exit(str(exc)[:1400])
