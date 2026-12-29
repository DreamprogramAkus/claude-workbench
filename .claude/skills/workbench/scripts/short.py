#!/usr/bin/env python3
"""Run one explicit noninteractive command and show bounded diagnostics."""
import re
import subprocess
import sys

FAILURE = re.compile(rb"\b(?:error|fatal|fail(?:ed|ure)?|panic|traceback|assertionerror)\b", re.I)
TAIL = 1024
CONTEXT = 768


def sample(stream):
    """Return the first diagnostic and the tail. Bound memory even for one huge line."""
    total = 0
    tail = b""
    diagnostic = b""
    start = None
    while chunk := stream.read(32768):
        window = tail + chunk
        offset = total - len(tail)
        if start is None:
            match = FAILURE.search(window)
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
    if len(args) < 2 or args[0] != "--":
        sys.exit("Usage: short.py -- command [args ...]")
    try:
        with subprocess.Popen(args[1:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT) as child:
            output = sample(child.stdout)
            code = child.wait()
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 127 if isinstance(exc, FileNotFoundError) else 126
    print(output.decode("utf-8", "replace").rstrip())
    print(f"[exit {code}]" if code >= 0 else f"[signal {-code}]")
    return code if code >= 0 else 128 - code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
