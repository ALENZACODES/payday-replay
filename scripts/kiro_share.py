"""Count how many lines of code and tests were added by the Kiro session commits, from git history.

Usage: python scripts/kiro_share.py [last_commit]
Counts lines ADDED in git history (not lines that survive), for these files:
  code  = docs/py/*.py, docs/*.js, docs/style.css, docs/index.html, scripts/*.py, scripts/*.sh
  tests = tests/*
Kiro session commits are the five that carry a Kiro transcript in evidence/kiro-sessions/.
"""
import collections
import re
import subprocess
import sys

KIRO = {"cefc00e", "730c9d8", "5fb2e38", "e4dc4d4", "2d714d8"}   # sessions 1, 2, 4, 5, 6


def kind(path):
    if path.startswith("tests/"):
        return "tests"
    if re.match(r"docs/(py/.*\.py|[a-z]+\.js|style\.css|index\.html)$", path) or re.match(r"scripts/.*\.(py|sh)$", path):
        return "code"
    return None


def main():
    last = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
    log = subprocess.run(["git", "log", "--reverse", "--format=C %h", "--numstat", last],
                         capture_output=True, text=True, check=True).stdout
    total, kiro = collections.Counter(), collections.Counter()
    cur = None
    for line in log.splitlines():
        if line.startswith("C "):
            cur = line[2:]
            continue
        m = re.match(r"(\d+)\t(\d+)\t(.*)", line)
        if m and kind(m.group(3)):
            total[kind(m.group(3))] += int(m.group(1))
            if cur in KIRO:
                kiro[kind(m.group(3))] += int(m.group(1))
    for k in ("code", "tests"):
        share = 100 * kiro[k] / total[k] if total[k] else 0
        print(f"{k}: Kiro session commits added {kiro[k]} of {total[k]} lines ({share:.0f} percent)")


if __name__ == "__main__":
    main()
