#!/usr/bin/env python3
"""Run one explicit noninteractive command and show bounded diagnostics."""
import argparse
from contextlib import nullcontext
import os
import re
import subprocess
import sys

FAILURE = re.compile(rb"\b(?:errors?|fatal|fail(?:ed|ures?)?|panic|traceback|assertionerror)\b", re.I)
ZERO_BEFORE = re.compile(rb"\b(?:0|no)[ \t]+$", re.I)
ZERO_AFTER = re.compile(rb"[ \t]*[:=][ \t]*0\b")
TAIL = 1024
CONTEXT = 768
SUCCESS_TAIL = 256


def first_failure(data, pos=0):
    for match in FAILURE.finditer(data, pos):
        if ZERO_BEFORE.search(data[max(0, match.start()-32):match.start()]):
            continue
        if ZERO_AFTER.match(data, match.end()):
            continue
        return match
    return None


def sample(stream, log=None):
    """Return the first diagnostic and the tail. Bound memory even for one huge line."""
    total = 0
    tail = b""
    diagnostic = b""
    start = None
    while chunk := stream.read(32768):
        if log is not None:
            log.write(chunk)
        window = tail + chunk
        offset = total - len(tail)
        if start is None:
            match = first_failure(window, max(0, len(tail) - 64))
            if match:
                start = max(0, offset + match.start() - 128)
        if start is not None and len(diagnostic) < CONTEXT:
            pos = start + len(diagnostic) - offset
            diagnostic += window[pos:pos + CONTEXT - len(diagnostic)]
        total += len(chunk)
        tail = window[-TAIL:]
    if total == len(tail):
        return tail
    if start is None or start >= total - len(tail):
        diagnostic = b""
        start = 0
    gap = total - len(tail) - start - len(diagnostic)
    parts = []
    if start:
        parts.append(f"[{start} earlier bytes omitted]\n".encode())
    if diagnostic:
        parts.append(diagnostic)
    if gap > 0:
        parts.append(f"\n[{gap} bytes omitted]\n".encode())
    parts.append(tail[max(0, -gap):])
    return b"".join(parts)


def main(args):
    parser = argparse.ArgumentParser(description=__doc__, usage="%(prog)s [--log FILE] -- command [args ...]")
    parser.add_argument("--log", help="Save merged output to a new private file for follow-up")
    split = args.index("--") if "--" in args else len(args)
    options = parser.parse_args(args[:split])
    command = args[split+1:]
    if not command:
        parser.error("specify -- followed by a noninteractive command")
    try:
        log = (open(options.log, "xb", opener=lambda p, flags: os.open(p, flags, 0o600))
               if options.log else nullcontext())
    except OSError as exc:
        parser.error(f"Cannot create log. Command was not started. {exc}")
    try:
        with log as stream, subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT) as child:
            output = sample(child.stdout, stream)
            code = child.wait()
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 127 if isinstance(exc, FileNotFoundError) else 126
    if code == 0 and len(output) > SUCCESS_TAIL and not first_failure(output):
        output = f"[last {SUCCESS_TAIL} bytes]\n".encode() + output[-SUCCESS_TAIL:]
    if output:
        print(output.decode("utf-8", "replace").rstrip())
    print(f"[exit {code}]" if code >= 0 else f"[signal {-code}]")
    return code if code >= 0 else 128 - code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
