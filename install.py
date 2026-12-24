#!/usr/bin/env python3
"""Copy one local skill, without altering settings or replacing existing files."""
import argparse
from pathlib import Path
import shutil
import sys

SOURCE = Path(__file__).resolve().parent/".claude"/"skills"/"workbench"


def install(parent, dry_run=False):
    target = parent/"workbench"
    files = [SOURCE/"SKILL.md", *sorted((SOURCE/"scripts").glob("*.py")),
             *sorted((SOURCE/"references").glob("*.md"))]
    if target.exists() or target.is_symlink():
        raise ValueError("Already exists. Inspect your existing skill before updating: "+str(target))
    if len(files)<4 or not all(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(SOURCE) for p in files):
        raise ValueError("Incomplete or redirected skill source")
    if not dry_run:
        target.mkdir(parents=True,exist_ok=False)
        try:
            for f in files:
                dest = target/f.relative_to(SOURCE)
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(f,dest)
        except BaseException:
            shutil.rmtree(target)
            raise
    return target


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skills-dir", type=Path, default=Path.home()/".claude"/"skills")
    p.add_argument("--dry-run",action="store_true")
    args = p.parse_args()
    try:
        dest = install(args.skills_dir.expanduser(), args.dry_run)
    except (ValueError,OSError) as exc:
        sys.exit(str(exc))
    print(("Would install to " if args.dry_run else "Installed /workbench at ")+str(dest))
