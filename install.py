#!/usr/bin/env python3
"""Install Workbench locally or build the upload for Claude Duet."""
import argparse
from pathlib import Path
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parent / ".claude" / "skills" / "workbench"
TARGETS = {"claude": ".claude", "agents": ".agents"}
# Explicit allowlist for both destinations. Never package personal maps or scratch files.
GUIDES = ("audit", "continuity", "fabrication", "games", "math", "media",
          "mobile", "release", "research", "services", "web")
SCRIPTS = ("audit", "check", "short", "wb")
FILES = ("SKILL.md", *(f"references/{name}.md" for name in GUIDES),
         *(f"scripts/{name}.py" for name in SCRIPTS))


def validate(target):
    if target.exists() or target.is_symlink():
        raise ValueError(f"Already exists. Preserve your previous copy before updating: {target}")
    for name in FILES:
        path = SOURCE / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or redirected skill source: {name}")


def install(parent, dry_run=False):
    target = parent / "workbench"
    validate(target)
    if not dry_run:
        target.mkdir(parents=True, exist_ok=False)
        try:
            for name in FILES:
                dest = target / name
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(SOURCE / name, dest)
        except BaseException:
            shutil.rmtree(target)
            raise
    return target


def package(path, dry_run=False):
    if path.suffix.lower() != ".zip":
        raise ValueError("Choose a .zip filename for the Duet upload")
    validate(path)
    if not dry_run:
        with path.open("xb") as stream:
            try:
                with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
                    for name in FILES:
                        # Use constant timestamps and permissions, independent of the build host.
                        entry = ZipInfo("workbench/" + name)
                        entry.create_system = 3
                        entry.external_attr = 0o100644 << 16
                        archive.writestr(entry, (SOURCE / name).read_bytes(), compress_type=ZIP_DEFLATED)
            except BaseException:
                path.unlink()
                raise
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group()
    dest.add_argument("--target", choices=TARGETS, default="claude",
                      help="claude for Claude Code (default), agents for Codex and Antigravity")
    dest.add_argument("--skills-dir", type=Path, help="Custom local skills directory")
    dest.add_argument("--duet-zip", type=Path, help="Create a portable upload without local settings")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.duet_zip:
        path = package(args.duet_zip.expanduser(), args.dry_run)
    else:
        parent = args.skills_dir or Path.home() / TARGETS[args.target] / "skills"
        path = install(parent.expanduser(), args.dry_run)
    print(("Would create " if args.dry_run else "Created ") + str(path))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
